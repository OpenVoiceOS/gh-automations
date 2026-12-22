"""A manual run of publish-alpha.yml takes its bump from the pull request labels.

A workflow_dispatch event names no pull request, so the bump step reads the
labels of every pull request merged since the last alpha. The step runs here
under bash against a stub `gh` that serves the commit history."""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

yaml = pytest.importorskip("yaml")

ROOT = Path(__file__).resolve().parent.parent
WORKFLOW = ROOT / ".github/workflows/publish-alpha.yml"


def commit(title, *labels, merged=True, base="dev"):
    """A commit on dev, with the pull request that brought it."""
    pr = {"baseRefName": base, "mergeCommit": {"oid": title} if merged else None,
          "labels": {"nodes": [{"name": name} for name in labels]}}
    return {"oid": title, "messageHeadline": title, "associatedPullRequests": {"nodes": [pr]}}


BUMP = commit("Increment Version to 1.2.3a4", merged=False)
STABLE = commit("Increment Version to 1.2.3", merged=False)
FEAT = commit("feat: x (#1)", "feature")
FIX = commit("fix: x (#2)", "fix")
DOCS = commit("docs: x (#3)")
BREAKING = commit("refactor: x (#4)", "breaking")
# an open pull request that holds a commit of dev
OPEN = commit("docs: y", "breaking", merged=False)
RELEASE = commit("Release 1.2.3a4 (#5)", "breaking", base="master")


@pytest.fixture
def bump_part(tmp_path, monkeypatch):
    """Run the bump step; returns (its output, its log, whether it called gh)."""
    stub = tmp_path / "gh"
    stub.write_text('#!/usr/bin/env bash\ntouch "$GH_CALLED"\ncat "$GH_ANSWER"\n')
    stub.chmod(0o755)
    monkeypatch.setenv("PATH", f"{tmp_path}:{Path(sys.executable).parent}:{os.environ['PATH']}")

    def run(commits=None, number="", labels="null"):
        answer, out, called = tmp_path / "answer", tmp_path / "output", tmp_path / "called"
        if commits is not None:  # without an answer `cat` fails, and so does gh
            answer.write_text(json.dumps(
                {"data": {"repository": {"ref": {"target": {"history": {"nodes": commits}}}}}}))
        out.touch()
        steps = yaml.safe_load(WORKFLOW.read_text())["jobs"]["bump_version"]["steps"]
        script = next(s for s in steps if s.get("id") == "version_bump")["run"]
        # the runner fills this expression in before bash sees the script
        script = script.replace("${{ github.event.pull_request.number }}", number)
        result = subprocess.run(["bash", "-e", "-c", script], capture_output=True, text=True, env=dict(
            os.environ, PR_LABELS=labels, PR_NUMBER=number, BRANCH="dev", SCRIPTS=str(ROOT / "scripts"),
            GITHUB_REPOSITORY="org/skill", GITHUB_OUTPUT=str(out), GH_ANSWER=str(answer), GH_CALLED=str(called)))
        assert result.returncode == 0, result.stderr
        return out.read_text().strip(), result.stdout, called.exists()
    return run


@pytest.mark.parametrize("commits, part", [
    ([FEAT, BUMP], "minor"),
    ([FIX, BUMP, FEAT], "build"),
    ([FIX, FEAT, BUMP], "minor"),
    ([BREAKING, FEAT, BUMP], "major"),
    ([DOCS, BUMP, FEAT], "alpha"),
    # nothing new: a manual run still makes an alpha
    ([BUMP, FEAT], "alpha"),
    # a stable release that came back to dev carries no unreleased merge
    ([STABLE, FEAT, BUMP], "minor"),
    ([OPEN, BUMP], "alpha"),
    ([RELEASE, FIX, BUMP], "build"),
])
def test_a_manual_run_takes_the_highest_unreleased_label(bump_part, commits, part):
    assert bump_part(commits)[0] == f"part={part}"


def test_a_merge_event_reads_only_its_own_labels(bump_part):
    part, _, called_gh = bump_part([FEAT, BUMP], number="2", labels='[{"name": "fix"}]')
    assert (part, called_gh) == ("part=build", False)


def test_a_github_error_bumps_the_alpha_and_warns(bump_part):
    part, log, _ = bump_part(commits=None)
    assert part == "part=alpha"
    assert "::warning title=Labels not read::" in log
