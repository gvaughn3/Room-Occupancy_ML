"""
PART 2c -- Guess what kind of building each one is from its WiFi pattern.

The WiFi data only gives building numbers (Bldg3, Bldg44, ...), not names.
But each kind of building has a recognisable weekly rhythm:
  * dining halls spike at lunch and dinner
  * libraries / study spaces stay busy into the evening and on weekends
  * classroom / office buildings are busy 9-5 on weekdays only
  * residence halls stay busy overnight

This step is unsupervised ML: k-means clustering groups buildings whose
average week looks alike, then simple rules name each group. It uses the
hourly table already built, so it adds only a few seconds.

Names are educated guesses ("likely dining"), not facts -- say so on the poster.
"""
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from sklearn.cluster import KMeans
from sklearn.metrics import silhouette_score

from . import config, plotting
from .plotting import GRAY, GREEN

DAY_NAMES = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]


def weekly_profiles(hourly: pd.DataFrame) -> pd.DataFrame:
    """Each building's average week: rows = buildings, 168 columns (Mon 0h .. Sun 23h),
    scaled to its own peak so we compare SHAPE, not size."""
    how = hourly.index.dayofweek * 24 + hourly.index.hour
    profile = hourly.groupby(how).mean().T            # buildings x 168
    profile = profile.reindex(columns=range(168), fill_value=0)
    return profile.div(profile.max(axis=1).clip(lower=1e-9), axis=0)


def describe(p: np.ndarray) -> dict:
    """Pattern measurements from one 168-hour profile (scaled 0-1)."""
    week = p.reshape(7, 24)
    weekday, weekend = week[:5].mean(axis=0), week[5:].mean(axis=0)
    work = weekday[9:17].mean() + 1e-9
    return {
        "night_ratio": weekday[0:6].mean() / work,                    # 12-6am vs 9-5
        "evening_ratio": weekday[19:23].mean() / work,                # 7-11pm vs 9-5
        "weekend_ratio": weekend[9:21].mean() / (weekday[9:21].mean() + 1e-9),
        "meal_ratio": weekday[[12, 18]].mean() / (weekday[[10, 15, 21]].mean() + 1e-9),
    }


def name_group(m: dict) -> str:
    if m["night_ratio"] > 0.5:
        return "Busy overnight (likely residence halls)"
    if m["meal_ratio"] > 1.8:
        return "Lunch & dinner spikes (likely dining)"
    if m["evening_ratio"] > 0.6 and m["weekend_ratio"] > 0.5:
        return "Open late & weekends (likely library / study spaces)"
    if m["weekend_ratio"] < 0.35 and m["evening_ratio"] < 0.4:
        return "Weekdays 9-5 (likely classrooms / offices)"
    return "Mixed use"


def run(hourly_all: pd.DataFrame) -> dict:
    print("\n  Grouping buildings by weekly pattern ...")
    # Skip near-empty buildings: their patterns are mostly noise.
    day = hourly_all[(hourly_all.index.hour >= config.FIRST_HOUR) & (hourly_all.index.hour <= config.LAST_HOUR)]
    activity = day.mean().sort_values(ascending=False)
    keep = activity[activity >= config.MIN_DEVICES_FOR_TYPES].index[:config.MAX_BUILDINGS_FOR_TYPES]
    if len(keep) < 4:
        print("  (not enough active buildings to group -- skipped)")
        return {}
    profiles = weekly_profiles(hourly_all[keep])

    # Try 3-6 groups and keep the number that separates them best.
    best = None
    for k in range(3, min(6, len(keep) - 1) + 1):
        km = KMeans(n_clusters=k, n_init=20, random_state=config.RANDOM_STATE).fit(profiles)
        s = silhouette_score(profiles, km.labels_)
        if best is None or s > best[0]:
            best = (s, k, km)
    silhouette, k, km = best

    groups = []
    for g in range(k):
        members = profiles.index[km.labels_ == g]
        center = profiles.loc[members].mean().to_numpy()
        metrics = describe(center)
        groups.append({"id": g, "label": name_group(metrics), "members": list(members),
                       "center": center, **metrics})

    # Same name twice? Number them so the chart stays readable.
    labels = [grp["label"] for grp in groups]
    for grp in groups:
        if labels.count(grp["label"]) > 1:
            grp["label"] += f" #{grp['id'] + 1}"
    groups.sort(key=lambda grp: -len(grp["members"]))

    rows = []
    for grp in groups:
        busiest = max(grp["members"], key=lambda b: activity[b])
        grp["busiest"] = busiest
        print(f"    {grp['label']}: {len(grp['members'])} buildings "
              f"(busiest: Bldg{busiest}) -> {', '.join('Bldg' + b for b in grp['members'][:12])}"
              f"{' ...' if len(grp['members']) > 12 else ''}")
        for b in grp["members"]:
            rows.append({"building": b, "group": grp["label"],
                         "avg_daytime_devices": round(float(activity[b]), 1)})
    pd.DataFrame(rows).to_csv(config.OUTPUT_DIR / "building_types.csv", index=False)
    print(f"  {k} groups (silhouette {silhouette:.2f}); full list in {config.OUTPUT_DIR.name}/building_types.csv")

    _plot(groups, profiles)
    return {
        "n_groups": k,
        "silhouette": float(silhouette),
        "n_buildings": len(keep),
        "groups": [{"label": g["label"], "n": len(g["members"]), "busiest": g["busiest"],
                    "members": g["members"]} for g in groups],
    }


def find(types: dict, keyword: str):
    """Busiest building in the first group whose name contains `keyword`, or None."""
    for g in types.get("groups", []):
        if keyword.lower() in g["label"].lower():
            return g["busiest"]
    return None


def _plot(groups, profiles):
    n = len(groups)
    fig, axes = plt.subplots(n, 1, figsize=(11, 2.3 * n + 0.6), sharex=True)
    axes = np.atleast_1d(axes)
    x = np.arange(168)
    for ax, grp in zip(axes, groups):
        for b in grp["members"]:
            ax.plot(x, profiles.loc[b].to_numpy(), color=GRAY, lw=0.8, alpha=0.35)
        ax.plot(x, grp["center"], color=GREEN, lw=2.4)
        ax.set_title(f"{grp['label']}: {len(grp['members'])} buildings", fontsize=12.5)
        ax.set_ylim(0, 1.05)
        ax.set_yticks([0, 0.5, 1], ["0", "50%", "peak"])
        for d in range(1, 7):
            ax.axvline(d * 24, color=plotting.GRID, lw=1, zorder=0)
        ax.grid(axis="x", visible=False)
    axes[-1].set_xticks([d * 24 + 12 for d in range(7)], DAY_NAMES)
    axes[-1].set_xlim(0, 167)
    fig.supylabel("Devices, % of building's peak", color=plotting.MUTED, fontsize=12)
    fig.suptitle("Buildings grouped by their weekly WiFi pattern (green = group average)",
                 x=0.02, ha="left", fontsize=15, fontweight="bold", color=plotting.INK)
    fig.tight_layout()
    plotting.save(fig, "8_building_types.png")
