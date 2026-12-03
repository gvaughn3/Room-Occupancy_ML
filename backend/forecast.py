"""
PART 2b -- Forecast how busy each building will be.

The WiFi logs have no head counts, so we can't train a model to say
"there are 40 people here" and check it. What we CAN check is the future:
train on past weeks, predict devices for hours the model hasn't seen, and
compare against what the logs actually recorded. That gives real, honest
error numbers without any hand-labelled data.

Two horizons:
  * 1 hour ahead   -- "how busy will the library be in an hour?"
  * 24 hours ahead -- "how busy will it be at this time tomorrow?"
                      (what the website's day/hour view needs)

Every model is compared against simple rules a person might use instead:
  * Last known value   (persistence)
  * Same hour last week
  * Historical average for that weekday + hour
If the model can't beat those, it isn't worth using -- so we check.
"""
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.metrics import mean_absolute_error

from . import config, plotting
from .plotting import GOLD, GRAY, GREEN, INK


def make_features(hourly: pd.DataFrame, horizon: int, test_start) -> pd.DataFrame:
    """
    Long table: one row per (building, hour) with features that use only
    information available `horizon` hours before that hour.
    """
    long = hourly.stack().rename("devices").reset_index()
    long.columns = ["time", "building", "devices"]
    long = long.sort_values(["building", "time"]).reset_index(drop=True)

    long["hour"] = long["time"].dt.hour
    long["weekday"] = long["time"].dt.dayofweek
    long["is_weekend"] = (long["weekday"] >= 5).astype(int)
    long["hour_of_week"] = long["weekday"] * 24 + long["hour"]

    g = long.groupby("building")["devices"]
    h = horizon
    long["last_known"] = g.shift(h)                      # most recent value we'd have
    long["last_known_minus1"] = g.shift(h + 1)
    long["last_known_minus2"] = g.shift(h + 2)
    long["same_hour_prev_day"] = g.shift(24 * int(np.ceil(h / 24)))
    long["same_hour_last_week"] = g.shift(168)
    long["avg_last_24h"] = g.transform(lambda s: s.shift(h).rolling(24).mean())

    # Each building's typical level at this weekday+hour, learned from the
    # TRAINING period only (so the test week can't leak into it).
    train = long[long["time"] < test_start]
    profile = train.groupby(["building", "hour_of_week"])["devices"].mean().rename("typical_for_this_hour")
    long = long.join(profile, on=["building", "hour_of_week"])

    long["building_code"] = long["building"].astype("category").cat.codes
    return long.dropna().reset_index(drop=True)


FEATURES = ["hour", "weekday", "is_weekend", "last_known", "last_known_minus1", "last_known_minus2",
            "same_hour_prev_day", "same_hour_last_week", "avg_last_24h",
            "typical_for_this_hour", "building_code"]


def _metrics(actual, pred, hours):
    daytime = (hours >= config.FIRST_HOUR) & (hours <= config.LAST_HOUR)
    a, p = actual[daytime], pred[daytime]
    # Percentage error as total error / total actual (WAPE). Per-hour percentages
    # (like sMAPE) blow up on near-empty hours: predicting 0.3 when 0 happened
    # counts as a 200% miss.
    wape = np.abs(a - p).sum() / max(np.abs(a).sum(), 1e-9)
    return {
        "mae_devices": mean_absolute_error(actual, pred),
        "mae_daytime_devices": mean_absolute_error(a, p),
        "pct_error_daytime": wape,
    }


def run_horizon(hourly: pd.DataFrame, horizon: int) -> dict:
    test_start = hourly.index.max().floor("D") - pd.Timedelta(days=config.TEST_DAYS - 1)
    data = make_features(hourly, horizon, test_start)
    train = data[data["time"] < test_start]
    test = data[data["time"] >= test_start].copy()
    if len(train) == 0 or len(test) == 0:
        raise ValueError("Not enough WiFi history: need at least ~2 weeks of data.")

    model = HistGradientBoostingRegressor(
        loss="poisson", max_iter=400, learning_rate=0.05,
        categorical_features=[FEATURES.index("building_code")],
        random_state=config.RANDOM_STATE)
    model.fit(train[FEATURES], train["devices"])
    test["model"] = model.predict(test[FEATURES])

    persistence_name = "Last hour's value" if horizon == 1 else (
        "Same hour yesterday" if horizon == 24 else f"Value {horizon}h earlier")
    methods = {
        "Our model": "model",
        persistence_name: "last_known",
        "Same hour last week": "same_hour_last_week",
        "Historical average": "typical_for_this_hour",
    }
    scores = {name: _metrics(test["devices"].to_numpy(), test[col].to_numpy(), test["hour"].to_numpy())
              for name, col in methods.items()}
    table = pd.DataFrame(scores).T
    print(f"\n  {horizon}-hour-ahead forecast, tested on the last {config.TEST_DAYS} days "
          f"({len(train):,} training rows, {len(test):,} test rows):")
    print(table.round(3).to_string())
    return {"horizon": horizon, "table": table, "test": test, "methods": methods,
            "test_start": test_start}


# ---------------------------------------------------------------------------
# Figures
# ---------------------------------------------------------------------------
def plot_forecast_week(result, building, label):
    test = result["test"]
    t = test[test["building"] == building].set_index("time").sort_index()
    to_people = 1 / config.DEVICES_PER_PERSON
    fig, ax = plt.subplots(figsize=(12, 5))
    ax.plot(t.index, t["devices"] * to_people, color="#323f4b", lw=2.2, label="Actual (from WiFi logs)")
    ax.plot(t.index, t["model"] * to_people, color=GREEN, lw=2, label="Our model's forecast")
    ax.plot(t.index, t["same_hour_last_week"] * to_people, color=GOLD, lw=1.6, ls="--",
            label="Simple rule: same hour last week")
    ax.set_ylabel("Estimated people in building")
    ax.set_title(f"{label}: {result['horizon']}-hour-ahead forecast vs. what actually happened")
    ax.legend(loc="upper left", ncols=3, fontsize=10.5)
    ax.set_ylim(bottom=0)
    ax.xaxis.set_major_formatter(plt.matplotlib.dates.DateFormatter("%a\n%b %d"))
    ax.grid(axis="x", visible=False)
    return plotting.save(fig, f"6_wifi_forecast_vs_actual_{result['horizon']}h.png")


def plot_error_comparison(results):
    fig, axes = plt.subplots(1, len(results), figsize=(6.2 * len(results), 4.4), sharex=True)
    axes = np.atleast_1d(axes)
    for ax, res in zip(axes, results):
        mae = res["table"]["mae_daytime_devices"] / config.DEVICES_PER_PERSON
        mae = mae.sort_values(ascending=False)
        colors = [GREEN if name == "Our model" else GRAY for name in mae.index]
        bars = ax.barh(mae.index, mae.values, color=colors, height=0.6)
        plotting.bar_labels(ax, bars, fmt="{:.1f}", horizontal=True)
        ax.set_title(f"{res['horizon']} hour{'s' if res['horizon'] > 1 else ''} ahead")
        ax.set_xlabel("Avg. error, people per building-hour\n(8am-10pm, lower is better)")
        ax.grid(axis="y", visible=False)
        ax.set_xlim(0, mae.max() * 1.2)
    fig.suptitle("Forecast error on the held-out week", x=0.02, ha="left",
                 fontsize=15, fontweight="bold", color=INK)
    fig.tight_layout()
    return plotting.save(fig, "7_wifi_forecast_error.png")
