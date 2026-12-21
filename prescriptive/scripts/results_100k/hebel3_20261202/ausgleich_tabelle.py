"""Optionen je Wahlpunkt ausbalancieren (2026-12-02, Nutzer: „ja, mach das Ausbalancieren nach den Online-Läufen“).

Gewicht eines Decoder-Schritts = C50(Entscheidung, Option, voriges Event) (Hebel 2, fehlende Kontexte 1 wie im Training) × b(Wahlpunkt, Option),
b = 0,5 / Anteil der Option unter den Wahlpunkt-Proben des 4-fachen v3-Logs (zwei Optionen je Punkt → beide Optionen tragen gleich viel Gewicht,
Mittel von b über die Proben eines Punkts = 1). Hängt nur vom Kontext ab → das Optimum jedes Schritts bleibt die wahre bedingte Verteilung
(wie inverse Propensity-Gewichtung, nur im Verlust). Generisch: alle Punkte, alle Optionen, Anteile aus dem Trainingslog.
Tabelle über ALLE vorigen Token des Logs (sonst bekäme ein im C50-Katalog fehlender Kontext Gewicht 1 statt b):
gewichte_C50_ausgeglichen.csv (entscheidung, option, vorher, schritte, gewicht) für psp_model step_weights; dazu ausgleich_tabelle.md mit
den Faktoren der Effekt-Schritte K1–K4 (wie gewichte_zeit.py, Mittel 1 über alle Schritte) für C50 und C50 × b.
Aufruf: <venv-python> <dieses Skript>
"""
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent/"hebel2_20261201"))
import gewichte_analyse as H2  # noqa: E402

TABELLE = HERE/"gewichte_C50_ausgeglichen.csv"


def main():
    start = time.time()
    L = pd.read_pickle(H2.LOG).sort_values([H2.CASE, H2.TIME], kind="stable").reset_index(drop=True)
    tok = (L[H2.ACT].astype(str) + "|" + L[H2.LC].astype(str)).to_numpy()
    codes, namen = pd.factorize(tok)
    namen = list(namen) + ["EOS"]
    EOS = len(namen) - 1
    ccodes, _ = pd.factorize(L[H2.CASE])
    anf = np.flatnonzero(np.r_[True, ccodes[1:] != ccodes[:-1]])
    ende = np.r_[anf[1:], len(L)]
    fall_ende, fall_anf = np.repeat(ende, ende - anf), np.repeat(anf, ende - anf)
    sek = pd.to_datetime(L[H2.TIME], utc=True).astype("int64").to_numpy() / 1e9
    betrag = pd.to_numeric(L["case:RequestedAmount"], errors="coerce").fillna(0).to_numpy()
    idx = {n: i for i, n in enumerate(namen)}
    proben = []
    for pi, (name, (dec, opts)) in enumerate(H2.PUNKTE.items()):
        hit = np.zeros(len(L), dtype=bool)
        hit[1:] = np.isin(codes[1:], [idx[o] for o in opts]) & (codes[:-1] == idx[dec]) & (ccodes[1:] == ccodes[:-1])
        j = np.flatnonzero(hit)
        erster = np.r_[True, ccodes[j][1:] != ccodes[j][:-1]]
        proben.append(pd.DataFrame({"j": j, "punkt": pi, "option": codes[j], "erster": erster, "dauer": (sek[j] - sek[fall_anf[j]]) / 86400.0}))
    P = pd.concat(proben, ignore_index=True)

    # b(Punkt, Option) aus den Anteilen der Proben
    anteil = P.groupby(["punkt", "option"]).size() / P.groupby("punkt").size().reindex(P.groupby(["punkt", "option"]).size().index.get_level_values(0)).values
    b = (0.5 / anteil).rename("b")
    print("b(Punkt, Option): " + "; ".join(f"{list(H2.PUNKTE)[p]} {namen[o].split('|')[0]} Anteil {anteil[(p, o)]:.3f} → {b[(p, o)]:.3f}"
                                         for p, o in b.index), flush=True)

    # Tabelle über alle vorigen Token: C50 (fehlend 1) × b
    c50 = pd.read_csv(H2.TABELLE).set_index(["entscheidung", "option", "vorher"])["gewicht"]
    zeilen = []
    for (p, o), bw in b.items():
        dec = list(H2.PUNKTE.values())[p][0]
        for v in namen[:-1]:
            w0 = float(c50.get((dec, namen[o], v), 1.0))
            zeilen.append({"entscheidung": dec, "option": namen[o], "vorher": v, "c50": w0, "b": float(bw), "gewicht": w0 * float(bw)})
    tab = pd.DataFrame(zeilen)
    tab.drop(columns=["c50", "b"]).assign(schritte=np.nan)[["entscheidung", "option", "vorher", "schritte", "gewicht"]].to_csv(TABELLE, index=False)

    # Faktoren der Effekt-Schritte (Schritte wie Hebel 2)
    j, e = P["j"].to_numpy(), fall_ende[P["j"].to_numpy()]
    echt = np.minimum(H2.SUFFIX, e - 1 - j)
    laenge = echt + (echt < H2.SUFFIX)
    probe = np.repeat(np.arange(len(P)), laenge)
    k = np.arange(laenge.sum()) - np.repeat(np.cumsum(laenge) - laenge, laenge) + 1
    pos = np.repeat(j, laenge) + k
    ist_eos = k > np.repeat(echt, laenge)
    nxt = np.where(ist_eos, EOS, codes[np.minimum(pos, len(codes) - 1)])
    prev = codes[pos - 1]
    punkt, option = P["punkt"].to_numpy()[probe], P["option"].to_numpy()[probe]
    dec_namen = [v[0] for v in H2.PUNKTE.values()]
    schluessel = pd.MultiIndex.from_arrays([np.array(dec_namen)[punkt], np.array(namen)[option], np.array(namen)[prev]])
    w_c50 = c50.reindex(schluessel).fillna(1.0).to_numpy()
    w_b = b.reindex(pd.MultiIndex.from_arrays([punkt, option])).to_numpy()
    gewichte = {"C50": w_c50 / w_c50.mean(), "C50 × b": (w_c50 * w_b) / (w_c50 * w_b).mean()}

    pk = {n: i for i, n in enumerate(H2.PUNKTE)}
    b_p = betrag[P["j"].to_numpy()]
    konzept, nachlegen = P.punkt.to_numpy() == pk["annehmen_bei_konzept"], P.punkt.to_numpy() == pk["angebot_nachlegen"]
    an, vv = P.option.to_numpy() == idx["A_Accepted|complete"], P.option.to_numpy() == idx["W_Complete application|start"]
    se, we = P.option.to_numpy() == idx["O_Sent (mail and online)|complete"], P.option.to_numpy() == idx["O_Create Offer|complete"]
    erst, dauer = P.erster.to_numpy(), P.dauer.to_numpy()

    def erster_schritt(maske_probe, vorgaenger=None, schritt=None):
        m = maske_probe[probe]
        if schritt is not None:
            return m & (k == schritt)
        m = m & (prev == idx[vorgaenger])
        s = pd.Series(np.flatnonzero(m)).groupby(probe[np.flatnonzero(m)]).first()
        out = np.zeros(len(nxt), dtype=bool)
        out[s.values] = True
        return out
    k3_gruppe = nachlegen & se & erst & (dauer >= 1.71)
    wc = np.isin(nxt, [idx[n] for n in namen if n.startswith("W_Call after offers|")]) & k3_gruppe[probe]
    erst_wc = pd.Series(np.flatnonzero(wc)).groupby(probe[wc]).first()
    vor_k3 = namen[int(pd.Series(prev[erst_wc.values]).mode()[0])]
    effekte = {"K1": (konzept & an & (b_p >= 11000), dict(vorgaenger="W_Call after offers|ate_abort")),
               "K2": (konzept & vv & (b_p < 11000), dict(vorgaenger="A_Complete|complete")),
               "K3": (k3_gruppe, dict(vorgaenger=vor_k3)),
               "K4": (nachlegen & we & erst & (dauer < 0.84), dict(schritt=1)),
               "alle Schritte nach Zusatzangebot": (nachlegen & we, dict(schritt=None, vorgaenger=None))}
    zeilen = []
    for name, (maske, wo) in effekte.items():
        m = maske[probe] if wo.get("vorgaenger") is None and wo.get("schritt") is None else erster_schritt(maske, **wo)
        z = {"Effekt": name, "Schritte": int(m.sum())}
        for s, w in gewichte.items():
            z[f"Faktor {s}"] = float(w[m].mean())
            z[f"Anteil Verlust {s}"] = float(w[m].sum() / w.sum())
        zeilen.append(z)
    T = pd.DataFrame(zeilen).set_index("Effekt")
    verteilung = {s: np.percentile(w, [1, 50, 99, 100]) for s, w in gewichte.items()}
    f3 = lambda x: f"{x:.4f}"  # noqa: E731
    text = (f"# Optionen je Wahlpunkt ausbalanciert: C50 × b ({time.strftime('%Y-%m-%d %H:%M')})\n\n"
            f"4-facher v3-Log, {len(P)} Wahlpunkt-Proben, {len(nxt)} Decoder-Schritte. b = 0,5 / Anteil der Option:\n\n"
            + "\n".join(f"- {list(H2.PUNKTE)[p]}: {namen[o]} Anteil {anteil[(p, o)]:.3f} → b {b[(p, o)]:.3f}" for p, o in b.index)
            + f"\n\nTabelle {TABELLE.name}: {len(tab)} Zeilen (alle vorigen Token), Gewicht {tab.gewicht.min():.3f} … {tab.gewicht.max():.3f}.\n\n"
            f"Faktor = mittleres Gewicht der Effekt-Schritte, Mittel 1 über alle Schritte:\n\n```\n{T.T.to_string(float_format=f3)}\n```\n\n"
            "Verteilung je Schritt (1 % / Median / 99 % / max): "
            + "; ".join(f"{s} " + " / ".join(f"{v:.2f}" for v in q) for s, q in verteilung.items()) + f"\n\nLaufzeit {time.time() - start:.0f} s\n")
    (HERE/"ausgleich_tabelle.md").write_text(text)
    print(text, flush=True)


if __name__ == "__main__":
    main()
