"""Synthetic store-week-product panel with known elasticities and endogenous prices.

    ln Q_ist = alpha_i + sum_j eps_ij ln P_jst + store_is + g_i(X_st) + u_ist
    ln P_ist = ln p0_i + store_s + pass_through * ln Z_ist + price_on_shock * u_ist + h_i(X_st) + e

u_ist enters both equations, so OLS is biased. ln Z_ist is drawn independently of u and X and
enters demand only through price, so it is a valid instrument. Both u and ln Z are independent
across store-weeks, which is what makes heteroskedasticity-robust standard errors sufficient.
"""

import numpy as np
import polars as pl

from pricing_lab.config import Config

WEEKS_PER_YEAR = 52


def _equicorrelated(rng, sd: float, corr: float, shape: tuple[int, int, int]) -> np.ndarray:
    """Normal draws with a shared factor across the last (product) axis."""
    common = rng.standard_normal((*shape[:2], 1))
    own = rng.standard_normal(shape)
    return sd * (np.sqrt(corr) * common + np.sqrt(1 - corr) * own)


def generate_market(cfg: Config) -> tuple[pl.DataFrame, np.ndarray]:
    """Return (observable long panel, latent demand shocks u with shape store x week x product).

    The shocks are returned separately so that no estimator can ever see them.
    """
    m, n = cfg.market, len(cfg.products)
    shape = (m.n_stores, m.n_weeks, n)
    rng = np.random.default_rng(cfg.seed)

    week = np.arange(m.n_weeks)
    week_of_year = week % WEEKS_PER_YEAR
    phase = np.linspace(0, np.pi / 2, n)
    wave = np.sin(2 * np.pi * week_of_year[:, None] / WEEKS_PER_YEAR + phase)
    holiday = np.exp(-(((week_of_year[:, None] - 49) / 2.5) ** 2))
    season = 0.15 * wave + 0.35 * holiday  # week x product

    competitor_promo = rng.beta(2, 5, shape)
    ln_traffic = (
        rng.normal(0, 0.15, (m.n_stores, 1))
        + 0.5 * season.mean(axis=1)
        + rng.normal(0, 0.15, shape[:2])
    )[..., None]

    g = (
        season
        - 0.9 * competitor_promo**2 * (1 + 0.5 * wave)
        + 0.35 * np.tanh(3 * ln_traffic)
    )
    h = 0.20 * season - 0.08 * competitor_promo + 0.03 * np.tanh(3 * ln_traffic)

    store_demand = rng.normal(0, 0.30, (m.n_stores, 1, 1)) + rng.normal(0, 0.10, (m.n_stores, 1, n))
    store_price = rng.normal(0, 0.04, (m.n_stores, 1, 1))

    u = _equicorrelated(rng, m.demand_shock_sd, m.demand_shock_corr, shape)
    ln_z = _equicorrelated(rng, m.cost_shock_sd, m.cost_shock_corr, shape)

    ln_price_ratio = (
        store_price
        + m.cost_pass_through * ln_z
        + m.price_on_shock * u
        + h
        + rng.normal(0, m.price_noise_sd, shape)
    )
    # alpha_i is set so that volume equals baseline_volume at baseline prices with g = u = 0.
    ln_quantity = (
        np.log(cfg.baseline_volume) + ln_price_ratio @ cfg.elasticity.T + store_demand + g + u
    )

    store_idx, week_idx, product_idx = (a.ravel() for a in np.indices(shape))
    panel = pl.DataFrame(
        {
            "store_id": store_idx,
            "week": week_idx,
            "product_id": np.array(cfg.products)[product_idx],
            "price": (cfg.baseline_price * np.exp(ln_price_ratio)).ravel(),
            "quantity": np.exp(ln_quantity).ravel(),
            "wholesale_cost": (cfg.unit_cost * np.exp(ln_z)).ravel(),
            "competitor_promo": competitor_promo.ravel(),
            "traffic_index": np.broadcast_to(np.exp(ln_traffic), shape).ravel(),
        }
    )
    return panel, u
