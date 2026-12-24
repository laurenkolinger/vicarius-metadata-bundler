"""Command-line contract of the metadata_bundler module.

The module has no web page, so this file stands in for the API kit: it runs
``scripts/bundle.py`` as a separate process, the way the desktop runner does,
and checks the start, the refusal of bad input and the contract file.

Run with: python -m pytest -p no:cacheprovider -q tests/test_cli_contract.py
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import yaml

MODULE_DIR = Path(__file__).resolve().parent.parent
SCRIPT = MODULE_DIR / "scripts" / "bundle.py"
TIMEOUT_S = 30


def _run(*args: str) -> subprocess.CompletedProcess:
    """Run bundle.py with ``args`` and return the finished process."""
    return subprocess.run(
        [sys.executable, "-B", str(SCRIPT), *args],
        capture_output=True, text=True, timeout=TIMEOUT_S,
    )


def test_help_starts_and_lists_the_named_flags() -> None:
    """--help exits 0 and names every flag the contract hands the runner."""
    done = _run("--help")
    assert done.returncode == 0
    contract = yaml.safe_load((MODULE_DIR / "module.yaml").read_text())
    for flag in contract["cli"]["flag_map"].values():
        if flag.startswith("--") and flag not in ("--purpose", "--yes"):
            assert flag in done.stdout


def test_missing_required_flags_are_refused() -> None:
    """No arguments: argparse exits 2 and writes nothing to stdout."""
    done = _run()
    assert done.returncode == 2
    assert done.stdout == ""


def test_missing_sidecar_folder_is_refused_cleanly(tmp_path: Path) -> None:
    """A folder that does not exist fails with a message, not a traceback."""
    done = _run("--sidecar-dir", str(tmp_path / "absent"), "--output-dir", str(tmp_path / "out"))
    assert done.returncode != 0
    assert "Traceback" not in done.stderr


def test_unknown_format_is_refused(tmp_path: Path) -> None:
    """--format outside txt, eml or both exits 2."""
    done = _run("--sidecar-dir", str(tmp_path), "--output-dir", str(tmp_path / "o"), "--format", "pdf")
    assert done.returncode == 2


def test_contract_is_version_two_with_no_ports_or_gpu() -> None:
    """module.yaml declares contract 2, a command-line tool with no port and no card."""
    contract = yaml.safe_load((MODULE_DIR / "module.yaml").read_text())
    assert contract["contract"] == 2
    assert contract["ports"] == []
    assert contract["needs"]["gpu"] == "none"
    assert json.dumps(contract["cli"]["flag_map"])
