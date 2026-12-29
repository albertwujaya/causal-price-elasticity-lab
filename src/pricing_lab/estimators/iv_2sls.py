"""Exactly identified 2SLS: all log-prices instrumented jointly by all log wholesale costs."""

import numpy as np
import pandas as pd
from scipy import stats

from pricing_lab.estimators.base import Design, Estimate

WEAK_INSTRUMENT_F = 10.0


def _residualize(y: np.ndarray, x: np.ndarray) -> np.ndarray:
    return y - x @ np.linalg.lstsq(x, y, rcond=None)[0]


def iv_moments(q: np.ndarray, p: np.ndarray, z: np.ndarray, dof: int):
    """Solve E[z (q_i - p'eps_i)] = 0 per product; return coefficients and robust SEs."""
    jac_inv = np.linalg.inv(z.T @ p)
    coef = (jac_inv @ (z.T @ q)).T
    resid = q - p @ coef.T
    se = []
    for e in resid.T:
        score = z * e[:, None]
        cov = jac_inv @ (score.T @ score) @ jac_inv.T * len(z) / dof
        se.append(np.sqrt(np.diag(cov)))
    return coef, np.array(se)


def first_stage(p: np.ndarray, z: np.ndarray, dof: int) -> tuple[np.ndarray, np.ndarray]:
    """First-stage F of the excluded instruments and Shea's partial R^2, per price.

    Inputs must already be residualized on the controls; `dof` is the residual dof.
    """
    p_hat = p - _residualize(p, z)
    rss = ((p - p_hat) ** 2).sum(axis=0)
    f_stat = ((p_hat**2).sum(axis=0) / z.shape[1]) / (rss / dof)
    # Godfrey (1999): Shea's partial R^2 as a ratio of OLS to 2SLS inverse-moment diagonals.
    shea = np.diag(np.linalg.inv(p.T @ p)) / np.diag(np.linalg.inv(p_hat.T @ p_hat))
    return f_stat, shea


def wu_hausman(q: np.ndarray, p: np.ndarray, z: np.ndarray, dof: int):
    """Regression-based Wu-Hausman F: are the first-stage residuals jointly significant in OLS?"""
    k = p.shape[1]
    v = _residualize(p, z)
    rss_restricted = (_residualize(q, p) ** 2).sum(axis=0)
    rss_full = (_residualize(q, np.column_stack([p, v])) ** 2).sum(axis=0)
    dof_full = dof - k
    f_stat = ((rss_restricted - rss_full) / k) / (rss_full / dof_full)
    return f_stat, stats.f.sf(f_stat, k, dof_full)


def fit_2sls(d: Design) -> Estimate:
    # Frisch-Waugh-Lovell: partialling the controls out of q, p and z leaves 2SLS unchanged.
    q, p, z = (_residualize(a, d.controls) for a in (d.ln_q, d.ln_p, d.ln_z))
    # shortcut: robust to heteroskedasticity only; cluster by store if external data has
    # serially correlated shocks or costs.
    dof = len(q) - np.linalg.matrix_rank(d.controls) - p.shape[1]
    coef, se = iv_moments(q, p, z, dof)
    f_stat, shea = first_stage(p, z, dof)
    wh, wh_p = wu_hausman(q, p, z, dof)
    diagnostics = pd.DataFrame(
        {
            "first_stage_f": f_stat,
            "weak_instrument": f_stat < WEAK_INSTRUMENT_F,
            "shea_partial_r2": shea,
            "wu_hausman_f": wh,
            "wu_hausman_p": wh_p,
        }
    )
    return Estimate("2SLS", coef, se, diagnostics)
