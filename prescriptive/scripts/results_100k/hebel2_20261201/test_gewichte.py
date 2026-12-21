"""Prüfungen step_weights (2026-12-01, Hebel 2). Netz v3zsi (zwei Decoder, static_map, Interaktion), Referenzproben = die ersten 64
Wahlpunkt-Proben seines Trainings, CPU.
G1  weighted_attenuated_ce mit w ≡ 1: dieselbe Zahl wie Loss.loss_attenuation_cross_entropy (gleiche Saat)
G2  Tabelle gewichte_C50.csv über _step_weight_settings: alle Kontexte im Vokabular, K1-Kontext mit seinem Gewicht, Rest 1
G3  step_weight_grid: Proben enden an (Entscheidung, Option) eines Wahlpunkts; Gewicht je Schritt = Tabelle[Entscheidung, Option, vorher]
    mit vorher = Option beim ersten Schritt, sonst wahres voriges Event (Nachrechnung in Python)
G4  Gewichtung wirkt wie Gewicht: Gradient nach den Logits an einem Schritt mit Gewicht 5 = 5 · ungewichtet · Σ1/Σw
G5  Trainerschritt static_map mit step_weights: nur Statik-Abbildung und Interaktion ändern sich, endlich, anders als ohne Gewichte;
    ohne step_weights (None) derselbe Schritt wie der bisherige Trainer (bitgleich)
G6  train_psp_real: --step-weights ohne --two-decoders wird abgelehnt
Aufruf im Ordner process-simulation-engine: CUDA_VISIBLE_DEVICES="" .venv/bin/python <dieses Skript>
"""
import copy
import importlib.util
import os
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
os.environ["CUDA_VISIBLE_DEVICES"] = ""
os.environ.setdefault("PSP_CATALOG", str(ROOT/"prescriptive/data/catalog_neue_punkte_zuteilung_random.yaml"))
spec = importlib.util.spec_from_file_location("tzd", ROOT/"prescriptive/scripts/results_100k/zwei_decoder_20261126/test_zwei_decoder.py")
tzd = importlib.util.module_from_spec(spec)
spec.loader.exec_module(tzd)
import pandas as pd  # noqa: E402
import torch  # noqa: E402
from prescriptive.estimators import psp_model as pm  # noqa: E402
from prescriptive.estimators import zwei_decoder as zd  # noqa: E402

V3ZSI = ROOT/"prescriptive/models/psp_model_durchlaufzeit_simv3_zaehler_zeit_tf1_v3zsi.pkl"
TABELLE = HERE/"gewichte_C50.csv"
ergebnisse = []


def pruefe(name, ok, detail=""):
    ergebnisse.append(bool(ok))
    print(f"{'OK  ' if ok else 'FEHL'} {name}{(': ' + detail) if detail else ''}", flush=True)


def main():
    torch.set_num_threads(4)
    psp = pm.PSPModel.load(str(V3ZSI))
    split = int(psp.reference.min_suffix_size)
    daten = tzd.batch(psp, split)
    names = [entry[0] for entry in psp.reference.all_categories[0]]
    ids = psp.reference.all_categories[0][names.index(pm.ACTIVITY)][2]
    label = {v: k for k, v in ids.items()}
    act = names.index(pm.ACTIVITY)
    net = psp.net.train()
    preds, _, _, (cat_index, num_index) = net(prefixes=daten["prefixes"], static_inputs=daten["static_inputs"], suffixes=daten["suffixes"],
                                              teacher_forcing_ratio=1.0, prefix_mask=daten["prefix_mask"])
    logits, logvars = preds[0]["concept:name_mean"].detach(), preds[0]["concept:name_var"].detach()
    targets = daten["suffixes"][0][cat_index["concept:name"]].long()
    eos = daten["eos"]

    # G1
    torch.manual_seed(3)
    a = tzd.Loss(beta_nll=0.0).loss_attenuation_cross_entropy(pred_logits=logits, pred_logvars=logvars, T=30, targets=targets, eos_paddings=eos)
    torch.manual_seed(3)
    b = zd.weighted_attenuated_ce(logits, logvars, 30, targets, eos, torch.ones_like(targets, dtype=torch.float32))
    pruefe("G1 w ≡ 1 gleich dem Original", float((a - b).abs()) < 1e-6, f"{float(a):.6f} / {float(b):.6f}, bitgleich {torch.equal(a, b)}")

    # G2
    settings = psp._step_weight_settings(psp.reference, str(TABELLE))
    t = pd.read_csv(TABELLE)
    k1 = t[(t.entscheidung == "A_Concept|complete") & (t.option == "A_Accepted|complete") & (t.vorher == "W_Call after offers|ate_abort")]
    wert = float(settings["table"][ids["A_Concept|complete"], ids["A_Accepted|complete"], ids["W_Call after offers|ate_abort"]])
    alle = all(x in ids for x in pd.concat([t.entscheidung, t.option, t.vorher]))
    rest_eins = int((settings["table"] != 1).sum()) <= len(t)
    pruefe("G2 Tabelle geladen", alle and abs(wert - float(k1.gewicht.iloc[0])) < 1e-5 and rest_eins and settings["act"] == act,
           f"{len(t)} Kontexte, K1 {wert:.3f}, Spalte {act}")

    # G3
    grid = zd.step_weight_grid(daten["prefixes"][0], targets, settings)
    pre = daten["prefixes"][0][act].long()
    punkte = {(f"{p.activity}|{p.lifecycle}", o) for p in psp.points.values() for o in [pm_option(x) for x in p.options]}
    am_punkt = all((label[int(pre[r, -2])], label[int(pre[r, -1])]) in punkte for r in range(len(pre)))
    fehler = 0
    for r in range(len(pre)):
        for s in range(targets.shape[1]):
            vorher = int(pre[r, -1]) if s == 0 else int(targets[r, s - 1])
            soll = float(settings["table"][int(pre[r, -2]), int(pre[r, -1]), vorher])
            fehler += abs(float(grid[r, s]) - soll) > 1e-6
    besonders = int((grid[eos.bool()] != 1).sum())
    pruefe("G3 Gewicht je Schritt = Tabelle[Entscheidung, Option, vorher]", am_punkt and fehler == 0,
           f"{len(pre)} Proben alle an einem Wahlpunkt: {am_punkt}, Abweichungen {fehler}, gültige Schritte mit Gewicht ≠ 1: {besonders}")

    # G4
    w = torch.ones_like(targets, dtype=torch.float32)
    r0, s0 = 0, 0
    w[r0, s0] = 5.0
    gx = logits.clone().requires_grad_(True)
    torch.manual_seed(5)
    l1 = zd.weighted_attenuated_ce(gx, logvars, 30, targets, eos, torch.ones_like(w))
    g1 = torch.autograd.grad(l1, gx)[0]
    gy = logits.clone().requires_grad_(True)
    torch.manual_seed(5)
    l2 = zd.weighted_attenuated_ce(gy, logvars, 30, targets, eos, w)
    g2 = torch.autograd.grad(l2, gy)[0]
    n_ok = float(eos.sum())
    faktor = 5.0 * n_ok / (n_ok + 4.0)
    rel = float((g2[s0, r0] - faktor * g1[s0, r0]).abs().max() / g1[s0, r0].abs().max())
    andere = float((g2[1, r0] - n_ok / (n_ok + 4.0) * g1[1, r0]).abs().max() / g1[1, r0].abs().max())
    pruefe("G4 Gradient am Schritt mit Gewicht 5 skaliert wie erwartet", rel < 1e-4 and andere < 1e-4, f"rel. Fehler {rel:.2e} / {andere:.2e}")

    # G5
    from trainer.trainer import Trainer

    for k in ("kept_static", "kept_last_event", "kept_context", "kept_encoding"):  # Stand des letzten Vorwärtslaufs (kein Blatt)
        psp.net.encoder.__dict__.pop(k, None)

    def schritt(step_weights, saat=9):
        n = copy.deepcopy(psp.net).train()
        vorher = {k: v.detach().clone() for k, v in n.state_dict().items()}
        groups, (event, zeit) = zd.two_decoder_groups(n, 1e-2, "static_map")
        tr = object.__new__(zd.two_decoder_trainer(Trainer, event, zeit, step_weights=step_weights))
        tr.model, tr.teacher_forcing_ratio, tr.loss_obj = n, 1.0, tzd.Loss(beta_nll=0.0)
        tr.gn_weights = torch.ones(3)
        tr.regularization_term, tr.device = float(psp.params["regularization_term"]), torch.device("cpu")
        tr.optimizer = torch.optim.AdamW(params=groups, lr=1e-2, weight_decay=0)
        torch.manual_seed(saat)
        _, total = tr.train_epoch_gradnorm(daten["prefixes"], daten["suffixes"], eos_paddings=eos, prefix_mask=daten["prefix_mask"],
                                           static_inputs=daten["static_inputs"])
        nachher = n.state_dict()
        return {k for k in vorher if not torch.equal(vorher[k], nachher[k])}, nachher, total

    def alt(saat=9):  # der Trainer vor Hebel 2 (Sicherung), gleicher Schritt
        from importlib.machinery import SourceFileLoader
        lader = SourceFileLoader("zd_alt", str(HERE/"sicherung/zwei_decoder.py.vor_hebel2.bak"))  # Endung .bak: Lader ausdrücklich
        zd_alt = importlib.util.module_from_spec(importlib.util.spec_from_loader("zd_alt", lader))
        lader.exec_module(zd_alt)
        n = copy.deepcopy(psp.net).train()
        groups, (event, zeit) = zd_alt.two_decoder_groups(n, 1e-2, "static_map")
        tr = object.__new__(zd_alt.two_decoder_trainer(Trainer, event, zeit))
        tr.model, tr.teacher_forcing_ratio, tr.loss_obj = n, 1.0, tzd.Loss(beta_nll=0.0)
        tr.gn_weights = torch.ones(3)
        tr.regularization_term, tr.device = float(psp.params["regularization_term"]), torch.device("cpu")
        tr.optimizer = torch.optim.AdamW(params=groups, lr=1e-2, weight_decay=0)
        torch.manual_seed(saat)
        _, total = tr.train_epoch_gradnorm(daten["prefixes"], daten["suffixes"], eos_paddings=eos, prefix_mask=daten["prefix_mask"],
                                           static_inputs=daten["static_inputs"])
        return n.state_dict(), total

    erlaubt = {"decoder.input_proj.static_projection.weight"} | {f"decoder.input_proj.{k}" for k, _ in
                                                                 psp.net.decoder.input_proj.named_parameters() if k.startswith("interaction_")}
    geaendert, mit, total_mit = schritt(settings)
    _, ohne, total_ohne = schritt(None)
    alt_zustand, total_alt = alt()
    anders = any(not torch.equal(mit[k], ohne[k]) for k in erlaubt)
    gleich_alt = all(torch.equal(ohne[k], alt_zustand[k]) for k in ohne) and torch.equal(total_ohne, total_alt)
    pruefe("G5 Trainerschritt: nur Statik + Interaktion, endlich, Gewichte wirken; ohne Gewichte bitgleich zum alten Trainer",
           geaendert <= erlaubt and bool(torch.isfinite(total_mit)) and anders and gleich_alt,
           f"geändert {sorted(geaendert)}, Verlust mit {float(total_mit):.4f} / ohne {float(total_ohne):.4f} / alt {float(total_alt):.4f}")

    # G6
    p = subprocess.run([sys.executable, str(ROOT/"prescriptive/scripts/train_psp_real.py"), "--tag", "x", "--step-weights", str(TABELLE)],
                       capture_output=True, text=True, timeout=600)
    pruefe("G6 --step-weights ohne --two-decoders abgelehnt", p.returncode == 2 and "--step-weights nur mit --two-decoders" in p.stderr,
           p.stderr.strip().splitlines()[-1][:160] if p.stderr.strip() else f"Rückgabe {p.returncode}")
    print(f"\n{sum(ergebnisse)} von {len(ergebnisse)} Prüfungen bestanden", flush=True)
    return all(ergebnisse)


def pm_option(option):
    from interventions import option_token
    return option_token(option)


if __name__ == "__main__":
    sys.exit(0 if main() else 1)
