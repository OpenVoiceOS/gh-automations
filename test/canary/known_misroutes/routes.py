"""A suite of routing checks with a fixed result, for self-check-known-misroutes.yml."""
import pytest
from ovoscope.routing import TALLY


@pytest.mark.parametrize("utterance, right", [("sun 100%", True), ("rain", False)],
                         ids=["sun", "rain"])
def test_row(utterance, right):
    TALLY.record(utterance, right, "canary")
