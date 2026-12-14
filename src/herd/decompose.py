"""Split the S0 to S3 change into two sequential effects (modelled data).

Breeding performance effect (reproduction and breeder survival): S0 to S2
(achievable performance, same culling policy).
Culling effect: S2 to S3 (all empty cows culled, at achievable performance).
The split depends on this order.
"""
from herd.model import SCENARIOS, run

METRICS = {
    "gm_per_ae": "Gross margin per AE ($)",
    "kg_lw_per_ae": "Liveweight produced per AE (kg)",
    "intensity_kgco2e_per_kglw": "Emissions intensity (kg CO2e per kg liveweight)",
}
STEPS = [("Breeding performance effect", 0, 2), ("Culling effect", 2, 3)]


def decompose() -> list:
    """One row per metric and step, holding the change only (no levels)."""
    res = [run(s) for s in SCENARIOS]
    return [
        {"metric_key": key, "metric": label, "step_order": order, "step": step,
         "change": res[end][key] - res[start][key]}
        for key, label in METRICS.items()
        for order, (step, start, end) in enumerate(STEPS, 1)
    ]
