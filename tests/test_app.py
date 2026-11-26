import os
import subprocess
import sys

import pytest

from centro import __version__
from centro.app import parse_args


def run_centro(*args: str) -> subprocess.CompletedProcess:
    env = {**os.environ, "QT_QPA_PLATFORM": "offscreen"}
    return subprocess.run(
        [sys.executable, "-m", "centro", *args], capture_output=True, text=True, env=env, timeout=60
    )


def test_version_flag():
    result = run_centro("--version")
    assert result.returncode == 0
    assert __version__ in result.stdout


def test_parse_args_defaults():
    args = parse_args([])
    assert not args.windowed and not args.smoke_test


@pytest.mark.filterwarnings("ignore")
def test_ui_starts_and_exits_headless():
    result = run_centro("--windowed", "--smoke-test")
    assert result.returncode == 0, result.stderr
