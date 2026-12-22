"""A documentation-only pull request skips the heavy jobs, and nothing else does.

The conditions and the version list are evaluated here with the values that
GitHub gives them. The decision step runs under bash against a stub `gh`."""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
from pathlib import Path

import pytest

yaml = pytest.importorskip("yaml")

ROOT = Path(__file__).resolve().parent.parent


def jobs(name):
    return yaml.safe_load((ROOT / f".github/workflows/{name}.yml").read_text())["jobs"]


def value(expression, docs_only, versions="[]"):
    """The value of one ${{ }} expression. A skipped changed_files job gives an empty output."""
    python = re.fullmatch(r"\$\{\{ (.*) \}\}", expression)[1]
    for github, own in (("needs.changed_files.outputs.docs_only", "docs_only"), ("inputs.python_versions", "versions"),
                        ("!cancelled()", "True"), ("&&", "and"), ("||", "or")):
        python = python.replace(github, own)
    return eval(python, {"docs_only": docs_only, "versions": versions, "fromJson": json.loads,
                         "toJson": json.dumps, "format": lambda text, item: text.format(item)})


@pytest.mark.parametrize("docs_only, runs", [("true", False), ("false", True), ("", True)])
@pytest.mark.parametrize("name", ["coverage", "ovoscope"])
def test_the_heavy_job_runs_unless_only_documentation_changed(name, docs_only, runs):
    job = jobs(name)[name]
    assert job["needs"] == "changed_files"
    assert value(job["if"], docs_only) is runs


@pytest.mark.parametrize("docs_only, versions", [
    ("true", ["3.10"]), ("false", ["3.10", "3.12"]), ("", ["3.10", "3.12"])])
def test_documentation_builds_on_one_version(docs_only, versions):
    build = jobs("build-tests")
    asked = '["3.10", "3.12"]'
    assert value(build["build_tests"]["if"], docs_only) is True
    assert value(build["build_tests"]["strategy"]["matrix"]["python-version"], docs_only, asked) == versions
    # the report reads the results of the versions that ran
    report = next(s for s in build["post_build_report"]["steps"] if s["name"] == "Format build report")
    assert json.loads(value(report["env"]["PYTHON_VERSIONS"], docs_only, asked)) == versions


@pytest.mark.parametrize("name", ["build-tests", "coverage", "ovoscope"])
def test_the_scripts_come_from_the_ref_of_the_caller(name):
    gate = jobs(name)["changed_files"]
    assert gate["uses"] == "./.github/workflows/changed-files.yml"
    assert gate["with"]["gh_automations_ref"] == "${{ inputs.gh_automations_ref }}"
    # every caller already grants these, and GitHub refuses the whole run for one more
    assert gate["permissions"] == {"contents": "read", "pull-requests": "read"}


@pytest.fixture
def decide(tmp_path):
    def run(files, expected=None):
        (tmp_path / "gh").write_text('#!/usr/bin/env bash\ncat "$GH_ANSWER"\n')
        (tmp_path / "gh").chmod(0o755)
        (tmp_path / "_gh_automations").symlink_to(ROOT)
        answer, out = tmp_path / "answer", tmp_path / "output"
        if files is not None:  # without an answer `cat` fails, and so does gh
            answer.write_text("".join(json.dumps(names) + "\n" for names in files))
        job = jobs("changed-files")["changed_files"]
        assert job["continue-on-error"] is True
        step = next(s for s in job["steps"] if s.get("id") == "decide")
        assert "${{" not in step["run"]
        result = subprocess.run(["bash", "-e", "-c", step["run"]], capture_output=True, text=True, cwd=tmp_path, env=dict(
            os.environ, PATH=f"{tmp_path}:{Path(sys.executable).parent}:{os.environ['PATH']}", PR_NUMBER="7",
            CHANGED_FILES=str(expected or len(files)), GITHUB_REPOSITORY="org/skill", GITHUB_OUTPUT=str(out),
            GH_ANSWER=str(answer)))
        assert result.returncode == 0, result.stderr
        return out.read_text().strip(), result.stdout
    return run


@pytest.mark.parametrize("files, answer", [
    # the lists of ovos-skill-volume#213 (it deletes NEEDS_MANUAL.md) and ovos-stt-plugin-vosk#43
    ([["AGENTS.md"], ["NEEDS_MANUAL.md"], ["README.md"], ["docs/bus-messages.md"], ["docs/index.md"],
      ["docs/voice-commands.md"]], "true"),
    ([["AGENTS.md"], ["README.md"], ["docs/index.md"], ["docs/models.md"], ["docs/python.md"]], "true"),
    ([["README.md"], ["pyproject.toml"]], "false"),
    ([["docs/log.md", "ovos_utils/log.py"]], "false"),
    ([["docs/requirements.txt"]], "false"),
])
def test_the_file_list_decides(decide, files, answer):
    assert decide(files)[0] == f"docs_only={answer}"


def test_a_github_error_runs_everything_and_warns(decide):
    out, log = decide(None, expected=2)
    assert out == "docs_only=false"
    assert "::warning title=Changed files not read::" in log


@pytest.mark.parametrize("docs_only", ["true", ""])
def test_the_build_report_names_the_reason(tmp_path, docs_only):
    report = next(s for s in jobs("build-tests")["post_build_report"]["steps"] if s["name"] == "Format build report")
    results = tmp_path / "results_download"
    results.mkdir()
    (results / "3.10.txt").write_text("success")
    (results / "3.10.summary").write_text("4 passed")
    section = tmp_path / "section.md"
    script = report["run"].replace("/tmp/build-section.md", str(section))
    subprocess.run(["bash", "-e", "-c", script], check=True, cwd=tmp_path, env=dict(
        os.environ, PYTHON_VERSIONS='["3.10"]', DOCS_ONLY=docs_only, TEST_PATH="test"))
    text = section.read_text()
    assert "✅ All versions pass" in text
    assert ("Only documentation changed" in text) is (docs_only == "true")
