"""Estimation and pricing steps shared by the CLI, the report and the tests."""

from dataclasses import dataclass

import numpy as np
import polars as pl

from pricing_lab.config import Config
from pricing_lab.estimators.base import Estimate, build_design
from pricing_lab.estimators.dml import fit_iv_dml
from pricing_lab.estimators.iv_2sls import fit_2sls
from pricing_lab.estimators.ols import fit_ols
from pricing_lab.optimization.profit import (
    Outcome,
    check_constraints,
    efficient_frontier,
    evaluate,
    optimize_prices,
)


@dataclass(frozen=True)
class Strategy:
    name: str
    planned: Outcome  # under the demand system the prices were optimized on
    realized: Outcome  # the same prices under the true demand system
    checks: dict[str, bool]


def run_estimators(cfg: Config, panel: pl.DataFrame) -> list[Estimate]:
    design = build_design(panel, cfg.products)
    return [fit_ols(design), fit_2sls(design), fit_iv_dml(design, cfg.n_folds, cfg.seed)]


def run_pricing(cfg: Config, estimates: list[Estimate]) -> tuple[list[Strategy], list[Outcome]]:
    """Price under each elasticity matrix, score on true demand, and trace the true frontier."""

    def strategy(name: str, prices: np.ndarray, elasticity: np.ndarray) -> Strategy:
        return Strategy(
            name,
            planned=evaluate(prices, elasticity, cfg),
            realized=evaluate(prices, cfg.elasticity, cfg),
            checks=check_constraints(prices, elasticity, cfg),
        )

    strategies = [strategy("Baseline", cfg.baseline_price, cfg.elasticity)]
    matrices = [(e.name, e.coef) for e in estimates] + [("Oracle", cfg.elasticity)]
    strategies += [strategy(name, optimize_prices(m, cfg), m) for name, m in matrices]
    return strategies, efficient_frontier(cfg.elasticity, cfg)
