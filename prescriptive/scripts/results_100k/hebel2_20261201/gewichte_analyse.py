"""Hebel 2, Schritt 1 (2026-12-01, Nutzer: „ja, fang mit der Vorbereitung an“): Gewichte der Decoder-Schritte aus dem Trainings-Log, ohne Training.

Frage: Wie stark steigt der Anteil der seltenen Effekt-Schritte (K1 Auslassen der Prüfung, dazu K2–K4) am Event-Verlust, wenn jeder Schritt
ein Gewicht bekommt, das nur vom Kontext abhängt (nicht vom wahren nächsten Event, nicht von der Vorhersage)? Dann bleibt das Optimum jedes
Schritts die wahre bedingte Verteilung (gewichtete Summe echter Bewertungsregeln), die Wahrscheinlichkeiten werden nicht verzerrt.

Proben wie im Training von v3zsi (only_points, 4-facher v3-Log log_x4_basisvokabular): Prefix endet am Options-Event eines Wahlpunkts, davor das
Entscheidungs-Event; Decoder-Schritte = die bis zu 60 Events danach (+ EOS, wenn der Fall vorher endet); Eingabe eines Schritts = das vorige
Event (beim ersten die Option). Kontexte und Gewichte (je auf Mittel 1 über alle Schritte normiert):
  U  gleich (heute)
  A  H(nächstes Event | voriges Event)
  B  H(nächstes Event | Wahlpunkt, Option, voriges Event)
  C  Σ_j I(nächstes Event; Fallmerkmal j | Wahlpunkt, Option, voriges Event), j = Betrag (Dezile), LoanGoal, ApplicationType
     (Miller-Madow-korrigiert, ≥ 0): wie viel die Fallmerkmale an diesem Kontext über das nächste Event verraten – generisch, alle Merkmale.
  C50 0,5 + 0,5 · C (Boden: kein Schritt verliert mehr als die Hälfte seines Gewichts); Kontexte < 500 Schritte bekommen I = 0.
     Tabelle gewichte_C50.csv (Entscheidung, Option, voriges Event → Gewicht) für psp_model step_weights.
Effekt-Schritte (Wahrheit effekte_v3.yaml):
  K1  konzept, annehmen, Betrag ≥ 11k, erster Schritt nach W_Call after offers|ate_abort (dort fehlt in ≈ 40 % die Prüfung)
  K2  konzept, vervollständigen, Betrag < 11k, erster Schritt nach A_Complete|complete (≈ 30 % doppelt)
  K3  nachlegen 1. Besuch, senden, Dauer ≥ 1,71 d, erster Schritt nach dem häufigsten Vorgänger des ersten W_Call (≈ 50 % ausgelassen)
  K4  nachlegen 1. Besuch, weiteres Angebot, Dauer < 0,84 d, erster Schritt (≈ 60 % O_Created vertauscht)
Kennzahl je Effekt und Schema: mittleres Gewicht der Effekt-Schritte (= Faktor, um den ihr Anteil am Verlust gegenüber U steigt) und Anteil am
gewichteten Verlust. Dazu: Anteil Schritte mit Gewicht < 0,05 und die Kontexte mit dem größten Gewichtsanteil.
Ausgabe gewichte_analyse.md / gewichte_kontexte.csv hier. Aufruf: <venv-python> <dieses Skript>
"""
from pathlib import Path
import time

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
LOG = ROOT/"prescriptive/scripts/results_100k/sim_basis_20261123/log_x4_basisvokabular.pkl"
CASE, ACT, LC, TIME = "case:concept:name", "concept:name", "lifecycle:transition", "time:timestamp"
SUFFIX = 60
PUNKTE = {  # Name: (Entscheidungs-Token, Options-Token) wie PSPModel.points (catalog_neue_punkte_zuteilung_random)
    "angebot_nachlegen": ("O_Created|complete", ["O_Sent (mail and online)|complete", "O_Create Offer|complete"]),
    "annehmen_bei_konzept": ("A_Concept|complete", ["W_Complete application|start", "A_Accepted|complete"]),
    "annehmen_nach_vervollstaendigung": ("W_Complete application|suspend", ["W_Complete application|resume", "A_Accepted|complete"]),
    "handle_leads": ("W_Handle leads|schedule", ["W_Handle leads|withdraw", "W_Handle leads|start"]),
}
SCHEMATA = ["U", "A", "B", "C", "C50"]
BODEN = 0.5  # C50: Gewicht = BODEN + (1 − BODEN) · C (jeder Schritt behält mindestens die Hälfte seines heutigen Gewichts)
MIN_SCHRITTE = 500  # Kontexte mit weniger Schritten: I = 0 (Schätzung zu unsicher), also Gewicht BODEN
TABELLE = HERE/"gewichte_C50.csv"  # Entscheidung, Option, voriges Event → Gewicht (für psp_model step_weights)


def bedingte_entropie(ctx, nxt, korrektur=True):
    """H(nxt | ctx) je Kontext (Miller-Madow), als Series über die Kontext-Codes; dazu die Zahl der Schritte je Kontext."""
    d = pd.DataFrame({"c": ctx, "n": nxt})
    zellen = d.groupby(["c", "n"], sort=False).size()
    je = zellen.groupby(level=0).sum()
    p = zellen / je.reindex(zellen.index.get_level_values(0)).values
    h = (-(p * np.log(p))).groupby(level=0).sum()
    if korrektur:
        h = h + (zellen.groupby(level=0).size() - 1) / (2 * je)
    return h, je


def main():
    start = time.time()
    L = pd.read_pickle(LOG)
    L = L.sort_values([CASE, TIME], kind="stable").reset_index(drop=True)
    tok = (L[ACT].astype(str) + "|" + L[LC].astype(str)).to_numpy()
    codes, namen = pd.factorize(tok)
    namen = list(namen) + ["EOS"]
    EOS = len(namen) - 1
    ccodes, _ = pd.factorize(L[CASE])
    anf = np.flatnonzero(np.r_[True, ccodes[1:] != ccodes[:-1]])
    ende = np.r_[anf[1:], len(L)]
    fall_ende = np.repeat(ende, ende - anf)
    fall_anf = np.repeat(anf, ende - anf)
    sek = pd.to_datetime(L[TIME], utc=True).astype("int64").to_numpy() / 1e9
    betrag = pd.to_numeric(L["case:RequestedAmount"], errors="coerce").fillna(0).to_numpy()
    ziel = pd.factorize(L["case:LoanGoal"].astype(str))[0]
    typ = pd.factorize(L["case:ApplicationType"].astype(str))[0]
    idx = {n: i for i, n in enumerate(namen)}
    print(f"Log {len(L)} Events, {len(anf)} Fälle, {len(namen) - 1} Token ({time.time() - start:.0f} s)", flush=True)

    # Proben: Options-Event j mit Entscheidungs-Event davor im selben Fall
    proben = []
    for pi, (name, (dec, opts)) in enumerate(PUNKTE.items()):
        hit = np.zeros(len(L), dtype=bool)
        hit[1:] = np.isin(codes[1:], [idx[o] for o in opts]) & (codes[:-1] == idx[dec]) & (ccodes[1:] == ccodes[:-1])
        j = np.flatnonzero(hit)
        erster = np.r_[True, ccodes[j][1:] != ccodes[j][:-1]]  # erster Besuch dieses Punkts im Fall
        proben.append(pd.DataFrame({"j": j, "punkt": pi, "option": codes[j], "erster": erster,
                                    "dauer": (sek[j] - sek[fall_anf[j]]) / 86400.0}))
    P = pd.concat(proben, ignore_index=True)
    print(f"{len(P)} Proben: " + ", ".join(f"{n} {int((P.punkt == i).sum())}" for i, n in enumerate(PUNKTE)), flush=True)

    # Schritte: k = 1..min(60, echte Events danach) + EOS, wenn der Fall vorher endet
    j, e = P["j"].to_numpy(), fall_ende[P["j"].to_numpy()]
    echt = np.minimum(SUFFIX, e - 1 - j)
    laenge = echt + (echt < SUFFIX)
    probe = np.repeat(np.arange(len(P)), laenge)
    k = np.arange(laenge.sum()) - np.repeat(np.cumsum(laenge) - laenge, laenge) + 1
    pos = np.repeat(j, laenge) + k
    ist_eos = k > np.repeat(echt, laenge)
    nxt = np.where(ist_eos, EOS, codes[np.minimum(pos, len(codes) - 1)])
    prev = codes[pos - 1]
    jj = np.repeat(j, laenge)
    punkt = P["punkt"].to_numpy()[probe]
    option = P["option"].to_numpy()[probe]
    V = len(namen)
    ctx_a = prev
    ctx_b = (punkt * V + option) * V + prev
    dez = np.searchsorted(np.quantile(betrag[fall_anf[j]], np.linspace(0, 1, 11)[1:-1]), betrag[jj], side="right")
    print(f"{len(nxt)} Decoder-Schritte ({time.time() - start:.0f} s)", flush=True)

    h_a, _ = bedingte_entropie(ctx_a, nxt)
    h_b, n_b = bedingte_entropie(ctx_b, nxt)
    mi = pd.Series(0.0, index=h_b.index)
    for merkmal, kard in ((dez, 10), (ziel[jj], ziel.max() + 1), (typ[jj], typ.max() + 1)):
        ctx_bs = ctx_b * int(kard) + merkmal
        h_bs, n_bs = bedingte_entropie(ctx_bs, nxt)
        # H(nxt | ctx, merkmal) als gewichtetes Mittel über die Merkmalswerte je Kontext
        kontext = h_bs.index.values // int(kard)
        h_cond = (h_bs * n_bs).groupby(kontext).sum() / n_bs.groupby(kontext).sum()
        mi = mi.add((h_b - h_cond.reindex(h_b.index)).clip(lower=0), fill_value=0)
    mi[n_b.reindex(mi.index) < MIN_SCHRITTE] = 0.0
    w = {"U": np.ones(len(nxt)), "A": h_a.reindex(ctx_a).to_numpy(), "B": h_b.reindex(ctx_b).to_numpy(), "C": mi.reindex(ctx_b).to_numpy()}
    w = {s: v / v.mean() for s, v in w.items()}
    w["C50"] = BODEN + (1 - BODEN) * w["C"]
    mittel_c = float((mi * n_b).sum() / n_b.sum())  # = Mittel von C über die Schritte (Normierung)
    c = h_b.index.values
    dec_namen = [PUNKTE[p][0] for p in PUNKTE]
    pd.DataFrame({"entscheidung": [dec_namen[x // (V * V)] for x in c], "option": [namen[(x // V) % V] for x in c],
                  "vorher": [namen[x % V] for x in c], "schritte": n_b.reindex(c).values,
                  "gewicht": BODEN + (1 - BODEN) * mi.reindex(c).values / mittel_c}).to_csv(TABELLE, index=False)
    print(f"Gewichte fertig ({time.time() - start:.0f} s)", flush=True)

    # Effekt-Schritte: erster Schritt der Probe mit dem genannten vorigen Event
    def erster_schritt(maske_probe, vorgaenger=None, schritt=None):
        m = maske_probe[probe]
        if schritt is not None:
            m = m & (k == schritt)
        else:
            m = m & (prev == idx[vorgaenger])
            s = pd.Series(np.flatnonzero(m))
            s = s.groupby(probe[s.values]).first()  # nur das erste Auftreten je Probe
            m = np.zeros(len(nxt), dtype=bool)
            m[s.values] = True
        return m

    pk = {n: i for i, n in enumerate(PUNKTE)}
    b_p = betrag[P["j"].to_numpy()]
    konzept, nachlegen = P.punkt.to_numpy() == pk["annehmen_bei_konzept"], P.punkt.to_numpy() == pk["angebot_nachlegen"]
    an, vv = P.option.to_numpy() == idx["A_Accepted|complete"], P.option.to_numpy() == idx["W_Complete application|start"]
    se, we = P.option.to_numpy() == idx["O_Sent (mail and online)|complete"], P.option.to_numpy() == idx["O_Create Offer|complete"]
    erst, dauer = P.erster.to_numpy(), P.dauer.to_numpy()
    # K3: häufigster Vorgänger des ersten W_Call after offers in der Gruppe
    k3_gruppe = nachlegen & se & erst & (dauer >= 1.71)
    wc = np.isin(nxt, [idx[n] for n in namen if n.startswith("W_Call after offers|")]) & k3_gruppe[probe]
    erst_wc = pd.Series(np.flatnonzero(wc)).groupby(probe[wc]).first()
    vor_k3 = namen[int(pd.Series(prev[erst_wc.values]).mode()[0])]
    effekte = {
        "K1": (konzept & an & (b_p >= 11000), dict(vorgaenger="W_Call after offers|ate_abort"), "A_Validating|complete"),
        "K1 Gegenstück (< 11k)": (konzept & an & (b_p < 11000), dict(vorgaenger="W_Call after offers|ate_abort"), "A_Validating|complete"),
        "K2": (konzept & vv & (b_p < 11000), dict(vorgaenger="A_Complete|complete"), "A_Complete|complete"),
        "K3": (k3_gruppe, dict(vorgaenger=vor_k3), None),
        "K4": (nachlegen & we & erst & (dauer < 0.84), dict(schritt=1), "O_Created|complete"),
    }
    zeilen = []
    for name, (maske, wo, ziel_tok) in effekte.items():
        m = erster_schritt(maske, **wo)
        z = {"Effekt": name, "Schritte": int(m.sum()), "Anteil Schritte (U)": m.mean()}
        if ziel_tok:
            z[f"Rate {ziel_tok.split('|')[0]}"] = float((nxt[m] == idx[ziel_tok]).mean())
        else:
            z["Rate W_Call"] = float(np.isin(nxt[m], [idx[n] for n in namen if n.startswith("W_Call after offers|")]).mean())
        for s in SCHEMATA:
            z[f"Faktor {s}"] = float(w[s][m].mean())
            z[f"Anteil Verlust {s}"] = float(w[s][m].sum() / w[s].sum())
        zeilen.append(z)
    T = pd.DataFrame(zeilen).set_index("Effekt")
    klein = {s: float((w[s] < 0.05).mean()) for s in SCHEMATA}

    # größte Kontexte je Schema B / C
    def kontext_name(c):
        pr = c % V
        op = (c // V) % V
        pu = c // (V * V)
        return f"{list(PUNKTE)[pu]} | {namen[op]} | nach {namen[pr]}"
    top = {}
    for s, serie in (("B", h_b), ("C", mi)):
        anteil = (serie * n_b) / (serie * n_b).sum()
        t = anteil.sort_values(ascending=False).head(12)
        top[s] = pd.DataFrame({"Kontext": [kontext_name(c) for c in t.index], "Anteil Gewicht": t.values,
                               "Schritte": n_b.reindex(t.index).values, "Wert": serie.reindex(t.index).values})
    pd.DataFrame({"kontext": h_b.index, "schritte": n_b.values, "H_B": h_b.values, "MI_C": mi.reindex(h_b.index).values}).to_csv(
        HERE/"gewichte_kontexte.csv", index=False)
    f3 = lambda x: f"{x:.3f}"
    with open(HERE/"gewichte_analyse.md", "w") as f:
        f.write(f"# Hebel 2, Schritt 1: Gewichte der Decoder-Schritte ({time.strftime('%Y-%m-%d %H:%M')})\n\n"
                f"Trainings-Log 4-fach v3 ({len(anf)} Fälle), {len(P)} Wahlpunkt-Proben, {len(nxt)} Decoder-Schritte. Schemata: U gleich, "
                "A H(nächstes | voriges), B H(nächstes | Punkt, Option, voriges), C Σ I(nächstes; Fallmerkmal | Punkt, Option, voriges). "
                "Gewichte auf Mittel 1 normiert. Faktor = mittleres Gewicht der Effekt-Schritte (wie viel stärker sie zählen als heute).\n\n"
                f"K3-Kontext: erster Schritt nach {vor_k3}.\n\n```\n{T.T.to_string(float_format=f3)}\n```\n\n"
                f"Anteil Schritte mit Gewicht < 0,05: {', '.join(f'{s} {v:.3f}' for s, v in klein.items())}\n\n")
        for s, t in top.items():
            f.write(f"## Größte Kontexte nach Gewichtsanteil, Schema {s}\n```\n{t.to_string(index=False, float_format=f3)}\n```\n\n")
        f.write(f"Laufzeit {time.time() - start:.0f} s\n")
    print(open(HERE/"gewichte_analyse.md").read(), flush=True)


if __name__ == "__main__":
    main()
