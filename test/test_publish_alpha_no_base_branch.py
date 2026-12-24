"""publish-alpha.yml proposes no release where the base branch does not exist.

The two `propose_release` steps run here under bash, against a local bare remote
and a stub `gh` that records each call."""

from __future__ import annotations

import os
import re
import subprocess
from pathlib import Path

import pytest

yaml = pytest.importorskip("yaml")

WORKFLOW = Path(__file__).resolve().parent.parent / ".github/workflows/publish-alpha.yml"
GH_STUB = """#!/usr/bin/env bash
echo "$1 $2" >> "$GH_LOG"
"""
VALUES = {
    "needs.bump_version.outputs.version": "1.0.0a1",
    "inputs.base_branch": "master",
    "github.repository": "org/repo",
}


def git(cwd, *args):
    return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", *args],
                          cwd=cwd, check=True, capture_output=True, text=True).stdout


def render(text):
    return re.sub(r"\$\{\{(.*?)\}\}",
                  lambda m: VALUES.get(m.group(1).split("||")[0].strip(), ""), str(text))


def propose(tmp_path, branches, remote_url=None):
    """Run both steps; return the last result, the remote branches and gh calls."""
    steps = yaml.safe_load(WORKFLOW.read_text())["jobs"]["propose_release"]["steps"]
    repo, remote = tmp_path / "repo", tmp_path / "remote.git"
    stub, log, env_file = tmp_path / "bin", tmp_path / "gh.log", tmp_path / "env"
    git(tmp_path, "init", "-q", "--bare", "-b", "dev", "remote.git")
    git(tmp_path, "init", "-q", "-b", "dev", "repo")
    git(repo, "remote", "add", "origin", str(remote))
    git(repo, "commit", "-q", "--allow-empty", "-m", "base")
    for branch in branches:
        git(repo, "push", "-q", "origin", f"HEAD:refs/heads/{branch}")
    git(repo, "commit", "-q", "--allow-empty", "-m", "bump")
    if remote_url:
        git(repo, "remote", "set-url", "origin", remote_url)
    stub.mkdir()
    (stub / "gh").write_text(GH_STUB)
    (stub / "gh").chmod(0o755)
    log.touch()
    env_file.touch()
    outputs = []
    for name in ("Create and push release branch", "Open Pull Request"):
        step = next(s for s in steps if s["name"].startswith(name))
        env = dict(os.environ)
        env |= {k: render(v) for k, v in step.get("env", {}).items()}
        env |= dict(line.split("=", 1) for line in env_file.read_text().splitlines())
        env |= {"PATH": f"{stub}:{os.environ['PATH']}", "GH_LOG": str(log),
                "GITHUB_ENV": str(env_file)}
        result = subprocess.run(["bash", "-eo", "pipefail", "-c", render(step["run"])],
                                cwd=repo, env=env, capture_output=True, text=True)
        outputs.append(result.stdout)
        if result.returncode != 0:
            break
    result.stdout = "".join(outputs)
    heads = git(remote, "for-each-ref", "--format=%(refname:short)", "refs/heads")
    return result, heads.split(), log.read_text().splitlines()


@pytest.mark.parametrize("branches", [["dev"], ["dev", "feature/master"]])
def test_no_base_branch_is_a_notice_and_nothing_is_pushed(tmp_path, branches):
    result, heads, calls = propose(tmp_path, branches)
    assert result.returncode == 0, result.stderr
    assert sorted(heads) == sorted(branches)
    assert calls == []
    assert "::notice title=No release proposal::org/repo has no master branch" in result.stdout


def test_with_a_base_branch_the_release_is_proposed(tmp_path):
    result, heads, calls = propose(tmp_path, ["dev", "master"])
    assert result.returncode == 0, result.stderr
    assert "release-1.0.0a1" in heads
    assert "pr create" in calls


def test_a_remote_that_cannot_be_read_fails_the_job(tmp_path):
    result, heads, calls = propose(tmp_path, ["dev", "master"],
                                   remote_url=str(tmp_path / "gone.git"))
    assert result.returncode != 0
    assert "release-1.0.0a1" not in heads
    assert calls == []
