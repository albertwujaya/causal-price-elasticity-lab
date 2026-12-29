"""Naive log-log OLS with store and time controls. Biased whenever prices respond to u."""

import numpy as np
import statsmodels.api as sm

from pricing_lab.estimators.base import Design, Estimate


def fit_ols(d: Design) -> Estimate:
    n = d.ln_p.shape[1]
    x = np.column_stack([d.ln_p, d.controls])  # the store dummies span the intercept
    fits = [sm.OLS(d.ln_q[:, i], x).fit(cov_type="HC3") for i in range(n)]
    return Estimate(
        "OLS",
        coef=np.array([f.params[:n] for f in fits]),
        se=np.array([f.bse[:n] for f in fits]),
    )
