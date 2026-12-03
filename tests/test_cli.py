from typer.testing import CliRunner

from dqdiff import __version__
from dqdiff.cli import app


def test_version_flag():
    result = CliRunner().invoke(app, ["--version"])

    assert result.exit_code == 0
    assert result.stdout.strip() == f"dqdiff {__version__}"
