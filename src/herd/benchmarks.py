"""Published emissions intensity benchmarks set beside comparable model results.

The benchmarks (V04 to V06) are not model inputs. Each model figure is recalculated
on the benchmark's own basis (GWP set, emission sources, live export cattle) so that
the remaining gap can be explained item by item. All model figures are modelled data
for a representative Barkly breeding station.
"""
from herd import emissions as em
from herd.model import BASE, SCENARIOS

# (ID, study, region, published value, unit basis, GWP set, scope, live export cattle)
PUBLISHED = [
    ("V04", "Western Australian beef, FY2018 and FY2019 (AN23111)", "Kimberley", 19.2,
     "kg CO2e per kg liveweight", "AR5", "total", False,
     "Table 2. Excludes land use and land use change. Includes cattle sent to live export. "
     "Enteric methane from the national inventory equation (Charmley et al. 2016), the same one used here"),
    ("V05", "Australian beef, 2010 (Wiedemann et al. 2015)", "Australia", 13.1,
     "kg CO2e per kg liveweight", "AR4", "total", True,
     "Down from 15.3 in 1981. Cradle to farm gate, excludes land use change, excludes the live export herd. "
     "Includes southern and grain-finished systems"),
    ("V06", "Ash et al. 2015, Table 7, baseline", "Victoria River District (NT)", 21.9,
     "kg CO2e per kg beef turned off", "AR2", "enteric", False,
     "Enteric methane only, older inventory equation (35.16 x intake - 34.8 g per day). "
     "GWP 21 inferred (register V06). The paper does not say whether beef is liveweight or carcass weight"),
    ("V06", "Ash et al. 2015, Table 7, baseline", "Northern Queensland", 18.7,
     "kg CO2e per kg beef turned off", "AR2", "enteric", False, "As above"),
]
# Published change from the baseline to the best integrated strategy (Ash et al. 2015, Table 7)
ASH_CHANGE = {"Victoria River District (NT)": (21.9, 16.0), "Northern Queensland": (18.7, 14.3)}
# Published shares of emissions by gas or source (V04, V05)
SHARES = [
    ("V04", "Kimberley (AN23111)", {"methane": 0.88, "nitrous oxide": 0.09, "carbon dioxide": 0.02}),
    ("V05", "Australia 1981 to 2010 (Wiedemann et al. 2015)",
     {"enteric methane": (0.84, 0.88), "nitrous oxide": (0.10, 0.11), "fossil carbon dioxide": (0.03, 0.05)}),
]


def comparison_rows():
    """One row per benchmark: published value and the model on the same basis."""
    s0, s3 = SCENARIOS[0], SCENARIOS[3]
    rows = []
    for vid, study, region, value, unit, gwp, scope, excl, note in PUBLISHED:
        inv0, inv3 = em.inventory(s0, gwp), em.inventory(s3, gwp)
        model0 = em.intensity(inv0, scope, excl)
        model3 = em.intensity(inv3, scope, excl)
        row = {"id": vid, "study": study, "region": region, "published": value, "unit": unit,
               "gwp_set": gwp, "scope": scope, "live_export_excluded": excl,
               "model_s0": model0, "model_s3": model3, "model_s0_minus_published": model0 - value,
               "model_change_s0_to_s3_pct": (model3 / model0 - 1) * 100, "published_change_pct": None,
               "basis_note": note}
        if region in ASH_CHANGE:
            a, b = ASH_CHANGE[region]
            row["published_change_pct"] = (b / a - 1) * 100
        rows.append(row)
    return rows


def share_rows(gwp="AR5"):
    """Model S0 shares of total emissions by source, for comparison with V04 and V05."""
    inv = em.inventory(BASE, gwp)
    total = inv["total"]
    return [{"source": k, "gwp_set": gwp, "t_co2e": inv[k], "share": inv[k] / total}
            for k in ("enteric", "manure_ch4", "n2o", "diesel")]

