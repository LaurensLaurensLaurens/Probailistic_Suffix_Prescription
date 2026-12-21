"""
SuffixSampler für das PSP mit Kalender-Zeit (estimators/kalender_zeit.py, 14.12.2026): das Event zieht unverändert der Event-Decoder, Tag und Stunde der
Zeit-Decoder, der Uhrzeit und Wochentag sieht. Alles andere (Verwerfen zu früher erster Events, Ende der Zeilen) wie im SuffixSampler.
Geprüft gegen draw_cases in tests/check_calendar_sampler.py.
"""
import pandas as pd
import torch

from batch_allocation.sampler import SuffixSampler


class CalendarSampler(SuffixSampler):
    def __init__(self, config, path):
        from prescriptive.estimators.kalender_zeit import CalendarNet
        from prescriptive.estimators.psp_model import PSPModel
        path = str(path)
        model = PSPModel.load(path) if path.endswith(".pkl") else PSPModel.load_checkpoint(path)
        if not isinstance(model.net, CalendarNet) or not model.lifecycle_tokens or model.params.get("keyed_noise") or model.params.get("fixed_dropout_masks"):
            raise ValueError(f"{path}: kein Modell mit Kalender-Zeit")
        super().__init__(config, model)
        total = model.encoder_decoder.continuous_encoders[self.columns[0]]
        self.total_scale, self.total_mean = float(total.scale_[0]), float(total.mean_[0])

    def encode(self, prefixes):
        from prescriptive.estimators.kalender_zeit import start_tensors
        batch = super().encode(prefixes)
        begin = pd.Series([min(pd.Timestamp(event["time:timestamp"]).tz_localize("UTC") if pd.Timestamp(event["time:timestamp"]).tzinfo is None
                               else pd.Timestamp(event["time:timestamp"]).tz_convert("UTC") for event in prefix) for prefix in prefixes])
        starts = (begin - pd.Timestamp("1970-01-01", tz="UTC")).dt.total_seconds()
        batch["nums"] = [*batch["nums"], *(t.to(self.device) for t in start_tensors(starts, batch["nums"][0].shape[1]))]
        return batch

    def _step(self, prediction, hidden):
        logits = prediction[0][0][self.key + "_mean"]
        logits = logits.reshape(logits.shape[0], -1)
        if self.noise:
            logits = torch.normal(logits, torch.exp(0.5 * prediction[1][0][self.key + "_var"].reshape(logits.shape).clamp(-6.0, 6.0)))
        token = torch.multinomial(torch.softmax(logits, dim=-1), 1).reshape(-1)
        gap = self.net.calendar_gaps(token, noise=self.noise)
        elapsed = self.net._inference_now - self.net._inference_start + gap
        return token, [((elapsed - self.total_mean) / self.total_scale).float(), ((gap - self.gap_mean) / self.gap_scale).float()], gap

    def _keep_state(self, keep):
        self.net.keep_rows(keep)
