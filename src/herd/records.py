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
    return pd.DataFrame(found, columns=["rule", "row", "message"])


def estimate_parameters(df):
    """Estimates of H01 to H03, H07, H08 and M02, each with its count n.

    A record year is a calendar year. Mortality is died plus missing over the
    cows recorded in that year, matching the model's annual step. Only animals
    with a row count: run validate() first to find unrecorded ones.
    """
    records = _prepare(df).drop_duplicates(MUSTER_KEY)
    records = records[records["animal_class"].isin(COW_CLASSES)]
    out = []

    def add(parameter, group, hits):
        out.append({"parameter": parameter, "group": group,
                    "estimate": hits.mean(), "n": len(hits)})

    tested = records[(records["muster_type"] == "pregnancy_diagnosis")
                     & records["pd_result"].isin(["pregnant", "empty"])]
    for parameter, cls in zip(["H01", "H02", "H03"], COW_CLASSES):
        add(parameter, cls, tested.loc[tested["animal_class"] == cls, "pd_result"] == "pregnant")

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
    return pd.DataFrame(out)
