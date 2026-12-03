"""
Make SIMULATED WiFi access-point logs to test the pipeline on data that is
less predictable than a weekly class schedule.

    python tools/make_synthetic_wifi.py            # writes data_synthetic/2014_01.csv ... 2014_04.csv

Same format as the real logs (timestamp, client, AP), so main.py runs on it
unchanged. THIS IS NOT REAL DATA. Results from it show whether the pipeline
CAN learn messy patterns; they are not findings about any real campus.
Label any chart made from it "simulated".

What makes it hard for "same hour last week":
  * Busy / slow STRETCHES of days (day-to-day momentum, not weekly repeats)
  * Rainy spells lasting a few days -> more people eat inside the dining halls
  * Surprise dining events (themed dinners, free food) on random days
  * A semester calendar: slow start, midterms, spring break, end-of-term crunch
  * Regular weekly habits too (Tue/Thu late lunch rush, Wednesday wing night),
    because real places have both.
"""
import argparse
from pathlib import Path

import numpy as np
import pandas as pd

rng = np.random.default_rng(7)

# building number -> (kind, size)
BUILDINGS = {
    "12": ("dining", 1.0),     # main dining hall
    "27": ("dining", 0.55),    # smaller cafe-style dining
    "3":  ("library", 1.0),
    "44": ("classroom", 1.0), "45": ("classroom", 0.8),
    "48": ("classroom", 0.6), "51": ("classroom", 0.5),
    "60": ("dorm", 1.0), "61": ("dorm", 0.8),
}
N_STUDENTS = 5000
SEMESTER_START = pd.Timestamp("2014-01-13")
SPRING_BREAK = (pd.Timestamp("2014-03-10"), pd.Timestamp("2014-03-16"))
MIDTERMS = (pd.Timestamp("2014-03-03"), pd.Timestamp("2014-03-07"))
FINALS_CRUNCH = (pd.Timestamp("2014-04-21"), pd.Timestamp("2014-04-30"))


def hourly_shape(kind, weekday, hour):
    """Typical arrivals per hour (before day-level effects)."""
    wk = weekday < 5
    if kind == "dining":
        if wk:
            lunch_center = 12.6 if weekday in (1, 3) else (11.8 if weekday == 4 else 12.1)
            lunch_size = 1.25 if weekday in (1, 3) else (0.8 if weekday == 4 else 1.0)
            dinner_size = 1.35 if weekday == 2 else 1.0           # Wednesday wing night
            breakfast = 0.35 * np.exp(-((hour - 8) ** 2) / 1.0)
        else:
            lunch_center, lunch_size, dinner_size = 12.8, 0.9, 0.85  # weekend brunch, later
            breakfast = 0.08 * np.exp(-((hour - 9.5) ** 2) / 1.0)
        lunch = lunch_size * np.exp(-((hour - lunch_center) ** 2) / 0.9)
        dinner = dinner_size * np.exp(-((hour - 18.1) ** 2) / 1.1)
        late = 0.15 * np.exp(-((hour - 21.5) ** 2) / 1.0)
        return 60 * (breakfast + lunch + dinner + late)
    if kind == "library":
        level = np.interp(hour, [7, 9, 12, 15, 19, 22, 24], [0, .35, .8, .85, 1, .7, .2])
        return 35 * level * (1 if wk else (0.45 if weekday == 5 else 0.75))
    if kind == "classroom":
        if not wk or hour < 8 or hour > 20:
            return 2.0 if 10 <= hour <= 16 else 0
        level = np.interp(hour, [8, 9, 11, 13, 15, 17, 19, 20], [.4, 1, 1, .9, .85, .45, .25, .05])
        return 60 * level * (0.75 if weekday == 4 else 1)
    if kind == "dorm":   # residents coming home in the evening
        return 22 * np.exp(-((hour - 20) ** 2) / 6.0) + 3
    return 0


def calendar_factor(kind, day):
    if day < SEMESTER_START:                       # winter break: mostly empty
        return 0.12 if kind != "dorm" else 0.2
    if SPRING_BREAK[0] <= day <= SPRING_BREAK[1]:
        return 0.15 if kind != "dorm" else 0.3
    f = 1.0
    week = (day - SEMESTER_START).days // 7
    if week == 0:
        f *= 0.8                                    # first week: people still arriving
    if MIDTERMS[0] <= day <= MIDTERMS[1] or FINALS_CRUNCH[0] <= day <= FINALS_CRUNCH[1]:
        f *= {"library": 1.6, "dining": 1.1, "classroom": 0.85, "dorm": 1.1}[kind]
    return f


def make_days(start, end):
    days = pd.date_range(start, end, freq="D")
    # Day-to-day momentum: busy days cluster together (AR(1) process).
    momentum = np.zeros(len(days))
    for i in range(1, len(days)):
        momentum[i] = 0.75 * momentum[i - 1] + rng.normal(0, 0.12)
    # Rainy spells: once it rains it tends to keep raining.
    rain = np.zeros(len(days), bool)
    for i in range(1, len(days)):
        rain[i] = rng.random() < (0.65 if rain[i - 1] else 0.18)
    # Surprise dining events: ~1 weekday in 10, dinner only.
    event = (rng.random(len(days)) < 0.10) & (days.dayofweek < 5)
    return days, np.exp(momentum), rain, event


def generate(start="2014-01-01", end="2014-04-30"):
    days, momentum, rain, event = make_days(start, end)
    students = np.array([f"{x:012x}" for x in rng.integers(0, 2**48, N_STUDENTS)])
    second_device = np.array([f"{x:012x}" for x in rng.integers(0, 2**48, N_STUDENTS)])
    has_two = rng.random(N_STUDENTS) < 0.47       # ~1.47 devices per person
    infra = [f"{x:012x}" for x in rng.integers(0, 2**48, 30)]

    ts, cl, ap = [], [], []
    for d, day in enumerate(days):
        for b, (kind, size) in BUILDINGS.items():
            weather = 1.0
            if rain[d]:
                weather = {"dining": 1.3, "dorm": 1.1, "library": 1.1, "classroom": 0.95}[kind]
            day_level = size * momentum[d] * weather * calendar_factor(kind, day)
            for hour in range(24):
                lam = hourly_shape(kind, day.dayofweek, hour) * day_level
                if kind == "dining" and event[d] and 17 <= hour <= 20:
                    lam *= 1.9
                lam *= np.exp(rng.normal(0, 0.10))          # hour-to-hour noise
                for _ in range(rng.poisson(max(lam, 0))):
                    s = rng.integers(N_STUDENTS)
                    arrive = day + pd.Timedelta(hours=hour) + pd.Timedelta(minutes=float(rng.uniform(0, 60)))
                    stay = {"dining": rng.uniform(20, 55), "library": rng.uniform(45, 240),
                            "classroom": rng.uniform(50, 80), "dorm": rng.uniform(300, 720)}[kind]
                    gap = 25.0 if kind == "dorm" else 9.0            # minutes between log events
                    offsets = np.arange(0, stay, rng.uniform(0.6, 1.4) * gap)
                    a = f"Bldg{b}AP{rng.integers(1, 25)}"
                    devices = [students[s]] + ([second_device[s]] if has_two[s] else [])
                    for dev in devices:
                        times = arrive + pd.to_timedelta(offsets + rng.uniform(0, 2), unit="m")
                        ts.extend(times)
                        cl.extend([dev] * len(times))
                        ap.extend([a] * len(times))
        # Printers / desktops: on all day, every ~10 minutes.
        for i, dev in enumerate(infra):
            b = list(BUILDINGS)[i % len(BUILDINGS)]
            times = day + pd.to_timedelta(np.arange(0, 1440, 10) + rng.uniform(0, 3), unit="m")
            ts.extend(times)
            cl.extend([dev] * len(times))
            ap.extend([f"Bldg{b}AP{100 + i}"] * len(times))
        if day.day == 1:
            print(f"  simulating {day:%B %Y} ...")

    df = pd.DataFrame({"timestamp": ts, "client": cl, "AP": ap})
    df["timestamp"] = pd.to_datetime(df["timestamp"]).dt.floor("s")
    df = df[df["timestamp"] < pd.Timestamp(end) + pd.Timedelta(days=1)]   # stays past midnight
    return df.sort_values("timestamp").reset_index(drop=True), days, rain, event


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", default=str(Path(__file__).resolve().parent.parent / "data_synthetic"))
    args = parser.parse_args()
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    df, days, rain, event = generate()
    for month, part in df.groupby(df["timestamp"].dt.to_period("M")):
        path = out / f"{month.year}_{month.month:02d}.csv"
        part.to_csv(path, index=False)
        print(f"  wrote {path.name}: {len(part):,} rows")
    # Answer key: what was really going on each day (the model never sees this).
    pd.DataFrame({"date": days.date, "rainy": rain, "dining_event": event}).to_csv(
        out / "answer_key_days.csv", index=False)
    print(f"Done. Files are in {out} -- this is SIMULATED data.")


if __name__ == "__main__":
    main()
