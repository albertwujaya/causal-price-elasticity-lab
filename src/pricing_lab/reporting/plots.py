"""Report figures."""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from matplotlib.colors import LinearSegmentedColormap

from pricing_lab.config import Config
from pricing_lab.diagnostics.recovery import Z_95
from pricing_lab.estimators.base import Estimate
from pricing_lab.optimization.profit import Outcome
from pricing_lab.pipeline import Strategy

INK, MUTED, GRID = "#191919", "#666666", "#e4e4e4"
COLORS = {"OLS": "#257de0", "2SLS": "#f47230", "IV-DML": "#00b894"}
MARKERS = {"OLS": "o", "2SLS": "s", "IV-DML": "D"}
DIVERGING = LinearSegmentedColormap.from_list("blue_gray_red", ["#257de0", "#efefef", "#ec4647"])
STYLE = {
    "font.size": 10,
    "text.color": INK,
    "axes.labelcolor": MUTED,
    "axes.edgecolor": GRID,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.titlelocation": "left",
    "axes.titlesize": 11,
    "axes.axisbelow": True,
    "grid.color": GRID,
    "xtick.color": MUTED,
    "ytick.color": MUTED,
}


def _label(product: str) -> str:
    return product.replace("_", " ").capitalize()


def _save(fig, path: Path) -> None:
    fig.savefig(path, dpi=200, bbox_inches="tight", facecolor="white")
    plt.close(fig)


def plot_estimator_comparison(coefs: pd.DataFrame, cfg: Config, path: Path) -> None:
    n = len(cfg.products)
    fig, axes = plt.subplots(1, n, figsize=(3.2 * n, 6), sharey=True, layout="constrained")
    x = np.arange(n)
    for i, (ax, product) in enumerate(zip(axes, cfg.products, strict=True)):
        ax.axhline(0, color=MUTED, lw=0.8)
        ax.hlines(cfg.elasticity[i], x - 0.38, x + 0.38, color=INK, lw=2, label="True")
        for k, (name, color) in enumerate(COLORS.items()):
            rows = coefs[(coefs["estimator"] == name) & (coefs["demand"] == product)]
            ax.errorbar(
                x + (k - 1) * 0.24, rows["estimate"], yerr=Z_95 * rows["se"], fmt=MARKERS[name],
                color=color, ms=3.5, elinewidth=1.5, capsize=4, label=name,
            )
        ax.set_title(f"{_label(product)} demand")
        ax.set_xticks(x, [_label(p).replace(" ", "\n") for p in cfg.products])
        ax.set_xlabel("Price of")
        ax.grid(axis="y")
    axes[0].set_ylabel("Elasticity (95% CI)")
    fig.legend(*axes[0].get_legend_handles_labels(), loc="outside lower center", ncols=4,
               frameon=False)
    fig.suptitle("OLS understates own-price sensitivity; both IV estimators track the truth",
                 x=0.01, ha="left", fontsize=13)
    _save(fig, path)


def plot_elasticity_heatmaps(estimates: list[Estimate], cfg: Config, path: Path) -> None:
    by_name = {e.name: e.coef for e in estimates}
    panels = {"True": cfg.elasticity, "IV-DML": by_name["IV-DML"], "OLS": by_name["OLS"]}
    limit = max(np.abs(m).max() for m in panels.values())
    labels = [_label(p) for p in cfg.products]
    fig, axes = plt.subplots(1, 3, figsize=(14, 4.4), sharey=True, layout="constrained")
    for ax, (name, matrix) in zip(axes, panels.items(), strict=True):
        sns.heatmap(
            matrix, ax=ax, cmap=DIVERGING, vmin=-limit, vmax=limit, annot=True, fmt=".2f",
            linewidths=2, linecolor="white", square=True, cbar=False,
            xticklabels=[label.replace(" ", "\n") for label in labels], yticklabels=labels,
        )
        ax.set_title(name)
        ax.set_xlabel("Price of")
        ax.tick_params(length=0, axis="both", rotation=0)
    axes[0].set_ylabel("Demand for")
    bar = fig.colorbar(axes[0].collections[0], ax=axes, shrink=0.8, label="Elasticity")
    bar.outline.set_visible(False)
    fig.suptitle("Estimated and true elasticity matrices", x=0.01, ha="left", fontsize=13)
    _save(fig, path)


def plot_frontier(frontier: list[Outcome], strategies: list[Strategy], path: Path) -> None:
    realized = {s.name: s.realized for s in strategies}
    points = {
        "Baseline": ("Baseline", MUTED, "^"),
        "OLS": ("OLS-recommended", COLORS["OLS"], MARKERS["OLS"]),
        "IV-DML": ("Causal-optimal (IV-DML)", COLORS["IV-DML"], MARKERS["IV-DML"]),
    }
    fig, ax = plt.subplots(figsize=(8.5, 5.2), layout="constrained")
    ax.plot([o.revenue for o in frontier], [o.profit for o in frontier], color=INK, lw=2,
            marker="o", ms=4, label="Efficient frontier")
    for name, (label, color, marker) in points.items():
        o = realized[name]
        ax.scatter(o.revenue, o.profit, s=90, color=color, marker=marker, edgecolor="white",
                   linewidth=1.5, zorder=3, label=label)
        ax.annotate(f"{label}\n${o.profit:,.0f} profit", (o.revenue, o.profit),
                    xytext=(0, -12), textcoords="offset points", ha="center", va="top")
    ax.margins(x=0.12, y=0.18)
    ax.grid()
    ax.set_xlabel("Revenue per store-week ($)")
    ax.set_ylabel("Profit per store-week ($)")
    ax.legend(frameon=False, loc="lower left")
    ax.set_title("Revenue and profit under true demand", fontsize=13)
    _save(fig, path)


def save_figures(coefs, estimates, strategies, frontier, cfg: Config) -> None:
    out = cfg.reports_dir / "figures"
    out.mkdir(parents=True, exist_ok=True)
    with plt.rc_context(STYLE):
        plot_estimator_comparison(coefs, cfg, out / "estimator_comparison.png")
        plot_elasticity_heatmaps(estimates, cfg, out / "elasticity_heatmap.png")
        plot_frontier(frontier, strategies, out / "efficient_frontier.png")
