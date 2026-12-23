"""repo-health fails when two tracked paths differ only in case."""
import json
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "check_repo_health.py"


def _report(repo: Path, files, untracked=()) -> Path:
    # the index holds both spellings also when the tests run on a disk that ignores case
    subprocess.run(["git", "init", "-q", str(repo)], check=True)
    blob = subprocess.run(["git", "-C", str(repo), "hash-object", "-w", "--stdin"], input="x",
                          check=True, capture_output=True, text=True).stdout.strip()
    for file in files:
        subprocess.run(["git", "-C", str(repo), "update-index", "--add", "--cacheinfo",
                        f"100644,{blob},{file}"], check=True)
    for file in untracked:
        (repo / file).parent.mkdir(parents=True, exist_ok=True)
        (repo / file).write_text("x")
    report = repo / "report.json"
    subprocess.run([sys.executable, str(SCRIPT), "--repo-root", str(repo), "--output-json", str(report)],
                   check=True, capture_output=True)
    return report


def _gate(report: Path) -> subprocess.CompletedProcess:
    """Run the failing step of the workflow itself on this report."""
    workflow = yaml.safe_load((ROOT / ".github/workflows/repo-health.yml").read_text(encoding="utf-8"))
    step = next(s for s in workflow["jobs"]["repo_health"]["steps"]
                if s.get("name") == "Fail on paths that differ only in case")
    script = step["run"].replace("/tmp/health-report.json", str(report))
    return subprocess.run(["bash", "-e", "-c", script], capture_output=True, text=True)


@pytest.mark.parametrize("files, expected", [
    (["pkg/locale/en-US/a.voc", "pkg/locale/en-us/a.voc", "pkg/locale/en-us/b.voc"],
     [["pkg/locale/en-US", "pkg/locale/en-us"]]),
    (["pkg/locale/en-US/a.voc", "pkg/locale/en-us/b.voc"], [["pkg/locale/en-US", "pkg/locale/en-us"]]),
    (["README.md", "readme.md"], [["README.md", "readme.md"]]),
    (["a/kab-DZ/x é.voc", "a/kab-dz/x é.voc", "b/X", "b/x"], [["a/kab-DZ", "a/kab-dz"], ["b/X", "b/x"]]),
])
def test_paths_that_differ_only_in_case_fail(tmp_path, files, expected):
    report = _report(tmp_path, files)
    assert json.loads(report.read_text())["case_collisions"] == expected
    gate = _gate(report)
    assert gate.returncode != 0
    assert gate.stdout.count("::error::") == len(expected)
    assert all(path in gate.stdout for paths in expected for path in paths)


def test_other_paths_pass(tmp_path):
    # a language with and without its region, and the scripts that the workflow checks out
    report = _report(tmp_path, ["pkg/locale/kab/a.voc", "pkg/locale/kab-DZ/a.voc", "x/a", "y/A"],
                     untracked=["_gh_automations/x", "_gh_automations/Y", "PKG2/a"])
    assert json.loads(report.read_text())["case_collisions"] == []
    gate = _gate(report)
    assert (gate.returncode, gate.stdout) == (0, "")
