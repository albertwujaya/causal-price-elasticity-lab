"""Cross-fitted IV double machine learning (partially linear IV, Chernozhukov et al. 2018)."""

import numpy as np
import pandas as pd
from lightgbm import LGBMRegressor
from sklearn.linear_model import Ridge
from sklearn.model_selection import KFold

from pricing_lab.estimators.base import Design, Estimate
from pricing_lab.estimators.iv_2sls import WEAK_INSTRUMENT_F, first_stage, iv_moments


def cross_fit_residuals(
    targets: np.ndarray, controls: np.ndarray, features: np.ndarray, n_folds: int, seed: int
) -> np.ndarray:
    """Out-of-fold residuals of each target column.

    The nuisance model is Ridge (store effects and linear terms) plus LightGBM on Ridge's
    residual (nonlinear g). Both are fitted only on the folds that exclude the predicted rows.
    """
    resid = np.empty_like(targets)
    folds = KFold(n_folds, shuffle=True, random_state=seed)
    for train, test in folds.split(targets):
        ridge = Ridge(alpha=1.0).fit(controls[train], targets[train])
        train_resid = targets[train] - ridge.predict(controls[train])
        resid[test] = targets[test] - ridge.predict(controls[test])
        for j in range(targets.shape[1]):
            trees = LGBMRegressor(
                n_estimators=200,
                learning_rate=0.05,
                num_leaves=15,
                min_child_samples=40,
                random_state=seed,
                n_jobs=1,
                deterministic=True,
                force_row_wise=True,
                verbose=-1,
            ).fit(features[train], train_resid[:, j])
            resid[test, j] -= trees.predict(features[test])
    return resid


def fit_iv_dml(d: Design, n_folds: int, seed: int) -> Estimate:
    targets = np.column_stack([d.ln_q, d.ln_p, d.ln_z])
    q, p, z = np.split(
        cross_fit_residuals(targets, d.controls, d.features, n_folds, seed), 3, axis=1
    )
    coef, se = iv_moments(q, p, z, dof=len(q))
    f_stat, shea = first_stage(p, z, dof=len(q) - p.shape[1])
    diagnostics = pd.DataFrame(
        {
            "first_stage_f": f_stat,
            "weak_instrument": f_stat < WEAK_INSTRUMENT_F,
            "shea_partial_r2": shea,
        }
    )
    return Estimate("IV-DML", coef, se, diagnostics)
