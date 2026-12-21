"""Hebel 3, Schritt 1 (2026-12-02, Nutzer: „ja, mach Schritt 1 schon parallel“): Schrittgewichte wie Hebel 2 (C50), zusätzlich mit der Zeit seit
Fallbeginn als Bedingung – ohne Training.

Anlass (befunde 12-02 09:10): K4 (nachlegen, weiteres Angebot, Falldauer < 0,84 d → O_Created in ≈ 60 % erst nach dem folgenden Event) hängt
an Option × Falldauer, nicht an einem Fallmerkmal; C50 misst nur Information über Fallmerkmale und gibt K4 deshalb nur Faktor 1,35 (K1 10,4).
Erweiterung, generisch (keine Grenze von Hand, kein Event bevorzugt):
  C50T  0,5 + 0,5 · [Σ_j I(nächstes; Fallmerkmal j | Kontext) + I(nächstes; Zeitklasse | Kontext)] / Mittel (wie C50 normiert)
  Zeitklasse = Zeit seit Fallbeginn am Eingabe-Event des Schritts (beim ersten Schritt die Option), eingeteilt in ZEITKLASSEN gleich große
  Gruppen (Quantile) INNERHALB jedes Kontexts. Miller-Madow-korrigiert wie die Fallmerkmale, Kontexte < 500 Schritte bekommen I = 0.
Proben, Kontexte (Wahlpunkt über Entscheidungs-Event, Option, voriges Event), Effekt-Schritte K1–K4 und Kennzahlen genau wie
hebel2_20261201/gewichte_analyse.py (Funktionen von dort). Das Gewicht hängt weiter nur vom Kontext ab (nicht vom Ziel, nicht von der Zeitklasse
des einzelnen Schritts) → das Optimum jedes Schritts bleibt die wahre bedingte Verteilung.
Ausgabe hier: gewichte_zeit.md, gewichte_C50T.csv (Format wie gewichte_C50.csv, für psp_model step_weights), gewichte_zeit_kontexte.csv.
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

ZEITKLASSEN = 8
TABELLE = HERE/"gewichte_C50T.csv"


def mi_merkmal(ctx_b, nxt, merkmal, kard, h_b):
    """I(nächstes; Merkmal | Kontext) je Kontext (Miller-Madow wie H2), ≥ 0."""
    ctx_bs = ctx_b * int(kard) + merkmal
    h_bs, n_bs = H2.bedingte_entropie(ctx_bs, nxt)
    kontext = h_bs.index.values // int(kard)
    h_cond = (h_bs * n_bs).groupby(kontext).sum() / n_bs.groupby(kontext).sum()
    return (h_b - h_cond.reindex(h_b.index)).clip(lower=0)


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
    ziel = pd.factorize(L["case:LoanGoal"].astype(str))[0]
    typ = pd.factorize(L["case:ApplicationType"].astype(str))[0]
    idx = {n: i for i, n in enumerate(namen)}
    print(f"Log {len(L)} Events, {len(anf)} Fälle ({time.time() - start:.0f} s)", flush=True)

    proben = []
    for pi, (name, (dec, opts)) in enumerate(H2.PUNKTE.items()):
        hit = np.zeros(len(L), dtype=bool)
        hit[1:] = np.isin(codes[1:], [idx[o] for o in opts]) & (codes[:-1] == idx[dec]) & (ccodes[1:] == ccodes[:-1])
        j = np.flatnonzero(hit)
        erster = np.r_[True, ccodes[j][1:] != ccodes[j][:-1]]
        proben.append(pd.DataFrame({"j": j, "punkt": pi, "option": codes[j], "erster": erster, "dauer": (sek[j] - sek[fall_anf[j]]) / 86400.0}))
    P = pd.concat(proben, ignore_index=True)
    j, e = P["j"].to_numpy(), fall_ende[P["j"].to_numpy()]
    echt = np.minimum(H2.SUFFIX, e - 1 - j)
    laenge = echt + (echt < H2.SUFFIX)
    probe = np.repeat(np.arange(len(P)), laenge)
    k = np.arange(laenge.sum()) - np.repeat(np.cumsum(laenge) - laenge, laenge) + 1
    pos = np.repeat(j, laenge) + k
    ist_eos = k > np.repeat(echt, laenge)
    nxt = np.where(ist_eos, EOS, codes[np.minimum(pos, len(codes) - 1)])
    prev = codes[pos - 1]
    jj = np.repeat(j, laenge)
    punkt, option = P["punkt"].to_numpy()[probe], P["option"].to_numpy()[probe]
    V = len(namen)
    ctx_b = (punkt * V + option) * V + prev
    dez = np.searchsorted(np.quantile(betrag[fall_anf[j]], np.linspace(0, 1, 11)[1:-1]), betrag[jj], side="right")
    # Zeit seit Fallbeginn am Eingabe-Event des Schritts (pos − 1; beim ersten Schritt die Option), Quantilklassen je Kontext
    dauer_schritt = (sek[pos - 1] - sek[fall_anf[pos - 1]]) / 86400.0
    rang = pd.Series(dauer_schritt).groupby(ctx_b).rank(method="first", pct=True).to_numpy()
    zeitklasse = np.minimum((rang * ZEITKLASSEN).astype(int), ZEITKLASSEN - 1)
    print(f"{len(P)} Proben, {len(nxt)} Decoder-Schritte ({time.time() - start:.0f} s)", flush=True)

    h_b, n_b = H2.bedingte_entropie(ctx_b, nxt)
    mi_statik = pd.Series(0.0, index=h_b.index)
    for merkmal, kard in ((dez, 10), (ziel[jj], ziel.max() + 1), (typ[jj], typ.max() + 1)):
        mi_statik = mi_statik.add(mi_merkmal(ctx_b, nxt, merkmal, kard, h_b), fill_value=0)
    mi_zeit = mi_merkmal(ctx_b, nxt, zeitklasse, ZEITKLASSEN, h_b)
    klein = n_b.reindex(h_b.index) < H2.MIN_SCHRITTE
    mi_statik[klein], mi_zeit[klein] = 0.0, 0.0
    gewichte = {}
    for s, mi in (("C50", mi_statik), ("C50T", mi_statik + mi_zeit)):
        w = mi.reindex(ctx_b).to_numpy()
        gewichte[s] = H2.BODEN + (1 - H2.BODEN) * w / w.mean()
    w_alt = pd.read_csv(H2.TABELLE)
    mittel = float(((mi_statik + mi_zeit) * n_b).sum() / n_b.sum())
    c = h_b.index.values
    dec_namen = [H2.PUNKTE[p][0] for p in H2.PUNKTE]
    tab = pd.DataFrame({"entscheidung": [dec_namen[x // (V * V)] for x in c], "option": [namen[(x // V) % V] for x in c],
                        "vorher": [namen[x % V] for x in c], "schritte": n_b.reindex(c).values,
                        "gewicht": H2.BODEN + (1 - H2.BODEN) * (mi_statik + mi_zeit).reindex(c).values / mittel})
    tab.to_csv(TABELLE, index=False)
    # Gegenprobe: C50 hier = gewichte_C50.csv von Hebel 2
    alt = tab[["entscheidung", "option", "vorher"]].assign(neu=H2.BODEN + (1 - H2.BODEN) * mi_statik.reindex(c).values
                                                            / float((mi_statik * n_b).sum() / n_b.sum()))
    vergleich = alt.merge(w_alt, on=["entscheidung", "option", "vorher"], how="inner")
    abweichung = float((vergleich.neu - vergleich.gewicht).abs().max())
    print(f"Gewichte fertig; Gegenprobe C50 gegen Hebel 2: {len(vergleich)} Kontexte, max |Δ| {abweichung:.2e} ({time.time() - start:.0f} s)",
          flush=True)

    # Effekt-Schritte wie Hebel 2
    def erster_schritt(maske_probe, vorgaenger=None, schritt=None):
        m = maske_probe[probe]
        if schritt is not None:
            return m & (k == schritt)
        m = m & (prev == idx[vorgaenger])
        s = pd.Series(np.flatnonzero(m)).groupby(probe[np.flatnonzero(m)]).first()
        out = np.zeros(len(nxt), dtype=bool)
        out[s.values] = True
        return out

    pk = {n: i for i, n in enumerate(H2.PUNKTE)}
    b_p = betrag[P["j"].to_numpy()]
    konzept, nachlegen = P.punkt.to_numpy() == pk["annehmen_bei_konzept"], P.punkt.to_numpy() == pk["angebot_nachlegen"]
    an, vv = P.option.to_numpy() == idx["A_Accepted|complete"], P.option.to_numpy() == idx["W_Complete application|start"]
    se, we = P.option.to_numpy() == idx["O_Sent (mail and online)|complete"], P.option.to_numpy() == idx["O_Create Offer|complete"]
    erst, dauer = P.erster.to_numpy(), P.dauer.to_numpy()
    k3_gruppe = nachlegen & se & erst & (dauer >= 1.71)
    wc = np.isin(nxt, [idx[n] for n in namen if n.startswith("W_Call after offers|")]) & k3_gruppe[probe]
    erst_wc = pd.Series(np.flatnonzero(wc)).groupby(probe[wc]).first()
    vor_k3 = namen[int(pd.Series(prev[erst_wc.values]).mode()[0])]
    effekte = {
        "K1": (konzept & an & (b_p >= 11000), dict(vorgaenger="W_Call after offers|ate_abort")),
        "K2": (konzept & vv & (b_p < 11000), dict(vorgaenger="A_Complete|complete")),
        "K3": (k3_gruppe, dict(vorgaenger=vor_k3)),
        "K4": (nachlegen & we & erst & (dauer < 0.84), dict(schritt=1)),
        "K4 Gegenstück (≥ 0,84 d)": (nachlegen & we & erst & (dauer >= 0.84), dict(schritt=1)),
    }
    zeilen = []
    for name, (maske, wo) in effekte.items():
        m = erster_schritt(maske, **wo)
        z = {"Effekt": name, "Schritte": int(m.sum()), "MI Fallmerkmale (Kontext)": float(mi_statik.reindex(ctx_b[m]).mean()),
             "MI Zeitklasse (Kontext)": float(mi_zeit.reindex(ctx_b[m]).mean())}
        for s, w in gewichte.items():
            z[f"Faktor {s}"] = float(w[m].mean())
            z[f"Anteil Verlust {s}"] = float(w[m].sum() / w.sum())
        zeilen.append(z)
    T = pd.DataFrame(zeilen).set_index("Effekt")

    def kontext_name(x):
        return f"{list(H2.PUNKTE)[x // (V * V)]} | {namen[(x // V) % V]} | nach {namen[x % V]}"
    anteil = (mi_zeit * n_b) / ((mi_statik + mi_zeit) * n_b).sum()
    top = anteil.sort_values(ascending=False).head(15)
    topz = pd.DataFrame({"Kontext": [kontext_name(x) for x in top.index], "Schritte": n_b.reindex(top.index).values,
                         "MI Zeit": mi_zeit.reindex(top.index).values, "MI Fallmerkmale": mi_statik.reindex(top.index).values,
                         "Gewicht C50": tab.set_index(c).reindex(top.index)["gewicht"].values * 0 + (
                             H2.BODEN + (1 - H2.BODEN) * mi_statik.reindex(top.index).values / float((mi_statik * n_b).sum() / n_b.sum())),
                         "Gewicht C50T": tab.set_index(c).reindex(top.index)["gewicht"].values})
    verteilung = {s: np.percentile(w, [1, 50, 99, 100]) for s, w in gewichte.items()}
    pd.DataFrame({"kontext": c, "schritte": n_b.reindex(c).values, "MI_statik": mi_statik.reindex(c).values,
                  "MI_zeit": mi_zeit.reindex(c).values, "gewicht_C50T": tab["gewicht"].values}).to_csv(HERE/"gewichte_zeit_kontexte.csv", index=False)
    f3 = lambda x: f"{x:.4f}"  # noqa: E731
    text = (f"# Hebel 3, Schritt 1: Schrittgewichte mit Zeitbedingung ({time.strftime('%Y-%m-%d %H:%M')})\n\n"
            f"Trainings-Log 4-fach v3 ({len(anf)} Fälle), {len(P)} Wahlpunkt-Proben, {len(nxt)} Decoder-Schritte. Zeitklasse = Zeit seit "
            f"Fallbeginn am Eingabe-Event, {ZEITKLASSEN} Quantilklassen je Kontext. C50 = Hebel 2 (Gegenprobe gegen gewichte_C50.csv: max |Δ| "
            f"{abweichung:.1e}), C50T = mit Zeitklasse. Faktor = mittleres Gewicht der Effekt-Schritte (wie viel stärker sie zählen als ungewichtet).\n\n"
            f"```\n{T.T.to_string(float_format=f3)}\n```\n\n"
            "Verteilung der Gewichte je Schritt (1 % / Median / 99 % / max): "
            + "; ".join(f"{s} " + " / ".join(f"{v:.2f}" for v in q) for s, q in verteilung.items()) + "\n\n"
            f"## Kontexte mit dem größten Anteil der Zeit-Information\n```\n{topz.to_string(index=False, float_format=f3)}\n```\n\n"
            f"Laufzeit {time.time() - start:.0f} s\n")
    (HERE/"gewichte_zeit.md").write_text(text)
    print(text, flush=True)


if __name__ == "__main__":
    main()
