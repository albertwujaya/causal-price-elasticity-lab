from pathlib import Path

import pytest

from pricing_lab.config import load_config
from pricing_lab.dgp.synthetic_market import generate_market
from pricing_lab.pipeline import run_estimators, run_pricing

CONFIG = Path(__file__).parents[1] / "configs" / "experiment.yaml"


@pytest.fixture(scope="session")
def cfg():
    return load_config(CONFIG)


@pytest.fixture(scope="session")
def market(cfg):
    return generate_market(cfg)


@pytest.fixture(scope="session")
def estimates(cfg, market):
    return {e.name: e for e in run_estimators(cfg, market[0])}


@pytest.fixture(scope="session")
def pricing(cfg, estimates):
    strategies, frontier = run_pricing(cfg, list(estimates.values()))
    return {s.name: s for s in strategies}, frontier
