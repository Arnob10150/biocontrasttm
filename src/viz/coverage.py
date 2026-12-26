"""Analytic response curves. No document data are used."""

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.ticker import FixedFormatter, FixedLocator


def draw(folder):
    plt.rcParams.update(
        {
            "pdf.fonttype": 42,
            "font.size": 9,
            "axes.spines.right": False,
            "axes.spines.top": False,
        }
    )
    fig, ax = plt.subplots(figsize=(6.2, 3.7), layout="constrained")
    x = np.geomspace(0.125, 8, 401)
    ax.axhspan(-0.35, 0.35, color="#eaf0f3")
    ax.axhline(0, color="#8897a4", lw=0.7)
    ax.axvline(1, color="#8897a4", lw=0.7)
    for ratio, color, style, label in [
        (0.5, "#D55E00", "--", "1/2"),
        (1, "#0072B2", "-", "1"),
        (2, "#009E73", "-.", "2"),
    ]:
        y = (ratio * x - 1) / (ratio * x + 1)
        ax.plot(x, y, color=color, lw=2, ls=style, label=label)
        ax.scatter([1], [(ratio - 1) / (ratio + 1)], color=color, zorder=4, s=19)
    ax.set_xscale("log", base=2)
    ax.xaxis.set_major_locator(FixedLocator([0.125, 0.25, 0.5, 1, 2, 4, 8]))
    ax.xaxis.set_major_formatter(
        FixedFormatter(["1/8", "1/4", "1/2", "1", "2", "4", "8"])
    )
    ax.set(
        xlim=(0.125, 8),
        ylim=(-1, 1),
        yticks=[-1, -0.7, -0.35, 0, 0.35, 0.7, 1],
        ylabel="Corpus exclusivity score",
        xlabel="Conditional topic prevalence ratio (Pharma / Natural)",
    )
    ax.legend(
        title="Assignment rate ratio",
        ncol=3,
        loc="upper left",
        frameon=False,
        handlelength=2,
        columnspacing=1,
        fontsize=8,
    )
    for ext in ["pdf", "png"]:
        fig.savefig(
            folder / ("coverage_identity." + ext),
            dpi=300,
            bbox_inches="tight",
            pad_inches=0.04,
        )
    plt.close(fig)


if __name__ == "__main__":
    draw(Path("paper/figures"))
