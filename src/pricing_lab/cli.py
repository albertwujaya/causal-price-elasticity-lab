"""Command line: generate, estimate, optimize, report."""

from pathlib import Path
from typing import Annotated

import polars as pl
import typer

from pricing_lab.config import Config, load_config
from pricing_lab.dgp.loader import load_panel
from pricing_lab.dgp.synthetic_market import generate_market
from pricing_lab.diagnostics.recovery import coefficient_table, recovery_summary
from pricing_lab.pipeline import run_estimators, run_pricing
from pricing_lab.reporting import markdown as md
from pricing_lab.reporting.plots import save_figures

app = typer.Typer(add_completion=False, no_args_is_help=True)
ConfigPath = Annotated[Path, typer.Option("--config", exists=True, dir_okay=False)]


def _generate(cfg: Config) -> pl.DataFrame:
    panel, _ = generate_market(cfg)
    cfg.panel_path.parent.mkdir(parents=True, exist_ok=True)
    panel.write_parquet(cfg.panel_path)
    typer.echo(f"Wrote {panel.height:,} rows to {cfg.panel_path}")
    return panel


def _load(cfg: Config) -> pl.DataFrame:
    if not cfg.panel_path.exists():
        typer.echo(f"{cfg.panel_path} not found: run `generate` first", err=True)
        raise typer.Exit(1)
    return load_panel(cfg.panel_path, cfg.products)


@app.command()
def generate(config: ConfigPath) -> None:
    """Simulate the market panel and save it to Parquet."""
    _generate(load_config(config))


@app.command()
def estimate(config: ConfigPath) -> None:
    """Fit OLS, 2SLS and IV-DML and print recovery and identification diagnostics."""
    cfg = load_config(config)
    estimates = run_estimators(cfg, _load(cfg))
    summary = recovery_summary(coefficient_table(estimates, cfg.elasticity, cfg.products))
    typer.echo(md.recovery_table(summary) + "\n\n" + md.diagnostics_table(estimates, cfg))


@app.command()
def optimize(config: ConfigPath) -> None:
    """Price under each demand system and print true profit and the efficient frontier."""
    cfg = load_config(config)
    strategies, frontier = run_pricing(cfg, run_estimators(cfg, _load(cfg)))
    typer.echo(md.strategy_table(strategies) + "\n\n" + md.price_table(strategies, cfg))
    typer.echo("\n" + md.constraint_table(strategies, cfg) + "\n")
    typer.echo(md.table(["Revenue", "Profit"],
                        [[f"${o.revenue:,.2f}", f"${o.profit:,.2f}"] for o in frontier]))


@app.command()
def report(config: ConfigPath) -> None:
    """Run the full pipeline and write the figures and Markdown report."""
    cfg = load_config(config)
    _generate(cfg)
    estimates = run_estimators(cfg, _load(cfg))
    coefs = coefficient_table(estimates, cfg.elasticity, cfg.products)
    summary = recovery_summary(coefs)
    strategies, frontier = run_pricing(cfg, estimates)
    save_figures(coefs, estimates, strategies, frontier, cfg)
    path = md.write_report(cfg, estimates, coefs, summary, strategies, frontier)
    typer.echo(md.recovery_table(summary) + "\n\n" + md.strategy_table(strategies))
    typer.echo(f"\nWrote {path}")


if __name__ == "__main__":
    app()
