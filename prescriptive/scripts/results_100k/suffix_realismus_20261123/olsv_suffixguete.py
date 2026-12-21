"""Suffixgüte von olsv (= olsvcf, gleiche Netze und Ziehungen) an Wahlpunkten (2026-12-01), für suffix_vorhersage_bpic17.png Aufbau C.
Die 8 olsv-Netze sind nur auf Wahlpunkt-Proben trainiert; auf zufälligen Prefixen (Aufbau A) wäre die Messung wie bei ZZ-TF1-WP
wenig aussagekräftig. Daher aus olsv_realismus.csv (23.11.): 400 erste Besuche der 4 Wahlpunkte in Bank-Läufen Aufbau F, je Zustand
30 gezogene Suffixe mit der Option der Bank (keyed_noise, wie online), echt = was der Simulator danach tat.
Kennzahlen wie psp_suffixguete.py (event_scores, time_scores) auf den Events NACH dem Options-Event (Schritt 1 = erstes Event danach),
Restzeit ab dem Zeitpunkt der Entscheidung bis Fallende. Abstand Schritt 1 ist in olsv_realismus.csv nicht gespeichert (–).
Vergleich: Semi-Markov-Kette wie in psp_suffixguete.py, gelernt aus allen Fällen des echten Logs, je Zustand 30 Ziehungen ab dem
Options-Event; Abstand Auslöser → Option zufällig aus den echten Abständen dieses Übergangs.
Ausgabe olsv_suffixguete.csv hier. Aufruf im Ordner process-simulation-engine: .venv/bin/python -u <dieses Skript>
"""
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parents[1]))  # prescriptive/scripts
import olsv_realismus as R  # noqa: E402  (setzt Pfade, Katalog, CPU)
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from psp_suffixguete import DAY, SemiMarkov, event_scores, time_scores  # noqa: E402

DRAWS = 30


def kette():
    from prescriptive.helpers.datasets import load_dataset
    from preprocessing import preprocess
    raw, _, _ = load_dataset("bpic17")
    log = preprocess("bpic17", raw, verbose=False).sort_values([R.CASE, R.TIME], kind="stable")
    cases = []
    for _, t in log.groupby(R.CASE, sort=False):
        cases.append(([R.token(a, l) for a, l in zip(t[R.ACT], t[R.LC])], [pd.Timestamp(x).timestamp() for x in t[R.TIME]]))
    return SemiMarkov(cases)


def main():
    d = pd.read_csv(HERE/"olsv_realismus.csv")
    chain = kette()
    rows, bank = [], {}
    for (seed, case, punkt), t in d.groupby(["seed", "case", "punkt"], sort=False):
        echt = t[t.quelle == "echt"].iloc[0]
        gezogen = t[t.quelle == "gezogen"]
        true = echt.toks.split(R.SEP) if isinstance(echt.toks, str) else []
        assert true and true[0] == echt.option, (seed, case, punkt)
        drawn = [s.split(R.SEP)[1:] for s in gezogen.toks]
        y = echt.rest * DAY
        olsv = {**event_scores(true[1:], drawn), **time_scores(None, y, [], gezogen.rest.to_numpy() * DAY)}
        olsv["ungueltig_zwischen_je100"] = 100 * gezogen.verstoesse.sum() / max(gezogen.paare.sum(), 1)
        rows.append({"Modell": "olsv", "punkt": punkt, **olsv})
        # Semi-Markov ab dem Options-Event; Abstand Auslöser → Option aus den echten Abständen dieses Übergangs
        if seed not in bank:
            bank[seed] = R.bank_events(seed).sort_values([R.CASE, R.TIME], kind="stable")
        f = bank[seed][bank[seed][R.CASE] == case]
        trigger = R.token(f[R.ACT].iloc[int(echt.i)], f[R.LC].iloc[int(echt.i)])
        tokens, _, gaps = chain.next.get(trigger, ([], None, []))
        first = gaps[tokens.index(echt.option)] if echt.option in tokens else np.array([0.0])
        markov = chain.draw(echt.option, DRAWS)
        rest = [float(first[chain.rng.integers(len(first))]) + sum(g for _, g in s) for s in markov]
        rows.append({"Modell": "Semi-Markov", "punkt": punkt, **event_scores(true[1:], [[n for n, _ in s] for s in markov]),
                     **time_scores(None, y, [], rest)})
    table = pd.DataFrame(rows)
    out = table.drop(columns="punkt").groupby("Modell", sort=False).mean()
    out["Zustände"] = table.groupby("Modell", sort=False).size()
    out.to_csv(HERE/"olsv_suffixguete.csv")
    table.groupby(["Modell", "punkt"]).mean().to_csv(HERE/"olsv_suffixguete_je_punkt.csv")
    with pd.option_context("display.width", 250, "display.max_columns", 30):
        print(out.round(3).T.to_string())


if __name__ == "__main__":
    main()
