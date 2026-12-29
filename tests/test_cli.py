import yaml
from conftest import CONFIG
from typer.testing import CliRunner

from pricing_lab.cli import app


def _run(tmp_path, *commands):
    raw = yaml.safe_load(CONFIG.read_text())
    raw["market"] |= {"n_stores": 15, "n_weeks": 60}
    raw["paths"] = {"panel": str(tmp_path / "panel.parquet"), "reports": str(tmp_path / "reports")}
    config = tmp_path / "config.yaml"
    config.write_text(yaml.safe_dump(raw))
    return [CliRunner().invoke(app, [c, "--config", str(config)]) for c in commands]


def test_estimate_without_panel_fails_cleanly(tmp_path):
    (result,) = _run(tmp_path, "estimate")
    assert result.exit_code == 1
    assert "run `generate` first" in result.output


def test_stepwise_commands(tmp_path):
    results = _run(tmp_path, "generate", "estimate", "optimize")
    assert [r.exit_code for r in results] == [0, 0, 0]
    assert "Wu-Hausman" in results[1].output
    assert "Oracle" in results[2].output


def test_report_is_byte_identical_across_runs(tmp_path):
    outputs = []
    for name in ("a", "b"):
        root = tmp_path / name
        root.mkdir()
        (result,) = _run(root, "report")
        assert result.exit_code == 0, result.output
        files = sorted(p for p in root.rglob("*") if p.suffix in {".parquet", ".md", ".png"})
        assert len(files) == 5
        outputs.append({p.relative_to(root): p.read_bytes() for p in files})
    assert outputs[0] == outputs[1]
