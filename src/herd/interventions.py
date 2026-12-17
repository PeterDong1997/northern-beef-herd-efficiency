"""Stage 3: management interventions, abatement cost and the Katherine check.

Each intervention is run through the stage 2 engine for 30 years against the S0 herd, so the
results carry the herd changes during the transition, the change in closing herd value and
the yearly change in emissions. Costs are October 2026 dollars: 2019 report values times the
CPI factor I17. All outputs are modelled data, reported as changes from S0.

Abatement (I16) follows the intensity baseline of the ERF beef cattle herd management method
(2015) [S26]: avoided emissions in a year = S0 emissions intensity x the case's liveweight
produced - the case's emissions. The method closed on 30 September 2025, so no carbon income
is counted; the C01 carbon price is shown only as a reference line. The cost of abatement is
the levelised cost: - annualised NPV / annualised avoided t CO2e, both at R01 over R02.

The Katherine herd (J01 to J13) is the published representative herd of Chudleigh, Oxley and
Bowen (2019) [S22], used only to check that the engine ranks the same cases the same way
(V09, V10). It is not a Barkly input. Katherine prices and costs are 2019 values, not adjusted.

Register IDs: I01 to I17 (Barkly interventions), J01 to J13 (Katherine herd and cases),
Y07 to Y09 (engine options added in stage 3).
"""
from dataclasses import replace
from functools import lru_cache

from herd import econ
from herd import emissions as em
from herd.dynamic import Params, appraise, from_scenario, project, steady_state
from herd.model import ACHIEVABLE, BASE, W, Scenario, ae, annual_ch4_kg

CPI_2019 = 1.316               # I17 October 2026 / June quarter 2019 consumer price index [S21]

# ---------------------------------------------------------------- Barkly settings
P_COST = 15.90 * CPI_2019      # I02 wet-season phosphorus, $ per head on hand a year
P_RESPONSE = {                 # I03 sensitivity: Fitzroy deficient-country response
    "conception_factor": 1.09, "breeder_mortality_factor": 0.67, "extra_kg": 10}
P_PHASE = (2, 5)               # I04 response from year 2, full by year 5; costs from year 1
STEER3_KG = 438                # I05 sale weight at 3: steer_1_2 winter weight 326 kg + 112 kg
STEER3_DISCOUNT = 0.13         # I06 $ per kg off the steer price for heavy steers (base case)
GENETICS_LIFT = (0.04, 0.06)   # I08 conception lift, all mating ages: base, sensitivity
GENETICS_PHASE = (4, 13)       # I09 gradual bull replacement: first daughters mated year 4, full year 13
BULL_PREMIUM = 500 * CPI_2019  # I10 extra $ per bull bought
FIRST_CALF_LIFT = 0.02         # I12 first-lactation conception, points
FIRST_CALF_COST = 109.56 * CPI_2019          # I13 $ per pregnant heifer fed
FIRST_CALF_CAPEX = 20_000 * CPI_2019 / 756   # I13 troughs, $ per pregnant heifer, spent in year 1
MORT_FACTOR = 0.5              # I14 female deaths halved (breeders and young females)
LOSS_FACTOR = 0.5              # I15 calf loss halved
HEALTH_LAG = 1                 # I14, I15 benefits from year 2; costs from year 1
HEALTH_COSTS = {               # I14, I15 Katherine reference costs, $ per female treated a year (2019)
    "female_mortality": (5.0, 10.0, 20.0), "calf_loss": (5.0, 10.0, 15.0)}
HEALTH_TREATED = {             # I14, I15 females treated: every female, or females over 12 months
    "female_mortality": "females_on_hand", "calf_loss": "females_over_1"}
VARIANCE_DISCOUNT = 0.04       # I16 sensitivity only: ERF method's 4% discount on the baseline

# Engine class -> DCCEEW class used for emissions (I07 adds steer_2_3)
EMISSION_CLASS = {"f0": "cow_lt1", "m0": "steer_lt1", "f1": "cow_1_2", "m1": "steer_1_2",
                  "m2": "steer_2_3", "cow2": "cow_2_3", "cow": "cow_gt3", "bull": "bull_gt1"}


def sale_kg(sc: Scenario, extra_kg=0.0):
    """Liveweight per head sold, by sale class (M07, I05). Old bulls are not sold in Barkly."""
    return {"steer2": sc.w_steer + extra_kg, "steer3": STEER3_KG + extra_kg,
            "heifer2": sc.w_heifer + extra_kg, "heifer2_empty": sc.w_cull + extra_kg,
            "cow": sc.w_cull + extra_kg, "bull": 0.0}


def barkly(sc: Scenario = BASE, older_steers=False, discount=STEER3_DISCOUNT, extra_kg=0.0) -> Params:
    """Engine settings for a Barkly herd. With older_steers, every steer is held a third year."""
    if extra_kg:
        sc = replace(sc, w_steer=sc.w_steer + extra_kg, w_heifer=sc.w_heifer + extra_kg,
                     w_cull=sc.w_cull + extra_kg)
    p = from_scenario(sc)
    if not older_steers:
        return p
    mean_kg = sum(W["steer_2_3"]) / 4
    return replace(p, steer_sell_at_2=0.0,
                   price={**p.price, "steer3": (STEER3_KG + extra_kg) * (sc.p_steer - discount)},
                   ae_held={**p.ae_held, "m2": ae("steer_2_3")},
                   value={**p.value, "m2": mean_kg * sc.p_steer})


def _lift(preg, points, cap=1.0):
    return {a: min(v + points, cap) for a, v in preg.items()}


def p_response(p: Params) -> Params:
    """I03: conception x 1.09 at every age, capped at the H achievable rates; breeder deaths x 0.67."""
    cap = {2: ACHIEVABLE["preg_heifer"], 3: ACHIEVABLE["preg_first"]}
    r = P_RESPONSE
    return replace(p, preg={a: min(v * r["conception_factor"], cap.get(a, ACHIEVABLE["preg_mature"]))
                            for a, v in p.preg.items()},
                   mort={a: v * r["breeder_mortality_factor"] for a, v in p.mort.items()})


def half_female_deaths(p: Params) -> Params:
    return replace(p, mort={a: v * MORT_FACTOR for a, v in p.mort.items()},
                   mort_ys_female=p.ys_female() * MORT_FACTOR)


def half_calf_loss(p: Params) -> Params:
    return replace(p, loss={a: v * LOSS_FACTOR for a, v in p.loss.items()})


# ---------------------------------------------------------------- emissions by year
@lru_cache(maxsize=None)
def _per_head(cls, lc, gwp="AR5"):
    """t CO2e per head a year: enteric, manure methane and nitrous oxide (E01 to E07, N01 to N12)."""
    g_ch4, g_n2o = em.GWP_SETS[gwp]
    return (annual_ch4_kg(cls, lc) * g_ch4 + em.manure_ch4_kg(cls, lc) * g_ch4
            + em.n_excreted_kg(cls, lc) * em.n2o_per_kg_n() * g_n2o) / 1000


def year_emissions(f: dict, gwp="AR5"):
    """t CO2e for one engine year, full on-farm scope (enteric, manure, N2O and diesel)."""
    lc = {"cow2": f["weaners_from_heifers"] / f["held_cow2"] if f["held_cow2"] else 0.0,
          "cow": (f["weaners"] - f["weaners_from_heifers"]) / f["held_cow"] if f["held_cow"] else 0.0}
    animals = sum(f[f"held_{c}"] * _per_head(cls, round(lc.get(c, 0.0), 6), gwp)
                  for c, cls in EMISSION_CLASS.items())
    return animals + em.diesel_t_co2e(f["ae"], gwp)


def year_liveweight(f: dict, kg: dict, sc: Scenario = BASE):
    """kg liveweight produced: sold less bulls bought (M07)."""
    return sum(f[f"sold_{c}"] * w for c, w in kg.items()) - f["bulls_bought"] * sc.w_bull_buy


# ---------------------------------------------------------------- running a case
@lru_cache(maxsize=None)
def _barkly_base():
    p = barkly()
    start = steady_state(p)
    rows, _ = project(lambda t: p, start)
    return p, start, rows


def _run(label, kind, ids, path, kg=lambda t: sale_kg(BASE), extra_cost=lambda t, f: 0.0,
         capex=None, note=""):
    base_p, start, base_rows = _barkly_base()
    rows, _ = project(path, start, extra_cost=extra_cost, capex=capex)
    return {"label": label, "kind": kind, "ids": ids, "note": note, "base_rows": base_rows,
            "case_rows": rows, "kg": kg, "appraisal": appraise(base_rows, rows)}


def barkly_cases():
    """Every Barkly intervention case (I01 to I15)."""
    base = barkly()
    out = []
    # Phosphorus: Barkly base, cost only; sensitivity with the Fitzroy deficient response
    p_cost = lambda t, f: P_COST * f["head_on_hand"]
    out.append(_run("Phosphorus supplement, no response", "base", "I01, I02", lambda t: base,
                    extra_cost=p_cost, note="Barkly downs country is mostly phosphorus adequate"))
    resp = p_response(barkly(extra_kg=P_RESPONSE["extra_kg"]))
    share = lambda t: econ.ramp(t, *P_PHASE)
    out.append(_run("Phosphorus supplement, deficient-country response", "sensitivity", "I02, I03, I04",
                    lambda t: base.blend(resp, share(t)),
                    kg=lambda t: sale_kg(BASE, P_RESPONSE["extra_kg"] * share(t)), extra_cost=p_cost,
                    note="Only if soil and blood tests show deficiency"))
    # Older steers
    kg3 = lambda t: sale_kg(BASE)
    for disc, kind in ((STEER3_DISCOUNT, "base"), (0.0, "sensitivity")):
        p = barkly(older_steers=True, discount=disc)
        out.append(_run(f"Sell all steers at 3, {'13 c/kg discount' if disc else 'same $/kg'}", kind,
                        "I05, I06, I07", lambda t, p=p: p, kg=kg3))
    # Genetics: gradual bull replacement with fertility-selected bulls
    for lift, kind in zip(GENETICS_LIFT, ("base", "sensitivity")):
        target = replace(base, preg=_lift(base.preg, lift), bull_price=base.bull_price + BULL_PREMIUM)
        out.append(_run(f"Fertility-selected bulls, +{lift * 100:.0f} points conception", kind, "I08, I09, I10",
                        lambda t, target=target: replace(base.blend(target, econ.ramp(t, *GENETICS_PHASE)),
                                                         bull_price=target.bull_price),
                        note="Benefit disappears if all empties are already culled; smaller at high base fertility"))
    # Cull all empties (S1)
    s1 = barkly(econ.scenario("S1"))
    out.append(_run("Cull all empty cows (S1)", "base", "I11",
                    lambda t: base.blend(s1, econ.ramp(t, *econ.PHASE_IN["S1"]))))
    # First-calf heifer feeding
    fed = replace(base, preg={**base.preg, 3: base.preg[3] + FIRST_CALF_LIFT})
    preg_heifers_y1 = _barkly_base()[2][0]["pregnant_heifers"]
    out.append(_run("Feed first-calf heifers before calving", "base", "I12, I13",
                    lambda t: fed if t > 1 else base,
                    extra_cost=lambda t, f: FIRST_CALF_COST * f["pregnant_heifers"],
                    capex={1: FIRST_CALF_CAPEX * preg_heifers_y1}))
    # Female mortality and calf loss halved: priced at the Katherine middle reference cost
    for key, change, ids in (("female_mortality", half_female_deaths, "I14"),
                             ("calf_loss", half_calf_loss, "I15")):
        case = change(base)
        cost = HEALTH_COSTS[key][1] * CPI_2019
        name = "Halve female deaths" if key == "female_mortality" else "Halve calf loss"
        out.append(_run(f"{name}, ${cost:.2f} per female a year", "reference cost", ids,
                        lambda t, case=case: case if t > HEALTH_LAG else base,
                        extra_cost=lambda t, f, cost=cost, n=HEALTH_TREATED[key]: cost * f[n],
                        note="No proven method or cost; see break-even"))
    return out


def break_even(case):
    """$ per female treated a year at which a health case only breaks even (linear in cost)."""
    r, rows = case["appraisal"], case["case_rows"]
    rate = econ.DISCOUNT_RATE
    treated = HEALTH_TREATED["female_mortality" if "I14" in case["ids"] else "calf_loss"]
    cost_pv = sum(c["treatment_cost"] / (1 + rate) ** c["year"] for c in rows)
    females_pv = sum(c[treated] / (1 + rate) ** c["year"] for c in rows)
    return (r["npv"] + cost_pv) / females_pv


def abatement(case, gwp="AR5"):
    """I16: yearly avoided t CO2e against the S0 intensity, and the levelised $ per t."""
    rate, af = econ.DISCOUNT_RATE, econ.annuity_factor()
    b0 = case["base_rows"][0]
    base_intensity = year_emissions(b0, gwp) / year_liveweight(b0, sale_kg(BASE))
    avoided, avoided_disc, d_total = [], [], []
    for b, c in zip(case["base_rows"], case["case_rows"]):
        e = year_emissions(c, gwp)
        baseline = base_intensity * year_liveweight(c, case["kg"](c["year"]))
        avoided.append(baseline - e)
        avoided_disc.append(baseline * (1 - VARIANCE_DISCOUNT) - e)
        d_total.append(e - year_emissions(b, gwp))

    def level(xs):
        return sum(a / (1 + rate) ** t for t, a in enumerate(xs, 1)) / af

    annual_avoided, annual_disc = level(avoided), level(avoided_disc)
    last = case["case_rows"][-1]
    ann = case["appraisal"]["annualised_npv"]
    cost_t = -ann / annual_avoided if annual_avoided > 0 else float("nan")
    return {
        "annualised_avoided_t": annual_avoided, "avoided_t_year30": avoided[-1],
        "delta_total_t_year30": d_total[-1],
        "intensity_year30_kg_per_kg": 1000 * year_emissions(last, gwp) / year_liveweight(last, case["kg"](30)),
        "base_intensity_kg_per_kg": 1000 * base_intensity,
        "cost_per_t": cost_t,
        "annualised_avoided_t_with_4pc_discount": annual_disc,
        "cost_per_t_with_4pc_discount": -ann / annual_disc if annual_disc > 0 else float("nan"),
        "avoided_by_year": avoided,
    }


def macc_rows():
    rows = []
    for case in barkly_cases():
        r, a = case["appraisal"], abatement(case)
        rows.append({
            "intervention": case["label"], "case_type": case["kind"], "register_ids": case["ids"],
            "annualised_npv": r["annualised_npv"], "npv": r["npv"],
            "peak_deficit": r["peak_deficit"], "peak_deficit_year": r["peak_deficit_year"],
            "payback_year": r["payback_year"], "irr": r["irr"],
            "break_even_per_female_yr": break_even(case) if "I14" in case["ids"] or "I15" in case["ids"] else None,
            "weaning_rate_year30": case["case_rows"][-1]["weaning_rate"],
            "breeders_joined_year30": case["case_rows"][-1]["joined"],
            **{k: v for k, v in a.items() if k != "avoided_by_year"},
            "reference_carbon_price": BASE.accu_price,
            "note": case["note"],
        })
    return rows


def yearly_rows():
    rows = []
    for case in barkly_cases():
        a = abatement(case)
        cum = 0.0
        for b, c, flow, av in zip(case["base_rows"], case["case_rows"], case["appraisal"]["flows"],
                                  a["avoided_by_year"]):
            cum = cum * (1 + econ.DISCOUNT_RATE) + flow
            rows.append({"intervention": case["label"], "year": c["year"], "ae": c["ae"],
                         "breeders_joined": c["joined"], "breeders_joined_s0": b["joined"],
                         "weaning_rate": c["weaning_rate"], "delta_net_cash": flow,
                         "cumulative_with_interest": cum, "avoided_t_co2e": av,
                         "delta_total_t_co2e": year_emissions(c) - year_emissions(b)})
    return rows


# ---------------------------------------------------------------- Katherine herd [S22]
KATH_AE = 7400                 # J01 Table 136, p.118
KATH_AE_SCALE = 1.0367         # J05 Table 136 AE weights scaled so 4,722 breeders are mated at 7,400 AE
KATH_HERD_VALUE = 5_097_616    # J09 Table 137, p.119
KATH_HUSBANDRY = 245_248       # J07 Table 137, p.119: husbandry and supplement, all classes


def katherine(value_per_ae=None, cost_scale=None) -> Params:
    """Section 6 starting herd, Katherine region: 7,400 AE, weaning 54.67% (Tables 134 to 137)."""
    ages = range(2, 11)
    k = KATH_AE_SCALE
    ae_held = {"f0": 0.20, "m0": 0.20, "f1": 0.46, "m1": 0.48, "m2": 0.68,   # J05 Table 136
               "cow2": 0.65, "cow": 0.92, "bull": 1.43}
    v = KATH_VALUE_PER_AE if value_per_ae is None else value_per_ae   # J09
    c = KATH_COST_SCALE if cost_scale is None else cost_scale         # J07
    held_value = {**ae_held, "h2": 0.65}
    return Params(
        name="Katherine starting herd", max_age=10,                          # J02 cows sold at 11
        preg=dict(zip(ages, (0.70, 0.20, 0.75, 0.75, 0.75, 0.70, 0.70, 0.65, 0.60))),   # J02 Table 134
        loss=dict(zip(ages, (0.164, 0.095, 0.118, 0.118, 0.118, 0.118, 0.137, 0.137, 0.137))),
        mort=dict.fromkeys(ages, 0.06), pte_cull={a: 1.0 if a == 2 else 0.20 for a in ages},
        mort_ys=0.06, steer_sell_at_2=0.81,                                    # J03 Table 135
        bull_ratio=0.04, bull_replace=0.20, bull_price=2500,                   # J04 Table 137
        bull_salvage_share=28 / 37.8,
        ae_held={c: a * k for c, a in ae_held.items()},
        ae_sold={c: a * k for c, a in {"steer1": 0.24, "steer2": 0.35, "steer3": 0.38, "heifer2": 0.33,
                                        "heifer2_empty": 0.33, "cow": 0.53, "bull": 0.83}.items()},
        ae_lact=0.35 * k,
        # J06 Table 128 net prices; sold females also carry $2.50 a head (Table 131)
        price={"steer1": 802.69, "steer2": 802.69, "steer3": 849.27, "heifer2": 670.67, "heifer2_empty": 670.67,
               "cow": 612.86, "bull": 1165.0},
        cost_held={k: v * c for k, v in {"f0": 17.29, "m0": 25.29, "f1": 19.10, "m1": 19.10,   # J07 Table 131
                                         "m2": 19.10, "cow2": 31.61, "cow": 29.11, "bull": 39.11}.items()},
        value={c: a * k * v for c, a in held_value.items()},
        held_after_pte=True, target_ae=KATH_AE, breedcow_order=True,           # J08, Y08
    )


def _back_solve():
    """J07 and J09: cost scale so husbandry matches Table 137, and $ per held AE for herd value.

    Breedcow charges husbandry on cattle sold during the year as well as those kept, so the
    Table 131 rates on the engine's head on hand come to about 7.5% less than the total."""
    from herd.dynamic import step
    p = katherine(1.0, 1.0)
    s = steady_state(p)
    f = step(p, s)[0]
    husbandry = f["direct_costs"] - f["bulls_bought"] * p.bull_price
    return KATH_HUSBANDRY / husbandry, KATH_HERD_VALUE / s.value(p)


KATH_COST_SCALE, KATH_VALUE_PER_AE = _back_solve()

KATH_P_MINUS = {               # J10 Tables 147 and 151: phosphorus-deficient herd
    "preg": (0.55, 0.20, 0.60, 0.60, 0.60, 0.60, 0.60, 0.55, 0.55, 0.55),
    "pte": (0.25, 0.05), "mort": 0.10, "female": 593.24, "steer": 784.47, "mated": 5117,
    "sell_at_1": 0.0, "sell_at_2": 0.56}   # J13 Table 145: 56% sold at about 30 months, the rest a year later
KATH_P_PLUS = {                # J10 Tables 149 and 151: phosphorus fed
    "preg": (0.70, 0.35, 0.70, 0.70, 0.70, 0.70, 0.70, 0.65, 0.65, 0.65),
    "pte": (1.00, 0.50, 0.25), "mort": 0.03, "female": 715.88, "steer": 820.98, "mated": 4616,
    "sell_at_1": 0.35, "sell_at_2": 1.0}   # J13 Table 146: 35% sold at about 18 months, the rest a year later
KATH_P_COST = {                # J10 Table 152: wet P lick plus dry N and P, $ per head a year
    "f0": 8.74, "m0": 8.74, "f1": 8.04 + 19.11, "m1": 8.04 + 19.11, "m2": 8.04 + 19.11,
    "cow2": 16.08 + 29.12, "cow": 16.08 + 29.12, "bull": 16.08 + 29.12}
KATH_P_PHASE = (2, 5)          # J10 benefits phased in to year 5; costs in full from year 1
KATH_GENETICS_WEANING = 0.0525  # J11 weaning +5.25 points at full effect (Tables 170 and 171)
KATH_GENETICS_CAPEX = 206 * (2500 - 1250)   # J11 replace all bulls in year 1 (Table 165)
KATH_FIRST_CALF = (0.26, 109.56, 20_000)    # J12 conception at 3, $ per heifer fed, troughs (Tables 160 to 162)
KATH_STEER3 = (445, 388, 958.36, 109.09)    # J12 older steers: sale kg, base 3-year kg, gross $, selling $ (Tables 128, 180)


def _kath_p_herd(d):
    """J10 herd with or without phosphorus. AE weights are rescaled so the settled herd mates the
    published number of breeders (Tables 148 and 150): deficient cattle are lighter, so more
    head fit in 7,400 AE."""
    from herd.dynamic import step
    p = katherine()
    ages = range(2, 12)
    preg = dict(zip(ages, d["preg"]))
    loss = {a: 0.164 if a == 2 else 0.095 if a == 3 else 0.118 if a <= 7 else 0.137 for a in ages}
    pte = {a: d["pte"][min(a - 2, len(d["pte"]) - 1)] for a in ages}
    p = replace(p, name="Katherine P herd", max_age=11, preg=preg, loss=loss, pte_cull=pte,
                mort=dict.fromkeys(ages, d["mort"]), mort_ys=d["mort"], steer_sell_at_2=d["sell_at_2"],
                steer_sell_at_1=d["sell_at_1"],
                price={**p.price, "steer1": d["steer"], "steer2": d["steer"], "steer3": d["steer"], "heifer2": d["female"],
                       "heifer2_empty": d["female"], "cow": d["female"]})
    k = step(p, steady_state(p))[0]["joined"] / d["mated"]
    return replace(p, ae_held={c: v * k for c, v in p.ae_held.items()},
                   ae_sold={c: v * k for c, v in p.ae_sold.items()}, ae_lact=p.ae_lact * k)


def _kath_genetics(lift_target=KATH_GENETICS_WEANING):
    """Conception lift at every age that raises steady-state weaning by the published amount."""
    from herd.dynamic import step
    base = katherine()
    def weaning(x):
        p = replace(base, preg=_lift(base.preg, x))
        return step(p, steady_state(p))[0]["weaning_rate"]
    w0, lo, hi = weaning(0.0), 0.0, 0.2
    for _ in range(50):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if weaning(mid) - w0 < lift_target else (lo, mid)
    return (lo + hi) / 2


def katherine_cases():
    """Published Katherine cases, (label, published annualised NPV, base rows, case rows, appraisal)."""
    base = katherine()
    start = steady_state(base)
    base_rows, _ = project(lambda t: base, start)
    out = []

    def add(label, pub, path, **kw):
        rows, _ = project(path, start, **kw)
        out.append((label, pub, base_rows, rows, appraise(base_rows, rows)))

    for cost, pub in zip(HEALTH_COSTS["calf_loss"], (38_605, 12_449, -13_607)):
        case = half_calf_loss(base)
        add(f"Halve calf loss, ${cost:.0f}/female", pub, lambda t, c=case: c if t > HEALTH_LAG else base,
            extra_cost=lambda t, f, c=cost: c * f[HEALTH_TREATED["calf_loss"]])
    for cost, pub in zip(HEALTH_COSTS["female_mortality"], (63_707, 31_048, -34_268)):
        case = half_female_deaths(base)
        add(f"Halve female deaths, ${cost:.0f}/female", pub, lambda t, c=case: c if t > HEALTH_LAG else base,
            extra_cost=lambda t, f, c=cost: c * f[HEALTH_TREATED["female_mortality"]])
    preg3, cost, troughs = KATH_FIRST_CALF
    fed = replace(base, preg={**base.preg, 3: preg3})
    add("Feed first-calf heifers", -69_977, lambda t: fed if t > 1 else base,
        extra_cost=lambda t, f: cost * f["pregnant_heifers"], capex={1: troughs})
    kg, kg3, gross3, selling3 = KATH_STEER3
    per_kg = gross3 / kg3
    for disc, pub in ((0.0, -2_080), (0.10, -42_232)):
        older = replace(base, steer_sell_at_2=0.0, price={**base.price, "steer3": kg * (per_kg - disc) - selling3})
        add(f"Sell all steers at 3, {'same $/kg' if not disc else '10 c/kg less'}", pub, lambda t, o=older: o)
    lift = _kath_genetics()
    improved = replace(base, preg=_lift(base.preg, lift))
    add("Fertility bulls, gradual", 46_329, lambda t: base.blend(improved, econ.ramp(t, 4, 13)))
    add("Fertility bulls, all in year 1", 22_464, lambda t: base.blend(improved, econ.ramp(t, 4, 10)),
        capex={1: KATH_GENETICS_CAPEX})
    # Phosphorus: deficient herd against the fed herd, which needs its own base run
    minus, plus = _kath_p_herd(KATH_P_MINUS), _kath_p_herd(KATH_P_PLUS)
    p_start = steady_state(minus)
    p_base, _ = project(lambda t: minus, p_start)
    p_rows, _ = project(lambda t: minus.blend(plus, econ.ramp(t, *KATH_P_PHASE)), p_start,
                        # J13 Breedcow charges per-head costs on cattle sold during the year too (J07)
                        extra_cost=lambda t, f: KATH_COST_SCALE * sum(f[f"held_{c}"] * v
                                                                     for c, v in KATH_P_COST.items()))
    out.append(("Fix phosphorus deficiency", 332_173, p_base, p_rows, appraise(p_base, p_rows)))
    return out


def katherine_rows():
    rows = []
    for label, pub, _, _, r in katherine_cases():
        rows.append({"case": label, "source": "[S22] Table 2 and section 6",
                     "model_annualised_npv": r["annualised_npv"], "published_annualised_npv": pub,
                     "same_sign": (r["annualised_npv"] > 0) == (pub > 0),
                     "gap": r["annualised_npv"] - pub,
                     "model_peak_deficit": r["peak_deficit"], "model_payback_year": r["payback_year"]})
    model_rank = sorted(rows, key=lambda x: -x["model_annualised_npv"])
    pub_rank = sorted(rows, key=lambda x: -x["published_annualised_npv"])
    for row in rows:
        row["model_rank"] = model_rank.index(row) + 1
        row["published_rank"] = pub_rank.index(row) + 1
    return rows


if __name__ == "__main__":
    import pandas as pd
    pd.set_option("display.width", 250, "display.max_columns", 30)
    print(pd.DataFrame(katherine_rows()).round(0).to_string())
    print(pd.DataFrame(macc_rows()).drop(columns=["note"]).round(2).to_string())
