"""Start the alpha release that the merge of a fork pull request could not make.

GitHub gives a `pull_request` run of a fork a read-only token and no secrets,
also after the merge, so release_workflow.yml fails before the version bump.
This script finds those merges in every repository of an organisation and
starts release_workflow.yml by workflow_dispatch, which has both.

Usage (needs gh and GH_TOKEN; without --start it only reports):
    python release_fork_merges.py --owner OpenVoiceOS --days 7 [--start]
"""
import argparse
import datetime
import os
import subprocess
import sys

from unreleased_prs import gh_api, graphql, unreleased_prs

WORKFLOW = "release_workflow.yml"
FAILED = {"failure", "startup_failure", "timed_out", "action_required"}

MERGED = """
query($search: String!, $after: String) {
  search(type: ISSUE, query: $search, first: 100, after: $after) {
    pageInfo { hasNextPage endCursor }
    nodes { ... on PullRequest { isCrossRepository repository { nameWithOwner } } }
  }
}
"""


def repos_with_fork_merges(owner, branch, since):
    # is:public, because the log of this public repository names each one
    search = f"org:{owner} is:public is:pr is:merged base:{branch} merged:>={since}"
    repos, page = set(), {}
    while True:
        result = graphql(MERGED, search=search, **page)["search"]
        repos |= {pr["repository"]["nameWithOwner"] for pr in result["nodes"] if pr["isCrossRepository"]}
        if not result["pageInfo"]["hasNextPage"]:
            return sorted(repos)
        page = {"after": result["pageInfo"]["endCursor"]}


def decide(prs, runs):
    """Return (action, reason) for a repository.

    prs: its unreleased fork pull requests. runs: its release runs since the
    oldest of those merges. The timestamps are ISO 8601 in UTC, so they
    compare as strings."""
    if any(run["status"] != "completed" for run in runs):
        return "wait", "a release run is active"
    failed = [pr for pr in prs if any(
        run["event"] == "pull_request" and run["head_sha"] == pr["headRefOid"]
        and run["created_at"] >= pr["mergedAt"] and run["conclusion"] in FAILED for run in runs)]
    if not failed:
        return "skip", "the merge has no failed release run"
    newest = max(pr["mergedAt"] for pr in failed)
    # one start for each merge: a release that fails for another reason must
    # not start again on every sweep
    if any(run["event"] == "workflow_dispatch" and run["created_at"] >= newest for run in runs):
        return "stuck", "a manual run after the merge made no alpha; read its log"
    return "start", "the release run of the merge failed"


def sweep_repo(repo, branch, since, start):
    prs = [pr for pr in unreleased_prs(repo, branch)
           if pr["isCrossRepository"] and pr["mergedAt"] >= since]
    if not prs:
        return "released", "an alpha carries every fork merge"
    oldest = min(pr["mergedAt"] for pr in prs)
    runs = gh_api(f"repos/{repo}/actions/workflows/{WORKFLOW}/runs?per_page=100&created=>={oldest}")
    action, reason = decide(prs, runs["workflow_runs"])
    if action == "start" and start:
        gh_api("-X", "POST", f"repos/{repo}/actions/workflows/{WORKFLOW}/dispatches", "-f", f"ref={branch}")
        action = "started"
    numbers = ", ".join(f"#{pr['number']}" for pr in prs)
    return action, f"{numbers}: {reason}"


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--owner", required=True)
    parser.add_argument("--branch", default="dev")
    parser.add_argument("--days", type=int, default=7, help="how far back to look for merges")
    parser.add_argument("--start", action="store_true", help="start the releases, do not only report them")
    args = parser.parse_args()

    now = datetime.datetime.now(datetime.timezone.utc)
    since = (now - datetime.timedelta(days=args.days)).strftime("%Y-%m-%dT%H:%M:%SZ")
    rows = []
    for repo in repos_with_fork_merges(args.owner, args.branch, since):
        # one repository that refuses the call must not stop the others
        try:
            action, reason = sweep_repo(repo, args.branch, since, args.start)
        except subprocess.CalledProcessError as error:
            action, reason = "error", (error.stderr.strip().splitlines() or ["gh failed"])[-1]
        rows.append((repo, action, reason))
        print(f"{repo}: {action}: {reason}")
        if action in ("stuck", "error"):
            print(f"::warning title=No alpha for {repo}::{reason}")
    print(f"{len(rows)} repositories with fork merges since {since}, "
          f"{sum(action == 'started' for _, action, _ in rows)} releases started")

    if summary := os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(summary, "a") as handle:
            handle.write("| Repository | Action | Reason |\n|---|---|---|\n")
            handle.writelines(f"| {repo} | {action} | {reason} |\n" for repo, action, reason in rows)
    return int(any(action == "error" for _, action, _ in rows))


if __name__ == "__main__":
    sys.exit(main())
