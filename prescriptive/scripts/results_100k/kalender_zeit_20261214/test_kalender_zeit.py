"""
Prüft estimators/kalender_zeit.py ohne Log: Ortszeit gegen pandas, Ziele gegen pandas, Ziehen gegen die Ziele, Startverteilung, Verlust lernt ein bekanntes Muster.
Aufruf aus process-simulation-engine: CUDA_VISIBLE_DEVICES="" .venv/bin/python -W ignore ../prescriptive/scripts/results_100k/kalender_zeit_20261214/test_kalender_zeit.py
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import torch

ROOT = Path(__file__).resolve().parents[4]
sys.path[:0] = [str(ROOT), str(ROOT / "probabilistic_suffix_prediction_U-ED-LSTM/src")]
from loss.losses import Loss
from prescriptive.estimators.kalender_zeit import CalendarHead, calendar_setup, offset_table

ZONE = "Europe/Amsterdam"
torch.manual_seed(0)
rng = np.random.default_rng(0)
failed = 0


def check(name, good, detail=""):
    global failed
    failed += not good
    print(("ok     " if good else "FEHLER ") + name, detail)


def stamp(seconds):
    return pd.DatetimeIndex(pd.to_datetime(np.asarray(seconds), unit="s", utc=True)).tz_convert(ZONE).tz_localize(None)


head = CalendarHead(8, 5, 31, (0.0, 1.0), (0.0, 1.0), offset_table(ZONE)).eval()
begin = pd.Timestamp("2016-01-01", tz="UTC").timestamp()
utc = torch.tensor(begin + rng.random(200_000) * 400 * 86400, dtype=torch.float64)
day, second = head.local(utc)
real = stamp(utc.numpy())
check("Ortszeit", bool(np.abs((real - pd.Timestamp("1970-01-01")).total_seconds() - (day * 86400 + second).numpy()).max() < 1e-3))
clock = head.features(utc)
check("Uhr-Merkmale", bool((clock[:, :7].argmax(1).numpy() == real.weekday).all() and (clock[:, 7:31].argmax(1).numpy() == real.hour).all() and np.abs(clock[:, 31].numpy() * 60 - real.minute).max() < 1.01))

# Ziele gegen pandas
gap = torch.tensor(np.where(rng.random(len(utc)) < 0.3, rng.random(len(utc)) * 7200, rng.random(len(utc)) * 35 * 86400))
cls, position, days, hour = head.targets(utc, utc + gap, gap)
after = stamp((utc + gap).numpy())
true_days = (after.normalize() - real.normalize()).days.to_numpy()
long = (gap >= 3600).numpy()
check("Ziel: Tag", bool((np.minimum(true_days, 31)[long] == cls.numpy()[long] - 2).all()))
check("Ziel: Stunde", bool((after.hour.to_numpy()[long] == hour.numpy()[long]).mean() > 0.9999), f"{(after.hour.to_numpy()[long] == hour.numpy()[long]).mean():.6f}")
check("Ziel: kurz", bool((cls.numpy()[~long] == (gap.numpy()[~long] > 60)).all()))

# Ziehen: jede Ziehung hat unter targets() genau eine mögliche Klasse und Stunde, nie unter 0, Tagesanteile wie die Softmax
with torch.no_grad():
    head.day_out.bias[:34] = torch.tensor(np.r_[1.0, 0.5, rng.normal(0, 1, 32)], dtype=torch.float32)
    head.day_out.bias[68:] = torch.tensor([0, 0, 0, 0, 0, -3.0, -9.0])
    head.hour_out.bias[:24] = torch.tensor(np.where(np.isin(np.arange(24), range(9, 17)), 2.0, -6.0), dtype=torch.float32)
h, events = torch.zeros(len(utc), 8), torch.zeros(len(utc), dtype=torch.long)
drawn = head.draw(h, events, utc, noise=False)
cls, _, days, hour = head.targets(utc, utc + drawn, drawn)
logits, _, _, _, shared = head.day_outputs(h, events, utc, clock)
expected = torch.softmax(logits, -1).mean(0).detach().numpy()
got = np.bincount(cls.numpy(), minlength=34) / len(cls)
check("Ziehen: Klassen", bool(np.abs(got - expected).max() < 0.004), f"größte Abweichung {np.abs(got - expected).max():.4f}")
landed = stamp((utc + drawn).numpy())
late = (drawn >= 3600).numpy() & (days.numpy() > 0)
check("Ziehen: Stunde 9 bis 17 Uhr", bool((landed.hour[late].isin(range(9, 17))).mean() > 0.99), f"{landed.hour[late].isin(range(9, 17)).mean():.4f}")
check("Ziehen: Sonntag selten", bool((landed.weekday[late] == 6).mean() < 0.001), f"{(landed.weekday[late] == 6).mean():.5f}")
check("Ziehen: mindestens 0, endlich", bool((drawn >= 0).all() and torch.isfinite(drawn).all()))
same = late & (days.numpy() == 0)
check("Ziehen: später am selben Tag mindestens eine Stunde", bool((drawn[cls == 2] >= 3599.9).all()))
dst = torch.full((4000,), pd.Timestamp("2016-03-26 15:30", tz=ZONE).timestamp(), dtype=torch.float64)
wake = head.draw(torch.zeros(4000, 8), torch.zeros(4000, dtype=torch.long), dst, noise=False)
w = stamp((dst + wake).numpy())[(wake > 43200).numpy()]
check("Ziehen über die Zeitumstellung", bool(w.hour.isin(range(9, 17)).mean() > 0.98), f"{w.hour.isin(range(9, 17)).mean():.4f}")

# Lernen: Event 0 sofort, Event 1 am nächsten Werktag um 9 oder 14 Uhr; Anfang bei den Häufigkeiten
n = 60_000
now = torch.tensor(begin + rng.random(n) * 360 * 86400, dtype=torch.float64)
event = torch.tensor(rng.integers(0, 2, n))
start = stamp(now.numpy())
step = np.where(start.weekday >= 4, 7 - start.weekday, 1)
goal = start.normalize() + pd.to_timedelta(step, unit="D") + pd.to_timedelta(np.where(rng.random(n) < 0.5, 9.5, 14.5), unit="h")
goal = torch.tensor((goal.tz_localize(ZONE).tz_convert("UTC") - pd.Timestamp("1970-01-01", tz="UTC")).total_seconds().to_numpy(), dtype=torch.float64)
gap = torch.where(event == 0, torch.tensor(5.0, dtype=torch.float64), goal - now)
following = now + gap
setup = calendar_setup(gap.numpy(), stamp(following.numpy()).hour.to_numpy(), (stamp(following.numpy()).normalize() - start.normalize()).days.to_numpy(), 31)
head = CalendarHead(8, 5, 31, (0.0, 1.0), (0.0, 1.0), offset_table(ZONE), log_freq=setup[0], hour_log_freq=setup[1])
loss_obj, optimizer, first = Loss(), torch.optim.AdamW(head.parameters(), lr=3e-3), None
for i in range(700):
    pick = torch.randint(0, n, (512,))
    part = [x[pick].reshape(16, 32, *x.shape[1:]) for x in (torch.zeros(n, 8), event, now, following, gap, head.features(now))]
    loss, stats = head.loss(*part, torch.ones(16, 32), loss_obj)
    first = first or float(loss)
    optimizer.zero_grad(); loss.backward(); optimizer.step()
check("Lernen: Verlust fällt", float(loss) < 0.6 * first, f"{first:.3f} → {float(loss):.3f}; {', '.join(f'{k} {v:.2f}' for k, v in stats.items())}")
with torch.no_grad():
    out = head.draw(torch.zeros(n, 8), event, now, noise=True)
land = stamp((now + out).numpy())
one = (event == 1).numpy()
right = (land.normalize() == (stamp(following.numpy()).normalize()))[one].mean()
check("Lernen: gezogener Tag richtig", right > 0.95, f"{right:.3f}")
check("Lernen: gezogene Stunde 9 oder 14", land.hour[one].isin([9, 14]).mean() > 0.95, f"{land.hour[one].isin([9, 14]).mean():.3f}")
check("Lernen: sofort bleibt sofort", float((out[event == 0] < 60).double().mean()) > 0.99)
print("alles ok" if not failed else f"{failed} Fehler")
sys.exit(failed > 0)
