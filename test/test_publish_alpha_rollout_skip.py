"""publish-alpha.yml makes no alpha for the pull requests of the trigger rollout.

The condition of bump_version is evaluated here as GitHub does for the values
it reads: a missing property is null, and null equals no text."""

from __future__ import annotations

import re
from pathlib import Path

import pytest

yaml = pytest.importorskip("yaml")

JOBS = yaml.safe_load(
    (Path(__file__).resolve().parent.parent / ".github/workflows/publish-alpha.yml").read_text())["jobs"]
ROLLOUT = "ci/release-on-fork-merge"


def lookup(context, path):
    for key in path.split("."):
        context = (context or {}).get(key)
    return context


def evaluate(expression, context):
    tokens = re.findall(r"'[^']*'|&&|\|\||==|!=|[!()]|[\w.]+", expression)
    assert "".join(tokens) == re.sub(r"\s+", "", expression), "a part of the expression was not read"
    python = {"&&": "and", "||": "or", "!": "not", "true": "True", "==": "==", "!=": "!=", "(": "(", ")": ")"}
    return bool(eval(" ".join(  # the text comes from this repository
        python.get(t) or (t if t.startswith("'") else f"lookup(context, {t!r})") for t in tokens),
        {"lookup": lookup, "context": context}))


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


def test_every_later_job_needs_a_successful_bump():
    """A skipped bump_version has the result `skipped`, so none of them starts."""
    later = {name: job for name, job in JOBS.items() if name != "bump_version"}
    assert later
    for name, job in later.items():
        assert "bump_version" in job["needs"], name
        assert "&& needs.bump_version.result == 'success'" in job["if"], name
