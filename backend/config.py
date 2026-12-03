"""
Settings for the whole backend in one place, so nothing is hard-coded
inside the pipeline files. Change values here, not in the code.
"""
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_ROOT / "data"
OUTPUT_DIR = PROJECT_ROOT / "outputs"
FIGURE_DIR = OUTPUT_DIR / "figures"
# Small note stamped on every chart (main.py --note sets it, e.g. "Simulated data").
FIGURE_NOTE = ""

# ---------------------------------------------------------------------------
# Data files (put the CSVs in the data/ folder)
# ---------------------------------------------------------------------------
SENSOR_CSV = DATA_DIR / "Occupancy_Estimation.csv"
# Every WiFi month you downloaded. More months = better forecasting model.
WIFI_GLOB = "20*.csv"          # matches 2014_01.csv, 2014_02.csv, ...

# ---------------------------------------------------------------------------
# Sensor dataset (has real head counts)
# ---------------------------------------------------------------------------
SENSOR_TARGET = "Room_Occupancy_Count"

# Sensor columns grouped by what they physically measure. Used for the
# "which sensor matters most" chart.
SENSOR_GROUPS = {
    "Light": ["S1_Light", "S2_Light", "S3_Light", "S4_Light"],
    "Sound": ["S1_Sound", "S2_Sound", "S3_Sound", "S4_Sound"],
    "CO2": ["S5_CO2", "S5_CO2_Slope"],
    "Temperature": ["S1_Temp", "S2_Temp", "S3_Temp", "S4_Temp"],
    "Motion (PIR)": ["S6_PIR", "S7_PIR"],
}

# ---------------------------------------------------------------------------
# WiFi dataset (no head counts -- only connection logs)
# ---------------------------------------------------------------------------
WINDOW = "10min"                # time window for "is this device here?"
WINDOWS_PER_DAY = 144           # 24h * 6 ten-minute windows

# A device seen in more than this fraction of a day's 10-min windows is
# "always on" for that day (0.70 * 144 = ~100 windows, about 17 hours).
ALWAYS_ON_FRACTION = 0.70
# ...and it is treated as infrastructure (printer, AP, desktop, sensor) if it
# is always-on on at least this fraction of the days it shows up at all.
ALWAYS_ON_DAY_SHARE = 0.50

# Mohottige & Moors (2018, "Estimating Room Occupancy in a Smart Campus
# using WiFi Soft Sensors") measured 1.47 devices per actual occupant.
# We divide device counts by this to get an *estimated* head count.
DEVICES_PER_PERSON = 1.47

# How many of the busiest WiFi buildings to model.
TOP_N_BUILDINGS = 10

# Building-type grouping: ignore buildings averaging fewer daytime devices
# than this (too quiet to have a clear pattern), and group at most this many.
MIN_DEVICES_FOR_TYPES = 5
MAX_BUILDINGS_FOR_TYPES = 80

# Which building the forecast/heatmap/filter charts show:
#   None       -> the busiest building
#   "library"  -> busiest building in the "likely library" group
#   "dining"   -> busiest building in the "likely dining" group
#   "44"       -> exactly WiFi Bldg44
FOCUS_BUILDING = "library"

# Forecast horizons in hours: 1 = "next hour", 24 = "same time tomorrow".
FORECAST_HORIZONS = [1, 24]
TEST_DAYS = 7                   # last N days are held out for testing

# Hours shown on the website (matches FIRST_HOUR/LAST_HOUR in script.js)
FIRST_HOUR, LAST_HOUR = 8, 22

# ---------------------------------------------------------------------------
# Website export
# ---------------------------------------------------------------------------
# The WiFi data comes from a different school, so its buildings don't match
# the UNC Charlotte map. Map WiFi building numbers -> map building ids here,
# e.g. {"44": "04"} draws WiFi Bldg44's predictions on Atkins Library.
# Leave empty to auto-assign the busiest WiFi buildings to the map buildings
# in the order below (busiest -> Atkins Library, and so on).
BUILDING_MAP = {}
FRONTEND_BUILDING_ORDER = ["04", "69", "46", "96", "17", "05", "56", "34", "82"]

RANDOM_STATE = 42
