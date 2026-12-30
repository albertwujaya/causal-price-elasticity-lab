"""Render reports/pricing_analysis.md. Every number comes from the computed results."""

from pathlib import Path

import pandas as pd

from pricing_lab.config import Config
from pricing_lab.estimators.base import Estimate
from pricing_lab.optimization.profit import Outcome
from pricing_lab.pipeline import Strategy


def table(headers: list[str], rows: list[list]) -> str:
    lines = [headers, ["---"] * len(headers), *rows]
    return "\n".join("| " + " | ".join(str(c) for c in row) + " |" for row in lines)


def _p(value: float) -> str:
    return "<0.0001" if value < 1e-4 else f"{value:.4f}"


def recovery_table(summary: pd.DataFrame) -> str:
    return table(
        ["Estimator", "Accuracy", "Mean bias", "Own-price bias", "MAE", "RMSE", "95% CI coverage"],
        [
            [name, f"{r.accuracy:.1%}", f"{r.bias:+.3f}", f"{r.own_bias:+.3f}", f"{r.mae:.3f}",
             f"{r.rmse:.3f}", f"{r.coverage:.0%}"]
            for name, r in summary.iterrows()
        ],
    )


def diagnostics_table(estimates: list[Estimate], cfg: Config) -> str:
    rows = []
    for est in estimates:
        if est.diagnostics is None:
            continue
        for product, r in zip(cfg.products, est.diagnostics.to_dict("records"), strict=True):
            has_wh = "wu_hausman_p" in r
            rows.append([
                est.name, product, f"{r['first_stage_f']:,.0f}",
                "yes" if r["weak_instrument"] else "no", f"{r['shea_partial_r2']:.3f}",
                f"{r['wu_hausman_f']:,.0f}" if has_wh else "n/a",
                _p(r["wu_hausman_p"]) if has_wh else "n/a",
            ])
    return table(
        ["Estimator", "Product", "First-stage F", "Weak (F < 10)", "Shea partial R²",
         "Wu-Hausman F", "Wu-Hausman p"],
        rows,
    )


def strategy_table(strategies: list[Strategy]) -> str:
    base = strategies[0].realized.profit
    return table(
        ["Prices from", "Planned profit", "True profit", "vs baseline", "True revenue"],
        [
            [s.name, f"${s.planned.profit:,.2f}", f"${s.realized.profit:,.2f}",
             f"{s.realized.profit / base - 1:+.2%}", f"${s.realized.revenue:,.2f}"]
            for s in strategies
        ],
    )


def price_table(strategies: list[Strategy], cfg: Config) -> str:
    return table(
        ["Prices from", *cfg.products],
        [
            [s.name, *(f"${p:.2f} ({p / b - 1:+.1%})" for p, b in
                       zip(s.realized.prices, cfg.baseline_price, strict=True))]
            for s in strategies
        ],
    )


def constraint_table(strategies: list[Strategy], cfg: Config) -> str:
    def lost(s: Strategy) -> str:
        short = s.realized.demand - s.realized.sales
        return ", ".join(
            f"{p} {x:.1f}" for p, x in zip(cfg.products, short, strict=True) if x > 0.05
        ) or "none"

    keys = ["margin_floor", "price_change", "capacity"]
    return table(
        ["Prices from", "Margin floor", "Price change", "Capacity (planned)",
         "Unmet units under true demand"],
        [[s.name, *("pass" if s.checks[k] else "FAIL" for k in keys), lost(s)]
         for s in strategies],
    )


def write_report(
    cfg: Config,
    estimates: list[Estimate],
    coefs: pd.DataFrame,
    summary: pd.DataFrame,
    strategies: list[Strategy],
    frontier: list[Outcome],
) -> Path:
    profit = {s.name: s.realized.profit for s in strategies}
    m = cfg.market
    own = coefs[coefs["own"]].pivot(index="demand", columns="estimator", values="estimate")
    own_rows = [
        [p, f"{cfg.elasticity[i, i]:.2f}", *(f"{own.loc[p, e.name]:.2f}" for e in estimates)]
        for i, p in enumerate(cfg.products)
    ]
    coef_rows = [
        [r.estimator, r.demand, r.price, f"{r.true:.2f}", f"{r.estimate:.3f}", f"{r.se:.3f}",
         f"{r.bias:+.3f}", "yes" if r.covered else "no"]
        for r in coefs.itertuples()
    ]
    frontier_rows = [
        [k, f"${o.revenue:,.2f}", f"${o.profit:,.2f}", *(f"${p:.2f}" for p in o.prices)]
        for k, o in enumerate(frontier, 1)
    ]
    text = f"""# Causal pricing analysis

Synthetic panel of {m.n_stores} stores, {m.n_weeks} weeks and {len(cfg.products)} products, \
seed {cfg.seed}. Money is per typical store-week.

## Result

- Prices set from IV-DML elasticities earn **${profit["IV-DML"]:,.2f}** under true demand, \
against ${profit["OLS"]:,.2f} from OLS and ${profit["Baseline"]:,.2f} at baseline.
- Relying on OLS costs **${profit["IV-DML"] - profit["OLS"]:,.2f}** per store-week \
({1 - profit["OLS"] / profit["IV-DML"]:.2%} of the causal profit).
- With the true elasticities the best achievable profit is ${profit["Oracle"]:,.2f}; IV-DML falls \
${profit["Oracle"] - profit["IV-DML"]:,.2f} short of it.
- OLS own-price elasticities are biased by {summary.loc["OLS", "own_bias"]:+.2f} on average; \
IV-DML by {summary.loc["IV-DML", "own_bias"]:+.2f}.

## Elasticity recovery

Prices rise with the unobserved demand shock, so OLS mistakes demand-driven price increases for \
weak price sensitivity. 2SLS and IV-DML use only the price variation caused by wholesale costs.

{recovery_table(summary)}

Accuracy is 100% minus the total absolute error as a share of the total absolute true elasticity. \
Coverage is the share of {cfg.elasticity.size} intervals from one simulated dataset, \
so it moves in steps of {1 / cfg.elasticity.size:.1%} and is a noisy estimate of the true rate.

Own-price elasticities:

{table(["Product", "True", *(e.name for e in estimates)], own_rows)}

![Estimator comparison](figures/estimator_comparison.png)

![Elasticity heatmaps](figures/elasticity_heatmap.png)

## Identification diagnostics

First-stage F tests instrument strength for each price. Wu-Hausman tests, for each demand \
equation, whether prices are exogenous given the linear controls; a small p-value rejects OLS. It \
responds to the demand shock and to nonlinear confounding that linear controls miss.

{diagnostics_table(estimates, cfg)}

## Pricing decisions

Prices maximize profit under each estimated demand system, subject to the margin floors, a \
±{cfg.max_price_change:.0%} price change and the capacity caps. True profit scores the same \
prices on the true demand system, with sales limited to capacity.

{strategy_table(strategies)}

{price_table(strategies, cfg)}

Constraint checks:

{constraint_table(strategies, cfg)}

## Revenue and profit frontier

Maximum profit at each revenue floor under true demand and all pricing constraints.

![Efficient frontier](figures/efficient_frontier.png)

{table(["Point", "Revenue", "Profit", *cfg.products], frontier_rows)}

## Limits

- The data is simulated. The size of the OLS loss depends on the configured costs, baseline \
prices and shock sizes, and is not an estimate for any real market.
- Standard errors assume shocks are independent across store-weeks, which holds here by \
construction. Real panels usually need errors clustered by store.
- Every demand system is anchored to the same known baseline volumes, so the comparison isolates \
elasticity error.

## All coefficients

{table(["Estimator", "Demand", "Price", "True", "Estimate", "SE", "Bias", "In 95% CI"], coef_rows)}
"""
    cfg.reports_dir.mkdir(parents=True, exist_ok=True)
    path = cfg.reports_dir / "pricing_analysis.md"
    path.write_text(text, encoding="utf-8")
    return path
