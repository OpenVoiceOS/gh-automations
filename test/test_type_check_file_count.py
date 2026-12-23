"""
A green Type Check must prove that mypy read a file.

The job tells three results apart: mypy named the number of source files it
read; an error in the code stopped mypy before it could name one; or mypy
found nothing to check. The last one always fails the job. These tests run the
scripts of the workflow on the output that mypy 2.5.0 writes.
"""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

import pytest

try:
    import yaml
except ImportError:
    pytest.skip("PyYAML not installed — skipping type check tests", allow_module_level=True)


WORKFLOWS_DIR = Path(__file__).parent.parent / ".github" / "workflows"
MYPY_LOG = "/tmp/mypy-human.txt"
SECTION = "/tmp/type-check-section.md"


def _steps(workflow: str, job: str) -> dict[str, dict]:
    data = yaml.safe_load((WORKFLOWS_DIR / workflow).read_text(encoding="utf-8"))
    return {step["name"]: step for step in data["jobs"][job]["steps"]}


STEPS = _steps("type-check.yml", "type_check")
NO_FILES_STEP = "Fail job if mypy checked no files"

COUNTED = {
    "one file": ("Success: no issues found in 1 source file\n", "1"),
    "many files": ("Success: no issues found in 12 source files\n", "12"),
    "type error": (
        'm.py:1:10: error: Incompatible types in assignment (expression has type "str", '
        'variable has type "int")  [assignment]\nFound 1 error in 1 file (checked 2 source files)\n', "2"),
}
STOPPED = {
    "syntax error": "s.py:2:2: error: Unexpected EOF while parsing  [syntax]\n"
                    "Found 1 error in 1 file (errors prevented further checking)\n",
    "duplicate module": 'b/mod.py: error: Duplicate module named "mod" (also at "./a/mod.py")\n'
                        "b/mod.py: note: Common resolutions include:\n"
                        "Found 1 error in 1 file (errors prevented further checking)\n",
}
NOTHING = {
    "no output": "",
    "no python file": "There are no .py[i] files in directory '.'\n",
    "missing directory": "nope: error: Cannot read file: No such file or directory\n"
                         "Found 1 error in 1 file (errors prevented further checking)\n",
    "missing file": "nope.py: error: Cannot read file: No such file or directory\n"
                    "Found 1 error in 1 file (errors prevented further checking)\n",
    "missing package": "Can't find package 'nopkg'\n",
    "missing module": 'mypy: error: Cannot find module "nomod"\n'
                      "Found 1 error in 1 file (errors prevented further checking)\n",
    "bad argument": "mypy: error: unrecognized arguments: --bogus\n",
}


def _run(step: str, tmp_path: Path, raw: str, **env: str) -> None:
    (tmp_path / "log").write_text(raw)
    script = STEPS[step]["run"].replace(MYPY_LOG, str(tmp_path / "log")).replace(SECTION, str(tmp_path / "section"))
    subprocess.run(["bash", "-e", "-c", script], check=True, env={
        "PATH": f"{Path(sys.executable).parent}:{os.environ['PATH']}",
        "GITHUB_OUTPUT": str(tmp_path / "output"), **env})


def _report(tmp_path: Path, raw: str, outcome: str) -> tuple[dict[str, str], str]:
    """The outputs of the count step, and the comment section made from them."""
    _run("Count the source files mypy read", tmp_path, raw)
    outputs = dict(line.split("=", 1) for line in (tmp_path / "output").read_text().splitlines())
    _run("Format type check section for PR comment", tmp_path, raw, MYPY_OUTCOME=outcome,
         MYPY_FILES=outputs["count"], MYPY_STOPPED=outputs["stopped"])
    return outputs, (tmp_path / "section").read_text()


@pytest.mark.parametrize("raw, count", COUNTED.values(), ids=COUNTED)
def test_the_count_is_read_and_shown(tmp_path: Path, raw: str, count: str) -> None:
    clean = raw.startswith("Success")
    outputs, section = _report(tmp_path, raw, "success" if clean else "failure")
    assert outputs == {"count": count, "stopped": "false"}
    assert section.startswith("✅" if clean else "❌")
    assert f"in {count} source files" in section


@pytest.mark.parametrize("raw", STOPPED.values(), ids=STOPPED)
def test_an_error_that_stops_mypy_is_a_result(tmp_path: Path, raw: str) -> None:
    outputs, section = _report(tmp_path, raw, "failure")
    assert outputs == {"count": "", "stopped": "true"}
    assert section.startswith("❌ **mypy**: 1 error(s) found before the check could start")
    assert raw.splitlines()[0] in section


@pytest.mark.parametrize("raw", NOTHING.values(), ids=NOTHING)
def test_nothing_to_check_is_not_a_result(tmp_path: Path, raw: str) -> None:
    outputs, section = _report(tmp_path, raw, "failure")
    assert outputs == {"count": "", "stopped": "false"}
    assert section.startswith("⚠️ **mypy**: no source file was checked")


def test_only_nothing_to_check_always_fails_the_job() -> None:
    """fail_on_errors gates type errors, not a target that does not exist."""
    assert STEPS[NO_FILES_STEP]["if"] == (
        "${{ steps.mypy_files.outputs.count == '' && steps.mypy_files.outputs.stopped != 'true' }}")
    assert "exit 1" in STEPS[NO_FILES_STEP]["run"]
    assert "inputs.fail_on_errors" in STEPS["Fail job if mypy found errors"]["if"]


def test_the_helper_scripts_are_not_checked() -> None:
    """The default target "." covers the workspace, so the checkout of the
    helper scripts must not be there when mypy runs."""
    names = list(STEPS)
    assert names.index("Run mypy") < names.index("Checkout gh-automations scripts") \
        < names.index("Post type check section to PR comment")


def test_the_human_run_keeps_the_summary_line() -> None:
    """--no-error-summary drops the only line that holds the count. Only the
    JSON run may have it."""
    assert STEPS["Run mypy"]["run"].count("--no-error-summary") == 1


def test_coverage_says_advisory_when_no_minimum_is_set() -> None:
    body = _steps("coverage.yml", "coverage")["Format coverage section for PR comment"]["run"]
    assert "advisory — no minimum set, nothing enforced" in body
    assert '"✅" if total >= 80' not in body, "a tick states a verdict no threshold reached"
