# Causal Price Elasticity Lab

Retailers raise prices when demand is strong. A regression of sales on price then mistakes strong demand for customers who don't mind paying more, and recommends prices that are too high.

This project simulates a four-product coffee market where the true elasticities are known, shows how badly ordinary least squares (OLS) misses them, recovers them with two causal estimators, and measures what the error costs in profit.

## Results

Simulated panel of 100 stores, 156 weeks and 4 products, seed 42. Profit is per typical store-week, scored on the true demand system.

| Prices based on | Elasticity accuracy | Own-price bias | True profit | vs baseline |
| --- | --- | --- | --- | --- |
| Baseline prices | – | – | $1,676.50 | – |
| OLS | 44.4% | +1.34 | $1,715.55 | +2.3% |
| 2SLS | 95.5% | +0.01 | $1,755.73 | +4.7% |
| IV-DML | 96.1% | +0.00 | $1,755.16 | +4.7% |
| True elasticities | 100% | 0 | $1,761.20 | +5.1% |

Accuracy is 100% minus the total absolute error as a share of the total absolute true elasticity.

OLS raises every price to the 20% limit and expects a profit of $2,329. Using it instead of IV-DML costs $39.61 per store-week.

![True and estimated elasticities with 95% confidence intervals](reports/figures/estimator_comparison.png)

![Revenue and profit frontier with baseline, OLS and causal prices](reports/figures/efficient_frontier.png)

The [full report](reports/pricing_analysis.md) has every coefficient, the diagnostics, the constraint checks and the frontier table.

## Method

Demand is log-log, with own- and cross-price elasticities $\varepsilon_{ij}$, nonlinear confounders $g_i(X)$ and an unobserved shock $u$ that also moves prices:

$$\ln Q_{ist} = \alpha_i + \sum_j \varepsilon_{ij} \ln P_{jst} + g_i(X_{st}) + u_{ist}$$

1. **OLS** with store and time controls and HC3 standard errors. Biased, because prices respond to $u$.
2. **2SLS** instruments all four prices with wholesale cost shocks. Reports first-stage F, Shea's partial R² and the Wu-Hausman test.
3. **IV-DML** also removes nonlinear confounding, using Ridge and LightGBM with 5-fold cross-fitting.
4. **Pricing** maximizes profit with multi-start SLSQP, subject to margin floors, a ±20% price change and capacity caps.

## Run it

Requires Python 3.11 or later.

```bash
git clone https://github.com/albertwujaya/causal-price-elasticity-lab.git
cd causal-price-elasticity-lab
python3 -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"

python -m pricing_lab.cli report --config configs/experiment.yaml
```

`report` runs everything and rewrites `reports/`. The steps also run separately as `generate`, `estimate` and `optimize`. Elasticities, costs, constraints and the random seed are set in [`configs/experiment.yaml`](configs/experiment.yaml).

Run the checks with `pytest -v && ruff check .`

## Layout

```
configs/experiment.yaml    scenario, constraints and seed
src/pricing_lab/
  dgp/                     market simulator and panel loader
  estimators/              OLS, 2SLS, IV-DML
  diagnostics/             comparison with the true elasticities
  optimization/            constrained pricing and frontier
  reporting/               figures and Markdown report
tests/
reports/                   generated report and figures
```

## Limits

- The data is simulated. The size of the OLS profit loss depends on the configured costs and baseline prices, and says nothing about a real market.
- Standard errors assume independent store-weeks, which holds here by construction. Real panels usually need clustering by store.
- `load_panel` validates external Parquet and CSV files, but the CLI only runs the simulated panel.

## License

[MIT](LICENSE)
