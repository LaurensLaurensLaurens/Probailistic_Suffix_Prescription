"""
Zwei Decoder (2026-11-26, Nutzer: „ja, fang mit den zwei Decodern an“): ein Decoder für die Events, ein eigener für die Zeiten.

Anlass (befunde 11-24 11:55, 11-25): Im gemeinsamen Decoder bestimmt der Zeitverlust die Gradienten (an der Statik-Abbildung Zeit 10,6
gegen Effekt-Übergang 0,21, teils entgegengesetzt). sw0 / Hebel b schneiden den Zeitverlust vom gemeinsamen Teil ab: die Event-Seite
lernt dann den Effekt, aber die Zeitköpfe lesen einen nur noch für Events trainierten Zustand und werden schlechter (Fallzeit-Verlust
1,22 → 2,00, olhb online 0,37 d hinter der Regel). Eingabe-Dropout (ED25 / ED50) bringt Gedächtnis auf der Event-Seite, die gezogenen
Restzeiten driften aber (−0,9 bis −1,7 d). Hier bekommt jede Aufgabe ihren eigenen rekurrenten Zustand:

- Encoder: gemeinsam (Prefix, Fallattribute, Zähler); der Zeit-Decoder bekommt seinen Zustand ohne Gradient (detach), der Encoder lernt
  höchstens über den Event-Verlust (encoder "event") oder gar nicht (encoder "frozen", Standard).
- Event-Decoder (net.decoder): wie bisher, gelernt nur über den Event-Verlust; seine Zeitköpfe werden nicht benutzt (eingefroren).
- Zeit-Decoder (net.time_decoder): eigene Kopie des Decoders beim Anlegen (eigene Embeddings, LSTM, Zähler-Gewichte, Köpfe), gelernt nur
  über den Zeitverlust; seine Event-Köpfe werden nicht benutzt (eingefroren). Er sieht dieselben Eingaben wie der Event-Decoder (voriges
  Event mit seinen Zeiten, Zähler/Uhren) und über die Event-Bedingung der Zeitköpfe (time_on_event) das Event desselben Schritts.
- Ziehen je Schritt: Event-Decoder → Event (Rauschen auf den Logits wie bisher), Zeit-Decoder → Zeiten zu diesem Event, beide Zustände
  rücken mit dem gezogenen Event weiter. Die Zeitköpfe holt draw_cases über net.time_prediction(Event) statt decoder.numeric_prediction.
- Loss Attenuation (attenuierte Kreuzentropie mit T = 30, attenuierter MSE), MC-Dropout-Masken (eigene je Decoder; time_masks_shared
  nur für Prüfungen) und im Decoder gezogene Suffixe mit Event und Zeit je Schritt bleiben (PSP-Invarianten). GradNorm entfällt: die
  beiden Verluste teilen keine lernenden Gewichte mehr; Aufgabengewichte fest (gn_weights wie gesetzt), Clipping je Decoder getrennt.
- Eingabe-Dropout je Decoder: input_dropout (Event-Decoder, wie bisher) und time_input_dropout (Zeit-Decoder, Standard 0).

Angelegt mit attach_time_decoder(net) nach dem Warmstart; das Netz ist danach ein TwoDecoderNet (Unterklasse, gleiche Gewichte und
gleiche Speicherung, Schlüssel time_decoder.* im state_dict). Ohne Training rechnet es mit time_masks_shared genau wie das Ausgangsnetz.
Nur für time_on_event-Modelle ohne Abstandsklassen, ohne decoder_context / static_in_decoder, sequence_loss, remaining_head, head_only.

Zeitklassen im Zeit-Decoder (2026-12-01, Nutzer: „ja, bau die Zeitklassen so um und starte“; psp_model gap_class_head): der Abstand zum
vorigen Event kommt nicht mehr aus einer Normalverteilung, die beim Ziehen bei 0 abgeschnitten wird (v3zdb1: μ je Event richtig, gezogene
Restzeit +5,2 d durch max(0, ·)), sondern zweistufig aus dem Zeit-Decoder: Klasse k (Softmax, Rauschen auf den Logits wie bei den Events)
und darin eine auf die Klasse beschnittene Normalverteilung mit eigenem μ_k, σ_k (in Klassenkoordinaten u = (y − a_k) / (b_k − a_k)).
- Grenzen (gap_class_edges, feste Regel aus den Abständen der Trainingsfälle, generisch): 0 | 1 min | 1 h | 1 d nach Anzahl (dort liegen
  82 % der Schritte, 0,3 % der Zeit), darüber Grenzen gleicher Zeitmasse (dort entsteht die Restzeit), oben geschlossen bei einem hohen
  Quantil (befunde 22:45 / 22:55: eine offene oberste Klasse würde gleichverteilt bis zum Maximum ziehen).
- Kopf (GapClassHead am Zeit-Decoder): [Zustand des Zeit-Decoders, Einbettung des Events desselben Schritts] → ReLU → je Klasse Logit,
  log-Varianz des Logits, μ_k, log σ²_k. Das Event des Schritts kommt wie bei time_on_event im Training vom Ziel, beim Ziehen vom gezogenen.
- Verlust (gap_class_loss) = exakte Likelihood der Mischung: attenuierte Kreuzentropie der echten Klasse (wie die Events, T = 30) + NLL des
  echten u in der beschnittenen Normalverteilung seiner Klasse (Kendall-Form mit Normierung, β-NLL wie loss_obj.beta_nll). Er ersetzt den
  Verlust des Abstands-Kopfs; der Kopf der Zeit seit Fallbeginn bleibt wie bisher (nur zurückgeführt wird beim Ziehen die Summe der Abstände).
- Loss Attenuation (Logit-Rauschen der Klasse, σ_k je Klasse), MC-Dropout-Masken und im Decoder gezogene Suffixe mit Event und Zeit je
  Schritt bleiben (PSP-Invarianten). Nicht mit sequence_loss (two_decoder_sequence_draws zieht Normalabstände).
"""
import copy
import math
import os
import sys

import numpy as np
import torch
from torch import nn

PSP_SRC = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "probabilistic_suffix_prediction_U-ED-LSTM", "src"))
if PSP_SRC not in sys.path:
    sys.path.insert(0, PSP_SRC)
from model.dropout_uncertainty_enc_dec_LSTM.dropout_uncertainty_model import DropoutUncertaintyEncoderDecoderLSTM  # noqa: E402

ENCODER_MODES = ("frozen", "event", "time_only", "static_map")  # time_only (26.11.): nur der Zeit-Decoder lernt; static_map (27.11., sw0-Rezept
# im einzelnen Netz): nur die Abbildung der Fallmerkmale im Event-Decoder lernt, nur über den Event-Verlust, alles andere eingefroren


def attach_time_decoder(net, shared_masks=False):
    """Zeit-Decoder als Kopie des Decoders anlegen; net wird zum TwoDecoderNet (in place, gibt net zurück)."""
    if getattr(net, "time_decoder", None) is not None:
        raise ValueError("zwei Decoder: das Netz hat schon einen Zeit-Decoder")
    decoder = net.decoder
    if not isinstance(decoder.input_proj, nn.Linear):
        raise ValueError("zwei Decoder: nicht mit decoder_context / static_in_decoder (umhüllte Eingangsprojektion)")
    if getattr(decoder, "categorical_conditioning", None) is not None:
        raise ValueError("zwei Decoder: nicht mit Abstandsklassen (categorical_conditioning)")
    if getattr(decoder, "numeric_conditioning", None) is None:
        raise ValueError("zwei Decoder: nur mit time_on_event (Zeitköpfe sehen das Event desselben Schritts)")
    if getattr(net, "remaining_head", None) is not None:
        raise ValueError("zwei Decoder: nicht mit remaining_head")
    net.time_decoder = copy.deepcopy(decoder)  # eigene Embeddings, LSTM-Zellen, Zähler-Gewichte, Köpfe (ggf. Masken-Vektor)
    net.__class__ = TwoDecoderNet
    net.time_masks_shared = bool(shared_masks)
    net.time_input_dropout = 0.0
    return net


def attach_matching(net, state_keys):
    """Zeit-Decoder passend zu einem gespeicherten state_dict anlegen (Checkpoint / Warmstart): Masken-Vektor des Zeit-Decoders
    genau dann, wenn er dort steht (die Kopie übernimmt sonst den des Event-Decoders); Zeitklassen-Kopf, wenn er dort steht."""
    attach_time_decoder(net)
    has_vector = "time_decoder.input_mask_vector" in state_keys
    if has_vector and getattr(net.time_decoder, "input_mask_vector", None) is None:
        net.time_decoder.add_input_dropout()
    if not has_vector and getattr(net.time_decoder, "input_mask_vector", None) is not None:
        del net.time_decoder.input_mask_vector
    prefix = "time_decoder.gap_class_head."
    if prefix + "edges_seconds" in state_keys:  # 2026-12-01 Zeitklassen: Größen aus dem state_dict, Werte lädt load_state_dict
        edges = state_keys[prefix + "edges_seconds"]
        embedding = state_keys[prefix + "embedding.weight"]
        hidden = state_keys[prefix + "hidden.weight"]
        net.time_decoder.gap_class_head = GapClassHead(hidden.shape[1] - embedding.shape[1], embedding.shape[0],
                                                       np.zeros(len(edges)), np.zeros(len(edges)), embedding=embedding.shape[1],
                                                       width=hidden.shape[0])
    return net


# ---------------------------------------------------------------- Zeitklassen (2026-12-01, siehe Modulbeschreibung)
GAP_SHORT_EDGES = (60.0, 3600.0, 86400.0)  # 1 min, 1 h, 1 d: Grenzen nach Anzahl (kurze Abstände)
GAP_LONG_CLASSES = 8  # Klassen gleicher Zeitmasse über alle Abstände > 1 min (davon zählen nur Grenzen > 1 d)
GAP_TOP_QUANTILE = 0.999  # Obergrenze der obersten Klasse (längere Abstände zählen als diese Grenze)
GAP_HEAD_EMBEDDING = 32  # Einbettung des Events im Klassenkopf


def gap_class_edges(seconds, long_classes=GAP_LONG_CLASSES, top_quantile=GAP_TOP_QUANTILE):
    """Klassengrenzen in Sekunden (aufsteigend, erste 0, letzte = Obergrenze) aus den Abständen der Trainingsfälle: 0 | 1 min | 1 h | 1 d,
    darüber Grenzen gleicher Zeitmasse (long_classes Klassen über die Abstände > 1 min, nur Grenzen > 1 d, mindestens 1 % auseinander),
    oben geschlossen beim top_quantile aller Abstände (mindestens 1 % über der letzten Grenze)."""
    s = np.asarray(seconds, dtype=float)
    s = s[np.isfinite(s) & (s >= 0)]
    positive = np.sort(s[s > GAP_SHORT_EDGES[0]])
    if len(positive) == 0:
        raise ValueError("Zeitklassen: keine Abstände über 1 Minute")
    mass = np.cumsum(positive) / positive.sum()
    edges = [0.0, *GAP_SHORT_EDGES]
    for q in np.arange(1, int(long_classes)) / int(long_classes):
        edge = float(positive[min(int(np.searchsorted(mass, q)), len(positive) - 1)])
        if edge > edges[-1] * 1.01:
            edges.append(edge)
    top = float(np.quantile(s, float(top_quantile)))
    edges.append(max(top, edges[-1] * 1.01))
    return np.asarray(edges, dtype=float)


class GapClassHead(nn.Module):
    """Zeitklassen-Kopf des Zeit-Decoders: (Zustand, Event des Schritts) → je Klasse Logit, log-Varianz des Logits, μ_k, log σ²_k
    (μ, σ in Klassenkoordinaten u ∈ [0, 1]). Grenzen als Puffer (Sekunden und kodiert wie der Abstand im Loader)."""

    def __init__(self, hidden_size, n_events, edges_seconds, edges_scaled, embedding=GAP_HEAD_EMBEDDING, width=None, class_log_freq=None):
        super().__init__()
        k = len(edges_seconds) - 1
        width = int(width or hidden_size)
        self.n_classes = k
        self.embedding = nn.Embedding(int(n_events), int(embedding))
        self.hidden = nn.Linear(int(hidden_size) + int(embedding), width)
        self.out = nn.Linear(width, 4 * k)
        nn.init.zeros_(self.out.weight)  # Anfang: je Klasse die Startwerte unten, unabhängig von Zustand und Event
        with torch.no_grad():
            bias = torch.zeros(4 * k)
            if class_log_freq is not None:
                bias[:k] = torch.as_tensor(np.asarray(class_log_freq, dtype=float), dtype=torch.float32)  # Häufigkeiten der Klassen
            bias[k:2 * k] = -4.0  # wenig Rauschen auf den Logits
            bias[2 * k:3 * k] = 0.5  # μ in der Klassenmitte
            bias[3 * k:] = math.log(0.25)  # σ 0,5: fast flach in der Klasse
            self.out.bias.copy_(bias)
        self.register_buffer("edges_seconds", torch.as_tensor(np.asarray(edges_seconds, dtype=float), dtype=torch.float64))
        self.register_buffer("edges_scaled", torch.as_tensor(np.asarray(edges_scaled, dtype=float), dtype=torch.float32))

    def forward(self, hidden, event_ids):
        h = hidden.reshape(-1, hidden.shape[-1])
        e = self.embedding(event_ids.long().reshape(-1).to(h.device))
        o = self.out(torch.relu(self.hidden(torch.cat([h, e], dim=-1))))
        k = self.n_classes
        return {"logits": o[:, :k], "logit_logvar": o[:, k:2 * k], "mu": o[:, 2 * k:3 * k], "logvar": o[:, 3 * k:]}


def attach_gap_class_head(net, edges_seconds, scaler, class_log_freq=None):
    """Zeitklassen-Kopf an den Zeit-Decoder hängen (nach attach_time_decoder, vor dem Optimierer). scaler: linearer Standardisierer des
    Abstands (Loader); die Grenzen werden damit kodiert wie die Ziele im Training."""
    if getattr(net, "time_decoder", None) is None:
        raise ValueError("Zeitklassen: nur mit zwei Decodern")
    if getattr(net.time_decoder, "gap_class_head", None) is not None:
        raise ValueError("Zeitklassen: der Zeit-Decoder hat schon einen Klassenkopf")
    if not (hasattr(scaler, "mean_") and hasattr(scaler, "scale_")):
        raise ValueError("Zeitklassen: der Abstand muss linear standardisiert sein (ohne log_gaps)")
    numeric = getattr(net.time_decoder, "numeric_conditioning", None)
    if numeric is None:
        raise ValueError("Zeitklassen: nur mit time_on_event")
    edges_seconds = np.asarray(edges_seconds, dtype=float)
    edges_scaled = (edges_seconds - float(scaler.mean_[0])) / float(scaler.scale_[0])
    net.time_decoder.gap_class_head = GapClassHead(net.hidden_size, numeric[1], edges_seconds, edges_scaled, class_log_freq=class_log_freq)
    return net.time_decoder.gap_class_head


def gap_class_head(net):
    """Der Zeitklassen-Kopf des Netzes oder None."""
    return getattr(getattr(net, "time_decoder", None), "gap_class_head", None)


def _log_diff_ndtr(a, b):
    """log(Φ(b) − Φ(a)) für a < b, stabil auch weit im Schwanz (Spiegelung, wenn beide über 0 liegen)."""
    flip = a > 0
    lo, hi = torch.where(flip, -b, a), torch.where(flip, -a, b)
    log_hi, log_lo = torch.special.log_ndtr(hi), torch.special.log_ndtr(lo)
    return log_hi + torch.log1p(-torch.exp(torch.clamp(log_lo - log_hi, max=-1e-6)))


def gap_class_targets(targets, edges_scaled):
    """Klasse (Index) und Klassenkoordinate u ∈ [0, 1] je kodiertem Abstand; außerhalb [erste, letzte Grenze] auf die Grenze gesetzt.
    Klasse k: a_k < y ≤ b_k (die erste Klasse schließt 0 ein)."""
    edges = edges_scaled.to(device=targets.device, dtype=targets.dtype)
    y = targets.clamp(min=edges[0], max=edges[-1])
    cls = torch.bucketize(y.contiguous(), edges[1:-1].contiguous())
    a, b = edges[cls], edges[cls + 1]
    return cls, ((y - a) / (b - a)).clamp(0.0, 1.0)


def gap_class_loss(outputs, targets, eos_paddings, edges_scaled, loss_obj, T=30):
    """Verlust der Zeitklassen: attenuierte Kreuzentropie der echten Klasse + NLL von u in der beschnittenen Normalverteilung der echten
    Klasse (½((u − μ)²/σ² + log σ²) + log(Φ((1 − μ)/σ) − Φ(−μ/σ)), log σ² auf −6 … 6 geklemmt wie beim attenuierten MSE, mal
    stop_grad(σ^(2β)) bei β-NLL). outputs: Schritte x Batch x K; targets: Batch x Schritte (kodierter Abstand). Gibt (Verlust, Kennzahlen)."""
    cls, u = gap_class_targets(targets, edges_scaled)
    ce = loss_obj.loss_attenuation_cross_entropy(pred_logits=outputs["logits"], pred_logvars=outputs["logit_logvar"], T=T, targets=cls,
                                                 eos_paddings=eos_paddings)
    index = cls.t().unsqueeze(-1)
    mu = outputs["mu"].gather(-1, index).squeeze(-1)
    logvar = outputs["logvar"].gather(-1, index).squeeze(-1).clamp(min=-6.0, max=6.0)
    sigma = torch.exp(0.5 * logvar)
    z = (u.t().to(mu.dtype) - mu) / sigma
    nll = 0.5 * (z ** 2 + logvar) + _log_diff_ndtr(-mu / sigma, (1.0 - mu) / sigma)
    beta = float(getattr(loss_obj, "beta_nll", 0.0) or 0.0)
    if beta:
        nll = nll * torch.exp(beta * logvar).detach()
    within = loss_obj._reduce_loss(nll.t(), eos_paddings)
    with torch.no_grad():
        hit = (outputs["logits"].argmax(dim=-1).t() == cls).to(mu.dtype)
        valid = torch.ones_like(hit) if eos_paddings is None else eos_paddings.to(hit.dtype)
        accuracy = (hit * valid).sum() / valid.sum().clamp(min=1.0)
    return ce + within, {"ce": float(ce.detach()), "within": float(within.detach()), "accuracy": float(accuracy)}


def draw_gap_class_seconds(outputs, edges_seconds, noise=True, uniforms=None):
    """Abstände in Sekunden aus dem Klassenkopf (outputs: Zeilen x K, ohne Gradient): Klasse aus der Softmax der (bei noise verrauschten)
    Logits, darin u aus der beschnittenen Normalverteilung (Umkehrfunktion). uniforms (keyed_noise): {"noise": Zeilen x K, "gumbel":
    Zeilen x K, "within": Zeilen} gleichverteilte Zahlen in (0, 1); sonst der torch-Zufallsstrom. Gibt (Sekunden, Klassen) als numpy."""
    from scipy.stats import truncnorm
    logits = outputs["logits"].detach().double().cpu()
    rows = logits.shape[0]
    if noise:
        std = torch.exp(0.5 * outputs["logit_logvar"].detach().double().cpu().clamp(min=-6.0, max=6.0))
        eps = torch.randn_like(logits) if uniforms is None else torch.special.ndtri(torch.as_tensor(uniforms["noise"], dtype=torch.float64))
        logits = logits + std * eps
    if uniforms is None:
        cls = torch.multinomial(torch.softmax(logits, dim=-1), 1).reshape(-1)
        p = torch.rand(rows, dtype=torch.float64).numpy()
    else:
        gumbel = torch.as_tensor(uniforms["gumbel"], dtype=torch.float64)
        cls = (logits - torch.log(-torch.log(gumbel))).argmax(dim=-1)
        p = np.asarray(uniforms["within"], dtype=float).reshape(-1)
    index = cls.reshape(-1, 1)
    mu = outputs["mu"].detach().double().cpu().gather(-1, index).reshape(-1).numpy()
    sigma = torch.exp(0.5 * outputs["logvar"].detach().double().cpu().gather(-1, index).reshape(-1).clamp(min=-6.0, max=6.0)).numpy()
    with np.errstate(divide="ignore", invalid="ignore", over="ignore"):
        z = truncnorm.ppf(p, -mu / sigma, (1.0 - mu) / sigma)
        u = np.where(np.isfinite(z), mu + sigma * z, np.clip(mu, 0.0, 1.0))
    u = np.clip(u, 0.0, 1.0)
    edges = edges_seconds.detach().cpu().numpy().astype(float) if torch.is_tensor(edges_seconds) else np.asarray(edges_seconds, dtype=float)
    c = cls.numpy()
    return edges[c] + u * (edges[c + 1] - edges[c]), c


def _merge(event_preds, time_preds):
    """[Mittel, log-Varianzen] je [kategorial, Zahlen]: Events vom Event-Decoder, Zahlen vom Zeit-Decoder."""
    (event_means, event_vars), (time_means, time_vars) = event_preds, time_preds
    return [[event_means[0], time_means[1]], [event_vars[0], time_vars[1]]]


class TwoDecoderNet(DropoutUncertaintyEncoderDecoderLSTM):
    """Encoder-Decoder-LSTM mit getrenntem Zeit-Decoder (siehe Modulbeschreibung). Nur über attach_time_decoder anlegen."""

    def __getstate__(self):
        state = dict(self.__dict__)
        state.pop("_inference_time_hidden", None)  # Zustand der letzten Ziehung
        state.pop("_gap_class_outputs", None)  # Zeitklassen: Ausgaben des letzten Batches (mit Graph)
        return state

    def _time_input_dropout_mask(self, reference):
        rate = float(getattr(self, "time_input_dropout", 0.0) or 0.0)
        if rate <= 0.0:
            return None
        if getattr(self.time_decoder, "input_mask_vector", None) is None:
            raise ValueError("time_input_dropout: der Zeit-Decoder hat keinen Masken-Vektor (add_input_dropout fehlt)")
        return torch.rand(reference.shape[0], device=reference.device) < rate

    def _time_masks(self, event_masks):
        return event_masks if getattr(self, "time_masks_shared", False) else None

    def _feedback(self, event_preds, hidden_event, hidden_time, pred_index=None, suffix=None):
        """Wie __transform_pred_into_next_event des Originals (Zweig numeric_conditioning): Event = argmax des Event-Decoders,
        Zeiten aus dem Zeit-Decoder zu diesem Event; im Training (pred_index ≥ 1) mindestens die Zeiten des vorigen echten Events."""
        cat_means = event_preds[0][0]
        event_ids = cat_means[f"{self.numeric_conditioning}_mean"].argmax(dim=-1)
        num_means, _ = self.time_decoder.numeric_prediction(hidden_time[0], event_ids)
        cats = [torch.argmax(tensor, dim=1).unsqueeze(1) for tensor in cat_means.values()]
        nums = list(num_means.values())
        if pred_index is not None and pred_index != 0:
            previous = [suffix[1][i][:, pred_index - 1:pred_index] for i in self.data_indices_dec[1]]
            nums = [torch.max(previous[i], nums[i]) for i in range(len(previous))]
        return [cats, nums]

    def forward(self, prefixes, static_inputs=None, suffixes=None, teacher_forcing_ratio=0.0, prefix_mask=None):
        """Wie das Original (Training mit Teacher Forcing je Schritt, Validierung mit argmax-Rückführung), mit beiden Decodern."""
        training = self.training and suffixes is not None
        validation = not self.training and suffixes is not None
        if not (training or validation):
            raise ValueError("TwoDecoderNet.forward braucht suffixes (Ziehen über inference)")
        h_enc, c_enc = self.encoder(input=prefixes, static_inputs=static_inputs, mask=prefix_mask)
        hidden_event, hidden_time = (h_enc, c_enc), (h_enc.detach(), c_enc.detach())
        cat_prefixes, num_prefixes = prefixes
        sos_event = [[t[:, -1:] for t in cat_prefixes], [t[:, -1:] for t in num_prefixes]]
        counts = self._state_of_prefix(cat_prefixes, num_prefixes)
        steps = []
        head = gap_class_head(self)  # 2026-12-01 Zeitklassen: je Schritt der Klassenkopf zum Event des Schritts (Ziel)
        head_steps = []
        for t in range(self.seq_len_pred):
            condition = self._decoder_condition(suffixes, t)
            if t == 0:
                kwargs = self._count_kwargs(counts)
                event_preds, hidden_event, z_event = self.decoder(input=sos_event, hx=hidden_event, z=None, pred=False, **condition, **kwargs)
                time_preds, hidden_time, z_time = self.time_decoder(input=sos_event, hx=hidden_time, z=self._time_masks(z_event),
                                                                    pred=False, **condition, **kwargs)
            elif training and torch.rand(1).item() < teacher_forcing_ratio:
                event = [[x[:, t - 1:t] for x in suffixes[0]], [x[:, t - 1:t] for x in suffixes[1]]]
                masked_event = self._input_dropout_mask(event[0][0])
                masked_time = self._time_input_dropout_mask(event[0][0])
                before = counts
                if counts is not None:
                    counts = self._advance(counts, suffixes[0][self.count_index][:, t - 1:t],
                                           suffixes[1][self.clock_index][:, t - 1:t] if self._clocking() else None)
                event_preds, hidden_event, _ = self.decoder(
                    input=event, hx=hidden_event, z=z_event, pred=False, **condition, **self._masked_count_kwargs(masked_event, before, counts),
                    **({} if masked_event is None else {"input_mask": masked_event}))
                time_preds, hidden_time, _ = self.time_decoder(
                    input=event, hx=hidden_time, z=z_time, pred=False, **condition, **self._masked_count_kwargs(masked_time, before, counts),
                    **({} if masked_time is None else {"input_mask": masked_time}))
            else:
                last = self._feedback(event_preds, hidden_event, hidden_time, pred_index=t if training else None,
                                      suffix=suffixes if training else None)
                if counts is not None:
                    counts = self._advance(counts, last[0][self.count_dec_position],
                                           last[1][self.clock_dec_position] if self._clocking() else None)
                kwargs = self._count_kwargs(counts)
                event_preds, hidden_event, _ = self.decoder(input=last, hx=hidden_event, z=z_event, pred=True, **condition, **kwargs)
                time_preds, hidden_time, _ = self.time_decoder(input=last, hx=hidden_time, z=z_time, pred=True, **condition, **kwargs)
            steps.append(_merge(event_preds, time_preds))
            if head is not None:
                head_steps.append(head(hidden_time[0], condition["num_condition_event"]))
        if head is not None:  # Schritte x Batch x Klassen; der Trainer liest sie für gap_class_loss
            self._gap_class_outputs = {key: torch.stack([step[key] for step in head_steps], dim=0) for key in head_steps[0]}
        cat_outputs, num_outputs = self.output_sizes
        predictions = [{}, {}]
        for kind, outputs in ((0, cat_outputs), (1, num_outputs)):
            for key in outputs:
                for position, suffix in ((0, "mean"), (1, "var")):
                    predictions[kind][f"{key}_{suffix}"] = torch.stack([step[position][kind][f"{key}_{suffix}"] for step in steps], dim=0)
        return predictions, hidden_event, self.seq_len_pred, self.output_feature_indeces

    def inference(self, prefix=None, static_inputs=None, mask=None, last_event=None, hx=None, z=None):
        """Wie das Original; der Zustand des Zeit-Decoders bleibt zwischen den Aufrufen einer Ziehung am Netz (wie die Zähler).
        Die Zahlen-Ausgaben in den Vorhersagen kommen vom Zeit-Decoder (argmax-Event); draw_cases holt sie zum gezogenen Event
        über time_prediction."""
        with torch.no_grad():
            if prefix is not None:
                h_enc, c_enc = self.encoder(input=prefix, static_inputs=static_inputs, mask=mask)
                cat_prefixes, num_prefixes = prefix
                sos_event = [[t[:, -1:] for t in cat_prefixes], [t[:, -1:] for t in num_prefixes]]
                counts = None
                if self._counting():
                    counts = self._state_of_prefix(cat_prefixes, num_prefixes)
                    self._inference_counts = counts
                kwargs = self._count_kwargs(counts)
                event_preds, hidden_event, z_event = self.decoder(input=sos_event, hx=(h_enc, c_enc), z=None, pred=False, **kwargs)
                time_preds, hidden_time, _ = self.time_decoder(input=sos_event, hx=(h_enc, c_enc), z=self._time_masks(z_event),
                                                               pred=False, **kwargs)
                self._inference_time_hidden = hidden_time
                return _merge(event_preds, time_preds), hidden_event, z_event
            counts = None
            if self._counting():
                counts = self._advance(self._inference_counts, last_event[0][self.count_dec_position],
                                       last_event[1][self.clock_dec_position] if self._clocking() else None)
                self._inference_counts = counts
            kwargs = self._count_kwargs(counts)
            event_preds, hidden_event, z_event = self.decoder(input=last_event, hx=hx, z=z, pred=True, **kwargs)
            time_preds, hidden_time, _ = self.time_decoder(input=last_event, hx=self._inference_time_hidden, z=self._time_masks(z_event),
                                                           pred=True, **kwargs)
            self._inference_time_hidden = hidden_time
            return _merge(event_preds, time_preds), hidden_event

    def time_prediction(self, event_ids):
        """Zeitköpfe des Zeit-Decoders zum gezogenen Event (Zustand des letzten inference-Aufrufs): (Mittel, log-Varianzen)."""
        with torch.no_grad():
            return self.time_decoder.numeric_prediction(self._inference_time_hidden[0], event_ids)

    def gap_class_prediction(self, event_ids):
        """Zeitklassen-Kopf zum gezogenen Event (Zustand des letzten inference-Aufrufs): Ausgaben je Zeile (siehe GapClassHead)."""
        with torch.no_grad():
            return self.time_decoder.gap_class_head(self._inference_time_hidden[0], event_ids)


def time_heads(net, hidden, event_ids):
    """Für draw_cases / _keyed_draw: Zeitköpfe zum gezogenen Event, mit zwei Decodern aus dem Zeit-Decoder."""
    if getattr(net, "time_decoder", None) is not None:
        return net.time_prediction(event_ids)
    return net.decoder.numeric_prediction(hidden[0], event_ids)


def _output_parameters(decoder, kind):
    """Gewichte der Köpfe einer Art (0 Events, 1 Zahlen samt Event-Bedingung der Zeiten)."""
    params = [p for key in decoder.output_sizes[kind] for suffix in ("mean", "var") for p in decoder.output_layers[f"{key}_{suffix}"].parameters()]
    if kind == 1:
        for name in ("num_condition_embedding", "num_condition_weights", "num_event_offsets", "num_event_slopes"):
            module = getattr(decoder, name, None)
            if isinstance(module, nn.Module):
                params += list(module.parameters())
    return params


def two_decoder_groups(net, learning_rate, encoder="frozen"):
    """Parametergruppen: Event-Decoder ohne Zeitköpfe (+ Encoder bei encoder "event") / Zeit-Decoder ohne Event-Köpfe; alles
    andere eingefroren. Gibt (Gruppen für den Optimierer, (Event-Gewichte, Zeit-Gewichte)) zurück."""
    if encoder not in ENCODER_MODES:
        raise ValueError(f"zwei Decoder: encoder muss einer von {ENCODER_MODES} sein")
    unused_event = {id(p) for p in _output_parameters(net.decoder, 1)}
    unused_time = {id(p) for p in _output_parameters(net.time_decoder, 0)}
    event = [p for p in net.decoder.parameters() if id(p) not in unused_event] if encoder != "time_only" else []
    if encoder == "event":
        event += [p for p in net.encoder.parameters()]
    time = [p for p in net.time_decoder.parameters() if id(p) not in unused_time]
    if encoder == "static_map":  # 2026-11-27 sw0-Rezept: nur die Statik-Abbildung des Event-Decoders, kein Zeit-Teil
        projection = getattr(net.decoder.input_proj, "static_projection", None)
        if projection is None:
            raise ValueError("zwei Decoder static_map: der Event-Decoder hat keine Statik-Abbildung (static_in_decoder)")
        event, time = list(projection.parameters()), []
        # 2026-11-29 static_interaction: die nichtlineare Abbildung [Fallmerkmale, letztes Event] lernt im selben Modus mit
        event += [p for n, p in net.decoder.input_proj.named_parameters() if n.startswith("interaction_")]
    if len({id(p) for p in event + time}) != len(event) + len(time):
        raise ValueError("zwei Decoder: Gewichte doppelt zugeordnet")
    for parameter in net.parameters():
        parameter.requires_grad_(False)
    for parameter in event + time:
        parameter.requires_grad_(True)
    lr = float(learning_rate)
    print(f"PSP zwei Decoder: Event-Verlust → {sum(p.numel() for p in event):,} Gewichte ({'keine, time_only' if encoder == 'time_only' else 'Event-Decoder'}"
          f"{' + Encoder' if encoder == 'event' else ''}), Zeitverlust → {sum(p.numel() for p in time):,} Gewichte (Zeit-Decoder), "
          f"eingefroren {sum(p.numel() for p in net.parameters() if not p.requires_grad):,}; Lernrate {lr}", flush=True)
    return [g for g in ({"params": event, "lr": lr}, {"params": time, "lr": lr}) if g["params"]], (event, time)


def two_decoder_sequence_draws(net, prefixes, static_inputs, prefix_mask, settings, trace=False):
    """
    Suffix-Verlust mit zwei Decodern (2026-11-26, Nutzer: „Probiere das schon mal“): wie psp_model._sequence_draws je Zeile
    settings["draws"] frei gezogene Restzeiten in Tagen (Zeilen x draws), aber Events aus dem Event-Decoder ohne Gradient (Encoder und
    Event-Decoder laufen unter no_grad) und Zeiten aus den Köpfen des Zeit-Decoders zum gezogenen Event, Mittel + σ·z mit Gradient.
    Der Gradient des Verlusts erreicht damit nur den Zeit-Decoder (Köpfe und LSTM über seine Zustände); die gezogenen Werte gehen wie
    beim Ziehen ohne Gradient in beide Decoder zurück, neue Dropout-Masken in jedem Schritt (z=None wie dort).
    """
    from prescriptive.estimators.psp_model import ACTIVITY, DAY, TIME_COLUMNS
    if gap_class_head(net) is not None:
        raise ValueError("Suffix-Verlust (zwei Decoder): nicht mit Zeitklassen (zieht Normalabstände)")
    draws = int(settings["draws"])

    def repeat(tensor):
        return tensor.repeat_interleave(draws, dim=0) if torch.is_tensor(tensor) else tensor

    cats, nums = [repeat(t) for t in prefixes[0]], [repeat(t) for t in prefixes[1]]
    static = None if static_inputs is None else tuple(repeat(t) for t in static_inputs)
    mask = repeat(prefix_mask)
    rows, device = cats[0].shape[0], cats[0].device
    names = list(TIME_COLUMNS[:2])
    if list(net.output_sizes[0]) != [ACTIVITY] or set(net.output_sizes[1]) != set(names):
        raise ValueError("Suffix-Verlust (zwei Decoder): nur mit der Aktivität als einziger kategorialer und den beiden Zeiten als Zahlen-Ausgabe")
    lengths = mask.reshape(rows, -1).sum(dim=1) if mask is not None else torch.full((rows,), cats[0].shape[1], device=device)
    steps = (settings["window"] - settings["suffix"] - lengths + 1).clamp(min=1, max=int(settings["max_steps"]))
    first = [[t[:, -1:] for t in cats], [t[:, -1:] for t in nums]]
    with torch.no_grad():
        h, c = net.encoder(input=[cats, nums], static_inputs=static, mask=mask)
        counts = net._state_of_prefix(cats, nums)
        preds_e, hidden_e, _ = net.decoder(input=first, hx=(h, c), z=None, pred=False, **net._count_kwargs(counts))
    _, hidden_t, _ = net.time_decoder(input=first, hx=(h.detach(), c.detach()), z=None, pred=False, **net._count_kwargs(counts))
    total = torch.zeros(rows, device=device)
    done = torch.zeros(rows, dtype=torch.bool, device=device)
    gap = names.index(TIME_COLUMNS[1])
    milestones = int(settings.get("n_activities", 0)) if settings.get("milestones") else 0
    if milestones:  # 2026-11-27: Tage bis zum ersten Auftreten jeder Aktivität (NaN = nicht gezogen), mit Gradient über die Zeiten
        token_act = torch.as_tensor(settings["activity_of_token"], device=device)
        first = torch.full((rows, milestones), float("nan"), device=device)
        seen = torch.zeros((rows, milestones), dtype=torch.bool, device=device)
    traced = [] if trace else None  # nur für Prüfungen: je Schritt (Event, Zeit seit Prefix-Ende, beendet)
    for step in range(int(steps.max())):
        with torch.no_grad():  # Event wie psp_model._sequence_draws (verrauschte Logits, Softmax), aus dem Event-Decoder
            logits = preds_e[0][0][ACTIVITY + "_mean"].reshape(rows, -1)
            std = torch.exp(0.5 * torch.clamp(preds_e[1][0][ACTIVITY + "_var"].reshape(rows, -1), min=-6.0, max=6.0))
            event = torch.multinomial(torch.softmax(torch.normal(logits, std), dim=-1), 1).reshape(-1)
        done = done | (event == settings["eos_id"]) | (step >= steps)
        if bool(done.all()):
            break
        means, logvars = net.time_decoder.numeric_prediction(hidden_t[0], event)
        values = [means[name + "_mean"].reshape(-1) + torch.exp(0.5 * logvars[name + "_var"].reshape(-1)) * torch.randn(rows, device=device)
                  for name in names]
        days = (values[gap] * settings["gap_scale"] + settings["gap_mean"]) / DAY
        total = total + torch.relu(days) * (~done).to(days.dtype)
        if traced is not None:
            traced.append((event.detach().clone(), total.detach().clone(), done.detach().clone()))
        if milestones:
            act = token_act[event.clamp(min=0, max=len(token_act) - 1)]
            new = (torch.nn.functional.one_hot(act.clamp(min=0), milestones).bool() & (act >= 0).unsqueeze(1)
                   & ~seen & ~done.unsqueeze(1))
            first = torch.where(new, total.unsqueeze(1).expand(-1, milestones), first)
            seen = seen | new
        last = [[event.reshape(rows, 1)], [value.detach().reshape(rows, 1) for value in values]]
        if counts is not None:
            counts = net._advance(counts, last[0][net.count_dec_position], last[1][net.clock_dec_position] if net._clocking() else None)
        with torch.no_grad():
            preds_e, hidden_e, _ = net.decoder(input=last, hx=hidden_e, z=None, pred=True, **net._count_kwargs(counts))
        _, hidden_t, _ = net.time_decoder(input=last, hx=hidden_t, z=None, pred=True, **net._count_kwargs(counts))
    if trace:
        return total.reshape(-1, draws), (first.reshape(-1, draws, milestones) if milestones else None), traced
    if milestones:
        return total.reshape(-1, draws), first.reshape(-1, draws, milestones)
    return total.reshape(-1, draws)


def milestone_crps(first, real, min_draws=2):
    """
    Meilenstein-Verlust: fairer CRPS je (Prefix, Aktivität) der gezogenen Tage bis zum ersten Auftreten (first: Prefixe x Ziehungen x
    Aktivitäten, NaN = nicht gezogen) gegen die echten (real: Prefixe x Aktivitäten, −1 = tritt nicht auf), nur über die Ziehungen mit
    Auftreten und nur, wo die Aktivität echt auftritt und mindestens min_draws Ziehungen sie haben. Gibt (Mittel, Zahl der Paare) zurück.
    """
    valid = ~torch.isnan(first)
    n = valid.sum(dim=1).float()  # Prefixe x Aktivitäten
    use = (real >= 0) & (n >= min_draws)
    if not bool(use.any()):
        return first.new_zeros(()), 0
    x = torch.where(valid, first, torch.zeros_like(first))
    term1 = ((x - real.unsqueeze(1)).abs() * valid).sum(dim=1) / n.clamp(min=1)
    pair = valid.unsqueeze(1) & valid.unsqueeze(2)  # Prefixe x Ziehungen x Ziehungen x Aktivitäten
    spread = ((x.unsqueeze(1) - x.unsqueeze(2)).abs() * pair).sum(dim=(1, 2)) / (2 * n * (n - 1)).clamp(min=1)
    value = (term1 - spread)[use]
    return value.mean(), int(use.sum())


def step_weight_grid(prefix_cats, targets, settings):
    """step_weights (2026-12-01, Hebel 2): Gewicht je Decoder-Schritt (Zeilen x Schritte) aus der Tabelle settings["table"]
    [Entscheidungs-Event, Option, voriges Event]. Entscheidung und Option = die letzten beiden Prefix-Events der Aktivitätsspalte
    settings["act"] (Wahlpunkt-Proben enden am Options-Event, davor das Entscheidungs-Event); voriges Event = beim ersten Schritt die
    Option, danach das wahre vorige Event (Teacher Forcing). Hängt nur vom Kontext ab, nicht vom Ziel des Schritts: das Optimum jedes
    Schritts bleibt die wahre bedingte Verteilung. Unbekannte Kontexte (nicht in der Tabelle): Gewicht 1."""
    table = settings["table"].to(targets.device)
    act = prefix_cats[settings["act"]].long().to(targets.device)
    decision, option = act[:, -2], act[:, -1]
    previous = torch.cat([option.unsqueeze(1), targets[:, :-1]], dim=1)
    size = table.shape[0]
    inside = (previous >= 0) & (previous < size) & (decision >= 0).unsqueeze(1) & (decision < size).unsqueeze(1)
    clip = lambda x: x.clamp(0, size - 1)  # noqa: E731
    grid = table[clip(decision).unsqueeze(1).expand_as(previous), clip(option).unsqueeze(1).expand_as(previous), clip(previous)]
    return torch.where(inside, grid, torch.ones_like(grid))


def weighted_attenuated_ce(pred_logits, pred_logvars, T, targets, eos_paddings, weights):
    """Wie Loss.loss_attenuation_cross_entropy (Klemme der log-Varianz −6 … 6, T verrauschte Logits, Mittel der Kreuzentropie), nur die
    Reduktion gewichtet: Σ w · L / Σ w über die gültigen Schritte (eos_paddings). Mit w ≡ 1 dieselbe Zahl wie das Original."""
    pred_logvars = torch.clamp(pred_logvars, min=torch.tensor(-6.0, device=pred_logvars.device), max=torch.tensor(6.0, device=pred_logvars.device))
    std = torch.sqrt(torch.exp(pred_logvars))
    cel = torch.nn.CrossEntropyLoss(reduction="none")
    loss = 0
    for _ in range(T):
        noise = torch.randn_like(pred_logits)
        loss += cel(input=(pred_logits + std * noise).permute(1, 2, 0), target=targets)
    loss = (1 / T) * loss
    w = weights.to(loss.dtype)
    if eos_paddings is not None:
        w = torch.where(eos_paddings.bool(), w, torch.zeros_like(w))
        loss = torch.where(eos_paddings.bool(), loss, torch.zeros_like(loss))
    return torch.sum(loss * w) / (torch.sum(w) + 1e-8)


def two_decoder_trainer(trainer_class, event_params, time_params, sequence=None, step_weights=None, gap_classes=None):
    """Trainer des Originals für zwei Decoder: Verluste wie dort (attenuierte Kreuzentropie mit T = 30, attenuierter MSE, L2-Term je
    Decoder), Aufgabengewichte fest (gn_weights wie gesetzt, keine GradNorm-Anpassung: die Aufgaben teilen keine lernenden Gewichte),
    Event-Gewichte bekommen nur d(Event-Verlust + L2 Encoder/Event-Decoder), Zeit-Gewichte nur d(Zeitverlust + L2 Zeit-Decoder),
    Clipping (Norm 1 wie im Original) je Decoder. Validierung: zusätzlich Verlust je Aufgabe, einmal vor dem Training.
    sequence (2026-11-26): Einstellungen des Suffix-Verlusts (psp_model SEQUENCE + eos_id, window, suffix, gap_mean, gap_scale; ohne
    Kalibrierung). Dann steht die echte Restzeit als letzter Zahlen-Tensor in den Proben (wie bei psp_model._sequence_trainer), und
    weight · CRPS(gezogene Restzeiten aus two_decoder_sequence_draws, echte) / scale_days kommt zum Zeitverlust: nur der Zeit-Decoder
    lernt daraus.
    step_weights (2026-12-01, Hebel 2): {"table": Tensor [Entscheidung, Option, voriges Event] → Gewicht, "act": Spalte der Aktivität in
    den Prefix-Kategorien}. Dann wird der Event-Verlust (concept:name) je Schritt mit step_weight_grid gewichtet (weighted_attenuated_ce);
    Zeitverlust und Validierung bleiben ungewichtet.
    gap_classes (2026-12-01, Zeitklassen): {"feature": Name des Abstands}. Dann ersetzt gap_class_loss (Klassenkopf des Zeit-Decoders)
    den attenuierten MSE dieses Merkmals im Zeitverlust; Kennzahlen (Kreuzentropie, NLL in der Klasse, Trefferquote) je Epoche aus dem
    Training. Die Validierung des Originals rechnet für den Abstand weiter den MSE des alten Kopfs (nicht mehr trainiert, nur Anzeige)."""
    if gap_classes is not None and (sequence is not None or not time_params):
        raise ValueError("zwei Decoder + Zeitklassen: nicht mit Suffix-Verlust, nur mit lernendem Zeit-Decoder")
    if sequence is not None and not time_params:
        raise ValueError("zwei Decoder: Suffix-Verlust braucht lernende Zeit-Gewichte (nicht mit static_map)")
    if sequence is not None and float(sequence.get("calibration", 0.0) or 0.0) > 0:
        raise ValueError("zwei Decoder + Suffix-Verlust: ohne Kalibrierung (zielspezifisch, siehe befunde 26.11. Ziel des Nutzers)")

    class TwoDecoderTrainer(trainer_class):
        sequence_stats = None
        gap_stats = None

        def train_model(self, use_statics=False, use_zero_padd_masking=False, use_eos_padd_masking=False):
            loader = torch.utils.data.DataLoader(dataset=self.data_val, batch_size=self.mini_batches, shuffle=False, num_workers=4, pin_memory=True)
            print("PSP zwei Decoder: Validierung vor dem Training", flush=True)
            self.teacher_forcing_ratio = max(self.min_teacher_forcing_value, self.max_teacher_forcing_value)
            self.validation_epoch(loader, use_statics=use_statics, use_zero_padd_masking=use_zero_padd_masking,
                                  use_eos_padd_masking=use_eos_padd_masking)
            return super().train_model(use_statics=use_statics, use_zero_padd_masking=use_zero_padd_masking,
                                       use_eos_padd_masking=use_eos_padd_masking)

        def validation_epoch(self, val_dataloader, use_statics=False, use_zero_padd_masking=False, use_eos_padd_masking=False):
            out = super().validation_epoch(val_dataloader, use_statics=use_statics, use_zero_padd_masking=use_zero_padd_masking,
                                           use_eos_padd_masking=use_eos_padd_masking)
            cat_std, _, num_std, _, total_std, _ = out
            print("PSP zwei Decoder Validierung je Aufgabe: " + ", ".join(f"{k} {float(v):.4f}" for k, v in {**cat_std, **num_std}.items())
                  + f" (gesamt {float(total_std):.4f})", flush=True)
            stats = self.sequence_stats
            if stats and stats["batches"]:
                n = stats["batches"]
                print(f"Suffix-Verlust Zeit-Decoder (CRPS, Training): {stats['crps'] / n:.3f} Tage; gezogene Restzeit im Mittel "
                      f"{stats['drawn'] / n:.2f}, echte {stats['real'] / n:.2f} Tage ({n} Batches, Gewicht {sequence['weight']})"
                      + (f"; Meilensteine CRPS {stats['meilensteine'] / n:.3f} Tage ({stats['paare'] / n:.0f} Paare je Batch)"
                         if sequence.get("milestones") else ""), flush=True)
                self.sequence_stats = None
            gap = self.gap_stats
            if gap and gap["batches"]:
                n = gap["batches"]
                print(f"Zeitklassen (Training, Mittel über {n} Batches): Kreuzentropie {gap['ce'] / n:.4f}, NLL in der Klasse "
                      f"{gap['within'] / n:.4f}, Klasse richtig (argmax) {gap['accuracy'] / n:.3f}", flush=True)
                self.gap_stats = None
            return out

        def train_epoch_gradnorm(self, prefixes, suffixes, eos_paddings=None, prefix_mask=None, static_inputs=None):
            target = milestone_real = None
            if sequence is not None:  # echte Restzeit (Tage, −1 = keine) als letzter Zahlen-Tensor, vor dem Netz abtrennen
                extra = 2 if sequence.get("milestones") else 1  # 2026-11-27: dahinter die Meilenstein-Ziele (erste n_activities Spalten)
                target = prefixes[1][-extra][:, -1]
                if extra == 2:
                    milestone_real = prefixes[1][-1][:, :int(sequence["n_activities"])]
                prefixes, suffixes = [prefixes[0], prefixes[1][:-extra]], [suffixes[0], suffixes[1][:-extra]]
            predictions, _, _, (cat_index, num_index) = self.model(
                prefixes=prefixes, static_inputs=static_inputs, suffixes=suffixes, teacher_forcing_ratio=self.teacher_forcing_ratio,
                prefix_mask=prefix_mask)
            predictions_cat, predictions_num = predictions
            cat_losses = {}
            for key in predictions_cat:
                if not key.endswith("_mean"):
                    continue
                targets = suffixes[0][cat_index[key[:-5]]].long()
                if step_weights is not None and key[:-5] == "concept:name":
                    cat_losses[key[:-5]] = weighted_attenuated_ce(
                        pred_logits=predictions_cat[key], pred_logvars=predictions_cat.get(f"{key[:-5]}_var"), T=30, targets=targets,
                        eos_paddings=eos_paddings, weights=step_weight_grid(prefixes[0], targets, step_weights))
                else:
                    cat_losses[key[:-5]] = self.loss_obj.loss_attenuation_cross_entropy(
                        pred_logits=predictions_cat[key], pred_logvars=predictions_cat.get(f"{key[:-5]}_var"), T=30,
                        targets=targets, eos_paddings=eos_paddings)
            num_losses = {key[:-5]: self.loss_obj.loss_attenuation_mse(
                pred_means=predictions_num[key], pred_logvars=predictions_num.get(f"{key[:-5]}_var"),
                targets=suffixes[1][num_index[key[:-5]]], eos_paddings=eos_paddings) for key in predictions_num if key.endswith("_mean")}
            if gap_classes is not None:  # 2026-12-01 Zeitklassen statt attenuiertem MSE für den Abstand
                feature = gap_classes["feature"]
                num_losses[feature], gap = gap_class_loss(self.model._gap_class_outputs, suffixes[1][num_index[feature]], eos_paddings,
                                                          self.model.time_decoder.gap_class_head.edges_scaled, self.loss_obj)
                stats = self.gap_stats or {"ce": 0.0, "within": 0.0, "accuracy": 0.0, "batches": 0}
                for key in ("ce", "within", "accuracy"):
                    stats[key] += gap[key]
                stats["batches"] += 1
                self.gap_stats = stats
            w = self.gn_weights.detach()
            event_loss = sum(w[i] * loss for i, loss in enumerate(cat_losses.values()))
            time_loss = sum(w[len(cat_losses) + j] * loss for j, loss in enumerate(num_losses.values()))
            weight_enc, bias_enc = self.model.encoder.regularizer()
            weight_dec, bias_dec = self.model.decoder.regularizer()
            weight_time, bias_time = self.model.time_decoder.regularizer()
            reg_event = self.regularization_term * ((weight_enc + weight_dec).to(self.device) + (bias_enc + bias_dec).to(self.device))
            reg_time = self.regularization_term * (weight_time.to(self.device) + bias_time.to(self.device))
            seq_term = torch.zeros((), device=time_loss.device)
            if sequence is not None:
                usable = torch.nonzero(target >= 0).reshape(-1)
                if len(usable):
                    from prescriptive.estimators.psp_model import _crps
                    pick = usable[torch.randperm(len(usable), device=usable.device)[:min(int(sequence["batch"]), len(usable))]]

                    def sub(tensor):
                        return tensor.index_select(0, pick) if torch.is_tensor(tensor) else tensor
                    drawn = two_decoder_sequence_draws(self.model, [[sub(t) for t in prefixes[0]], [sub(t) for t in prefixes[1]]],
                                                       None if static_inputs is None else tuple(sub(t) for t in static_inputs),
                                                       sub(prefix_mask), sequence)
                    first = None
                    if isinstance(drawn, tuple):
                        drawn, first = drawn
                    real = target.index_select(0, pick).to(drawn.dtype)
                    crps = _crps(drawn, real).mean()
                    seq_term = float(sequence["weight"]) * crps / float(sequence["scale_days"])
                    stats = self.sequence_stats or {"crps": 0.0, "drawn": 0.0, "real": 0.0, "batches": 0, "meilensteine": 0.0, "paare": 0}
                    if first is not None:
                        m_crps, pairs = milestone_crps(first, milestone_real.index_select(0, pick).to(first.dtype))
                        seq_term = seq_term + float(sequence.get("milestone_weight", 1.0)) * m_crps / float(sequence["scale_days"])
                        stats["meilensteine"] += float(m_crps.detach())
                        stats["paare"] += pairs
                    stats["crps"] += float(crps.detach())
                    stats["drawn"] += float(drawn.detach().mean())
                    stats["real"] += float(real.mean())
                    stats["batches"] += 1
                    self.sequence_stats = stats
            self.optimizer.zero_grad()
            grads_event = (torch.autograd.grad(event_loss + reg_event, event_params, retain_graph=True, allow_unused=True)
                           if event_params else [])
            grads_time = (torch.autograd.grad(time_loss + reg_time + seq_term, time_params, allow_unused=True)
                          if time_params else [])  # static_map (27.11.): kein Zeit-Teil, der Zeitverlust wirkt nicht
            for params, grads in ((event_params, grads_event), (time_params, grads_time)):
                for p, g in zip(params, grads):
                    p.grad = None if g is None else g.detach()
                if params:
                    torch.nn.utils.clip_grad_norm_(params, max_norm=1.0)
            self.optimizer.step()
            return ([{k: v.detach() for k, v in cat_losses.items()}, {k: v.detach() for k, v in num_losses.items()}],
                    (event_loss + time_loss + reg_event + reg_time + seq_term).detach())

    return TwoDecoderTrainer
