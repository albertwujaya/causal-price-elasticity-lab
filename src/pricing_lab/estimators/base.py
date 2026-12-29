"""Shared inputs and outputs of the three elasticity estimators."""

from dataclasses import dataclass

import numpy as np
import pandas as pd
import polars as pl

from pricing_lab.dgp.synthetic_market import WEEKS_PER_YEAR


@dataclass(frozen=True)
class Design:
    """One row per store-week; product-indexed columns follow the configured product order."""

    ln_q: np.ndarray
    ln_p: np.ndarray
    ln_z: np.ndarray  # log wholesale cost: ln Z plus a constant absorbed by the intercept
    controls: np.ndarray  # linear controls: store dummies, annual cycle, trend, promos, traffic
    features: np.ndarray  # raw confounders for tree-based nuisance models


@dataclass(frozen=True)
class Estimate:
    name: str
    coef: np.ndarray  # coef[i, j] = d ln Q_i / d ln P_j
    se: np.ndarray
    diagnostics: pd.DataFrame | None = None  # one row per product


def build_design(panel: pl.DataFrame, products: list[str]) -> Design:
    wide = panel.pivot(
        on="product_id",
        index=["store_id", "week", "traffic_index"],
        values=["price", "quantity", "wholesale_cost", "competitor_promo"],
    ).sort("store_id", "week")
    if wide.height * len(products) != panel.height:
        raise ValueError("traffic_index must be constant within a store-week")

    def block(value: str) -> np.ndarray:
        return wide.select(f"{value}_{p}" for p in products).to_numpy()

    week = wide["week"].to_numpy()
    angle = 2 * np.pi * week / WEEKS_PER_YEAR
    ln_traffic = np.log(wide["traffic_index"].to_numpy())
    promo = block("competitor_promo")
    stores = wide.select("store_id").to_dummies("store_id").to_numpy().astype(float)
    trend = (week - week.mean()) / max(week.std(), 1.0)
    return Design(
        ln_q=np.log(block("quantity")),
        ln_p=np.log(block("price")),
        ln_z=np.log(block("wholesale_cost")),
        controls=np.column_stack(
            [stores, np.sin(angle), np.cos(angle), trend, promo, ln_traffic]
        ),
        features=np.column_stack([week % WEEKS_PER_YEAR, week, promo, ln_traffic]),
    )
