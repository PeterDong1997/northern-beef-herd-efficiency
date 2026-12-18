"""Split the S0 to S3 change into two sequential effects (modelled data).

Breeding performance effect (reproduction and breeder survival): S0 to S2
(achievable performance, same culling policy).
Culling effect: S2 to S3 (all empty cows culled, at achievable performance).
The split depends on this order. Emissions intensity counts all on-farm
sources (enteric and manure methane, nitrous oxide and diesel, AR5).
"""
from herd import emissions as em
from herd.model import SCENARIOS, run

METRICS = {
    "gm_per_ae": "Gross margin per AE ($)",
    "kg_lw_per_ae": "Liveweight produced per AE (kg)",
    "intensity_kgco2e_per_kglw": "Emissions intensity, all on-farm sources (kg CO2e per kg liveweight)",
}
STEPS = [("Breeding performance effect", 0, 2), ("Culling effect", 2, 3)]


def levels(sc) -> dict:
    """The three metrics for one scenario; intensity on all on-farm sources."""
    res = run(sc)
    return {"gm_per_ae": res["gm_per_ae"], "kg_lw_per_ae": res["kg_lw_per_ae"],
            "intensity_kgco2e_per_kglw": em.intensity(em.inventory(sc, res=res))}


def decompose() -> list:
    """One row per metric and step, holding the change only (no levels)."""
    lv = [levels(s) for s in SCENARIOS]
    return [
        {"metric_key": key, "metric": label, "step_order": order, "step": step,
         "change": lv[end][key] - lv[start][key]}
        for key, label in METRICS.items()
        for order, (step, start, end) in enumerate(STEPS, 1)
    ]
