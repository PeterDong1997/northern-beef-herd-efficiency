"""Check muster records and estimate model parameters from them.

Implements the validation rules and part of the estimation table in
docs/data_capture_plan.md. The limits below are data quality settings, not
model parameters: they do not change any model output.
"""
import pandas as pd

BCS_ALLOWED = [x / 2 for x in range(2, 11)]  # 1 to 5 in steps of 0.5
WEIGHT_RANGE_KG = {  # plausible range by class (assumption; flag, do not delete)
    "weaner": (60, 350), "heifer": (200, 550), "first_lactation_cow": (250, 600),
    "mature_cow": (280, 700), "bull": (350, 1100),
}
AGE_RANGE = {  # muster year minus birth year (assumption)
    "weaner": (0, 1), "heifer": (1, 3), "first_lactation_cow": (2, 4),
    "mature_cow": (3, 25), "bull": (1, 25),
}
COW_CLASSES = ["heifer", "first_lactation_cow", "mature_cow"]
MISSING_THRESHOLD = 5  # head per mob per muster; each station sets its own
MUSTER_KEY = ["nlis_id", "muster_date", "muster_type"]
Z_95 = 1.959964  # standard normal quantile for a 95% interval


def _prepare(df):
    return df.assign(muster_date=pd.to_datetime(df["muster_date"]),
                     disposal=df["disposal"].fillna("none"))


def reconcile_counts(df):
    """Head counts per mob for each branding/weaning and pregnancy muster.

    missing = opening + added - sold - culled - died - closing, where added is
    branded plus purchased, and closing is the head present and retained.
    """
    df = _prepare(df)
    rows = []
    for mob, records in df.groupby("mob_id"):
        sales = records[records["muster_type"] == "sale"]
        musters = records[records["muster_type"] != "sale"]
        on_hand, last_date = set(), pd.Timestamp.min
        for date, muster in musters.groupby("muster_date"):
            ids = {d: set(g["nlis_id"]) for d, g in muster.groupby("disposal")}
            between = sales[(sales["muster_date"] > last_date) & (sales["muster_date"] <= date)]
            sold = ids.get("sold", set()) | set(between.loc[between["disposal"] == "sold", "nlis_id"])
            culled, died = ids.get("culled", set()), ids.get("died", set())
            closing = ids.get("none", set()) - sold
            added = set(muster["nlis_id"]) - on_hand
            opening = len(on_hand)
            rows.append({
                "mob_id": mob, "muster_date": date, "opening": opening, "added": len(added),
                "sold": len(sold), "culled": len(culled), "died": len(died),
                "closing": len(closing),
                "missing": opening + len(added) - len(sold) - len(culled) - len(died) - len(closing),
            })
            on_hand, last_date = closing, date
    return pd.DataFrame(rows)


def validate(df, missing_threshold=MISSING_THRESHOLD):
    """Violations of rules DQ1 to DQ7: rule, row (index label) and message.

    DQ1 to DQ7 follow the numbering of the rules in the data capture plan.
    DQ7 applies to a mob, so it has no row. Blank bcs and weight_kg pass.

    result.attrs["completeness"] is the share of all rows that are blank, per
    field. It is information, not a violation: many fields are blank by design
    (pd_result at a branding muster, for example).
    """
    records = _prepare(df)
    age = records["muster_date"].dt.year - records["birth_year"]
    low_weight = records["animal_class"].map(lambda c: WEIGHT_RANGE_KG[c][0])
    high_weight = records["animal_class"].map(lambda c: WEIGHT_RANGE_KG[c][1])
    low_age = records["animal_class"].map(lambda c: AGE_RANGE[c][0])
    high_age = records["animal_class"].map(lambda c: AGE_RANGE[c][1])
    presented = ~records["disposal"].isin(["died", "missing"])
    checks = [
        ("DQ1", records["bcs"].notna() & ~records["bcs"].isin(BCS_ALLOWED),
         "bcs not between 1 and 5 in steps of 0.5"),
        ("DQ2", records["foetal_age_months"].notna() & (records["pd_result"] != "pregnant"),
         "foetal age recorded for a cow not recorded as pregnant"),
        ("DQ3", (records["muster_type"] == "pregnancy_diagnosis") & presented
         & records["animal_class"].isin(COW_CLASSES) & records["lactation_status"].isna(),
         "lactation status blank at pregnancy diagnosis"),
        ("DQ4", records.duplicated(MUSTER_KEY), "nlis_id appears more than once in this muster"),
        ("DQ5", (records["weight_kg"] < low_weight) | (records["weight_kg"] > high_weight),
         "weight outside the plausible range for the class"),
        ("DQ6", (age < low_age) | (age > high_age),
         "age from birth_year does not fit the class"),
    ]
    found = [{"rule": rule, "row": i, "message": f"{records.at[i, 'nlis_id']}: {message}"}
             for rule, failed, message in checks for i in records.index[failed]]
    for c in reconcile_counts(df).itertuples():
        if c.missing > missing_threshold:
            found.append({"rule": "DQ7", "row": None, "message":
                          f"{c.mob_id} {c.muster_date:%Y-%m-%d}: {c.missing} head unaccounted for"})
    result = pd.DataFrame(found, columns=["rule", "row", "message"])
    result.attrs["completeness"] = df.isna().mean()
    return result


def wilson_interval(successes, n):
    """95% Wilson score interval (lower, upper) for a proportion; NaN if n is 0."""
    if n == 0:
        return float("nan"), float("nan")
    p, z2 = successes / n, Z_95 ** 2
    centre = p + z2 / (2 * n)
    half = Z_95 * ((p * (1 - p) + z2 / (4 * n)) / n) ** 0.5
    return (centre - half) / (1 + z2 / n), (centre + half) / (1 + z2 / n)


def estimate_parameters(df):
    """Estimates of H01 to H08 and M02, with count n and 95% Wilson interval.

    A record year is a calendar year. Mortality is died plus missing over the
    cows recorded in that year, matching the model's annual step. Only animals
    with a row count: run validate() first to find unrecorded ones.

    Calf loss (H04 to H06, by class at the test) is cows dry with no calf
    branded at the next year's branding muster, over cows pregnant at test. Cows
    with no observation there (culled for age, died, missing) are left out of
    both, because whether they reared a calf is unknown. The excluded column
    counts them (lost to follow-up, H04 to H06 only). Tests in a year with no
    later branding muster in the records are not yet due and are not counted.
    """
    records = _prepare(df).drop_duplicates(MUSTER_KEY)
    records = records[records["animal_class"].isin(COW_CLASSES)]
    out = []

    def add(parameter, group, hits, excluded=None):
        lower, upper = wilson_interval(hits.sum(), len(hits))
        out.append({"parameter": parameter, "group": group, "estimate": hits.mean(),
                    "n": len(hits), "lower": lower, "upper": upper,
                    "excluded": excluded})

    tested = records[(records["muster_type"] == "pregnancy_diagnosis")
                     & records["pd_result"].isin(["pregnant", "empty"])]
    for parameter, cls in zip(["H01", "H02", "H03"], COW_CLASSES):
        add(parameter, cls, tested.loc[tested["animal_class"] == cls, "pd_result"] == "pregnant")

    branding = records[(records["muster_type"] == "branding_weaning")
                       & records["lactation_status"].notna() & records["calf_branded"].notna()]
    next_branding = branding.assign(year=branding["muster_date"].dt.year - 1)
    pregnant = tested[tested["pd_result"] == "pregnant"].assign(
        year=tested["muster_date"].dt.year)
    muster_years = records.loc[records["muster_type"] == "branding_weaning",
                               "muster_date"].dt.year - 1
    due = pregnant[pregnant["year"].isin(muster_years)]
    followed = due.merge(next_branding[["nlis_id", "year", "lactation_status", "calf_branded"]],
            on=["nlis_id", "year"], suffixes=("_at_test", ""))
    lost_calf = (followed["lactation_status"] == "dry") & (followed["calf_branded"] == "no")
    for parameter, cls in zip(["H04", "H05", "H06"], COW_CLASSES):
        seen = followed["animal_class"] == cls
        add(parameter, cls, lost_calf[seen], (due["animal_class"] == cls).sum() - seen.sum())

    cow_years = records.assign(
        year=records["muster_date"].dt.year,
        lost=records["disposal"].isin(["died", "missing"]),
    ).groupby(["nlis_id", "year"]).agg(birth_year=("birth_year", "first"), lost=("lost", "any"))
    age = cow_years.index.get_level_values("year") - cow_years["birth_year"]
    add("H07", "age 2 to 3", cow_years.loc[age.isin([2, 3]), "lost"])
    add("H08", "age 4 and over", cow_years.loc[age >= 4, "lost"])

    # Age culls leave whatever their result, so they are outside the empty cow split.
    empties = tested[(tested["pd_result"] == "empty") & (tested["disposal_reason"] != "age")]
    for status in ["wet", "dry"]:
        add("M02", status, empties.loc[empties["lactation_status"] == status, "disposal"] == "culled")
    return pd.DataFrame(out).astype({"excluded": "Int64"})
