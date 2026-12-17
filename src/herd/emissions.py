"""Manure methane, nitrous oxide and diesel emissions, added to enteric methane.

Stage 1 of the model upgrade. All outputs are modelled data for a representative
Barkly breeding station. Equations follow DCCEEW Methodological Guidance V1.2,
Chapter 4 (manure management) and Appendix A, NT defaults.

Register IDs: N01 to N12 (manure and nitrous oxide), D01 to D04 (diesel, urea,
live export), E07 and N11 (global warming potentials). D03: urea supplement
hydrolysis is excluded in stage 1, and supplement nitrogen is not in the
nitrogen intake below.
"""
from math import exp

from herd.model import (AFTER_SEASON, CALVING_SEASON, DAYS, FA_AFTER, FA_CALVING, GWP_CH4, LWG,
                        SEASONS, W, dmi, run)

# ---------- Manure methane: Chapter 4 eq. 4.2.1.1(2) and (3)
B0, RHO, ASH = 0.19, 0.6784, 0.08      # N01 m3 CH4/kg VS; kg/m3; ash fraction of intake
DMD = [0.55, 0.61, 0.57, 0.54]         # N02 dry matter digestibility, NT, spring to winter
MMS_PASTURE = 0.99994                  # N03 share of manure deposited on pasture, Barkly
MCF_PASTURE = 0.0047                   # N04 methane conversion factor, pasture
# ---------- Nitrogen excretion: Chapter 4 eq. 4.2.1.3(3) to (7)
CP = [0.058, 0.092, 0.075, 0.053]      # N05 crude protein of intake, NT, spring to winter
SRW = {"cow": 550, "steer": 660, "bull": 770}   # N06 standard reference weight kg, NT
MILK = {CALVING_SEASON: 4.0, AFTER_SEASON: 3.0}  # N12 milk produced (cows) and drunk (calves), kg/day
# ---------- Nitrous oxide
EF_PRP = 0.002                         # N07 kg N2O-N per kg N deposited, dry tropical zone
N2O_PER_N = 1.57                       # N08 44/28
FRAC_GASM, EF_VOL = 0.21, 0.0018       # N09 share volatilised; EF non-irrigated pasture
FRAC_WET, FRAC_LEACH, EF_LEACH = 0.0, 0.24, 0.011   # N10 Barkly not a leaching zone
# ---------- Global warming potentials (CH4, N2O): E07, N11
GWP_SETS = {"AR5": (GWP_CH4, 265), "AR4": (25, 298), "AR2": (21, 310)}
# ---------- Diesel: Appendix A Table A.4.2.1, scope 1
DIESEL_GJ_PER_KL = 38.6                # D01
DIESEL_KG_PER_GJ = {"co2": 69.9, "ch4": 0.3, "n2o": 0.5}   # D01 kg CO2e per GJ at AR5
DIESEL_L_PER_AE = 14                   # D02 litres per AE per year (back-calculated, low end)
# ---------- Live export
LIVE_EXPORT_STEERS = 1.0               # D04 share of steers sold to live export in S0

STEER_CLASSES = ("steer_lt1", "steer_1_2")
CALF_CLASSES = ("cow_lt1", "steer_lt1")   # classes that drink milk (k = 3, 6)
COW_CLASSES = ("cow_2_3", "cow_gt3")      # classes that lactate (lc above 0)


def _srw(cls):
    return SRW[cls.split("_")[0]]


def _ma(cls, s, lc):
    """Lactation feed adjustment for one season (E06, M10)."""
    if cls in COW_CLASSES and s in (CALVING_SEASON, AFTER_SEASON):
        fa = FA_CALVING if s == CALVING_SEASON else FA_AFTER
        return lc * fa + (1 - lc)
    return 1.0


def manure_ch4_kg(cls, lc=0.0):
    """kg CH4 from manure per head per year, eq. 4.2.1.1(2) and (3) (N01 to N04)."""
    total = 0.0
    for s in range(4):
        i = dmi(W[cls][s], LWG[cls][s], _ma(cls, s, lc))
        vs = (i * (1 - DMD[s]) + 0.04 * i) * (1 - ASH)
        total += vs * B0 * MMS_PASTURE * MCF_PASTURE * RHO * DAYS
    return total


def n_retained(cls, s, lc=0.0):
    """kg N retained per head per day, eq. 4.2.1.3(4) to (7) (N05, N06, N12).

    Level of feeding L is intake over maintenance intake, both with the same
    lactation adjustment, so L = ((a + 0.315 LWG) / a)^2 (eq. 6, read as stated in the register).
    """
    w, lwg = W[cls][s], LWG[cls][s]
    a = 1.185 + 0.00454 * w - 0.0000026 * w ** 2
    lvl = dmi(w, lwg, _ma(cls, s, lc)) / (a ** 2 * _ma(cls, s, lc))
    z = w / _srw(cls)
    mp = lc * MILK.get(s, 0.0) if cls in COW_CLASSES else 0.0
    body = (0.212 - 0.008 * (lvl - 2) - (0.140 - 0.008 * (lvl - 2)) / (1 + exp(-6 * (z - 0.4)))) * lwg * 0.92
    return 0.032 * mp / 6.38 + body / 6.25


def n_excreted_kg(cls, lc=0.0):
    """kg N excreted per head per year, eq. 4.2.1.3(3) (N05, N12)."""
    total = 0.0
    for s in range(4):
        w = W[cls][s]
        i = dmi(w, LWG[cls][s], _ma(cls, s, lc))
        mc = MILK.get(s, 0.0) if cls in CALF_CLASSES else 0.0
        ne = i * CP[s] / 6.25 + 0.032 * mc / 6.38 - n_retained(cls, s, lc) - 1.1e-4 * w ** 0.75 / 6.25
        total += ne * DAYS
    return total


def n2o_per_kg_n(frac_wet=FRAC_WET, ef_prp=EF_PRP):
    """kg N2O per kg N excreted: direct, volatilised and leached (N07 to N10)."""
    return (ef_prp + FRAC_GASM * EF_VOL + frac_wet * FRAC_LEACH * EF_LEACH) * N2O_PER_N


def diesel_t_co2e(total_ae, gwp="AR5", l_per_ae=DIESEL_L_PER_AE):
    """t CO2e from diesel, scope 1 (D01, D02). CH4 and N2O parts are rescaled from AR5."""
    g_ch4, g_n2o = GWP_SETS[gwp]
    a_ch4, a_n2o = GWP_SETS["AR5"]
    kg_per_gj = (DIESEL_KG_PER_GJ["co2"] + DIESEL_KG_PER_GJ["ch4"] * g_ch4 / a_ch4
                 + DIESEL_KG_PER_GJ["n2o"] * g_n2o / a_n2o)
    return total_ae * l_per_ae / 1000 * DIESEL_GJ_PER_KL * kg_per_gj / 1000


def inventory(sc, gwp="AR5", frac_wet=FRAC_WET, ef_prp=EF_PRP, l_per_ae=DIESEL_L_PER_AE, res=None):
    """Emissions by source and class for one scenario, in t CO2e at the chosen GWP set."""
    res = res or run(sc)
    g_ch4, g_n2o = GWP_SETS[gwp]
    per_n = n2o_per_kg_n(frac_wet, ef_prp)
    by_class = {}
    for cls, head in res["_heads"].items():
        lc = res["_lc"].get(cls, 0.0)
        n_kg = head * n_excreted_kg(cls, lc)
        by_class[cls] = {
            "enteric": res["_ch4"][cls] * g_ch4,
            "manure_ch4": head * manure_ch4_kg(cls, lc) / 1000 * g_ch4,
            "n2o": n_kg * per_n / 1000 * g_n2o,
            "n_excreted_t": n_kg / 1000,
        }
    out = {src: sum(v[src] for v in by_class.values()) for src in ("enteric", "manure_ch4", "n2o", "n_excreted_t")}
    out["diesel"] = diesel_t_co2e(sc.total_ae, gwp, l_per_ae)
    out["total"] = out["enteric"] + out["manure_ch4"] + out["n2o"] + out["diesel"]
    out["lw_produced_kg"] = res["_lw_produced_kg"]
    out["_by_class"] = by_class
    out["_res"] = res
    return out


def intensity(inv, scope="total", exclude_live_export=False, share=LIVE_EXPORT_STEERS):
    """kg CO2e per kg liveweight produced.

    scope: "enteric" or "total". With exclude_live_export, the share of steers that is
    live exported is removed: all emissions of the steer classes, plus the rest of the
    station's emissions in proportion to the steers' share of liveweight sold (D04).
    """
    res = inv["_res"]
    sources = ["enteric"] if scope == "enteric" else ["enteric", "manure_ch4", "n2o"]
    e = sum(inv[s] for s in sources) + (inv["diesel"] if scope == "total" else 0.0)
    lw = inv["lw_produced_kg"]
    if exclude_live_export:
        steer_e = sum(inv["_by_class"][c][s] for c in STEER_CLASSES for s in sources)
        steer_lw = res["_lw_sold_steers_kg"]
        lw_share = steer_lw / res["_lw_sold_kg"]
        e -= share * (steer_e + (e - steer_e) * lw_share)
        lw -= share * steer_lw
    return e * 1000 / lw

