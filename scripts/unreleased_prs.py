"""List the pull requests merged to a branch that no alpha carries yet.

Prints a JSON array of their labels, in the shape of
github.event.pull_request.labels. A workflow_dispatch run has no pull request
in its event, so publish-alpha.yml reads the labels from here.

Usage (needs gh and GH_TOKEN):
    python unreleased_prs.py --repo OpenVoiceOS/ovos-utils --branch dev
"""
import argparse
import json
import re
import subprocess

BUMP = re.compile(r"Increment Version to\b")
# publish-stable.yml writes the same title with a version that has no alpha
# number, and sync_dev brings that commit to dev. It releases no dev commit.
STABLE_BUMP = re.compile(r"Increment Version to \d+\.\d+\.\d+$")

HISTORY = """
query($owner: String!, $name: String!, $ref: String!) {
  repository(owner: $owner, name: $name) {
    ref(qualifiedName: $ref) {
      target {
        ... on Commit {
          history(first: 100) {
            nodes {
              oid
              messageHeadline
              associatedPullRequests(first: 5) {
                nodes {
                  number
                  mergedAt
                  isCrossRepository
                  headRefOid
                  mergeCommit { oid }
                  labels(first: 50) { nodes { name } }
                }
              }
            }
          }
        }
      }
    }
  }
}
"""


def gh_api(*args):
    out = subprocess.run(["gh", "api", *args], check=True, capture_output=True, text=True).stdout
    return json.loads(out) if out.strip() else None


def graphql(query, **variables):
    fields = [arg for key, value in variables.items() for arg in ("-f", f"{key}={value}")]
    return gh_api("graphql", "-f", f"query={query}", *fields)["data"]


def since_last_alpha(commits):
    """The pull requests that merged above the newest alpha bump, newest first."""
    prs = []
    for commit in commits:
        title = commit["messageHeadline"]
        if BUMP.match(title) and not STABLE_BUMP.match(title):
            break
        prs += [pr for pr in commit["associatedPullRequests"]["nodes"]
                if pr["mergeCommit"] and pr["mergeCommit"]["oid"] == commit["oid"]]
    return prs


def unreleased_prs(repo, branch):
    owner, name = repo.split("/")
    ref = graphql(HISTORY, owner=owner, name=name, ref=f"refs/heads/{branch}")["repository"]["ref"]
    return since_last_alpha(ref["target"]["history"]["nodes"]) if ref else []


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--repo", required=True, help="owner/name")
    parser.add_argument("--branch", default="dev")
    args = parser.parse_args()
    print(json.dumps([label for pr in unreleased_prs(args.repo, args.branch)
                      for label in pr["labels"]["nodes"]]))
