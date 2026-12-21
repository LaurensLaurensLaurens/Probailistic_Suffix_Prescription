"""
PDF: Wie ich die Vorgehensweise des Personaleinsatzes aus der PSP-Vorhersage verstehe und wie plan_staff_week.py sie umsetzt (Wunsch des Nutzers, 16.12.2026).
Fassung 2 (16.12. nachmittags): Lauf mit Aktionen außerhalb der W_-Sessions und 300 Suffixen; die erste Fassung nannte 300 Suffixe, der Lauf dahinter hatte 100.
Kein LaTeX auf dem Server: Satz mit matplotlib (PdfPages) wie scripts/results_100k/online_lauf_beschreibung_20261208/bericht.py, Ablaufbild mit graphviz.
Liest die Ausgaben des Laufs in results/einsatzplan_aktionen/ (lauf.log, zusammenfassung.csv, wochen.csv, bedarf.npz, plan_2016-09-12.csv) und für die Kosten
der Aktionen wochen.csv des Laufs ohne Aktionen in results/einsatzplan/.

Aufruf aus multi-instance/:
    ../../../process-simulation-engine/.venv/bin/python describe_staff_planning.py
Ausgabe: results/einsatzplan_aktionen/vorgehen_einsatzplan.pdf
"""
import ast
import io
import re
from pathlib import Path

import graphviz
import matplotlib
import numpy as np
import pandas as pd

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.font_manager import FontProperties
from matplotlib.patches import FancyBboxPatch

HERE = Path(__file__).resolve().parent
RUN = HERE / "results/einsatzplan_aktionen"
BASE = HERE / "results/einsatzplan"  # Lauf ohne Aktionen (100 Suffixe), nur für die Kosten der Aktionen
OUT = RUN / "vorgehen_einsatzplan.pdf"
ACTS = ["W_Assess potential fraud", "W_Call after offers", "W_Call incomplete files", "W_Complete application", "W_Handle leads",
        "W_Personal Loan collection", "W_Shortened completion", "W_Validate application"]
METHODS = ["perfekte Voraussicht", "üblich", "PSP"]
KINDS = ["Angebot annehmen", "Antrag annehmen", "Angebot erstellen und senden", "Ablehnen", "Stornieren", "Rücklauf erfassen"]
KIND_EVENTS = {"Angebot annehmen": "O_Accepted, A_Pending", "Antrag annehmen": "A_Accepted",
               "Angebot erstellen und senden": "O_Create Offer, O_Created, O_Sent", "Ablehnen": "A_Denied, O_Refused",
               "Stornieren": "A_Cancelled, O_Cancelled", "Rücklauf erfassen": "O_Returned"}
# Farben (Okabe-Ito, feste Reihenfolge je Verfahren), Text in Textfarben
COL = {"perfekte Voraussicht": "#0072B2", "üblich": "#E69F00", "PSP": "#009E73", "Ist": "#8C8C8C"}
MARK = {"perfekte Voraussicht": "o", "üblich": "s", "PSP": "D", "Ist": "^"}
INK, INK2, GRID = "#1A1A1A", "#555555", "#E3E3E3"

plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 8, "axes.edgecolor": INK2, "axes.labelcolor": INK, "xtick.color": INK2,
                     "ytick.color": INK2, "axes.spines.top": False, "axes.spines.right": False, "axes.linewidth": 0.6,
                     "xtick.major.width": 0.6, "ytick.major.width": 0.6, "legend.frameon": False})


def de(x, nd=1, sign=False):
    if round(x, nd) == 0:
        x, sign = 0.0, False
    s = f"{x:+,.{nd}f}" if sign else f"{x:,.{nd}f}"
    return s.replace(",", "#").replace(".", ",").replace("#", ".").replace("-", "−")


def pct(x, nd=1):
    return de(100 * x, nd) + " %"


def clock(h):
    """8.25 -> 8:15"""
    return f"{int(h)}:{int(round((h - int(h)) * 60)):02d}"


def blocks_text(s):
    return " + ".join(f"{clock(float(a))}–{clock(float(b))}" for a, b in (part.split("-") for part in s.split(" + ")))


# ------------------------------------------------------------------------------------------------------------------- Satz (wie bericht.py vom 8.12.)
W, H = 8.27, 11.69
ML, MR, MT, MB = 0.85, 0.85, 0.75, 0.8
TW = W - ML - MR


class Doc:
    def __init__(self, path, title):
        self.pdf = PdfPages(path)
        self.title, self.page, self.fig, self.fig_no = title, 0, None, 0
        self._measure = plt.figure(figsize=(1, 1))
        self.renderer = self._measure.canvas.get_renderer()
        self._cache = {}
        self.new_page()

    def width(self, s, size, weight="normal"):
        key = (s, size, weight)
        if key not in self._cache:
            w, _, _ = self.renderer.get_text_width_height_descent(s, FontProperties(family="DejaVu Sans", size=size, weight=weight), ismath=False)
            self._cache[key] = w / self._measure.dpi
        return self._cache[key]

    def wrap(self, text, size, width, weight="normal", first_indent=0.0):
        lines, line, avail = [], "", width - first_indent
        for word in text.split():
            trial = word if not line else line + " " + word
            if self.width(trial, size, weight) <= avail:
                line = trial
                continue
            if line:
                lines.append(line)
                avail = width
            line = word
        if line:
            lines.append(line)
        return lines

    def new_page(self):
        if self.fig is not None:
            self._finish()
        self.page += 1
        self.fig = plt.figure(figsize=(W, H))
        self.y = MT

    def _finish(self):
        f = self.fig
        if self.page > 1:
            f.text(ML / W, 1 - 0.45 / H, self.title, fontsize=7, color=INK2, va="center")
            f.add_artist(plt.Line2D([ML / W, 1 - MR / W], [1 - 0.55 / H, 1 - 0.55 / H], color=GRID, lw=0.6))
        f.text(1 - MR / W, 0.45 / H, str(self.page), fontsize=7.5, color=INK2, ha="right", va="center")
        self.pdf.savefig(f)
        plt.close(f)

    def need(self, h):
        if self.y + h > H - MB:
            self.new_page()

    def T(self, x, y, s, **kw):
        self.fig.text(x / W, 1 - y / H, s, va="top", **kw)

    def title_block(self, title, subtitle, meta):
        self.y = 1.3
        for line in self.wrap(title, 19, TW, weight="bold"):
            self.T(ML, self.y, line, fontsize=19, weight="bold", color=INK)
            self.y += 0.36
        self.y += 0.14
        for line in self.wrap(subtitle, 12, TW):
            self.T(ML, self.y, line, fontsize=12, color=INK2)
            self.y += 0.24
        self.y += 0.1
        for line in self.wrap(meta, 8.5, TW):
            self.T(ML, self.y, line, fontsize=8.5, color=INK2)
            self.y += 0.17
        self.y += 0.28

    def heading(self, text, level=1, keep=0.5):
        size = {1: 14, 2: 11, 3: 9.5}[level]
        gap = {1: 0.28, 2: 0.18, 3: 0.12}[level]
        self.need(gap + size / 72 * 1.4 + keep)
        self.y += gap
        self.T(ML, self.y, text, fontsize=size, weight="bold", color=INK)
        self.y += size / 72 * 1.5
        if level == 1:
            self.fig.add_artist(plt.Line2D([ML / W, 1 - MR / W], [1 - (self.y - 0.04) / H] * 2, color=GRID, lw=0.8))
            self.y += 0.06

    def para(self, text, size=9, lead=None, indent=0.0, color=INK, after=0.08):
        lh = size / 72 * 1.38
        lead_w = self.width(lead + " ", size, "bold") if lead else 0.0
        for i, line in enumerate(self.wrap(text, size, TW - indent, first_indent=lead_w)):
            self.need(lh)
            x = ML + indent
            if i == 0 and lead:
                self.T(x, self.y, lead, fontsize=size, weight="bold", color=color)
                x += lead_w
            self.T(x, self.y, line, fontsize=size, color=color)
            self.y += lh
        self.y += after

    def bullets(self, items, size=9, indent=0.18, numbered=False):
        lh = size / 72 * 1.38
        for n, item in enumerate(items, 1):
            lead = None
            if isinstance(item, tuple):
                lead, item = item
            lead_w = self.width(lead + " ", size, "bold") if lead else 0.0
            lines = self.wrap(item, size, TW - indent - 0.12, first_indent=lead_w)
            self.need(lh * min(len(lines), 2))
            self.T(ML + indent - 0.16, self.y, f"{n}." if numbered else "•", fontsize=size, color=INK2)
            for i, line in enumerate(lines):
                self.need(lh)
                x = ML + indent
                if i == 0 and lead:
                    self.T(x, self.y, lead, fontsize=size, weight="bold", color=INK)
                    x += lead_w
                self.T(x, self.y, line, fontsize=size, color=INK)
                self.y += lh
            self.y += 0.035
        self.y += 0.06

    def box(self, title, items, size=8.8, fill="#F3F6FA", edge="#C9D6E3"):
        lh = size / 72 * 1.4
        wrapped = []
        for lead, text in items:
            lw = self.width(lead + " ", size, "bold") if lead else 0.0
            wrapped.append((lead, lw, self.wrap(text, size, TW - 0.5, first_indent=lw)))
        h = 0.42 + sum(len(w[2]) * lh + 0.05 for w in wrapped) + 0.1
        self.need(h + 0.1)
        top = self.y
        self.fig.add_artist(FancyBboxPatch((ML / W, 1 - (top + h) / H), TW / W, h / H, boxstyle="round,pad=0,rounding_size=0.008",
                                           transform=self.fig.transFigure, facecolor=fill, edgecolor=edge, lw=0.8))
        self.T(ML + 0.2, top + 0.14, title, fontsize=10, weight="bold", color=INK)
        y = top + 0.42
        for lead, lw, lines in wrapped:
            for i, line in enumerate(lines):
                x = ML + 0.25
                if i == 0 and lead:
                    self.fig.text(x / W, 1 - y / H, lead, fontsize=size, weight="bold", color=INK, va="top")
                    x += lw
                self.fig.text(x / W, 1 - y / H, line, fontsize=size, color=INK, va="top")
                y += lh
            y += 0.05
        self.y = top + h + 0.15

    def table(self, header, rows, colw, size=8, align=None):
        lh = size / 72 * 1.35
        colw = np.asarray(colw, dtype=float) / np.sum(colw) * TW
        align = align or ["left"] * len(header)

        def height(row, weight):
            return max(len(self.wrap(str(c), size, colw[i] - 0.08, weight=weight) or [""]) for i, c in enumerate(row)) * lh + 0.08

        def draw_row(row, weight):
            wrapped = [self.wrap(str(c), size, colw[i] - 0.08, weight=weight) or [""] for i, c in enumerate(row)]
            h = max(len(c) for c in wrapped) * lh + 0.08
            self.need(h)
            x = ML
            for i, c in enumerate(wrapped):
                for j, line in enumerate(c):
                    if align[i] == "right":
                        self.T(x + colw[i] - 0.04, self.y + 0.04 + j * lh, line, fontsize=size, weight=weight, color=INK, ha="right")
                    else:
                        self.T(x + 0.04, self.y + 0.04 + j * lh, line, fontsize=size, weight=weight, color=INK)
                x += colw[i]
            self.y += h
            self.fig.add_artist(plt.Line2D([ML / W, 1 - MR / W], [1 - self.y / H] * 2, color=GRID if weight == "normal" else INK2, lw=0.6))

        total = height(header, "bold") + sum(height(r, "normal") for r in rows)
        self.need(total + 0.05 if total < 5 else lh * 4)
        self.fig.add_artist(plt.Line2D([ML / W, 1 - MR / W], [1 - self.y / H] * 2, color=INK2, lw=0.8))
        draw_row(header, "bold")
        for r in rows:
            draw_row(r, "normal")
        self.y += 0.15

    def caption(self, text):
        self.fig_no += 1
        self.para(text, size=7.8, lead=f"Abbildung {self.fig_no}.", color=INK2, after=0.16)

    def figure(self, height, draw, caption=None, width=TW):
        self.need(height + (0.5 if caption else 0.0))
        left = ML + (TW - width) / 2
        draw(self.fig, [left / W, 1 - (self.y + height) / H, width / W, height / H])
        self.y += height + 0.08
        if caption:
            self.caption(caption)

    def image(self, png, max_height, caption=None, max_width=TW):
        img = plt.imread(io.BytesIO(png), format="png")
        h_px, w_px = img.shape[:2]
        width, height = max_width, max_width * h_px / w_px
        if height > max_height:
            height, width = max_height, max_height * w_px / h_px

        def draw(fig, rect):
            ax = fig.add_axes(rect)
            ax.imshow(img, interpolation="lanczos")
            ax.axis("off")
        self.figure(height, draw, caption, width=width)

    def close(self):
        self._finish()
        plt.close(self._measure)
        self.pdf.close()


# ------------------------------------------------------------------------------------------------------------------- Daten
def load():
    D = {"summary": pd.read_csv(RUN / "zusammenfassung.csv"), "weeks": pd.read_csv(RUN / "wochen.csv"), "plan": pd.read_csv(RUN / "plan_2016-09-12.csv")}
    log = (RUN / "lauf.log").read_text()
    D["eligible"] = {a: int(n) for a, n in re.findall(r"'(W_[^']+)': (\d+)", re.search(r"^Berechtigte je Schritt: (.*)$", log, re.M).group(1))}
    D["durations"] = {a: (float(x), float(y)) for a, x, y in re.findall(r"'(W_[^']+)': \(([\d.]+), np\.float64\(([\d.]+)\)\)", re.search(r"^mittlere Dauer.*$", log, re.M).group(0))}
    D["hits"] = {(w, m): (float(a), float(b), float(c)) for w, m, a, b, c in
                 re.findall(r"^Treffer (ganz|offen) (.+?): Abweichung je Schritt und Tag ([\d.]+)%, je Schritt und Stunde ([\d.]+)%, .*Schritt-Stunden mit Bedarf ([\d.]+)%", log, re.M)}
    D["open_work"] = {n: (float(p), float(r), float(d)) for n, p, r, d in
                      re.findall(r"^offene (Test|Training)fälle: Arbeit je Woche PSP ([\d.]+) h, echt ([\d.]+) h, Abweichung je Schritt und Tag ([\d.]+)%", log, re.M)}
    D["pool"] = re.search(r"^([\d,]+) Mitarbeitertage, ([\d,]+) verschiedene", log, re.M).groups()
    D["demand_total"] = {m: float(h) for m, h in re.findall(r"^Bedarf (.+?): (\d+) h je Woche", log, re.M)}
    D["act_count"] = ast.literal_eval(re.search(r"^Aktionen außerhalb von W_-Sessions: [\d,]+, je Art (\{.*\})$", log, re.M).group(1))
    D["act_eligible"] = ast.literal_eval(re.search(r"^Berechtigte je Art: (\{.*\})$", log, re.M).group(1))
    D["act_human"] = ast.literal_eval(re.search(r"^Anteil Person .*?: (\{.*\})$", log, re.M).group(1))
    D["act_hits"] = {(w, m): (float(n), ast.literal_eval("{" + k + "}"), float(a), float(b), float(c)) for w, m, n, k, a, b, c in
                     re.findall(r"^Aktionen (ganz|offen) (.+?): je Woche (\d+) \{(.*?)\}, Abweichung je Art und Tag ([\d.]+)%, je Art und Stunde ([\d.]+)%, "
                                r"Art-Stunden mit Bedarf ([\d.]+)%", log, re.M)}
    gaps = pd.DataFrame(re.findall(r"^(perfekte Voraussicht|üblich|PSP) rho ([\d.]+) \S+:.*Abstand zur Schranke ([\d.]+)", log, re.M), columns=["m", "rho", "gap"]).astype({"gap": float})
    D["gap_mean"] = gaps.groupby(["m", "rho"]).gap.mean()
    D["gap_max"] = gaps.gap.max()
    D["base"] = pd.read_csv(BASE / "wochen.csv")
    b = np.load(RUN / "bedarf.npz")
    mondays = [pd.Timestamp(n, unit="s", tz="UTC").tz_convert("Europe/Amsterdam") for n in b["wochen"]]
    w = [i for i, m in enumerate(mondays) if str(m.date()) == "2016-09-12"][0]
    D["monday"] = {m: b[f"ganz_{m}"][w][:, :24] / 60 for m in METHODS}  # Stunden Arbeit je Schritt und Uhrzeit, Montag 12.9.
    D["monday_act"] = {m: b[f"aktion_ganz_{m}"][w][:, :24] for m in METHODS}  # erwartete Aktionen je Art und Uhrzeit
    D["weeks_n"] = len(mondays)
    D["first"], D["last"] = mondays[0].date(), (mondays[-1] + pd.Timedelta(days=5)).date()
    return D


def paired(weeks, method, rho, col, seed=0, other=None, against="üblich"):
    """Mittel und 95-%-Bootstrap des Unterschieds je Woche: method − against (other: Wochen eines anderen Laufs für against)."""
    rng = np.random.default_rng(seed)
    g = lambda w, m: w[(w.verfahren == m) & (w.rho == rho)].set_index("woche")[col]
    d = (g(weeks, method) - g(weeks if other is None else other, against)).dropna().to_numpy()
    boot = [rng.choice(d, len(d)).mean() for _ in range(4000)]
    return d.mean(), np.quantile(boot, 0.025), np.quantile(boot, 0.975)


def present(plan, method, rho, day, h):
    q = plan[(plan.verfahren == method) & (plan.rho == rho) & (plan.tag == day)]
    return sum(any(float(a) < h + 1 and float(b) > h for a, b in (s.split("-") for s in bl.split(" + "))) for bl in q.bloecke)


# ------------------------------------------------------------------------------------------------------------------- Bilder
def style(ax, grid="y"):
    ax.grid(axis=grid, color=GRID, lw=0.6)
    ax.set_axisbelow(True)
    ax.tick_params(labelsize=7.5)


def inner(rect, left, bottom, right, top):
    """Achsenfläche innerhalb des Bildrahmens, Ränder in Zoll (für Beschriftungen)."""
    x0, y0, w, h = rect
    return [x0 + left / W, y0 + bottom / H, w - (left + right) / W, h - (bottom + top) / H]


def chart_example_users(fig, rect):
    """Das Beispiel aus der Nachricht: User 3 (12–14 + 15–17) gegen User 4 (12–14), Arbeit ab 12 Uhr."""
    ax = fig.add_axes(inner(rect, 0.6, 0.5, 1.0, 0.45))
    rows = [("User 4", [(12, 14)], "2 h Schicht", COL["PSP"]), ("User 3", [(12, 14), (15, 17)], "4 h Schicht", "#9AA5B1")]
    for i, (name, blocks, note, color) in enumerate(rows):
        for a, b in blocks:
            ax.barh(i, b - a, left=a, height=0.5, color=color, edgecolor="white", lw=2)
        ax.text(17.25, i, note, va="center", fontsize=8, color=INK)
    ax.axvspan(12, 13, color="#F3E3C3", zorder=0)
    ax.text(12.5, 1.42, "Arbeit ab 12 Uhr: Call incomplete + Validate", ha="center", va="bottom", fontsize=7.5, color=INK)
    ax.set_yticks([0, 1], [r[0] for r in rows])
    ax.set_xlim(8, 19)
    ax.set_ylim(-0.5, 1.5)
    ax.set_xticks(range(8, 20), [f"{h}" for h in range(8, 20)])
    ax.set_xlabel("Donnerstag, Uhrzeit (volle Stunden)")
    style(ax, "x")
    ax.spines["left"].set_visible(False)
    ax.tick_params(axis="y", length=0)


def chart_monday(D, rho=0.75):
    def draw(fig, rect):
        hours = np.arange(6, 22)
        x0, y0, w, h = rect
        hh = h * H  # Höhe in Zoll
        panel = (hh - 0.35 - 0.3 - 0.5 - 0.5) / 2
        top = fig.add_axes(inner(rect, 0.6, 0.5 + panel + 0.5, 0.1, 0.35 + 0.3))
        bot = fig.add_axes(inner(rect, 0.6, 0.5, 0.1, 0.35 + 0.3 + panel + 0.5), sharex=top)
        label = {"perfekte Voraussicht": "echt (= perfekte Voraussicht)", "üblich": "üblich (Mittel der 4 Vorwochen)", "PSP": "PSP"}
        for m in METHODS:
            kw = dict(color=COL[m], lw=2, marker=MARK[m], ms=5, mec="white", mew=1)
            top.plot(hours + 0.5, D["monday"][m].sum(0)[hours], label=label[m], **kw)
            bot.plot(hours + 0.5, [present(D["plan"], m, rho, "2016-09-12", h_) for h_ in hours], **kw)
        top.legend(fontsize=7.5, loc="lower left", bbox_to_anchor=(0, 1.18), ncol=3, handlelength=2.5)
        top.set_title("Vorausgesagte Arbeit je Stunde, alle W_-Schritte (Stunden Arbeit)", fontsize=8.5, loc="left", color=INK)
        bot.set_title(f"Eingeplante Mitarbeiter je Stunde (rho {de(rho, 2)})", fontsize=8.5, loc="left", color=INK)
        for ax in (top, bot):
            style(ax)
            ax.axvspan(12, 13, color="#F3E3C3", zorder=0)
            ax.set_ylim(bottom=0)
        bot.set_xticks(range(6, 23, 2), [f"{h_}:00" for h_ in range(6, 23, 2)])
        bot.set_xlabel("Montag 12.9.2016, Uhrzeit")
        plt.setp(top.get_xticklabels(), visible=False)
    return draw


def chart_results(D):
    def draw(fig, rect):
        s = D["summary"]
        x0, y0, w, h = rect
        fig.text(x0, y0 + h, "Balken: Schichtstunden je Woche (Mittel über 46 Wochen). Zahlen: Stunden, W_-Aufgaben innerhalb 1 h begonnen, Aktionen sofort bedient.",
                 fontsize=7.5, color=INK2, va="top")
        area = inner(rect, 0.6, 0.3, 0.0, 0.55)
        for k, rho in enumerate([0.5, 0.75, 1.0]):
            ax = fig.add_axes([area[0] + k * area[2] / 3, area[1], area[2] / 3 - 0.25 / W, area[3]])
            for j, m in enumerate(METHODS):
                r = s[(s.verfahren == m) & (s.rho == rho)].iloc[0]
                ax.bar(j, r.stunden, width=0.62, color=COL[m], edgecolor="white", lw=2)
                ax.text(j, r.stunden + 15, f"{de(r.stunden, 0)} h\n{pct(r.bis_1h, 0)}\n{pct(r.aktion_sofort, 0)}", ha="center", va="bottom", fontsize=7, color=INK)
            ax.set_xticks(range(3), ["perfekt", "üblich", "PSP"])
            ax.set_ylim(0, 1150)
            ax.set_title(f"rho {de(rho, 2)}", fontsize=8.5, loc="left", color=INK)
            style(ax)
            if k == 0:
                ax.set_ylabel("Schichtstunden je Woche")
            else:
                ax.tick_params(labelleft=False)
    return draw


# ------------------------------------------------------------------------------------------------------------------- Ablaufbild
NODE = dict(shape="box", style="rounded,filled", fontname="DejaVu Sans", fontsize="12", penwidth="0.8", color="#7A8794", margin="0.15,0.08")
DATA_C, PSP_C, PLAN_C, EVAL_C = "#DCEBF7", "#DDF2EA", "#FCE9D2", "#EFEFEF"


def diagram_flow():
    g = graphviz.Digraph(graph_attr={"rankdir": "TB", "dpi": "220", "fontname": "DejaVu Sans", "nodesep": "0.4", "ranksep": "0.32", "bgcolor": "white", "pad": "0.15"},
                         node_attr=NODE, edge_attr={"fontname": "DejaVu Sans", "fontsize": "10", "color": "#55606B", "arrowsize": "0.7", "penwidth": "0.9"})
    g.node("now", "Sonntag 24 Uhr (= Montag 0:00):\nwas steht bis jetzt im Log?", fillcolor=DATA_C)
    g.node("open", "offene Fälle\n(begonnen, noch nicht beendet)", fillcolor=DATA_C)
    g.node("psp", "PSP mit Kalender-Zeit zieht je Fall\n300 Suffixe: welcher W_-Schritt,\nwann Start, wann Ende; A_/O_-Events", fillcolor=PSP_C)
    g.node("need", "Bedarf je Schritt und Stunde\n= Summe der gezogenen Dauern / 300;\nerwartete Aktionen je Art und Stunde", fillcolor=PSP_C)
    g.node("new", "Arbeit und Aktionen, die das PSP\nnicht sieht (neue Anträge):\nMittel der 4 Vorwochen", fillcolor=DATA_C)
    g.node("pool", "Schichtvorrat: je Mitarbeiter die\nSchichten dieses Monats (wie oft)", fillcolor=DATA_C)
    g.node("elig", "Berechtigungen: Schritt bzw.\nAktionsart mindestens 30-mal gemacht", fillcolor=DATA_C)
    g.node("milp", "Ganzzahliges Programm: wenigste Schichtstunden,\njede Arbeit spätestens in der Stunde danach begonnen,\nbei jeder erwarteten Aktion ein Berechtigter da", fillcolor=PLAN_C)
    g.node("plan", "Einsatzplan der Woche:\nwer, an welchem Tag, mit welcher Schicht", fillcolor=PLAN_C)
    g.node("replay", "Nachspiel mit den echten Aufgaben\nund Aktionen: wer ist wann da?", fillcolor=EVAL_C)
    g.node("next", "nächste Woche: verbrauchte\nSchichten fehlen im Vorrat", fillcolor=EVAL_C)
    g.node("kpi", "Schichtstunden, Anteil innerhalb 1 h\nbegonnen, Aktionen sofort bedient", fillcolor=EVAL_C)
    for a, b in [("now", "open"), ("open", "psp"), ("psp", "need"), ("need", "milp"), ("new", "milp"), ("pool", "milp"), ("elig", "milp"),
                 ("milp", "plan"), ("plan", "replay"), ("replay", "kpi"), ("plan", "next")]:
        g.edge(a, b)
    g.edge("now", "new", style="dashed")
    g.edge("new", "pool", style="invis")
    g.edge("pool", "elig", style="invis")
    for row in (("open", "new"), ("psp", "pool"), ("need", "elig"), ("replay", "next")):
        with g.subgraph() as r:
            r.attr(rank="same")
            for n in row:
                r.node(n)
    return g.pipe(format="png")


# ------------------------------------------------------------------------------------------------------------------- Text
def build():
    D = load()
    s, wk = D["summary"], D["weeks"]
    row = lambda m, rho: s[(s.verfahren == m) & (s.rho == rho)].iloc[0]
    ist = s[s.verfahren == "Ist"].iloc[0]
    days, patterns = D["pool"]
    dur = D["durations"]
    hits = D["hits"]
    test = D["open_work"]["Test"]
    RHOS = (0.5, 0.75, 1.0)
    gain = {rho: (paired(wk, "PSP", rho, "stunden"), paired(wk, "PSP", rho, "bis_1h"), paired(wk, "perfekte Voraussicht", rho, "bis_1h"),
                  paired(wk, "PSP", rho, "aktion_sofort"), paired(wk, "perfekte Voraussicht", rho, "aktion_sofort")) for rho in RHOS}
    cost = {m: [paired(wk, m, rho, "stunden", other=D["base"], against=m)[0] for rho in RHOS] for m in METHODS}
    ah = D["act_hits"]
    span = lambda xs, nd=0: f"{de(min(xs), nd)} bis {de(max(xs), nd)}"

    doc = Doc(OUT, "Personaleinsatz aus der PSP-Vorhersage · Vorgehensweise")
    doc.title_block("Personaleinsatz der nächsten Woche aus der PSP-Vorhersage",
                    "Wie ich die Vorgehensweise verstehe, wie sie umgesetzt ist und was herauskam",
                    f"Skript policies/multi-instance/plan_staff_week.py · Lauf vom 16.12.2026 mit Aktionen, 300 Suffixe je Fall · echtes BPIC17-Log, {D['weeks_n']} Wochen "
                    f"({D['first']:%d.%m.} bis {D['last']:%d.%m.%Y}) · Stand 16.12.2026, Fassung 2")
    doc.box("Auf einen Blick", [
        ("Auftrag.", "Das PSP weiß, wie viel Arbeit nächste Woche bei welchem W_-Schritt in welcher Stunde anfällt. Damit setzt es die Mitarbeiter "
                     "so ein, dass möglichst wenig Schichtzeit verbraucht wird, aber immer genug berechtigte Leute da sind, damit die Arbeit gut durchläuft."),
        ("Regeln.", "Jeder Mitarbeiter darf nur Schichten bekommen, die er in diesem Monat wirklich gearbeitet hat, und nur so oft, wie er sie gearbeitet hat. "
                    "Er muss für den Schritt berechtigt sein. Niemand muss arbeiten. Wer weniger Stunden braucht und dasselbe abdeckt, wird vorgezogen."),
        ("Ergebnis.", f"Kennte man den echten Bedarf, ginge es für die W_-Arbeit und die Aktionen mit weniger als der Hälfte der echten Schichtstunden ({de(row('perfekte Voraussicht', 1.0).stunden, 0)} "
                      f"statt {de(ist.stunden, 0)} h je Woche, {pct(row('perfekte Voraussicht', 1.0).bis_1h)} innerhalb 1 h begonnen). Mit der PSP-Vorhersage "
                      f"wird es nicht besser als mit dem Durchschnitt der letzten 4 Wochen: {de(row('PSP', 1.0).stunden, 0)} statt {de(row('üblich', 1.0).stunden, 0)} h, "
                      f"{pct(row('PSP', 1.0).bis_1h)} statt {pct(row('üblich', 1.0).bis_1h)} (rho 1,0)."),
        ("Grund.", f"Die Wochenmenge stimmt, aber das PSP verteilt die Arbeit auf zu viele Stunden: je Schritt und Stunde liegt es {de(hits[('offen', 'PSP')][1], 0)} % "
                   f"daneben, der 4-Wochen-Durchschnitt {de(hits[('offen', 'üblich')][1], 0)} %."),
        ("Aktionen.", f"Für die Aktionen außerhalb der W_-Schritte (z. B. Angebot annehmen) ist fast immer ein Berechtigter da, wenn sie anfallen: mit dem Durchschnitt "
                      f"{span([row('üblich', r_).aktion_sofort * 100 for r_ in RHOS], 1)} %, mit echtem Wissen {span([row('perfekte Voraussicht', r_).aktion_sofort * 100 for r_ in RHOS], 1)} %, "
                      f"mit dem PSP {span([row('PSP', r_).aktion_sofort * 100 for r_ in RHOS], 1)} %. Wer für die W_-Arbeit da ist, darf sie meist auch machen."),
    ])
    doc.heading("Inhalt", 2)
    doc.bullets(["Der Auftrag, wie ich ihn verstehe", "Der Ablauf auf einen Blick", "Die Schritte im Einzelnen", "Ein Beispiel: Montag 12.9.2016, 12 Uhr",
                 "Ergebnisse über 46 Wochen", "Annahmen, die du prüfen solltest", "Anhang: Dateien, Aufruf, Parameter"], numbered=True)

    # 1 Auftrag
    doc.new_page()
    doc.heading("1  Der Auftrag, wie ich ihn verstehe")
    doc.para("Dein Beispiel, in meinen Worten:")
    doc.bullets([
        ("Bedarf.", "Das PSP erwartet, dass ein großer Teil der Arbeit für „Call incomplete files“ und „Validate application“ am Donnerstag ab 12 Uhr anfällt, "
                    "zum Beispiel 200 Fälle. Aus den lifecycle-aware Suffixen kennt es auch die Dauer: Über alle 300 Suffixe gemittelt dauert eine Session "
                    "z. B. 5 Minuten. Bedarf = Zahl der erwarteten Sessions × mittlere Dauer."),
        ("Vorrat.", "Dann schaut es nach, welche Schichten die Mitarbeiter in diesem Monat gearbeitet haben, z. B. User 3 an einem Donnerstag 12–14 und 15–17 Uhr. "
                    "Hat User 3 diese Schicht im Monat nur an einem Tag gearbeitet, darf das PSP sie im selben Monat auch nur einmal einsetzen. "
                    "So arbeitet niemand mehr als sonst. Niemand muss arbeiten."),
        ("Berechtigung.", "User 3 darf nur eingesetzt werden, weil er für Validate und Call incomplete berechtigt ist."),
        ("Auswahl.", "Am selben Tag gibt es User 4, ebenfalls berechtigt, der nur 12–14 Uhr arbeitet. Wird am Nachmittag niemand mehr gebraucht, ist User 4 "
                     "besser als User 3: Er deckt dasselbe Zeitfenster mit weniger Schichtzeit ab."),
        ("Ziel.", "Das PSP überlegt, wie viele Leute für den Slot ab 12 Uhr eingeplant werden müssen, damit die Aufgaben gut durchlaufen, und schiebt "
                  "die Dienstzeiten so hin und her, dass insgesamt möglichst wenig Schichtzeit gebraucht wird."),
        ("Aktionen (16.12.).", "Daneben gibt es Aktionen ohne W_-Schritt, z. B. ein Angebot annehmen (O_Accepted, A_Pending). Sie haben keine Dauer, und ihre Zeit "
                               "bleibt, wie sie ist. Das PSP soll aber dafür sorgen, dass zu dieser Zeit jemand da ist, der sie machen darf, damit sie nicht warten."),
    ])
    doc.figure(1.75, chart_example_users, "Dein Beispiel (keine echten Daten). Beide sind für die Arbeit ab 12 Uhr berechtigt. Wird am Nachmittag niemand "
               "gebraucht, kostet User 4 nur 2 Schichtstunden, User 3 dagegen 4. Das Programm nimmt deshalb User 4.")
    doc.para("Genau so ist es umgesetzt. „Das PSP überlegt“ heißt technisch: Das PSP liefert nur den Bedarf. Das Hin- und Herschieben übernimmt ein "
             "Optimierungsprogramm, das unter allen erlaubten Einsätzen den mit den wenigsten Schichtstunden sucht. „Gut durchlaufen“ habe ich so "
             "festgelegt: Jede Arbeit soll spätestens in der Stunde nach ihrem Anfall begonnen werden können (Abschnitt 3.7).")

    # 2 Ablauf
    flow = diagram_flow()
    doc.heading("2  Der Ablauf auf einen Blick", keep=4.0)
    doc.image(flow, 5.2, "Ablauf je Woche. Blau: Daten aus dem Log bis Sonntag; grün: PSP; orange: Planung; grau: Bewertung. Die Wochen werden "
              "der Reihe nach geplant; Schichten, die in einer Woche verbraucht werden, fehlen in den späteren Wochen desselben Monats.")

    # 3 Schritte
    doc.heading("3  Die Schritte im Einzelnen", keep=1.5)
    doc.heading("3.1  Zeitpunkt und offene Fälle", 2)
    doc.para(f"Geplant wird an {D['weeks_n']} Sonntagen um 24 Uhr Ortszeit (Februar bis Dezember 2016), jeweils für Montag bis Samstag der folgenden Woche. "
             "Das PSP sieht nur, was bis dahin im Log steht. Offen ist ein Fall, wenn er schon begonnen hat und noch kein Endereignis hat "
             "(je Woche rund 1.300 bis 2.500 Fälle). Rund 80 % davon sind Trainingsfälle des PSP, rund 20 % Testfälle.")
    doc.heading("3.2  Bedarf aus dem PSP", 2)
    doc.para("Für jeden offenen Fall zieht das PSP mit Kalender-Zeit (Uhrzeit und Wochentag im Zeit-Decoder, Epoche 1) 300 Suffixe. Weil die Suffixe "
             "lifecycle-aware sind, hat jede gezogene W_-Session einen Start (…|start) und ein Ende (…|complete oder suspend). Für jede gezogene Session, "
             "die in der kommenden Woche beginnt, zählt ihre Dauer (Ende minus Start, höchstens 2 Stunden) in die Stunde, in der sie beginnt:")
    doc.box("Bedarf eines Schritts in einer Stunde", [
        ("", "Bedarf(Schritt, Stunde) = Summe über alle offenen Fälle und alle 300 Suffixe der gezogenen Dauern, die in dieser Stunde beginnen, geteilt durch 300."),
        ("Beispiel:", "Ziehen 200 Fälle im Mittel je eine Validate-Session ab 12 Uhr mit 5 Minuten Dauer, ist der Bedarf 200 × 5 = 1.000 Minuten, also knapp 17 Stunden Arbeit."),
    ], fill="#FFFFFF", edge="#C9D6E3")
    doc.para("Das ist der Erwartungswert über die Suffixe, keine Sicherheitsreserve. Wie gut die gezogenen Dauern zu den echten passen:")
    doc.table(["Schritt", "gezogene Dauer (min)", "echte Dauer (min)", "Berechtigte"],
              [[a.replace("W_", ""), de(dur[a][0]), de(dur[a][1]), str(D["eligible"][a])] for a in ACTS],
              [3.2, 1.6, 1.6, 1.2], align=["left", "right", "right", "right"])
    doc.para("Bei den vier großen Schritten stimmt die Dauer (bei Call after offers etwas zu kurz). Bei den seltenen Schritten Personal Loan collection und "
             "Shortened completion sind die gezogenen Dauern viel zu lang; das betrifft zusammen unter 1 % der Arbeit.", size=8.5, color=INK2)
    doc.heading("3.3  Arbeit, die das PSP nicht sehen kann", 2)
    doc.para(f"Rund ein Drittel der W_-Arbeit einer Woche gehört zu Anträgen, die am Sonntag noch gar nicht existieren, oder zu Fällen, die nicht offen sind. "
             f"Diesen Teil nehme ich bei allen Verfahren gleich: Mittel der 4 Wochen davor, je Schritt und Stunde. Insgesamt plant PSP so mit "
             f"{de(D['demand_total']['PSP'], 0)} h Arbeit je Woche, die echte Arbeit war {de(D['demand_total']['perfekte Voraussicht'], 0)} h.")
    doc.heading("3.4  Schichtvorrat je Mitarbeiter und Monat", 2)
    doc.para("Die Schichten lese ich aus dem Log ab: Für jeden Mitarbeiter und Tag (ohne den Systemnutzer User_1, nur Tage mit mindestens 5 Events) "
             "gilt die Zeit vom ersten bis zum letzten Event als Schicht. Liegen mehr als 60 Minuten zwischen zwei Events, beginnt ein neuer Block "
             "(Pause). Die Blöcke werden auf Viertelstunden gerundet.")
    doc.bullets([
        f"Aus {days} Mitarbeitertagen entstehen {patterns} verschiedene Schichten je Mitarbeiter und Monat. Fast jede Schicht kommt also nur einmal vor.",
        "Eine Schicht darf im Monat so oft eingesetzt werden, wie der Mitarbeiter sie in diesem Monat gearbeitet hat.",
        "Den Tag (Montag bis Samstag) wählt das Programm frei, solange er im selben Monat liegt. Die Uhrzeiten der Blöcke bleiben fest.",
        "Höchstens eine Schicht je Mitarbeiter und Tag. Was in einer Woche eingesetzt wird, ist für den Rest des Monats verbraucht.",
    ])
    doc.heading("3.5  Berechtigungen", 2)
    doc.para("Ein Mitarbeiter ist für einen Schritt berechtigt, wenn er ihn im Log mindestens 30-mal gemacht hat. Schaffen das weniger als 3 Mitarbeiter, "
             "reicht einmal. Die Zahlen je Schritt stehen in der Tabelle in 3.2. 46 Mitarbeiter sind für alle vier großen Schritte berechtigt.")
    doc.heading("3.6  Aktionen außerhalb der W_-Sessions", 2, keep=1.5)
    doc.para("Viele Schritte im Log gehören zu keiner W_-Session: Ein Mitarbeiter nimmt zum Beispiel ein Angebot an (O_Accepted, A_Pending), ohne dass gerade ein "
             "W_-Schritt offen ist. Als Aktion zählt ein A_/O_-Event einer Person (nicht des Systemnutzers User_1), das außerhalb jeder W_-Session des Falls liegt; "
             "bis 60 Sekunden neben einer Session zählt als darin. Events derselben Person im selben Fall, die höchstens 10 Minuten auseinander liegen, sind eine "
             "Aktion. Ihre Art ergibt sich aus dem ersten Event.")
    doc.bullets([
        ("Zeit bleibt.", "Eine Aktion ist ein Zeitpunkt ohne Dauer. Sie wird nicht verschoben und verbraucht keine Arbeitszeit."),
        ("Berechtigt", "für eine Art ist, wer eines ihrer Events im Log mindestens 30-mal ausgeführt hat."),
        ("Bedarf.", "Je Art und Stunde die erwartete Zahl der Aktionen. Perfekte Voraussicht nimmt die echten, üblich das Mittel der 4 Vorwochen. Das PSP nimmt die "
                    "gezogenen A_/O_-Events außerhalb gezogener Sessions der offenen Fälle, geteilt durch 300, und für den Rest das Mittel der 4 Vorwochen."),
        ("Mensch oder System.", f"Das PSP zieht keinen Mitarbeiter. Deshalb zählt jedes gezogene Event mit dem Anteil, den im echten Log außerhalb von Sessions eine "
                                f"Person ausführt: A_Cancelled {de(D['act_human']['A_Cancelled'], 2)}, O_Cancelled {de(D['act_human']['O_Cancelled'], 2)} "
                                f"(meist automatische Stornierung), die anderen Aktionsevents 1."),
    ])
    doc.table(["Art", "Events", "im ganzen Log", "je Woche echt", "je Woche PSP", "Berechtigte"],
              [[k, KIND_EVENTS[k], de(D["act_count"][k], 0), de(ah[("ganz", "perfekte Voraussicht")][1][k], 0), de(ah[("ganz", "PSP")][1][k], 0),
                str(D["act_eligible"][k])] for k in KINDS],
              [1.9, 2.3, 1.0, 0.9, 0.9, 0.9], size=7.6, align=["left", "left", "right", "right", "right", "right"])
    doc.para("Ein Fallstrick: Im Log steht die Annahme eines Angebots meist in derselben Sekunde, in der ein pausierter W_-Schritt beendet wird (ate_abort). "
             "Zählte jedes W_-Event als Grenze einer Session, fände das PSP fast keine Annahmen (in der ersten Probewoche 0,1 statt 140). Als Grenze zählt deshalb "
             "nur ein Event, das eine Session wirklich öffnet oder schließt.", size=8.5, color=INK2)
    doc.heading("3.7  Das Optimierungsprogramm", 2, keep=4.6)
    doc.para("Ein ganzzahliges lineares Programm (Löser HiGHS über scipy) plant jede Woche:")
    doc.table(["Baustein", "Bedeutung"], [
        ["Entscheidung", "Für jede Schicht aus dem Vorrat und jeden passenden Tag: einsetzen ja oder nein. Dazu: wie viele Minuten der Eingesetzte in jeder Stunde "
                         "auf welchen seiner berechtigten Schritte verwendet."],
        ["Ziel", "Summe der Schichtstunden aller eingesetzten Schichten so klein wie möglich."],
        ["Vorrat", "Jede Schicht höchstens so oft, wie im Monat noch übrig; höchstens eine Schicht je Mitarbeiter und Tag."],
        ["Kapazität", "Wer in einer Stunde x Minuten anwesend ist, schafft rho × x Minuten Arbeit, nur bei Schritten, für die er berechtigt ist. "
                      "rho = 1 heißt durcharbeiten ohne Leerlauf; 0,75 und 0,5 lassen Puffer. Gerechnet wird mit allen drei Werten."],
        ["Durchlauf", "Je Schritt und Stunde wird ein Rückstand fortgeschrieben: Rückstand = Rückstand vorher + neuer Bedarf − erledigt. Arbeit darf in die "
                      "nächste Stunde rutschen; was dann noch offen ist, kostet 100 Schichtstunden je Stunde Arbeit und Stunde Verspätung. "
                      "Das ist so teuer, dass das Programm lieber jemanden einsetzt."],
        ["Nachtarbeit", "Arbeit in Stunden, in denen niemand aus dem Vorrat da sein kann (nachts, sonntags), zählt für die nächste Stunde mit Anwesenden."],
        ["Aktionen", "In jeder Stunde mit erwarteten Aktionen einer Art soll ein für diese Art Berechtigter anwesend sein (anteilig nach seinen Minuten in der Stunde). "
                     "Fehlt er, kostet das 100 Schichtstunden je erwarteter Aktion. Aktionen verbrauchen keine Arbeitszeit."],
    ], [1.2, 5.0])
    doc.para("Lösen: zuerst ohne Ganzzahligkeit (untere Schranke), dann ganzzahlig nur mit den Schichten, die dort vorkommen (60 s). Bleibt dabei über eine "
             "halbe Stunde Arbeit mehr ungedeckt als in der Schranke, wird das ganze Programm gelöst (180 s), und der bessere der beiden Pläne gilt.",
             size=8.5, color=INK2)
    doc.heading("3.8  Bewertung: Nachspiel mit den echten Aufgaben", 2)
    doc.para("Der Plan wird mit den echten W_-Sessions der Woche geprüft. Jede Aufgabe kann frühestens zu ihrem echten Start beginnen und dauert so lange "
             "wie in echt. Der Reihe nach geht jede Aufgabe an den berechtigten Eingeplanten, der sie am frühesten beginnen kann, nur innerhalb seiner Blöcke "
             "und eine Aufgabe nach der anderen. Gemessen werden die Schichtstunden des Plans, der Anteil der Aufgaben, die innerhalb einer Stunde nach ihrem "
             "echten Start begonnen werden, und die Wartezeit. Eine Aktion ist sofort bedient, wenn zu ihrem echten Zeitpunkt ein für ihre Art berechtigter "
             "Eingeplanter in einem seiner Blöcke ist; sonst wartet sie bis zum nächsten Blockbeginn eines Berechtigten.")
    doc.heading("3.9  Vergleichsverfahren", 2)
    doc.table(["Verfahren", "Bedarf der Woche", "Rolle"], [
        ["perfekte Voraussicht", "die echte Arbeit der Woche", "Obergrenze: was beste Kenntnis brächte"],
        ["üblich", "Mittel der 4 Wochen davor, je Schritt und Stunde", "einfache Messlatte ohne Modell"],
        ["PSP", "PSP für offene Fälle + Mittel der 4 Vorwochen für den Rest", "das zu prüfende Verfahren"],
        ["Ist", "keiner: die echten Schichten der Woche", "zum Einordnen (deckt auch Arbeit außerhalb der W_-Schritte)"],
    ], [1.4, 2.6, 2.4])

    # 4 Beispiel
    doc.heading("4  Ein Beispiel: Montag 12.9.2016, 12 Uhr", keep=5.6)
    m = D["monday"]
    i_ci, i_va = ACTS.index("W_Call incomplete files"), ACTS.index("W_Validate application")
    doc.para(f"Für 12 bis 13 Uhr erwartete das PSP {de(m['PSP'][i_va, 12] * 60, 0)} Minuten Validate und {de(m['PSP'][i_ci, 12] * 60, 0)} Minuten Call incomplete. "
             f"In echt waren es {de(m['perfekte Voraussicht'][i_va, 12] * 60, 0)} und {de(m['perfekte Voraussicht'][i_ci, 12] * 60, 0)} Minuten. Über alle Schritte "
             f"erwartete es {de(m['PSP'][:, 12].sum(), 1)} Stunden Arbeit in dieser Stunde, echt waren {de(m['perfekte Voraussicht'][:, 12].sum(), 1)}. "
             f"Bei rho 0,75 schafft ein Mitarbeiter höchstens 45 Minuten pro Stunde. Deshalb plant das PSP für 12 Uhr "
             f"{present(D['plan'], 'PSP', 0.75, '2016-09-12', 12)} Leute ein; mit dem echten Bedarf wären es {present(D['plan'], 'perfekte Voraussicht', 0.75, '2016-09-12', 12)}.")
    doc.figure(4.2, chart_monday(D), "Montag 12.9.2016. Oben: vorausgesagte Arbeit je Stunde; „echt“ ist der Bedarf, mit dem die perfekte Voraussicht plant. "
               "Unten: wie viele Mitarbeiter jedes Verfahren eingeplant hat (rho 0,75). Gelb: die Stunde ab 12 Uhr.")
    q = D["plan"][(D["plan"].verfahren == "PSP") & (D["plan"].rho == 0.75) & (D["plan"].tag == "2016-09-12")]
    q = q[[any(float(a) < 13 and float(b) > 12 for a, b in (x.split("-") for x in bl.split(" + "))) for bl in q.bloecke]]
    doc.para("Die Mitarbeiter, die der PSP-Plan um 12 Uhr einsetzt. Jede Schicht ist eine, die der Mitarbeiter im September wirklich gearbeitet hat, "
             "nur an einem anderen Tag:")
    doc.table(["Mitarbeiter", "Blöcke am Montag 12.9.", "Stunden", "so gearbeitet am"],
              [[r.mitarbeiter, blocks_text(r.bloecke), de(r.stunden, 2), ", ".join(pd.Timestamp(d).strftime("%d.%m.") for d in r.gearbeitet_am.split(", "))]
               for r in q.itertuples()], [1.1, 3.6, 0.8, 1.3], size=7.6, align=["left", "left", "right", "left"])
    wex = wk[wk.woche == "2016-09-12"]
    ex = {m_: wex[(wex.verfahren == m_) & (wex.rho == 0.75)].iloc[0] for m_ in METHODS}
    ma = D["monday_act"]
    doc.need(0.5)  # die zwei Zeilen nicht über die Seite reißen
    doc.para(f"Dazu erwartete das PSP für 12 bis 13 Uhr {de(ma['PSP'][:, 12].sum(), 1)} Aktionen, davon {de(ma['PSP'][0, 12], 1)} Angebot annehmen; "
             f"echt waren es {de(ma['perfekte Voraussicht'][:, 12].sum(), 0)} und {de(ma['perfekte Voraussicht'][0, 12], 0)}.")
    doc.para(f"In dieser Woche begannen die Pläne von PSP, perfekter Voraussicht und Durchschnitt {pct(ex['PSP'].bis_1h)}, {pct(ex['perfekte Voraussicht'].bis_1h)} und "
             f"{pct(ex['üblich'].bis_1h)} der Aufgaben innerhalb 1 h und bedienten {pct(ex['PSP'].aktion_sofort)}, {pct(ex['perfekte Voraussicht'].aktion_sofort)} und "
             f"{pct(ex['üblich'].aktion_sofort)} der Aktionen sofort. Dafür brauchten sie {de(ex['PSP'].stunden, 0)}, {de(ex['perfekte Voraussicht'].stunden, 0)} und "
             f"{de(ex['üblich'].stunden, 0)} Schichtstunden.")

    # 5 Ergebnisse
    doc.heading("5  Ergebnisse über 46 Wochen", keep=3.5)
    doc.figure(2.9, chart_results(D), f"Schichtstunden je Woche, Anteil der W_-Aufgaben, die innerhalb 1 h begonnen wurden, und Anteil der Aktionen, die sofort "
               f"einen Berechtigten fanden. Zum Vergleich die echten Schichten (Ist): {de(ist.stunden, 0)} h, {pct(ist.bis_1h)}, {pct(ist.aktion_sofort)}.")
    rows = [["Ist (echte Schichten)", "–", de(ist.stunden, 0), pct(ist.bis_1h), de(ist.warten_mittel_h, 2) + " h", pct(ist.aktion_sofort)]]
    for rho in RHOS:
        for m_ in METHODS:
            r = row(m_, rho)
            rows.append([m_, de(rho, 2), de(r.stunden, 0), pct(r.bis_1h), de(r.warten_mittel_h, 2) + " h", pct(r.aktion_sofort)])
    doc.table(["Verfahren", "rho", "Schichtstunden je Woche", "W_ innerhalb 1 h begonnen", "W_-Wartezeit im Mittel", "Aktionen sofort bedient"], rows,
              [2.0, 0.6, 1.3, 1.4, 1.3, 1.3], align=["left", "right", "right", "right", "right", "right"])
    doc.para("Woche für Woche verglichen (Unterschied zum 4-Wochen-Durchschnitt, in Klammern der 95-%-Bereich):")
    doc.table(["rho", "PSP: Schichtstunden", "PSP: W_ innerhalb 1 h", "PSP: Aktionen sofort", "perfekte Voraussicht: W_ innerhalb 1 h"],
              [[de(rho, 2), f"{de(g[0][0], 0, True)} h ({de(g[0][1], 0, True)} bis {de(g[0][2], 0, True)})",
                f"{de(100 * g[1][0], 1, True)} Pkt. ({de(100 * g[1][1], 1, True)} bis {de(100 * g[1][2], 1, True)})",
                f"{de(100 * g[3][0], 1, True)} Pkt. ({de(100 * g[3][1], 1, True)} bis {de(100 * g[3][2], 1, True)})",
                f"{de(100 * g[2][0], 1, True)} Pkt. ({de(100 * g[2][1], 1, True)} bis {de(100 * g[2][2], 1, True)})"] for rho, g in gain.items()],
              [0.45, 1.55, 1.65, 1.65, 1.9], size=7.6, align=["right", "right", "right", "right", "right"])
    doc.bullets([
        ("Echtes Wissen lohnt sich.", f"Bei knapper Besetzung (rho 1,0) beginnen mit dem echten Bedarf {pct(row('perfekte Voraussicht', 1.0).bis_1h)} der Aufgaben "
                                      f"rechtzeitig, mit dem Durchschnitt nur {pct(row('üblich', 1.0).bis_1h)}, bei fast gleichen Stunden."),
        ("Das PSP holt davon nichts.", f"Es braucht {span([g[0][0] for g in gain.values()])} Stunden mehr je Woche als der Durchschnitt und beginnt etwas weniger "
                                       f"Aufgaben rechtzeitig ({span([100 * g[1][0] for g in gain.values()], 1)} Punkte)."),
    ])
    doc.heading("Aktionen: Ist jemand da, wenn sie anfallen?", 2, keep=2.0)
    doc.para("Anteil der Aktionen, die zu ihrem echten Zeitpunkt einen berechtigten Eingeplanten in seinem Block finden, je Art (rho 0,75):")
    kind_row = lambda m_, k: pct(s[(s.verfahren == m_) & ((s.rho == 0.75) if m_ != "Ist" else s.rho.isna())].iloc[0][f"sofort_{k}"])
    doc.table(["Art", "Ist", "perfekte Voraussicht", "üblich", "PSP"],
              [[k] + [kind_row(m_, k) for m_ in ["Ist"] + METHODS] for k in KINDS]
              + [["alle Aktionen", pct(ist.aktion_sofort)] + [pct(row(m_, 0.75).aktion_sofort) for m_ in METHODS]],
              [2.4, 1.0, 1.4, 1.0, 1.0], align=["left", "right", "right", "right", "right"])
    doc.para("Wie gut die erwarteten Aktionen die echten treffen (Anzahl über alle Fälle, Abweichung nur für offene Fälle, denn nur dort unterscheiden sich PSP und Durchschnitt):")
    doc.table(["", "echt", "4-Wochen-Durchschnitt", "PSP"], [
        ["Aktionen je Woche"] + [de(ah[("ganz", m_)][0], 0) for m_ in METHODS],
        ["davon Stornieren"] + [de(ah[("ganz", m_)][1]["Stornieren"], 0) for m_ in METHODS],
        ["Abweichung je Art und Tag", "–", de(ah[("offen", "üblich")][2], 0) + " %", de(ah[("offen", "PSP")][2], 0) + " %"],
        ["Abweichung je Art und Stunde", "–", de(ah[("offen", "üblich")][3], 0) + " %", de(ah[("offen", "PSP")][3], 0) + " %"],
        ["Art-Stunden mit erwarteten Aktionen"] + [de(ah[("offen", m_)][4], 0) + " %" for m_ in METHODS],
    ], [2.8, 1.0, 1.6, 1.0], align=["left", "right", "right", "right"])
    doc.bullets([
        ("Fast umsonst gedeckt.", f"Wer für die W_-Arbeit ohnehin da ist, darf meist auch die Aktionen machen. Schon der Durchschnitt bedient "
                                  f"{span([row('üblich', r_).aktion_sofort * 100 for r_ in RHOS], 1)} % sofort; echtes Wissen bringt höchstens "
                                  f"{de(max(100 * g[4][0] for g in gain.values()), 1, True)} Punkte."),
        ("Was sie kosten.", f"Gegenüber dem Lauf ohne Aktionen (gleiche Wochen) braucht die perfekte Voraussicht {span(cost['perfekte Voraussicht'])} h mehr je Woche, "
                            f"der Durchschnitt {span(cost['üblich'])} h, das PSP {span(cost['PSP'])} h (beim PSP auch 300 statt 100 Suffixe)."),
        ("PSP etwas schlechter.", f"Es erwartet zu viele Aktionen, vor allem Stornierungen, und verteilt sie auf {de(ah[('offen', 'PSP')][4], 0)} % der Art-Stunden "
                                  f"statt {de(ah[('offen', 'perfekte Voraussicht')][4], 0)} %. Für viele Stunden mit nur einem Bruchteil einer erwarteten Aktion "
                                  f"lohnt die Strafe keinen Mitarbeiter; dort fehlt dann der Berechtigte, wenn doch eine Aktion kommt."),
        ("Warum nie 100 %.", f"Auch mit echtem Wissen werden nur {pct(row('perfekte Voraussicht', 0.75).aktion_sofort)} sofort bedient: Der Plan rechnet je Stunde "
                             f"und zählt Anwesenheit anteilig. Eine Aktion um 12:05 wartet, wenn der Berechtigte erst um 12:30 kommt. "
                             f"{pct(row('perfekte Voraussicht', 0.75).aktion_niemand)} der Aktionen finden in der restlichen Woche keinen Berechtigten mehr."),
    ])
    doc.heading("Warum: Wie gut der Bedarf die echte Arbeit trifft", 2, keep=1.6)
    doc.para("Nur die Arbeit offener Fälle, denn nur dort unterscheiden sich PSP und Durchschnitt:")
    doc.table(["", "4-Wochen-Durchschnitt", "PSP"], [
        ["Abweichung je Schritt und Tag", de(hits[("offen", "üblich")][0], 0) + " %", de(hits[("offen", "PSP")][0], 0) + " %"],
        ["Abweichung je Schritt und Stunde", de(hits[("offen", "üblich")][1], 0) + " %", de(hits[("offen", "PSP")][1], 0) + " %"],
        [f"Schritt-Stunden mit Bedarf (echt {de(hits[('offen', 'perfekte Voraussicht')][2], 0)} %)", de(hits[("offen", "üblich")][2], 0) + " %",
         de(hits[("offen", "PSP")][2], 0) + " %"],
    ], [3.4, 1.6, 1.4], align=["left", "right", "right"])
    doc.para(f"Die Menge stimmt: Für die Testfälle sagt das PSP {de(test[0], 0)} h Arbeit je Woche voraus, echt waren {de(test[1], 0)} h. Auch die Verteilung "
             f"über die Wochentage stimmt im Mittel ungefähr. Aber das PSP streut die Arbeit über fast die Hälfte aller Schritt-Stunden, obwohl in echt nur in knapp "
             f"einem Fünftel welche anfällt. Der Plan muss dann zu vielen Stunden Berechtigte hinstellen und trifft die echten Spitzen trotzdem nicht. "
             f"Für Testfälle allein liegt das PSP je Schritt und Tag {de(test[2], 0)} % daneben.")
    doc.para(f"Der Löser kommt nicht immer bis ans Optimum: Im Mittel liegt ein Plan {span([100 * x for x in D['gap_mean']])} % über der unteren Schranke "
             f"(höchstens {de(100 * D['gap_max'], 0)} %), bei allen drei Verfahren ähnlich. Unterschiede um ±20 Schichtstunden je Woche liegen damit im Rauschen des "
             f"Lösers. Ein erster Lauf am 15.12. hatte einen Fehler: Er behielt nach dem zweiten Lösen immer den zweiten Plan, auch wenn er schlechter war. "
             f"Die erste Fassung dieses PDFs nannte 300 Suffixe je Fall; der Lauf dahinter hatte nur 100. Dieser Lauf zieht 300; der W_-Bedarf trifft damit fast "
             f"gleich (offene Fälle, je Schritt und Stunde {de(hits[('offen', 'PSP')][1], 0)} % daneben, vorher 68 %).", size=8.5, color=INK2)

    # 6 Annahmen
    doc.heading("6  Annahmen, die du prüfen solltest", keep=1.0)
    doc.para("Hier habe ich Lücken in der Vorgabe selbst gefüllt. Wenn etwas davon nicht deiner Idee entspricht, sag es mir:")
    doc.bullets([
        ("Tag verschiebbar, Uhrzeit fest.", "Eine Schicht darf an jedem Montag bis Samstag desselben Monats liegen, ihre Uhrzeiten bleiben wie gearbeitet. "
                                            "Ein Donnerstag-Dienst darf also auch auf einen Montag."),
        ("Schicht = Aktivität im Log.", "Schicht heißt: erstes bis letztes Event des Tages, Pausen über 60 Minuten trennen Blöcke. Tage mit weniger als 5 Events "
                                        "fehlen. Echte Dienstpläne gibt es im Log nicht."),
        ("Leistung je Stunde (rho).", "Wie viel ein Anwesender pro Stunde schafft, ist angenommen (50, 75 oder 100 % der Zeit). Jeder schafft gleich viel, "
                                      "obwohl Mitarbeiter unterschiedlich schnell sind."),
        ("„Gut durchlaufen“.", "Jede Arbeit spätestens in der Stunde nach ihrem Anfall begonnen; Verspätung nur gegen hohe Strafe."),
        ("Mittelwert statt Reserve.", "Geplant wird mit dem Mittel über die 300 Suffixe. Eine Planung auf ein höheres Quantil (z. B. 80 %) wäre eine Variante."),
        ("Neue Anträge ohne PSP.", "Arbeit für Fälle, die am Sonntag noch nicht existieren, kommt bei allen Verfahren aus dem 4-Wochen-Durchschnitt."),
        ("Nur W_-Arbeit und Aktionen.", "Geplant und nachgespielt werden die W_-Sessions und die Aktionen außerhalb davon. Die echten Schichten enthalten auch "
                                        "Zeit, die im Log keine Spur hinterlässt; deshalb ist der Vergleich mit Ist nicht fair."),
        ("Aktionen als Zeitpunkte.", "Aktionen haben keine Dauer und verbrauchen keine Arbeitszeit. Es genügt, dass ein Berechtigter in seinem Block ist; ob er "
                                     "gerade an einer W_-Aufgabe sitzt, zählt nicht."),
        ("Aktionen weich gedeckt.", "Fehlende Deckung kostet 100 Schichtstunden je erwarteter Aktion, ist aber erlaubt. Stunden mit nur einem Bruchteil einer "
                                    "erwarteten Aktion lässt der Plan deshalb lieber offen."),
        ("Aktion = Gruppe von Events.", "Events derselben Person im selben Fall, höchstens 10 Minuten auseinander, sind eine Aktion; die Art ergibt sich aus dem "
                                        "ersten Event. Berechtigt ist, wer ein Event der Art mindestens 30-mal gemacht hat."),
        ("Berechtigung = Erfahrung.", "Berechtigt ist, wer den Schritt mindestens 30-mal gemacht hat. Echte Rechte stehen nicht im Log."),
        ("Woche für Woche.", "Jede Woche wird einzeln geplant, ohne Blick auf die restlichen Wochen des Monats. Was früh im Monat verbraucht wird, fehlt später."),
        ("Trainingsfälle.", "Rund 80 % der offenen Fälle hat das PSP im Training gesehen. Das bevorzugt das PSP eher."),
    ])

    # 7 Anhang
    doc.heading("7  Anhang: Dateien, Aufruf, Parameter", keep=2.6)
    doc.table(["Was", "Wo"], [
        ["Planung", "prescriptive/policies/multi-instance/plan_staff_week.py"],
        ["PSP-Ziehung", "calendar_sampler.py, Modell scripts/results_100k/kalender_zeit_20261214/checkpoints/ep001"],
        ["Ergebnisse", "results/einsatzplan_aktionen/: wochen.csv (je Woche), zusammenfassung.csv, plan_2016-09-12.csv (Beispielplan), bedarf.npz "
                       "(Bedarf und Aktionen je Verfahren), lauf.log"],
        ["Ziehungen", "results/einsatzplan_aktionen/ziehungen_300_mit_aktionen.pkl (2,1 GB, einmal rund 45 Minuten mit GPU)"],
        ["Lauf ohne Aktionen", "results/einsatzplan/ (100 Suffixe je Fall)"],
        ["Erster Lauf mit Fehler", "results/einsatzplan_v1_fehler/"],
        ["Prüfung der Aktionsziehung", "check_action_draws.py, results/aktionen_ziehung.log"],
        ["Dieses PDF", "describe_staff_planning.py"],
        ["Aufruf", "../../../process-simulation-engine/.venv/bin/python -u -W ignore plan_staff_week.py --out results/einsatzplan_aktionen (rund 2 h 15 min, in tmux)"],
        ["Parameter", "300 Suffixe je Fall; Dauer höchstens 2 h; Pause über 60 min trennt Blöcke; Tage mit mindestens 5 Events; Berechtigung ab 30 Sessions; "
                      "4 Vorwochen; rho 0,5 / 0,75 / 1,0; Strafe 100 Schichtstunden je Stunde Verspätung; Aktionen: bis 60 s neben einer Session zählt als darin, "
                      "höchstens 10 min zwischen Events einer Aktion, Berechtigung ab 30 Events, Strafe 100 je erwarteter Aktion; Löser 60 s / 180 s, Lücke 1 %"],
    ], [1.5, 4.9], size=7.8)
    doc.close()
    print(f"geschrieben: {OUT} ({doc.page} Seiten)")


if __name__ == "__main__":
    build()
