"""
PART 2a -- Turn raw WiFi logs into an hourly "devices per building" table.

Builds on Ethan + Matteo's wifi_parser.py, AP_mapping.py and
filter_devices.py. Changes from those files:
  * Loads every monthly CSV, not just one, and doesn't run on import.
  * The always-on filter is judged per DAY. The original counted windows
    over the whole file: in a 31-day month there are 4,464 ten-minute
    windows, so a cutoff of 100 also removed ordinary students who were
    around a lot during the month. Now a device counts as infrastructure
    only if it is present for 17+ hours a day on most days it appears.
"""
from pathlib import Path

import pandas as pd

from . import config


def load_wifi(paths) -> pd.DataFrame:
    paths = sorted(Path(p) for p in paths)
    if not paths:
        raise FileNotFoundError(
            f"No WiFi CSVs found. Put files like 2014_01.csv in {config.DATA_DIR}")
    frames = []
    for path in paths:
        print(f"  reading {path.name} ...")
        frames.append(pd.read_csv(path, usecols=["timestamp", "client", "AP"],
                                  dtype={"client": "string", "AP": "string"}))
    df = pd.concat(frames, ignore_index=True)
    df["timestamp"] = pd.to_datetime(df["timestamp"])
    parts = df["AP"].str.extract(r"Bldg(?P<building>\w+?)AP(?P<ap_number>\d+)")
    df["building"] = parts["building"].astype("category")
    df = df.dropna(subset=["building"])
    df["client"] = df["client"].astype("category")
    return df.sort_values("timestamp").reset_index(drop=True)


def flag_infrastructure(df: pd.DataFrame) -> tuple[set, pd.DataFrame]:
    """
    Returns (flagged client ids, per-client stats table).
    A real person comes and goes; a printer or desktop is there all day.
    """
    seen = pd.DataFrame({
        "client": df["client"],
        "window": df["timestamp"].dt.floor(config.WINDOW),
    }).drop_duplicates()
    seen["date"] = seen["window"].dt.normalize()

    windows_per_day = seen.groupby(["client", "date"], observed=True).size()
    always_on_day = (windows_per_day / config.WINDOWS_PER_DAY) > config.ALWAYS_ON_FRACTION

    stats = always_on_day.groupby(level="client", observed=True).agg(
        days_seen="size", always_on_days="sum")
    stats["always_on_share"] = stats["always_on_days"] / stats["days_seen"]
    flagged = set(stats.index[stats["always_on_share"] >= config.ALWAYS_ON_DAY_SHARE])
    return flagged, stats


def hourly_device_counts(df: pd.DataFrame, buildings=None) -> pd.DataFrame:
    """
    Distinct devices seen per building per hour. Rows = every hour in the
    data range (hours with no activity are 0), columns = building numbers.
    """
    if buildings is not None:
        df = df[df["building"].isin(buildings)]
    counts = (
        df.assign(hour=df["timestamp"].dt.floor("h"))
        .groupby(["hour", "building"], observed=True)["client"].nunique()
        .unstack(fill_value=0)
    )
    full_range = pd.date_range(counts.index.min().floor("D"),
                               counts.index.max().floor("D") + pd.Timedelta(hours=23), freq="h")
    return counts.reindex(full_range, fill_value=0).rename_axis("hour")


def busiest_buildings(hourly: pd.DataFrame, n: int) -> list:
    """Rank buildings by average devices per daytime hour (8am-10pm)."""
    day = hourly[(hourly.index.hour >= config.FIRST_HOUR) & (hourly.index.hour <= config.LAST_HOUR)]
    return day.mean().sort_values(ascending=False).head(n).index.astype(str).tolist()


def prepare(paths) -> dict:
    df = load_wifi(paths)
    print(f"  {len(df):,} connection events, {df['client'].nunique():,} devices, "
          f"{df['building'].nunique()} buildings, "
          f"{df['timestamp'].min():%Y-%m-%d} to {df['timestamp'].max():%Y-%m-%d}")

    flagged, stats = flag_infrastructure(df)
    is_infra = df["client"].isin(flagged)
    print(f"  flagged {len(flagged):,} always-on devices "
          f"({len(flagged) / df['client'].nunique():.1%} of devices, "
          f"{is_infra.mean():.1%} of connection events)")

    hourly_raw = hourly_device_counts(df)
    hourly = hourly_device_counts(df[~is_infra])
    hourly.columns = hourly.columns.astype(str)
    hourly_raw.columns = hourly_raw.columns.astype(str)

    return {
        "hourly": hourly,              # filtered: devices per building per hour
        "hourly_raw": hourly_raw,      # same, before removing infrastructure
        "n_events": len(df),
        "n_devices": int(df["client"].nunique()),
        "n_buildings": int(df["building"].nunique()),
        "n_flagged": len(flagged),
        "flagged_event_share": float(is_infra.mean()),
        "date_range": (df["timestamp"].min(), df["timestamp"].max()),
    }
