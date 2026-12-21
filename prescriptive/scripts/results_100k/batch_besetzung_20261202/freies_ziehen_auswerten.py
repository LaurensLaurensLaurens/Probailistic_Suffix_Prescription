"""Auswertung von freies_ziehen_nachfassen.py (2026-12-02): wie viel vom Nachfass-Effekt geht beim freien Ziehen verloren, und wo?

A. Beobachtete Option (gezogen mit der Option, die der Fall wirklich hatte), Gruppen extra / senden nach der beobachteten Option:
   echt vs. gezogen – Nachfassen erreicht, Validierung erreicht, Phasen-Dauer (nur Verläufe mit Validierung), Phasen-Schritte,
   O_Sent, Restzeit, Enden; Differenz extra − senden.
B. Nur die Fälle der TF-Probe (Nachfass-Phase im echten Verlauf): Phasen-Dauer echt / TF-Probe / gezogen.
C. Gegenfaktisch je Fall (beide Optionen gezogen): Modell-Effekt extra − senden (gepaart je Fall) – das, was die Policy sieht.
D. Kumulierte Zeit nach k Schritten ab dem Options-Event: extra − senden echt vs. gezogen (beobachtete Option) und gegenfaktisch.

Aufruf: python freies_ziehen_auswerten.py [NAME]   (NAME = ZIEH_NAME des Laufs, Standard freies_ziehen)
"""
from pathlib import Path
import sys

import numpy as np
import pandas as pd

OUT = Path(__file__).resolve().parent
NAME = sys.argv[1] if len(sys.argv) > 1 else "freies_ziehen"
STEPS = (1, 2, 3, 5, 8, 10, 15, 20, 30, 40, 60)
COLS = ["nachfassen", "validierung", "phase_tage", "phase_schritte", "bis_nachfassen", "o_sent", "o_create", "restzeit", "schritte",
        "pending", "cancelled", "ohne_ende", "ungueltig_zwischen_je100", "ungueltig_innerhalb_je100"]


def diff(a, b):
    a, b = a.dropna(), b.dropna()
    return a.mean()-b.mean(), float(np.sqrt(a.var()/len(a)+b.var()/len(b)))


def fmt(v, se=None):
    return f"{v:+.2f} ± {se:.2f}" if se is not None else f"{v:.2f}"


def main():
    echt = pd.read_pickle(OUT/f"{NAME}_echt.pkl").set_index("case")
    drawn = pd.read_pickle(OUT/f"{NAME}_je_fall.pkl")
    cols = [c for c in COLS if f"echt_{c}" in echt.columns and c in drawn.columns]  # ältere Läufe ohne Gültigkeits-Spalten
    tf = pd.read_csv(OUT/"tf_probe_nachfassen.csv").set_index("modell") if (OUT/"tf_probe_nachfassen.csv").exists() else None
    lines = [f"# Freies Ziehen auf denselben Testprefixen ({NAME}, 2026-12-02)", "",
             f"Fälle: extra {int((echt.option == 'extra').sum())}, senden {int((echt.option == 'senden').sum())} (echte Testfälle mit "
             f"Nachlegen-Entscheidung, ohne Auswahl nach der Zukunft); davon mit echter Nachfass-Phase (TF-Probe) {int(echt.tf_fall.sum())}. "
             "Gezogen: Mittel je Fall über die Ziehungen; Phasen-Dauer nur über Ziehungen mit Validierung.", ""]
    e, s = echt[echt.option == "extra"], echt[echt.option == "senden"]
    for model, part in drawn.groupby("modell", sort=False):
        obs = part[part.gezogen_option == part.beobachtet].set_index("case")
        ge, gs = obs[obs.beobachtet == "extra"], obs[obs.beobachtet == "senden"]
        lines += [f"## {model}", "", "**A. beobachtete Option** (Mittel extra / senden, Differenz extra − senden)", "",
                  "| Größe | echt extra | echt senden | echt Diff | gezogen extra | gezogen senden | gezogen Diff |", "|---|---|---|---|---|---|---|"]
        for c in cols:
            de, dse = diff(e[f"echt_{c}"].astype(float), s[f"echt_{c}"].astype(float))
            ze, zse = diff(ge[c].astype(float), gs[c].astype(float))
            lines.append(f"| {c} | {e[f'echt_{c}'].astype(float).mean():.2f} | {s[f'echt_{c}'].astype(float).mean():.2f} | {fmt(de, dse)} | "
                         f"{ge[c].astype(float).mean():.2f} | {gs[c].astype(float).mean():.2f} | {fmt(ze, zse)} |")
        tf_cases = echt.index[echt.tf_fall]
        te, ts = echt.loc[tf_cases][echt.loc[tf_cases].option == "extra"], echt.loc[tf_cases][echt.loc[tf_cases].option == "senden"]
        oe, os_ = obs.reindex(te.index), obs.reindex(ts.index)
        de, dse = diff(te.echt_phase_tage, ts.echt_phase_tage)
        ze, zse = diff(oe.phase_tage, os_.phase_tage)
        tf_text = (f"TF-Probe gez. {tf.loc[model, 'gezogen_diff']:+.2f} (mu {tf.loc[model, 'mu_diff']:+.2f}; andere Senden-Auswahl)"
                   if tf is not None and model in tf.index else "TF-Probe: –")
        lines += ["", f"**B. Fälle mit echter Nachfass-Phase** ({len(te)} extra / {len(ts)} senden): Phasen-Dauer echt {fmt(de, dse)}, "
                  f"gezogen {fmt(ze, zse)}; {tf_text}; gezogen Validierung erreicht extra {oe.validierung.mean():.2f} / senden {os_.validierung.mean():.2f}", ""]
        wide = part.pivot_table(index="case", columns="gezogen_option", values=cols, aggfunc="first")
        lines += ["**C. gegenfaktisch je Fall** (beide Optionen gezogen, extra − senden, gepaart; alle Fälle)", "",
                  "| Größe | Effekt | nur beobachtet extra | nur beobachtet senden |", "|---|---|---|---|"]
        for c in cols:
            d = (wide[(c, "extra")]-wide[(c, "senden")]).astype(float)
            obs_ix = echt.option.reindex(d.index)
            parts = [d, d[obs_ix == "extra"], d[obs_ix == "senden"]]
            lines.append("| " + c + " | " + " | ".join(fmt(x.mean(), x.std()/np.sqrt(max(x.notna().sum(), 1))) for x in (p.dropna() for p in parts)) + " |")
        curves = part.set_index("case")
        ce = np.stack(curves[(curves.gezogen_option == "extra")].curve.reindex(echt.index).dropna().to_numpy())
        cs = np.stack(curves[(curves.gezogen_option == "senden")].curve.reindex(echt.index).dropna().to_numpy())
        ob_e = np.stack(obs[obs.beobachtet == "extra"].curve.to_numpy())
        ob_s = np.stack(obs[obs.beobachtet == "senden"].curve.to_numpy())
        re_ = np.stack(e.echt_curve.to_numpy())
        rs = np.stack(s.echt_curve.to_numpy())
        lines += ["", "**D. kumulierte Zeit (Tage) nach k Schritten ab dem Options-Event, extra − senden**", "",
                  "| k | echt (beob.) | gezogen (beob.) | gegenfaktisch | echt extra / gezogen extra | echt senden / gezogen senden |", "|---|---|---|---|---|---|"]
        for k in STEPS:
            i = k-1
            lines.append(f"| {k} | {re_[:, i].mean()-rs[:, i].mean():+.2f} | {ob_e[:, i].mean()-ob_s[:, i].mean():+.2f} | {(ce[:, i]-cs[:, i]).mean():+.2f} | "
                         f"{re_[:, i].mean():.2f} / {ob_e[:, i].mean():.2f} | {rs[:, i].mean():.2f} / {ob_s[:, i].mean():.2f} |")
        lines.append("")
    (OUT/f"{NAME}_auswertung.md").write_text("\n".join(lines)+"\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
