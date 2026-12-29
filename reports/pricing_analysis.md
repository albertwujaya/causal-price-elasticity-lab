# Causal pricing analysis

Synthetic panel of 50 stores, 104 weeks and 4 products, seed 42. Money is per typical store-week.

## Result

- Prices set from IV-DML elasticities earn **$1,757.79** under true demand, against $1,715.55 from OLS and $1,676.50 at baseline.
- Relying on OLS costs **$42.24** per store-week (2.40% of the causal profit).
- With the true elasticities the best achievable profit is $1,761.20; IV-DML falls $3.41 short of it.
- OLS own-price elasticities are biased by +1.33 on average; IV-DML by +0.04.

## Elasticity recovery

Prices rise with the unobserved demand shock, so OLS mistakes demand-driven price increases for weak price sensitivity. 2SLS and IV-DML use only the price variation caused by wholesale costs.

| Estimator | Mean bias | Own-price bias | MAE | RMSE | 95% CI coverage |
| --- | --- | --- | --- | --- | --- |
| OLS | +0.417 | +1.332 | 0.417 | 0.674 | 0% |
| 2SLS | +0.004 | +0.041 | 0.049 | 0.058 | 88% |
| IV-DML | +0.003 | +0.040 | 0.046 | 0.053 | 81% |

Coverage here is the share of 16 intervals from one simulated dataset, so it moves in steps of 6.2% and is a noisy estimate of the true rate.

Own-price elasticities:

| Product | True | OLS | 2SLS | IV-DML |
| --- | --- | --- | --- | --- |
| house_blend | -2.40 | -1.06 | -2.33 | -2.35 |
| dark_roast | -2.20 | -0.89 | -2.19 | -2.18 |
| single_origin | -2.80 | -1.46 | -2.73 | -2.71 |
| cold_brew | -1.60 | -0.26 | -1.59 | -1.60 |

![Estimator comparison](figures/estimator_comparison.png)

![Elasticity heatmaps](figures/elasticity_heatmap.png)

## Identification diagnostics

First-stage F tests instrument strength for each price. Wu-Hausman tests, for each demand equation, whether prices are exogenous given the linear controls; a small p-value rejects OLS. It responds to the demand shock and to nonlinear confounding that linear controls miss.

| Estimator | Product | First-stage F | Weak (F < 10) | Shea partial R² | Wu-Hausman F | Wu-Hausman p |
| --- | --- | --- | --- | --- | --- | --- |
| 2SLS | house_blend | 1,627 | no | 0.582 | 3,858 | <0.0001 |
| 2SLS | dark_roast | 1,584 | no | 0.574 | 3,858 | <0.0001 |
| 2SLS | single_origin | 1,578 | no | 0.575 | 3,797 | <0.0001 |
| 2SLS | cold_brew | 1,516 | no | 0.563 | 4,044 | <0.0001 |
| IV-DML | house_blend | 1,638 | no | 0.571 | n/a | n/a |
| IV-DML | dark_roast | 1,586 | no | 0.562 | n/a | n/a |
| IV-DML | single_origin | 1,614 | no | 0.569 | n/a | n/a |
| IV-DML | cold_brew | 1,520 | no | 0.551 | n/a | n/a |

## Pricing decisions

Prices maximize profit under each estimated demand system, subject to the margin floors, a ±20% price change and the capacity caps. True profit scores the same prices on the true demand system, with sales limited to capacity.

| Prices from | Planned profit | True profit | vs baseline | True revenue |
| --- | --- | --- | --- | --- |
| Baseline | $1,676.50 | $1,676.50 | +0.00% | $2,872.50 |
| OLS | $2,327.61 | $1,715.55 | +2.33% | $2,625.75 |
| 2SLS | $1,770.35 | $1,756.47 | +4.77% | $2,950.13 |
| IV-DML | $1,767.37 | $1,757.79 | +4.85% | $2,986.07 |
| Oracle | $1,761.20 | $1,761.20 | +5.05% | $3,003.53 |

| Prices from | house_blend | dark_roast | single_origin | cold_brew |
| --- | --- | --- | --- | --- |
| Baseline | $8.00 (+0.0%) | $9.50 (+0.0%) | $14.00 (+0.0%) | $4.75 (+0.0%) |
| OLS | $9.60 (+20.0%) | $11.40 (+20.0%) | $16.80 (+20.0%) | $5.70 (+20.0%) |
| 2SLS | $8.22 (+2.8%) | $11.40 (+20.0%) | $12.42 (-11.3%) | $5.70 (+20.0%) |
| IV-DML | $7.91 (-1.2%) | $11.40 (+20.0%) | $12.38 (-11.5%) | $5.70 (+20.0%) |
| Oracle | $7.80 (-2.5%) | $11.40 (+20.0%) | $12.40 (-11.4%) | $5.70 (+20.0%) |

Constraint checks:

| Prices from | Margin floor | Price change | Capacity (planned) | Unmet units under true demand |
| --- | --- | --- | --- | --- |
| Baseline | pass | pass | pass | none |
| OLS | pass | pass | pass | none |
| 2SLS | pass | pass | pass | single_origin 0.7 |
| IV-DML | pass | pass | pass | single_origin 0.6 |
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
| OLS | house_blend | house_blend | -2.40 | -1.065 | 0.026 | +1.335 | no |
| OLS | house_blend | dark_roast | 0.45 | 0.535 | 0.026 | +0.085 | no |
| OLS | house_blend | single_origin | 0.20 | 0.309 | 0.026 | +0.109 | no |
| OLS | house_blend | cold_brew | 0.15 | 0.310 | 0.026 | +0.160 | no |
| OLS | dark_roast | house_blend | 0.50 | 0.616 | 0.025 | +0.116 | no |
| OLS | dark_roast | dark_roast | -2.20 | -0.895 | 0.026 | +1.305 | no |
| OLS | dark_roast | single_origin | 0.30 | 0.403 | 0.026 | +0.103 | no |
| OLS | dark_roast | cold_brew | 0.15 | 0.294 | 0.026 | +0.144 | no |
| OLS | single_origin | house_blend | 0.25 | 0.353 | 0.025 | +0.103 | no |
| OLS | single_origin | dark_roast | 0.40 | 0.475 | 0.026 | +0.075 | no |
| OLS | single_origin | single_origin | -2.80 | -1.456 | 0.026 | +1.344 | no |
| OLS | single_origin | cold_brew | 0.20 | 0.376 | 0.026 | +0.176 | no |
| OLS | cold_brew | house_blend | 0.20 | 0.303 | 0.025 | +0.103 | no |
| OLS | cold_brew | dark_roast | 0.15 | 0.231 | 0.026 | +0.081 | no |
| OLS | cold_brew | single_origin | 0.15 | 0.235 | 0.026 | +0.085 | no |
| OLS | cold_brew | cold_brew | -1.60 | -0.256 | 0.026 | +1.344 | no |
| 2SLS | house_blend | house_blend | -2.40 | -2.330 | 0.043 | +0.070 | yes |
| 2SLS | house_blend | dark_roast | 0.45 | 0.360 | 0.044 | -0.090 | no |
| 2SLS | house_blend | single_origin | 0.20 | 0.162 | 0.043 | -0.038 | yes |
| 2SLS | house_blend | cold_brew | 0.15 | 0.271 | 0.044 | +0.121 | no |
| 2SLS | dark_roast | house_blend | 0.50 | 0.483 | 0.042 | -0.017 | yes |
| 2SLS | dark_roast | dark_roast | -2.20 | -2.192 | 0.044 | +0.008 | yes |
| 2SLS | dark_roast | single_origin | 0.30 | 0.292 | 0.043 | -0.008 | yes |
| 2SLS | dark_roast | cold_brew | 0.15 | 0.211 | 0.045 | +0.061 | yes |
| 2SLS | single_origin | house_blend | 0.25 | 0.215 | 0.043 | -0.035 | yes |
| 2SLS | single_origin | dark_roast | 0.40 | 0.339 | 0.043 | -0.061 | yes |
| 2SLS | single_origin | single_origin | -2.80 | -2.726 | 0.043 | +0.074 | yes |
| 2SLS | single_origin | cold_brew | 0.20 | 0.260 | 0.045 | +0.060 | yes |
| 2SLS | cold_brew | house_blend | 0.20 | 0.216 | 0.043 | +0.016 | yes |
| 2SLS | cold_brew | dark_roast | 0.15 | 0.101 | 0.045 | -0.049 | yes |
| 2SLS | cold_brew | single_origin | 0.15 | 0.087 | 0.044 | -0.063 | yes |
| 2SLS | cold_brew | cold_brew | -1.60 | -1.586 | 0.046 | +0.014 | yes |
| IV-DML | house_blend | house_blend | -2.40 | -2.352 | 0.040 | +0.048 | yes |
| IV-DML | house_blend | dark_roast | 0.45 | 0.366 | 0.041 | -0.084 | no |
| IV-DML | house_blend | single_origin | 0.20 | 0.166 | 0.041 | -0.034 | yes |
| IV-DML | house_blend | cold_brew | 0.15 | 0.241 | 0.041 | +0.091 | no |
| IV-DML | dark_roast | house_blend | 0.50 | 0.486 | 0.039 | -0.014 | yes |
| IV-DML | dark_roast | dark_roast | -2.20 | -2.178 | 0.041 | +0.022 | yes |
| IV-DML | dark_roast | single_origin | 0.30 | 0.288 | 0.040 | -0.012 | yes |
| IV-DML | dark_roast | cold_brew | 0.15 | 0.205 | 0.041 | +0.055 | yes |
| IV-DML | single_origin | house_blend | 0.25 | 0.197 | 0.039 | -0.053 | yes |
| IV-DML | single_origin | dark_roast | 0.40 | 0.348 | 0.040 | -0.052 | yes |
| IV-DML | single_origin | single_origin | -2.80 | -2.709 | 0.040 | +0.091 | no |
| IV-DML | single_origin | cold_brew | 0.20 | 0.265 | 0.041 | +0.065 | yes |
| IV-DML | cold_brew | house_blend | 0.20 | 0.220 | 0.042 | +0.020 | yes |
| IV-DML | cold_brew | dark_roast | 0.15 | 0.103 | 0.042 | -0.047 | yes |
| IV-DML | cold_brew | single_origin | 0.15 | 0.108 | 0.041 | -0.042 | yes |
| IV-DML | cold_brew | cold_brew | -1.60 | -1.600 | 0.043 | +0.000 | yes |
