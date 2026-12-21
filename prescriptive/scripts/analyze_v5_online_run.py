"""Reproduzierbare Nachauswertung eines abgeschlossenen v5-Online-Vergleichs.

Liest gespeicherte Fälle, Entscheidungen und Protokolle; kein neues Sampling,
Training oder Simulatorlauf. Unsicherheitsangaben bleiben deskriptiv, weil nur
ein Simulatorseed vorliegt und die Fälle gemeinsame Ressourcen verwenden.
"""
import argparse
from collections import Counter
from datetime import datetime
import hashlib
import html
import json
import os
from pathlib import Path
import sys
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[2]
BASE = ROOT / "prescriptive/scripts/results_100k/bpic17_sim_v5_kontext_20261203/tf10_step005"
DEFAULT = BASE / "online_ep12_slearner_crn300_20261205"
POINTS = {
    "handle_leads": "Rückruf / Leads",
    "annehmen_bei_konzept": "Annahme bei Konzept",
    "annehmen_nach_vervollstaendigung": "Annahme nach Vervollständigung",
    "channel+angebot_nachlegen": "Versand / weiteres Angebot",
    "neues_angebot_beim_nachfassen": "Angebot beim Nachfassen",
}
TERMINALS = ("A_Pending", "A_Cancelled", "A_Denied")


def sha(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def dump(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False))


def token(value):
    value = str(value)
    return value if "|" in value else value + "|complete"


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--run", type=Path, default=DEFAULT)
    p.add_argument("--out", type=Path)
    p.add_argument("--truth", type=Path, default=BASE / "diagnose_ep12_20261205/truth.pkl")
    args = p.parse_args()
    run = args.run.resolve()
    out = args.out.resolve() if args.out else run / "analyse_ausfuehrlich_20261205"
    out.mkdir(parents=True, exist_ok=True)
    os.environ["MPLCONFIGDIR"] = str(out / "matplotlib")
    for key in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"):
        os.environ[key] = "1"
    sys.path.insert(0, str(ROOT))
    import numpy as np
    import pandas as pd
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    manifest = json.loads((run / "manifest.json").read_text())
    summary = json.loads((run / "summary.json").read_text())
    assert json.loads((run / "status.json").read_text())["status"] == "completed"
    # Die zum Lauf gehörenden Quellkopien prüfen, nicht inzwischen geänderten Code.
    for name, digest in manifest["config_sha256"].items():
        assert sha(run / name) == digest, name
    for name, digest in manifest["source_sha256"].items():
        assert sha(run / "source_snapshot" / name) == digest, name
    for name, digest in manifest["checkpoint_snapshot"]["sha256"].items():
        assert sha(Path(manifest["checkpoint"]) / name) == digest, name

    paired = pd.read_csv(run / "paired_cases.csv")
    audit = pd.read_pickle(run / "slearner/decisions.pkl")
    choices = pd.read_pickle(run / "slearner/choices.pkl")
    cases = {arm: pd.read_csv(run / arm / "cases.csv") for arm in ("bank", "slearner")}
    events = {arm: pd.read_pickle(run / arm / "events.pkl") for arm in cases}
    ids = set(paired.case)
    assert len(paired) == manifest["cases"] and paired.case.is_unique
    assert set(audit.case) <= ids and set(choices.case) <= ids
    for col in ("start", "case:RequestedAmount", "case:LoanGoal", "case:ApplicationType"):
        assert paired[col + "_bank"].fillna("").equals(paired[col + "_slearner"].fillna("")), col
    assert np.allclose(paired.gain_days, paired.cycle_days_bank - paired.cycle_days_slearner)
    assert np.isclose(paired.gain_days.mean(), summary["gain_days_bank_minus_policy"])

    first = choices.groupby(["case", "point"]).time.min().rename("first_time")
    audit = audit.join(first, on=["case", "point"])
    audit["first_visit"] = np.isclose(audit.time, audit.first_time, atol=1e-6, rtol=0)
    audit["n_options"] = audit.options.map(len)
    audit["gap_gt_196se"] = audit.best_minus_second_gain_days > 1.96 * audit.paired_mc_se_days
    audit["gap_se_ratio"] = audit.best_minus_second_gain_days / audit.paired_mc_se_days
    audit["predicted_chosen_total_days"] = [v[o.index(c)] for v, o, c in
        zip(audit.predicted_total_days, audit.options, audit.choice)]
    actual = cases["slearner"].set_index("case").cycle_days
    audit["actual_total_days"] = audit.case.map(actual)
    audit["chosen_prediction_error_days"] = audit.predicted_chosen_total_days - audit.actual_total_days
    assert (audit.samples_per_action == manifest["samples_per_action"]).all()
    assert audit.keyed_noise.all()
    assert (audit.paired_mc_se_days > 0).all()
    assert all(c == o[int(np.argmin(v))] for c, o, v in
               zip(audit.choice, audit.options, audit.predicted_total_days))
    assert audit[audit.point == "channel+angebot_nachlegen"].first_visit.all()

    gain = paired.gain_days
    paired["deviation_delta"] = paired.conformance_deviations_slearner - paired.conformance_deviations_bank
    paired["time_result"] = np.select([gain > 1e-6, gain < -1e-6], ["schneller", "langsamer"], default="gleich")
    paired["conformance_result"] = np.select([paired.deviation_delta < 0, paired.deviation_delta > 0],
                                             ["besser", "schlechter"], default="gleich")
    tables = {}
    tables["kennzahlen"] = pd.DataFrame(summary["metrics"])
    tables["konformanz_wechsel"] = pd.crosstab(paired.conformant_bank, paired.conformant_slearner).rename_axis(
        index="Bank vollständig konform", columns="Policy vollständig konform").reset_index()
    tables["zeit_konformanz"] = pd.crosstab(paired.time_result, paired.conformance_result).reset_index()
    tables["abweichungszahl"] = pd.DataFrame({arm: cases[arm].conformance_deviations.value_counts() for arm in cases}).fillna(0).astype(int).sort_index().rename_axis("Abweichungen je Fall").reset_index()
    tables["fallvergleiche"] = paired
    tables["extreme_faelle"] = pd.concat([paired.nsmallest(10, "gain_days"), paired.nlargest(10, "gain_days")])

    # Endstatus getrennt vom rein technischen Vorliegen eines Prozessendes.
    terminal_rows = []
    for arm, ev in events.items():
        assert set(ev["case:concept:name"]) == ids
        terminals = ev[ev["concept:name"].isin(TERMINALS)]
        counts = terminals.groupby("case:concept:name").size()
        assert set(counts.index) == ids
        last = terminals.sort_values("time:timestamp", kind="stable").groupby("case:concept:name").tail(1)
        terminal_map = last.set_index("case:concept:name")["concept:name"]
        paired["endstatus_" + arm] = paired.case.map(terminal_map)
        c = cases[arm].copy()
        c["endstatus"] = c.case.map(terminal_map)
        for state, group in c.groupby("endstatus"):
            terminal_rows.append({"arm": arm, "endstatus": state, "cases": len(group),
                "pct": 100 * len(group) / len(c), "mean_days": group.cycle_days.mean(),
                "median_days": group.cycle_days.median(), "multiple_terminal_markers": int((counts.loc[group.case] > 1).sum())})
    tables["endstatus"] = pd.DataFrame(terminal_rows)
    tables["endstatus_wechsel"] = pd.crosstab(paired.endstatus_bank, paired.endstatus_slearner).reset_index()

    # Deskriptive Fallgruppen: keine unabhängigen kausalen Untergruppenversuche.
    strata = []
    for attr in ("case:RequestedAmount", "case:LoanGoal", "case:ApplicationType"):
        labels = (pd.Series(np.where(paired[attr + "_bank"] < 11000, "< 11.000", ">= 11.000"), index=paired.index)
                  if attr == "case:RequestedAmount" else paired[attr + "_bank"].fillna("fehlend"))
        for name, group in paired.groupby(labels):
            strata.append({"attribute": attr, "group": name, "cases": len(group),
                "bank_mean_days": group.cycle_days_bank.mean(), "policy_mean_days": group.cycle_days_slearner.mean(),
                "gain_days": group.gain_days.mean(), "faster_pct": 100 * (group.gain_days > 0).mean(),
                "deviation_delta": group.deviation_delta.mean()})
    tables["fallgruppen"] = pd.DataFrame(strata)

    point_stats = audit.groupby("point").agg(decisions=("case", "size"), cases=("case", "nunique"),
        first_visits=("first_visit", "sum"), median_gap_days=("best_minus_second_gain_days", "median"),
        median_mc_se_days=("paired_mc_se_days", "median"), gap_gt_196se=("gap_gt_196se", "sum"),
        gap_gt_196se_pct=("gap_gt_196se", lambda s: 100 * s.mean()),
        total_seconds=("elapsed_seconds", "sum"), mean_seconds=("elapsed_seconds", "mean"),
        mean_chosen_prediction_error_days=("chosen_prediction_error_days", "mean")).reset_index()
    point_stats["repeated_visits"] = point_stats.decisions - point_stats.first_visits
    tables["entscheidungspunkte"] = point_stats
    tables["unsicherheit_kontext"] = audit.groupby(["point", "context", "first_visit"]).agg(
        decisions=("case", "size"), median_gap_days=("best_minus_second_gain_days", "median"),
        median_mc_se_days=("paired_mc_se_days", "median"), gap_gt_196se_pct=("gap_gt_196se", lambda s: 100 * s.mean())).reset_index()
    tables["entscheidungen"] = audit.drop(columns=["options", "predicted_total_days"]).copy()
    tables["entscheidungen"]["options"] = audit.options.map(lambda v: json.dumps(v, ensure_ascii=False))
    tables["entscheidungen"]["predicted_total_days"] = audit.predicted_total_days.map(json.dumps)

    # Referenz auf unberührten RCT-Testfällen; unter randomisierten Fortsetzungen.
    truth = pd.read_pickle(args.truth)
    reference = truth.groupby(["point", "group", "observed"]).rest_tage.agg(["size", "mean", "var"]).reset_index()
    reference["canonical"] = reference.observed.map(token)
    lookup = {(r.point, r.group, r.canonical): r for r in reference.itertuples()}
    first_audit = audit[audit.first_visit].copy()
    reference_rows = []
    for r in first_audit.itertuples():
        values = [lookup[(r.point, r.context, token(o))] for o in r.options]
        best = min(values, key=lambda x: x.mean)
        chosen = lookup[(r.point, r.context, token(r.choice))]
        difference = chosen.mean - best.mean
        se = float(np.sqrt(chosen.var / chosen.size + best.var / best.size))
        reference_rows.append({"case": r.case, "point": r.point, "context": r.context,
            "choice": r.choice, "rct_best_feasible": best.observed,
            "rct_best_match": token(r.choice) == best.canonical,
            "rct_group_mean_gap_days": difference, "rct_group_contrast_se": se,
            "chosen_clearly_worse_rct_group": difference > 1.96 * se})
    matched = pd.DataFrame(reference_rows)
    tables["rct_referenz"] = reference.drop(columns="canonical")
    tables["rct_wahlvergleich"] = matched
    context_rows = []
    for (point, context), group in matched.groupby(["point", "context"]):
        distribution = group.choice.value_counts()
        context_rows.append({"point": point, "context": context, "first_decisions": len(group),
            "choices": "; ".join(f"{name}: {n} ({100*n/len(group):.1f} %)" for name, n in distribution.items()),
            "rct_best_feasible": "; ".join(group.rct_best_feasible.unique()),
            "rct_best_match_pct": 100 * group.rct_best_match.mean(),
            "rct_clearly_worse_choices": int(group.chosen_clearly_worse_rct_group.sum())})
    tables["kontext_erster_besuch"] = pd.DataFrame(context_rows)

    # Effektprotokoll enthält Einlauf und Auslauf: strikt auf bewertete Fälle filtern.
    effect_rows = []
    effect_case_rows = []
    for arm in cases:
        effects = pd.read_pickle(run / arm / "effects.pkl")
        effects = effects[effects.case.isin(ids)].copy()
        triggered = effects.regeln.map(len) > 0
        assert (effects.loc[triggered, "besuch"] == 1).all(), "v5-Effekte nur am ersten Besuch erwartet"
        assert (effects.loc[effects.besuch > 1, ["tage", "angewandt_tage", "abweichung_angewandt"]] == 0).all().all()
        effects["rules"] = effects.regeln.map(lambda v: "; ".join(v))
        for (point, rules), group in effects.groupby(["point", "rules"]):
            effect_rows.append({"arm": arm, "point": point, "rules": rules, "decisions": len(group),
                "logged_error_applications": int(group.abweichung_angewandt.sum()),
                "configured_days_sum": group.tage.sum(), "applied_days_sum": group.angewandt_tage.sum(),
                "redirects": int(group.umgelenkt.sum())})
        for case, group in effects.groupby("case"):
            effect_case_rows.append({"arm": arm, "case": case,
                "logged_error_applications": int(group.abweichung_angewandt.sum()),
                "applied_days_sum": group.angewandt_tage.sum()})
    tables["effekte_regeln"] = pd.DataFrame(effect_rows)
    tables["effekte_faelle"] = pd.DataFrame(effect_case_rows)

    # Gleiche normativen Alignments wie beim Lauf, jetzt mit Diagnose der Züge.
    from prescriptive.policies.konformanz_policy import MODELL, _netz, projektion_events
    from pm4py.algo.conformance.alignments.petri_net import algorithm as alignments
    from pm4py.objects.log.obj import Event, Trace
    net, im, fm = _netz(MODELL)
    alignment_rows = []
    totals = Counter()
    cache = {}
    for arm, ev in events.items():
        expected = cases[arm].set_index("case").conformance_deviations
        for case, group in ev.groupby("case:concept:name", sort=False):
            projection = projektion_events(group.to_dict("records"))
            if projection not in cache:
                trace = Trace([Event({"concept:name": act}) for act in projection])
                cache[projection] = alignments.apply_trace(trace, net, im, fm)
            result = cache[projection]
            moves = []
            for left, right in result["alignment"]:
                if left == ">>" and right not in (">>", None):
                    moves.append(("Modellzug: Aktivität fehlt im Log", right))
                elif right == ">>" and left not in (">>", None):
                    moves.append(("Logzug: zusätzliche Aktivität", left))
            assert len(moves) == int(result["cost"] // 10000) == expected.loc[case], (arm, case)
            totals[arm] += len(moves)
            for (kind, activity), count in Counter(moves).items():
                alignment_rows.append({"arm": arm, "case": case, "kind": kind, "activity": activity, "moves": count})
    align = pd.DataFrame(alignment_rows)
    tables["alignment_einzelfaelle"] = align
    move_table = align.groupby(["kind", "activity", "arm"]).moves.sum().unstack("arm", fill_value=0).reset_index()
    move_table["delta_policy_minus_bank"] = move_table.slearner - move_table.bank
    tables["alignment_arten"] = move_table.sort_values("delta_policy_minus_bank", ascending=False)
    assert all(totals[a] == cases[a].conformance_deviations.sum() for a in cases)

    n = len(paired)
    a_time = float(audit.elapsed_seconds.sum())
    total_time = summary["results"]["slearner"]["elapsed_seconds"]
    extra_moves = float(paired.deviation_delta.mean())
    best = paired.nlargest(5, "gain_days")
    descriptive = {
        "created": datetime.now(ZoneInfo("Europe/Vienna")).isoformat(timespec="seconds"),
        "run": str(run), "completed_run_summary": summary,
        "integrity": {"scored_cases": n, "case_attributes_and_arrivals_identical": True,
            "configs_sources_checkpoint_sha256_verified": True, "alignment_costs_reproduced_all_cases": True,
            "normative_model": str(MODELL), "normative_model_sha256": sha(Path(MODELL)),
            "rct_reference": str(args.truth.resolve()), "rct_reference_sha256": sha(args.truth),
            "analysis_script_sha256": sha(Path(__file__))},
        "paired_gains": {"faster": int((gain > 1e-6).sum()), "slower": int((gain < -1e-6).sum()),
            "tied": int((gain.abs() <= 1e-6).sum()), "median_days": float(gain.median()),
            "p25_days": float(gain.quantile(.25)), "p75_days": float(gain.quantile(.75)),
            "minimum_days": float(gain.min()), "maximum_days": float(gain.max()),
            "trimmed_mean_10pct_days": float(gain.sort_values().iloc[n//10:n-n//10].mean()),
            "mean_without_top5_gains_days": float(paired.drop(best.index).gain_days.mean()),
            "top5_share_of_net_gain_pct": float(100 * best.gain_days.sum() / gain.sum()),
            "same_positive_endpoint_both_cases": int(((paired.endstatus_bank == "A_Pending") & (paired.endstatus_slearner == "A_Pending")).sum())},
        "decision_uncertainty": {"decisions": len(audit), "first_visits": int(audit.first_visit.sum()),
            "repeated_visits": int((~audit.first_visit).sum()), "gap_gt_196se_count": int(audit.gap_gt_196se.sum()),
            "gap_gt_196se_pct": float(100 * audit.gap_gt_196se.mean()),
            "median_gap_days": float(audit.best_minus_second_gain_days.median()),
            "median_mc_se_days": float(audit.paired_mc_se_days.median()),
            "epistemic_uncertainty_identified": False,
            "interpretation": "Deskriptive Separierbarkeit der zwei besten geschätzten Mittelwerte. Auswahl auf denselben Samples; keine selektions- oder multipeltestkorrigierte Garantie, keine Modellgüte-Konfidenz."},
        "rct_diagnostic": {"first_decisions": len(matched), "best_group_mean_match_pct": float(100 * matched.rct_best_match.mean()),
            "chosen_clearly_worse_group_count": int(matched.chosen_clearly_worse_rct_group.sum()),
            "interpretation": "Gruppenreferenz unter randomisierten RCT-Fortsetzungen; keine optimale Online-Policy und kein kausal identifizierter Regret."},
        "runtime": {"policy_minutes": total_time / 60, "decision_timer_seconds": a_time,
            "decision_timer_share_pct": 100 * a_time / total_time, "mean_seconds_per_decision": a_time / len(audit),
            "mean_decisions_per_case": len(audit) / n,
            "suffixes": int((audit.n_options * audit.samples_per_action).sum()),
            "decision_option_counts": {str(k): int(v) for k, v in audit.n_options.value_counts().items()},
            "forced_single_option_calls": int((choices.options == 1).sum()),
            "other_unevaluated_calls": len(choices) - len(audit) - int((choices.options == 1).sum())},
        "tradeoff": {"additional_alignment_moves_per_case": extra_moves,
            "break_even_days_per_alignment_move": float(gain.mean() / extra_moves),
            "interpretation": "Nur Vergleich dieser beiden Policy-Punkte für J=mittlere Tage+lambda*mittlere Abweichungszahl; keine geschätzte Paretofront."},
        "limitations": ["Ein Seed; Fälle teilen Ressourcen, keine unabhängigen Wiederholungen und kein Seed-Konfidenzintervall.",
            "Trainingsdaten und Evaluation aus demselben Simulator; kein Nachweis realer Übertragbarkeit.",
            "Greedy Verbesserung mit RCT-Fortsetzungen im eingefrorenen Modell; keine iterative Policy-Neuschätzung.",
            "Keine kontrollierte Ablation CRN an/aus, anderer Checkpoints oder weiterer Policy-Baselines.",
            "Endstatusmix verändert sich; weniger A_Pending trotz kürzerer Zeiten.",
            "Zeit- und Logeffekte gekoppelt konfiguriert; Logmanipulation ist kein tatsächlich ausgelassener Arbeitsschritt.",
            "Einzelne optimale Alignments können nicht eindeutig sein; Züge diagnostisch, Kosten exakt geprüft.",
            "Kontexte nur bei tatsächlichem Erstbesuch mit synthetischen Erstbesuchseffekten vergleichbar.",
            "Gepaarte Fallunterschiede sind deskriptiv und keine individuellen kausalen Effekte."]}
    dump(out / "zusammenfassung.json", descriptive)
    for name, table in tables.items():
        table.to_csv(out / (name + ".csv"), index=False, encoding="utf-8-sig")
    with pd.ExcelWriter(out / "auswertung.xlsx", engine="openpyxl") as writer:
        for name, table in tables.items():
            table.to_excel(writer, sheet_name=name[:31], index=False)
            sheet = writer.sheets[name[:31]]
            sheet.freeze_panes = "A2"
            sheet.auto_filter.ref = sheet.dimensions
            for column in sheet.columns:
                width = min(58, max(12, max(len(str(cell.value or "")) for cell in list(column)[:50]) + 2))
                sheet.column_dimensions[column[0].column_letter].width = width

    plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False,
        "figure.facecolor": "white", "savefig.facecolor": "white"})
    colors = {"bank": "#526777", "slearner": "#087d82"}
    def save(fig, name):
        fig.savefig(out / (name + ".png"), dpi=180, bbox_inches="tight")
        fig.savefig(out / (name + ".svg"), bbox_inches="tight")
        plt.close(fig)

    fig, axes = plt.subplots(1, 3, figsize=(15, 4.1), layout="constrained")
    for arm in cases:
        values = np.sort(cases[arm].cycle_days.to_numpy())
        axes[0].step(values, np.arange(1, n+1) / n, where="post", color=colors[arm], label="Bank" if arm == "bank" else "S-Learner")
    axes[0].set(xlabel="Durchlaufzeit (Tage)", ylabel="Anteil abgeschlossener Fälle", title="Verteilung der Durchlaufzeit")
    axes[0].legend(frameon=False)
    axes[1].scatter(paired.cycle_days_bank, paired.cycle_days_slearner, s=22, alpha=.65, color=colors["slearner"])
    lim = max(paired.cycle_days_bank.max(), paired.cycle_days_slearner.max()) * 1.03
    axes[1].plot([0, lim], [0, lim], color="#777", linestyle="--", linewidth=1)
    axes[1].set(xlabel="Bank (Tage)", ylabel="S-Learner (Tage)", title="116 Fälle schneller, 84 langsamer", xlim=(0, lim), ylim=(0, lim))
    axes[2].hist(gain, bins=25, color=colors["slearner"], alpha=.85)
    axes[2].axvline(0, color="#555", linewidth=1)
    axes[2].axvline(gain.mean(), color="#b86516", label=f"Mittel: {gain.mean():.2f} Tage")
    axes[2].set(xlabel="Zeitgewinn Bank − Policy (Tage)", ylabel="Fälle", title="Gepaarte Unterschiede, deskriptiv")
    axes[2].legend(frameon=False)
    fig.suptitle("Epoche 12 · 200 Fälle · ein Simulatorseed", fontsize=14)
    save(fig, "durchlaufzeit")

    fig, axes = plt.subplots(1, 3, figsize=(15, 4.1), layout="constrained")
    x = np.arange(3)
    for offset, arm in [(-.18, "bank"), (.18, "slearner")]:
        values = tables["endstatus"].query("arm == @arm").set_index("endstatus").reindex(TERMINALS)["cases"]
        bars = axes[0].bar(x + offset, values, width=.36, color=colors[arm], label=arm)
        axes[0].bar_label(bars, padding=2)
    axes[0].set(xticks=x, xticklabels=TERMINALS, ylabel="Fälle", title="Endstatus: abgeschlossen ≠ positiv")
    axes[0].legend(frameon=False)
    dist = tables["abweichungszahl"].set_index("Abweichungen je Fall")
    for offset, arm in [(-.18, "bank"), (.18, "slearner")]:
        axes[1].bar(dist.index.to_numpy() + offset, dist[arm], width=.36, color=colors[arm])
    axes[1].set(xlabel="Alignment-Abweichungen je Fall", ylabel="Fälle", title="Konforme Fälle: 94 → 66")
    moves = tables["alignment_arten"].head(6).iloc[::-1]
    labels = [a + (" (fehlt)" if k.startswith("Modellzug") else " (zusätzlich)") for k, a in zip(moves.kind, moves.activity)]
    axes[2].barh(labels, moves.delta_policy_minus_bank, color="#b86516")
    axes[2].set(xlabel="Zusätzliche Züge Policy − Bank", title="Diagnose optimaler Alignments")
    save(fig, "konformanz_endstatus")

    fig, axes = plt.subplots(1, 2, figsize=(13, 4.8), layout="constrained")
    for point, group in audit.groupby("point"):
        axes[0].scatter(group.paired_mc_se_days, group.best_minus_second_gain_days, s=15, alpha=.6, label=POINTS[point])
    limit = audit.paired_mc_se_days.max() * 1.03
    axes[0].plot([0, limit], [0, 1.96*limit], color="#333", linestyle="--", label="Vorteil = 1,96 × MC-SE")
    axes[0].set(xlabel="Gepaarter MC-Standardfehler (Tage)", ylabel="Geschätzter Vorteil (Tage)", title="Schätzunsicherheit des Aktionskontrasts")
    axes[0].legend(frameon=False, fontsize=8)
    axes[1].barh([POINTS[p] for p in point_stats.point], point_stats.gap_gt_196se_pct, color=colors["slearner"])
    axes[1].set(xlabel="Anteil Vorteil > 1,96 × MC-SE (%)", xlim=(0, 100), title="Deskriptive statistische Separierbarkeit")
    fig.suptitle("810 Entscheidungen · je 300 Ziehungen/Aktion · epistemische Unsicherheit nicht bestimmt", fontsize=12)
    save(fig, "aktionsunsicherheit")

    def table(name, digits=3):
        return '<div class="scroll">' + tables[name].round(digits).to_html(index=False, border=0, escape=True) + "</div>"
    def image(name, alt):
        return f'<a href="{name}.svg"><img src="{name}.png" alt="{html.escape(alt)}"></a>'
    pending = tables["endstatus"].query("endstatus == 'A_Pending'").set_index("arm")["cases"]
    page = ["<!doctype html><html lang='de'><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'>",
        "<title>Ausführliche Bewertung: v5, Epoche 12, 200 Online-Fälle</title>",
        "<style>body{font:16px system-ui;max-width:1450px;margin:32px auto;padding:0 20px;color:#18323c;line-height:1.55}h1{line-height:1.2}p{max-width:1100px}.lead{font-size:20px}.note{background:#fff1d9;padding:16px;border-left:4px solid #b86516}.good{background:#e8f4f3;padding:16px}.scroll{overflow:auto}table{border-collapse:collapse;font-size:13px;margin:18px 0}th,td{border:1px solid #d5dfe2;padding:8px;text-align:left}th{background:#edf3f4}img{width:100%;height:auto}a{color:#087d82}code{font-size:13px}</style>",
        "<h1>Bewertung des vollständigen Online-Laufs: Epoche 12</h1>",
        f"<p>{html.escape(descriptive['created'])} · abgeschlossen am {html.escape(summary['completed'])} · 200 bewertete Fälle, Seed 0.</p>",
        "<p class='lead'><b>Die Durchlaufzeit-Policy zeigt einen deutlichen Zeitgewinn in diesem Lauf, bezahlt ihn aber mit schlechterer Conformance und einem ungünstigeren Endstatusmix. Die kontextabhängigen Effekte sind nur teilweise in der Aktionswahl sichtbar.</b></p>",
        "<p><a href='auswertung.xlsx'>Excel: sämtliche Tabellen</a> · <a href='zusammenfassung.json'>Kennzahlen und Prüfprotokoll</a> · <a href='../manifest.json'>Originaler Versuchsaufbau</a></p>",
        "<h2>Versuchsaufbau und Aussagebereich</h2>",
        "<p>Eingefrorener PSP-S-Learner aus Epoche 12, Teacher Forcing 0,90 im gespeicherten Trainingscheckpoint; im Online-Lauf frei gezogene Suffixe. Training auf 60.000 v5-RCT-Fällen (39.001 Training, 8.999 Validierung, 12.000 Test), Datengenerierung mit Seeds 1042/1043. Die Online-Evaluation verwendet einen neuen Simulatorlauf mit Seed 0. Einlauf: 700 Fälle; bewertet: 200; Auslauf: 1.300. Bank und Policy haben identische Ankünfte und Ausgangsattribute; die Fälle teilen Ressourcen in ihrer jeweiligen Simulatorwelt.</p>",
        "<p>Fünf Prozessentscheidungen, Mitarbeiterwahl durch den Simulator. Je verfügbarer Aktion 300 Suffixe mit keyed_noise/CRN. Auswahl ausschließlich nach erwarteter Gesamtdurchlaufzeit; kein Conformance-Ziel, keine Unsicherheitsschwelle, keine nachträglichen Übergangsmasken. Versand/Angebot wird nur beim ersten Besuch gesteuert, andere Punkte auch bei Wiederholungen. Das Modell bleibt unverändert: ein Greedy-Verbesserungsschritt auf Basis gelernter randomisierter RCT-Fortsetzungen, kein iteratives Policy-Training.</p>",
        "<h2>Ergebnis: Zeitgewinn und Zielkonflikt</h2>", table("kennzahlen"),
        f"<p class='good'>Mittlere Durchlaufzeit 22,490 → 18,966 Tage: <b>3,523 Tage bzw. 15,7 % kürzer</b>. Auch Median und P90 sinken. Die Eventzahl steigt leicht; der Gewinn entsteht daher nicht einfach durch kürzere Eventsequenzen.</p>",
        image("durchlaufzeit", "Verteilung der Durchlaufzeiten und gepaarten Unterschiede"),
        f"<p>116 Fälle sind schneller, 84 langsamer. Der Median der gepaarten Zeitgewinne beträgt {gain.median():.3f} Tage; die mittleren 50 % liegen zwischen {gain.quantile(.25):.3f} und {gain.quantile(.75):.3f} Tagen. Das ist eine andere Kennzahl als die Differenz der beiden marginalen Mediane. Der um je 10 % getrimmte Mittelwert beträgt {descriptive['paired_gains']['trimmed_mean_10pct_days']:.3f} Tage; ohne die fünf größten Gewinne bleiben {descriptive['paired_gains']['mean_without_top5_gains_days']:.3f} Tage mittlerer Gewinn. Die Verbesserung hängt somit nicht ausschließlich an den stärksten Ausreißern.</p>",
        f"<p>Die fünf größten Gewinne tragen allerdings {descriptive['paired_gains']['top5_share_of_net_gain_pct']:.1f} % zum gesamten Nettogewinn bei; die Streuung ist erheblich. Die extremen Fallunterschiede reichen von {gain.min():.2f} bis {gain.max():.2f} Tagen. Solche Unterschiede enthalten neben der Policywirkung auch geänderte Prozesspfade und gemeinsame Warteschlangeneffekte.</p>",
        "<p>Nach Antragstyp ist das Ergebnis ungleich: Bei 167 New-credit-Fällen beträgt der deskriptive mittlere Gewinn 4,37 Tage, bei 33 Limit-raise-Fällen entsteht dagegen eine Verlängerung um 0,75 Tage und ein Anstieg um 0,82 Alignment-Abweichungen je Fall. Das passt als Diagnose zum schwachen Aktionswechsel beim Nachfassen von Limit-raise-Fällen, belegt aber keine isolierte Ursache.</p>",
        "<p class='note'>Nur ein Simulatorseed. Der gespeicherte deskriptive Standardfehler der gepaarten Fallunterschiede beträgt 1,249 Tage. Gemeinsame Ressourcen und veränderte Warteschlangen machen die Fälle abhängig. Daraus wird hier weder ein verlässliches Seed-Konfidenzintervall noch ein Signifikanznachweis abgeleitet. Auch einzelne Fallunterschiede sind keine identifizierten individuellen kausalen Effekte.</p>",
        "<h2>Conformance und fachliche Endzustände</h2>",
        "<p>Alignment-Abweichungen steigen von 177 auf 244, also um 67 insgesamt (+37,9 %). Vollständig konform sind 94 → 66 Fälle (−14 Prozentpunkte). Bei den gepaarten Fällen wechseln 47 von konform zu nicht konform, 19 in die Gegenrichtung; 47 bleiben konform, 87 nicht konform. Das sind Abweichungszüge optimaler Alignments, keine gezählten ungültigen Einzelübergänge.</p>",
        image("konformanz_endstatus", "Conformance, Abweichungsarten und fachliche Endzustände"),
        table("alignment_arten"),
        "<p>Die Kosten wurden für sämtliche 400 Fallspuren gegen dasselbe normative BPMN-Modell erneut berechnet und exakt bestätigt. Die Arten der Züge beruhen jeweils auf einem optimalen Alignment; mehrere gleich gute Alignments können eine andere Zuordnung ergeben.</p>",
        f"<p><b>100 % Prozessende bedeutet nicht 100 % positiver Abschluss.</b> A_Pending sinkt von {pending['bank']} auf {pending['slearner']} Fälle; A_Cancelled steigt von 67 auf 70, A_Denied von 17 auf 23. Ein kürzerer Fall kann auch schneller in Abbruch oder Ablehnung enden. Der reine Zeitzielwert berücksichtigt diesen Unterschied nicht. A_Pending wird hier als positiver Endstatus des Benchmarks gelesen, nicht als Nachweis real ausgezahlter Kredite.</p>", table("endstatus"), table("endstatus_wechsel"),
        "<p>Die Effektkonfiguration koppelt mehrere zeitgünstige Aktionen absichtlich mit möglichen Protokollabweichungen, etwa einem doppelten A_Complete oder einem im Log fehlenden W_Validate application. Zeitverschiebung und Logänderung sind getrennt injizierte Effekte derselben Aktion. Ein fehlender Logeintrag bedeutet dabei keinen tatsächlich eingesparten Arbeitsschritt. Die beobachtete Verschlechterung passt zu diesem Zielkonflikt; eine additive kausale Zerlegung des Zeitgewinns aus den Effektprotokollen wäre unzulässig.</p>",
        "<h2>Welche Kontextunterschiede werden genutzt?</h2>",
        f"<p>Die synthetischen Kontextregeln gelten ausschließlich beim tatsächlichen ersten Besuch. Daher werden hier nur {int(audit.first_visit.sum())} erste Mehrfachentscheidungen ausgewertet, getrennt von {int((~audit.first_visit).sum())} späteren Modellentscheidungen. Die Bestimmung des Erstbesuchs schließt erzwungene Ein-Option-Aufrufe ein.</p>",
        table("kontext_erster_besuch", 1),
        "<p>Beim Rückruf zeigt die Richtung eine sinnvolle Betragsabhängigkeit: Start bei großen Beträgen 42/57, bei kleinen 34/71. Bei der Konzeptentscheidung sinkt die Annahmequote von 32/41 bei kleinen auf 10/18 bei großen Beträgen; der Wechsel in Richtung Vervollständigung ist also teilweise sichtbar. Bei der Annahme nach Vervollständigung dominiert dagegen A_Accepted auch bei jungen Auto-/Umschuldungsfällen (27/36), obwohl dort die Resume-Option in den hinterlegten Effekten und in der RCT-Gruppenreferenz günstiger ist. Bei jungen Fällen mit anderem Zweck wird die günstige Annahme in 32/33 Fällen gewählt, bei älteren in 33/39.</p>",
        "<p>Versand wird bei kleinen wie großen jungen Fällen überwiegend online gewählt. Der in der additiven Effektkonfiguration vorgesehene Wechsel zur kombinierten Versandoption bei kleinen Beträgen ist kaum sichtbar. Für die tatsächlich resultierende Gesamtrestzeit ist das hier aber kein klarer Fehler: Die beiden RCT-Gruppenmittel liegen mit 19,200 versus 19,279 Tagen fast gleichauf. Eine isolierte Zeitverschiebung aus der Konfiguration ist nicht automatisch der gesamte resultierende Aktionskontrast. Bei großen jungen Beträgen wird die empirisch günstige Online-Option in 56/90 Fällen gewählt.</p>",
        "<p>Beim frühen Nachfassen von Limit-raise-Anträgen wählt die Policy nur in 10/28 Fällen das in der RCT-Referenz günstigere neue Angebot; bei anderen frühen Antragstypen die günstigere Resume-Option in 86/140 Fällen. Beim späten Nachfassen gibt es am ersten Besuch lediglich fünf Entscheidungen: dafür trägt dieser Lauf kaum eine belastbare Aussage.</p>",
        "<p class='note'>Die RCT-Referenz bezeichnet die empirisch günstigste Gruppenoption unter randomisierten Folgeentscheidungen, jeweils unter den online verfügbaren Aktionen. Sie ist kein Online-Optimum: Präfixe und Folgeverhalten unterscheiden sich, Ressourcen wirken gemeinsam. Nahe RCT-Gruppenmittel sind keine belastbare Rangordnung. Auch die Schwelle für eine klar ungünstigere Gruppenwahl ist nur ein deskriptiver, nicht multipeltestkorrigierter Kontrast; die einfache Gruppen-SE-Formel erfasst keine gemeinsame Ressourcenabhängigkeit. Zeitgewinn gegenüber Bank beweist deshalb nicht, dass alle eingebauten Kontextwechsel gelernt wurden.</p>",
        "<h2>Unsicherheit der Aktionswahl</h2>", image("aktionsunsicherheit", "Vorteil der gewählten Aktion und gepaarter Monte-Carlo-Standardfehler"),
        f"<p>Der mediane geschätzte Abstand zwischen bester und zweitbester Aktion beträgt {audit.best_minus_second_gain_days.median():.3f} Tage; der mediane gepaarte MC-Standardfehler beträgt {audit.paired_mc_se_days.median():.3f} Tage. Nur {int(audit.gap_gt_196se.sum())}/{len(audit)} Entscheidungen ({100*audit.gap_gt_196se.mean():.1f} %) liegen oberhalb der illustrativen Schwelle Vorteil &gt; 1,96 × MC-SE. Bei den übrigen Entscheidungen sind die geschätzten Aktionswerte mit 300 Ziehungen oft schlecht separiert. Ein kleiner geschätzter Abstand kann auch eine tatsächlich geringe Entscheidungsrelevanz bedeuten.</p>",
        "<p>Der MC-Standardfehler misst die endliche Stichprobengenauigkeit innerhalb des gezogenen Modells. Er misst weder Bias noch kalibrierte epistemische Unsicherheit. Beste und zweitbeste Aktion werden auf denselben Ziehungen ausgewählt; daraus folgt zusätzlich keine formal abgesicherte 95-%-Wahlgarantie. Die Policy handelt derzeit auch bei geringer Separierbarkeit. Mehr Ziehungen reduzieren nur diesen numerischen Fehler ungefähr mit 1/√n; viermal so viele Ziehungen würden ihn bei sonst gleichen Bedingungen etwa halbieren.</p>", table("entscheidungspunkte"),
        "<h2>Laufzeit und technische Zuverlässigkeit</h2>",
        f"<p>Der vollständige serielle Policy-Lauf benötigte {total_time/60:.2f} Minuten. {a_time/total_time*100:.2f} % davon entfielen auf die bewerteten Entscheidungen: im Mittel {a_time/len(audit):.2f} Sekunden je Entscheidung, {len(audit)/n:.2f} Entscheidungen je Fall. Insgesamt wurden {descriptive['runtime']['suffixes']:,} Suffixe gezogen: 613 Entscheidungen mit zwei und 197 mit drei Optionen. Hinzu kamen 37 erzwungene Ein-Option-Aufrufe und 180 spätere Versandentscheidungen ohne erneute Modellbewertung. Keine Sampling-Fallbacks, keine abgeschnittenen Fälle, in beiden Armen vollständige Prozessenden.</p>",
        "<p>Die nachfolgende Parallelisierung wurde separat an drei Fällen und 14 Entscheidungen geprüft: exakt gleiche Ereignisse, Wahlen, Prognosen und Standardfehler, Laufzeit 115,33 → 64,66 Sekunden (Faktor 1,78). Diese Stichprobe ist kein neuer vollständiger 200-Fälle-Lauf und erlaubt keine genaue Hochrechnung seiner Parallel-Laufzeit.</p>",
        "<h2>Bewertung für das geplante Mehrzielproblem</h2>",
        f"<p>Bank und Zeit-Policy dominieren einander nicht: die Policy ist schneller, die Bank konformer. Für die beispielhafte Zielfunktion J = mittlere Durchlaufzeit + λ × mittlere Alignment-Abweichungen ergibt sich Policy minus Bank = −3,523 + 0,335 λ. Diese beiden gemessenen Varianten sind bei λ ≈ {gain.mean()/extra_moves:.2f} Tagen pro zusätzlicher Abweichung gleichwertig. Unterhalb liegt die Zeit-Policy vorne, oberhalb die Bank. Das ist eine illustrative Abwägung zweier Punkte, keine optimale Paretofront und keine empfohlene fachliche Gewichtung. Der Endstatus müsste zusätzlich berücksichtigt werden.</p>",
        "<p><b>Empfohlene nächste Auswertung:</b> denselben eingefrorenen Checkpoint über mehrere unabhängige Simulatorseeds mit Bank-Vergleich prüfen; dabei A_Pending, Abbruch und Ablehnung immer mit ausweisen. Anschließend eine Conformance-beschränkte oder gewichtete Policy mit identischem Versuchsaufbau vergleichen und deren Zeit-/Conformance-Kurve messen. Separat lohnt sich eine feste Präfixdiagnose mit mehr Ziehungen in den problematischen Kontextgruppen, um numerisches Samplingrauschen von falscher gelernter Aktionsrichtung zu unterscheiden. Es wurde für diesen Bericht kein weiterer Simulator- oder Trainingslauf gestartet.</p>",
        "<h2>Daten und Nachvollziehbarkeit</h2>",
        "<p>Konfigurationen, Quellkopien und eingefrorener Checkpoint wurden anhand der ursprünglichen SHA-256-Werte geprüft. Alle Fallattribute und Ankunftszeiten stimmen zwischen den Armen überein. Sämtliche aggregierten Kennzahlen und Alignment-Kosten wurden aus den gespeicherten Daten nachgerechnet.</p>",
        "<p>Gruppen-, Fall- und Entscheidungswerte sind deskriptiv. Nur ein Simulatorseed, gleiche Simulatorfamilie für Training und Evaluation, keine Ablationen für CRN oder Checkpointeffekte. Die separat gespeicherte Prognoseabweichung an gewählten Aktionen ist keine saubere Kalibrierungsstudie: Die tatsächlichen späteren Entscheidungen werden durch die neue Policy verändert. Im Online-Audit sind Aktionsmittel und gepaarte Standardfehler gespeichert, keine einzelnen gezogenen Suffixe. Deshalb lässt sich daraus keine Quote ungültiger generierter Übergänge und keine Zerlegung in aleatorische und epistemische Unsicherheit nachträglich rekonstruieren.</p>",
        "<ul>" + "".join(f"<li><a href='{name}.csv'>{html.escape(name)}.csv</a></li>" for name in tables) + "</ul>",
        "</html>"]
    (out / "auswertung.html").write_text("\n".join(page))
    # Den bestehenden Kurzbericht erhalten und um einen eindeutigen Link ergänzen.
    original = run / "auswertung.html"
    link = '<p id="detailed-analysis"><a href="analyse_ausfuehrlich_20261205/auswertung.html">Ausführliche Bewertung: Verteilungen, Conformance, Kontextlernen und Unsicherheit</a></p>'
    if out == run / "analyse_ausfuehrlich_20261205" and 'id="detailed-analysis"' not in original.read_text():
        original.write_text(original.read_text().replace("</html>", link + "</html>"))
    print(json.dumps({"report": str(out / "auswertung.html"), "gains": descriptive["paired_gains"],
        "uncertainty": descriptive["decision_uncertainty"], "rct_diagnostic": descriptive["rct_diagnostic"],
        "runtime": descriptive["runtime"], "alignment_moves": dict(totals)}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
