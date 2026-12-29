"""Constrained multi-product pricing for one typical store-week.

Demand is anchored at the observed baseline: Q_i(p) = V_i * prod_j (p_j / p0_j)^eps_ij. Working in
x = ln(p / p0), the margin floor and price-change limits are bounds and capacity is linear.
"""

from dataclasses import dataclass

import numpy as np
from scipy.optimize import LinearConstraint, NonlinearConstraint, minimize

from pricing_lab.config import Config

TOL = 1e-6  # relative feasibility tolerance


@dataclass(frozen=True)
class Outcome:
    prices: np.ndarray
    demand: np.ndarray
    sales: np.ndarray  # demand truncated at capacity
    revenue: float
    profit: float


def demand(prices: np.ndarray, elasticity: np.ndarray, cfg: Config) -> np.ndarray:
    return cfg.baseline_volume * np.exp(elasticity @ np.log(prices / cfg.baseline_price))


def evaluate(prices: np.ndarray, elasticity: np.ndarray, cfg: Config) -> Outcome:
    """What a price vector earns under a demand system, with sales limited by stock."""
    q = demand(prices, elasticity, cfg)
    sales = np.minimum(q, cfg.capacity)
    return Outcome(
        prices, q, sales, float(prices @ sales), float((prices - cfg.unit_cost) @ sales)
    )


def price_bounds(cfg: Config) -> tuple[np.ndarray, np.ndarray]:
    lower = np.maximum(
        cfg.baseline_price * (1 - cfg.max_price_change), cfg.unit_cost / (1 - cfg.margin_floor)
    )
    upper = cfg.baseline_price * (1 + cfg.max_price_change)
    if (lower > upper).any():
        bad = [p for p, b in zip(cfg.products, lower > upper, strict=True) if b]
        raise ValueError(f"margin floor cannot be met within the price-change limit for {bad}")
    return lower, upper


def check_constraints(
    prices: np.ndarray, elasticity: np.ndarray, cfg: Config, min_revenue: float = 0.0
) -> dict[str, bool]:
    """Verify every constraint directly in price space, independently of the solver."""
    q = demand(prices, elasticity, cfg)
    margin = (prices - cfg.unit_cost) / prices
    change = np.abs(prices / cfg.baseline_price - 1)
    return {
        "margin_floor": bool((margin >= cfg.margin_floor - TOL).all()),
        "price_change": bool((change <= cfg.max_price_change + TOL).all()),
        "capacity": bool((q <= cfg.capacity * (1 + TOL)).all()),
        "min_revenue": bool(prices @ q >= min_revenue * (1 - TOL)),
    }


def optimize_prices(
    elasticity: np.ndarray,
    cfg: Config,
    min_revenue: float = 0.0,
    objective: str = "profit",
    warm_starts: tuple[np.ndarray, ...] = (),
) -> np.ndarray:
    """Best feasible prices over multi-start SLSQP; raises RuntimeError if none is feasible."""
    lower, upper = price_bounds(cfg)
    lo, hi = np.log(lower / cfg.baseline_price), np.log(upper / cfg.baseline_price)
    unit_cost = cfg.unit_cost if objective == "profit" else np.zeros_like(cfg.unit_cost)
    revenue_scale = cfg.baseline_price @ cfg.baseline_volume

    def value_and_grad(x: np.ndarray, cost: np.ndarray) -> tuple[float, np.ndarray]:
        """Sum of (p - cost) * q and its gradient in x, scaled by baseline revenue."""
        p = cfg.baseline_price * np.exp(x)
        q = cfg.baseline_volume * np.exp(elasticity @ x)
        grad = p * q + elasticity.T @ ((p - cost) * q)
        return (p - cost) @ q / revenue_scale, grad / revenue_scale

    def negative_objective(x):
        value, grad = value_and_grad(x, unit_cost)
        return -value, -grad

    constraints = [
        LinearConstraint(elasticity, ub=np.log(cfg.capacity / cfg.baseline_volume))
    ]
    if min_revenue > 0:
        zero = np.zeros_like(cfg.unit_cost)
        constraints.append(
            NonlinearConstraint(
                lambda x: value_and_grad(x, zero)[0],
                min_revenue / revenue_scale,
                np.inf,
                jac=lambda x: value_and_grad(x, zero)[1],
            )
        )

    rng = np.random.default_rng(cfg.seed)
    starts = [np.clip(np.zeros_like(lo), lo, hi)]
    starts += [np.log(p / cfg.baseline_price) for p in warm_starts]
    starts += list(rng.uniform(lo, hi, (cfg.n_starts, len(lo))))
    # Starts are candidates too, so a feasible warm start can never be lost to a solver failure.
    candidates = list(starts)
    for x0 in starts:
        result = minimize(
            negative_objective,
            x0,
            jac=True,
            method="SLSQP",
            bounds=list(zip(lo, hi, strict=True)),
            constraints=constraints,
            options={"ftol": 1e-12, "maxiter": 500},
        )
        if np.isfinite(result.x).all():
            candidates.append(np.clip(result.x, lo, hi))

    feasible = [
        x
        for x in candidates
        if all(
            check_constraints(
                cfg.baseline_price * np.exp(x), elasticity, cfg, min_revenue
            ).values()
        )
    ]
    if not feasible:
        raise RuntimeError("no feasible prices: capacity or revenue constraints are too tight")
    best = min(feasible, key=lambda x: negative_objective(x)[0])
    return cfg.baseline_price * np.exp(best)


def efficient_frontier(elasticity: np.ndarray, cfg: Config) -> list[Outcome]:
    """Maximum profit at each revenue floor, from the profit optimum to maximum revenue."""
    best_profit = optimize_prices(elasticity, cfg)
    best_revenue = optimize_prices(elasticity, cfg, objective="revenue")
    floors = np.linspace(
        evaluate(best_profit, elasticity, cfg).revenue,
        evaluate(best_revenue, elasticity, cfg).revenue,
        cfg.frontier_points,
    )
    points, previous = [], best_profit
    for floor in floors:
        previous = optimize_prices(
            elasticity, cfg, min_revenue=floor, warm_starts=(previous, best_revenue)
        )
        points.append(evaluate(previous, elasticity, cfg))
    return points
