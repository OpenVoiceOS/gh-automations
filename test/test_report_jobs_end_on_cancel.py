"""A job that only reports must not keep a cancelled run alive.

``always()`` is true for a cancelled run. A report job with that condition waits
for a runner after the cancel, and the run stays in the queue until it gets one.
"""
import pathlib

import yaml

WORKFLOWS = pathlib.Path(__file__).parents[1] / ".github" / "workflows"
# After the version bump is pushed, the release must finish.
RELEASE = {"publish-alpha.yml", "publish-stable.yml"}
REPORT_JOBS = {
    ("build-tests.yml", "post_build_report"),
    ("opm-check.yml", "post_opm_report"),
    ("python-support.yml", "post_report"),
}


def _job_conditions():
    for path in sorted(WORKFLOWS.glob("*.y*ml")):
        for name, job in yaml.safe_load(path.read_text())["jobs"].items():
            yield path.name, name, str(job.get("if", ""))


def test_no_job_outside_the_release_runs_after_a_cancel():
    found = [(file, job) for file, job, cond in _job_conditions()
             if "always()" in cond and file not in RELEASE]
    assert found == []


def test_report_jobs_still_run_after_a_failed_job():
    conditions = {(file, job): cond for file, job, cond in _job_conditions()}
    for key in REPORT_JOBS:
        assert "!cancelled()" in conditions[key], key
