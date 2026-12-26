"""The changelog job of publish-alpha.yml: generator 1.16.2 first, and the pinned newer one only when it fails.

The run blocks are executed under bash with a stub in place of the gem."""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

import pytest

yaml = pytest.importorskip("yaml")

WORKFLOW = Path(__file__).resolve().parent.parent / ".github/workflows/publish-alpha.yml"
STEPS = yaml.safe_load(WORKFLOW.read_text())["jobs"]["update_changelog"]["steps"]
BASE, FIRST, INSTALL, SECOND = (next(s for s in STEPS if s.get("name") == name) for name in (
    "Check the changelog base", "Generate Changelog", "Install a newer generator", "Generate Changelog with a newer generator"))

GEM = """#!/usr/bin/env bash
echo "$@" > "$RUNNER_TEMP/installed"
mkdir -p "$GEM_HOME/bin"
printf '#!/usr/bin/env bash\\nprintf "%%s\\\\n" "$@" > "$RUNNER_TEMP/args"\\nexit "${STUB_EXIT:-0}"\\n' > "$GEM_HOME/bin/github_changelog_generator"
chmod +x "$GEM_HOME/bin/github_changelog_generator"
"""


def run(tmp_path: Path, **env: str) -> subprocess.CompletedProcess:
    stubs = tmp_path / "stubs"
    stubs.mkdir()
    (stubs / "gem").write_text(GEM)
    (stubs / "gem").chmod(0o755)
    values = {"REPOSITORY": "OpenVoiceOS/ovos-core", "OUTPUT": "action/package/CHANGELOG.md", "FUTURE_RELEASE": "1.2.3a4",
              "MAX_ISSUES": "50", "BASE": "", "SINCE_TAG": "", "BRANCH": "dev", **INSTALL["env"]}
    return subprocess.run(["bash", "-e", "-c", INSTALL["run"] + SECOND["run"]], capture_output=True, text=True, cwd=tmp_path,
                          env={**values, **env, "PATH": f"{stubs}:{os.environ['PATH']}", "RUNNER_TEMP": str(tmp_path)})


def test_the_second_generator_runs_only_after_a_failure():
    assert FIRST["continue-on-error"] is True
    assert INSTALL["if"] == SECOND["if"] == f"steps.{FIRST['id']}.outcome == 'failure'"


def test_the_job_fails_when_both_generators_fail(tmp_path):
    assert "continue-on-error" not in {*INSTALL, *SECOND}
    result = run(tmp_path, STUB_EXIT="1")
    assert result.returncode == 1 and "::notice" not in result.stdout


def test_a_notice_names_the_work_of_the_second_generator(tmp_path):
    assert "::notice title=Newer changelog generator::" in run(tmp_path).stdout


def test_no_token_is_in_the_environment_of_the_installation():
    assert list(INSTALL["env"]) == ["GENERATOR_VERSION"]
    assert "gem install" not in SECOND["run"]


@pytest.mark.parametrize("present, code", [(True, 0), (False, 1)])
def test_an_absent_base_file_stops_the_job_before_the_generators(tmp_path, present, code):
    assert STEPS.index(BASE) < STEPS.index(FIRST)
    assert BASE["if"] == "inputs.changelog_base != ''"
    assert BASE["env"] == {"BASE": "action/package/${{ inputs.changelog_base }}"}
    if present:
        (tmp_path / "HISTORY.md").write_text("# Changelog")
    result = subprocess.run(["bash", "-e", "-c", BASE["run"]], capture_output=True, text=True, cwd=tmp_path,
                            env={"PATH": os.environ["PATH"], "BASE": "HISTORY.md"})
    assert result.returncode == code and ("::error" in result.stdout) is not present


def test_the_newer_generator_is_pinned(tmp_path):
    assert run(tmp_path).returncode == 0
    assert (tmp_path / "installed").read_text().split() == ["install", "--no-document", "github_changelog_generator", "--version", "1.23.0"]


def test_the_options_of_a_repository_with_no_release_and_no_base(tmp_path):
    run(tmp_path)
    assert (tmp_path / "args").read_text().split() == [
        "--user", "OpenVoiceOS", "--project", "ovos-core", "--output", "action/package/CHANGELOG.md",
        "--future-release", "1.2.3a4", "--max-issues", "50", "--release-branch", "dev"]


@pytest.mark.parametrize("env, tail", [({"BASE": "action/package/HISTORY.md"}, ["--base", "action/package/HISTORY.md"]),
                                       ({"SINCE_TAG": "1.2.0"}, ["--since-tag", "1.2.0"])])
def test_a_base_file_or_a_release_is_passed_on(tmp_path, env, tail):
    run(tmp_path, **env)
    assert (tmp_path / "args").read_text().split()[-2:] == tail


def test_both_generators_get_the_same_base_and_tag():
    assert SECOND["env"]["BASE"] == FIRST["with"]["base"]
    assert SECOND["env"]["SINCE_TAG"] == FIRST["with"]["sinceTag"]
