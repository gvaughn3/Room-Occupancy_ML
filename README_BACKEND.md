# Room Occupancy ML: backend

## Run it

```bash
pip install -r requirements.txt
# put Occupancy_Estimation.csv and your WiFi months (2014_01.csv, 2014_02.csv, ...) in data/
python main.py
```

It takes a few minutes. Outputs:

| File | What it is |
|---|---|
| `outputs/figures/1_sensor_model_comparison.png` | Models vs. "always guess empty" (accuracy and macro-F1) |
| `outputs/figures/2_sensor_type_ablation.png` | How well each sensor type does on its own |
| `outputs/figures/3_sensor_confusion_matrix.png` | Predicted vs. actual head count |
| `outputs/figures/4_wifi_infrastructure_filter.png` | Device counts before and after removing always-on devices |
| `outputs/figures/5_wifi_weekly_heatmap.png` | Busiest building: weekday × hour heatmap |
| `outputs/figures/6_wifi_forecast_vs_actual_*.png` | Forecast vs. actual over the held-out week (**best poster chart**) |
| `outputs/figures/7_wifi_forecast_error.png` | Our model vs. simple rules |
| `outputs/figures/8_building_types.png` | Buildings grouped by weekly pattern (likely dining, library, classrooms, dorms) |
| `outputs/building_types.csv` | Which group each building landed in |
| `outputs/insights.md` | Findings written out in plain English, with your real numbers filled in |
| `outputs/*.csv` | Full results tables |
| `front_end/predictions.js` | Forecasts in the website's format (see below) |

Flags: `--sensor-only`, `--wifi-only`, `--wifi-csv data/2014_01.csv data/2014_02.csv`.
All settings (thresholds, number of buildings, test days) are in `backend/config.py`.

## How it works (the story for the poster)

**Problem:** the WiFi logs have no ground truth. No one counted the people in each building.

**Solution: two parts that cover each other's gaps.**

1. **Sensor model (has ground truth).** `Occupancy_Estimation.csv` comes with real head counts.
   We train classifiers (decision tree, random forest, gradient boosting) to predict 0–3 people
   from light, sound, CO2, temperature and motion. They're evaluated **leave-one-day-out**: train on
   all days but one, test on the day left out, and repeat for every day. This shows *which
   signals reveal occupancy* and gives real accuracy numbers.

2. **WiFi forecasting (no ground truth needed).** We can't check head counts, but we *can* check
   the future. The pipeline:
   - removes always-on devices (printers, desktops): anything on 17+ hours a day on most days;
   - counts distinct devices per building per hour;
   - converts devices to estimated people using 1.47 devices per person (Mohottige & Moors, 2018,
     the paper linked in `18lcn.pdf.webloc`);
   - trains a gradient-boosting model on all weeks except the last, then forecasts the last week
     1 hour ahead and 24 hours ahead;
   - compares the model against three simple rules: last known value, same hour last week, and
     historical average. Beating these rules shows the model has learned something.

## Building types

The WiFi data only has building numbers. `backend/building_types.py` groups buildings with k-means
by the shape of their average week, then names each group by its pattern: lunch/dinner spikes, open
late and weekends, weekdays 9-5, or busy overnight. The names are educated guesses.
`FOCUS_BUILDING` in `config.py` picks which building the forecast charts show: `"library"` (default),
`"dining"`, a number like `"44"`, or `None` for the busiest.

## Connecting to the website (optional)

`main.py` writes `front_end/predictions.js`:
`window.OCCUPANCY_PREDICTIONS[buildingId][day][hour] = percent`. Here `day` runs 0 (Mon) to 6 (Sun),
`hour` runs 8 to 22, and the percent is relative to that building's usual peak. That's the same shape
`getDayData()` already returns. To use it:

1. In `index.html`, add `<script src="predictions.js"></script>` just **before** `script.js`.
2. At the top of `getDayData()` in `script.js`, add:
   ```js
   const real = window.OCCUPANCY_PREDICTIONS && window.OCCUPANCY_PREDICTIONS[building.id];
   if (real) return real[dayIndex];
   ```
   Buildings without predictions keep using the fake numbers. The data has no floor-level
   information, so every floor in a building shows the building's value.

WiFi buildings are paired with map buildings in `BUILDING_MAP` in `config.py`. By default the busiest
goes to Atkins Library, then the Student Union, and so on.

## Changes to the original team files
- `Ethan+Matteo/wifi_parser.py`: the CSV now loads only when the file is run directly. It used to
  load whenever another file imported it.
- Everything else is unchanged. `backend/` builds on that logic:
  - The always-on filter now looks at each day separately. The old cutoff of 100 windows was counted
    over a whole month, which also removed students who were around a lot.
  - Multiple months can be loaded at once.
  - Models are evaluated on held-out days instead of a random split.

## Simulated test data (optional)

`tools/make_synthetic_wifi.py` creates **simulated** access-point logs in the same format as the real
ones. It includes dining halls affected by rainy spells, surprise events, and busy or slow stretches
of days, so the logs are less predictable than a weekly class schedule. Use it to test whether the
pipeline can learn messier patterns:

```bash
python tools/make_synthetic_wifi.py
python main.py --wifi-only --wifi-csv data_synthetic/20*.csv --out outputs_simulated --note "Simulated data" --focus dining
```

Results go to `outputs_simulated/`, and every chart is stamped "Simulated data". Your real
`outputs/` and the website file aren't touched. `data_synthetic/answer_key_days.csv` lists the days
that really had rain or a dining event. These are not findings about a real campus; present them
as a simulation.
