"""Steht die Restzeit-Wirkung je Zelle überhaupt im Trainings-Log? (2026-11-30, nach dem nicht bestandenen Tor von v3zts.)
Wie rollout_cf_20261123/gruppenmittel_log.py, aber für die Zeit: im 4-fachen v3-Log (log_effekte_v3_x4, Trainingsdaten von v3zdms /
v3zts, Bank-Entscheidungen) je Wahlpunkt-Gruppe des Prüfstands v3 (erster Besuch; nachlegen 1. / ab 2. Besuch) die Option der Bank
(nächstes Event nach dem Auslöser), die Restzeit ab dem Auslöser bis zum Fallende und die Teilgruppe der Effektregeln (wie
pruefstand_v3.teilgruppen). Naive Wirkung = Mittel andere − Mittel Regel-Option, gegen die Wahrheit des Prüfstands (gelost) und die
Modelle v3zdms / v3zts. Dazu der Anteil der anderen Option (Confounding-Prüfung) und die Lage unter der Regel-Option.
Aufruf im Ordner process-simulation-engine: .venv/bin/python -u <dieses Skript>
"""
from pathlib import Path
import sys
import time
import warnings

warnings.filterwarnings("ignore")
HERE = Path(__file__).resolve().parent
R = HERE.parent
sys.path.insert(0, str(R/"pruefstand_20261126"))
import pruefstand as P  # noqa: E402  (setzt Pfade, Katalog, base)
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

LOG = R/"kuenstliche_effekte_20261120/log_effekte_v3_x4/log_raw.pkl"
MERKMALE = R/"pruefstand_v3_20261130/pruefstand_v3_merkmale.csv"
EFFEKTE = "kuenstliche_effekte/effekte_v3.yaml"
CASE = "case:concept:name"
NAMEN = {"annehmen_bei_konzept": "konzept", "annehmen_nach_vervollstaendigung": "nach V.", "handle_leads": "leads"}


def main():
    import interventions
    import kuenstliche_effekte as ke
    from interventions import option_token
    start = time.time()
    eff = ke.laden(EFFEKTE)
    pts = {p.name: p for p in interventions.choice_points("bpic17")}
    regel_tok = {k: (v if "|" in v else v + "|complete") for k, v in P.base.RULE.items()}
    raw = pd.read_pickle(LOG).sort_values([CASE, "time:timestamp"], kind="stable")
    raw["tok"] = raw["concept:name"] + "|" + raw["lifecycle:transition"].fillna("complete")
    raw["t"] = pd.to_datetime(raw["time:timestamp"], utc=True).astype("int64") / 1e9 / 86400
    zeilen = []
    for c, f in raw.groupby(CASE, sort=False):
        toks, ts = f.tok.tolist(), f.t.to_numpy()
        stat = {k: f[k].iloc[0] for k in P.STATICS if k in f}
        for name, p in pts.items():
            trig = f"{p.activity}|{p.lifecycle}"
            opts = {option_token(o) for o in p.options}
            gesehen = set()
            for i in range(len(toks) - 1):
                if toks[i] != trig or toks[i + 1] not in opts:
                    continue
                besuch = sum(1 for x in toks[:i + 1] if x.startswith("O_Created|")) if name == "angebot_nachlegen" else 1
                gruppe = (("nachlegen 1. Besuch" if besuch == 1 else "nachlegen ab 2. Besuch") if name == "angebot_nachlegen"
                          else NAMEN[name])
                if gruppe in gesehen or (name == "angebot_nachlegen" and besuch < 1):
                    continue
                gesehen.add(gruppe)
                alter = ts[i] - ts[0]
                regeln = [x for rr in ((eff.get("punkte") or {}).get(name) or {}).values() for x in rr]
                texte = sorted({", ".join(f"{k}={v}" for k, v in x.items() if k in ke.BEDINGUNGEN) for x in regeln
                                if ke.trifft_zu(x, {**stat, "dauer_tage": alter}, alter, besuch)})
                zeilen.append({"zelle": gruppe + " / " + (" | ".join(texte) if texte else "keine"), "rule": toks[i + 1] == regel_tok[name],
                               "rest": ts[-1] - ts[i]})
    d = pd.DataFrame(zeilen)
    print(f"{d.shape[0]:,} Entscheidungen aus {raw[CASE].nunique():,} Fällen ({time.time() - start:.0f} s)", flush=True)
    m = pd.read_csv(MERKMALE)
    m = m[m.merkmal == "rest"]
    wahr = m.groupby("gruppe")[["wahr_wirkung", "wahr_se", "wahr_regel"]].first()
    mod = m.pivot_table(index="gruppe", columns="modell", values="modell_wirkung")
    rows = []
    for zelle, t in d.groupby("zelle"):
        a, b = t[t.rule].rest, t[~t.rule].rest
        rows.append({"Zelle": zelle[:60], "n Regel": len(a), "n andere": len(b), "Anteil andere": round(len(b) / len(t), 3),
                     "Log Regel": a.mean(), "wahr Regel": wahr.wahr_regel.get(zelle, np.nan),
                     "Log Wirkung": b.mean() - a.mean(), "SE": np.sqrt(a.var() / len(a) + b.var() / len(b)),
                     "wahr Wirkung": wahr.wahr_wirkung.get(zelle, np.nan), "wahr SE": wahr.wahr_se.get(zelle, np.nan),
                     "v3zdms": mod["v3zdms"].get(zelle, np.nan), "v3zts": mod["v3zts"].get(zelle, np.nan)})
    tab = pd.DataFrame(rows)
    text = (f"# Restzeit-Wirkung je Zelle im Trainings-Log (log_effekte_v3_x4) gegen Wahrheit und Modelle ({time.strftime('%Y-%m-%d %H:%M')})\n\n"
            f"Erster Besuch je Gruppe (nachlegen 1. / ab 2. Besuch), Option = Wahl der Bank, Restzeit ab Auslöser in Tagen. "
            f"Wirkung = andere − Regel-Option. {d.shape[0]:,} Entscheidungen.\n\n```\n{tab.round(2).to_string(index=False)}\n```\n")
    (HERE/"gruppenmittel_restzeit.md").write_text(text)
    tab.to_csv(HERE/"gruppenmittel_restzeit.csv", index=False)
    print(text, flush=True)


if __name__ == "__main__":
    main()
