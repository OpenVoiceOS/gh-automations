"""The changelog job of publish-alpha.yml: generator 1.16.2 first, and the pinned newer one only when it fails.

The run block of the second step is executed under bash with a stub in place of the gem."""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

import pytest

yaml = pytest.importorskip("yaml")

WORKFLOW = Path(__file__).resolve().parent.parent / ".github/workflows/publish-alpha.yml"
STEPS = yaml.safe_load(WORKFLOW.read_text())["jobs"]["update_changelog"]["steps"]
FIRST, SECOND = (next(s for s in STEPS if s.get("name") == name)
                 for name in ("Generate Changelog", "Generate Changelog with a newer generator"))

GEM = """#!/usr/bin/env bash
echo "$@" > "$GEM_HOME/../installed"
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
              "MAX_ISSUES": "50", "BASE": "", "SINCE_TAG": "", "BRANCH": "dev", "GENERATOR_VERSION": SECOND["env"]["GENERATOR_VERSION"]}
    return subprocess.run(["bash", "-e", "-c", SECOND["run"]], capture_output=True, text=True, cwd=tmp_path,
                          env={**values, **env, "PATH": f"{stubs}:{os.environ['PATH']}", "RUNNER_TEMP": str(tmp_path)})


def test_the_second_generator_runs_only_after_a_failure():
    assert FIRST["continue-on-error"] is True
    assert SECOND["if"] == f"steps.{FIRST['id']}.outcome == 'failure'"


def test_the_job_fails_when_both_generators_fail(tmp_path):
    assert "continue-on-error" not in SECOND
    assert run(tmp_path, STUB_EXIT="1").returncode == 1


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
