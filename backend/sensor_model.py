"""
PART 1 -- Supervised occupancy model on the sensor dataset.

This is the part of the project with real ground truth: every row of
Occupancy_Estimation.csv has a head count (Room_Occupancy_Count, 0-3).
It builds on Sia + Arturo's sensor_cleaning.py / baseline_model.py.

What this adds:
  * Honest evaluation. Rows are 30 seconds apart, so a random train/test
    split puts almost-identical neighbouring rows in both sets and the
    score looks better than it really is. We hold out one whole DAY at a
    time instead (leave-one-day-out), which is how the model would be used
    for real: trained on past days, predicting a new one.
  * Several models compared against a "always guess empty room" baseline.
  * Macro-F1 alongside accuracy. Most rows are an empty room, so accuracy
    alone rewards a model that ignores the rare 2- and 3-person rows.
  * A sensor-type ablation: how well can each kind of sensor do on its own?
"""
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.metrics import accuracy_score, confusion_matrix, f1_score, mean_absolute_error
from sklearn.model_selection import LeaveOneGroupOut, cross_val_predict, train_test_split
from sklearn.tree import DecisionTreeClassifier

from . import config, plotting
from .plotting import GOLD, GRAY, GREEN, INK

ALL_SENSOR_COLUMNS = [c for cols in config.SENSOR_GROUPS.values() for c in cols]


# ---------------------------------------------------------------------------
# Loading and features
# ---------------------------------------------------------------------------
def load_sensor_data(path=config.SENSOR_CSV) -> pd.DataFrame:
    df = pd.read_csv(path)
    df["datetime"] = pd.to_datetime(df["Date"].astype(str) + " " + df["Time"].astype(str))
    df = df.sort_values("datetime").reset_index(drop=True)
    df["day"] = df["datetime"].dt.date.astype(str)
    return df


def add_history_features(df: pd.DataFrame, window: int = 5) -> pd.DataFrame:
    """
    Add each sensor's recent average (last `window` readings, ~2.5 min).
    A single 30-second sound or light reading is noisy; a person sitting in
    the room keeps the recent average up. Only PAST readings are used and
    the window never crosses into a different day, so nothing leaks.
    """
    df = df.copy()
    noisy = config.SENSOR_GROUPS["Sound"] + config.SENSOR_GROUPS["Light"] + config.SENSOR_GROUPS["Motion (PIR)"]
    grouped = df.groupby("day")
    for col in noisy:
        df[f"{col}_avg{window}"] = grouped[col].transform(
            lambda s: s.rolling(window, min_periods=1).mean()
        )
    return df


def history_columns(df):
    return [c for c in df.columns if "_avg" in c]


# ---------------------------------------------------------------------------
# Models and evaluation
# ---------------------------------------------------------------------------
def make_models():
    rs = config.RANDOM_STATE
    return {
        "Always guess\nempty room": DummyClassifier(strategy="most_frequent"),
        "Decision tree\n(original baseline)": DecisionTreeClassifier(random_state=rs),
        "Random forest": RandomForestClassifier(n_estimators=300, min_samples_leaf=2, n_jobs=-1, random_state=rs),
        "Gradient boosting": HistGradientBoostingClassifier(random_state=rs),
    }


def score(y_true, y_pred) -> dict:
    return {
        "accuracy": accuracy_score(y_true, y_pred),
        "macro_f1": f1_score(y_true, y_pred, average="macro", zero_division=0),
        "mae_people": mean_absolute_error(y_true, y_pred),
        "occupied_vs_empty_accuracy": accuracy_score(y_true > 0, y_pred > 0),
    }


def predict_leave_one_day_out(model, X, y, days):
    """Train on all days but one, predict the held-out day, repeat for every day."""
    return cross_val_predict(model, X, y, groups=days, cv=LeaveOneGroupOut())


def run(path=config.SENSOR_CSV) -> dict:
    print("\n=== PART 1: Sensor model (real head counts) ===")
    plotting.setup_style()
    df = add_history_features(load_sensor_data(path))
    y = df[config.SENSOR_TARGET].to_numpy()
    days = df["day"].to_numpy()
    print(f"  {len(df):,} readings over {df['day'].nunique()} days; "
          f"{(y == 0).mean():.0%} of readings are an empty room")

    # --- 1. Compare models (raw sensors only, held-out days) -------------
    X_raw = df[ALL_SENSOR_COLUMNS]
    results = {}
    for name, model in make_models().items():
        pred = predict_leave_one_day_out(model, X_raw, y, days)
        results[name] = score(y, pred)

    # Best model again, with the recent-history features added.
    X_hist = df[ALL_SENSOR_COLUMNS + history_columns(df)]
    rf = make_models()["Random forest"]
    pred_hist = predict_leave_one_day_out(rf, X_hist, y, days)
    results["Random forest\n+ recent history"] = score(y, pred_hist)

    table = pd.DataFrame(results).T
    print("\n  Leave-one-day-out results:")
    print(table.round(3).rename(index=lambda s: s.replace("\n", " ")).to_string())

    best_name = table["macro_f1"].idxmax()
    best_pred = pred_hist if best_name.endswith("history") else predict_leave_one_day_out(
        make_models()[best_name], X_raw, y, days)

    # --- 2. Why the split matters: random split vs held-out days ---------
    X_tr, X_te, y_tr, y_te = train_test_split(
        X_raw, y, test_size=0.2, random_state=config.RANDOM_STATE, stratify=y)
    random_split_acc = accuracy_score(y_te, make_models()["Random forest"].fit(X_tr, y_tr).predict(X_te))

    # --- 3. Sensor ablation: each sensor type on its own -----------------
    ablation = {}
    for group, cols in config.SENSOR_GROUPS.items():
        pred = predict_leave_one_day_out(make_models()["Random forest"], df[cols], y, days)
        ablation[group] = f1_score(y, pred, average="macro", zero_division=0)
    ablation["All sensors"] = results["Random forest"]["macro_f1"]
    ablation = pd.Series(ablation).sort_values()

    # --- Figures ----------------------------------------------------------
    _plot_model_comparison(table)
    _plot_ablation(ablation)
    _plot_confusion(y, best_pred, best_name)

    table.rename(index=lambda s: s.replace("\n", " ")).to_csv(config.OUTPUT_DIR / "sensor_model_results.csv")

    best = table.loc[best_name]
    baseline = table.iloc[0]
    return {
        "n_rows": len(df),
        "n_days": int(df["day"].nunique()),
        "empty_share": float((y == 0).mean()),
        "best_model": best_name.replace("\n", " "),
        "best_accuracy": float(best["accuracy"]),
        "best_macro_f1": float(best["macro_f1"]),
        "best_mae_people": float(best["mae_people"]),
        "best_occupied_acc": float(best["occupied_vs_empty_accuracy"]),
        "baseline_accuracy": float(baseline["accuracy"]),
        "baseline_macro_f1": float(baseline["macro_f1"]),
        "random_split_accuracy": float(random_split_acc),
        "day_split_accuracy_rf": float(table.loc["Random forest", "accuracy"]),
        "ablation": ablation.to_dict(),
    }


# ---------------------------------------------------------------------------
# Figures
# ---------------------------------------------------------------------------
def _plot_model_comparison(table):
    fig, ax = plt.subplots(figsize=(10, 5.2))
    x = np.arange(len(table))
    w = 0.38
    b1 = ax.bar(x - w / 2 - 0.01, table["accuracy"], w, color=GRAY, label="Accuracy")
    b2 = ax.bar(x + w / 2 + 0.01, table["macro_f1"], w, color=GREEN, label="Macro-F1 (every head count weighted equally)")
    plotting.bar_labels(ax, b1)
    plotting.bar_labels(ax, b2)
    ax.set_xticks(x, table.index)
    ax.set_ylim(0, 1.28)
    ax.set_yticks(np.arange(0, 1.01, 0.2))
    ax.set_ylabel("Score on held-out days (higher is better)")
    ax.set_title("Predicting head count from room sensors")
    ax.legend(loc="upper left", ncols=2)
    ax.grid(axis="x", visible=False)
    plotting.save(fig, "1_sensor_model_comparison.png")


def _plot_ablation(ablation):
    fig, ax = plt.subplots(figsize=(8.5, 4.6))
    colors = [GREEN if name == "All sensors" else GRAY for name in ablation.index]
    bars = ax.barh(ablation.index, ablation.values, color=colors, height=0.6)
    plotting.bar_labels(ax, bars, horizontal=True)
    ax.set_xlim(0, 1.1)
    ax.set_xlabel("Macro-F1 using only that sensor type (random forest, held-out days)")
    ax.set_title("Which sensor tells you the most?")
    ax.grid(axis="y", visible=False)
    plotting.save(fig, "2_sensor_type_ablation.png")


def _plot_confusion(y_true, y_pred, model_name):
    labels = sorted(np.unique(y_true))
    cm = confusion_matrix(y_true, y_pred, labels=labels)
    pct = cm / cm.sum(axis=1, keepdims=True).clip(min=1)
    fig, ax = plt.subplots(figsize=(6.2, 5.4))
    ax.imshow(pct, cmap=plotting.GREEN_RAMP, vmin=0, vmax=1)
    ax.grid(False)
    for i in range(len(labels)):
        for j in range(len(labels)):
            ax.text(j, i, f"{pct[i, j]:.0%}\n({cm[i, j]:,})", ha="center", va="center",
                    color="white" if pct[i, j] > 0.55 else INK, fontsize=11)
    ax.set_xticks(range(len(labels)), labels)
    ax.set_yticks(range(len(labels)), labels)
    ax.set_xlabel("Predicted number of people")
    ax.set_ylabel("Actual number of people")
    ax.set_title(f"Where the {model_name.replace(chr(10), ' ').lower()} gets it right")
    plotting.save(fig, "3_sensor_confusion_matrix.png")
