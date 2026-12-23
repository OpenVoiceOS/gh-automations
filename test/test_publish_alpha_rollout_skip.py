"""publish-alpha.yml makes no alpha for the pull requests of the trigger rollout."""

from __future__ import annotations

from pathlib import Path

import pytest

from workflow_expression import evaluate

yaml = pytest.importorskip("yaml")

JOBS = yaml.safe_load(
    (Path(__file__).resolve().parent.parent / ".github/workflows/publish-alpha.yml").read_text())["jobs"]
ROLLOUT = "ci/release-on-fork-merge"


def bumps(ref="fix/x", head="org/repo", merged=True, author="someone", event="pull_request_target"):
    pull = {"merged": merged, "user": {"login": author},
            "head": {"ref": ref, "repo": {"full_name": head} if head else None}}
    return evaluate(JOBS["bump_version"]["if"], {
        "github": {"repository": "org/repo", "event_name": event,
                   "event": {} if event == "workflow_dispatch" else {"pull_request": pull}},
        "inputs": {"skip_bot_prs": True}})


@pytest.mark.parametrize("event", ["pull_request", "pull_request_target"])
def test_the_rollout_branch_makes_no_alpha(event):
    assert not bumps(ROLLOUT, event=event)


@pytest.mark.parametrize("pull", [
    {},
    {"ref": f"{ROLLOUT}-2"},
    {"ref": "release-on-fork-merge"},
    {"head": "contributor/repo"},
    # a fork cannot use the branch name to merge without an alpha
    {"ref": ROLLOUT, "head": "contributor/repo"},
    # the fork was deleted before the merge
    {"ref": ROLLOUT, "head": None},
    {"event": "workflow_dispatch"},
])
def test_every_other_merge_makes_an_alpha(pull):
    assert bumps(**pull)


@pytest.mark.parametrize("pull", [
    {"merged": False}, {"merged": False, "ref": ROLLOUT}, {"author": "pre-commit-ci[bot]"}])
def test_the_other_guards_still_hold(pull):
    assert not bumps(**pull)
