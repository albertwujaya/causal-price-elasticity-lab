"""Compare estimated elasticity matrices with the ground truth."""

import numpy as np
import pandas as pd

from pricing_lab.estimators.base import Estimate

Z_95 = 1.959964


def coefficient_table(
    estimates: list[Estimate], truth: np.ndarray, products: list[str]
) -> pd.DataFrame:
    """One row per estimator and (demand, price) pair."""
    rows = [
        {
            "estimator": est.name,
            "demand": products[i],
            "price": products[j],
            "own": i == j,
            "true": truth[i, j],
            "estimate": est.coef[i, j],
            "se": est.se[i, j],
        }
        for est in estimates
        for i, j in np.ndindex(truth.shape)
    ]
    df = pd.DataFrame(rows)
    df["bias"] = df["estimate"] - df["true"]
    df["covered"] = df["bias"].abs() <= Z_95 * df["se"]
    return df


def recovery_summary(coefs: pd.DataFrame) -> pd.DataFrame:
    """Accuracy, bias, MAE, RMSE and 95% CI coverage per estimator.

    Accuracy is 1 - sum|estimate - true| / sum|true| over the whole elasticity matrix.
    """
    return pd.DataFrame(
        {
            name: {
                "accuracy": 1 - g["bias"].abs().sum() / g["true"].abs().sum(),
                "bias": g["bias"].mean(),
                "own_bias": g.loc[g["own"], "bias"].mean(),
                "mae": g["bias"].abs().mean(),
                "rmse": np.sqrt((g["bias"] ** 2).mean()),
                "coverage": g["covered"].mean(),
            }
            for name, g in coefs.groupby("estimator", sort=False)
        }
    ).T
