"""Check model output against the validation benchmarks (V01 to V03) in the register.

Benchmarks are independent published figures, not model inputs.
"""
import pytest

from herd.model import SCENARIOS, run


def result(prefix):
    """Model output for the scenario whose name starts with `prefix`."""
    [scenario] = [s for s in SCENARIOS if s.name.startswith(prefix + " ")]
    return run(scenario)


def test_v01_baseline_weaning_rate():
    # Cash Cow 72 to 77%, allowing 5 percentage points either side.
    assert 0.72 - 0.05 <= result("S0")["weaning_rate"] <= 0.77 + 0.05


def test_v02_northern_forest_weaning_rate():
    # Northern Forest region 53%, allowing 5 percentage points.
    assert result("NF")["weaning_rate"] == pytest.approx(0.53, abs=0.05)


def test_v03_before_improvement_liveweight_per_ae():
    # Walsh: 75 kg per AE before improvement. NF stands in for the unimproved herd.
    assert result("NF")["kg_lw_per_ae"] == pytest.approx(75, rel=0.10)


def test_v03_improved_liveweight_per_ae():
    # Walsh: 128 kg per AE on the improved Barkly property.
    assert result("S3")["kg_lw_per_ae"] == pytest.approx(128, rel=0.05)
