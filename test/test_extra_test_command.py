"""`extra_test_command` runs after the tests and is skipped when empty."""
from pathlib import Path

import yaml

WORKFLOW = Path(__file__).resolve().parents[1] / ".github/workflows/build-tests.yml"


def _load():
    return yaml.safe_load(WORKFLOW.read_text())


def test_input_defaults_to_empty_string():
    spec = _load()[True]["workflow_call"]["inputs"]["extra_test_command"]
    assert spec["type"] == "string"
    assert spec["default"] == ""


def test_step_is_skipped_when_empty_and_follows_the_tests():
    steps = _load()["jobs"]["build_tests"]["steps"]
    names = [s.get("id") for s in steps]
    step = steps[names.index("extra_tests")]
    assert step["if"] == "${{ inputs.extra_test_command != '' }}"
    assert step["run"].strip() == "${{ inputs.extra_test_command }}"
    assert names.index("extra_tests") > names.index("tests")


def test_failure_marks_the_version_tests_failed():
    steps = _load()["jobs"]["build_tests"]["steps"]
    save = next(s for s in steps if s.get("name") == "Save result")
    assert "steps.extra_tests.outcome" in save["run"]
    assert "inputs.extra_test_command" not in save["run"]
