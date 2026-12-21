"""
Sagt das PSP am Monatsanfang, in welcher der nächsten vier Wochen ein W_-Schritt als Nächstes beginnt?

Stand ist Sonntag 24:00, danach vier Wochen zu 7 Tagen; alle 46 Sonntage, zur Kontrolle nur der letzte Sonntag vor jedem Monatsanfang.
Testfälle, Ziehungen aus check_month_forecast.py. Je offenem Fall und Schritt fünf Antworten: Woche 1 bis 4 oder gar nicht in vier Wochen.
PSP: häufigste Antwort der 100 Suffixe. Vergleich aus den Trainingsfällen: häufigste Antwort je Schritt, Tabelle (letztes Event x Wartezeit), Boosting.

Aufruf aus multi-instance/:
    ../../../process-simulation-engine/.venv/bin/python -u -W ignore check_month_week.py --out results/monat
"""
import argparse
from pathlib import Path

import numpy as np
import pandas as pd

import check_week_forecast as week
from check_psp_value import WAIT
from check_start_error import first_starts

NONE = 4  # Nummer der Antwort "gar nicht in vier Wochen"; 0 bis 3 sind die Wochen
METHODS = ["psp", "boosting", "tabelle", "ueblich"]


def answers(weeks, sessions, activities):
    """Je Zeile und Schritt die Woche des nächsten Beginns."""
    out = np.full((len(weeks), len(activities)), NONE)
    s = first_starts(weeks, sessions)
    number = {a: k for k, a in enumerate(activities)}
    out[s["zeile"], s["activity"].map(number)] = np.minimum(s["tage"] // 7, 3).astype(int)
    return out


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--out", type=Path, required=True)
    out = parser.parse_args().out.resolve()
    from sklearn.ensemble import HistGradientBoostingClassifier
    log, unseen, sessions, activities, weeks = week.load_weeks()
    train, test = (weeks[weeks["fall"].isin(unseen) == side].reset_index(drop=True) for side in (False, True))
    drawn = pd.read_pickle(out / "ziehungen.pkl")
    if len(drawn["suffixe"]) != len(test) or drawn["activities"] != activities:
        raise ValueError("Ziehungen und Fallwochen passen nicht zusammen")
    real, real_train = answers(test, sessions, activities), answers(train, sessions, activities)

    d = drawn["starts"]
    d = d.assign(woche=((d["start"] - test["jetzt"].to_numpy()[d["zeile"]]) // (7 * 86400)).astype(int))
    d = d[d["woche"] < 4].groupby(["zeile", "schritt", "suffix"], as_index=False)["woche"].min()
    p = {m: np.zeros((len(test), len(activities), 5)) for m in METHODS}
    np.add.at(p["psp"], (d["zeile"], d["schritt"], d["woche"]), 1)
    p["psp"] /= np.maximum(drawn["suffixe"], 1)[:, None, None]
    p["psp"][:, :, NONE] = 1 - p["psp"][:, :, :4].sum(2)
    key = lambda f: f["letztes"] + "|" + np.digitize(f["wartet_tage"], WAIT).astype(str)
    group, group_train = key(test).to_numpy(), key(train).to_numpy()
    x, z = week.features(train, train), week.features(train, test)
    for k, a in enumerate(activities):
        one = np.eye(5)[real_train[:, k]]
        p["ueblich"][:, k] = one.mean(0)
        table = pd.DataFrame(one).groupby(group_train).agg(["sum"]).droplevel(1, axis=1)
        table = table.add(20 * one.mean(0)).div(table.sum(1) + 20, axis=0)
        p["tabelle"][:, k] = table.reindex(group).fillna(dict(enumerate(one.mean(0)))).to_numpy()
        if len(np.unique(real_train[:, k])) < 5 or (np.bincount(real_train[:, k], minlength=5) < 50).any():
            p["boosting"][:, k] = p["tabelle"][:, k]
            continue
        model = HistGradientBoostingClassifier(max_iter=200, learning_rate=0.05, min_samples_leaf=50, categorical_features=[0], early_stopping=True, random_state=0)
        p["boosting"][:, k] = model.fit(x, real_train[:, k]).predict_proba(z)

    # Letzter Sonntag vor jedem Monatsanfang
    stamps = pd.to_datetime(test["jetzt"], unit="s", utc=True).dt.tz_convert("Europe/Amsterdam").dt.tz_localize(None)
    sundays = pd.Series(sorted(stamps.unique()))
    starts = {sundays[sundays <= m].max() for m in pd.date_range("2016-03-01", "2016-12-01", freq="MS") if (sundays <= m).any()}
    month = stamps.isin(starts).to_numpy()

    rows, sure, spread = [], [], []
    for name, use in (("alle Sonntage", np.ones(len(test), bool)), ("nur Monatsanfang", month)):
        for a in [*activities, "alle W_-Schritte"]:
            k = [activities.index(a)] if a in activities else list(range(len(activities)))
            y = real[use][:, k].ravel()
            comes = y < NONE
            if comes.sum() < 100:
                continue
            row = {"stand": name, "schritt": a, "kommt": int(comes.sum()), **{f"anteil_woche_{w + 1}": (y[comes] == w).mean() for w in range(4)}}
            for m in METHODS:
                q = p[m][use][:, k].reshape(-1, 5)
                inside = q[:, :4].argmax(1)
                row[f"{m}_richtige_woche"] = (inside == y)[comes].mean()
                row[f"{m}_spaeter_richtig"] = (inside == y)[comes & (y > 0)].mean()  # wenn es erst in Woche 2 bis 4 so weit ist
                row[f"{m}_hoechstens_eine_daneben"] = (np.abs(inside - y) <= 1)[comes].mean()
                row[f"{m}_fuenf_antworten"] = (q.argmax(1) == y).mean()
                for limit in (0.5, 0.8):
                    for w in (0, 1, 2, 3, "alle"):
                        said = q[:, :4] >= limit if w == "alle" else np.eye(4, dtype=bool)[w] & (q[:, :4] >= limit)
                        line, value = np.nonzero(said)
                        good = y[line] == value
                        total = comes.sum() if w == "alle" else (y == w).sum()
                        sure.append({"stand": name, "schritt": a, "methode": m, "ab": limit, "woche": w if w == "alle" else w + 1, "genannt": len(line), "stimmt": good.mean() if len(line) else np.nan, "gefunden": good.sum() / max(total, 1)})
            if name == "alle Sonntage":
                for w in range(4):
                    spread.append({"schritt": a, "woche": w + 1, "kommt": (y == w).mean(), **{f"auc_{m}": week.auc(y == w, p[m][:, k].reshape(-1, 5)[:, w]) for m in METHODS[:3]}})
            rows.append(row)
    table, sure, spread = pd.DataFrame(rows), pd.DataFrame(sure), pd.DataFrame(spread)
    table.to_csv(out / "welche_woche.csv", index=False), sure.to_csv(out / "welche_woche_sicher.csv", index=False), spread.to_csv(out / "welche_woche_auc.csv", index=False)

    # Vorsprung PSP gegen die anderen, gepaart, Bootstrap über Fälle (alle Sonntage, nur eintretende)
    rng, fall = np.random.default_rng(0), np.repeat(test["fall"].to_numpy(), len(activities))
    y = real.ravel()
    comes = y < NONE
    right = {m: (p[m].reshape(-1, 5)[:, :4].argmax(1) == y).astype(float) for m in METHODS}
    for m in METHODS[1:]:
        c = pd.Series((right["psp"] - right[m])[comes]).groupby(fall[comes]).agg(["sum", "size"]).to_numpy()
        boot = [(v := c[rng.integers(0, len(c), len(c))].sum(0))[0] / v[1] for _ in range(1000)]
        print(f"richtige Woche, PSP minus {m}: {c[:, 0].sum() / c[:, 1].sum():+.3f} [{np.quantile(boot, 0.025):+.3f}, {np.quantile(boot, 0.975):+.3f}]")
    print(f"{month.sum():,} von {len(test):,} Fallwochen gehören zu einem Monatsanfang ({len(starts)} Sonntage)")
    with pd.option_context("display.width", 220, "display.max_columns", 40, "display.max_rows", 300):
        print(table.set_index(["stand", "schritt"]).T.round(2).to_string())
        print(sure[(sure["stand"] == "alle Sonntage") & sure["methode"].isin(["psp", "boosting"])].round(3).to_string(index=False))
        print(spread.round(2).to_string(index=False))


if __name__ == "__main__":
    main()
