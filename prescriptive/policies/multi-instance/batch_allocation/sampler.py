"""
Suffixe aus dem unveränderten PSP (estimators/psp_model.py), für alle aktiven Fälle zusammen auf der GPU. Ein Schritt zieht genau wie
PSPModel.draw_cases im Zweig time_on_event (Event mit Rauschen auf den Logits, dann Zeiten zum gezogenen Event, neue Dropout-Masken je
Schritt; geprüft in tests/check_sampler.py). Anders ist nur, wann eine Zeile endet:

- nach base_events Events, außer es ist noch eine Session offen, die vorher begonnen hat. Dann läuft derselbe Pfad weiter, bis alle
  diese Sessions frei sind, der Fall endet oder max_extra_events erreicht sind.
- Uhrzeit: seit dem letzten Event eines Falls ist bis jetzt nichts passiert. Ein erster Schritt, dessen Event schon hätte eintreten
  müssen, wird verworfen und ersetzt (höchstens max_attempts je Fall); ebenso EOS als erstes Event, weil die Engine einen Fall am
  Ende sofort schließt. Verworfen wird vor dem Weiterziehen, das kostet nur den ersten Schritt.

Wiederverwendung (Nutzer, 12.12.2026): Suffixe eines Falls gelten, bis er ein neues Event hat. Ziehungen, deren erstes Event
inzwischen hätte eintreten müssen, fallen weg und werden ersetzt. Bekannte Anfragen werden immer neu gezogen, ihr Beginn ist jetzt.
"""
import contextlib
import io
from collections import defaultdict
from dataclasses import dataclass, field
from typing import Dict, List

import numpy as np
import pandas as pd
import torch

from batch_allocation.contracts import CaseForecast
from batch_allocation.sessions import is_closing, is_opening, parse, split


@dataclass
class _Cached:
    events: int  # Zahl der beobachteten Events, zu denen die Ziehungen gehören
    first: List[float] = field(default_factory=list)  # Zeitpunkt des ersten gezogenen Events
    samples: List[list] = field(default_factory=list)
    exhausted: bool = False  # das Budget war für diesen Prefix schon aufgebraucht; später wird es nur schwerer


def load_model(path):
    """Das PSP aus einem Checkpoint-Ordner (model.pkl, last.pt); nur die hier nachgebildete Modellart ist erlaubt."""
    from prescriptive.estimators.psp_model import PSPModel
    with contextlib.redirect_stdout(io.StringIO()):
        model = PSPModel.load_checkpoint(str(path))
    other = [name for name in ("keyed_noise", "fixed_dropout_masks", "gap_classes", "gap_tokens", "log_gaps", "gap_condition_on_event") if model.params.get(name)]
    other += [name for name in ("work_state_constraints", "conditional_gaps", "transition_rules") if getattr(model, name, None)]
    if other or not model.time_on_event() or not model.lifecycle_tokens or model.clocks() or getattr(model.net, "time_decoder", None) is not None:
        raise ValueError(f"Der Sampler unterstützt nur Modelle wie ZZ-TF1 (Zähler, Zeit je Event); nicht unterstützt: {other or 'Modellart'}")
    return model


class SuffixSampler:
    def __init__(self, config, model=None):
        from prescriptive.estimators.psp_model import ACTIVITY, TIME_COLUMNS
        self.config, self.model = config, model or load_model(config.checkpoint_path)
        self.device = torch.device("cuda" if config.device == "auto" and torch.cuda.is_available() else "cpu" if config.device == "auto" else config.device)
        self.net = self.model.net.to(self.device).eval()
        evaluator = self.model._evaluator()
        if list(evaluator.all_cat_attributes) != [ACTIVITY] or list(evaluator.all_num_attributes) != TIME_COLUMNS[:2]:
            raise ValueError("Unerwartete Ausgaben des Decoders")
        self.names, self.eos = {int(k): str(v) for k, v in evaluator.inverted_suffix_categories[0].items()}, int(evaluator.eos_id)
        self.key, self.columns, self.noise = ACTIVITY, TIME_COLUMNS[:2], bool(evaluator.use_variance_cat)
        gap = self.model.encoder_decoder.continuous_encoders[TIME_COLUMNS[1]]
        self.gap_scale, self.gap_mean = float(gap.scale_[0]), float(gap.mean_[0])
        # Je Token: Nummer des Arbeitsschritts, den es öffnet bzw. schließt (-1: keinen)
        labels = [self.names.get(k, "") for k in range(max(self.names) + 1)]
        self.activities = sorted({split(l)[0] for l in labels if is_opening(l) or is_closing(l)})
        number = {a: k for k, a in enumerate(self.activities)}
        self.opens = torch.tensor([number[split(l)[0]] if is_opening(l) else -1 for l in labels], device=self.device)
        self.closes = torch.tensor([number[split(l)[0]] if is_closing(l) else -1 for l in labels], device=self.device)
        self.cache: Dict[str, _Cached] = {}
        self.calls = 0
        self.stats = {}

    # ------------------------------------------------------------------ Prefixe

    @staticmethod
    def prefix(case, now):
        """Die beobachteten Events; eine bekannte Anfrage als letztes Event jetzt, ihr Mitarbeiter ist noch unbekannt."""
        token = (case.request.activity, case.request.lifecycle) if case.request else case.committed
        if token is None:
            return list(case.prefix)
        last = case.prefix[-1]
        event = {name: value for name, value in last.items() if name.startswith("case:")}
        resource = None if case.request else next((b.resource for b in case.running if b.activity == token[0]), None)
        event.update({"concept:name": token[0], "lifecycle:transition": token[1], "org:resource": resource,
                      # eine Millisekunde später, weil der Loader nach der Zeit sortiert (wie PSPModel._option_event)
                      "time:timestamp": pd.Timestamp(now, unit="s") + pd.Timedelta(milliseconds=1)})
        return list(case.prefix) + [event]

    def encode(self, prefixes):
        """Wie PSPModel._encode, aber alle Prefixe in einem Durchgang durch den Loader; rechtsbündig auf die größte Länge aufgefüllt."""
        from event_log_loader.new_event_log_loader_v2 import CSV2EventLog
        from prescriptive.estimators.psp_model import ACTIVITY, CASE
        model, coder = self.model, self.model.encoder_decoder
        rows = [{**event, CASE: f"{number:07d}"} for number, prefix in enumerate(prefixes) for event in prefix]
        properties = {k: v for k, v in model.properties().items() if k not in ("window_size", "train_validation_size", "test_validation_size")}
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            frame = CSV2EventLog(model.view(pd.DataFrame(rows)), **properties).df
            frame = frame[frame[ACTIVITY] != "EOS"]
            ids = frame[CASE].astype(int).to_numpy()
            if not (np.diff(ids) >= 0).all() or len(np.unique(ids)) != len(prefixes):
                raise ValueError("Der Loader hat die Fälle umsortiert oder verloren")
            first = frame[~frame[CASE].duplicated()]
            statics = coder._encode_static_attributes(first, list(first[CASE]))
        position = frame.groupby(CASE, sort=False).cumcount().to_numpy()
        lengths = np.bincount(ids, minlength=len(prefixes))
        window = int(min(lengths.max(), coder.window_size))
        column = window - lengths[ids] + position
        keep = column >= 0

        def padded(values, dtype):
            out = np.zeros((len(prefixes), window), dtype=dtype)
            out[ids[keep], column[keep]] = np.asarray(values, dtype=dtype).reshape(-1)[keep]
            return torch.as_tensor(out, device=self.device)

        cats = [padded(coder.categorical_encoders[c].transform(np.array(frame[[c]], dtype=object)) + 1, np.int64) for c in coder.categorical_columns]
        nums = [padded(coder.continuous_encoders[c].transform(coder.continuous_imputers[c].transform(frame[[c]].values)), np.float32)
                for c in coder.continuous_columns + coder.continuous_positive_columns]
        return {"cats": cats, "nums": nums, "static": tuple(s.to(self.device) for s in statics), "lengths": np.minimum(lengths, window)}

    # ------------------------------------------------------------------ Ziehen

    def _step(self, prediction, hidden):
        """Ein Schritt: Event, kodierte Zeiten für die Rückgabe ins Netz und Abstand in Sekunden."""
        from prescriptive.estimators.psp_model import _time_heads
        logits = prediction[0][0][self.key + "_mean"]
        logits = logits.reshape(logits.shape[0], -1)
        if self.noise:
            logvar = prediction[1][0][self.key + "_var"].reshape(logits.shape).clamp(-6.0, 6.0)
            logits = torch.normal(logits, torch.exp(0.5 * logvar))
        token = torch.multinomial(torch.softmax(logits, dim=-1), 1).reshape(-1)
        means, logvars = _time_heads(self.net, hidden, token)
        times = [torch.normal(means[c + "_mean"].reshape(-1), torch.exp(0.5 * logvars[c + "_var"].reshape(-1))) for c in self.columns]
        return token, times, (times[1].double() * self.gap_scale + self.gap_mean).clamp(min=0.0)

    def _keep_state(self, keep):
        """Zustand, den das Netz zwischen den Schritten je Zeile hält (Zähler), auf diese Zeilen kürzen."""
        self.net._inference_counts = self.net._inference_counts[keep]

    @torch.no_grad()
    def _draw(self, batch, rows, minimum, known, allow_eos):
        """
        Je Zeile (Nummer des Prefixes) ein Versuch. minimum: so viele Sekunden nach dem letzten Event ist sicher nichts passiert.
        known: je Prefix die offenen Arbeitsschritte. Liefert je Zeile None (verworfen) oder (Events [(Token, Sekunden)], EOS).
        """
        index = torch.as_tensor(rows, device=self.device)
        window = batch["cats"][0].shape[1]
        longest = int(batch["lengths"][rows].max())
        cut = lambda tensor: tensor[index, window - longest:]
        lengths = torch.as_tensor(batch["lengths"][rows], device=self.device)
        mask = (torch.arange(longest, device=self.device)[None, :] >= (longest - lengths)[:, None]).float()
        prediction, hidden, _ = self.net.inference(prefix=[[cut(c) for c in batch["cats"]], [cut(n) for n in batch["nums"]]],
                                                   static_inputs=tuple(s[index] for s in batch["static"]), mask=mask)
        opened = known[index].clone()
        alive = torch.arange(len(rows), device=self.device)
        elapsed = torch.zeros(len(rows), dtype=torch.double, device=self.device)
        valid = np.zeros(len(rows), dtype=bool)
        ended = np.zeros(len(rows), dtype=bool)
        record = []
        config = self.config
        for number in range(1, config.base_events + config.max_extra_events + 1):
            token, times, gap = self._step(prediction, hidden)
            keep = torch.ones_like(token, dtype=torch.bool)
            if number == 1:
                keep = (gap >= minimum[index]) & ((token != self.eos) | allow_eos[index])
                valid[alive[keep].cpu().numpy()] = True
            finished = keep & (token == self.eos)
            ended[alive[finished].cpu().numpy()] = True
            keep &= token != self.eos
            elapsed = elapsed + gap
            record.append((alive[keep].cpu().numpy(), token[keep].cpu().numpy(), elapsed[keep].cpu().numpy()))
            # Offene Sessions fortschreiben; nach dem Horizont beginnende gehören nicht zur Karte
            begins, closes = self.opens[token], self.closes[token]
            line = torch.arange(len(token), device=self.device)
            if number <= config.base_events:
                opened[line[begins >= 0], begins[begins >= 0]] = True
            opened[line[closes >= 0], closes[closes >= 0]] = False
            if number >= config.base_events:
                keep &= opened.any(dim=1)
            if not keep.any():
                break
            alive, elapsed, opened = alive[keep], elapsed[keep], opened[keep]
            hidden = tuple(h[keep] for h in hidden)
            self._keep_state(keep)
            prediction, hidden = self.net.inference(last_event=([token[keep].reshape(-1, 1)], [t[keep].reshape(-1, 1) for t in times]), hx=hidden)
        events = [[] for _ in rows]
        for lines, tokens, seconds in record:
            for line, token, second in zip(lines.tolist(), tokens.tolist(), seconds.tolist()):
                events[line].append((self.names.get(token, "<unbekannt>"), second))
        return [(events[k], bool(ended[k])) if valid[k] else None for k in range(len(rows))]

    def _fill(self, jobs, now):
        """jobs: [(Fall, fehlende Ziehungen)] -> je Fall (gültige Ziehungen, Versuche), in Runden bis zum Budget."""
        if not jobs:
            return []
        batch = self.encode([self.prefix(case, now) for case, _ in jobs])
        known = torch.zeros((len(jobs), len(self.activities)), dtype=torch.bool, device=self.device)
        start, minimum, allow = [], [], []
        for k, (case, _) in enumerate(jobs):
            current = case.request is not None or case.committed is not None
            start.append(now if current else case.last_time)
            minimum.append(0.0 if current else max(now - case.last_time, 0.0))
            allow.append(current)
            for activity in [b.activity for b in case.running] + ([case.request.activity] if case.request else []):
                if activity in self.activities:
                    known[k, self.activities.index(activity)] = True
        minimum = torch.as_tensor(minimum, dtype=torch.double, device=self.device)
        allow = torch.as_tensor(allow, device=self.device)
        found, attempts = [[] for _ in jobs], np.zeros(len(jobs), dtype=int)
        order = np.argsort(batch["lengths"], kind="stable")  # ähnlich lange Prefixe zusammen: weniger Auffüllen
        while True:
            rows = []
            for k in order:
                missing, budget = jobs[k][1] - len(found[k]), self.config.max_attempts - attempts[k]
                if missing <= 0 or budget <= 0:
                    continue
                rate = (len(found[k]) + 1.0) / (attempts[k] + 1.0)  # bisherige Annahmequote, in Runde 1: 1
                wanted = int(min(np.ceil(1.1 * missing / rate) if attempts[k] else missing, budget))
                attempts[k] += wanted
                rows += [k] * wanted
            if not rows:
                break
            for begin in range(0, len(rows), self.config.chunk_rows):
                part = np.array(rows[begin:begin + self.config.chunk_rows])
                for k, draw in zip(part.tolist(), self._draw(batch, part, minimum, known, allow)):
                    if draw is not None and len(found[k]) < jobs[k][1]:
                        found[k].append(([(label, start[k] + second) for label, second in draw[0]], draw[1]))
        return [(draws, int(n)) for draws, n in zip(found, attempts)]

    def forecast(self, state) -> Dict[str, CaseForecast]:
        """Je aktivem Fall samples gültige Suffixe als Sessions, aus dem Zwischenspeicher oder neu gezogen."""
        config, now = self.config, state.now
        self.calls += 1
        torch.manual_seed(int(np.random.SeedSequence([config.seed, self.calls]).generate_state(1)[0]))
        self.cache = {case.case_id: self.cache[case.case_id] for case in state.cases if case.case_id in self.cache}
        jobs, entries = [], {}
        dropped = reused = 0
        for case in state.cases:
            entry = self.cache.get(case.case_id)
            current = case.request is not None or case.committed is not None
            if current or entry is None or entry.events != len(case.prefix):
                entry = _Cached(len(case.prefix))
            else:
                good = [k for k, first in enumerate(entry.first) if first >= now]
                dropped += len(entry.first) - len(good)
                reused += len(good)
                entry = _Cached(entry.events, [entry.first[k] for k in good], [entry.samples[k] for k in good], entry.exhausted)
            entries[case.case_id] = entry
            if not current:
                self.cache[case.case_id] = entry
            if len(entry.samples) < config.samples and not entry.exhausted:
                jobs.append((case, config.samples - len(entry.samples)))
        attempts = defaultdict(int)
        for (case, _), (draws, tries) in zip(jobs, self._fill(jobs, now)):
            attempts[case.case_id] = tries
            entry = entries[case.case_id]
            entry.exhausted = len(entry.samples) + len(draws) < config.samples
            known = {b.activity: b.since for b in case.running}
            if case.request is not None:
                known[case.request.activity] = now
            for events, ended in draws:
                entry.first.append(events[0][1] if events else float("inf"))
                entry.samples.append(parse(events, ended, case.counts, known, config.base_events))
        self.stats = {"faelle": len(state.cases), "neu_gezogene_faelle": len(jobs), "wiederverwendet": reused, "verfallen": dropped,
                      "versuche": int(sum(attempts.values()))}
        return {case_id: CaseForecast(case_id, list(entry.samples), attempts[case_id], len(entry.samples) < config.samples)
                for case_id, entry in entries.items()}
