"""The steps of known-misroutes.yml, run under bash with stubs for ovoscope and pytest."""
import json
import os
import subprocess
from pathlib import Path

import pytest

yaml = pytest.importorskip("yaml")

WORKFLOW = yaml.safe_load(
    (Path(__file__).parents[1] / ".github/workflows/known-misroutes.yml").read_text())
ROW = "  closed: me/skill#7: t.py::test_row[a] 'rain 100%'"


def run_step(tmp_path, job, step_id, stubs=None, **env):
    """Exit code, stdout and the step outputs."""
    script, = (s["run"] for s in WORKFLOW["jobs"][job]["steps"] if s.get("id") == step_id)
    assert "${{" not in script
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir(exist_ok=True)
    for name, body in (stubs or {}).items():
        (bin_dir / name).write_text(f"#!/bin/bash\n{body}\n")
        (bin_dir / name).chmod(0o755)
    output = tmp_path / "output"
    output.write_text("")
    done = subprocess.run(
        ["bash", "--noprofile", "--norc", "-eo", "pipefail", "-c", script], cwd=tmp_path, capture_output=True, text=True,
        env={**os.environ, "PATH": f"{bin_dir}:{os.environ['PATH']}", "RUNNER_TEMP": str(tmp_path),
             "GITHUB_OUTPUT": str(output), "GITHUB_STEP_SUMMARY": str(tmp_path / "summary"),
             "LIST": "list.json", **env})
    return done.returncode, done.stdout, dict(
        line.split("=", 1) for line in output.read_text().splitlines())


def test_no_list_is_a_pass(tmp_path):
    code, out, outputs = run_step(tmp_path, "check", "list")
    assert (code, outputs) == (0, {"status": "none"})
    assert "::notice" in out


@pytest.mark.parametrize("text, unstable", [
    ('{"unstable": [{}, {}]}', "2"), ('{"unstable": []}', "0"), ("no json", "0")])
def test_a_list_gives_its_number_of_unstable_rows(tmp_path, text, unstable):
    (tmp_path / "list.json").write_text(text)
    code, _, outputs = run_step(tmp_path, "check", "list")
    assert (code, outputs) == (0, {"unstable": unstable})


@pytest.mark.parametrize("ovoscope, warn_only, code, status, annotation", [
    ("echo '3 of 3 rows have an open issue'", "false", 0, "ok", None),
    (f'echo "{ROW}"; exit 1', "false", 1, "closed",
     "::error title=The issue of a known misroute is closed::me/skill#7: t.py::test_row[a] 'rain 100%25'"),
    (f'echo "{ROW}"; exit 1', "true", 0, "closed",
     "::warning title=The issue of a known misroute is closed::me/skill#7: t.py::test_row[a] 'rain 100%25'"),
    ("echo 'WARNING: GitHub gave no answer' >&2", "false", 0, "ok",
     "::warning title=Issues not checked::GitHub gave no answer"),
    ("exit 2", "true", 2, "unreadable", None),
])
def test_the_check_names_each_row_without_an_open_issue(
        tmp_path, ovoscope, warn_only, code, status, annotation):
    got, out, outputs = run_step(tmp_path, "check", "check", {"ovoscope": ovoscope}, WARN_ONLY=warn_only)
    assert (got, outputs) == (code, {"status": status})
    assert [line for line in out.splitlines() if line.startswith("::")] == ([annotation] if annotation else [])


def _unstable(tmp_path, *runs):
    """Run the `unstable` step on the rows a, b and c, with one outcome list for each run."""
    (tmp_path / "list.json").write_text(json.dumps({"unstable": [
        {"test": f"t.py::test_row[{x}]", "utterance": f"say {x}", "issue": "me/skill#7"} for x in "abc"]}))
    for number, outcomes in enumerate(runs, 1):
        (tmp_path / f"run{number}").write_text(json.dumps(
            [[f"t.py::test_row[{x}]", f"say {x}", right] for x, right in outcomes.items()]))
    stub = 'for ARG; do case "$ARG" in --ovoscope-routing-outcomes=*) OUT=${ARG#*=} ;; esac; done\n' \
           'NUMBER=${OUT##*-}; cp "run${NUMBER%.json}" "$OUT"'
    return run_step(tmp_path, "unstable", "runs", {"python": stub}, RUNS=str(len(runs)))


def test_only_a_row_that_is_right_in_each_run_is_reported(tmp_path):
    # c makes no routing check in the second run
    code, out, outputs = _unstable(
        tmp_path, {"a": True, "b": True, "c": True}, {"a": True, "b": False})
    assert (code, outputs) == (0, {"always_right": "1"})
    assert out.splitlines() == [
        "::notice title=An unstable row routed right in 2 of 2 runs::me/skill#7: t.py::test_row[a] say a"]


def test_a_failed_run_of_the_tests_fails_the_job(tmp_path):
    (tmp_path / "list.json").write_text('{"unstable": [{"test": "t.py::gone"}]}')
    code, _, outputs = run_step(tmp_path, "unstable", "runs", {"python": "exit 4"}, RUNS="2")
    assert (code, outputs) == (4, {})


def test_only_the_check_job_has_the_token():
    with_token = [(job, step.get("id")) for job, body in WORKFLOW["jobs"].items()
                  for step in body["steps"] if "github.token" in str(step)]
    assert with_token == [("check", "check")]
    assert all(body["permissions"] == {"contents": "read"} for body in WORKFLOW["jobs"].values())
