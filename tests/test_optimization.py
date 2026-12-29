from dataclasses import replace

import numpy as np
import pytest

from pricing_lab.optimization.profit import (
    check_constraints,
    demand,
    optimize_prices,
    price_bounds,
)


def test_all_strategies_satisfy_constraints(cfg, pricing):
    strategies, _ = pricing
    for s in strategies.values():
        assert all(s.checks.values()), (s.name, s.checks)
        p = s.planned.prices
        assert ((p - cfg.unit_cost) / p >= cfg.margin_floor - 1e-6).all()
        assert (np.abs(p / cfg.baseline_price - 1) <= cfg.max_price_change + 1e-6).all()
        assert (s.planned.demand <= cfg.capacity * (1 + 1e-6)).all()


@pytest.mark.parametrize("name", ["2SLS", "IV-DML"])
def test_causal_pricing_beats_baseline_and_ols(pricing, name):
    profit = {k: s.realized.profit for k, s in pricing[0].items()}
    assert profit[name] > profit["OLS"] * 1.01
    assert profit[name] > profit["Baseline"] * 1.01
    assert profit[name] <= profit["Oracle"] * (1 + 1e-6)


def test_optimizer_matches_brute_force(cfg):
    lower, upper = price_bounds(cfg)
    axes = [np.linspace(a, b, 25) for a, b in zip(lower, upper, strict=True)]
    grid = np.stack(np.meshgrid(*axes, indexing="ij"), axis=-1).reshape(-1, 4)
    q = cfg.baseline_volume * np.exp(np.log(grid / cfg.baseline_price) @ cfg.elasticity.T)
    profit = ((grid - cfg.unit_cost) * q).sum(axis=1)
    best_on_grid = profit[(q <= cfg.capacity).all(axis=1)].max()

    p = optimize_prices(cfg.elasticity, cfg)
    best = (p - cfg.unit_cost) @ demand(p, cfg.elasticity, cfg)
    assert best_on_grid <= best * (1 + 1e-6)
    assert best < best_on_grid * 1.005


def test_constraints_bind_when_tightened(cfg):
    tight = replace(cfg, capacity=cfg.baseline_volume * 0.9)
    p = optimize_prices(cfg.elasticity, tight)
    assert all(check_constraints(p, cfg.elasticity, tight).values())

    floor = replace(cfg, margin_floor=np.full(4, 0.62))
    p = optimize_prices(cfg.elasticity, floor)
    assert ((p - cfg.unit_cost) / p >= 0.62 - 1e-6).all()


def test_infeasible_problems_raise(cfg):
    with pytest.raises(ValueError, match="margin floor"):
        optimize_prices(cfg.elasticity, replace(cfg, margin_floor=np.full(4, 0.9)))
    with pytest.raises(RuntimeError, match="no feasible prices"):
        optimize_prices(cfg.elasticity, replace(cfg, capacity=cfg.baseline_volume * 0.1))


def test_frontier_is_efficient(cfg, pricing):
    strategies, frontier = pricing
    revenue = np.array([o.revenue for o in frontier])
    profit = np.array([o.profit for o in frontier])
    assert len(frontier) == 15
    assert (np.diff(revenue) > 0).all()
    assert (np.diff(profit) < 0).all()
    assert profit[0] == pytest.approx(strategies["Oracle"].realized.profit, rel=1e-6)
    for o in frontier:
        assert all(check_constraints(o.prices, cfg.elasticity, cfg).values())
