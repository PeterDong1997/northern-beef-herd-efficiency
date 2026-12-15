"""Stress-test conditions for the Excel workbook (modelled data).

A static test of the steady-state model: it changes inputs and reruns the same
herd, so it shows nothing about destocking or recovery after a drought.
Register IDs T01 to T04 (docs/assumptions_register.md).
"""
from dataclasses import replace

from herd.model import Scenario

CONDITIONS = ["Normal", "Low price", "Poor season"]

LOW_PRICE_STEER = 3.20        # T01 $/kg liveweight; F01 sensitivity low value
POOR_PREG_CUT = 0.10          # T02 pregnancy rate cut, percentage points as a fraction
POOR_MORT_ADD = 0.03          # T03 breeder mortality added, fraction
POOR_MORT_YOUNGSTOCK = 0.06   # T04 youngstock mortality; M01 sensitivity high value


def apply_condition(sc: Scenario, condition: str) -> Scenario:
    """Return the scenario under a stress condition ("Normal" changes nothing)."""
    if condition == "Normal":
        return sc
    if condition == "Low price":
        return replace(sc, p_steer=LOW_PRICE_STEER)
    if condition == "Poor season":
        return replace(
            sc,
            preg_heifer=max(0.0, sc.preg_heifer - POOR_PREG_CUT),
            preg_first=max(0.0, sc.preg_first - POOR_PREG_CUT),
            preg_mature=max(0.0, sc.preg_mature - POOR_PREG_CUT),
            mort_young_cow=min(1.0, sc.mort_young_cow + POOR_MORT_ADD),
            mort_mature=min(1.0, sc.mort_mature + POOR_MORT_ADD),
            mort_youngstock=POOR_MORT_YOUNGSTOCK,
        )
    raise ValueError(f"unknown condition: {condition}")
