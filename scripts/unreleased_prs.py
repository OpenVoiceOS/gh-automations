"""List the labels of the pull requests merged to a branch since its last alpha.

Prints a JSON array in the shape of github.event.pull_request.labels. A
workflow_dispatch run has no pull request in its event, so publish-alpha.yml
reads the labels from here.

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
                  baseRefName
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


def history(repo, branch):
    """The newest 100 commits of the branch, newest first."""
    owner, name = repo.split("/")
    out = subprocess.run(
        ["gh", "api", "graphql", "-f", f"query={HISTORY}", "-f", f"owner={owner}", "-f", f"name={name}",
         "-f", f"ref=refs/heads/{branch}"], check=True, capture_output=True, text=True).stdout
    return json.loads(out)["data"]["repository"]["ref"]["target"]["history"]["nodes"]


def unreleased_labels(commits, branch):
    labels = []
    for commit in commits:
        title = commit["messageHeadline"]
        if BUMP.match(title) and not STABLE_BUMP.match(title):
            break
        for pr in commit["associatedPullRequests"]["nodes"]:
            # a release pull request merged to master comes back by sync_dev
            if (pr["baseRefName"] == branch and pr["mergeCommit"]
                    and pr["mergeCommit"]["oid"] == commit["oid"]):
                labels += pr["labels"]["nodes"]
    return labels


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--repo", required=True, help="owner/name")
    parser.add_argument("--branch", default="dev")
    args = parser.parse_args()
    print(json.dumps(unreleased_labels(history(args.repo, args.branch), args.branch)))
