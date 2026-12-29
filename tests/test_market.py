from dataclasses import replace

import numpy as np
import polars as pl
import pytest

from pricing_lab.dgp.loader import load_panel
from pricing_lab.estimators.base import build_design


def test_panel_shape_and_no_latent_shock(cfg, market):
    panel, _ = market
    assert panel.height == cfg.market.n_stores * cfg.market.n_weeks * len(cfg.products)
    assert panel.columns == [
        "store_id", "week", "product_id", "price", "quantity", "wholesale_cost",
        "competitor_promo", "traffic_index",
    ]


def test_prices_are_endogenous_and_instruments_are_not(cfg, market):
    panel, u = market
    d = build_design(panel, cfg.products)
    for i in range(len(cfg.products)):
        shock = u[:, :, i].ravel()
        assert np.corrcoef(d.ln_p[:, i], shock)[0, 1] > 0.3
        assert abs(np.corrcoef(d.ln_z[:, i], shock)[0, 1]) < 0.04
        assert np.corrcoef(d.ln_p[:, i], d.ln_z[:, i])[0, 1] > 0.3


@pytest.mark.parametrize("suffix", [".parquet", ".csv"])
def test_loader_round_trip_ignores_row_order_and_extras(cfg, market, tmp_path, suffix):
    panel, _ = market
    path = tmp_path / f"panel{suffix}"
    messy = panel.sample(fraction=1.0, shuffle=True, seed=0).with_columns(extra=pl.lit("x"))
    messy.write_parquet(path) if suffix == ".parquet" else messy.write_csv(path)
    loaded = build_design(load_panel(path, cfg.products), cfg.products)
    original = build_design(panel, cfg.products)
    np.testing.assert_allclose(loaded.ln_q, original.ln_q)
    np.testing.assert_allclose(loaded.controls, original.controls)


@pytest.mark.parametrize(
    ("corrupt", "message"),
    [
        (lambda p: p.drop("price"), "missing columns"),
        (lambda p: p.with_columns(quantity=pl.lit(0.0)), "strictly positive"),
        (lambda p: p.with_columns(price=pl.lit(None, pl.Float64)), "null"),
        (lambda p: p.with_columns(competitor_promo=pl.lit(float("nan"))), "null or non-finite"),
        (lambda p: pl.concat([p, p.head(1)]), "duplicate"),
        (lambda p: p.slice(1), "all products"),
        (lambda p: p.with_columns(product_id=pl.lit("tea")), "no rows"),
    ],
)
def test_loader_rejects_bad_panels(cfg, market, tmp_path, corrupt, message):
    path = tmp_path / "bad.parquet"
    corrupt(market[0]).write_parquet(path)
    with pytest.raises(ValueError, match=message):
        load_panel(path, cfg.products)


def test_config_rejects_wrong_signs(cfg):
    with pytest.raises(ValueError, match="negative"):
        replace(cfg, elasticity=-cfg.elasticity)
