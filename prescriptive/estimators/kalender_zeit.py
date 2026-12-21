"""
Kalender-Zeit im Zeit-Decoder (2026-12-14, Nutzer: „ja, bau das um und trainiere 3 epochen zur probe“; psp_model calendar_time).

Anlass (policies/multi-instance, Nachträge 14.12.): Das PSP legt 52 % der W_-Starts in Stunden, in denen niemand arbeitet (echt 0,5 %). Der Decoder kennt
weder Uhrzeit noch Wochentag, und eine Normalverteilung je Abstand kann „heute noch oder morgen früh“ nicht abbilden. Beides zusammen brachte in einem
einfachen Ziehmodell die richtige 4-Stunden-Schicht von 8 auf 26 %, die Uhrzeit allein nur auf 10 %. Die bisherigen Zeitklassen (gap_class_head) helfen hier
nicht: auch innerhalb einer Klasse wie „5 bis 8 Tage“ liegen Nächte.

Aufbau, auf dem zweiten Decoder von zwei_decoder.py (two_decoders "time_only": Encoder und Event-Decoder bleiben eingefroren wie im Ausgangsnetz):
- Eingabe: Uhrzeit und Wochentag (Ortszeit, mit Sommerzeit) des zuletzt eingegebenen Events gehen in jeden Schritt des Zeit-Decoders (lineare Abbildung auf
  die Eingangsprojektion, mit 0 begonnen) und in den Kopf. Sie folgen aus Fallbeginn plus Zeit seit Fallbeginn; beim Ziehen also aus den gezogenen Zeiten.
- Ausgabe je Schritt, zum Event desselben Schritts: zuerst eine Klasse (unter 1 Minute | bis 1 Stunde | später am selben Kalendertag | 1, 2, … last_day Tage
  später), dann bei den beiden kurzen Klassen eine beschnittene Normalverteilung, sonst die Stunde, in der das Event liegt (0–23 Uhr Ortszeit), darin
  gleichverteilt. Der Wochentag des Zieltags hat einen eigenen Summanden in den Logits der Tage (ein Sonntag ist selten, egal wie viele Tage er entfernt ist).
- last_day: Tage bis zum 99,99-%-Quantil der Abstände der Trainingsfälle (höchstens 120); längere zählen als last_day. Keine Auswahl von Hand je Datensatz
  außer der Zeitzone.
- Verlust = Likelihood dieser Zerlegung: attenuierte Kreuzentropie (Rauschen auf den Logits, T = 30, wie die Events) für Klasse und Stunde, NLL der
  beschnittenen Normalverteilung mit gelernter Varianz für die kurzen Klassen. Letztere lernt nur ihren eigenen kleinen Kopf (ohne Gradient in den Zustand,
  eigenes Clipping, μ zwischen −1 und 2): fast alle kurzen Abstände sind unter 1 Sekunde, ihre Dichte würde sonst ohne Grenze wachsen und das Lernen von
  Tag und Stunde übertönen. Der alte Zahlenkopf (Abstand, Zeit seit Fallbeginn) wird nicht mehr benutzt.
- Loss Attenuation, MC-Dropout-Masken und im Decoder gezogene Suffixe mit Event und Zeit je Schritt bleiben (PSP-Invarianten).

Der Fallbeginn (UTC) steht als zwei zusätzliche Zahlen-Tensoren (Tag seit 1970, Sekunde des Tages) hinter den Zahlen des Prefix: im Training aus start_tensors,
beim Ziehen aus PSPModel._encode. Encoder und Decoder wählen ihre Eingaben über feste Stellen und sehen diese Tensoren nicht.
"""
import math
import time

import numpy as np
import torch
from torch import nn

from prescriptive.estimators.zwei_decoder import TwoDecoderNet, _log_diff_ndtr

DAY, HOUR = 86400.0, 3600.0
SHORT = (0.0, 60.0, 3600.0)  # Grenzen der beiden kurzen Klassen in Sekunden
CLOCK = 7 + 24 + 1  # Wochentag, Stunde, Anteil der laufenden Stunde
DAY_GROUPS = (0, 1, 2, 7, 14, 28)  # Beginn der Gruppen des Tagesabstands im Stundenkopf
TOP_QUANTILE, MAX_LAST_DAY, EMBEDDING, YEARS = 0.9999, 120, 32, (1990, 2060)


def offset_table(timezone, years=YEARS):
    """Zeitpunkte (UTC-Sekunden), ab denen eine neue Abweichung der Ortszeit von UTC gilt, und diese Abweichungen in Sekunden."""
    import pandas as pd
    hours = pd.date_range(f"{years[0]}-01-01", f"{years[1]}-01-01", freq="h", tz="UTC")
    local = hours.tz_convert(timezone).tz_localize(None)
    offset = (local - hours.tz_localize(None)).total_seconds().to_numpy()
    change = np.flatnonzero(np.r_[True, offset[1:] != offset[:-1]])
    return hours.asi8[change].astype(float) / (10 ** {"s": 0, "ms": 3, "us": 6, "ns": 9}[hours.unit]), offset[change]


def last_day_of(seconds):
    s = np.asarray(seconds, dtype=float)
    return int(min(max(math.ceil(np.quantile(s[np.isfinite(s)], TOP_QUANTILE) / DAY), 1), MAX_LAST_DAY))


def start_tensors(starts, width):
    """Fallbeginn (UTC-Sekunden je Zeile) als zwei Zahlen-Tensoren in Fensterbreite (Views ohne eigenen Speicher)."""
    starts = np.asarray(starts, dtype=float).reshape(-1)
    if not np.isfinite(starts).all():
        raise ValueError("Kalender-Zeit: Fallbeginn fehlt")
    day = np.floor(starts / DAY)
    return [torch.tensor(x, dtype=torch.float32).unsqueeze(1).expand(-1, width) for x in (day, starts - day * DAY)]


class ClockProjection(nn.Module):
    """Eingangsprojektion des Zeit-Decoders plus lineare Abbildung der Uhr des eingegebenen Events (mit 0 begonnen)."""

    def __init__(self, projection):
        super().__init__()
        self.projection = projection
        self.clock = nn.Linear(CLOCK, projection.out_features, bias=False)
        nn.init.zeros_(self.clock.weight)
        self.current = None  # je Schritt gesetzt: Zeilen x CLOCK

    @property
    def weight(self):
        return self.projection.weight

    @property
    def bias(self):
        return self.projection.bias

    def forward(self, event):
        if self.current is None:
            raise ValueError("Kalender-Zeit: Uhr des eingegebenen Events fehlt")
        return self.projection(event) + self.clock(self.current).unsqueeze(0)


class CalendarHead(nn.Module):
    """Uhr und Ausgaben der Kalender-Zeit, siehe Modulbeschreibung. Rechnet mit UTC-Sekunden (float64) und Ortszeit über eine Tabelle."""

    def __init__(self, hidden_size, n_events, last_day, elapsed_stats, gap_stats, table, width=None, log_freq=None, hour_log_freq=None):
        super().__init__()
        self.last_day, self.classes, width = int(last_day), int(last_day) + 3, int(width or hidden_size)
        self.embedding = nn.Embedding(int(n_events), EMBEDDING)
        self.day_hidden = nn.Linear(int(hidden_size) + EMBEDDING + CLOCK, width)
        self.day_out = nn.Linear(width, 2 * self.classes + 7)  # Logits, log-Varianzen, Wochentag des Zieltags
        self.short_out = nn.Linear(int(hidden_size) + EMBEDDING + CLOCK, 4)  # μ und log σ² der kurzen Klassen
        self.hour_hidden = nn.Linear(int(hidden_size) + EMBEDDING + CLOCK + 7 + len(DAY_GROUPS), width)
        self.hour_out = nn.Linear(width, 48)
        with torch.no_grad():
            for layer in (self.day_out, self.short_out, self.hour_out):
                nn.init.zeros_(layer.weight)
                nn.init.zeros_(layer.bias)
            k = self.classes
            if log_freq is not None:
                self.day_out.bias[:k] = torch.as_tensor(np.asarray(log_freq), dtype=torch.float32)
            self.day_out.bias[k:2 * k] = -4.0  # wenig Rauschen auf den Logits
            self.short_out.bias[:2] = 0.5  # μ in der Klassenmitte
            self.short_out.bias[2:] = math.log(0.25)
            if hour_log_freq is not None:
                self.hour_out.bias[:24] = torch.as_tensor(np.asarray(hour_log_freq), dtype=torch.float32)
            self.hour_out.bias[24:] = -4.0
        for name, values in (("elapsed_stats", elapsed_stats), ("gap_stats", gap_stats), ("changes", table[0]), ("offsets", table[1])):
            self.register_buffer(name, torch.as_tensor(np.asarray(values, dtype=float), dtype=torch.float64))

    # -------------------------------------------------- Zeitrechnung

    def offset(self, utc):
        return self.offsets[(torch.searchsorted(self.changes, utc.contiguous(), right=True) - 1).clamp(min=0)]

    def local(self, utc):
        """(Kalendertag, Sekunde des Tages) in Ortszeit."""
        local = utc + self.offset(utc)
        day = torch.floor(local / DAY)
        return day, local - day * DAY

    def features(self, utc):
        day, second = self.local(utc)
        hour = torch.floor(second / HOUR).long().clamp(0, 23)
        return torch.cat([nn.functional.one_hot(((day.long() + 3) % 7), 7), nn.functional.one_hot(hour, 24),
                          (second / HOUR - hour).unsqueeze(-1)], dim=-1).float()

    def elapsed(self, encoded):
        return encoded.double() * self.elapsed_stats[1] + self.elapsed_stats[0]

    # -------------------------------------------------- Ausgaben

    def day_outputs(self, hidden, event, utc, clock):
        """Klassen: Logits (Unmögliches auf −inf), log-Varianzen; μ, log σ² der kurzen Klassen; dazu der gemeinsame Eingang beider Köpfe."""
        shared = torch.cat([hidden, self.embedding(event.long()), clock], dim=-1)
        out, k = self.day_out(torch.relu(self.day_hidden(shared))), self.classes
        day, second = self.local(utc)
        weekday = (day.long().unsqueeze(-1) + 3 + torch.arange(self.last_day + 1, device=day.device)) % 7
        logits = out[..., :k] + torch.cat([torch.zeros_like(out[..., :2]), out[..., 2 * k:2 * k + 7].gather(-1, weekday)], dim=-1)
        blocked = torch.zeros_like(logits, dtype=torch.bool)
        blocked[..., 2] = second + HOUR >= DAY  # nach 23 Uhr liegt nichts mehr eine Stunde später am selben Tag
        within = self.short_out(shared.detach())
        return logits.masked_fill(blocked, float("-inf")), out[..., k:2 * k], within[..., :2].clamp(-1.0, 2.0), within[..., 2:], shared

    def hour_outputs(self, shared, utc, days):
        """Stunde des Events am Zieltag (days Kalendertage nach utc): Logits (zu früh auf −inf) und log-Varianzen."""
        day, second = self.local(utc)
        weekday = nn.functional.one_hot((day.long() + days + 3) % 7, 7)
        group = nn.functional.one_hot(torch.bucketize(days, torch.tensor(DAY_GROUPS, device=days.device), right=True) - 1, len(DAY_GROUPS))
        out = self.hour_out(torch.relu(self.hour_hidden(torch.cat([shared, weekday.float(), group.float()], dim=-1))))
        early = (days == 0).unsqueeze(-1) & (torch.arange(24, device=days.device) < torch.floor((second + HOUR) / HOUR).unsqueeze(-1))
        return out[..., :24].masked_fill(early, float("-inf")), out[..., 24:]

    def targets(self, utc, following, gap):
        """Klasse, Koordinate in den kurzen Klassen, Tagesabstand und Stunde des echten nächsten Events."""
        difference = following - utc
        gap = torch.where((gap - difference).abs() < 2.0, gap, difference).clamp(min=0.0)  # der Loader zählt gleiche Zeitstempel doppelt
        day, second = self.local(utc)
        target_day, target_second = self.local(following)
        days = (target_day - day).long().clamp(min=0)
        short = (gap < SHORT[2]) | ((days == 0) & (second + HOUR >= DAY))  # zweiter Teil: nur Rundung
        first = gap <= SHORT[1]
        position = torch.where(first, gap / SHORT[1], (gap - SHORT[1]) / (SHORT[2] - SHORT[1])).clamp(0.0, 1.0)
        hour = torch.floor(target_second / HOUR).long().clamp(0, 23)
        hour = torch.where(days == 0, torch.maximum(hour, torch.floor((second + HOUR) / HOUR).long()), hour).clamp(max=23)
        days = days.clamp(max=self.last_day)
        return torch.where(short, (~first).long(), days + 2), position.float(), days, hour

    def loss(self, hidden, events, utc, following, gap, clock, weight, loss_obj, T=30):
        """
        Verlust je gültigem Schritt (flache Zeilen; weight: gültig oder Auffüllung nach dem Fallende) und Kennzahlen.
        """
        valid = weight.reshape(-1) > 0
        hidden, events, utc, following, gap, clock = (x.reshape(valid.shape[0], *x.shape[2:])[valid] for x in (hidden, events, utc, following, gap, clock))
        cls, position, days, hour = self.targets(utc, following, gap)
        logits, logvars, mu, logvar, shared = self.day_outputs(hidden, events, utc, clock)
        n = len(cls)
        day_loss = loss_obj.loss_attenuation_cross_entropy(logits.unsqueeze(0), logvars.unsqueeze(0), T, cls.unsqueeze(1), None)
        short = cls < 2
        index = cls[short].unsqueeze(-1)
        m, v = mu[short].gather(-1, index).squeeze(-1), logvar[short].gather(-1, index).squeeze(-1).clamp(-6.0, 6.0)
        sigma = torch.exp(0.5 * v)
        within = (0.5 * (((position[short] - m) / sigma) ** 2 + v) + _log_diff_ndtr(-m / sigma, (1.0 - m) / sigma)).sum() / n
        late = ~short
        hour_logits, hour_logvars = self.hour_outputs(shared[late], utc[late], days[late])
        hour_loss = loss_obj.loss_attenuation_cross_entropy(hour_logits.unsqueeze(0), hour_logvars.unsqueeze(0), T, hour[late].unsqueeze(1), None)
        hour_loss = hour_loss * late.sum() / n
        with torch.no_grad():
            stats = {"klasse": day_loss, "kurz": within, "stunde": hour_loss, "klasse_richtig": (logits.argmax(-1) == cls).float().mean(),
                     "tag_richtig": (logits[late][:, 2:].argmax(-1) == cls[late] - 2).float().mean(), "stunde_richtig": (hour_logits.argmax(-1) == hour[late]).float().mean()}
        return day_loss + within + hour_loss, {key: float(value) for key, value in stats.items()}

    @torch.no_grad()
    def draw(self, hidden, events, utc, noise=True):
        """Abstände in Sekunden (float64) aus Klasse, dann Lage in der kurzen Klasse bzw. Stunde am Zieltag."""
        def choose(logits, logvars):
            if noise:
                logits = logits + torch.exp(0.5 * logvars.clamp(-6.0, 6.0)) * torch.randn_like(logits)
            return torch.multinomial(torch.softmax(logits, dim=-1), 1).reshape(-1)
        logits, logvars, mu, logvar, shared = self.day_outputs(hidden, events, utc, self.features(utc))
        cls = choose(logits, logvars)
        days = (cls - 2).clamp(min=0)
        hour_logits, hour_logvars = self.hour_outputs(shared, utc, days)
        free = torch.isfinite(hour_logits).any(dim=-1, keepdim=True)  # nur kurze Klassen nach 23 Uhr haben keine Stunde
        hour = choose(torch.where(free, hour_logits, torch.zeros_like(hour_logits)), hour_logvars).double()
        u = torch.rand(len(cls), dtype=torch.float64, device=hidden.device)
        # kurze Klassen: Umkehrfunktion der auf 0 bis 1 beschnittenen Normalverteilung
        index = cls.clamp(max=1).unsqueeze(-1)
        m, s = mu.gather(-1, index).squeeze(-1).double(), torch.exp(0.5 * logvar.gather(-1, index).squeeze(-1).clamp(-6.0, 6.0)).double()
        low, high = torch.special.ndtr(-m / s), torch.special.ndtr((1.0 - m) / s)
        z = torch.special.ndtri(low + u * (high - low))
        position = torch.where(torch.isfinite(z), m + s * z, m).clamp(0.0, 1.0)
        edges = torch.tensor(SHORT, dtype=torch.float64, device=hidden.device)
        short = edges[index.squeeze(-1)] + position * (edges[index.squeeze(-1) + 1] - edges[index.squeeze(-1)])
        # lange Klassen: Ortszeit des Zieltags und zurück nach UTC
        day, second = self.local(utc)
        begin = torch.where(days == 0, torch.maximum(hour * HOUR, second + HOUR), hour * HOUR)
        target = (day + days) * DAY + begin + u * ((hour + 1) * HOUR - begin)
        guess = target - self.offset(utc)
        late = (target - self.offset(guess) - utc).clamp(min=SHORT[2])
        return torch.where(cls < 2, short, late)


class CalendarNet(TwoDecoderNet):
    """TwoDecoderNet mit Kalender-Zeit. Nur über attach_calendar anlegen. Trainiert wird nur der Zeit-Decoder, unter Teacher Forcing."""

    def __getstate__(self):
        state = super().__getstate__()
        for name in ("_inference_start", "_inference_now"):
            state.pop(name, None)
        return state

    @property
    def head(self):
        return self.time_decoder.calendar

    @staticmethod
    def _start(nums):
        return nums[-2][:, -1].double() * DAY + nums[-1][:, -1].double()

    def forward(self, prefixes, static_inputs=None, suffixes=None, teacher_forcing_ratio=1.0, prefix_mask=None):
        """Zustände des Zeit-Decoders je Schritt mit den echten vorigen Events; Schritte x Batch. Gibt die Eingaben von CalendarHead.loss."""
        if suffixes is None or teacher_forcing_ratio < 1.0:
            raise ValueError("Kalender-Zeit: Training nur mit Teacher Forcing 1")
        head, (cats, nums) = self.head, prefixes
        start = self._start(nums)
        with torch.no_grad():  # der Encoder bleibt eingefroren; eigene Dropout-Masken wie bisher
            hidden = self.encoder(input=prefixes, static_inputs=static_inputs, mask=prefix_mask)
        elapsed = torch.cat([nums[self.elapsed_index][:, -1:], suffixes[1][self.elapsed_index]], dim=1)
        utc = (start.unsqueeze(1) + head.elapsed(elapsed)).t()
        clocks = head.features(utc[:-1])
        counts, masks, outputs = self._state_of_prefix(cats, nums), None, []
        for t in range(self.seq_len_pred):
            if t == 0:
                event = [[x[:, -1:] for x in cats], [x[:, -1:] for x in nums]]
            else:
                event = [[x[:, t - 1:t] for x in suffixes[0]], [x[:, t - 1:t] for x in suffixes[1]]]
                if counts is not None:
                    counts = self._advance(counts, suffixes[0][self.count_index][:, t - 1:t], suffixes[1][self.clock_index][:, t - 1:t] if self._clocking() else None)
            self.time_decoder.input_proj.current = clocks[t]
            _, hidden, used = self.time_decoder(input=event, hx=hidden, z=masks, pred=False, **self._decoder_condition(suffixes, t), **self._count_kwargs(counts))
            masks = used if masks is None else masks
            outputs.append(hidden[0])
        self.time_decoder.input_proj.current = None
        events = suffixes[0][self.output_feature_indeces[0][self.numeric_conditioning]].t()
        gap = (suffixes[1][self.gap_index].double() * head.gap_stats[1] + head.gap_stats[0]).t()
        return torch.stack(outputs), events, utc[:-1], utc[1:], gap, clocks

    def inference(self, prefix=None, static_inputs=None, mask=None, last_event=None, hx=None, z=None):
        head = self.head
        if prefix is not None:
            if len(prefix[1]) != self.n_numbers + 2:
                raise ValueError("Kalender-Zeit: Fallbeginn fehlt hinter den Zahlen des Prefix")
            self._inference_start = self._start(prefix[1])
            elapsed = prefix[1][self.elapsed_index][:, -1]
        else:
            elapsed = last_event[1][self.elapsed_position].reshape(-1)
        self._inference_now = self._inference_start + head.elapsed(elapsed)
        self.time_decoder.input_proj.current = head.features(self._inference_now)
        result = super().inference(prefix=prefix, static_inputs=static_inputs, mask=mask, last_event=last_event, hx=hx, z=z)
        self.time_decoder.input_proj.current = None
        return result

    def calendar_gaps(self, event_ids, noise=True):
        """Abstand zum gezogenen Event (Zustand des letzten inference-Aufrufs) in Sekunden."""
        return self.head.draw(self._inference_time_hidden[0], event_ids.reshape(-1), self._inference_now, noise)

    def keep_rows(self, keep):
        """Beim Ziehen nur diese Zeilen weiterführen."""
        self._inference_counts = self._inference_counts[keep]
        self._inference_time_hidden = tuple(h[keep] for h in self._inference_time_hidden)
        self._inference_start = self._inference_start[keep]


def attach_calendar(net, last_day, elapsed_stats, gap_stats, table, features, log_freq=None, hour_log_freq=None):
    """Kalender-Zeit an den Zeit-Decoder hängen (nach attach_time_decoder). features: (Name der Zeit seit Fallbeginn, Name des Abstands)."""
    decoder = getattr(net, "time_decoder", None)
    if decoder is None or type(net) is not TwoDecoderNet or not isinstance(decoder.input_proj, nn.Linear) or getattr(decoder, "gap_class_head", None) is not None:
        raise ValueError("Kalender-Zeit: braucht zwei Decoder ohne Zeitklassen und ohne umhüllte Eingangsprojektion im Zeit-Decoder")
    if net._clocking() or not net._counting():
        raise ValueError("Kalender-Zeit: nur mit counters und ohne clocks")
    names = [entry[0] for entry in net.data_set_categories[1]]
    net.elapsed_index, net.gap_index = (names.index(f) for f in features)
    net.elapsed_position = [f for f in net.dec_feat[1] if f in names].index(features[0])
    net.n_numbers = len(names)
    decoder.calendar = CalendarHead(net.hidden_size, decoder.numeric_conditioning[1], last_day, elapsed_stats, gap_stats, table, log_freq=log_freq, hour_log_freq=hour_log_freq)
    decoder.input_proj = ClockProjection(decoder.input_proj)
    net.__class__ = CalendarNet
    return net


def attach_calendar_matching(net, state, features):
    """Wie attach_calendar, mit den Größen aus einem state_dict; die Werte lädt danach load_state_dict."""
    prefix = "time_decoder.calendar."
    if prefix + "changes" in state:
        table = [np.zeros(len(state[prefix + "changes"]))] * 2
        attach_calendar(net, (state[prefix + "day_out.weight"].shape[0] - 7) // 2 - 3, (0.0, 1.0), (0.0, 1.0), table, features)
    return net


def calendar_setup(seconds, local_hours, days, last_day):
    """Startwerte der Köpfe: log-Häufigkeiten der Klassen und der Stunden (nur Abstände ab 1 Stunde) bei den Trainingsfällen."""
    late = seconds >= SHORT[2]
    cls = np.where(seconds <= SHORT[1], 0, np.where(~late, 1, 2 + np.clip(days, 0, last_day)))
    count = np.bincount(cls.astype(int), minlength=last_day + 3) + 1.0
    hour = np.bincount(local_hours[late].astype(int), minlength=24) + 1.0
    return np.log(count / count.sum()), np.log(hour / hour.sum())


def calendar_trainer(trainer_class, params):
    """Trainer des Originals; gelernt werden nur params (Zeit-Decoder) aus dem Verlust der Kalender-Zeit plus L2 des Zeit-Decoders, Clipping mit Norm 1 wie
    bisher. Die Validierung rechnet denselben Verlust mit den echten vorigen Events (einmal auch vor dem Training)."""

    class CalendarTrainer(trainer_class):
        feature = "event_elapsed_time"
        sums, batches = None, 0

        def _note(self, stats):
            self.sums = {k: self.sums.get(k, 0.0) + v for k, v in stats.items()} if self.sums else dict(stats)
            self.batches += 1

        def _report(self, name):
            if self.batches:
                mean = {k: v / self.batches for k, v in self.sums.items()}
                print(f"Kalender-Zeit {name}: Verlust {mean['klasse'] + mean['kurz'] + mean['stunde']:.4f} (Klasse {mean['klasse']:.4f}, kurz {mean['kurz']:.4f}, Stunde "
                      f"{mean['stunde']:.4f}); Klasse richtig {mean['klasse_richtig']:.3f}, ab 1 Stunde: Tag {mean['tag_richtig']:.3f}, Stunde {mean['stunde_richtig']:.3f} ({self.batches} Batches)", flush=True)
            self.sums, self.batches = None, 0

        def _loss(self, prefixes, suffixes, eos_paddings, prefix_mask, static_inputs):
            outputs = self.model(prefixes=prefixes, static_inputs=static_inputs, suffixes=suffixes, teacher_forcing_ratio=1.0, prefix_mask=prefix_mask)
            weight = torch.ones_like(outputs[1], dtype=torch.float32) if eos_paddings is None else eos_paddings.t()
            loss, stats = self.model.head.loss(*outputs, weight, self.loss_obj)
            self._note(stats)
            return loss

        def train_model(self, **kwargs):
            loader = torch.utils.data.DataLoader(dataset=self.data_val, batch_size=self.mini_batches, shuffle=False, num_workers=4, pin_memory=True)
            self.validation_epoch(loader, **kwargs)
            self.model.train()
            return super().train_model(**kwargs)

        def train_epoch_gradnorm(self, prefixes, suffixes, eos_paddings=None, prefix_mask=None, static_inputs=None):
            loss = self._loss(prefixes, suffixes, eos_paddings, prefix_mask, static_inputs)
            weights, biases = self.model.time_decoder.regularizer()
            total = loss + self.regularization_term * (weights + biases)
            if not torch.isfinite(total):
                raise ValueError(f"Kalender-Zeit: Verlust nicht endlich ({self.sums})")
            self.optimizer.zero_grad()
            for p, g in zip(params, torch.autograd.grad(total, params, allow_unused=True)):
                p.grad = None if g is None else g.detach()
            own = {id(p) for p in self.model.head.short_out.parameters()}
            for group in ([p for p in params if id(p) not in own], [p for p in params if id(p) in own]):
                torch.nn.utils.clip_grad_norm_(group, max_norm=1.0)
            self.optimizer.step()
            if self.batches % 250 == 0:
                print(f"  {time.strftime('%H:%M:%S')} Batch {self.batches}: " + ", ".join(f"{k} {v / self.batches:.4f}" for k, v in self.sums.items()), flush=True)
            return [{}, {self.feature: loss.detach()}], total.detach()

        def validation_epoch(self, val_dataloader, use_statics=False, use_zero_padd_masking=False, use_eos_padd_masking=False):
            self._report("Training")
            self.model.eval()
            size, total, batches = self.suffix_data_split_value, 0.0, 0
            with torch.no_grad():
                for _, cats, nums, eos, zero, cats_static, nums_static, _ in val_dataloader:
                    prefixes, suffixes = ([[x[:, part].to(self.device) for x in kind] for kind in (cats, nums)] for part in (slice(None, -size), slice(-size, None)))
                    total += float(self._loss(prefixes, suffixes, eos[:, -size:].to(self.device) if use_eos_padd_masking else None,
                                              zero[:, :-size].to(self.device) if use_zero_padd_masking else None, self._prepare_static_inputs(cats_static, nums_static) if use_statics else None))
                    batches += 1
            self._report("Validierung")
            self.model.train()
            value = {self.feature: total / max(batches, 1)}
            return {}, {}, value, value, value[self.feature], value[self.feature]

    return CalendarTrainer
