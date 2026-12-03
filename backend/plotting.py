"""
Shared chart style so every poster figure looks like one set.
Colors echo the website (UNC Charlotte green + gold).
"""
import matplotlib

matplotlib.use("Agg")  # save to files, no window needed
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap

from . import config

GREEN = "#1f8a5c"     # main series / our model
GOLD = "#c98a12"      # comparison series (always paired with a label/linestyle)
GRAY = "#7b8794"      # baselines / context
INK = "#1f2933"       # text
MUTED = "#52606d"     # secondary text
GRID = "#e4e7eb"

# Single-hue sequential ramp for heatmaps: near-white -> deep green.
GREEN_RAMP = LinearSegmentedColormap.from_list(
    "green_ramp", ["#f3faf6", "#a8dcc0", "#4fae83", "#1f8a5c", "#0b4d33"]
)


def setup_style():
    plt.rcParams.update({
        "figure.dpi": 110,
        "savefig.dpi": 300,           # print quality for the poster
        "savefig.bbox": "tight",
        "font.size": 12,
        "axes.titlesize": 15,
        "axes.titleweight": "bold",
        "axes.titlelocation": "left",
        "axes.labelsize": 12,
        "axes.labelcolor": MUTED,
        "axes.edgecolor": "#9aa5b1",
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.grid": True,
        "axes.axisbelow": True,
        "grid.color": GRID,
        "grid.linewidth": 0.8,
        "xtick.color": MUTED,
        "ytick.color": MUTED,
        "text.color": INK,
        "legend.frameon": False,
    })


def save(fig, name):
    config.FIGURE_DIR.mkdir(parents=True, exist_ok=True)
    path = config.FIGURE_DIR / name
    if config.FIGURE_NOTE:
        fig.text(0.995, 0.005, config.FIGURE_NOTE, ha="right", va="bottom",
                 fontsize=10, color=MUTED, style="italic")
    fig.savefig(path)
    plt.close(fig)
    print(f"  saved figure: {path}")
    return path


def bar_labels(ax, bars, fmt="{:.2f}", horizontal=False):
    """Write each bar's value at its end, in text ink (not the bar color)."""
    for bar in bars:
        if horizontal:
            value = bar.get_width()
            ax.text(value, bar.get_y() + bar.get_height() / 2, " " + fmt.format(value),
                    va="center", ha="left", color=INK, fontsize=11)
        else:
            value = bar.get_height()
            ax.text(bar.get_x() + bar.get_width() / 2, value, fmt.format(value),
                    va="bottom", ha="center", color=INK, fontsize=11)
