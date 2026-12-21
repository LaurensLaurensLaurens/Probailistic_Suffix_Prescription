"""Kopie von ein_modell_20261125/wahlen.py (2026-11-27) für die Arme v3zdms, Ausgabe in zwei_decoder_20261126/ (wahlen_v3.md/.csv).
Online-Wahlen je Teilgruppe für „ein Modell für beide Ziele“ (2026-11-25). Wie rollout_cf_20261123/forest_wahlen.py (erste Besuche,
bewertete Fälle, Anteil „andere Option“ = nicht die Regel-Option), aber mit zwei Zielen: dlz = Wahl nach der Durchlaufzeit-Wahrheit
(wahrheit_f_regel.csv, DLZ andere−Regel < 0 → andere; dlz_wahrheit.md), konf = beste Konformitäts-Kombination (forest_wahlen.KOMBI).
Je Arm der Anteil Entscheidungen wie das DLZ-Ziel bzw. wie das Konformitäts-Ziel. Ausgabe wahlen.md / wahlen.csv hier.
Aufruf im Ordner process-simulation-engine: .venv/bin/python <dieses Skript> [Arme, Komma]
"""
from pathlib import Path
import sys
import warnings

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
K = ROOT/"prescriptive/scripts/results_100k/kuenstliche_effekte_20261120"
ARME = (sys.argv[1] if len(sys.argv) > 1 else "dlz_sw0,dlz_ol300,dlz_tlsvk,orakel_dlz,konformanz_sw0,regel,bank").split(",")
del sys.argv[1:]
warnings.filterwarnings("ignore")
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(K))
import online_konformanz as ok  # noqa: E402
import pandas as pd  # noqa: E402
from simulation.case_engine_lifecycle_aware import to_seconds  # noqa: E402

CASE, TIME = "case:concept:name", "time:timestamp"
KOMBI = {("angebot_nachlegen", "dauer_ab_tage=0.84, nur_erster_besuch=True | dauer_ab_tage=1.71, nur_erster_besuch=True"),
         ("annehmen_bei_konzept", "betrag_ab=11000"), ("annehmen_nach_vervollstaendigung", "keine"),
         ("annehmen_nach_vervollstaendigung", "ziel_in=['Car', 'Existing loan takeover']")}  # wie forest_wahlen.KOMBI


def main():
    orakel = ok.Orakel(ok.DLZ_WAHRHEIT, "DLZ (d)")
    zeilen = []
    for arm in ARME:
        for ordner in sorted(ok.OUT.glob(f"{arm}_seed*")):
            if not (ordner/"result.json").exists():
                continue
            c = pd.read_csv(ordner/"choices.csv").drop_duplicates(["case", "point"])  # erster Besuch je Fall und Punkt
            ev = pd.read_pickle(ordner/"events.pkl").sort_values([CASE, TIME], kind="stable")
            erste = ev.groupby(CASE, sort=False).first()
            for z in c.itertuples():
                if z.point not in orakel.PUNKTE or z.case not in erste.index:
                    continue
                f = erste.loc[z.case]
                dauer = (z.time - to_seconds(f[TIME])) / 86400
                g = orakel.gruppe({"case:RequestedAmount": f["case:RequestedAmount"], "case:LoanGoal": f["case:LoanGoal"],
                                   "case:ApplicationType": f["case:ApplicationType"], "dauer_tage": dauer}, z.point)
                _, andere, _ = orakel.PUNKTE[z.point]
                d = orakel.delta.get((z.point, g))
                zeilen.append({"arm": arm, "seed": ordner.name, "punkt": z.point, "gruppe": g, "andere": z.choice == andere,
                               "dlz_andere": bool(d is not None and d < 0), "konf_andere": (z.point, g) in KOMBI})
    d = pd.DataFrame(zeilen)
    d.to_csv(HERE/"wahlen_v3.csv", index=False)
    breit = d.pivot_table(index=["punkt", "gruppe"], columns="arm", values="andere", aggfunc="mean").round(3)
    ziel = d.groupby(["punkt", "gruppe"]).agg(n_je_arm=("andere", lambda s: round(len(s) / d.arm.nunique())),
                                              dlz=("dlz_andere", "first"), konf=("konf_andere", "first"))
    tab = ziel.join(breit[[a for a in ARME if a in breit.columns]])
    d["wie_dlz"] = d.andere == d.dlz_andere
    d["wie_konf"] = d.andere == d.konf_andere
    treffer = d.groupby("arm")[["wie_dlz", "wie_konf"]].mean().round(3).reindex([a for a in ARME if a in d.arm.values])
    with pd.option_context("display.width", 250, "display.max_colwidth", 90):
        text = (f"# Online-Wahlen je Teilgruppe: ein Modell für beide Ziele (Simulator v3, Aufbau F, erste Besuche, bewertete Fälle)\n\n"
                f"Anteil „andere Option“ (nicht Regel). dlz / konf = Ziel-Wahl (True = andere Option) nach der Durchlaufzeit-Wahrheit "
                f"(dlz_wahrheit.md) bzw. der besten Konformitäts-Kombination (wahrheit_f_regel).\n\n```\n{tab.to_string()}\n```\n\n"
                f"Anteil Entscheidungen wie das jeweilige Ziel:\n```\n{treffer.to_string()}\n```\n")
    (HERE/"wahlen_v3.md").write_text(text)
    print(text)


if __name__ == "__main__":
    main()
