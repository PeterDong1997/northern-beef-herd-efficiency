"""Economic layer: phase-in, 30-year discounted cash flow and break-even costs.

Stage 1 of the model upgrade. All outputs are modelled data for a representative
Barkly breeding station, reported as changes from S0, never as absolute profit.

The herd model is steady state, so the cash flow ramps the steady-state change in
gross margin from the first year of effect to the year of full effect (R03). It does
not model the herd structure in the transition years; that is left to stage 2.
Implementation costs (K01 to K06) stay blank by design (R04): the outputs are the
cost per breeder per year, or the one-off cost, at which each change only breaks even.

Register IDs: R01 to R06, plus the total-emissions cap (R13).
"""
from dataclasses import replace

from herd import emissions as em
from herd.model import BASE, SCENARIOS, run

DISCOUNT_RATE = 0.05          # R01
YEARS = 30                    # R02
PHASE_IN = {                  # R03 (first year of effect, year of full effect)
    "S1": (1, 2),             # culling policy: takes effect at the next pregnancy test
    "S2": (2, 10),            # breeding performance: like land and phosphorus, full by about year 10
    "S3": (2, 10),
}
PHASE_IN_CASES = {            # R03 sensitivity: fast, and genetics-like (first effect year 4, full year 12)
    "fast": (2, 5),
    "base": None,
    "slow": (4, 12),
}
PRICE_RANGE = 0.20            # R05 cattle prices (F01 and F04) moved together, plus and minus
NG_BREAK_EVEN = (9.0, 10.0)   # R04 Northern Gulf calf-loss break-even, $ per breeder per year (2019 prices)
NG_SPEND_LIMIT = 7.50         # R04 Northern Gulf suggested ceiling, $ per breeder per year (2019 prices)

CODES = [s.name.split()[0] for s in SCENARIOS]
NOT_EVALUATED = ("S0", "NF")  # S0 is the base; NF is a contrast, not a management option


def scenario(code):
    return SCENARIOS[CODES.index(code)]


def ramp(year, first, full):
    """Share of the full change reached in a year: 0 before the first year, then linear to 1."""
    if year < first:
        return 0.0
    if year >= full:
        return 1.0
    return (year - first + 1) / (full - first + 1)


def annuity_factor(rate=DISCOUNT_RATE, years=YEARS):
    return (1 - (1 + rate) ** -years) / rate


def cash_flow(delta_gm, first, full, rate=DISCOUNT_RATE, years=YEARS):
    """List of (year, share of full effect, change in gross margin, discounted)."""
    rows = []
    for t in range(1, years + 1):
        share = ramp(t, first, full)
        rows.append((t, share, delta_gm * share, delta_gm * share / (1 + rate) ** t))
    return rows


def evaluate(code, phase=None, price_factor=1.0, rate=DISCOUNT_RATE, years=YEARS):
    """NPV and break-even costs of moving from S0 to a scenario."""
    first, full = phase or PHASE_IN[code]
    prices = dict(p_steer=BASE.p_steer * price_factor, bull_price=BASE.bull_price * price_factor)
    base = run(replace(BASE, **prices))
    sc = run(replace(scenario(code), **prices))
    delta = sc["gross_margin"] - base["gross_margin"]
    flows = cash_flow(delta, first, full, rate, years)
    npv = sum(f[3] for f in flows)
    af = annuity_factor(rate, years)
    return {
        "scenario": code, "first_year": first, "full_year": full, "price_factor": price_factor,
        "discount_rate": rate, "years": years,
        "delta_gm_full": delta, "delta_gm_per_ae_full": delta / BASE.total_ae,
        "npv": npv, "annualised_npv": npv / af,
        "breeders_s0": base["breeders_joined"],
        "break_even_per_breeder_yr": npv / af / base["breeders_joined"],
        "break_even_upfront": npv,
        "share_of_full_value": npv / (delta * af) if delta else float("nan"),
    }


def emissions_cap(code, scope="total", gwp="AR5"):
    """Hold total emissions at S0's level by lowering carrying capacity (R13).

    The herd model and diesel use are linear in carrying capacity, so the capped AE is
    S0 emissions / scenario emissions x 50,000 AE.
    """
    key = "enteric" if scope == "enteric" else "total"
    e0 = em.inventory(BASE, gwp)[key]
    sc = scenario(code)
    e1 = em.inventory(sc, gwp)[key]
    cap = sc.total_ae * e0 / e1
    capped = run(replace(sc, total_ae=cap))
    base, full = run(BASE), run(sc)
    gain_full = full["gross_margin"] - base["gross_margin"]
    gain_cap = capped["gross_margin"] - base["gross_margin"]
    return {
        "scenario": code, "scope": scope, "gwp": gwp,
        "ae_cap": cap, "ae_change": cap - sc.total_ae,
        "emissions_s0_t": e0, "emissions_uncapped_t": e1,
        "emissions_capped_t": em.inventory(replace(sc, total_ae=cap), gwp)[key],
        "delta_gm_uncapped": gain_full, "delta_gm_capped": gain_cap,
        "gain_kept_share": gain_cap / gain_full if gain_full > 0 else float("nan"),
        "delta_lw_t_capped": capped["lw_produced_t"] - base["lw_produced_t"],
    }


if __name__ == "__main__":
    for code in ("S1", "S2", "S3"):
        for case, ph in PHASE_IN_CASES.items():
            r = evaluate(code, ph)
            print(code, case, {k: round(v, 2) if isinstance(v, float) else v for k, v in r.items()})
        print(emissions_cap(code))
        print(emissions_cap(code, "enteric"))
