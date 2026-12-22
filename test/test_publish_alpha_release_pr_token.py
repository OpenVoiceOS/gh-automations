"""The release PR of publish-alpha.yml is opened with the release App's token.

GitHub holds the pull_request runs of a PR that GITHUB_TOKEN opened until a
person approves them. The step runs here under bash with a stub `gh` that
records the token of each call."""

from __future__ import annotations

import os
import re
import subprocess
from pathlib import Path

import pytest

yaml = pytest.importorskip("yaml")

WORKFLOW = Path(__file__).resolve().parent.parent / ".github/workflows/publish-alpha.yml"
GH_STUB = """#!/usr/bin/env bash
echo "${GH_TOKEN:-$GITHUB_TOKEN} $1 $2" >> "$GH_LOG"
if [ "$1 $2" = "pr list" ] && [[ "$*" == *headRefName* ]]; then echo 7; fi
"""


def git(cwd, *args):
    subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", *args],
                   cwd=cwd, check=True, capture_output=True)


def render(text, values):
    """Fill in ${{ }}: the first non-empty operand of an `a || b` expression."""
    def value(match):
        operands = [values.get(o.strip(), "") for o in match.group(1).split("||")]
        return next((o for o in operands if o), "")
    return re.sub(r"\$\{\{(.*?)\}\}", value, str(text))


def gh_calls(tmp_path, app_token):
    """Run the step and return {gh subcommand: token used}."""
    steps = yaml.safe_load(WORKFLOW.read_text())["jobs"]["propose_release"]["steps"]
    step = next(s for s in steps if s["name"].startswith("Open Pull Request"))
    values = {
        "secrets.GITHUB_TOKEN": "workflow-token",
        "steps.app-token.outputs.token": app_token,
        "needs.bump_version.outputs.version": "1.0.0a1",
        "inputs.base_branch": "master",
        "github.repository": "org/repo",
    }
    repo, stub, log = tmp_path / "repo", tmp_path / "bin", tmp_path / "gh.log"
    git(tmp_path, "init", "-q", "--bare", "-b", "master", "remote.git")
    git(tmp_path, "init", "-q", "-b", "master", "repo")
    git(repo, "remote", "add", "origin", str(tmp_path / "remote.git"))
    git(repo, "commit", "-q", "--allow-empty", "-m", "base")
    git(repo, "push", "-q", "origin", "master")
    git(repo, "commit", "-q", "--allow-empty", "-m", "bump")
    stub.mkdir()
    (stub / "gh").write_text(GH_STUB)
    (stub / "gh").chmod(0o755)
    env = {k: v for k, v in os.environ.items() if k not in ("GH_TOKEN", "GITHUB_TOKEN")}
    env |= {k: render(v, values) for k, v in step["env"].items()}
    env |= {"PATH": f"{stub}:{os.environ['PATH']}", "GH_LOG": str(log)}
    subprocess.run(["bash", "-eo", "pipefail", "-c", render(step["run"], values)],
                   cwd=repo, env=env, check=True)
    return {call: token for token, call in
            (line.split(" ", 1) for line in log.read_text().splitlines())}


@pytest.mark.xfail(strict=True, reason="gh-automations#188")
def test_release_pr_is_opened_with_the_app_token(tmp_path):
    assert gh_calls(tmp_path, app_token="app-token") == {
        "pr list": "workflow-token",
        "pr close": "workflow-token",
        "pr create": "app-token",
    }


def test_release_pr_falls_back_to_the_workflow_token(tmp_path):
    assert set(gh_calls(tmp_path, app_token="").values()) == {"workflow-token"}
