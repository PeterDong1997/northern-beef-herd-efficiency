"""Steady-state herd model with DCCEEW enteric methane.

Models a representative Barkly breeding station; all outputs are modelled data.
Every parameter has an ID that maps to the assumptions register.
"""
from dataclasses import dataclass, field, replace
import pandas as pd

# ---------- Emissions defaults: DCCEEW Appendix A, NT: Barkly (E04, E05) ----------
SEASONS = ["spring", "summer", "autumn", "winter"]
W = {  # liveweight kg, Table A.1.2.2
    "bull_gt1":  [620, 650, 670, 660],
    "cow_lt1":   [227, 108, 170, 225],
    "cow_1_2":   [319, 262, 266, 307],
    "cow_2_3":   [398, 346, 363, 398],
    "cow_gt3":   [452, 430, 444, 452],
    "steer_lt1": [216, 111, 169, 214],
    "steer_1_2": [334, 236, 282, 326],
}
LWG = {  # liveweight gain kg/day (unit assumed per day), Table A.1.2.4
    "bull_gt1":  [-0.44, 0.22, 0.05, -0.27],
    "cow_lt1":   [0.20, 0.68, 0.64, 0.31],
    "cow_1_2":   [0.21, 0.22, 0.25, 0.29],
    "cow_2_3":   [0.18, 0.24, 0.29, 0.19],
    "cow_gt3":   [0.01, 0.25, 0.12, 0.04],
    "steer_lt1": [0.12, 0.64, 0.57, 0.26],
    "steer_1_2": [0.09, 0.37, 0.49, 0.28],
}
# I07 derived class, stage 3 only: steers held into their third year. Barkly reports no steers
# over 2 (Table A.1.2.1 "NO"), so this is steers 1 to 2 plus one year's mean gain, same gains.
STEER_2_3_GAIN = 112       # kg: mean steer_1_2 gain (0.3075 kg/day) x 365 days
W["steer_2_3"] = [w + STEER_2_3_GAIN for w in W["steer_1_2"]]
LWG["steer_2_3"] = list(LWG["steer_1_2"])
DCCEEW_CLASSES = tuple(c for c in W if c != "steer_2_3")

CH4_FACTOR = 20.7          # g CH4 / kg DMI (E01)
DAYS = 91.25               # days per season (E03)
GWP_CH4 = 28               # AR5 (E07)
FA_CALVING, FA_AFTER = 1.3, 1.1   # Northern Brahman cross (E06)
CALVING_SEASON, AFTER_SEASON = 1, 2  # summer, autumn (model choice M10: wet-season calving)


def dmi(w, lwg, ma=1.0):
    """Dry matter intake kg/head/day, eq. 3.2.1.1(3) (E02)."""
    return (1.185 + 0.00454 * w - 0.0000026 * w ** 2 + 0.315 * lwg) ** 2 * ma


def annual_ch4_kg(cls, lc=0.0):
    """kg CH4/head/year for a class; lc = proportion lactating (cows only)."""
    total = 0.0
    for s in range(4):
        ma = 1.0
        if cls in ("cow_2_3", "cow_gt3") and s in (CALVING_SEASON, AFTER_SEASON):
            fa = FA_CALVING if s == CALVING_SEASON else FA_AFTER
            ma = lc * fa + (1 - lc)
        total += DAYS * CH4_FACTOR * dmi(W[cls][s], LWG[cls][s], ma) / 1000
    return total


def ae(cls):
    """Adult equivalent: (mean W / 450)^0.75. Simplification (M09)."""
    return (sum(W[cls]) / 4 / 450) ** 0.75


@dataclass
class Scenario:
    name: str
    # Herd performance (Cash Cow, Northern Downs) H01-H08
    preg_heifer: float = 0.87
    preg_first: float = 0.75
    preg_mature: float = 0.82
    loss_first: float = 0.149     # calf loss for a female's 1st calf
    loss_second: float = 0.047
    loss_mature: float = 0.069
    mort_young_cow: float = 0.067  # ages 2-3
    mort_mature: float = 0.068     # ages 4+
    # Model choices / assumptions (M)
    mort_youngstock: float = 0.03  # M01 weaners and yearlings, per year
    cull_empty: float = 0.5        # M02 share of empty cows culled at test
    cull_age: int = 10             # M03 cows sold after this age
    bull_ratio: float = 0.03       # M04 bulls per cow joined
    bull_replace: float = 0.2      # M05 bulls replaced per year
    total_ae: float = 50_000       # M06 fixed carrying capacity
    # Sale weights kg (M07)
    w_steer: float = 330
    w_heifer: float = 310
    w_cull: float = 450
    w_bull_buy: float = 650
    # Prices $/kg LW and costs (F)
    p_steer: float = 4.00          # F01
    heifer_ratio: float = 0.95     # F02
    cull_ratio: float = 0.60       # F03
    bull_price: float = 4000       # F04 $/head
    cost_per_head: float = 65      # F05 direct cost $/head on hand/year
    accu_price: float = 37.75      # C01 $/t CO2e


def run(sc: Scenario) -> dict:
    # Cow cohort per 1 heifer joined at age 2
    n, weaners, cull_sales, deaths, joined, lact = {}, 0.0, 0.0, 0.0, 0.0, {}
    empty_tested, empty_culled = 0.0, 0.0  # excludes cows leaving at cull_age
    n[2] = 1.0
    for a in range(2, sc.cull_age + 1):
        p = sc.preg_heifer if a == 2 else sc.preg_first if a == 3 else sc.preg_mature
        loss = sc.loss_first if a == 2 else sc.loss_second if a == 3 else sc.loss_mature
        m = sc.mort_young_cow if a <= 3 else sc.mort_mature
        alive = n[a] * (1 - m)
        deaths += n[a] * m
        joined += n[a]
        wean = alive * p * (1 - loss)
        weaners += wean
        lact[a] = wean / n[a]
        empties = alive * (1 - p)
        if a == sc.cull_age:
            cull_sales += alive
        else:
            culled = empties * sc.cull_empty
            cull_sales += culled
            empty_tested += empties
            empty_culled += culled
            n[a + 1] = alive - culled

    ys = (1 - sc.mort_youngstock)
    fem_wean = male_wean = weaners / 2
    heifers_at_2 = fem_wean * ys * ys
    surplus_heifers = heifers_at_2 - 1.0
    if surplus_heifers < 0:
        raise ValueError(
            f"{sc.name}: herd is not self-replacing (surplus heifers < 0: "
            f"{surplus_heifers:.3f} per heifer joined). Lower cull_empty or "
            "improve reproduction or survival inputs."
        )
    steers_sold = male_wean * ys * ys
    young_deaths = 2 * (weaners / 2) * (1 - ys * ys)

    cows_2_3 = n[2]
    cows_gt3 = sum(n[a] for a in range(3, sc.cull_age + 1))
    lc_2_3 = lact[2]
    lc_gt3 = sum(n[a] * lact[a] for a in range(3, sc.cull_age + 1)) / cows_gt3
    bulls = sc.bull_ratio * joined

    heads = {
        "cow_lt1": fem_wean, "steer_lt1": male_wean,
        "cow_1_2": fem_wean * ys, "steer_1_2": male_wean * ys,
        "cow_2_3": cows_2_3, "cow_gt3": cows_gt3, "bull_gt1": bulls,
    }
    lc = {"cow_2_3": lc_2_3, "cow_gt3": lc_gt3}
    ae_unit = sum(h * ae(c) for c, h in heads.items())
    k = sc.total_ae / ae_unit  # scale to fixed carrying capacity

    ch4 = {c: heads[c] * k * annual_ch4_kg(c, lc.get(c, 0.0)) / 1000 for c in heads}  # t CH4
    t_ch4 = sum(ch4.values())
    t_co2e = t_ch4 * GWP_CH4

    sold = {
        "steers": steers_sold * k, "surplus_heifers": surplus_heifers * k,
        "cull_cows": cull_sales * k,
    }
    lw_sold = (sold["steers"] * sc.w_steer + sold["surplus_heifers"] * sc.w_heifer
               + sold["cull_cows"] * sc.w_cull)
    bulls_bought = bulls * k * sc.bull_replace
    lw_produced = lw_sold - bulls_bought * sc.w_bull_buy
    revenue = (sold["steers"] * sc.w_steer * sc.p_steer
               + sold["surplus_heifers"] * sc.w_heifer * sc.p_steer * sc.heifer_ratio
               + sold["cull_cows"] * sc.w_cull * sc.p_steer * sc.cull_ratio)
    head_total = sum(heads.values()) * k
    costs = head_total * sc.cost_per_head + bulls_bought * sc.bull_price
    gm = revenue - costs

    return {
        "scenario": sc.name,
        "self_replacing": surplus_heifers >= 0,
        "breeders_joined": round(joined * k),
        "total_head": round(head_total),
        "weaners": round(weaners * k),
        "weaning_rate": weaners / joined,
        "breeder_deaths": round(deaths * k),
        "youngstock_deaths": round(young_deaths * k),
        "steers_sold": round(sold["steers"]),
        "surplus_heifers_sold": round(sold["surplus_heifers"]),
        "cull_cows_sold": round(sold["cull_cows"]),
        "lw_produced_t": lw_produced / 1000,
        "kg_lw_per_ae": lw_produced / sc.total_ae,
        "t_ch4": t_ch4,
        "t_co2e": t_co2e,
        "intensity_kgco2e_per_kglw": t_co2e * 1000 / lw_produced,
        "revenue": revenue,
        "direct_costs": costs,
        "gross_margin": gm,
        "gm_per_ae": gm / sc.total_ae,
        "empty_cows_tested": round(empty_tested * k),
        "empty_cows_culled": round(empty_culled * k),
        "_heads": {c: h * k for c, h in heads.items()},
        "_ch4": ch4,
        "_lc": lc,
        "_lw_sold_steers_kg": sold["steers"] * sc.w_steer,
        "_lw_produced_kg": lw_produced,
        "_lw_sold_kg": lw_sold,
    }


BASE = Scenario("S0 Baseline (ND median)")
ACHIEVABLE = dict(preg_heifer=0.94, preg_first=0.86, preg_mature=0.91,
                  loss_first=0.073, loss_second=0.043, loss_mature=0.033,
                  mort_young_cow=0.038, mort_mature=0.035)
SCENARIOS = [
    BASE,
    replace(BASE, name="S1 Cull all empties only", cull_empty=1.0),
    replace(BASE, name="S2 Achievable performance", **ACHIEVABLE),
    replace(BASE, name="S3 Achievable + cull all empties", cull_empty=1.0, **ACHIEVABLE),
    replace(BASE, name="NF Baseline (Northern Forest median)", preg_heifer=0.67, preg_first=0.43,
            preg_mature=0.66, loss_first=0.164, loss_second=0.095, loss_mature=0.135,
            mort_young_cow=0.077, mort_mature=0.122, cull_empty=0.0),
]

if __name__ == "__main__":
    rows = [run(s) for s in SCENARIOS]
    df = pd.DataFrame([{k: v for k, v in r.items() if not k.startswith("_")} for r in rows])
    pd.set_option("display.width", 250, "display.max_columns", 30)
    print(df.T.to_string())
    # Unit test anchor E08
    print("\nE08 check, mature cow W=440 LWG=0.1:", round(dmi(440, 0.1), 3), "kg DM/d")
    print("Per-head kg CH4/yr by class (LC=0.7 for cows):")
    for c in DCCEEW_CLASSES:
        print(f"  {c:10s} {annual_ch4_kg(c, 0.7):6.1f}  AE={ae(c):.2f}")
