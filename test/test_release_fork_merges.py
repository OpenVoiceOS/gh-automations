"""The merge of a fork pull request gets its alpha.

GitHub gives the release run of a fork a read-only token and no secrets, so the
run fails before the version bump. release-fork-merges.yml finds those merges and
starts release_workflow.yml, and publish-alpha.yml then reads the bump from the
labels of the merged pull requests. The scripts and the bump step run here
against a stub `gh` that serves GitHub's answers and records each call."""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

yaml = pytest.importorskip("yaml")

ROOT = Path(__file__).resolve().parent.parent
WORKFLOWS = ROOT / ".github/workflows"
SCRIPTS = ROOT / "scripts"

GH_STUB = f"""#!{sys.executable}
import json, os, pathlib, sys
args = " ".join(sys.argv[1:])
world = json.loads(pathlib.Path(os.environ["GH_WORLD"]).read_text())
with open(os.environ["GH_LOG"], "a") as log:
    log.write(json.dumps(sys.argv[1:]) + "\\n")
if world.get("down"):
    sys.exit("gh: HTTP 502")
if "/dispatches" in args:
    if world.get("refuse"):
        sys.exit("gh: Workflow does not have 'workflow_dispatch' trigger (HTTP 422)")
elif "/runs?" in args:
    print(json.dumps({{"workflow_runs": world["runs"]}}))
elif "search(type" in args:
    nodes = [{{"isCrossRepository": pr["isCrossRepository"], "repository": {{"nameWithOwner": "org/skill"}}}}
             for c in world["commits"] for pr in c["associatedPullRequests"]["nodes"]]
    print(json.dumps({{"data": {{"search": {{"pageInfo": {{"hasNextPage": False}}, "nodes": nodes}}}}}}))
else:
    history = {{"nodes": world["commits"]}}
    print(json.dumps({{"data": {{"repository": {{"ref": {{"target": {{"history": history}}}}}}}}}}))
"""

FORK_MERGED = "2099-01-01T12:00:00Z"


def commit(title, *prs):
    oid = f"oid of {title}"
    for pr in prs:
        pr.setdefault("mergeCommit", {"oid": oid})
    return {"oid": oid, "messageHeadline": title, "associatedPullRequests": {"nodes": list(prs)}}


def pull(number, *labels, fork=True, merged=FORK_MERGED, **extra):
    return {"number": number, "mergedAt": merged, "isCrossRepository": fork, "headRefOid": f"head{number}",
            "labels": {"nodes": [{"name": name} for name in labels]}, **extra}


def run(event="pull_request", conclusion="failure", head="head1", created="2099-01-01T12:00:03Z",
        status="completed"):
    return {"event": event, "conclusion": conclusion, "head_sha": head, "created_at": created, "status": status}


BUMP = commit("Increment Version to 1.2.3a4")
FORK = commit("feat: from a fork (#1)", pull(1, "feature"))


@pytest.fixture
def world(tmp_path, monkeypatch):
    """Set what GitHub answers; returns the function that sets it."""
    stub = tmp_path / "bin" / "gh"
    stub.parent.mkdir()
    stub.write_text(GH_STUB)
    stub.chmod(0o755)
    (tmp_path / "gh.log").touch()
    monkeypatch.setenv("PATH", f"{stub.parent}:{Path(sys.executable).parent}:{os.environ['PATH']}")
    monkeypatch.setenv("GH_LOG", str(tmp_path / "gh.log"))
    monkeypatch.setenv("GH_WORLD", str(tmp_path / "world.json"))
    monkeypatch.delenv("GITHUB_STEP_SUMMARY", raising=False)

    def set_world(commits=(FORK, BUMP), runs=(run(),), **extra):
        (tmp_path / "world.json").write_text(json.dumps({"commits": commits, "runs": runs, **extra}))
        return tmp_path
    return set_world


def sweep(tmp_path, *args):
    """Run the sweep; returns (process, the dispatch calls)."""
    result = subprocess.run([sys.executable, str(SCRIPTS / "release_fork_merges.py"), "--owner", "org", *args],
                            capture_output=True, text=True)
    calls = [json.loads(line) for line in (tmp_path / "gh.log").read_text().splitlines()]
    return result, [call for call in calls if any("/dispatches" in arg for arg in call)]


class TestSweep:
    def test_failed_fork_release_starts_once_on_dev(self, world):
        result, started = sweep(world(), "--start")
        assert started == [["api", "-X", "POST", "repos/org/skill/actions/workflows/release_workflow.yml/dispatches",
                            "-f", "ref=dev"]]
        assert result.returncode == 0, result.stderr

    def test_report_starts_nothing(self, world):
        result, started = sweep(world())
        assert started == []
        assert "org/skill: start: #1" in result.stdout

    def test_two_fork_merges_get_one_release(self, world):
        second = commit("fix: from a fork (#2)", pull(2, "fix", merged="2099-01-01T12:01:00Z"))
        path = world([second, FORK, BUMP], [run(), run(head="head2", created="2099-01-01T12:01:03Z")])
        assert len(sweep(path, "--start")[1]) == 1

    @pytest.mark.parametrize("commits, runs, action", [
        # the bump commit of the started run is what stops the next sweep
        ([BUMP, FORK], [run()], "released"),
        ([commit("Update Changelog"), BUMP, FORK], [run()], "released"),
        ([commit("fix: ours (#3)", pull(3, fork=False)), BUMP, FORK], [run()], "released"),
        # an active run may still make the alpha
        ([FORK, BUMP], [run(), run("workflow_dispatch", None, created="2099-01-01T12:05:00Z", status="queued")],
         "wait"),
        ([FORK, BUMP], [run(), run(head="ours", conclusion=None, status="in_progress")], "wait"),
        # a release that fails for another reason must not loop
        ([FORK, BUMP], [run(), run("workflow_dispatch", created="2099-01-01T12:05:00Z")], "stuck"),
        # the repository chose not to release this merge, or did not start yet
        ([FORK, BUMP], [run(conclusion="skipped")], "skip"),
        ([FORK, BUMP], [], "skip"),
        # a run of the same head from before the merge says nothing about the merge
        ([FORK, BUMP], [run(created="2099-01-01T11:00:00Z")], "skip"),
    ])
    def test_no_start(self, world, commits, runs, action):
        result, started = sweep(world(commits, runs), "--start")
        assert started == []
        assert f"org/skill: {action}:" in result.stdout

    def test_a_merge_after_a_failed_start_gets_its_own_start(self, world):
        second = commit("fix: from a fork (#2)", pull(2, merged="2099-01-01T13:00:00Z"))
        runs = [run(), run("workflow_dispatch", created="2099-01-01T12:05:00Z"),
                run(head="head2", created="2099-01-01T13:00:03Z")]
        assert len(sweep(world([second, FORK, BUMP], runs), "--start")[1]) == 1

    def test_stable_bump_does_not_hide_an_unreleased_merge(self, world):
        path = world([commit("Increment Version to 1.2.3"), FORK, BUMP])
        assert len(sweep(path, "--start")[1]) == 1

    def test_refused_start_is_an_error(self, world):
        result, _ = sweep(world(refuse=True), "--start")
        assert result.returncode == 1
        assert "::warning title=No alpha for org/skill::" in result.stdout


def bump_part(tmp_path, number="", labels="null"):
    steps = yaml.safe_load((WORKFLOWS / "publish-alpha.yml").read_text())["jobs"]["bump_version"]["steps"]
    script = next(s for s in steps if s.get("id") == "version_bump")["run"]
    out = tmp_path / "output"
    out.touch()
    result = subprocess.run(["bash", "-e", "-c", script], capture_output=True, text=True, env=dict(
        os.environ, PR_LABELS=labels, PR_NUMBER=number, BRANCH="dev", SCRIPTS=str(SCRIPTS),
        GITHUB_REPOSITORY="org/skill", GITHUB_OUTPUT=str(out)))
    assert result.returncode == 0, result.stderr
    return out.read_text().strip(), result.stdout


class TestBumpOfADispatchedRun:
    @pytest.mark.parametrize("commits, part", [
        ([FORK, BUMP], "minor"),
        ([commit("fix (#2)", pull(2, "fix")), BUMP, FORK], "build"),
        ([commit("fix (#2)", pull(2, "fix")), FORK, BUMP], "minor"),
        ([commit("x (#2)", pull(2, "breaking", fork=False)), FORK, BUMP], "major"),
        ([commit("docs (#2)", pull(2)), BUMP, FORK], "alpha"),
        # nothing new: a manual run still makes an alpha
        ([BUMP, FORK], "alpha"),
        # the open release PR holds the same commits and is not a merge to dev
        ([commit("docs", pull(9, "breaking", mergeCommit=None)), BUMP], "alpha"),
    ])
    def test_labels_of_the_unreleased_merges_decide(self, world, commits, part):
        assert bump_part(world(commits))[0] == f"part={part}"

    def test_a_merge_event_reads_only_its_own_labels(self, world):
        path = world()
        assert bump_part(path, "2", '[{"name": "fix"}]')[0] == "part=build"
        assert (path / "gh.log").read_text() == ""

    def test_github_down_falls_back_to_alpha_and_warns(self, world):
        part, stdout = bump_part(world(down=True))
        assert part == "part=alpha"
        assert "::warning title=Labels not read::" in stdout


class TestSweepWorkflow:
    def test_only_the_schedule_and_a_maintainer_start_it(self):
        """A pull request event would let a contributor reach the App token."""
        assert set(yaml.safe_load((WORKFLOWS / "release-fork-merges.yml").read_text())[True]) == {
            "schedule", "workflow_dispatch"}

    def test_the_app_token_cannot_write_code(self):
        steps = yaml.safe_load((WORKFLOWS / "release-fork-merges.yml").read_text())["jobs"]["sweep"]["steps"]
        token = next(s for s in steps if s.get("id") == "app-token")["with"]
        assert {k: v for k, v in token.items() if k.startswith("permission-")} == {
            "permission-actions": "write", "permission-contents": "read", "permission-pull-requests": "read"}
