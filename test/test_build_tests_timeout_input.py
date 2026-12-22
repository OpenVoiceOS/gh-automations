"""build-tests.yml takes the time limit of its test job from an input."""
import pathlib

import yaml

WORKFLOW = pathlib.Path(__file__).parents[1] / ".github/workflows/build-tests.yml"


def test_timeout_input_sets_the_limit_of_the_test_job():
    workflow = yaml.safe_load(WORKFLOW.read_text())
    # PyYAML reads the key ``on`` as True
    given = workflow[True]["workflow_call"]["inputs"]["test_timeout_minutes"]
    assert (given["type"], given["default"]) == ("number", 30)
    assert workflow["jobs"]["build_tests"]["timeout-minutes"] == "${{ inputs.test_timeout_minutes }}"
