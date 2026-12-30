# Causal pricing analysis

Synthetic panel of 100 stores, 156 weeks and 4 products, seed 42. Money is per typical store-week.

## Result

- Prices set from IV-DML elasticities earn **$1,755.16** under true demand, against $1,715.55 from OLS and $1,676.50 at baseline.
- Relying on OLS costs **$39.61** per store-week (2.26% of the causal profit).
- With the true elasticities the best achievable profit is $1,761.20; IV-DML falls $6.04 short of it.
- OLS own-price elasticities are biased by +1.34 on average; IV-DML by +0.00.

## Elasticity recovery

Prices rise with the unobserved demand shock, so OLS mistakes demand-driven price increases for weak price sensitivity. 2SLS and IV-DML use only the price variation caused by wholesale costs.

| Estimator | Accuracy | Mean bias | Own-price bias | MAE | RMSE | 95% CI coverage |
| --- | --- | --- | --- | --- | --- | --- |
| OLS | 44.4% | +0.420 | +1.342 | 0.420 | 0.678 | 0% |
| 2SLS | 95.5% | -0.003 | +0.010 | 0.034 | 0.040 | 88% |
| IV-DML | 96.1% | -0.006 | +0.004 | 0.030 | 0.033 | 94% |

Accuracy is 100% minus the total absolute error as a share of the total absolute true elasticity. Coverage is the share of 16 intervals from one simulated dataset, so it moves in steps of 6.2% and is a noisy estimate of the true rate.

Own-price elasticities:

| Product | True | OLS | 2SLS | IV-DML |
| --- | --- | --- | --- | --- |
| house_blend | -2.40 | -1.05 | -2.31 | -2.33 |
| dark_roast | -2.20 | -0.88 | -2.20 | -2.21 |
| single_origin | -2.80 | -1.44 | -2.83 | -2.83 |
| cold_brew | -1.60 | -0.27 | -1.61 | -1.61 |

![Estimator comparison](figures/estimator_comparison.png)

![Elasticity heatmaps](figures/elasticity_heatmap.png)

## Identification diagnostics

First-stage F tests instrument strength for each price. Wu-Hausman tests, for each demand equation, whether prices are exogenous given the linear controls; a small p-value rejects OLS. It responds to the demand shock and to nonlinear confounding that linear controls miss.

| Estimator | Product | First-stage F | Weak (F < 10) | Shea partial R² | Wu-Hausman F | Wu-Hausman p |
| --- | --- | --- | --- | --- | --- | --- |
| 2SLS | house_blend | 4,726 | no | 0.570 | 11,529 | <0.0001 |
| 2SLS | dark_roast | 4,629 | no | 0.569 | 11,896 | <0.0001 |
| 2SLS | single_origin | 4,353 | no | 0.553 | 12,157 | <0.0001 |
| 2SLS | cold_brew | 4,464 | no | 0.560 | 11,915 | <0.0001 |
| IV-DML | house_blend | 4,860 | no | 0.567 | n/a | n/a |
| IV-DML | dark_roast | 4,717 | no | 0.563 | n/a | n/a |
| IV-DML | single_origin | 4,474 | no | 0.550 | n/a | n/a |
| IV-DML | cold_brew | 4,553 | no | 0.554 | n/a | n/a |

## Pricing decisions

Prices maximize profit under each estimated demand system, subject to the margin floors, a ±20% price change and the capacity caps. True profit scores the same prices on the true demand system, with sales limited to capacity.

| Prices from | Planned profit | True profit | vs baseline | True revenue |
| --- | --- | --- | --- | --- |
| Baseline | $1,676.50 | $1,676.50 | +0.00% | $2,872.50 |
| OLS | $2,329.17 | $1,715.55 | +2.33% | $2,625.75 |
| 2SLS | $1,764.03 | $1,755.73 | +4.73% | $2,846.46 |
| IV-DML | $1,760.04 | $1,755.16 | +4.69% | $2,845.99 |
| Oracle | $1,761.20 | $1,761.20 | +5.05% | $3,003.53 |

| Prices from | house_blend | dark_roast | single_origin | cold_brew |
| --- | --- | --- | --- | --- |
| Baseline | $8.00 (+0.0%) | $9.50 (+0.0%) | $14.00 (+0.0%) | $4.75 (+0.0%) |
| OLS | $9.60 (+20.0%) | $11.40 (+20.0%) | $16.80 (+20.0%) | $5.70 (+20.0%) |
| 2SLS | $9.60 (+20.0%) | $11.40 (+20.0%) | $12.64 (-9.7%) | $5.70 (+20.0%) |
| IV-DML | $9.60 (+20.0%) | $11.40 (+20.0%) | $12.63 (-9.8%) | $5.70 (+20.0%) |
| Oracle | $7.80 (-2.5%) | $11.40 (+20.0%) | $12.40 (-11.4%) | $5.70 (+20.0%) |

Constraint checks:

| Prices from | Margin floor | Price change | Capacity (planned) | Unmet units under true demand |
| --- | --- | --- | --- | --- |
| Baseline | pass | pass | pass | none |
| OLS | pass | pass | pass | none |
| 2SLS | pass | pass | pass | none |
| IV-DML | pass | pass | pass | single_origin 0.1 |
| Oracle | pass | pass | pass | none |

## Revenue and profit frontier

Maximum profit at each revenue floor under true demand and all pricing constraints.

![Efficient frontier](figures/efficient_frontier.png)

| Point | Revenue | Profit | house_blend | dark_roast | single_origin | cold_brew |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | $3,003.53 | $1,761.20 | $7.80 | $11.40 | $12.40 | $5.70 |
| 2 | $3,020.13 | $1,761.13 | $7.67 | $11.40 | $12.39 | $5.70 |
| 3 | $3,036.73 | $1,760.93 | $7.54 | $11.40 | $12.37 | $5.70 |
| 4 | $3,053.34 | $1,760.58 | $7.43 | $11.40 | $12.35 | $5.70 |
| 5 | $3,069.94 | $1,760.10 | $7.32 | $11.40 | $12.33 | $5.70 |
| 6 | $3,086.54 | $1,755.06 | $7.22 | $11.12 | $12.28 | $5.70 |
| 7 | $3,103.14 | $1,744.50 | $7.14 | $10.54 | $12.17 | $5.70 |
| 8 | $3,119.74 | $1,734.68 | $7.08 | $10.06 | $12.08 | $5.70 |
| 9 | $3,136.34 | $1,725.29 | $7.02 | $9.65 | $12.00 | $5.70 |
| 10 | $3,152.94 | $1,716.12 | $6.96 | $9.29 | $11.93 | $5.70 |
| 11 | $3,169.54 | $1,707.07 | $6.91 | $8.97 | $11.86 | $5.70 |
| 12 | $3,186.15 | $1,698.03 | $6.87 | $8.69 | $11.80 | $5.70 |
| 13 | $3,202.75 | $1,688.94 | $6.83 | $8.42 | $11.74 | $5.70 |
| 14 | $3,219.35 | $1,679.78 | $6.79 | $8.19 | $11.69 | $5.70 |
| 15 | $3,235.95 | $1,670.49 | $6.75 | $7.97 | $11.63 | $5.70 |

## Limits

- The data is simulated. The size of the OLS loss depends on the configured costs, baseline prices and shock sizes, and is not an estimate for any real market.
- Standard errors assume shocks are independent across store-weeks, which holds here by construction. Real panels usually need errors clustered by store.
- Every demand system is anchored to the same known baseline volumes, so the comparison isolates elasticity error.

## All coefficients

| Estimator | Demand | Price | True | Estimate | SE | Bias | In 95% CI |
| --- | --- | --- | --- | --- | --- | --- | --- |
| OLS | house_blend | house_blend | -2.40 | -1.045 | 0.015 | +1.355 | no |
| OLS | house_blend | dark_roast | 0.45 | 0.543 | 0.015 | +0.093 | no |
| OLS | house_blend | single_origin | 0.20 | 0.311 | 0.015 | +0.111 | no |
| OLS | house_blend | cold_brew | 0.15 | 0.248 | 0.015 | +0.098 | no |
| OLS | dark_roast | house_blend | 0.50 | 0.625 | 0.015 | +0.125 | no |
| OLS | dark_roast | dark_roast | -2.20 | -0.882 | 0.015 | +1.318 | no |
| OLS | dark_roast | single_origin | 0.30 | 0.426 | 0.015 | +0.126 | no |
| OLS | dark_roast | cold_brew | 0.15 | 0.256 | 0.015 | +0.106 | no |
| OLS | single_origin | house_blend | 0.25 | 0.375 | 0.015 | +0.125 | no |
| OLS | single_origin | dark_roast | 0.40 | 0.495 | 0.015 | +0.095 | no |
| OLS | single_origin | single_origin | -2.80 | -1.437 | 0.015 | +1.363 | no |
| OLS | single_origin | cold_brew | 0.20 | 0.317 | 0.015 | +0.117 | no |
| OLS | cold_brew | house_blend | 0.20 | 0.327 | 0.015 | +0.127 | no |
| OLS | cold_brew | dark_roast | 0.15 | 0.262 | 0.015 | +0.112 | no |
| OLS | cold_brew | single_origin | 0.15 | 0.272 | 0.015 | +0.122 | no |
| OLS | cold_brew | cold_brew | -1.60 | -0.265 | 0.015 | +1.335 | no |
| 2SLS | house_blend | house_blend | -2.40 | -2.313 | 0.025 | +0.087 | no |
| 2SLS | house_blend | dark_roast | 0.45 | 0.427 | 0.025 | -0.023 | yes |
| 2SLS | house_blend | single_origin | 0.20 | 0.174 | 0.026 | -0.026 | yes |
| 2SLS | house_blend | cold_brew | 0.15 | 0.121 | 0.025 | -0.029 | yes |
| 2SLS | dark_roast | house_blend | 0.50 | 0.540 | 0.026 | +0.040 | yes |
| 2SLS | dark_roast | dark_roast | -2.20 | -2.201 | 0.026 | -0.001 | yes |
| 2SLS | dark_roast | single_origin | 0.30 | 0.287 | 0.026 | -0.013 | yes |
| 2SLS | dark_roast | cold_brew | 0.15 | 0.109 | 0.026 | -0.041 | yes |
| 2SLS | single_origin | house_blend | 0.25 | 0.312 | 0.026 | +0.062 | no |
| 2SLS | single_origin | dark_roast | 0.40 | 0.359 | 0.027 | -0.041 | yes |
| 2SLS | single_origin | single_origin | -2.80 | -2.831 | 0.027 | -0.031 | yes |
| 2SLS | single_origin | cold_brew | 0.20 | 0.165 | 0.027 | -0.035 | yes |
| 2SLS | cold_brew | house_blend | 0.20 | 0.246 | 0.026 | +0.046 | yes |
| 2SLS | cold_brew | dark_roast | 0.15 | 0.157 | 0.026 | +0.007 | yes |
| 2SLS | cold_brew | single_origin | 0.15 | 0.107 | 0.026 | -0.043 | yes |
| 2SLS | cold_brew | cold_brew | -1.60 | -1.613 | 0.026 | -0.013 | yes |
| IV-DML | house_blend | house_blend | -2.40 | -2.328 | 0.024 | +0.072 | no |
| IV-DML | house_blend | dark_roast | 0.45 | 0.417 | 0.024 | -0.033 | yes |
| IV-DML | house_blend | single_origin | 0.20 | 0.169 | 0.024 | -0.031 | yes |
| IV-DML | house_blend | cold_brew | 0.15 | 0.122 | 0.024 | -0.028 | yes |
| IV-DML | dark_roast | house_blend | 0.50 | 0.528 | 0.024 | +0.028 | yes |
| IV-DML | dark_roast | dark_roast | -2.20 | -2.209 | 0.024 | -0.009 | yes |
| IV-DML | dark_roast | single_origin | 0.30 | 0.289 | 0.025 | -0.011 | yes |
| IV-DML | dark_roast | cold_brew | 0.15 | 0.121 | 0.024 | -0.029 | yes |
| IV-DML | single_origin | house_blend | 0.25 | 0.287 | 0.025 | +0.037 | yes |
| IV-DML | single_origin | dark_roast | 0.40 | 0.367 | 0.025 | -0.033 | yes |
| IV-DML | single_origin | single_origin | -2.80 | -2.833 | 0.025 | -0.033 | yes |
| IV-DML | single_origin | cold_brew | 0.20 | 0.170 | 0.025 | -0.030 | yes |
| IV-DML | cold_brew | house_blend | 0.20 | 0.243 | 0.024 | +0.043 | yes |
| IV-DML | cold_brew | dark_roast | 0.15 | 0.158 | 0.024 | +0.008 | yes |
| IV-DML | cold_brew | single_origin | 0.15 | 0.116 | 0.025 | -0.034 | yes |
| IV-DML | cold_brew | cold_brew | -1.60 | -1.614 | 0.025 | -0.014 | yes |
