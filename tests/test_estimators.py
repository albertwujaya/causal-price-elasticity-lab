from dataclasses import replace

import numpy as np
import pytest
from statsmodels.sandbox.regression.gmm import IV2SLS

from pricing_lab.dgp.synthetic_market import generate_market
from pricing_lab.diagnostics.recovery import Z_95, coefficient_table, recovery_summary
from pricing_lab.estimators.base import build_design
from pricing_lab.estimators.dml import cross_fit_residuals
from pricing_lab.estimators.iv_2sls import fit_2sls, wu_hausman


@pytest.fixture(scope="module")
def summary(cfg, estimates):
    return recovery_summary(
        coefficient_table(list(estimates.values()), cfg.elasticity, cfg.products)
    )


def test_identification_diagnostics(estimates):
    for name in ("2SLS", "IV-DML"):
        diag = estimates[name].diagnostics
        assert (diag["first_stage_f"] > 10).all()
        assert not diag["weak_instrument"].any()
        assert diag["shea_partial_r2"].between(0.1, 1).all()
    assert (estimates["2SLS"].diagnostics["wu_hausman_p"] < 0.001).all()


def test_weak_instruments_are_flagged(cfg):
    weak = replace(cfg, market=replace(cfg.market, cost_pass_through=0.0))
    est = fit_2sls(build_design(generate_market(weak)[0], cfg.products))
    assert est.diagnostics["weak_instrument"].all()


@pytest.mark.parametrize(("price_on_shock", "rejects"), [(0.0, False), (0.5, True)])
def test_wu_hausman_separates_exogenous_from_endogenous(price_on_shock, rejects):
    """Bare simulation: in the full DGP, omitted nonlinear confounders also trigger rejection."""
    rng = np.random.default_rng(0)
    z, u, noise = rng.standard_normal((3, 2000, 1))
    p = z + price_on_shock * u + noise
    _, p_value = wu_hausman(-2 * p + u, p, z, dof=1999)
    assert (p_value[0] < 0.01) == rejects


def test_ols_fails_recovery(cfg, estimates, summary):
    own_bias = np.diag(estimates["OLS"].coef - cfg.elasticity)
    assert (own_bias > 0.5).all()
    assert summary.loc["OLS", "coverage"] < 0.5
    assert summary.loc["OLS", "accuracy"] < 0.6


@pytest.mark.parametrize("name", ["2SLS", "IV-DML"])
def test_causal_estimators_recover_truth(cfg, estimates, summary, name):
    assert np.abs(estimates[name].coef - cfg.elasticity).max() < 0.20
    assert summary.loc[name, "accuracy"] >= 0.95
    assert summary.loc[name, "rmse"] < 0.05
    assert abs(summary.loc[name, "bias"]) < 0.03
    assert summary.loc[name, "rmse"] < summary.loc["OLS", "rmse"] / 5


def test_accuracy_target_holds_on_other_seeds(cfg):
    """Guards against the configured seed merely being a lucky draw."""
    for seed in range(200, 210):
        panel, _ = generate_market(replace(cfg, seed=seed))
        est = fit_2sls(build_design(panel, cfg.products))
        error = np.abs(est.coef - cfg.elasticity).sum() / np.abs(cfg.elasticity).sum()
        assert 1 - error >= 0.95, seed


def test_2sls_matches_statsmodels(cfg, market, estimates):
    d = build_design(market[0], cfg.products)
    x = np.column_stack([d.ln_p, d.controls])
    z = np.column_stack([d.ln_z, d.controls])
    reference = IV2SLS(d.ln_q[:, 0], x, z).fit()
    np.testing.assert_allclose(estimates["2SLS"].coef[0], reference.params[:4], atol=1e-6)


def test_2sls_confidence_intervals_are_calibrated(cfg):
    """Coverage over repeated samples; a single dataset is too noisy to judge it."""
    small = replace(cfg, market=replace(cfg.market, n_stores=20, n_weeks=52))
    covered = []
    for seed in range(60):
        panel, _ = generate_market(replace(small, seed=seed))
        est = fit_2sls(build_design(panel, cfg.products))
        covered.append(np.abs(est.coef - cfg.elasticity) <= Z_95 * est.se)
    assert 0.92 < np.mean(covered) < 0.98


def test_nuisance_residuals_are_out_of_fold():
    """On pure noise, in-sample residuals shrink below the target's variance; OOF ones cannot."""
    rng = np.random.default_rng(0)
    y, x = rng.standard_normal((1000, 2)), rng.standard_normal((1000, 5))
    resid = cross_fit_residuals(y, x, x, n_folds=5, seed=0)
    assert (resid.var(axis=0) > y.var(axis=0)).all()
