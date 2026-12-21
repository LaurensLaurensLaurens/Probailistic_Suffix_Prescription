"""
Architekturbild fürs Paper (schematisch, keine Messwerte): Prefix -> Optionen A/B mit gezogenen Suffixen -> Empfehlung.
Beispiel: Wahlpunkt angebot_nachlegen aus BPIC17 (nach O_Created: O_Sent oder O_Create Offer).

    python architektur_bild.py component   # architecture.pdf/.svg/.png ("Predictive component" ...)
    python architektur_bild.py layer       # architecture_layer.pdf/.svg/.png ("Predictive layer" ...)
"""
import sys
from pathlib import Path as File

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, FancyArrowPatch, FancyBboxPatch, PathPatch, Rectangle
from matplotlib.path import Path

WORD = sys.argv[1] if len(sys.argv) > 1 else "component"
INK, MUTED, LINE, FILL = "#1f1f1f", "#595959", "#8a8a8a", "#ececec"
COLOR = {"A": "#0072B2", "B": "#D55E00"}
W, H = 7.2, 3.2          # Zoll: passt ohne Skalieren auf \textwidth
MID, ROW = 1.72, {"A": 2.42, "B": 1.02}

plt.rcParams.update({"font.family": "Liberation Sans", "font.size": 7.5, "pdf.fonttype": 42, "svg.fonttype": "none"})
fig = plt.figure(figsize=(W, H))
ax = fig.add_axes([0, 0, 1, 1], xlim=(0, W), ylim=(0, H))
ax.axis("off")


def text(x, y, s, size=7.5, color=INK, **kw):
    ax.text(x, y, s, fontsize=size, color=color, **{"ha": "center", "va": "center", "linespacing": 1.15, **kw})


def curve(points, color, lw=1.0, arrow=False, z=2):
    path = Path(points, [Path.MOVETO] + [Path.CURVE4] * 3 + [Path.LINETO] * (len(points) - 4))
    if arrow:
        ax.add_patch(FancyArrowPatch(path=path, arrowstyle="-|>", mutation_scale=8, color=color, lw=lw, zorder=z))
    else:
        ax.add_patch(PathPatch(path, fc="none", ec=color, lw=lw, zorder=z))


def arrow(x0, x1, y, color=INK):
    ax.add_patch(FancyArrowPatch((x0, y), (x1, y), arrowstyle="-|>", mutation_scale=8, color=color, lw=1,
                                 shrinkA=0, shrinkB=0))


def box(x0, x1, y0, y1, ec, fc="white", lw=1.0):
    r = 0.05
    ax.add_patch(FancyBboxPatch((x0 + r, y0 + r), x1 - x0 - 2 * r, y1 - y0 - 2 * r, boxstyle=f"round,pad={r}",
                                fc=fc, ec=ec, lw=lw, zorder=3))


# 1 Prefix mit Merkmalen
text(1.2, 3.05, "Process prefix", 8, fontweight="bold")
events = [(0.35, "A_Create\nApplication"), (1.00, "A_Accepted"), (1.54, "O_Create\nOffer"), (2.06, "O_Created")]
ax.plot([0.35, 2.06], [MID, MID], color=LINE, lw=1.2, zorder=1)
ax.plot([0.59, 0.76], [MID, MID], color="white", lw=3, zorder=2)
for x in (0.625, 0.675, 0.725):
    ax.add_patch(Circle((x, MID), 0.013, fc=MUTED, ec="none", zorder=3))
for x, name in events:
    last = x == events[-1][0]
    ax.add_patch(Circle((x, MID), 0.085, fc=INK if last else "white", ec=INK, lw=1.2, zorder=4))
    text(x, MID + 0.15, name, 7, va="bottom", fontweight="bold" if last else "normal")
    text(x, MID - 0.15, "resource\ntime", 6.5, MUTED, va="top")
box(0.06, 2.30, 0.92, 1.2, LINE, FILL, 0.7)
text(1.18, 1.06, "case attributes, e.g., requested amount", 6.5, MUTED, zorder=4)
text(2.60, MID, "intervention point", 7, MUTED, ha="left", style="italic")

# 2 Verzweigung und gezogene Suffixe je Option
text(4.4, 3.05, "Sampled suffixes per option", 8, fontweight="bold")
ax.plot([2.06, 2.36], [MID, MID], color=INK, lw=1.4, solid_capstyle="butt")
OPTION = {"A": "O_Sent", "B": "O_Create Offer"}
SUFFIX = {"A": [(.30, .62, 1.02), (.22, .55, .80, 1.20), (.38, .70), (.28, .50, .92, 1.10)],
          "B": [(.34, .60, .95, 1.22, 1.50), (.25, .70, 1.08), (.30, .52, .86, 1.15, 1.36), (.42, .78, 1.02, 1.28)]}
for k, y in ROW.items():
    c = COLOR[k]
    curve([(2.355, MID), (2.62, MID), (2.42, y), (2.84, y)], c, 1.4, arrow=True)
    box(2.84, 3.54, y - 0.19, y + 0.19, c, lw=1.3)
    text(3.19, y + 0.075, f"Option {k}", 7.5, c, fontweight="bold", zorder=4)
    text(3.19, y - 0.075, OPTION[k], 6.5, zorder=4)
    for dy, gaps in zip((0.33, 0.11, -0.11, -0.33), SUFFIX[k]):
        x0 = 3.68
        curve([(3.54, y), (3.64, y), (3.62, y + dy), (3.78, y + dy), (x0 + gaps[-1], y + dy)], c, 0.8)
        for g in gaps[:-1]:
            ax.add_patch(Circle((x0 + g, y + dy), 0.036, fc="white", ec=c, lw=0.9, zorder=4))
        ax.add_patch(Rectangle((x0 + gaps[-1] - 0.034, y + dy - 0.034), 0.068, 0.068, fc=c, ec=c, zorder=4))
ax.add_patch(Circle((3.98, MID), 0.036, fc="white", ec=MUTED, lw=0.9))
text(4.06, MID, "event", 6.5, MUTED, ha="left")
ax.add_patch(Rectangle((4.496, MID - 0.034), 0.068, 0.068, fc=MUTED, ec=MUTED))
text(4.61, MID, "case end", 6.5, MUTED, ha="left")

# 3 Klammer, Zusammenfassung und Empfehlung
x, t, lo, hi = 5.28, 0.075, ROW["B"] - 0.38, ROW["A"] + 0.38
C = Path.CURVE4
ax.add_patch(PathPatch(Path(
    [(x, hi), (x + t, hi), (x + t, hi), (x + t, hi - 0.1), (x + t, MID + 0.1), (x + t, MID), (x + t, MID), (x + 2 * t, MID),
     (x + t, MID), (x + t, MID), (x + t, MID - 0.1), (x + t, lo + 0.1), (x + t, lo), (x + t, lo), (x, lo)],
    [Path.MOVETO, C, C, C, Path.LINETO, C, C, C, C, C, C, Path.LINETO, C, C, C]), fc="none", ec=INK, lw=1.1))
text(6.28, 3.05, "Evaluation", 8, fontweight="bold")
box(5.47, 6.33, MID - 0.55, MID + 0.55, LINE)
text(5.90, MID + 0.33, "Outcome and\nuncertainty", 7, zorder=4)
for k, y, m, s in (("A", MID + 0.04, 6.05, 0.13), ("B", MID - 0.16, 5.87, 0.19)):
    text(5.57, y, k, 7, COLOR[k], fontweight="bold", zorder=4)
    ax.plot([m - s, m + s], [y, y], color=COLOR[k], lw=1.3, zorder=4)
    for e in (m - s, m + s):
        ax.plot([e, e], [y - 0.03, y + 0.03], color=COLOR[k], lw=1.3, zorder=4)
    ax.add_patch(Circle((m, y), 0.034, fc=COLOR[k], ec=COLOR[k], zorder=5))
ax.add_patch(FancyArrowPatch((5.64, MID - 0.31), (6.25, MID - 0.31), arrowstyle="-|>", mutation_scale=5, color=LINE, lw=0.8,
                             shrinkA=0, shrinkB=0, zorder=4))
text(5.945, MID - 0.42, "better", 6.5, MUTED, zorder=4)
arrow(6.33, 6.5, MID)
box(6.5, 7.14, MID - 0.27, MID + 0.27, COLOR["A"], lw=1.3)
text(6.82, MID + 0.08, "Recommend", 7, zorder=4)
text(6.82, MID - 0.08, "Option A", 7.5, COLOR["A"], fontweight="bold", zorder=4)

# Beschriftung der drei Teile
for x0, x1, name in ((0.06, 2.40, "Predictive"), (2.50, 5.18, "Prescriptive"), (5.28, 7.14, "Policy")):
    ax.plot([x0, x0, x1, x1], [0.48, 0.40, 0.40, 0.48], color=INK, lw=1)
    text((x0 + x1) / 2, 0.22, f"{name} {WORD}", 8.5, fontweight="bold")

out = File(__file__).parent / ("architecture" if WORD == "component" else f"architecture_{WORD}")
for end in ("pdf", "svg", "png"):
    fig.savefig(f"{out}.{end}", dpi=300)
