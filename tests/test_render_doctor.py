import json
from typer.testing import CliRunner
from assd.cli import app
from assd.render.superdirt import SuperDirtRenderEngine


def test_render_doctor_reports_expected_keys():
    report = SuperDirtRenderEngine().doctor()
    assert "sclang" in report
    assert "scsynth" in report
    assert "node" in report


def test_render_doctor_cli_outputs_json():
    runner = CliRunner()
    result = runner.invoke(app, ["render-doctor"])
    assert result.exit_code == 0
    data = json.loads(result.stdout)
    assert "sclang" in data
    assert "scsynth" in data
