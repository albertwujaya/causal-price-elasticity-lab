# CLAUDE.md

## Project Overview
**Causal Price Elasticity & Multi-Product Profit Optimization Lab** (`causal-price-elasticity-lab`) is a pure data science and econometrics project. It demonstrates why naive OLS fails under price endogeneity, recovers true own- and cross-price elasticities via Instrumental Variables (2SLS) and Double Machine Learning (IV-DML), and converts estimated demand systems into constrained profit-maximizing prices.

## Tech Stack
- **Language:** Python 3.11+
- **Data Manipulation:** Polars (panel construction & feature prep), NumPy, Pandas (at econometric estimator boundaries)
- **Econometrics & ML:** statsmodels, scikit-learn, LightGBM
- **Optimization:** SciPy (`scipy.optimize` SLSQP / trust-constr)
- **Visualization & CLI:** Matplotlib, Seaborn, Typer, PyYAML
- **Testing & Quality:** pytest, ruff

## Mathematical & Statistical Contracts
1. **Multi-Product Log-Log Demand System:**
   For each product $i \in \{1, \dots, N\}$ at store-week $(s, t)$:
   $$\ln Q_{ist} = \alpha_i + \sum_{j=1}^{N} \varepsilon_{ij} \ln P_{jst} + g_i(X_{st}) + u_{ist}$$
   where $\varepsilon_{ii} < 0$ (own-price elasticity), $\varepsilon_{ij} > 0$ for substitutes (cross-price elasticity), $g_i(X_{st})$ captures nonlinear seasonality/competitor/traffic confounders, and $u_{ist}$ is an unobserved demand shock.
2. **Explicit Endogeneity in Synthetic DGP:**
   Observed prices $P_{jst}$ must depend on both exogenous wholesale cost shocks $Z_{jst}$ (valid instruments) and the unobserved demand shock $u_{ist}$ (creating upward bias in naive OLS).
3. **Mandatory Identification Diagnostics:**
   - Every 2SLS run must report **First-Stage F-statistics** (flag weak instruments if $F < 10$) and the **Wu-Hausman endogeneity test** p-value.
   - DML / IV-DML must strictly use **K-fold cross-fitting** (out-of-fold nuisance residuals) — never in-sample residualization.
4. **Constrained Profit Optimization:**
   Maximize $\sum_i (p_i - c_i) \hat{Q}_i(\mathbf{p})$ subject to:
   - Minimum gross margin floor per SKU,
   - Maximum allowed percentage price change relative to baseline ($\pm \delta\%$),
   - Per-product or aggregate inventory capacity limits.
   Every optimizer output must be programmatically checked for constraint satisfaction.
5. **Reproducibility & Clean Separation:**
   All DGP, estimation, optimization, and plotting code lives inside `src/pricing_lab/`. All randomness flows from `random_seed` in `configs/experiment.yaml`.

## Common Commands
- **Install:** `pip install -e ".[dev]"`
- **Generate synthetic market panel:** `python -m pricing_lab.cli generate --config configs/experiment.yaml`
- **Run econometric estimators & diagnostics:** `python -m pricing_lab.cli estimate --config configs/experiment.yaml`
- **Run profit optimization & efficient frontier:** `python -m pricing_lab.cli optimize --config configs/experiment.yaml`
- **Run full pipeline & report:** `python -m pricing_lab.cli report --config configs/experiment.yaml`
- **Test & lint:** `pytest -v && ruff check .`

## Verification Standard
Never mark a task complete until `pytest -v` and `ruff check .` pass with zero errors and `reports/pricing_analysis.md` accurately reflects the computed metrics.
