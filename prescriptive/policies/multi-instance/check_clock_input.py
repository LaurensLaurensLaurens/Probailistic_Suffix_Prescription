"""
Was bringt es, dem Modell beim Ziehen Uhrzeit und Wochentag zu geben? Abschätzung ohne Training (Frage des Nutzers, 14.12.2026).

Statt des PSP zieht ein einfaches Modell aus den Übergängen der Trainingsfälle: Aus dem letzten Event folgen nächstes Event und Abstand, Schritt für Schritt.
Vier Fassungen, sonst gleich:
- ohne Uhrzeit / mit Uhrzeit: Übergänge nur nach letztem Event gewählt, oder nach letztem Event, Wochentag und Stunde (unter 20 Übergängen gröber)
- normal / echt: Abstand aus einer Normalverteilung je Übergang (wie im PSP, unter 0 wird 0), oder der echte Abstand des gewählten Übergangs
Beim ersten Schritt nur Abstände, die länger sind als die Wartezeit am Sonntag. Gleiche 46 Sonntage, Testfälle und 100 Suffixe wie beim PSP (ZZ-TF1 ep25, monat/ziehungen.pkl).

Aufruf aus multi-instance/ (ohne GPU):
    CUDA_VISIBLE_DEVICES="" ../../../process-simulation-engine/.venv/bin/python -u -W ignore check_clock_input.py --out results/uhrzeit
"""
import argparse
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import norm

import check_week_forecast as week
from check_psp_value import CLOSED
from check_start_error import first_starts
from check_week_forecast import CASE

M, DAY, SPAN, LEAST, STEPS = 100, 86400.0, 28 * 86400.0, 20, 200


def clock(seconds):
    """Stunde der Woche 0..167, Ortszeit."""
    t = pd.DatetimeIndex(pd.to_datetime(np.asarray(seconds, dtype=float), unit="s", utc=True)).tz_convert("Europe/Amsterdam")
    return np.asarray(t.weekday * 24 + t.hour)


def levels(hour, with_clock):
    """Immer gröbere Einteilungen der Uhrzeit; die letzte kennt keine Uhrzeit."""
    day = hour // 24
    kind = np.where(day < 5, 0, day - 4)
    return [hour, 200 + kind * 24 + hour % 24, 300 + hour % 24, np.full_like(hour, 400)] if with_clock else [np.full_like(hour, 400)]


class Table:
    """Übergänge nach Gruppe und Abstand sortiert; wählt zufällig einen mit Abstand über einer Schwelle."""

    def __init__(self, group, gap):
        self.order = np.lexsort((gap, group))
        self.gap, (self.keys, self.first, self.count) = gap[self.order], np.unique(group[self.order], return_index=True, return_counts=True)

    def pick(self, group, above, rng):
        """Übergang je Zeile und Zahl der Kandidaten (0: Gruppe gibt es nicht)."""
        at = np.minimum(np.searchsorted(self.keys, group), len(self.keys) - 1)
        known = self.keys[at] == group
        low, end = self.first[at].copy(), self.first[at] + self.count[at]
        for i in np.flatnonzero(known & (above > 0)):
            low[i] = self.first[at[i]] + np.searchsorted(self.gap[self.first[at[i]]:end[i]], above[i], side="right")
        n = np.where(known, end - low, 0)
        return self.order[np.minimum(low + (rng.random(len(group)) * n).astype(int), len(self.order) - 1)], n


class Walker:
    def __init__(self, log, with_clock, normal):
        log = log.sort_values([CASE, "sekunden"], kind="stable")
        label = pd.Categorical(log["concept:name"] + "|" + log["lifecycle:transition"])
        self.labels, code, seconds = list(label.categories), label.codes.astype(int), log["sekunden"].to_numpy()
        same = log[CASE].to_numpy()[1:] == log[CASE].to_numpy()[:-1]
        self.end = len(self.labels)
        self.next = np.append(np.where(same, code[1:], self.end), self.end)
        self.gap = np.append(np.where(same, seconds[1:] - seconds[:-1], 1e12), 1e12)  # Ende: nie wieder ein Event
        self.with_clock, self.normal, self.used = with_clock, normal, np.zeros(4)
        hour = clock(seconds)
        self.tables = [Table(code * 1000 + c, self.gap) for c in levels(hour, with_clock)]
        if normal:
            self.stats = []
            real = self.next < self.end
            for c in levels(hour, with_clock):
                g = pd.DataFrame({"k": (code * 1000 + c) * 100 + self.next, "gap": self.gap})[real].groupby("k")["gap"].agg(["mean", "std", "size"])
                self.stats.append(g)

    def step(self, code, seconds, waited, rng):
        hour, chosen, done = clock(seconds), np.zeros(len(code), dtype=int), np.zeros(len(code), dtype=bool)
        parts = levels(hour, self.with_clock)
        for k, (table, c) in enumerate(zip(self.tables, parts)):
            rest = np.flatnonzero(~done)
            if not len(rest):
                break
            pick, n = table.pick(code[rest] * 1000 + c[rest], waited[rest], rng)
            ok = n >= (LEAST if k + 1 < len(self.tables) else 1)
            chosen[rest[ok]], done[rest[ok]] = pick[ok], True
            self.used[k] += ok.sum()
        follow = np.where(done, self.next[chosen], self.end)  # nie so lange gewartet: kein weiteres Event
        gap = self.gap[chosen].copy()
        if self.normal:
            mean, std = np.full(len(code), np.nan), np.full(len(code), np.nan)
            for k, (g, c) in enumerate(zip(self.stats, parts)):
                key = (code * 1000 + c) * 100 + follow
                found = g.reindex(key)
                use = np.isnan(mean) & (found["size"].to_numpy() >= (LEAST if k + 1 < len(self.stats) else 1))
                mean[use], std[use] = found["mean"].to_numpy()[use], found["std"].fillna(0).to_numpy()[use]
            std = np.maximum(std, 1.0)
            low = np.where(waited > 0, norm.cdf((waited - mean) / std), 0)
            z = norm.ppf(np.clip(low + rng.random(len(code)) * (1 - low), 1e-12, 1 - 1e-12))
            gap = np.maximum(np.maximum(mean + std * z, 0), waited)
        return follow, gap

    def draw(self, test, number, rng):
        """Starts (start/resume) der W_-Schritte in den nächsten 28 Tagen, Format wie check_week_forecast.draw."""
        place = {v: k for k, v in enumerate(self.labels)}
        starts = np.array([number.get(v.split("|")[0], -1) if v.split("|")[1] in ("start", "resume") else -1 for v in self.labels] + [-1])
        line, suffix = np.repeat(np.arange(len(test)), M), np.tile(np.arange(M), len(test))
        now, waited = np.repeat(test["jetzt"].to_numpy(), M), np.repeat(test["wartet_tage"].to_numpy(), M) * DAY
        code, at, found = np.repeat(test["letztes"].map(place).to_numpy(), M), now - waited, []
        for _ in range(STEPS):
            follow, gap = self.step(code, at, waited, rng)
            at = at + np.where(follow < self.end, gap, 0)
            keep = (follow < self.end) & (at < now + SPAN)
            line, suffix, now, at, code = line[keep], suffix[keep], now[keep], at[keep], follow[keep]
            waited = np.zeros(len(code))
            if not len(code):
                break
            s = starts[code]
            found.append(pd.DataFrame({"zeile": line, "suffix": suffix, "schritt": s, "start": at})[s >= 0])
        return {"starts": pd.concat(found, ignore_index=True), "suffixe": np.full(len(test), M)}


def evaluate(drawn, test, sessions, unseen, activities):
    """Kennzahlen je Schritt und Modell (drawn: Name -> Ziehungen über 28 Tage) und Treffer je Beginn bzw. Fallwoche für gepaarte Vergleiche."""
    number, drawn = {a: k for k, a in enumerate(activities)}, dict(drawn)
    now = test["jetzt"].to_numpy()
    s = sessions[~sessions["case"].isin(unseen)]
    closed = np.bincount(clock(s["start"]), minlength=168) / len(s) < CLOSED
    hit, first = week.actual_shifts(test, sessions, activities)
    nows = {n: i for i, n in enumerate(sorted(set(now)))}
    place = np.array([nows[n] for n in now])
    inside = test[["fall", "jetzt"]].reset_index(names="zeile").merge(sessions[["case", "activity", "start"]], left_on="fall", right_on="case")
    inside = inside[(inside["start"] >= inside["jetzt"]) & (inside["start"] < inside["jetzt"] + 7 * DAY)]

    def amounts(line, step, t, weight=1.0):
        grid = np.zeros((len(nows), len(activities), week.SHIFTS))
        np.add.at(grid, (place[line], step, week.shifts(t, now[line])), weight)
        return grid
    real = amounts(inside["zeile"].to_numpy(), inside["activity"].map(number).to_numpy(), inside["start"])
    print(f"tatsächliche Starts in geschlossenen Stunden {closed[clock(inside['start'])].mean():.4f}")
    nearest = first_starts(test, sessions)
    grids, chance, best, rows = {}, {}, {}, []
    for name, d in drawn.items():
        size, v = np.maximum(d["suffixe"], 1), d["starts"]
        days = (v["start"].to_numpy() - now[v["zeile"]]) / DAY
        w = {"starts": v[days < 7], "suffixe": d["suffixe"]}
        grids[name] = amounts(w["starts"]["zeile"].to_numpy(), w["starts"]["schritt"].to_numpy(), w["starts"]["start"], 1 / size[w["starts"]["zeile"]])
        _, by_first = week.forecast_shifts(test, w, activities)
        chance[name], best[name] = by_first.sum(2), np.where(by_first.max(2) > 0, by_first.argmax(2), -9)
        f = v.assign(tage=days).groupby(["zeile", "schritt", "suffix"], as_index=False)["tage"].min()
        f["activity"] = np.array(activities)[f["schritt"]]
        g = f.groupby(["zeile", "activity"])["tage"].agg(["median", "size"]).rename(columns={"median": name, "size": f"{name}_n"}).reset_index()
        nearest = nearest.merge(g, on=["zeile", "activity"], how="left")
        drawn[name] = closed[clock(v["start"])].mean()
    nearest = nearest[np.all([nearest[f"{n}_n"] >= 10 for n in drawn], axis=0)]
    for a in ["alle W_-Schritte", "W_Call after offers", "W_Validate application", "W_Call incomplete files", "W_Complete application"]:
        k = [number[a]] if a in number else list(range(len(activities)))
        comes = first[:, k] >= 0
        y, part = real[:, k].sum(1), nearest if a not in number else nearest[nearest["activity"] == a]
        for name in drawn:
            p, b = grids[name][:, k].sum(1), best[name][:, k]
            right = np.take_along_axis(hit[:, k], np.maximum(b, 0)[..., None], 2)[..., 0] & (b >= 0)
            rows.append({"schritt": a, "modell": name, "geschlossen": drawn[name], "je_woche": p.sum() / len(nows), "ist_je_woche": y.sum() / len(nows),
                         "abweichung_woche": np.abs(p.sum(1) - y.sum(1)).sum() / y.sum(), "abweichung_schicht": np.abs(p - y).sum() / y.sum(),
                         "auc_kommt": week.auc(comes.ravel(), chance[name][:, k].ravel()), "richtiger_tag": ((b // 6 == first[:, k] // 6) & (b >= 0))[comes].mean(), "richtige_schicht": right[comes].mean(),
                         "fehler_tage": (part[name] - part["tage"]).abs().mean(), "beginne": len(part)})
    table = pd.DataFrame(rows)
    comes = first >= 0
    hits = {name: np.take_along_axis(hit, np.maximum(best[name], 0)[..., None], 2)[..., 0][comes] & (best[name][comes] >= 0) for name in drawn}
    return table, {"fall_schicht": np.repeat(test["fall"].to_numpy()[:, None], len(activities), 1)[comes], "schicht": hits, "beginne": nearest.assign(fall=test["fall"].to_numpy()[nearest["zeile"]])}


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--out", type=Path, required=True)
    out = parser.parse_args().out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    log, unseen, sessions, activities, weeks = week.load_weeks()
    train, test = (weeks[weeks["fall"].isin(unseen) == side].reset_index(drop=True) for side in (False, True))
    print(f"{len(test):,} Fallwochen; start/resume im Log {(log['concept:name'].str.startswith('W_') & log['lifecycle:transition'].isin(['start', 'resume'])).sum():,}, als Starts gezählt {len(sessions):,}")
    psp = pd.read_pickle(out.parent / "monat/ziehungen.pkl")
    if len(psp["suffixe"]) != len(test) or psp["activities"] != activities:
        raise ValueError("Ziehungen und Fallwochen passen nicht zusammen")
    psp["starts"] = psp["starts"][psp["starts"]["start"] - test["jetzt"].to_numpy()[psp["starts"]["zeile"]] < SPAN]
    number, drawn = {a: k for k, a in enumerate(activities)}, {"PSP": psp}
    for with_clock in (False, True):
        for normal in (True, False):
            name = f"{'mit' if with_clock else 'ohne'} Uhrzeit, {'normal' if normal else 'echt'}"
            walker = Walker(log[~log[CASE].isin(unseen)], with_clock, normal)
            drawn[name] = walker.draw(test, number, np.random.default_rng(0))
            print(name, f"{len(drawn[name]['starts']):,} Starts; Einteilung benutzt", (walker.used / walker.used.sum()).round(3), flush=True)

    table, _ = evaluate(drawn, test, sessions, unseen, activities)
    table.to_csv(out / "vergleich.csv", index=False)
    with pd.option_context("display.width", 230, "display.max_columns", 40, "display.max_rows", 200):
        print(table.round(3).to_string(index=False))


if __name__ == "__main__":
    main()
