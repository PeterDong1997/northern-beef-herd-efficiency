"""Stage 2: 30-year dynamic herd engine.

Projects the breeding herd one year at a time, so the herd structure and the cash flow
change during the transition from one management system to another. The steady-state
model (`herd.model.run`) is the special case where nothing changes from year to year.

Two parameter sets are built here:

- `from_scenario()` maps a stage 1 Barkly scenario onto the engine. Held constant, it
  reproduces `run()` exactly (tests/test_dynamic.py).
- `northern_gulf()` is the Northern Gulf base herd from Bowen et al. (2019) [S17],
  section 5 (Tables 22 to 24, pp.53 to 54), used to reproduce two published cases:
  halving calf loss (Table 82) and feeding first-calf heifers (Table 80).

All outputs are modelled data. Barkly results are reported as changes from S0. The
Northern Gulf herd is the published representative herd, used only to check the engine.

Year timing (one model year, opening herd to opening herd):
1. Heifers that turned 2 are either joined or sold. The number joined is the number that
   would hold the herd at the target AE once it settles under that year's settings (Y01),
   like Dynama's culling targets. If the herd would go over the target AE, the oldest cows
   are sold first, then fewer heifers are joined. AE drifts below target while the herd adjusts.
2. Cows die, conceive, lose calves and wean; empties are culled at pregnancy test and
   cows of the maximum age are sold.
3. Youngstock age one year. Steers are sold at 2, or a share is held and sold at 3.
4. Bulls follow the number of cows joined.

Register IDs: Y01 to Y09 (engine), G01 to G20 (Northern Gulf base herd and cases).
"""
from dataclasses import dataclass, field, replace
from typing import Callable

from herd import econ
from herd.model import BASE, W, Scenario, ae

HELD = ("f0", "m0", "f1", "m1", "m2", "cow2", "cow", "bull")
SOLD = ("steer1", "steer2", "steer3", "heifer2", "heifer2_empty", "cow", "bull")


@dataclass
class Params:
    """One year's herd, price and cost settings. Vectors are keyed by mating age."""
    name: str
    max_age: int                      # cows mated at this age are sold after weaning
    preg: dict                        # conception (pregnancy) rate
    loss: dict                        # foetal and calf loss, pregnancy test to weaning
    mort: dict                        # breeder deaths per year
    pte_cull: dict                    # share of empties culled at pregnancy test
    mort_ys: float                    # youngstock deaths per year
    steer_sell_at_2: float            # share of steers kept to 2 that are sold at 2; the rest are sold at 3
    bull_ratio: float
    bull_replace: float               # share of bulls bought each year
    bull_price: float                 # $ per bull bought
    bull_salvage_share: float         # old bulls sold per bull bought
    ae_held: dict                     # AE per head on hand for the year
    ae_sold: dict                     # AE per head sold during the year
    ae_lact: float                    # extra AE per calf weaned
    price: dict                       # net $ per head sold, by sale class
    cost_held: dict                   # direct cost $ per head on hand per year
    value: dict                       # $ per head for opening and closing herd value
    held_after_pte: bool              # True: cows culled at test or sold at max age are not counted as on hand
    target_ae: float
    mort_ys_female: float | None = None   # Y07 female weaner and yearling deaths; None: same as mort_ys
    breedcow_order: bool = False      # Y08 True: empties sold at test before deaths; calves weaned per cow mated
    steer_sell_at_1: float = 0.0      # Y09 share of steers sold at 1 (as yearlings); the rest are kept to 2

    def ys_female(self):
        return self.mort_ys if self.mort_ys_female is None else self.mort_ys_female

    def blend(self, other, share):
        """Parameters `share` of the way from self to other (numbers and vectors only)."""
        if share <= 0:
            return self
        if share >= 1:
            return other
        out = {}
        for k, v in vars(self).items():
            o = getattr(other, k)
            if k == "mort_ys_female" and (v is not None or o is not None):
                v, o = self.ys_female(), other.ys_female()
            if isinstance(v, dict):
                out[k] = {a: v[a] + share * (o[a] - v[a]) for a in v}
            elif isinstance(v, float) and not isinstance(v, bool):
                out[k] = v + share * (o - v)
            else:
                out[k] = v
        return Params(**out)


@dataclass
class State:
    """Opening herd for a year (head)."""
    f0: float = 0.0          # female weaners
    m0: float = 0.0          # male weaners
    f1: float = 0.0          # heifers 1 to 2
    m1: float = 0.0          # steers 1 to 2
    h2: float = 0.0          # heifers that turned 2, before joining or sale
    m2: float = 0.0          # steers held into their third year
    cows: dict = field(default_factory=dict)   # cows by mating age 3..max_age
    bulls: float = 0.0       # bulls on hand last year

    def heads(self):
        return {"f0": self.f0, "m0": self.m0, "f1": self.f1, "m1": self.m1, "h2": self.h2,
                "m2": self.m2, "cow": sum(self.cows.values()), "bull": self.bulls}

    def value(self, p):
        return sum(h * p.value[c] for c, h in self.heads().items())


def _year(p: Params, s: State, joined_2: float, extra_sold: dict | None = None):
    """Run one year with `joined_2` heifers joined at 2. Linear in joined_2 and extra_sold.

    Calves are counted as weaned in the year their dam is mated (Y05).
    """
    extra_sold = extra_sold or {}
    n = {2: joined_2}
    for a in range(3, p.max_age + 1):
        n[a] = s.cows.get(a, 0.0) - extra_sold.get(a, 0.0)
    nxt, weaners, deaths = {}, 0.0, 0.0
    held = dict.fromkeys(HELD, 0.0)
    sold = dict.fromkeys(SOLD, 0.0)
    sold["heifer2"] = s.h2 - joined_2
    sold["cow"] = sum(extra_sold.values())
    pregnant_heifers, weaners_2 = 0.0, 0.0
    for a in range(2, p.max_age + 1):
        if p.breedcow_order:
            # Y08: test first, sell empties, then deaths fall on the cows kept; calves weaned
            # per cow mated (Breedcow convention, [S22] Tables 134 to 136)
            pregnant = n[a] * p.preg[a]
            culled = 0.0 if a == p.max_age else n[a] * (1 - p.preg[a]) * p.pte_cull[a]
            died = (n[a] - culled) * p.mort[a]
            alive = n[a] - culled - died
            if a == p.max_age:
                sold["cow"] += alive
            else:
                sold["heifer2_empty" if a == 2 else "cow"] += culled
                nxt[a + 1] = alive
        else:
            pregnant = n[a] * (1 - p.mort[a]) * p.preg[a]
            died = n[a] * p.mort[a]
            alive = n[a] - died
            empties = alive * (1 - p.preg[a])
            culled = 0.0 if a == p.max_age else empties * p.pte_cull[a]
            if a == p.max_age:
                sold["cow"] += alive
            else:
                sold["heifer2_empty" if a == 2 else "cow"] += culled
                nxt[a + 1] = alive - culled
        deaths += died
        weaners += pregnant * (1 - p.loss[a])
        if a == 2:
            pregnant_heifers, weaners_2 = pregnant, weaners
        if not p.held_after_pte:
            on_hand = n[a]
        else:
            on_hand = 0.0 if a == p.max_age else n[a] - culled
        held["cow2" if a == 2 else "cow"] += on_hand
    joined = sum(n.values())
    ys, ysf = 1 - p.mort_ys, 1 - p.ys_female()
    s1 = s.m0 * ys
    sold["steer1"] = s1 * p.steer_sell_at_1      # Y09
    s2 = s.m1 * ys
    sold["steer2"] = s2 * p.steer_sell_at_2
    sold["steer3"] = s.m2 * ys
    bulls = p.bull_ratio * joined
    kept = s.bulls * (1 - p.bull_replace)
    bought = max(0.0, bulls - kept)
    sold["bull"] = s.bulls * p.bull_replace * p.bull_salvage_share + max(0.0, kept - bulls)
    held.update(f0=s.f0, m0=s.m0, f1=s.f1, m1=s.m1, m2=s.m2, bull=bulls)

    ae_total = (sum(held[c] * p.ae_held[c] for c in HELD)
                + sum(sold[c] * p.ae_sold[c] for c in SOLD) + weaners * p.ae_lact)
    revenue = sum(sold[c] * p.price[c] for c in SOLD)
    costs = sum(held[c] * p.cost_held[c] for c in HELD) + bought * p.bull_price
    new = State(f0=weaners / 2, m0=weaners / 2, f1=s.f0 * ysf, m1=s1 * (1 - p.steer_sell_at_1), h2=s.f1 * ysf,
                m2=s2 * (1 - p.steer_sell_at_2), cows=nxt, bulls=bulls)
    flows = {
        "ae": ae_total, "joined": joined, "weaners": weaners, "weaning_rate": weaners / joined if joined else 0.0,
        "breeder_deaths": deaths, "heifers_joined": joined_2, "bulls": bulls, "bulls_bought": bought,
        "females_on_hand": s.f0 + s.f1 + held["cow2"] + held["cow"],
        "pregnant_heifers": pregnant_heifers, "weaners_from_heifers": weaners_2,
        "females_over_1": s.f1 + held["cow2"] + held["cow"],
        "head_on_hand": sum(held.values()),
        **{f"held_{c}": held[c] for c in HELD}, **{f"sold_{c}": sold[c] for c in SOLD},
        "revenue": revenue, "direct_costs": costs, "gross_margin": revenue - costs,
    }
    return flows, new


def unit_herd(p: Params):
    """Steady-state year per heifer joined: hold joining at 1 until every age class has filled."""
    s = State()
    for _ in range(p.max_age + 6):
        f, s = _year(p, s, 1.0)
    if f["sold_heifer2"] < -1e-9:
        raise ValueError(f"{p.name}: herd is not self-replacing "
                         f"({f['sold_heifer2']:.3f} surplus heifers per heifer joined)")
    return f, s


def joining_target(p: Params) -> float:
    """Heifers to join each year so the settled herd carries the target AE (Y01)."""
    return p.target_ae / unit_herd(p)[0]["ae"]


def steady_state(p: Params) -> State:
    f, s = unit_herd(p)
    k = p.target_ae / f["ae"]
    return State(f0=s.f0 * k, m0=s.m0 * k, f1=s.f1 * k, m1=s.m1 * k, h2=s.h2 * k, m2=s.m2 * k,
                 cows={a: v * k for a, v in s.cows.items()}, bulls=s.bulls * k)


def step(p: Params, s: State):
    """One year (Y01). Join the steady-state number of heifers for this year's settings, or all
    heifers available if there are fewer. If that would carry more than the target AE, sell the
    oldest cows first, then join fewer heifers, so the herd never goes over carrying capacity.
    The herd can sit below target while it is short of heifers."""
    target = joining_target(p)
    joined_2 = min(s.h2, target)
    a0 = _year(p, s, 0.0)[0]["ae"]
    slope = _year(p, s, 1.0)[0]["ae"] - a0
    extra = {}
    excess = a0 + slope * joined_2 - p.target_ae
    for a in range(p.max_age, 2, -1):
        if excess <= 1e-9:
            break
        cur = _year(p, s, joined_2, extra)[0]["ae"]
        d = cur - _year(p, s, joined_2, {**extra, a: 1.0 + extra.get(a, 0.0)})[0]["ae"]
        take = min(s.cows.get(a, 0.0), excess / d) if d > 0 else 0.0
        extra[a] = take
        excess -= take * d
    held_back = 0.0
    if excess > 1e-9:
        held_back = min(joined_2, excess / slope)
        joined_2 -= held_back
    flows, new = _year(p, s, joined_2, extra)
    flows["joining_target"] = target
    flows["heifer_shortfall"] = max(0.0, target - s.h2)
    flows["heifers_held_back"] = held_back
    flows["extra_cows_sold"] = sum(extra.values())
    return flows, new


# ---------------------------------------------------------------- projection and appraisal
def project(path: Callable[[int], Params], start: State, years: int = econ.YEARS,
            extra_cost: Callable[[int, dict], float] = lambda t, f: 0.0, capex: dict | None = None):
    """Run `years` years. path(t) gives year t's parameters (t = 1..years)."""
    capex = capex or {}
    rows, s = [], start
    for t in range(1, years + 1):
        p = path(t)
        f, s = step(p, s)
        f["year"] = t
        f["treatment_cost"] = extra_cost(t, f)
        f["capex"] = capex.get(t, 0.0)
        f["net_cash"] = f["gross_margin"] - f["treatment_cost"] - f["capex"]
        rows.append(f)
    rows[-1]["closing_herd_value"] = s.value(path(years))
    return rows, s


def appraise(base_rows, case_rows, rate=econ.DISCOUNT_RATE, closing=True):
    """Investan-style comparison of two projections (Y02): NPV with the change in closing herd
    value, annualised NPV, peak deficit with interest, payback year and IRR."""
    years = len(base_rows)
    flows = [c["net_cash"] - b["net_cash"] for b, c in zip(base_rows, case_rows)]
    close = (case_rows[-1]["closing_herd_value"] - base_rows[-1]["closing_herd_value"]) if closing else 0.0
    npv = sum(f / (1 + rate) ** t for t, f in enumerate(flows, 1)) + close / (1 + rate) ** years
    cum, peak, peak_year, payback, cum_path = 0.0, 0.0, None, None, []
    for t, f in enumerate(flows, 1):
        cum = cum * (1 + rate) + f
        cum_path.append(cum)
        if cum < peak:
            peak, peak_year = cum, t
    if peak < 0:
        for t in range(peak_year, years + 1):
            if cum_path[t - 1] >= 0:
                payback = t
                break
    if peak_year == years and payback is None:
        peak_year = "never"
    return {
        "npv": npv, "annualised_npv": npv / econ.annuity_factor(rate, years),
        "peak_deficit": peak, "peak_deficit_year": peak_year, "payback_year": payback,
        "irr": irr(flows[:-1] + [flows[-1] + close]), "closing_value_change": close,
        "flows": flows,
    }


def irr(flows, lo=-0.99, hi=10.0):
    """Internal rate of return by bisection on flows in years 1..n; None if no sign change."""
    def npv(r):
        return sum(f / (1 + r) ** t for t, f in enumerate(flows, 1))
    if not any(f < 0 for f in flows) or not any(f > 0 for f in flows):
        return None
    flo, fhi = npv(lo + 1e-9), npv(hi)
    if flo * fhi > 0:
        return None
    for _ in range(200):
        mid = (lo + hi) / 2
        if npv(mid) * flo > 0:
            lo, flo = mid, npv(mid)
        else:
            hi = mid
    return (lo + hi) / 2


# ---------------------------------------------------------------- Barkly (stage 1 scenarios)
def from_scenario(sc: Scenario) -> Params:
    """Map a stage 1 scenario onto the engine (Y04); parameter IDs as in model.py (H, M, F).

    Settings with no stage 1 equivalent take the value that reproduces run(): all steers
    sold at 2, no AE for stock sold during the year, no lactation AE, no old bulls sold.
    """
    ages = range(2, sc.cull_age + 1)
    w_price = sc.p_steer
    heifer = sc.w_heifer * w_price * sc.heifer_ratio
    cull = sc.w_cull * w_price * sc.cull_ratio
    steer = sc.w_steer * w_price
    mean_w = {c: sum(W[c]) / 4 for c in W}
    return Params(
        name=sc.name, max_age=sc.cull_age,
        preg={a: sc.preg_heifer if a == 2 else sc.preg_first if a == 3 else sc.preg_mature for a in ages},
        loss={a: sc.loss_first if a == 2 else sc.loss_second if a == 3 else sc.loss_mature for a in ages},
        mort={a: sc.mort_young_cow if a <= 3 else sc.mort_mature for a in ages},
        pte_cull={a: sc.cull_empty for a in ages},
        mort_ys=sc.mort_youngstock, steer_sell_at_2=1.0,
        bull_ratio=sc.bull_ratio, bull_replace=sc.bull_replace, bull_price=sc.bull_price,
        bull_salvage_share=0.0,
        ae_held={"f0": ae("cow_lt1"), "m0": ae("steer_lt1"), "f1": ae("cow_1_2"), "m1": ae("steer_1_2"),
                 "m2": ae("steer_1_2"), "cow2": ae("cow_2_3"), "cow": ae("cow_gt3"), "bull": ae("bull_gt1")},
        ae_sold=dict.fromkeys(SOLD, 0.0), ae_lact=0.0,
        price={"steer1": 0.0, "steer2": steer, "steer3": steer, "heifer2": heifer, "heifer2_empty": cull,
               "cow": cull, "bull": 0.0},
        cost_held=dict.fromkeys(HELD, sc.cost_per_head),
        # Y03 opening and closing herd value: mean DCCEEW liveweight (E04) or sale weight (M07)
        # times the stage 1 prices (F01 to F04)
        value={"f0": mean_w["cow_lt1"] * w_price * sc.heifer_ratio, "m0": mean_w["steer_lt1"] * w_price,
               "f1": mean_w["cow_1_2"] * w_price * sc.heifer_ratio, "m1": mean_w["steer_1_2"] * w_price,
               "h2": heifer, "m2": steer, "cow": cull, "bull": sc.bull_price},
        held_after_pte=False, target_ae=sc.total_ae,
    )


def barkly_case(code: str, phase=None, years: int = econ.YEARS, closing=True):
    """S0 to a stage 1 scenario, with parameters blended over the R03 phase-in (Y06)."""
    first, full = phase or econ.PHASE_IN[code]
    base_p = from_scenario(BASE)
    target_p = from_scenario(econ.scenario(code))
    start = steady_state(base_p)
    base_rows, _ = project(lambda t: base_p, start, years)
    case_rows, _ = project(lambda t: base_p.blend(target_p, econ.ramp(t, first, full)), start, years)
    return base_rows, case_rows, appraise(base_rows, case_rows, closing=closing)


# ---------------------------------------------------------------- Northern Gulf base herd [S17]
NG_AE = 1500                        # G01 Table 24, p.54
NG_AE_SCALE = 1.1266                # G09 Table 7 AE weights scaled up so the Table 23 herd is 1,500 AE
NG_VALUE_PER_AE = 749.07            # G16 $ per held AE, so the opening herd is worth $996,850 (Table 24)
NG_LOSS_COST_FEMALES = "females_on_hand"   # G18 treated females: breeders and weaner females


def northern_gulf() -> Params:
    """Section 5 base herd: adequate wet-season phosphorus plus land condition, year 10."""
    ages = range(2, 11)
    s = NG_AE_SCALE
    ae_held = {"f0": 0.20, "m0": 0.20, "f1": 0.47, "m1": 0.49, "m2": 0.68,     # G08 Table 7, p.33
               "cow2": 0.65, "cow": 0.90, "bull": 1.43}
    ae_sold = {"steer1": 0.0, "steer2": 0.29, "steer3": 0.30, "heifer2": 0.26, "heifer2_empty": 0.26,
               "cow": 0.45, "bull": 0.71}
    p_supp = {"f0": 3.33, "m0": 3.33, "f1": 8.33, "m1": 8.33, "m2": 8.33,     # G13 Table 20, p.50
              "cow2": 11.83, "cow": 11.83, "bull": 0.0}
    husbandry = 28.46                                                       # G14 back-solved from Table 24
    return Params(
        name="Northern Gulf section 5 base herd", max_age=10,               # G03 cows sold at 11
        # G02 Table 22, p.53: conception by mating age
        preg={a: 0.78 if a == 2 else 0.45 if a == 3 else 0.70 if a <= 7 else 0.65 if a <= 9 else 0.60
              for a in ages},
        loss={a: 0.164 if a == 2 else 0.095 if a == 3 else 0.118 if a <= 7 else 0.137 for a in ages},
        mort=dict.fromkeys(ages, 0.025),                                     # G04
        pte_cull={a: 1.0 if a == 2 else 0.10 for a in ages},                  # G05
        mort_ys=0.025,                                                       # G04
        steer_sell_at_2=0.83,                                                # G06 p.52
        bull_ratio=0.04, bull_replace=6 / 32, bull_price=5000,               # G07 Table 76, p.105
        bull_salvage_share=5 / 6,
        ae_held={k: v * s for k, v in ae_held.items()},
        ae_sold={k: v * s for k, v in ae_sold.items()}, ae_lact=0.35 * s,
        # G10 to G12 net $ per head, Table 10 selling formula (p.36); G12 heifers back-solved
        # G15 cows culled at test or sold at the maximum age are counted as sold, not on hand
        price={"steer1": 0.0, "steer2": 837.69, "steer3": 829.22, "heifer2": 678.50, "heifer2_empty": 678.50,
               "cow": 661.76, "bull": 1221.0},
        cost_held={k: (husbandry if k != "bull" else 0.0) + v for k, v in p_supp.items()},   # G13, G14
        value={"f0": 0.20 * s * NG_VALUE_PER_AE, "m0": 0.20 * s * NG_VALUE_PER_AE,
               "f1": 0.47 * s * NG_VALUE_PER_AE, "m1": 0.49 * s * NG_VALUE_PER_AE,
               "h2": 0.65 * s * NG_VALUE_PER_AE, "m2": 0.68 * s * NG_VALUE_PER_AE,
               "cow": 0.90 * s * NG_VALUE_PER_AE, "bull": 1.43 * s * NG_VALUE_PER_AE},
        held_after_pte=True, target_ae=NG_AE,
    )


NG_LOSS_COSTS = (5.0, 7.5, 10.0)          # G17 Table 82: $ per female per year
NG_LOSS_CAPEX = (50_000, 75_000, 100_000)  # G17 Table 82: one-off, year 1
NG_LOSS_LAG = 1                            # G19 at least one year before benefits
NG_M8U_COST = 74.49                        # G20 Table 79, p.108: $ per pregnant heifer fed
NG_M8U_CAPEX = 5_000                       # G20 Table 80
NG_M8U_PREG_3 = 0.51                       # G20 p.107: first-lactation conception 45% + 6 points


def ng_calf_loss(cost_per_female=0.0, capex=0.0, years=econ.YEARS):
    """Table 82: halve calf loss in all breeders from year 2; treat all females from year 1."""
    base_p = northern_gulf()
    case_p = replace(base_p, loss={a: v * 0.5 for a, v in base_p.loss.items()})
    start = steady_state(base_p)
    base_rows, _ = project(lambda t: base_p, start, years)
    case_rows, _ = project(lambda t: case_p if t > NG_LOSS_LAG else base_p, start, years,
                           extra_cost=lambda t, f: cost_per_female * f[NG_LOSS_COST_FEMALES],
                           capex={1: capex} if capex else None)
    return base_rows, case_rows, appraise(base_rows, case_rows)


def ng_first_calf(years=econ.YEARS):
    """Table 80: feed pregnant heifers before first calving; conception at 3 rises 45% to 51%."""
    base_p = northern_gulf()
    case_p = replace(base_p, preg={**base_p.preg, 3: NG_M8U_PREG_3})
    start = steady_state(base_p)
    base_rows, _ = project(lambda t: base_p, start, years)
    case_rows, _ = project(lambda t: case_p if t > 1 else base_p, start, years,
                           extra_cost=lambda t, f: NG_M8U_COST * f["pregnant_heifers"],
                           capex={1: NG_M8U_CAPEX})
    return base_rows, case_rows, appraise(base_rows, case_rows)


# Published results to reproduce, [S17] (validation targets V07 and V08, not inputs)
PUBLISHED = {
    "calf_loss_$5/female/yr":    {"npv": 80_900, "annualised_npv": 5_300, "peak_deficit": -6_000, "peak_deficit_year": 1, "payback_year": 4},
    "calf_loss_$7.50/female/yr": {"npv": 35_000, "annualised_npv": 2_300, "peak_deficit": -16_900, "peak_deficit_year": 4, "payback_year": 8},
    "calf_loss_$10/female/yr":   {"npv": -11_000, "annualised_npv": -700, "peak_deficit": -37_000, "peak_deficit_year": None, "payback_year": None},
    "calf_loss_$50k_capital":    {"npv": 125_000, "annualised_npv": 8_100, "peak_deficit": -50_000, "peak_deficit_year": 1, "payback_year": 6},
    "calf_loss_$75k_capital":    {"npv": 101_300, "annualised_npv": 6_600, "peak_deficit": -75_000, "peak_deficit_year": 1, "payback_year": 9},
    "calf_loss_$100k_capital":   {"npv": 77_500, "annualised_npv": 5_000, "peak_deficit": -100_000, "peak_deficit_year": 1, "payback_year": 13},
    "first_calf_heifer_feeding": {"npv": -53_500, "annualised_npv": -3_500, "peak_deficit": -147_100, "peak_deficit_year": "never", "payback_year": None},
}


def ng_cases():
    """Every reproduced Northern Gulf case: (label, base rows, case rows, appraisal)."""
    out = []
    for c, label in zip(NG_LOSS_COSTS, ("$5", "$7.50", "$10")):
        out.append((f"calf_loss_{label}/female/yr", *ng_calf_loss(cost_per_female=c)))
    for c in NG_LOSS_CAPEX:
        out.append((f"calf_loss_${c // 1000}k_capital", *ng_calf_loss(capex=c)))
    out.append(("first_calf_heifer_feeding", *ng_first_calf()))
    return out


def reproduction_rows():
    rows = []
    for label, _, _, r in ng_cases():
        pub = PUBLISHED[label]
        rows.append({"case": label, "source": "[S17] Table 80" if "first_calf" in label else "[S17] Table 82",
                     **{f"model_{k}": r[k] for k in ("npv", "annualised_npv", "peak_deficit",
                                                     "peak_deficit_year", "payback_year", "irr")},
                     **{f"published_{k}": v for k, v in pub.items()},
                     "same_sign": (r["npv"] > 0) == (pub["npv"] > 0),
                     "annualised_gap": r["annualised_npv"] - pub["annualised_npv"]})
    return rows


def barkly_rows():
    """S1 to S3: dynamic engine against the stage 1 ramp (changes from S0)."""
    rows, paths = [], []
    for code in ("S1", "S2", "S3"):
        base_rows, case_rows, r = barkly_case(code)
        no_close = appraise(base_rows, case_rows, closing=False)
        stage1 = econ.evaluate(code)
        rows.append({"scenario": code, "dynamic_npv": r["npv"], "dynamic_annualised_npv": r["annualised_npv"],
                     "dynamic_npv_excl_closing_herd": no_close["npv"],
                     "dynamic_annualised_excl_closing_herd": no_close["annualised_npv"],
                     "closing_herd_value_change": r["closing_value_change"],
                     "stage1_npv": stage1["npv"], "stage1_annualised_npv": stage1["annualised_npv"],
                     "dynamic_share_of_stage1": no_close["npv"] / stage1["npv"],
                     "peak_deficit": r["peak_deficit"], "peak_deficit_year": r["peak_deficit_year"],
                     "payback_year": r["payback_year"],
                     "min_ae": min(c["ae"] for c in case_rows),
                     "years_short_of_heifers": sum(c["heifer_shortfall"] > 0.5 for c in case_rows)})
        cum = 0.0
        for b, c, flow in zip(base_rows, case_rows, r["flows"]):
            cum = cum * (1 + econ.DISCOUNT_RATE) + flow
            paths.append({"scenario": code, "year": c["year"], "ae": c["ae"], "ae_s0": b["ae"],
                          "breeders_joined": c["joined"], "breeders_joined_s0": b["joined"],
                          "weaners": c["weaners"], "weaners_s0": b["weaners"],
                          "heifer_shortfall": c["heifer_shortfall"],
                          "delta_net_cash": flow, "cumulative_with_interest": cum})
    return rows, paths


if __name__ == "__main__":
    p = northern_gulf()
    s = steady_state(p)
    f, _ = step(p, s)
    print({k: round(v, 1) if isinstance(v, float) else v for k, v in f.items()})
    print("herd value", round(s.value(p)))
