"""
SuffixSampler für die älteren PSP-Varianten mit Zeitklassen (echtes Log, November), zum Vergleich der Zeiten. Ein Schritt zieht wie
PSPModel.draw_cases im Zweig gap_classes (Event und Klasse des Abstands getrennt) bzw. gap_tokens (Event und Klasse als ein Token): danach den
Abstand aus der Normalverteilung des Decoders, beschnitten auf die gezogene Klasse. Das Verwerfen zu früher erster Events ist wie im SuffixSampler.
Geprüft gegen draw_cases in tests/check_time_class_sampler.py.
"""
import numpy as np
import torch

from batch_allocation.sampler import SuffixSampler
from batch_allocation.sessions import is_closing, is_opening, split


class TimeClassSampler(SuffixSampler):
    def __init__(self, config, path):
        from prescriptive.estimators.psp_model import ACTIVITY, DAY, GAP_CLASS, GAP_EDGES, GAP_NAMES, MAX_GAP_DAYS, TIME_COLUMNS, PSPModel
        self.config, self.model = config, PSPModel.load(str(path))
        model = self.model
        self.separate = model.gap_classes()
        if self.separate == model.gap_tokens() or model.gap_condition_on_event() or model.counters() or model.gap_draw() != "decoder" or not model.lifecycle_tokens:
            raise ValueError("Nur Modelle mit gap_classes oder gap_tokens, ohne Zähler und ohne Bedingung auf das Event")
        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        self.net = model.net.to(self.device).eval()
        evaluator = model._evaluator()
        if list(evaluator.all_cat_attributes) != ([ACTIVITY, GAP_CLASS] if self.separate else [ACTIVITY]) or list(evaluator.all_num_attributes) != TIME_COLUMNS[:2]:
            raise ValueError("Unerwartete Ausgaben des Decoders")
        self.key, self.class_key, self.columns, self.noise = ACTIVITY, GAP_CLASS, TIME_COLUMNS[:2], bool(evaluator.use_variance_cat)
        full = {int(k): str(v) for k, v in evaluator.inverted_suffix_categories[0].items()}
        parts = {k: model._split_gap_token(v) if model.gap_tokens() else (v, -1) for k, v in full.items()}
        self.names, self.eos = {k: v[0] for k, v in parts.items()}, int(evaluator.eos_id)
        # Klasse je Nummer der Klassen-Ausgabe bzw. je Token; -1: keine (EOS, unbekannt), dann Abstand 0
        table = {int(k): GAP_NAMES.index(v) if v in GAP_NAMES else -1 for k, v in evaluator.inverted_suffix_categories[1].items()} if self.separate else {k: v[1] for k, v in parts.items()}
        self.class_of = torch.tensor([table.get(k, -1) for k in range(max(table) + 1)], device=self.device)
        total, gap = (model.encoder_decoder.continuous_encoders[c] for c in self.columns)
        self.total_scale, self.total_mean, self.gap_scale, self.gap_mean = (float(v[0]) for v in (total.scale_, total.mean_, gap.scale_, gap.mean_))
        self.bounds = torch.tensor([0.0, *GAP_EDGES, MAX_GAP_DAYS * DAY], dtype=torch.double, device=self.device)
        self.elapsed_column = (model.encoder_decoder.continuous_columns + model.encoder_decoder.continuous_positive_columns).index(self.columns[0])
        labels = [self.names.get(k, "") for k in range(max(self.names) + 1)]
        self.activities = sorted({split(l)[0] for l in labels if is_opening(l) or is_closing(l)})
        number = {a: k for k, a in enumerate(self.activities)}
        self.opens = torch.tensor([number[split(l)[0]] if is_opening(l) else -1 for l in labels], device=self.device)
        self.closes = torch.tensor([number[split(l)[0]] if is_closing(l) else -1 for l in labels], device=self.device)
        self.cache, self.calls, self.stats = {}, 0, {}

    def _choose(self, prediction, key):
        logits = prediction[0][0][key + "_mean"]
        logits = logits.reshape(logits.shape[0], -1)
        if self.noise:
            logits = torch.normal(logits, torch.exp(0.5 * prediction[1][0][key + "_var"].reshape(logits.shape).clamp(-6.0, 6.0)))
        return torch.multinomial(torch.softmax(logits, dim=-1), 1).reshape(-1)

    def _gap(self, prediction, group):
        """Abstand in Sekunden aus der auf die Klasse beschnittenen Normalverteilung des Decoders."""
        name = self.columns[1]
        mean, std = prediction[0][1][name + "_mean"].reshape(-1).double(), torch.exp(0.5 * prediction[1][1][name + "_var"].reshape(-1).double())
        known = group.clamp(min=0)
        low, high = self.bounds[known], self.bounds[known + 1]
        a, b = (((x - self.gap_mean) / self.gap_scale - mean) / std for x in (low, high))
        flip = a > 0  # im rechten Schwanz gespiegelt rechnen, dort ist ndtr genau
        left, right = torch.where(flip, -b, a), torch.where(flip, -a, b)
        p, q = torch.special.ndtr(left), torch.special.ndtr(right)
        z = torch.special.ndtri(p + torch.rand_like(p) * (q - p))
        z = torch.where(flip, -z, z)
        value = torch.where(torch.isfinite(z), (mean + std * z) * self.gap_scale + self.gap_mean, (mean * self.gap_scale + self.gap_mean).clamp(low, high))
        return torch.where(group >= 0, torch.minimum(torch.maximum(value, low), high), torch.zeros_like(value))

    @torch.no_grad()
    def _draw(self, batch, rows, minimum, known, allow_eos):
        index = torch.as_tensor(rows, device=self.device)
        window, longest = batch["cats"][0].shape[1], int(batch["lengths"][rows].max())
        cut = lambda tensor: tensor[index, window - longest:]
        lengths = torch.as_tensor(batch["lengths"][rows], device=self.device)
        mask = (torch.arange(longest, device=self.device)[None, :] >= (longest - lengths)[:, None]).float()
        nums = [cut(n) for n in batch["nums"]]
        prediction, hidden, _ = self.net.inference(prefix=[[cut(c) for c in batch["cats"]], nums], static_inputs=tuple(s[index] for s in batch["static"]), mask=mask)
        reached = nums[self.elapsed_column][:, -1].double() * self.total_scale + self.total_mean
        opened, alive = known[index].clone(), torch.arange(len(rows), device=self.device)
        elapsed = torch.zeros(len(rows), dtype=torch.double, device=self.device)
        valid, ended, record, config = np.zeros(len(rows), dtype=bool), np.zeros(len(rows), dtype=bool), [], self.config
        for number in range(1, config.base_events + config.max_extra_events + 1):
            token = self._choose(prediction, self.key)
            kind = self._choose(prediction, self.class_key) if self.separate else token
            gap = self._gap(prediction, self.class_of[kind])
            keep = torch.ones_like(token, dtype=torch.bool)
            if number == 1:
                keep = (gap >= minimum[index]) & ((token != self.eos) | allow_eos[index])
                valid[alive[keep].cpu().numpy()] = True
            finished = keep & (token == self.eos)
            ended[alive[finished].cpu().numpy()] = True
            keep &= token != self.eos
            elapsed, reached = elapsed + gap, reached + gap
            record.append((alive[keep].cpu().numpy(), token[keep].cpu().numpy(), elapsed[keep].cpu().numpy()))
            begins, closes = self.opens[token], self.closes[token]
            line = torch.arange(len(token), device=self.device)
            if number <= config.base_events:
                opened[line[begins >= 0], begins[begins >= 0]] = True
            opened[line[closes >= 0], closes[closes >= 0]] = False
            if number >= config.base_events:
                keep &= opened.any(dim=1)
            if not keep.any():
                break
            alive, elapsed, reached, opened = alive[keep], elapsed[keep], reached[keep], opened[keep]
            cats = [token[keep].reshape(-1, 1)] + ([kind[keep].reshape(-1, 1)] if self.separate else [])
            back = [((reached - self.total_mean) / self.total_scale).float().reshape(-1, 1), ((gap[keep] - self.gap_mean) / self.gap_scale).float().reshape(-1, 1)]
            prediction, hidden = self.net.inference(last_event=(cats, back), hx=tuple(h[keep] for h in hidden))
        events = [[] for _ in rows]
        for lines, tokens, seconds in record:
            for line, token, second in zip(lines.tolist(), tokens.tolist(), seconds.tolist()):
                events[line].append((self.names.get(token, "<unbekannt>"), second))
        return [(events[k], bool(ended[k])) if valid[k] else None for k in range(len(rows))]
