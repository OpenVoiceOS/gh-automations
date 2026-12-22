"""Tell if a merged pull request changed only documentation.

Prints `docs_only=true` or `docs_only=false`. publish-alpha.yml makes no alpha
for `true`. The answer comes from the changed files alone: a title or a branch
name can hide a code change.

Usage (needs gh and GH_TOKEN):
    python docs_only.py --repo OpenVoiceOS/ovos-utils --pr 12 --expected 3
"""
import argparse
import json
import re
import subprocess

# A figure or a page. Not .txt, .py, .yml, .toml, .json, .csv, .html or .js:
# docs/ also holds requirements files, build settings and generated data.
DOCS_FILE = re.compile(r"docs/.+\.(md|rst|png|svg|jpe?g|gif|webp)", re.IGNORECASE)
ROOT_FILE = re.compile(r"README(\.(md|rst|txt))?|[^/]+\.md", re.IGNORECASE)
# The release job writes the changelog. A licence text is a part of the package.
NOT_DOCUMENTATION = re.compile(r"(CHANGELOG|LICEN[CS]E|COPYING|NOTICE)[^/]*", re.IGNORECASE)


def is_documentation(path):
    if NOT_DOCUMENTATION.fullmatch(path):
        return False
    return bool(DOCS_FILE.fullmatch(path) or ROOT_FILE.fullmatch(path))


def changed_files(repo, number):
    """One list for each changed file: its name and, after a rename, its old name."""
    out = subprocess.run(
        ["gh", "api", "--paginate", f"repos/{repo}/pulls/{number}/files?per_page=100",
         "--jq", ".[] | [.filename, .previous_filename // empty]"],
        check=True, stdout=subprocess.PIPE, text=True).stdout
    return [json.loads(line) for line in out.splitlines()]


def docs_only(files, expected):
    """`expected` is the number of files in the event. GitHub lists 3000 files at most."""
    if not files or len(files) != expected:
        return False
    return all(is_documentation(name) for names in files for name in names)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--repo", required=True, help="owner/name")
    parser.add_argument("--pr", required=True, type=int)
    parser.add_argument("--expected", required=True, type=int, help="changed_files of the pull request")
    args = parser.parse_args()
    print(f"docs_only={str(docs_only(changed_files(args.repo, args.pr), args.expected)).lower()}")
