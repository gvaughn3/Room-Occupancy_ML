"""
Runs the whole backend:

    python main.py                 # both parts
    python main.py --sensor-only   # just the sensor model
    python main.py --wifi-only     # just the WiFi pipeline

    # simulated data, kept separate and labelled:
    python main.py --wifi-only --wifi-csv data_synthetic/20*.csv --out outputs_simulated --note "Simulated data"

Put the data files in data/ first (see README_BACKEND.md).
Outputs: outputs/figures/*.png, outputs/insights.md, outputs/*.csv,
and front_end/predictions.js for the website.
"""
import argparse

from backend import config, insights, sensor_model, wifi_analysis


def main():
    parser = argparse.ArgumentParser(description="Room occupancy ML pipeline")
    parser.add_argument("--sensor-only", action="store_true")
    parser.add_argument("--wifi-only", action="store_true")
    parser.add_argument("--sensor-csv", default=str(config.SENSOR_CSV))
    parser.add_argument("--wifi-csv", nargs="*",
                        help="WiFi CSV files (default: every data/20*.csv)")
    parser.add_argument("--out", help="output folder (default: outputs/)")
    parser.add_argument("--focus", help='building the charts show: library, dining, busiest, or a number like 44')
    parser.add_argument("--note", default="", help='text stamped on every chart, e.g. "Simulated data"')
    args = parser.parse_args()

    if args.out:
        from pathlib import Path
        config.OUTPUT_DIR = Path(args.out).resolve()
        config.FIGURE_DIR = config.OUTPUT_DIR / "figures"
    config.FIGURE_NOTE = args.note
    if args.focus:
        config.FOCUS_BUILDING = None if args.focus == "busiest" else args.focus

    config.OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    sensor_results = wifi_results = None

    if not args.wifi_only:
        sensor_results = sensor_model.run(args.sensor_csv)

    if not args.sensor_only:
        wifi_paths = args.wifi_csv or sorted(config.DATA_DIR.glob(config.WIFI_GLOB))
        wifi_results = wifi_analysis.run(wifi_paths)

    insights.write(sensor_results, wifi_results)


if __name__ == "__main__":
    main()
