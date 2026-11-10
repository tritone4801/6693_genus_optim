"""Render the independently reproduced, original-clock comparison."""

import argparse
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D


STYLES = {
    "JOINT_GUIDED": ("#0B55A0", "-", "o"),
    "P_ONLY": ("#A95309", (0, (5, 3)), "s"),
    "JOINT_RANDOM": ("#6B4794", (0, (6, 2, 1, 2)), "^"),
    "RTL_ONLY": ("#167451", (0, (2, 2)), "D"),
}


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def draw(delivery, out, readback):
    if out.exists():
        raise ValueError("Figure output must be a new directory")
    replay = read(readback/"REPRODUCED_SUMMARY.json")
    native = read(delivery/"raw_study_mirror/report/COMPARISON_REPORT.json")
    if set(replay["arms"]) != set(STYLES) or not replay["matched_native_report"]:
        raise ValueError("The figure needs all four reproduced, bound arms")
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10,
                         "axes.spines.top": False, "axes.spines.right": False, "svg.fonttype": "none"})
    fig, (area, gain) = plt.subplots(1, 2, figsize=(12, 4.8))
    fig.subplots_adjust(left=.075, right=.98, top=.79, bottom=.255, wspace=.23)
    fig.text(.075, .94, "AES mapped-area improvement over time", fontsize=17, fontweight="bold")
    fig.text(.075, .88, "Four cold campaigns  ·  Seed 20261108  ·  300-minute horizon", color="#444444")
    for method in native["terminal_methods"]:
        stats = replay["arms"][method]["anytime"]
        base = native["arms"][method]["baseline"]
        base_t = float(base["acceptance"]["accepted_elapsed_s"])/60
        color, dash, marker = STYLES[method]
        for ax, steps, key_t, key_y, scale, baseline_y in (
            (area, stats["best_so_far"], "accepted_elapsed_s", "area_decimal", 1, float(base["area_decimal"])),
            (gain, stats["normalized_improvement"], "elapsed_s", "improvement_fraction", 100, 0),
        ):
            t = [float(s[key_t])/60 for s in steps]
            y = [float(s[key_y])*scale for s in steps]
            ax.step(t+[300], y+[y[-1]], where="post", color=color, linestyle=dash, linewidth=2.1)
            ax.scatter([base_t], [baseline_y], marker=marker, s=30, facecolors="white", edgecolors=color,
                       linewidths=1, zorder=4)
    gain.axhline(3, color="#666666", linewidth=1, linestyle="--", zorder=0)
    gain.text(298, 3.12, "3% threshold", color="#555555", ha="right", va="bottom", fontsize=8)
    area.set(title="A  Best eligible mapped area", ylabel="Area (library_area)")
    gain.set(title="B  Best eligible reduction", ylabel="Reduction from own baseline (%)", ylim=(-.4, 7.9))
    for ax in (area, gain):
        ax.set(xlim=(0, 300), xticks=range(0, 301, 60), xlabel="Within-arm elapsed time (min)")
        ax.grid(axis="y", color="#EEEEEE", linewidth=.7)
        ax.set_axisbelow(True)
    fig.legend([Line2D([0], [0], color=STYLES[m][0], linestyle=STYLES[m][1], linewidth=2)
                for m in native["terminal_methods"]], native["terminal_methods"], loc="lower center",
               bbox_to_anchor=(.52, .065), ncol=4, frameon=False, fontsize=9)
    fig.text(.075, .027, "Open markers show baseline acceptance. Steps change only at eligible commits and persist through the horizon.",
             color="#555555", fontsize=8)
    out.mkdir(parents=True, exist_ok=False)
    fig.savefig(out/"comparison_anytime.svg", facecolor="white")
    fig.savefig(out/"comparison_anytime.png", dpi=240, facecolor="white")
    plt.close(fig)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("delivery", type=Path)
    cli.add_argument("out", type=Path)
    cli.add_argument("--readback", type=Path)
    a = cli.parse_args()
    draw(a.delivery.resolve(), a.out.resolve(), (a.readback or a.delivery/"final_readback").resolve())
