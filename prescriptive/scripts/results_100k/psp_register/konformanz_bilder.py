"""Bilder EXTRAZWISCHENERGEBNISSE/2017/conformance/ (2026-12-01, Nutzer: „oky und mein bestes conformance modell?“): Gegenstücke zu den drei
Durchlaufzeit-Bildern für die Konformitätsaufgabe im Simulator mit Effekten v3 (Aufbau F, 12 Seeds × 200 bewertete Fälle).
  online_konformanz_v3.png   alle Online-Arme (kuenstliche_effekte_20261120/online_konformanz/<arm>_seed<s>/result.json): konform,
                             Abweichungen, Durchlaufzeit, gepaart gegen die Regel
  wahlen_konformanz_v3.png   Gegenstück zum AIPW-Richtungsbild: je Teilgruppe der Effektregeln Anteil der Online-Wahlen (erster Besuch,
                             bewertete Fälle) wie das Konformitäts-Ziel (beste Kombination laut wahrheit_f_regel.csv, wie
                             zwei_decoder_20261126/wahlen_v3.py); Kopfzeile = wahre Wirkung andere − Regel-Option auf die Abweichungen
  suffix_vorhersage_v3.png   Suffixgüte an Wahlpunkten im Simulator v3 (suffixguete_v3_20261130, auch Unterordner v3ztl / v3zts)
Aufruf im Ordner process-simulation-engine: .venv/bin/python <dieses Skript> [--neu]   (--neu: Wahlen neu aus den Online-Läufen lesen)
"""
import datetime
from pathlib import Path
import sys
import warnings

import numpy as np
import pandas as pd

OUT = Path(__file__).resolve().parent
R = OUT.parent
P = R.parents[1]
ROOT = P.parent
ZIEL = ROOT/"EXTRAZWISCHENERGEBNISSE/2017/conformance"
K = R/"kuenstliche_effekte_20261120"
ONLINE = K/"online_konformanz"
SUFFIX = R/"suffixguete_v3_20261130"
sys.path.insert(0, str(P/"scripts"))
from zwischenergebnisse import number, render  # noqa: E402

# Arme in Bildreihenfolge: (Abschnitt, [(Arm, Beschriftung)])
ARME = [
    ("Referenzen", [("bank", "Bank (keine Policy)"), ("regel", "Feste Regel (Durchlaufzeit-AIPW)"),
                    ("orakel", "Orakel Konformität (Einzelwirkung je Teilgruppe)"), ("orakel_dlz", "Orakel Durchlaufzeit")]),
    ("Causal Forest (Ziel Konformität)", [("cf_konformanz", "Causal Forest"), ("cf_rueckwaerts", "Forest je Punkt, Rückwärtsinduktion")]),
    ("PSP, nach Konformität bewertet (gezogene Suffixe → Abweichungen)", [
        ("konformanz", "T-Learner, v3-Log, 100 Ziehungen"), ("konformanz_x4", "T-Learner, 4-faches v3-Log"),
        ("konformanz_ol", "Option-Learner (8 Netze), 100 Ziehungen"), ("konformanz_ol300", "ol300: Option-Learner, 300 Ziehungen"),
        ("konformanz_ol_ro", "ol300 + Forest-Rollout später"), ("konformanz_sim", "Option-Learner, Basis nur Simulator-Log"),
        ("konformanz_sw0", "sw0: ol300 + Statik im Decoder"), ("konformanz_sw0sv", "sw0sv: sw0 + Suffix-Verlust"),
        ("konformanz_hb", "Hebel b: Gradienten je Verlust"), ("konformanz_rw", "PSP mit Rückwärtsinduktion"),
        ("konformanz_v3zdms", "v3zdms: ein Netz, zwei Decoder"), ("konformanz_v3zsw0", "v3zsw0: v3zdms + Statik im Decoder"),
        ("konformanz_v3zsi", "v3zsi: + Statik × Option"), ("konformanz_v3ztl", "v3ztl: T-Learner aus v3zdms")]),
    ("Dieselben Netze nach Durchlaufzeit bewertet", [
        ("dlz_ol300", "ol300"), ("dlz_sw0", "sw0"), ("dlz_sw0sv", "sw0sv"), ("dlz_tlsvk", "tlsvk (echter Log, kennt v3 nicht)"),
        ("dlz_v3zdms", "v3zdms"), ("dlz_v3zsw0", "v3zsw0"), ("dlz_v3zsi", "v3zsi"), ("dlz_v3ztl", "v3ztl")])]
BESTES = "konformanz_sw0sv"
# Teilgruppen der Effektregeln (Spalten des Wahlen-Bilds): (Punkt, Gruppe, Kopf, Teilgruppe)
SPALTEN = [("annehmen_bei_konzept", "betrag_ab=11000", "Konzept", "≥ 11.000"),
           ("annehmen_bei_konzept", "betrag_unter=11000", "Konzept", "< 11.000"),
           ("annehmen_nach_vervollstaendigung", "ziel_in=['Car', 'Existing loan takeover']", "nach V.", "Car / Übernahme"),
           ("annehmen_nach_vervollstaendigung", "keine", "nach V.", "übrige"),
           ("angebot_nachlegen", "dauer_unter_tage=0.84, nur_erster_besuch=True", "Nachlegen 1.", "< 0,84 d"),
           ("angebot_nachlegen", "dauer_ab_tage=0.84, nur_erster_besuch=True", "Nachlegen 1.", "0,84–1,71 d"),
           ("angebot_nachlegen", "dauer_ab_tage=0.84, nur_erster_besuch=True | dauer_ab_tage=1.71, nur_erster_besuch=True",
            "Nachlegen 1.", "≥ 1,71 d"),
           ("handle_leads", "betrag_unter=11000", "Leads", "< 11.000"), ("handle_leads", "keine", "Leads", "≥ 11.000")]
KOMBI = {("angebot_nachlegen", SPALTEN[6][1]), ("annehmen_bei_konzept", "betrag_ab=11000"), ("annehmen_nach_vervollstaendigung", "keine"),
         ("annehmen_nach_vervollstaendigung", SPALTEN[2][1])}  # beste Kombination (wie wahlen_v3.KOMBI / forest_wahlen.KOMBI)
NAMEN = {arm: name for _, arme in ARME for arm, name in arme}


def ergebnisse():
    import json
    d = pd.DataFrame([json.loads(p.read_text()) for p in ONLINE.glob("*_seed*/result.json")])
    return d[d.arm.isin(NAMEN)]


def pm(werte, digits=1, faktor=1.0):
    werte = werte.dropna() * faktor
    if len(werte) < 2:
        return "–"
    return f"{number(werte.mean(), digits, sign=True)} ± {number(werte.std(ddof=1) / np.sqrt(len(werte)), digits)}"


def online_bild(d):
    breit = d.pivot(index="seed", columns="arm")
    header = ["Arm", "Seeds", "konform", "Abweichungen\nje Fall", "Durchlaufzeit\n(d)", "konform gegen\nRegel (pp)", "Durchlaufzeit\ngegen Regel (d)"]
    rows, highlight, sections, data = [], [], [], []
    for abschnitt, arme in ARME:
        sections.append(len(rows)); highlight.append(len(rows))
        rows.append([abschnitt] + [""] * (len(header) - 1))
        for arm, name in arme:
            if arm not in breit["konform"].columns:
                continue
            k, a, z = breit["konform"][arm].dropna(), breit["abweichungen"][arm].dropna(), breit["dlz_tage"][arm].dropna()
            gk = breit["konform"][arm] - breit["konform"]["regel"]
            gz = breit["dlz_tage"][arm] - breit["dlz_tage"]["regel"]
            if arm == BESTES:
                highlight.append(len(rows))
            rows.append([name, str(len(k)), f"{number(100 * k.mean(), 1)} %", number(a.mean(), 3), number(z.mean(), 2),
                         "–" if arm == "regel" else pm(gk, 1, 100), "–" if arm == "regel" else pm(gz, 2)])
            data.append({"abschnitt": abschnitt, "arm": arm, "name": name, "seeds": len(k), "konform": k.mean(), "abweichungen": a.mean(),
                         "dlz_tage": z.mean(), "konform_gegen_regel_pp": 100 * gk.mean(), "konform_gegen_regel_se": 100 * gk.std(ddof=1) / np.sqrt(gk.count()),
                         "dlz_gegen_regel": gz.mean(), "dlz_gegen_regel_se": gz.std(ddof=1) / np.sqrt(gz.count())})
    pd.DataFrame(data).to_csv(ZIEL/"online_konformanz_v3.csv", index=False)
    note = ("Simulator mit künstlichen Effekten v3 (effekte_v3.yaml), Aufbau F: je Seed 700 Einlauf-, 200 bewertete, 1.300 Auslauffälle, "
            "12 Seeds, die Policy entscheidet nur für die bewerteten Fälle. Abweichungen je Fall gegen das Soll-Modell BPIC17_ToBe_angepasst "
            "(Alignment); konform = Anteil Fälle ohne Abweichung. Gegen Regel: gepaart je Seed, Arm minus Regel ± SE über die Seeds "
            "(konform positiv = besser, Durchlaufzeit negativ = schneller). PSP-Arme mit keyed_noise und 300 Ziehungen je Option, wenn nicht "
            "anders angegeben; Option-Learner = 8 Netze je (Wahlpunkt, Option) auf dem 4-fachen v3-Log; sw0 = Statik-Abbildung im Decoder "
            "nur über den Event-Verlust; sv = Suffix-Verlust. Untere Gruppe: dieselben Netze entscheiden nach der gezogenen Restzeit statt nach "
            "den Abweichungen. Gelb: bestes PSP (sw0sv). Quelle: prescriptive/scripts/results_100k/kuenstliche_effekte_20261120/online_konformanz "
            f"(online_konformanz.md). Stand {datetime.date.today():%d.%m.%Y}.")
    render("Online-Konformität im Simulator v3: alle Arme", header, rows, str(ZIEL/"online_konformanz_v3.png"), note,
           highlight=highlight, span=sections)


def wahlen(neu):
    """Je Arm, Seed, erstem Besuch eines Wahlpunkts in den bewerteten Fällen: Teilgruppe und ob die andere (nicht Regel-)Option gewählt wurde."""
    cache = OUT/"konformanz_wahlen_einzeln.csv"  # Zwischenspeicher (15 MB), nicht im Bildordner
    if cache.exists() and not neu:
        return pd.read_csv(cache)
    warnings.filterwarnings("ignore")
    argv, sys.argv[1:] = sys.argv[1:], []
    sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(K))
    import online_konformanz as ok
    from simulation.case_engine_lifecycle_aware import to_seconds
    sys.argv[1:] = argv
    CASE, TIME = "case:concept:name", "time:timestamp"
    orakel = ok.Orakel(ok.DLZ_WAHRHEIT, "DLZ (d)")  # nur für gruppe() und die Optionen je Punkt
    zeilen = []
    for arm in NAMEN:
        for ordner in sorted(ONLINE.glob(f"{arm}_seed*")):
            if not (ordner/"result.json").exists():
                continue
            c = pd.read_csv(ordner/"choices.csv").drop_duplicates(["case", "point"])
            erste = pd.read_pickle(ordner/"events.pkl").sort_values([CASE, TIME], kind="stable").groupby(CASE, sort=False).first()
            for z in c.itertuples():
                if z.point not in orakel.PUNKTE or z.case not in erste.index:
                    continue
                f = erste.loc[z.case]
                g = orakel.gruppe({"case:RequestedAmount": f["case:RequestedAmount"], "case:LoanGoal": f["case:LoanGoal"],
                                   "case:ApplicationType": f["case:ApplicationType"], "dauer_tage": (z.time - to_seconds(f[TIME])) / 86400}, z.point)
                zeilen.append({"arm": arm, "seed": ordner.name, "punkt": z.point, "gruppe": g, "andere": z.choice == orakel.PUNKTE[z.point][1]})
    d = pd.DataFrame(zeilen)
    d.to_csv(cache, index=False)
    return d


def wahlen_bild(w, online):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.colors import LinearSegmentedColormap
    from matplotlib.patches import Rectangle
    import aipw_richtung_bild as A
    karte = LinearSegmentedColormap.from_list("ziel", [(0, A.ROT), (0.25, "#f2a3a2"), (0.5, A.GRAU), (0.75, "#9ec5f4"), (1, A.BLAU)])
    w = w.assign(ziel=[(p, g) in KOMBI for p, g in zip(w.punkt, w.gruppe)])
    w["wie_ziel"] = w.andere == w.ziel
    anteil = w.groupby(["arm", "punkt", "gruppe"]).wie_ziel.mean()
    gesamt = w.groupby("arm").wie_ziel.mean()
    n_je = w.groupby(["punkt", "gruppe"]).size() / w.arm.nunique()
    wahr = pd.read_csv(K/"wahrheit_f_regel.csv").set_index(["Punkt", "Gruppe"])
    konform = online.groupby("arm").konform.mean()
    zeilen = []
    for abschnitt, arme in ARME:
        zeilen.append(("gruppe", abschnitt))
        zeilen += [("arm", arm) for arm, _ in arme if arm in gesamt.index]
    n_cols = len(SPALTEN)
    height = 0.36 * (len(zeilen) + 4) + 3.6
    fig = plt.figure(figsize=(19, height), dpi=150, facecolor=A.FLAECHE)
    ax = fig.add_axes([0, 0, 1, 1]); ax.set_xlim(0, 1); ax.set_ylim(0, 1); ax.axis("off")
    left, cell_w, row_h = 0.215, 0.073, 0.36 / height
    x_g = left + n_cols * cell_w + 0.01
    top = 1 - 2.1 / height
    fig.text(0.015, 1 - 0.32 / height, "Wählt das Modell je Teilgruppe die Option, die weniger Abweichungen bringt? (Simulator v3)",
             fontsize=15, fontweight="bold", color=A.TINTE, va="top")
    fig.text(0.015, 1 - 0.66 / height, "Farbe und Zahl: Anteil der Online-Wahlen (erster Besuch je Fall und Punkt, bewertete Fälle, 12 Seeds) "
             "wie das Konformitäts-Ziel der Teilgruppe (blau = wie Ziel, rot = dagegen).\nZiel = beste Kombination laut Wahrheit: andere "
             "Option, wo sie bei Regel an den übrigen Punkten weniger Abweichungen bringt, sonst Regel-Option. Rechts: Anteil über alle "
             "Wahlen und online konform.", fontsize=9.5, color=A.TINTE2, va="top", linespacing=1.4)
    for j, (_, _, kopf, teil) in enumerate(SPALTEN):
        x = left + j * cell_w + cell_w / 2
        ax.text(x, top + 1.05 * row_h, kopf, ha="center", va="bottom", fontsize=10, fontweight="bold", color=A.TINTE)
        ax.text(x, top + 0.2 * row_h, teil, ha="center", va="bottom", fontsize=8.6, color=A.TINTE2)
    ax.text(x_g + 0.05, top + 1.05 * row_h, "gesamt", ha="center", va="bottom", fontsize=10, fontweight="bold", color=A.TINTE)
    ax.text(x_g + 0.05, top + 0.2 * row_h, "wie Ziel · konform", ha="center", va="bottom", fontsize=8.6, color=A.TINTE2)
    y = top
    kopfzeilen = [("Wahrheit: andere − Regel-Option\n(Abweichungen je Fall ± SE)",
                   [f"{number(wahr.at[(p, g), 'andere−Regel Abw. (Regel sonst)'], 2, sign=True)} ± {number(wahr.at[(p, g), 'SE über Seeds'], 2)}"
                    for p, g, _, _ in SPALTEN]),
                  ("Ziel (beste Kombination)", ["andere" if (p, g) in KOMBI else "Regel" for p, g, _, _ in SPALTEN]),
                  ("Wahlen je Arm (Mittel)", [f"{n_je.get((p, g), 0):.0f}" for p, g, _, _ in SPALTEN])]
    for label, texte in kopfzeilen:
        y -= row_h * (1.3 if "\n" in label else 1)
        h = row_h * (1.3 if "\n" in label else 1)
        ax.text(0.015, y + h / 2, label, va="center", fontsize=9, fontweight="bold", color=A.TINTE, linespacing=1.2)
        for j, text in enumerate(texte):
            ax.add_patch(Rectangle((left + j * cell_w + 0.002, y + 0.06 * h), cell_w - 0.004, 0.88 * h, facecolor="#ffffff",
                                   edgecolor=A.GEDAEMPFT, linewidth=0.8))
            ax.text(left + j * cell_w + cell_w / 2, y + h / 2, text, ha="center", va="center", fontsize=8.4, color=A.TINTE)
    data = []
    for art, wert in zeilen:
        y -= row_h
        if art == "gruppe":
            ax.text(0.015, y + 0.3 * row_h, wert, va="center", fontsize=9.5, fontweight="bold", color=A.TINTE2)
            ax.plot([0.015, x_g + 0.1], [y + 0.02 * row_h] * 2, color=A.LINIE, linewidth=0.8)
            continue
        arm = wert
        ax.text(0.02, y + row_h / 2, NAMEN[arm], va="center", fontsize=9, color=A.TINTE,
                fontweight="bold" if arm == BESTES else "normal")
        eintrag = {"arm": arm, "name": NAMEN[arm]}
        for j, (p, g, kopf, teil) in enumerate(SPALTEN):
            share = anteil.get((arm, p, g), np.nan)
            eintrag[f"{kopf} {teil}"] = share
            x0 = left + j * cell_w
            if pd.isna(share):
                ax.text(x0 + cell_w / 2, y + row_h / 2, "–", ha="center", va="center", fontsize=9, color=A.GEDAEMPFT)
                continue
            ax.add_patch(Rectangle((x0 + 0.002, y + 0.06 * row_h), cell_w - 0.004, 0.88 * row_h, facecolor=karte(float(share)),
                                   edgecolor=A.FLAECHE, linewidth=1.5))
            ax.text(x0 + cell_w / 2, y + row_h / 2, f"{100 * share:.0f} %", ha="center", va="center", fontsize=9,
                    color="#ffffff" if abs(share - 0.5) > 0.3 else A.TINTE, fontweight="bold" if abs(share - 0.5) >= 0.25 else "normal")
        eintrag.update(gesamt_wie_ziel=gesamt[arm], konform=konform.get(arm, np.nan))
        ax.text(x_g + 0.05, y + row_h / 2, f"{100 * gesamt[arm]:.0f} %  ·  {number(100 * konform.get(arm, np.nan), 1)} %", ha="center",
                va="center", fontsize=9, color=A.TINTE, fontweight="bold" if arm == BESTES else "normal")
        data.append(eintrag)
    y -= 1.1 * row_h
    bar = fig.add_axes([left, y, 4 * cell_w, 0.28 * row_h])
    bar.imshow(np.linspace(0, 1, 256)[None, :], aspect="auto", cmap=karte, extent=(0, 100, 0, 1))
    bar.set_yticks([]); bar.set_xticks([0, 25, 50, 75, 100])
    labels = bar.set_xticklabels(["0 %\nimmer gegen Ziel", "25 %", "50 %", "75 %", "100 %\nimmer wie Ziel"], fontsize=8, color=A.TINTE2)
    labels[0].set_ha("left"); labels[-1].set_ha("right")
    for side in bar.spines.values():
        side.set_visible(False)
    bar.tick_params(length=0)
    note = ("Teilgruppen = Bedingungen der künstlichen Effekte v3 (Betrag, Kreditziel, Wartezeit bis Nachlegen im 1. Besuch). Wahrheit aus "
            "wahrheit_f_regel.csv: je Teilgruppe die andere Option erzwungen, an den übrigen Punkten die Regel, Mittel über Seeds (negativ = "
            "andere Option weniger Abweichungen). Die Regel-Option ist an jedem Punkt die Durchlaufzeit-Richtung (annehmen, annehmen, senden, "
            "zurückziehen). Das Orakel wählt nach der Einzelwirkung bei Bank an den übrigen Punkten (wahrheit_effekte_v3.csv) und trifft "
            "deshalb dieses Ziel nicht überall. Bank fehlt (keine Policy, keine Wahlen erfasst); v3zts wurde nicht online getestet. Untere Gruppe: Netze nach Durchlaufzeit bewertet, ihr eigenes Ziel ist ein anderes. Gesamt = "
            "Anteil über alle Wahlen (gewichtet mit der Zahl der Fälle je Teilgruppe). Quelle: kuenstliche_effekte_20261120/online_konformanz "
            f"(choices.csv, events.pkl je Seed), Berechnung wie zwei_decoder_20261126/wahlen_v3.py. Stand {datetime.date.today():%d.%m.%Y}.")
    fig.text(0.015, y - 1.25 * row_h, note, fontsize=8, color=A.TINTE2, va="top", wrap=True)
    fig.savefig(ZIEL/"wahlen_konformanz_v3.png", facecolor=A.FLAECHE)
    plt.close(fig)
    pd.DataFrame(data).to_csv(ZIEL/"wahlen_konformanz_v3.csv", index=False)


def suffix_bild():
    haupt = pd.read_csv(SUFFIX/"suffixguete_v3.csv").set_index("modell")
    gueltig = pd.read_csv(SUFFIX/"gueltigkeit_v3.csv").set_index("Quelle")
    for unter, modell in (("v3ztl", "v3ztl"), ("v3zts", "v3zts")):  # eigene Läufe (30.11.), nur das neue Modell übernehmen
        try:
            t = pd.read_csv(SUFFIX/unter/"suffixguete_v3.csv").set_index("modell")
            g = pd.read_csv(SUFFIX/unter/"gueltigkeit_v3.csv").set_index("Quelle")
        except FileNotFoundError:
            continue
        if modell in t.index:
            haupt.loc[modell] = t.loc[modell]
            if modell in g.index:
                gueltig.loc[modell] = g.loc[modell]
    namen = {"simv3 (Basis ZZ-TF1)": "Basis ZZ-TF1 auf dem v3-Log", "v3zdms": "v3zdms: ein Netz, zwei Decoder",
             "v3zsw0": "v3zsw0: v3zdms + Statik im Decoder", "v3zsi": "v3zsi: + Statik × Option", "v3zsi2": "v3zsi2: Hebel 1",
             "sw0 (Option-Netze)": "sw0: 8 Option-Netze + Statik im Decoder", "sw0sv (Option-Netze)": "sw0sv: sw0 + Suffix-Verlust",
             "v3ztl": "v3ztl: T-Learner aus v3zdms", "v3zts": "v3zts: Statik im Zeit-Decoder"}
    steps = (1, 2, 3, 5, 10, 20)
    header = ["Modell", *[f"Schritt\n{k}" for k in steps], "DLS", "Länge\nMAE", "1. Abst.\nMAE (h)", "Restzeit\nMAE (d)", "Restzeit\nBias (d)",
              "Restzeit\nCRPS (d)", "Abdeck.\n80 %", "ungültig\nje 100"]
    rows, highlight, data = [], [], []
    sim = gueltig.loc[[q for q in gueltig.index if q.startswith("Simulator")][0]]
    rows.append(["Simulator, echte Fortsetzung (Gültigkeit)", *["–"] * (len(header) - 2),
                 number(sim["Verstöße zwischen je 100 Events"] + sim["Verstöße innerhalb je 100 Events"], 1)])
    highlight.append(0)
    for modell, name in namen.items():
        if modell not in haupt.index:
            continue
        r = haupt.loc[modell]
        ungueltig = (gueltig.at[modell, "Verstöße zwischen je 100 Events"] + gueltig.at[modell, "Verstöße innerhalb je 100 Events"]) \
            if modell in gueltig.index else np.nan
        if modell.startswith("sw0sv"):
            highlight.append(len(rows))
        rows.append([name, *[f"{100 * r[f'Schritt {k}']:.0f} %" for k in steps], number(r["DLS"], 3), number(r["Suffixlänge-MAE"], 1),
                     number(r["Abstand Schritt 1 MAE (h)"], 2), number(r["Restzeit MAE (Tage)"], 2), number(r["Restzeit Fehler (Tage)"], 2, sign=True),
                     number(r["Restzeit CRPS (Tage)"], 2), f"{100 * r['Abdeckung 80 %']:.0f} %", "–" if pd.isna(ungueltig) else number(ungueltig, 2)])
        data.append({"Modell": name, **r.to_dict(), "ungueltig_je100": ungueltig})
    pd.DataFrame(data).to_csv(ZIEL/"suffix_vorhersage_v3.csv", index=False)
    note = ("Erste Entscheidung je Wahlpunkt in den Bank-Läufen des Simulators v3 (nicht im Training), Option der Bank, bis 400 Zustände je "
            "Punkt (1.600), 50 Ziehungen je Zustand wie online (option_suffixes, keyed_noise). Suffix = Events nach dem Options-Event, "
            "Schritt 1 = erstes Event danach; Restzeit ab dem Options-Event bis Fallende (echt im Mittel 20,5 Tage). Treffer, DLS, Länge, "
            "Zeitmaße wie im Durchlaufzeit-Bild (psp_suffixguete.py). Ungültig: nie beobachtete Übergänge zwischen Events plus "
            "Lifecycle-Verstöße innerhalb einer Aktivität je 100 gezogene Events, gegen 80 % des 4-fachen v3-Logs. v3ztl / v3zts: eigene "
            "Läufe mit neu gezogenen Zuständen (dort v3zdms DLS 0,383 statt 0,384). Nur an Wahlpunkten gemessen, daher nicht mit den "
            "BPIC17-Werten auf zufälligen Prefixen vergleichbar. Gelb: bestes Konformitäts-PSP (sw0sv). Quelle: "
            f"prescriptive/scripts/results_100k/suffixguete_v3_20261130. Stand {datetime.date.today():%d.%m.%Y}.")
    render("Suffix- und Zeitvorhersage im Simulator v3 (Konformitätsaufgabe)", header, rows, str(ZIEL/"suffix_vorhersage_v3.png"), note,
           highlight=highlight)


def main():
    ZIEL.mkdir(parents=True, exist_ok=True)
    d = ergebnisse()
    online_bild(d)
    wahlen_bild(wahlen("--neu" in sys.argv), d)
    suffix_bild()
    print("geschrieben:", *sorted(p.name for p in ZIEL.glob("*.png")))


if __name__ == "__main__":
    main()
