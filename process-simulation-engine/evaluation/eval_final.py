"""
Endgültige Auswertung des Simulators für die Präsentation: ein Bank-Lauf gegen den echten BPIC17-Log, je KPI ein Bild in
evaluation/final_pictures/ (dazu kennzahlen.csv/.md mit den Zahlen und daten/ mit den Tabellen hinter den Bildern).

Bank-Lauf: der Simulator ohne Policy (Simulator.run(policy=None), wie die Policy "bank" der Online-Auswertung). An jedem
Wahlpunkt zieht das Next-Event-Modell die Fortsetzung so, wie die Bank im echten Log entschieden hat, und die Zuteilung
aus dem Katalog (lauf.zuteilung, BPIC17: learned) wählt die Mitarbeiter. Kein Zufall an den Wahlpunkten (kein RCT).

Die 60.000 Fälle kommen aus 2 Bank-Läufen à 30.000 (Seeds 0 und 1, --laeufe): Mit echter Ankunftslast (86 je Tag) reichen
30.000 Fälle bis Mitte Dezember 2016, also bleibt jeder Lauf im Jahr des echten Logs. Ein einzelner Lauf mit 60.000
Fällen liefe bis Ende 2017; das Modell sieht den Startmonat des Falls, beschnitten auf die Monate des Logs, und behandelt
alle Fälle ab 2017 wie die am Logende abgeschnittenen (Lauf vom 26.11.: 2017er Fälle 20,1 statt 22,6 Tage, 4,9 % ohne
Antragsstatus statt 0,7 %, bewilligt 50,5 statt 55,8 %).

Die simulierten Logs werden je Lauf zwischengespeichert (evaluation/output/eval_final/); neue Bilder brauchen dann nur
Sekunden. Hat sich der Simulator seit dem Zwischenspeicher geändert, warnt das Skript (dann --neu-simulieren).

Aufruf aus process-simulation-engine/:
    .venv/bin/python evaluation/eval_final.py                        # alle KPIs; simuliert nur ohne Zwischenspeicher
    .venv/bin/python evaluation/eval_final.py --kpis durchlaufzeit events_je_fall
    .venv/bin/python evaluation/eval_final.py --liste                # die KPIs und ihre Bilder
    .venv/bin/python evaluation/eval_final.py --neu-simulieren       # Bank-Läufe neu (2 × 30.000 Fälle, etwa 9 min)
    .venv/bin/python evaluation/eval_final.py --formate png pdf --schlicht   # auch PDF; ohne Titel und Fußzeile

Definitionen (gleich für beide Logs, nach den gemeinsamen Schritten des Preprocessings):
- Aktivität = concept:name ohne Lifecycle; Directly-Follows = zwei direkt aufeinanderfolgende Events desselben Falls.
- Variante = Folge der Aktivitäten aller Events eines Falls (--variante complete: nur complete-Events, lifecycle:
  Aktivität und Lifecycle).
- Durchlaufzeit = erstes bis letztes Event des Falls. Zwischenankunftszeit = Abstand aufeinanderfolgender Fallstarts.
- Zeit je Aktivität = Abstand vom vorigen Event desselben Falls bis zu einem Event dieser Aktivität.
- Prozess-Outcome = der letzte Antragsstatus des Falls: A_Pending (bewilligt), A_Denied (abgelehnt), A_Cancelled
  (storniert), sonst ohne Abschluss.
- Arbeitslast = Anteil der Events je Mitarbeiter, ohne Systemnutzer (User_1).
- Kennzahlen, die von der Loggröße abhängen (Jaccard der Kanten, Varianten), zusätzlich mit gleich großen Stichproben:
  zwei Hälften des echten Logs gegeneinander als Referenz, und gleich viele simulierte Fälle gegen dieselbe Hälfte.
"""
import argparse
import hashlib
import json
import os
import sys
import textwrap
import time
import traceback
from dataclasses import dataclass, field
from pathlib import Path

for _name in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS", "TF_NUM_INTRAOP_THREADS", "TF_NUM_INTEROP_THREADS"):
    os.environ.setdefault(_name, "1")
os.environ.setdefault("CUDA_VISIBLE_DEVICES", "")
os.environ.setdefault("TF_CPP_MIN_LOG_LEVEL", "3")

HERE = Path(__file__).resolve().parent
ENGINE = HERE.parent
ROOT = ENGINE.parent
sys.path[:0] = [str(ENGINE), str(ROOT / "prescriptive"), str(ROOT)]

import matplotlib  # noqa: E402

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402
from matplotlib.ticker import FuncFormatter, NullLocator  # noqa: E402

DATASET = "bpic17"
CASE, ACT, LIFE, TIME, RES = "case:concept:name", "concept:name", "lifecycle:transition", "time:timestamp", "org:resource"
DEFAULT_OUT = HERE / "final_pictures"
CACHE = HERE / "output" / "eval_final"
# Was den Bank-Lauf bestimmt: ändert sich eine dieser Dateien, ist der Zwischenspeicher veraltet
SOURCES = [
    "prescriptive/catalog.yaml",
    "process-simulation-engine/simulation/case_engine_lifecycle_aware.py",
    "process-simulation-engine/simulation/dataset_simulator.py",
    "process-simulation-engine/next_event_prediction/event_time_model.py",
    "process-simulation-engine/interventions/__init__.py",
    "process-simulation-engine/interventions/work_state.py",
    "process-simulation-engine/resources/case_allocation.py",
    "process-simulation-engine/resources/BPIC2017/allocation/learned_allocation.py",
    "process-simulation-engine/resources/daily_roster.py",
    "process-simulation-engine/Instance Spawn Rate/BPIC2017/resample_days.py",
    "process-simulation-engine/case_attributes/BPIC2017/simulator.py",
    "process-simulation-engine/models/next_event/bpic17/model.weights.h5",
]

# Farben: Kategorien 1 und 2 der Referenzpalette (dataviz), für alle Paare farbenblind-sicher
REAL, SIM = "Echt", "Simuliert"
COLORS = {REAL: "#257de0", SIM: "#f47230"}
INK, MUTED, LABEL, AXIS, GRID, NEUTRAL = "#191919", "#666666", "#444444", "#bdbdbd", "#e6e6e6", "#9e9e9e"

STATUS = {"A_Pending": "Bewilligt\n(A_Pending)", "A_Denied": "Abgelehnt\n(A_Denied)", "A_Cancelled": "Storniert\n(A_Cancelled)"}
NO_STATUS = "Ohne Abschluss"
VARIANT_MODES = {"aktivitaet": "Aktivitätsfolge aller Events", "complete": "Aktivitätsfolge der complete-Events",
                 "lifecycle": "Aktivität und Lifecycle aller Events"}
TIME_TICKS = [(1, "1 s"), (10, "10 s"), (60, "1 min"), (600, "10 min"), (3600, "1 h"), (6 * 3600, "6 h"), (86400, "1 Tag"),
              (7 * 86400, "1 Woche"), (30 * 86400, "30 Tage")]
# Mindestanteil der Fälle, in denen eine Kante vorkommt, damit sie zum DFG zählt (0: in mindestens einem Fall)
EDGE_THRESHOLDS = [(0.0, "≥ 1 Fall"), (0.0001, "≥ 0,01 %"), (0.001, "≥ 0,1 %"), (0.005, "≥ 0,5 %"), (0.01, "≥ 1 %"), (0.05, "≥ 5 %")]


# ------------------------------------------------------------------------------------------------ Zahlen und Stil

def de(value, digits=1):
    """Zahl im deutschen Format (Tausenderpunkt, Dezimalkomma)."""
    if value is None or not np.isfinite(value):
        return "–"
    return f"{value:,.{digits}f}".replace(",", "§").replace(".", ",").replace("§", ".").replace("-", "−")


def de_tick(value, _=None):
    return de(value, 2).rstrip("0").rstrip(",")


def de_log_tick(value, _=None):
    """Marke einer logarithmischen Achse: so viele Nachkommastellen, wie die Zehnerpotenz braucht (0,001)."""
    if value <= 0:
        return ""
    return de(value, max(0, int(-np.floor(np.log10(value) + 1e-9))))


def percent_change(real, simulated):
    return 100 * (simulated - real) / real if real else float("nan")


def signed(value, digits=1, unit=" %"):
    return ("+" if value > 0 else "") + de(value, digits) + unit


def style():
    plt.rcParams.update({
        "figure.facecolor": "white", "axes.facecolor": "white", "savefig.facecolor": "white",
        "font.family": "DejaVu Sans", "font.size": 13, "text.color": INK,
        "axes.edgecolor": AXIS, "axes.linewidth": 0.8, "axes.labelcolor": INK, "axes.labelsize": 13,
        "axes.titlesize": 14, "axes.titlecolor": INK, "axes.titlelocation": "left", "axes.titlepad": 12,
        "axes.spines.top": False, "axes.spines.right": False, "axes.axisbelow": True, "axes.grid": False,
        "grid.color": GRID, "grid.linewidth": 0.8, "grid.linestyle": "-",
        "xtick.color": AXIS, "ytick.color": AXIS, "xtick.labelcolor": LABEL, "ytick.labelcolor": LABEL,
        "xtick.labelsize": 12, "ytick.labelsize": 12, "legend.frameon": False, "legend.fontsize": 12,
    })


def legend(ax, labels, kind="line", **kw):
    """Legende für Echt und Simuliert (Linien oder Flächen), Text in Textfarbe."""
    if kind == "line":
        handles = [Line2D([0], [0], color=COLORS[name], lw=2.5) for name in labels]
    else:
        handles = [plt.Rectangle((0, 0), 1, 1, color=COLORS[name]) for name in labels]
    ax.legend(handles, list(labels.values()), labelcolor=INK, **kw)


def stairs(ax, values, bins, color):
    """Histogramm als Treppenlinie: Anteil der Werte je Klasse in %."""
    counts, edges = np.histogram(values, bins=bins)
    ax.stairs(100 * counts / max(len(values), 1), edges, color=color, lw=2)


def ecdf(ax, values, color):
    values = np.sort(np.asarray(values, dtype=float))
    ax.step(values, 100 * np.arange(1, len(values) + 1) / len(values), where="post", color=color, lw=2)


def time_axis(ax, low, high, axis="x"):
    """Logarithmische Zeitachse in Sekunden mit lesbaren Marken (1 s, 1 min, 1 h, 1 Tag, ...)."""
    ticks = [(value, label) for value, label in TIME_TICKS if low <= value <= high]
    if axis == "x":
        ax.set_xscale("log")
        ax.set_xlim(low, high)
        ax.set_xticks([v for v, _ in ticks], [label for _, label in ticks])
        ax.xaxis.set_minor_locator(NullLocator())
    else:
        ax.set_yscale("log")
        ax.set_ylim(low, high)
        ax.set_yticks([v for v, _ in ticks], [label for _, label in ticks])
        ax.yaxis.set_minor_locator(NullLocator())


def ks(a, b):
    """Kolmogorov-Smirnov-Abstand zweier Stichproben (0 = gleich, 1 = getrennt)."""
    a, b = np.sort(np.asarray(a, dtype=float)), np.sort(np.asarray(b, dtype=float))
    values = np.concatenate([a, b])
    return float(np.max(np.abs(np.searchsorted(a, values, "right") / len(a) - np.searchsorted(b, values, "right") / len(b))))


def gini(values):
    values = np.sort(np.asarray(values, dtype=float))
    n = len(values)
    return float((2 * np.arange(1, n + 1) - n - 1).dot(values) / (n * values.sum())) if n and values.sum() else float("nan")


def total_variation(a: pd.Series, b: pd.Series):
    """Abstand zweier Anteilsverteilungen in Prozentpunkten (0 = gleich, 100 = getrennt)."""
    a, b = a.align(b, fill_value=0)
    return 50 * float((a / a.sum() - b / b.sum()).abs().sum())


# ------------------------------------------------------------------------------------------------ Logs

@dataclass
class Prepared:
    """Ein Log, aufbereitet für die KPIs: Events in Fallreihenfolge und eine Zeile je Fall."""
    events: pd.DataFrame  # CASE, ACT, LIFE, TIME, RES, gap (Sekunden seit dem vorigen Event des Falls), next (Folgeaktivität)
    cases: pd.DataFrame  # je Fall: start, end, days, events, status
    _variants: dict = field(default_factory=dict)
    _edges: pd.DataFrame = None

    def variants(self, mode):
        """Variante je Fall (in der Reihenfolge von cases) als Zeichenkette."""
        if mode not in self._variants:
            e = self.events[self.events[LIFE] == "complete"] if mode == "complete" else self.events
            keys = e[ACT] + "|" + e[LIFE] if mode == "lifecycle" else e[ACT]
            joined = keys.groupby(e[CASE], sort=False).agg("\x1f".join)
            self._variants[mode] = joined.reindex(self.cases.index).fillna("")
        return self._variants[mode]

    def case_edges(self):
        """Je Fall jede Directly-Follows-Kante einmal (case, edge)."""
        if self._edges is None:
            e = self.events[self.events["next"].notna()]
            self._edges = pd.DataFrame({"case": e[CASE].to_numpy(), "edge": (e[ACT] + " → " + e["next"]).to_numpy()}).drop_duplicates()
        return self._edges


def prepare(df: pd.DataFrame) -> Prepared:
    columns = [CASE, ACT, LIFE, TIME] + [column for column in (RES, "lauf") if column in df.columns]
    events = df[columns].copy()
    if "lauf" not in events:
        events["lauf"] = 1
    events[TIME] = pd.to_datetime(events[TIME])
    if getattr(events[TIME].dt, "tz", None) is not None:
        events[TIME] = events[TIME].dt.tz_convert("UTC").dt.tz_localize(None)
    events = events.sort_values([CASE, TIME], kind="stable").reset_index(drop=True)
    grouped = events.groupby(CASE, sort=False)
    events["gap"] = grouped[TIME].diff().dt.total_seconds()
    events["next"] = grouped[ACT].shift(-1)
    cases = grouped[TIME].agg(start="min", end="max")
    cases["days"] = (cases["end"] - cases["start"]).dt.total_seconds() / 86400
    cases["events"] = grouped.size()
    cases["lauf"] = grouped["lauf"].first()
    last_status = events[events[ACT].isin(STATUS)].groupby(CASE)[ACT].last()
    cases["status"] = last_status.reindex(cases.index).map(STATUS).fillna(NO_STATUS)
    cases = cases.sort_values("start", kind="stable")
    return Prepared(events, cases)


def real_log() -> pd.DataFrame:
    from preprocessing import preprocess
    from prescriptive.helpers.datasets import dataset_info, load_raw_log

    return preprocess(DATASET, load_raw_log(DATASET, dataset_info(DATASET)["event_log"]), verbose=False)


def source_hashes():
    hashes = {}
    for relative in SOURCES:
        path = ROOT / relative
        hashes[relative] = hashlib.sha256(path.read_bytes()).hexdigest() if path.exists() else None
    return hashes


def simulate(real_df: pd.DataFrame, n_cases: int, seed: int):
    """Der Bank-Lauf: der Simulator ohne Policy, mit Zuteilung, Berechtigungen und Ankunftslast aus dem Katalog."""
    import interventions
    from simulation.dataset_simulator import Simulator, is_trained, model_folder

    if not is_trained(model_folder(DATASET)):
        raise SystemExit(f"Kein trainiertes Simulator-Modell in {model_folder(DATASET)}; eval_final trainiert keins.")
    simulator = Simulator(DATASET, real_df)
    print(simulator, flush=True)
    last = [time.monotonic()]

    def progress(now, engine):  # liest nur, zieht keine Zufallszahlen
        if time.monotonic() - last[0] > 30:
            print(f"  Simulationsuhr {pd.Timestamp(now, unit='s'):%Y-%m-%d} | Events {len(engine.events):,} | "
                  f"offene Fälle {len(engine.cases):,}", flush=True)
            last[0] = time.monotonic()

    started = time.time()
    events, choices = simulator.run(n_cases, policy=None, seed=seed, observer=progress, observe_hours=24)
    meta = dict(
        lauf="Bank (policy=None): Modell zieht jede Fortsetzung, keine Zufallswahl an den Wahlpunkten",
        faelle=n_cases, seed=seed, datum=time.strftime("%Y-%m-%d %H:%M"), sekunden=round(time.time() - started),
        zuteilung=interventions.run_allocation(DATASET), berechtigung=interventions.run_permissions(DATASET),
        ankunftslast=interventions.arrival_load(DATASET), wahlpunkte=[point.name for point in simulator.points],
        policy_wahlen=len(choices), modell=str(Path(simulator.model_folder).relative_to(ROOT)),
        wartezeit_auf_mitarbeiter_h_je_fall=simulator.waiting_hours / n_cases, erzwungene_zuteilungen=simulator.forced_assignments,
        quellen=source_hashes(),
    )
    return events, meta


def simulated_log(real_df: pd.DataFrame, n_cases: int, runs: int, seed: int, fresh: bool):
    """
    n_cases Fälle aus runs Bank-Läufen (Seeds seed, seed + 1, ...), je Lauf aus dem Zwischenspeicher oder neu simuliert.
    Mehrere Läufe, weil ein Lauf über das Jahr des echten Logs hinaus Fälle mit unbekanntem Startmonat erzeugt (das Modell
    sieht den Startmonat, beschnitten auf die Monate des Logs: spätere Fälle verhalten sich wie die abgeschnittenen Fälle
    vom Logende). Fallnummern bekommen den Lauf als Präfix (L1_, L2_), die Spalte lauf sagt, aus welchem Lauf ein Event ist.
    """
    from preprocessing.steps import COMMON_STEPS

    sizes = [n_cases // runs + (1 if i < n_cases % runs else 0) for i in range(runs)]
    frames, metas = [], []
    for i, size in enumerate(sizes):
        events, meta = _bank_run(real_df, size, seed + i, fresh)
        for step in COMMON_STEPS:
            events = step(events)
        if runs > 1:
            events[CASE] = f"L{i + 1}_" + events[CASE].astype(str)
        events["lauf"] = i + 1
        frames.append(events)
        metas.append(meta)
    events = pd.concat(frames, ignore_index=True)
    last_month = pd.to_datetime(real_df.groupby(CASE)[TIME].min()).max().to_period("M")
    starts = events.groupby(CASE)[TIME].min()
    outside = float((pd.to_datetime(starts).dt.to_period("M") > last_month).mean())
    if outside > 0.01:
        print(f"  WARNUNG: {100 * outside:.1f} % der simulierten Fälle starten nach {last_month} (letzter Startmonat des echten "
              f"Logs); ihren Startmonat kennt das Modell nicht -> mehr Läufe mit weniger Fällen (--laeufe)", flush=True)
    return events, metas, outside


def _bank_run(real_df: pd.DataFrame, n_cases: int, seed: int, fresh: bool):
    """Ein Bank-Lauf aus dem Zwischenspeicher oder neu simuliert (und dann gespeichert), roh wie aus der Engine."""
    log_file, meta_file = CACHE / f"bank_{n_cases}_seed{seed}.pkl", CACHE / f"bank_{n_cases}_seed{seed}.json"
    if fresh or not log_file.exists():
        print(f"Simuliere den Bank-Lauf: {n_cases:,} Fälle, Seed {seed} ...", flush=True)
        events, meta = simulate(real_df, n_cases, seed)
        CACHE.mkdir(parents=True, exist_ok=True)
        events.to_pickle(log_file)
        meta_file.write_text(json.dumps(meta, indent=2, ensure_ascii=False))
        print(f"Gespeichert: {log_file} ({meta['sekunden']} s)", flush=True)
    else:
        events, meta = pd.read_pickle(log_file), json.loads(meta_file.read_text())
        changed = [path for path, digest in source_hashes().items() if meta.get("quellen", {}).get(path) != digest]
        print(f"Bank-Lauf aus dem Zwischenspeicher: {log_file.name} vom {meta['datum']}", flush=True)
        if changed:
            print("  WARNUNG: seitdem geändert: " + ", ".join(changed) + "\n  -> für den aktuellen Simulator --neu-simulieren", flush=True)
            meta["warnung"] = "Simulator seit dem Lauf geändert: " + ", ".join(changed)
    return events, meta


# ------------------------------------------------------------------------------------------------ Ausgabe

@dataclass
class Context:
    real: Prepared
    sim: Prepared
    out: Path
    formats: list
    dpi: int
    plain: bool
    footer: str
    variant_mode: str
    repetitions: int
    system_users: set
    rows: list = field(default_factory=list)
    written: list = field(default_factory=list)

    def row(self, kpi, name, real, simulated, unit=""):
        self.rows.append(dict(KPI=kpi, Kennzahl=name, Einheit=unit, Echt=real, Simuliert=simulated,
                              Abweichung=simulated - real, Abweichung_prozent=percent_change(real, simulated)))

    def detail(self, name, frame):
        (self.out / "daten").mkdir(parents=True, exist_ok=True)
        frame.to_csv(self.out / "daten" / f"{name}.csv")

    def samples(self):
        """Gleich große Stichproben je Wiederholung: zwei disjunkte Hälften des echten Logs und gleich viele simulierte Fälle."""
        rng = np.random.default_rng(20261126)
        n_real, n_sim = len(self.real.cases), len(self.sim.cases)
        n = min(n_real // 2, n_sim)
        for _ in range(self.repetitions):
            order = rng.permutation(n_real)
            yield order[:n], order[n:2 * n], rng.choice(n_sim, n, replace=False)

    def finish(self, fig, name, title, subtitle=""):
        width, height = fig.get_size_inches()
        rect = [0, 0, 1, 1]
        if not self.plain:
            fig.text(0.18 / width, 1 - 0.22 / height, title, ha="left", va="top", fontsize=19, weight="bold", color=INK)
            top = 0.72
            if subtitle:
                lines = textwrap.fill(subtitle, int(width * 10.5))
                fig.text(0.18 / width, 1 - 0.68 / height, lines, ha="left", va="top", fontsize=13, color=MUTED, linespacing=1.3)
                top = 0.68 + 0.27 * (lines.count("\n") + 1) + 0.12
            fig.text(0.18 / width, 0.14 / height, self.footer, ha="left", va="bottom", fontsize=10, color=MUTED)
            rect = [0, 0.42 / height, 1, 1 - top / height]
        fig.tight_layout(rect=rect)
        for fmt in self.formats:
            path = self.out / f"{name}.{fmt}"
            fig.savefig(path, dpi=self.dpi)
            self.written.append(path)
        plt.close(fig)


# ------------------------------------------------------------------------------------------------ KPIs

def kpi_durchlaufzeit(c: Context):
    r, s = c.real.cases["days"].to_numpy(), c.sim.cases["days"].to_numpy()
    upper = float(np.ceil(max(np.quantile(r, 0.99), np.quantile(s, 0.99))))
    fig, (a, b) = plt.subplots(1, 2, figsize=(13.33, 6.2))
    bins = np.arange(0, upper + 1, 1)
    for name, values in ((REAL, r), (SIM, s)):
        stairs(a, values, bins, COLORS[name])
        ecdf(b, values, COLORS[name])
    a.set(xlim=(0, upper), xlabel="Durchlaufzeit (Tage)", ylabel="Anteil der Fälle je Tag (%)", title="Verteilung")
    b.set(xlim=(0, upper), ylim=(0, 100), xlabel="Durchlaufzeit (Tage)", ylabel="Fälle mit höchstens dieser Dauer (%)",
          title="Kumulierte Verteilung")
    for ax in (a, b):
        ax.grid(axis="y")
        ax.yaxis.set_major_formatter(FuncFormatter(de_tick))
    legend(b, {REAL: f"Echt (Median {de(np.median(r))} Tage)", SIM: f"Simuliert (Median {de(np.median(s))} Tage)"}, loc="lower right")
    distance = ks(r, s)
    c.finish(fig, "durchlaufzeit_verteilung", "Durchlaufzeit je Fall",
             f"KS-Abstand {de(distance, 3)} · Achsen bis zum 99. Perzentil ({de(upper, 0)} Tage)")
    c.row("Durchlaufzeit", "KS-Abstand", 0.0, distance)


def kpi_durchlaufzeit_kennzahlen(c: Context):
    r, s = c.real.cases["days"], c.sim.cases["days"]
    stats = [("Mittelwert", r.mean(), s.mean()), ("Median", r.median(), s.median()), ("90. Perzentil", r.quantile(0.9), s.quantile(0.9))]
    fig, ax = plt.subplots(figsize=(11, 6.2))
    x, width = np.arange(len(stats)), 0.36
    top = max(max(v, w) for _, v, w in stats)
    for i, (label, real, simulated) in enumerate(stats):
        for offset, name, value in ((-width / 2, REAL, real), (width / 2, SIM, simulated)):
            ax.bar(x[i] + offset, value, width, color=COLORS[name], edgecolor="white", linewidth=2)
            ax.text(x[i] + offset, value + top * 0.015, de(value), ha="center", va="bottom", fontsize=13, color=INK)
        ax.text(x[i], max(real, simulated) + top * 0.09, signed(percent_change(real, simulated)), ha="center", va="bottom",
                fontsize=12, color=MUTED)
        c.row("Durchlaufzeit", label, real, simulated, "Tage")
    ax.set_xticks(x, [label for label, _, _ in stats])
    ax.tick_params(axis="x", labelsize=13)
    ax.set(ylabel="Tage", ylim=(0, top * 1.22))
    ax.grid(axis="y")
    legend(ax, {REAL: "Echt", SIM: "Simuliert"}, kind="bar", loc="upper left")
    c.finish(fig, "durchlaufzeit_kennzahlen", "Durchlaufzeit: Mittelwert, Median, 90. Perzentil",
             "Grau über den Balken: Abweichung der Simulation vom echten Log")


def kpi_events_je_fall(c: Context):
    r, s = c.real.cases["events"].to_numpy(), c.sim.cases["events"].to_numpy()
    upper = int(np.ceil(max(np.quantile(r, 0.99), np.quantile(s, 0.99))))
    fig, ax = plt.subplots(figsize=(12, 6.2))
    bins = np.arange(0.5, upper + 1.5, 1)
    for name, values in ((REAL, r), (SIM, s)):
        stairs(ax, values, bins, COLORS[name])
        ax.axvline(values.mean(), color=COLORS[name], lw=1.2, alpha=0.9)
    ax.set(xlim=(0, upper + 1), xlabel="Events je Fall", ylabel="Anteil der Fälle (%)")
    ax.grid(axis="y")
    ax.yaxis.set_major_formatter(FuncFormatter(de_tick))
    legend(ax, {REAL: f"Echt (Ø {de(r.mean())}, Median {de(np.median(r), 0)})",
                SIM: f"Simuliert (Ø {de(s.mean())}, Median {de(np.median(s), 0)})"}, loc="upper right")
    distance = ks(r, s)
    c.finish(fig, "events_je_fall", "Events je Fall",
             f"Senkrechte Linien: Mittelwerte (Abweichung {signed(percent_change(r.mean(), s.mean()))}) · "
             f"KS-Abstand {de(distance, 3)} · Achse bis zum 99. Perzentil")
    c.row("Events je Fall", "Mittelwert", r.mean(), s.mean(), "Events")
    c.row("Events je Fall", "Median", float(np.median(r)), float(np.median(s)), "Events")
    c.row("Events je Fall", "90. Perzentil", float(np.quantile(r, 0.9)), float(np.quantile(s, 0.9)), "Events")
    c.row("Events je Fall", "KS-Abstand", 0.0, distance)


def _paired_barh(ax, labels, real, simulated, xlabel):
    """Waagerechte Balkenpaare: oben echt, darunter simuliert; die erste Zeile oben."""
    y, height = np.arange(len(labels)), 0.4
    ax.barh(y - height / 2, real, height, color=COLORS[REAL], edgecolor="white", linewidth=1.5)
    ax.barh(y + height / 2, simulated, height, color=COLORS[SIM], edgecolor="white", linewidth=1.5)
    ax.set_yticks(y, labels)
    ax.set_ylim(len(labels) - 0.4, -0.6)
    ax.tick_params(axis="y", length=0, labelcolor=INK)
    ax.set_xlabel(xlabel)
    ax.grid(axis="x")
    ax.xaxis.set_major_formatter(FuncFormatter(de_tick))


def kpi_aktivitaeten(c: Context):
    r, s = c.real.events[ACT].value_counts(), c.sim.events[ACT].value_counts()
    table = pd.DataFrame({REAL: 100 * r / r.sum(), SIM: 100 * s / s.sum()}).fillna(0).sort_values(REAL, ascending=False)
    fig, ax = plt.subplots(figsize=(13.33, 11))
    _paired_barh(ax, table.index, table[REAL], table[SIM], "Anteil an allen Events (%)")
    legend(ax, {REAL: "Echt", SIM: "Simuliert"}, kind="bar", loc="lower right")
    distance = total_variation(r, s)
    c.finish(fig, "aktivitaeten_verteilung", "Verteilung der Aktivitäten",
             f"Anteil jeder Aktivität an allen Events · Abstand der Verteilungen (Total Variation) {de(distance, 2)} Prozentpunkte")
    c.detail("aktivitaeten_verteilung", table.round(4))
    c.row("Aktivitäten", "Total-Variation-Abstand", 0.0, distance, "Prozentpunkte")
    c.row("Aktivitäten", "Anzahl Aktivitäten", float(len(r)), float(len(s)))


def kpi_directly_follows(c: Context):
    def shares(p):
        e = p.events[p.events["next"].notna()]
        counts = (e[ACT] + " → " + e["next"]).value_counts()
        return counts, 100 * counts / counts.sum()

    (rc, r), (sc, s) = shares(c.real), shares(c.sim)
    table = pd.DataFrame({REAL: r, SIM: s}).fillna(0)
    top = table.loc[table.max(axis=1).sort_values(ascending=False).index[:20]].sort_values(REAL, ascending=False)
    fig, ax = plt.subplots(figsize=(13.33, 10))
    _paired_barh(ax, top.index, top[REAL], top[SIM], "Anteil an allen Directly-Follows-Paaren (%)")
    legend(ax, {REAL: "Echt", SIM: "Simuliert"}, kind="bar", loc="lower right")
    distance = total_variation(rc, sc)
    c.finish(fig, "directly_follows_top20", "Die 20 häufigsten Directly-Follows-Beziehungen",
             f"Aktivität → direkt folgende Aktivität im selben Fall · Abstand über alle Kanten (Total Variation) {de(distance, 2)} Prozentpunkte")
    c.detail("directly_follows", table.sort_values(REAL, ascending=False).round(5))
    c.row("Directly-Follows", "Total-Variation-Abstand", 0.0, distance, "Prozentpunkte")

    both = table[(table[REAL] > 0) & (table[SIM] > 0)]
    fig, ax = plt.subplots(figsize=(10, 8.4))
    low = 10 ** np.floor(np.log10(both.min().min()))
    high = 10 ** np.ceil(np.log10(both.max().max()))
    ax.plot([low, high], [low, high], color=AXIS, lw=1, zorder=1)
    ax.text(high / 1.6, high / 1.25, "gleich häufig", ha="right", va="top", fontsize=11, color=MUTED, rotation=45, rotation_mode="anchor")
    ax.scatter(both[REAL], both[SIM], s=46, color=INK, alpha=0.65, edgecolor="white", linewidth=1, zorder=2)
    ax.set(xscale="log", yscale="log", xlim=(low, high), ylim=(low, high), xlabel="Anteil im echten Log (%, logarithmisch)",
           ylabel="Anteil in der Simulation (%, logarithmisch)")
    for axis in (ax.xaxis, ax.yaxis):
        axis.set_major_formatter(FuncFormatter(de_log_tick))
        axis.set_minor_locator(NullLocator())
    ax.grid(True)
    correlation = float(np.corrcoef(np.log10(both[REAL]), np.log10(both[SIM]))[0, 1])
    only_real, only_sim = int(((table[REAL] > 0) & (table[SIM] == 0)).sum()), int(((table[SIM] > 0) & (table[REAL] == 0)).sum())
    c.finish(fig, "directly_follows_alle_kanten", "Alle Directly-Follows-Beziehungen",
             f"Ein Punkt je Kante, die in beiden Logs vorkommt ({len(both)}) · Korrelation der logarithmierten Anteile "
             f"{de(correlation, 3)} · nur echt: {only_real}, nur simuliert: {only_sim} Kanten")
    c.row("Directly-Follows", "Korrelation log. Anteile (gemeinsame Kanten)", 1.0, correlation)


def kpi_dfg_jaccard(c: Context):
    real_edges, sim_edges = c.real.case_edges(), c.sim.case_edges()
    vocabulary = pd.Index(pd.concat([real_edges["edge"], sim_edges["edge"]]).unique())

    def coded(p, pairs):
        return p.cases.index.get_indexer(pairs["case"]), vocabulary.get_indexer(pairs["edge"])

    real_codes, sim_codes = coded(c.real, real_edges), coded(c.sim, sim_edges)

    def edge_set(codes, n_cases, chosen, threshold):
        case_code, edge_code = codes
        mask = np.zeros(n_cases, dtype=bool)
        mask[chosen] = True
        counts = np.bincount(edge_code[mask[case_code]], minlength=len(vocabulary))
        return counts >= max(1, threshold * mask.sum())

    def jaccard(a, b):
        return 100 * (a & b).sum() / (a | b).sum()

    n_real, n_sim = len(c.real.cases), len(c.sim.cases)
    everything_real, everything_sim = np.arange(n_real), np.arange(n_sim)
    rows = []
    for threshold, label in EDGE_THRESHOLDS:
        full = jaccard(edge_set(real_codes, n_real, everything_real, threshold), edge_set(sim_codes, n_sim, everything_sim, threshold))
        real_vs_real, sim_vs_real = [], []
        for half_a, half_b, sim_sample in c.samples():
            reference = edge_set(real_codes, n_real, half_a, threshold)
            real_vs_real.append(jaccard(reference, edge_set(real_codes, n_real, half_b, threshold)))
            sim_vs_real.append(jaccard(reference, edge_set(sim_codes, n_sim, sim_sample, threshold)))
        rows.append(dict(Schwelle=label, ganze_Logs=full, echt_gegen_echt=np.mean(real_vs_real), simuliert_gegen_echt=np.mean(sim_vs_real)))
    table = pd.DataFrame(rows).set_index("Schwelle")

    a_set = edge_set(real_codes, n_real, everything_real, 0)
    b_set = edge_set(sim_codes, n_sim, everything_sim, 0)
    counts = [("nur echt", int((a_set & ~b_set).sum()), COLORS[REAL]), ("in beiden", int((a_set & b_set).sum()), NEUTRAL),
              ("nur simuliert", int((b_set & ~a_set).sum()), COLORS[SIM])]
    fig, (a, b) = plt.subplots(1, 2, figsize=(13.33, 6.2), gridspec_kw={"width_ratios": [1, 1.5]})
    for i, (label, count, color) in enumerate(counts):
        a.bar(i, count, 0.6, color=color, edgecolor="white", linewidth=2)
        a.text(i, count + max(n for _, n, _ in counts) * 0.015, str(count), ha="center", va="bottom", fontsize=13, color=INK)
    a.set_xticks(range(3), [label for label, _, _ in counts])
    a.tick_params(axis="x", labelsize=13, labelcolor=INK)
    a.set(ylabel="Kanten im DFG", title=f"Ganze Logs: Jaccard {de(table['ganze_Logs'].iloc[0])} %",
          ylim=(0, max(n for _, n, _ in counts) * 1.12))
    a.grid(axis="y")
    x = np.arange(len(table))
    b.plot(x, table["echt_gegen_echt"], color=COLORS[REAL], lw=2, marker="o", markersize=8, markeredgecolor="white", markeredgewidth=1.5)
    b.plot(x, table["simuliert_gegen_echt"], color=COLORS[SIM], lw=2, marker="o", markersize=8, markeredgecolor="white", markeredgewidth=1.5)
    b.set_xticks(x, table.index)
    b.set(ylim=(0, 105), xlabel="Kante zählt, wenn sie in mindestens so vielen Fällen vorkommt", ylabel="Jaccard der Kanten (%)",
          title="Gleich große Stichproben, nach Häufigkeitsschwelle")
    b.grid(axis="y")
    legend(b, {REAL: "Echt gegen echt (zwei Hälften)", SIM: "Simuliert gegen echt (gleich viele Fälle)"}, loc="lower right")
    n = min(n_real // 2, n_sim)
    c.finish(fig, "dfg_jaccard", "Übereinstimmung der DFG-Kanten (Jaccard)",
             f"Jaccard = gemeinsame Kanten / alle Kanten · rechts je {de(n, 0)} Fälle, Mittel aus {c.repetitions} Ziehungen; "
             f"seltene Kanten senken den Wert auch zwischen zwei echten Stichproben")
    c.detail("dfg_jaccard", table.round(3))
    for label, row in table.iterrows():
        c.row("DFG-Jaccard", f"Jaccard {label} (gleich große Stichproben)", row["echt_gegen_echt"], row["simuliert_gegen_echt"], "%")
    c.row("DFG-Jaccard", "Jaccard ganze Logs (≥ 1 Fall)", 100.0, table["ganze_Logs"].iloc[0], "%")
    c.row("DFG-Jaccard", "Kanten im DFG", float(a_set.sum()), float(b_set.sum()))


def kpi_varianten(c: Context):
    mode = c.variant_mode
    r, s = c.real.variants(mode), c.sim.variants(mode)
    codes, _ = pd.factorize(pd.concat([r, s], ignore_index=True))
    real_codes, sim_codes = codes[:len(r)], codes[len(r):]
    real_vs_real, sim_vs_real = [], []
    for half_a, half_b, sim_sample in c.samples():
        reference = real_codes[half_a]
        real_vs_real.append(100 * np.isin(real_codes[half_b], reference).mean())
        sim_vs_real.append(100 * np.isin(sim_codes[sim_sample], reference).mean())
    sim_in_real = 100 * np.isin(sim_codes, real_codes).mean()
    real_in_sim = 100 * np.isin(real_codes, sim_codes).mean()

    counts_real, counts_sim = r.value_counts(), s.value_counts()
    top = counts_real.index[:10]
    table = pd.DataFrame({REAL: 100 * counts_real.reindex(top) / len(r), SIM: 100 * counts_sim.reindex(top).fillna(0) / len(s)})
    events = [0 if not v else v.count("\x1f") + 1 for v in top]
    labels = [f"V{i + 1} · {n} Events" for i, n in enumerate(events)]

    fig, (a, b) = plt.subplots(1, 2, figsize=(13.33, 6.4), gridspec_kw={"width_ratios": [1, 1.35]})
    bars = [("Echt\ngegen echt", np.mean(real_vs_real), COLORS[REAL]), ("Simuliert\ngegen echt", np.mean(sim_vs_real), COLORS[SIM])]
    for i, (label, value, color) in enumerate(bars):
        a.bar(i, value, 0.55, color=color, edgecolor="white", linewidth=2)
        a.text(i, value + 1.5, de(value) + " %", ha="center", va="bottom", fontsize=13, color=INK)
    a.set_xticks(range(2), [label for label, _, _ in bars])
    a.tick_params(axis="x", labelsize=13, labelcolor=INK)
    a.set(ylim=(0, 100), ylabel="Fälle mit bekannter Variante (%)", title="Variante kommt in der Referenz vor")
    a.grid(axis="y")
    _paired_barh(b, labels, table[REAL], table[SIM], "Anteil der Fälle (%)")
    b.set_title("Die 10 häufigsten echten Varianten")
    legend(b, {REAL: "Echt", SIM: "Simuliert"}, kind="bar", loc="lower right")
    n = min(len(r) // 2, len(s))
    c.finish(fig, "varianten_ueberlappung", "Überlappung der Trace-Varianten",
             f"Variante = {VARIANT_MODES[mode]} · Referenz: zufällige Hälfte des echten Logs ({de(n, 0)} Fälle), "
             f"Mittel aus {c.repetitions} Ziehungen · ganze Logs: {de(sim_in_real)} % der simulierten Fälle haben eine echte Variante, "
             f"{de(real_in_sim)} % der echten Fälle eine simulierte")
    detail = table.copy()
    detail.index = labels
    detail["Variante"] = [v.replace("\x1f", " → ") for v in top]
    c.detail("varianten_top10", detail.round(4))
    c.row("Varianten", f"Abdeckung gleich große Stichproben ({mode})", float(np.mean(real_vs_real)), float(np.mean(sim_vs_real)), "%")
    c.row("Varianten", f"Simulierte Fälle mit echter Variante, ganze Logs ({mode})", 100.0, sim_in_real, "%")
    c.row("Varianten", f"Echte Fälle mit simulierter Variante, ganze Logs ({mode})", 100.0, real_in_sim, "%")
    c.row("Varianten", f"Verschiedene Varianten je 1.000 Fälle ({mode})", 1000 * r.nunique() / len(r), 1000 * s.nunique() / len(s))


def kpi_outcome(c: Context):
    order = list(STATUS.values()) + [NO_STATUS]
    r = 100 * c.real.cases["status"].value_counts(normalize=True).reindex(order).fillna(0)
    s = 100 * c.sim.cases["status"].value_counts(normalize=True).reindex(order).fillna(0)
    fig, ax = plt.subplots(figsize=(12, 6.2))
    x, width = np.arange(len(order)), 0.36
    for offset, name, values in ((-width / 2, REAL, r), (width / 2, SIM, s)):
        ax.bar(x + offset, values, width, color=COLORS[name], edgecolor="white", linewidth=2)
        for xi, value in zip(x + offset, values):
            ax.text(xi, value + 0.8, de(value), ha="center", va="bottom", fontsize=12, color=INK)
    ax.set_xticks(x, order)
    ax.tick_params(axis="x", labelsize=13, labelcolor=INK)
    ax.set(ylabel="Anteil der Fälle (%)", ylim=(0, max(r.max(), s.max()) * 1.15))
    ax.grid(axis="y")
    legend(ax, {REAL: "Echt", SIM: "Simuliert"}, kind="bar", loc="upper right")
    c.finish(fig, "prozess_outcome", "Prozess-Outcome: Antragsstatus am Fallende",
             "Letzter der Status A_Pending, A_Denied, A_Cancelled im Fall; ohne Abschluss: keiner davon")
    for label in order:
        c.row("Prozess-Outcome", label.replace("\n", " "), float(r[label]), float(s[label]), "% der Fälle")


def _starts_per_run(p):
    """Fallstarts je Lauf, sortiert: Ankünfte gibt es nur innerhalb eines Laufs (mehrere Läufe laufen nebeneinander)."""
    return [starts.sort_values().reset_index(drop=True) for _, starts in p.cases.groupby("lauf")["start"]]


def _inter_arrivals(p):
    return np.concatenate([starts.diff().dt.total_seconds().dropna().to_numpy() for starts in _starts_per_run(p)])


def kpi_zwischenankunftszeit(c: Context):
    r, s = _inter_arrivals(c.real), _inter_arrivals(c.sim)
    high = max(np.quantile(r, 0.999), np.quantile(s, 0.999))
    bins = np.logspace(0, np.log10(high), 60)
    fig, ax = plt.subplots(figsize=(12, 6.2))
    for name, values in ((REAL, r), (SIM, s)):
        stairs(ax, np.clip(values, 1, None), bins, COLORS[name])
    time_axis(ax, 1, high)
    ax.set(xlabel="Zeit bis zur nächsten Fallankunft (logarithmisch)", ylabel="Anteil der Abstände (%)")
    ax.grid(axis="y")
    ax.yaxis.set_major_formatter(FuncFormatter(de_tick))
    legend(ax, {REAL: f"Echt (Median {de(np.median(r) / 60)} min)", SIM: f"Simuliert (Median {de(np.median(s) / 60)} min)"},
           loc="upper left")
    distance = ks(r, s)
    c.finish(fig, "zwischenankunftszeit", "Zwischenankunftszeit der Fälle",
             f"Abstand aufeinanderfolgender Fallstarts (je Lauf) · KS-Abstand {de(distance, 3)} · Abstände unter 1 s bei 1 s · "
             "die Simulation zieht ganze echte Tage neu (Instance Spawn Rate)")
    c.row("Zwischenankunftszeit", "Mittelwert", r.mean() / 60, s.mean() / 60, "min")
    c.row("Zwischenankunftszeit", "Median", float(np.median(r)) / 60, float(np.median(s)) / 60, "min")
    c.row("Zwischenankunftszeit", "90. Perzentil", float(np.quantile(r, 0.9)) / 60, float(np.quantile(s, 0.9)) / 60, "min")
    c.row("Zwischenankunftszeit", "KS-Abstand", 0.0, distance)


def kpi_ankunftsrate(c: Context):
    def daily(p):
        """Ankünfte je Kalendertag, je Lauf, nur in vollständig abgedeckten Wochen; die Tage aller Läufe hintereinander."""
        per_run = []
        for starts in _starts_per_run(p):
            counts = starts.dt.floor("D").value_counts().sort_index()
            counts = counts.reindex(pd.date_range(counts.index.min(), counts.index.max(), freq="D"), fill_value=0)
            counts = counts.iloc[:-1]  # der letzte Tag ist meist nur angebrochen
            # Ein Lauf endet mitten in einer Woche: deren Tage (oft nur Wochenende) würden das Wochenmittel verzerren
            week = pd.Series(list(zip(counts.index.year, (counts.index.dayofyear - 1) // 7)), index=counts.index)
            per_run.append(counts[week.map(week.value_counts()) >= 7])
        return pd.concat(per_run)

    r, s = daily(c.real), daily(c.sim)
    runs = c.sim.cases["lauf"].nunique()

    def weekly(counts):
        week = np.minimum((counts.index.dayofyear - 1) // 7 + 1, 52)
        return counts.groupby(week).mean()

    fig, (a, b) = plt.subplots(1, 2, figsize=(13.33, 6.2), gridspec_kw={"width_ratios": [1.5, 1]})
    for name, counts in ((REAL, r), (SIM, s)):
        week = weekly(counts)
        a.plot(week.index, week.to_numpy(), color=COLORS[name], lw=2)
    a.set(xlim=(1, 52), xlabel="Kalenderwoche", ylabel="Ankünfte je Tag, Mittel der Woche", title="Jahresverlauf")
    a.grid(axis="y")
    upper = max(r.max(), s.max())
    bins = np.arange(0, upper + 10, 10)
    for name, counts in ((REAL, r), (SIM, s)):
        stairs(b, counts.to_numpy(), bins, COLORS[name])
    b.set(xlabel="Ankünfte an einem Tag", ylabel="Anteil der Tage (%)", title="Verteilung je Tag")
    b.grid(axis="y")
    b.yaxis.set_major_formatter(FuncFormatter(de_tick))
    legend(a, {REAL: f"Echt (Ø {de(r.mean())} je Tag)", SIM: f"Simuliert (Ø {de(s.mean())} je Tag)"}, loc="upper left")
    span = f"{runs} Läufe über je {de(len(s) / runs / 365.25, 2)} Jahre" if runs > 1 else f"{de(len(s) / 365.25, 2)} Jahre"
    c.finish(fig, "ankunftsrate", "Ankunftsrate der Fälle",
             f"Echt: {de(len(r) / 365.25, 2)} Jahre, Simulation: {span}, Ankünfte je Lauf gezählt · "
             "in der Verteilung je Tag bilden die Wochenenden den linken Gipfel")
    weekday = lambda counts: counts[counts.index.dayofweek < 5]
    c.row("Ankunftsrate", "Ankünfte je Tag, Mittel", float(r.mean()), float(s.mean()), "Fälle")
    c.row("Ankunftsrate", "Ankünfte je Werktag, Mittel", float(weekday(r).mean()), float(weekday(s).mean()), "Fälle")
    c.row("Ankunftsrate", "Ankünfte je Tag, Standardabweichung", float(r.std()), float(s.std()), "Fälle")
    c.detail("ankunftsrate_je_kalenderwoche", pd.DataFrame({REAL: weekly(r), SIM: weekly(s)}).round(3))


def kpi_zeit_je_aktivitaet(c: Context):
    def gaps(p):
        e = p.events[p.events["gap"].notna()]
        return e.groupby(ACT)["gap"]

    def quantiles(group):
        return group.quantile([0.25, 0.5, 0.75]).unstack().rename(columns={0.25: "P25", 0.5: "Median", 0.75: "P75"}).assign(n=group.size())

    r, s = quantiles(gaps(c.real)), quantiles(gaps(c.sim))
    common = r.index[(r["n"] >= 30)].intersection(s.index[s["n"] >= 30])
    r, s = r.loc[common], s.loc[common]
    order = r["Median"].sort_values(ascending=False).index
    r, s = r.loc[order].clip(lower=1), s.loc[order].clip(lower=1)
    fig, ax = plt.subplots(figsize=(13.33, 11))
    y = np.arange(len(order))
    for offset, name, frame in ((-0.18, REAL, r), (0.18, SIM, s)):
        ax.hlines(y + offset, frame["P25"], frame["P75"], color=COLORS[name], lw=3.5)
        ax.scatter(frame["Median"], y + offset, s=70, color=COLORS[name], edgecolor="white", linewidth=1.5, zorder=3)
    high = 10 ** np.ceil(np.log10(max(r["P75"].max(), s["P75"].max())))
    time_axis(ax, 1, high)
    ax.set_yticks(y, order)
    ax.set_ylim(len(order) - 0.4, -0.6)
    ax.tick_params(axis="y", length=0, labelcolor=INK)
    ax.grid(axis="x")
    ax.set_xlabel("Zeit seit dem vorigen Event des Falls (logarithmisch)")
    handles = [Line2D([0], [0], color=COLORS[n], lw=3.5, marker="o", markersize=9, markeredgecolor="white") for n in (REAL, SIM)]
    ax.legend(handles, ["Echt", "Simuliert"], loc="lower right", labelcolor=INK)
    factor = np.exp(np.abs(np.log(s["Median"] / r["Median"])))
    c.finish(fig, "zeit_je_aktivitaet", "Zeit vor jeder Aktivität (Inter-Event Time)",
             f"Punkt: Median · Linie: mittlere 50 % (25. bis 75. Perzentil) · Werte unter 1 s bei 1 s · "
             f"Median bei {int((factor <= 2).sum())} von {len(order)} Aktivitäten höchstens um den Faktor 2 verschieden")
    detail = r.add_suffix(" echt (s)").join(s.add_suffix(" simuliert (s)"))
    c.detail("zeit_je_aktivitaet", detail.round(1))
    c.row("Zeit je Aktivität", "Aktivitäten mit Median-Abweichung ≤ Faktor 2", float(len(order)), float((factor <= 2).sum()), "Aktivitäten")


def kpi_arbeitslast(c: Context):
    def shares(p):
        e = p.events[p.events[RES].notna() & ~p.events[RES].isin(c.system_users)] if RES in p.events else p.events.iloc[:0]
        counts = e[RES].value_counts()
        return 100 * counts / counts.sum()

    r, s = shares(c.real), shares(c.sim)
    table = pd.DataFrame({REAL: r, SIM: s}).fillna(0)
    fig, (a, b) = plt.subplots(1, 2, figsize=(13.33, 6.4), gridspec_kw={"width_ratios": [1.4, 1]})
    for name, values in ((REAL, r), (SIM, s)):
        ranked = np.sort(values.to_numpy())[::-1]
        a.plot(np.arange(1, len(ranked) + 1), ranked, color=COLORS[name], lw=2)
    a.set(xlabel="Mitarbeiter, nach Arbeitslast sortiert", ylabel="Anteil an den Events (%)", title="Verteilung über die Mitarbeiter",
          xlim=(1, max(len(r), len(s))))
    a.grid(axis="y")
    a.yaxis.set_major_formatter(FuncFormatter(de_tick))
    legend(a, {REAL: f"Echt ({len(r)} Mitarbeiter, Gini {de(gini(r), 2)})", SIM: f"Simuliert ({len(s)} Mitarbeiter, Gini {de(gini(s), 2)})"},
           loc="upper right")
    high = float(np.ceil(table.max().max()))
    b.plot([0, high], [0, high], color=AXIS, lw=1, zorder=1)
    b.scatter(table[REAL], table[SIM], s=46, color=INK, alpha=0.65, edgecolor="white", linewidth=1, zorder=2)
    b.set(xlim=(0, high), ylim=(0, high), xlabel="Anteil im echten Log (%)", ylabel="Anteil in der Simulation (%)",
          title="Je Mitarbeiter")
    b.xaxis.set_major_formatter(FuncFormatter(de_tick))
    b.yaxis.set_major_formatter(FuncFormatter(de_tick))
    b.grid(True)
    correlation = float(np.corrcoef(table[REAL], table[SIM])[0, 1])
    top10 = lambda values: float(np.sort(values.to_numpy())[::-1][:10].sum())
    c.finish(fig, "arbeitslast", "Arbeitslast der Mitarbeiter",
             f"Anteil jedes Mitarbeiters an allen Events, ohne Systemnutzer ({', '.join(sorted(c.system_users))}) · "
             f"Korrelation je Mitarbeiter {de(correlation, 3)} · die 10 stärksten tragen echt {de(top10(r))} %, simuliert {de(top10(s))} %")
    c.detail("arbeitslast", table.sort_values(REAL, ascending=False).round(4))
    c.row("Arbeitslast", "Gini über die Mitarbeiter", gini(r), gini(s))
    c.row("Arbeitslast", "Anteil der 10 stärksten Mitarbeiter", top10(r), top10(s), "%")
    c.row("Arbeitslast", "Korrelation der Anteile je Mitarbeiter", 1.0, correlation)


# Name: (Funktion, Bilder, Beschreibung)
KPIS = {
    "durchlaufzeit": (kpi_durchlaufzeit, ["durchlaufzeit_verteilung"], "Verteilung der Durchlaufzeiten"),
    "durchlaufzeit_kennzahlen": (kpi_durchlaufzeit_kennzahlen, ["durchlaufzeit_kennzahlen"], "Cycle Time: Mittel, Median, P90"),
    "events_je_fall": (kpi_events_je_fall, ["events_je_fall"], "Verteilung der Events je Fall und Mittelwert"),
    "aktivitaeten": (kpi_aktivitaeten, ["aktivitaeten_verteilung"], "Activity Distribution"),
    "directly_follows": (kpi_directly_follows, ["directly_follows_top20", "directly_follows_alle_kanten"], "Häufigkeit der Directly-Follows-Beziehungen"),
    "dfg_jaccard": (kpi_dfg_jaccard, ["dfg_jaccard"], "DFG Edge Jaccard Similarity"),
    "varianten": (kpi_varianten, ["varianten_ueberlappung"], "Trace Variant Overlap"),
    "outcome": (kpi_outcome, ["prozess_outcome"], "Process Outcome Distribution (Antragsstatus)"),
    "zwischenankunftszeit": (kpi_zwischenankunftszeit, ["zwischenankunftszeit"], "Verteilung der Inter-Arrival Time"),
    "ankunftsrate": (kpi_ankunftsrate, ["ankunftsrate"], "Case Arrival Rate"),
    "zeit_je_aktivitaet": (kpi_zeit_je_aktivitaet, ["zeit_je_aktivitaet"], "Inter-Event Time per Activity"),
    "arbeitslast": (kpi_arbeitslast, ["arbeitslast"], "Workload Distribution"),
}


def write_table(out: Path, rows: list, kpis_run: list):
    """kennzahlen.csv/.md: neue Zeilen ersetzen die der gerade erzeugten KPIs, die übrigen bleiben."""
    new = pd.DataFrame(rows)
    path = out / "kennzahlen.csv"
    if path.exists() and not new.empty:
        old = pd.read_csv(path)
        old = old[~old["KPI"].isin(new["KPI"].unique())]
        new = pd.concat([old, new], ignore_index=True)
    order = {kpi: i for i, kpi in enumerate(dict.fromkeys(r["KPI"] for r in rows))}
    new = new.sort_values("KPI", key=lambda k: k.map(lambda v: order.get(v, -1)), kind="stable")
    new.to_csv(path, index=False)
    lines = ["| KPI | Kennzahl | Echt | Simuliert | Abweichung |", "|---|---|---:|---:|---:|"]
    for _, row in new.iterrows():
        unit = f" ({row['Einheit']})" if isinstance(row["Einheit"], str) and row["Einheit"] else ""
        change = signed(row["Abweichung_prozent"]) if np.isfinite(row["Abweichung_prozent"]) and row["Echt"] else signed(row["Abweichung"], 3, "")
        lines.append(f"| {row['KPI']} | {row['Kennzahl']}{unit} | {de(row['Echt'], 3)} | {de(row['Simuliert'], 3)} | {change} |")
    (out / "kennzahlen.md").write_text("\n".join(lines) + "\n")


def main():
    parser = argparse.ArgumentParser(description="Bilder für die Präsentation: Bank-Lauf des Simulators gegen den echten BPIC17-Log")
    parser.add_argument("--kpis", nargs="+", default=["alle"], choices=["alle"] + list(KPIS), metavar="KPI", help="welche KPIs (Standard alle; --liste)")
    parser.add_argument("--liste", action="store_true", help="die KPIs und ihre Bilder zeigen")
    parser.add_argument("--faelle", type=int, default=60000, help="simulierte Fälle insgesamt (Standard 60.000)")
    parser.add_argument("--laeufe", type=int, default=2,
                        help="auf so viele Bank-Läufe verteilt (Seeds seed, seed+1, ...); Standard 2, damit jeder Lauf im Jahr des echten Logs bleibt")
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--neu-simulieren", action="store_true", help="die Bank-Läufe neu simulieren statt den Zwischenspeicher zu nutzen")
    parser.add_argument("--ausgabe", type=Path, default=DEFAULT_OUT, help=f"Ordner der Bilder (Standard {DEFAULT_OUT})")
    parser.add_argument("--formate", nargs="+", default=["png"], choices=["png", "pdf", "svg"])
    parser.add_argument("--dpi", type=int, default=200)
    parser.add_argument("--schlicht", action="store_true", help="ohne Titel, Untertitel und Fußzeile (für eigene Folientitel)")
    parser.add_argument("--variante", default="aktivitaet", choices=list(VARIANT_MODES), help="Definition der Trace-Variante")
    parser.add_argument("--wiederholungen", type=int, default=20, help="Ziehungen der gleich großen Stichproben (Jaccard, Varianten)")
    args = parser.parse_args()
    if args.liste:
        for name, (_, images, description) in KPIS.items():
            print(f"{name:26s} {description:48s} -> {', '.join(i + '.png' for i in images)}")
        return
    chosen = list(KPIS) if "alle" in args.kpis else list(dict.fromkeys(args.kpis))
    out = args.ausgabe.resolve()
    out.mkdir(parents=True, exist_ok=True)
    os.chdir(ENGINE)  # Pfade der Datensätze und Modelle sind relativ zur Engine

    started = time.time()
    real_df = real_log()
    sim_df, metas, outside = simulated_log(real_df, args.faelle, args.laeufe, args.seed, args.neu_simulieren)
    from resources.datasets import system_users

    print("Bereite die Logs auf ...", flush=True)
    real, sim = prepare(real_df), prepare(sim_df)
    style()
    seeds = ", ".join(str(meta["seed"]) for meta in metas)
    runs = (f"{len(metas)} Bank-Läufen à {de(metas[0]['faelle'], 0)} Fällen (Seeds {seeds})" if len(metas) > 1
            else f"einem Bank-Lauf (Seed {seeds})")
    footer = (f"Echt: BPIC17, {de(len(real.cases), 0)} Fälle · Simuliert: {de(len(sim.cases), 0)} Fälle aus {runs}, "
              f"Zuteilung {metas[0].get('zuteilung', '?')}")
    context = Context(real, sim, out, args.formate, args.dpi, args.schlicht, footer, args.variante, args.wiederholungen,
                      set(system_users(DATASET, real_df)))
    failed = []
    for name in chosen:
        function = KPIS[name][0]
        begin = time.time()
        try:
            function(context)
            print(f"  {name}: fertig ({time.time() - begin:.0f} s)", flush=True)
        except Exception:
            failed.append(name)
            print(f"  {name}: FEHLER", flush=True)
            traceback.print_exc()
    write_table(out, context.rows, chosen)
    info = dict(erzeugt=time.strftime("%Y-%m-%d %H:%M"), kpis=chosen, variante=args.variante, wiederholungen=args.wiederholungen,
                echte_faelle=len(real.cases), simulierte_faelle=len(sim.cases),
                anteil_faelle_nach_letztem_echten_startmonat=outside, bank_laeufe=metas)
    (out / "info.json").write_text(json.dumps(info, indent=2, ensure_ascii=False))
    print(f"\n{len(context.written)} Bilder in {out} ({time.time() - started:.0f} s)", flush=True)
    for path in context.written:
        print(f"  {path.name}")
    if failed:
        raise SystemExit(f"Fehlgeschlagen: {', '.join(failed)}")


if __name__ == "__main__":
    main()
