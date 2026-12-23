"""publish-alpha.yml makes no alpha for a merge that changes only documentation.

The decision step runs here under bash against a stub `gh` that serves the
file list of a pull request. docs-only-samples/ holds the lists of real pull
requests, as the GitHub API gave them."""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from workflow_expression import evaluate

yaml = pytest.importorskip("yaml")

ROOT = Path(__file__).resolve().parent.parent
JOBS = yaml.safe_load((ROOT / ".github/workflows/publish-alpha.yml").read_text())["jobs"]
STEP = next(s for s in JOBS.get("changed_files", {"steps": []})["steps"] if s.get("id") == "decide")
sys.path.insert(0, str(ROOT / "scripts"))
from docs_only import is_documentation  # noqa: E402

TRUE, FALSE = "docs_only=true", "docs_only=false"


def sample(name):
    lines = (ROOT / "test/docs-only-samples" / f"{name}.jsonl").read_text().splitlines()
    return [json.loads(line) for line in lines]


@pytest.fixture
def decide(tmp_path, monkeypatch):
    """Run the step on a file list; returns (its output, its log)."""
    stub = tmp_path / "gh"
    # one page has 100 files
    stub.write_text('#!/usr/bin/env bash\n[ -f "$GH_ANSWER" ] || { echo "HTTP 502" >&2; exit 1; }\n'
                    'case " $* " in *" --paginate "*) cat "$GH_ANSWER";; *) head -n 100 "$GH_ANSWER";; esac\n')
    stub.chmod(0o755)
    monkeypatch.setenv("PATH", f"{tmp_path}:{Path(sys.executable).parent}:{os.environ['PATH']}")

    def run(files, expected=None):
        answer, out = tmp_path / "answer", tmp_path / "output"
        if files is not None:
            answer.write_text("".join(json.dumps(names) + "\n" for names in files))
        out.write_text("")
        result = subprocess.run(["bash", "-e", "-c", STEP["run"]], capture_output=True, text=True, env=dict(
            os.environ, PR_NUMBER="7", CHANGED_FILES=str(len(files or []) if expected is None else expected),
            SCRIPTS=str(ROOT / "scripts"), GITHUB_REPOSITORY="org/skill", GITHUB_OUTPUT=str(out),
            GH_ANSWER=str(answer)))
        assert result.returncode == 0, result.stderr
        return out.read_text().strip(), result.stdout + result.stderr
    return run


@pytest.mark.parametrize("name, size, answer", [
    ("ovos-busmon-21", 15, TRUE),  # README, docs/*.md and screenshots
    ("ovos-translate-plugin-nllb-18", 1, TRUE),  # the README, with the title `fix:`
    ("ovos-skill-volume-213", 6, TRUE),  # deletes NEEDS_MANUAL.md, which the API lists as any other file
    ("ovos-stt-plugin-vosk-43", 5, TRUE),
    ("ovoscope-138", 3, FALSE),  # SKILL.md, code and a test
    ("ovos-core-1046", 22, FALSE),  # the title `docs:`, with docs/check_page.py
    ("ovos-color-parser-54", 24, FALSE),  # the title `docs:`, with examples/*.py and files moved to docs/
    ("ovos-skill-mark1-ctrl-64", 103, FALSE),  # two pages
])
def test_real_pull_requests(decide, name, size, answer):
    files = sample(name)
    assert len(files) == size
    assert decide(files)[0] == answer


PAGES = [[f"docs/page{i}.md"] for i in range(150)]


@pytest.mark.parametrize("files, expected, answer", [
    (PAGES, None, TRUE),
    # the code change is on the second page
    ([*PAGES, ["ovos_utils/log.py"]], None, FALSE),
    # GitHub listed fewer files than the pull request changed
    (PAGES, 3001, FALSE),
    ([], None, FALSE),
    ([], 2, FALSE),
    # a rename from code to documentation removes code, and the reverse adds it
    ([["docs/log.md", "ovos_utils/log.md"]], None, FALSE),
    ([["docs/log.md", "docs/log.py"]], None, FALSE),
    ([["ovos_utils/log.md", "docs/log.md"]], None, FALSE),
    ([["docs/guide.md", "GUIDE.md"]], None, TRUE),
])
def test_other_lists(decide, files, expected, answer):
    assert decide(files, expected)[0] == answer


@pytest.mark.parametrize("path, answer", [
    *[(p, True) for p in (
        "README.md", "readme.md", "README.rst", "README", "AGENTS.md", "FAQ.md", "docs/index.md",
        "docs/a/b/index.md", "docs/img/logo.PNG", "docs/img/plot.svg", "docs/CHANGELOG.md")],
    *[(p, False) for p in (
        "CHANGELOG.md", "LICENSE.md", "LICENSE", "NOTICE", "logo.png", "requirements.md.txt", "docs",
        "docs/requirements.txt", "docs/conf.py", "docs/mkdocs.yml", "docs/data.json", "docs/index.html",
        "docs/Makefile", "docs/.md/run.py", "docs/a.md\n.py", "docs.md/x.py", "xdocs/index.md",
        "ovos_utils/README.md", "ovos_utils/docs/index.md", "locale/en-US/README.md", "pyproject.toml",
        ".github/workflows/release.yml", "requirements.txt", "MANIFEST.in", "")],
])
def test_one_file(path, answer):
    assert is_documentation(path) is answer


def test_a_github_error_makes_an_alpha_and_warns(decide):
    out, log = decide(None, expected=3)
    assert out == FALSE
    assert "::warning title=Changed files not read::" in log


def test_the_log_shows_no_file_name(decide):
    """A fork chooses its file names, and the runner reads commands from the log."""
    _, log = decide([["docs/::error::x.md"], ["::stop-commands::x.py"]])
    assert "x.md" not in log and "x.py" not in log


def test_the_job_gets_no_text_of_the_pull_request():
    job = JOBS["changed_files"]
    assert job["permissions"] == {"contents": "read", "pull-requests": "read"}
    assert "${{" not in STEP["run"]
    assert {v for v in STEP["env"].values() if "github.event" in v} == {
        "${{ github.event.pull_request.number }}", "${{ github.event.pull_request.changed_files }}"}
    checkout, = [s for s in job["steps"] if "uses" in s]
    assert checkout["with"]["repository"] == "OpenVoiceOS/gh-automations"


def started(docs_only="", merged=True, event="pull_request_target", cancelled=False):
    """The names of the jobs that start. Each started job succeeds."""
    github = {"repository": "org/repo", "event_name": event, "event": {}}
    if event != "workflow_dispatch":
        github["event"] = {"pull_request": {"merged": merged, "user": {"login": "someone"},
                                            "head": {"ref": "fix/x", "repo": {"full_name": "org/repo"}}}}
    inputs = {"skip_bot_prs": True, "update_changelog": True, "publish_prerelease": True,
              "propose_release": True, "publish_pypi": True, "notify_matrix": True}
    results, names = {}, []
    for name, job in JOBS.items():
        run = evaluate(job["if"], {"github": github, "inputs": inputs, "needs": results, "cancelled": cancelled})
        # without a status function GitHub adds success(), which a skipped job makes false
        if not any(f in job["if"] for f in ("always()", "cancelled()")):
            run = run and all(r["result"] == "success" for r in results.values())
        results[name] = {"result": "success" if run else "skipped",
                         "outputs": {"docs_only": docs_only} if name == "changed_files" and run else {}}
        names += [name] if run else []
    return names


LATER = ["update_changelog", "tag_prerelease", "propose_release", "publish_pypi", "notify"]


@pytest.mark.parametrize("event", ["pull_request", "pull_request_target"])
def test_a_documentation_merge_starts_no_other_job(event):
    assert started("true", event=event) == ["changed_files"]


@pytest.mark.parametrize("docs_only", ["false", ""])  # empty: the job failed
def test_every_other_merge_starts_every_job(docs_only):
    assert set(started(docs_only)) == {"changed_files", "bump_version", *LATER}


def test_a_manual_run_publishes():
    assert set(started(event="workflow_dispatch")) >= {"bump_version", *LATER[:-1]}
    assert "changed_files" not in started(event="workflow_dispatch")


def test_a_closed_pull_request_starts_nothing():
    assert started(merged=False) == []


def test_a_failure_of_the_decision_does_not_fail_the_run():
    assert JOBS["changed_files"]["continue-on-error"] is True


def test_every_later_job_needs_a_successful_bump():
    """A skipped bump_version has the result `skipped`, so none of them starts."""
    for name in JOBS.keys() - {"changed_files", "bump_version"}:
        assert "bump_version" in JOBS[name]["needs"], name
        assert "&& needs.bump_version.result == 'success'" in JOBS[name]["if"], name
