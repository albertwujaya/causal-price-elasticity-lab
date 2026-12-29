"""Typed, validated view of configs/experiment.yaml."""

from dataclasses import dataclass
from pathlib import Path

import numpy as np
import yaml


@dataclass(frozen=True)
class Market:
    n_stores: int
    n_weeks: int
    demand_shock_sd: float
    demand_shock_corr: float
    price_on_shock: float
    cost_shock_sd: float
    cost_shock_corr: float
    cost_pass_through: float
    price_noise_sd: float


@dataclass(frozen=True)
class Config:
    seed: int
    panel_path: Path
    reports_dir: Path
    products: list[str]
    unit_cost: np.ndarray
    baseline_price: np.ndarray
    baseline_volume: np.ndarray
    capacity: np.ndarray
    margin_floor: np.ndarray
    elasticity: np.ndarray
    market: Market
    n_folds: int
    max_price_change: float
    n_starts: int
    frontier_points: int

    def __post_init__(self):
        n = len(self.products)
        if len(set(self.products)) != n:
            raise ValueError("product ids must be unique")
        if self.elasticity.shape != (n, n):
            raise ValueError(f"elasticity must be {n}x{n}, got {self.elasticity.shape}")
        if (np.diag(self.elasticity) >= 0).any():
            raise ValueError("own-price elasticities (diagonal) must be negative")
        if (self.elasticity[~np.eye(n, dtype=bool)] <= 0).any():
            raise ValueError("cross-price elasticities must be positive for substitutes")
        for name in ("unit_cost", "baseline_price", "baseline_volume", "capacity"):
            if (getattr(self, name) <= 0).any():
                raise ValueError(f"{name} must be positive")
        if ((self.margin_floor < 0) | (self.margin_floor >= 1)).any():
            raise ValueError("margin_floor must be in [0, 1)")
        if not 0 < self.max_price_change < 1:
            raise ValueError("max_price_change must be in (0, 1)")


def load_config(path: str | Path) -> Config:
    raw = yaml.safe_load(Path(path).read_text())

    def column(key: str) -> np.ndarray:
        return np.array([p[key] for p in raw["products"]], dtype=float)

    return Config(
        seed=raw["random_seed"],
        panel_path=Path(raw["paths"]["panel"]),
        reports_dir=Path(raw["paths"]["reports"]),
        products=[p["id"] for p in raw["products"]],
        unit_cost=column("unit_cost"),
        baseline_price=column("baseline_price"),
        baseline_volume=column("baseline_volume"),
        capacity=column("capacity"),
        margin_floor=column("margin_floor"),
        elasticity=np.array(raw["elasticity"], dtype=float),
        market=Market(**raw["market"]),
        n_folds=raw["dml"]["n_folds"],
        **raw["optimization"],
    )
