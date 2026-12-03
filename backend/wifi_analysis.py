"""
PART 2 -- WiFi pipeline: clean logs -> hourly counts -> insights -> forecasts
-> predictions file for the website.
"""
import json

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

from . import building_types, config, forecast, plotting, wifi_data
from .plotting import GRAY, GREEN

DAY_NAMES = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]


def run(paths) -> dict:
    print("\n=== PART 2: WiFi pipeline (no head counts -> forecast instead) ===")
    plotting.setup_style()
    prep = wifi_data.prepare(paths)
    hourly_all = prep["hourly"]
    top = wifi_data.busiest_buildings(hourly_all, config.TOP_N_BUILDINGS)
    print(f"  modelling the {len(top)} busiest buildings: {', '.join('Bldg' + b for b in top)}")
    insights = _usage_insights(hourly_all[top], prep)

    types = building_types.run(hourly_all)
    focus, label = _pick_focus(types, top)
    if focus not in top:
        top = top + [focus]          # make sure the chart building gets forecasts too
    hourly = hourly_all[top]
    print(f"  charts will show {label}")

    _plot_filter_effect(prep, focus, label)
    _plot_weekly_heatmap(hourly[focus], label)

    results = [forecast.run_horizon(hourly, h) for h in config.FORECAST_HORIZONS]
    for res in results:
        forecast.plot_forecast_week(res, focus, label)
    forecast.plot_error_comparison(results)
    insights["building_types"] = types
    insights["focus_building"] = label

    for res in results:
        t = res["table"]["mae_daytime_devices"]
        best_rule = t.drop("Our model").idxmin()
        insights[f"forecast_{res['horizon']}h"] = {
            "model_mae_people": float(t["Our model"] / config.DEVICES_PER_PERSON),
            "best_rule": best_rule,
            "best_rule_mae_people": float(t[best_rule] / config.DEVICES_PER_PERSON),
            "improvement_vs_best_rule": float(1 - t["Our model"] / t[best_rule]),
            "model_pct_error_daytime": float(res["table"].loc["Our model", "pct_error_daytime"]),
        }
        res["table"].to_csv(config.OUTPUT_DIR / f"wifi_forecast_results_{res['horizon']}h.csv")

    day_ahead = next((r for r in results if r["horizon"] == 24), results[-1])
    export_for_website(day_ahead, hourly)
    insights["top_buildings"] = top
    return insights


# ---------------------------------------------------------------------------
# Descriptive insights (no model needed)
# ---------------------------------------------------------------------------
def _usage_insights(hourly: pd.DataFrame, prep: dict) -> dict:
    people = hourly / config.DEVICES_PER_PERSON
    total = people.sum(axis=1)
    weekday = total[total.index.dayofweek < 5]
    weekend = total[total.index.dayofweek >= 5]
    by_hour = weekday.groupby(weekday.index.hour).mean()
    per_building_peak = people.groupby(people.index.hour).mean().idxmax()
    daily = total.resample("D").sum()

    return {
        "n_events": prep["n_events"],
        "n_devices": prep["n_devices"],
        "n_buildings": prep["n_buildings"],
        "n_flagged": prep["n_flagged"],
        "flagged_device_share": prep["n_flagged"] / prep["n_devices"],
        "flagged_event_share": prep["flagged_event_share"],
        "date_range": [str(d.date()) for d in prep["date_range"]],
        "weekday_peak_hour": int(by_hour.idxmax()),
        "weekday_peak_people": float(by_hour.max()),
        "weekday_vs_weekend_ratio": float(weekday.mean() / max(weekend.mean(), 1e-9)),
        "peak_hour_by_building": {b: int(h) for b, h in per_building_peak.items()},
        "busiest_day": str(daily.idxmax().date()),
        "quietest_weekday": DAY_NAMES[int(daily.groupby(daily.index.dayofweek).mean().idxmin())],
    }


def _pick_focus(types, top):
    """Which building the charts show -- see FOCUS_BUILDING in config.py."""
    choice = config.FOCUS_BUILDING
    if choice is None:
        return top[0], f"Building {top[0]}"
    choice = str(choice)
    if choice.isdigit():
        return choice, f"Building {choice}"
    found = building_types.find(types, choice)
    if found is None:
        print(f"  no '{choice}' group found -- using the busiest building instead")
        return top[0], f"Building {top[0]}"
    return found, f"Building {found} (likely {choice})"


def _plot_filter_effect(prep, building, label):
    raw = prep["hourly_raw"][building]
    clean = prep["hourly"][building]
    # Show a typical weekday: the one whose total is closest to the weekday median.
    daily = clean.resample("D").sum()
    weekdays = daily[daily.index.dayofweek < 5]
    day = (weekdays - weekdays.median()).abs().idxmin()
    sel = slice(day, day + pd.Timedelta(hours=23))
    fig, ax = plt.subplots(figsize=(10, 4.6))
    hours = raw[sel].index.hour
    ax.plot(hours, raw[sel].values, color=GRAY, lw=2, marker="o", ms=5, label="All devices")
    ax.plot(hours, clean[sel].values, color=GREEN, lw=2.2, marker="o", ms=5,
            label="After removing always-on devices")
    ax.fill_between(hours, clean[sel].values, raw[sel].values, color=GRAY, alpha=0.15)
    ax.set_xticks(range(0, 24, 3), [_fmt_hour(h) for h in range(0, 24, 3)])
    ax.set_ylabel("Distinct devices in that hour")
    ax.set_title(f"{label}, {day:%a %b %d}: device counts before vs. after filtering")
    ax.legend(loc="upper left")
    ax.set_ylim(bottom=0)
    plotting.save(fig, "4_wifi_infrastructure_filter.png")


def _plot_weekly_heatmap(series, label):
    people = series / config.DEVICES_PER_PERSON
    grid = people.groupby([people.index.dayofweek, people.index.hour]).mean().unstack()
    grid = grid.reindex(index=range(7), columns=range(config.FIRST_HOUR, config.LAST_HOUR + 1))
    fig, ax = plt.subplots(figsize=(11, 4.4))
    im = ax.imshow(grid.values, cmap=plotting.GREEN_RAMP, aspect="auto")
    ax.grid(False)
    ax.set_yticks(range(7), DAY_NAMES)
    ax.set_xticks(range(grid.shape[1]), [_fmt_hour(h) for h in grid.columns], fontsize=10)
    cbar = fig.colorbar(im, ax=ax, pad=0.01)
    cbar.set_label("Avg. estimated people", color=plotting.MUTED)
    cbar.outline.set_visible(False)
    ax.set_title(f"{label}: when is it busy? (average over all weeks)")
    plotting.save(fig, "5_wifi_weekly_heatmap.png")


def _fmt_hour(h):
    return "12a" if h == 0 else "12p" if h == 12 else f"{h}a" if h < 12 else f"{h - 12}p"


# ---------------------------------------------------------------------------
# Website export
# ---------------------------------------------------------------------------
def export_for_website(result, hourly: pd.DataFrame):
    """
    Writes outputs/occupancy_predictions.json and front_end/predictions.js.

    Shape matches what script.js's getDayData() returns:
        { "<map building id>": { "<day 0=Mon>": { "<hour 8-22>": percent } } }
    Percent = forecast devices / that building's busiest observed hour
    (99th percentile) * 100, i.e. "how full compared to its usual peak".
    """
    test = result["test"]
    capacity = hourly.quantile(0.99).clip(lower=1)

    wifi_buildings = list(hourly.columns)
    mapping = dict(config.BUILDING_MAP) or dict(zip(wifi_buildings, config.FRONTEND_BUILDING_ORDER))

    out = {}
    for wifi_b, map_id in mapping.items():
        rows = test[(test["building"] == wifi_b)
                    & test["hour"].between(config.FIRST_HOUR, config.LAST_HOUR)]
        if rows.empty:
            continue
        pct = (rows["model"] / capacity[wifi_b] * 100).clip(0, 100).round()
        grid = pct.groupby([rows["weekday"], rows["hour"]]).mean().round().astype(int)
        out[map_id] = {str(d): {str(h): int(v) for (dd, h), v in grid.items() if dd == d}
                       for d in range(7)}
        out[map_id]["_source"] = f"WiFi Bldg{wifi_b}"

    config.OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    (config.OUTPUT_DIR / "occupancy_predictions.json").write_text(json.dumps(out, indent=1))
    if config.FIGURE_NOTE:
        print("  (labelled run: not overwriting front_end/predictions.js)")
        return
    js_path = config.PROJECT_ROOT / "front_end" / "predictions.js"
    js_path.write_text(
        "// Generated by main.py -- day-ahead forecasts from the WiFi model.\n"
        "// Percent of each building's usual peak. Days: 0 = Monday. Hours: 8-22.\n"
        f"window.OCCUPANCY_PREDICTIONS = {json.dumps(out)};\n")
    print(f"  wrote website predictions for {len(out)} buildings -> "
          f"{js_path.relative_to(config.PROJECT_ROOT)} and outputs/occupancy_predictions.json")
