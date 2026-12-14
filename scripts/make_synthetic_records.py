"""Write SYNTHETIC Tier B muster records to data/synthetic/muster_records.csv.

Not real records. Pregnancy, calf loss, mortality and culling chances are the S0
values in herd.model. Run: .venv/bin/python scripts/make_synthetic_records.py
"""
import random
from pathlib import Path

import pandas as pd

from herd.model import BASE, W

OUT = Path(__file__).resolve().parents[1] / "data" / "synthetic" / "muster_records.csv"
SEED = 2026
YEARS = [2024, 2025]
START_AGES = {2: 80, 3: 60, 4: 30, 5: 25, 6: 20, 7: 18, 8: 14, 9: 8, 10: 5}  # 260 cows
NEW_HEIFERS = 60          # join in the second year
WET_SHARE = 0.5           # lactating share of cows after their first calf
MISSING_SHARE = 0.5       # share of losses recorded as missing, not died
MOBS = 3
COLUMNS = [
    "data_label", "nlis_id", "pic", "mob_id", "paddock_id", "muster_date", "muster_type",
    "animal_class", "birth_year", "weight_kg", "bcs", "lactation_status", "calf_branded", "pd_result",
    "foetal_age_months", "pd_operator_id", "disposal", "disposal_reason",
    "sale_weight_kg", "price_c_per_kg",
]


def make_records(seed=SEED):
    """Clean synthetic records: they pass every validation rule."""
    rng = random.Random(seed)
    calf_rng = random.Random(f"calf-{seed}")  # own stream: leaves the other draws as they were
    cows, rows = [], []

    def join(age, year):
        number = len(cows) + 1
        cows.append({"nlis_id": f"SYN{number:05d}", "birth_year": year - age,
                     "mob": number % MOBS + 1, "on_hand": True})

    for age, count in START_AGES.items():
        for _ in range(count):
            join(age, YEARS[0])

    for year in YEARS:
        if year > YEARS[0]:
            for _ in range(NEW_HEIFERS):
                join(2, year)
        for cow in [c for c in cows if c["on_hand"]]:
            age = year - cow["birth_year"]
            cls = "heifer" if age == 2 else "first_lactation_cow" if age == 3 else "mature_cow"
            preg = {2: BASE.preg_heifer, 3: BASE.preg_first}.get(age, BASE.preg_mature)
            mortality = BASE.mort_young_cow if age <= 3 else BASE.mort_mature
            lost_at = rng.choice(["April", "September"]) if rng.random() < mortality else None
            lost_as = "missing" if rng.random() < MISSING_SHARE else "died"
            lactation = "wet" if age > 2 and rng.random() < WET_SHARE else "dry"
            if year > YEARS[0]:  # follows last year's pregnancy test
                loss = cow.get("loss_chance")  # None if she was not pregnant
                reared = loss is not None and calf_rng.random() >= loss
                lactation = "wet" if reared else "dry"
            calf = "yes" if lactation == "wet" else "no"

            def record(date, muster_type, season, **extra):
                weight_class = "cow_2_3" if age <= 3 else "cow_gt3"
                base = {
                    "data_label": "SYNTHETIC", "nlis_id": cow["nlis_id"], "pic": "SYNTHETIC",
                    "mob_id": f"SYN-MOB-{cow['mob']}", "paddock_id": f"SYN-PDK-{cow['mob']}",
                    "muster_date": f"{year}-{date}", "muster_type": muster_type,
                    "animal_class": cls, "birth_year": cow["birth_year"], "disposal": "none",
                }
                if extra.get("disposal") not in ("died", "missing"):  # seen at the crush
                    base["weight_kg"] = round(W[weight_class][season] + rng.gauss(0, 25))
                    base["bcs"] = rng.choice([2.0, 2.5, 3.0, 3.0, 3.5, 4.0])
                    base["lactation_status"] = lactation
                    if muster_type == "branding_weaning":
                        base["calf_branded"] = calf
                rows.append({**base, **extra})

            if lost_at == "April":
                record("04-15", "branding_weaning", 2, disposal=lost_as)
                cow["on_hand"] = False
                continue
            record("04-15", "branding_weaning", 2)
            if lost_at == "September":
                record("09-15", "pregnancy_diagnosis", 0, disposal=lost_as)
                cow["on_hand"] = False
                continue

            pregnant = rng.random() < preg
            by_age = {2: BASE.loss_first, 3: BASE.loss_second}
            cow["loss_chance"] = by_age.get(age, BASE.loss_mature) if pregnant else None
            result = {"pd_result": "pregnant" if pregnant else "empty",
                      "pd_operator_id": "SYN-OP-1"}
            if pregnant:
                result["foetal_age_months"] = rng.choice([x / 2 for x in range(2, 13)])
            reason = None
            if age >= BASE.cull_age:
                reason = "age"
            elif not pregnant and rng.random() < BASE.cull_empty:
                reason = "empty"
            if reason:
                price = round(BASE.p_steer * BASE.cull_ratio * 100)
                result.update(disposal="culled", disposal_reason=reason,
                              sale_weight_kg=BASE.w_cull, price_c_per_kg=price)
                cow["on_hand"] = False
            record("09-15", "pregnancy_diagnosis", 0, **result)
    return pd.DataFrame(rows, columns=COLUMNS)


def plant_errors(clean):
    """Copy of the records with deliberate errors, and the (rule, row) of each."""
    dirty = clean.copy()
    at_test = dirty[(dirty["muster_type"] == "pregnancy_diagnosis")
                    & (dirty["disposal"] == "none")]
    empty_row = at_test[at_test["pd_result"] == "empty"].index[0]
    bcs_row, blank_row, copied_row = at_test[at_test["pd_result"] == "pregnant"].index[:3]
    dirty.loc[bcs_row, "bcs"] = 6.0
    dirty.loc[empty_row, "foetal_age_months"] = 3.0
    dirty.loc[blank_row, "lactation_status"] = None
    duplicate_row = len(dirty)
    dirty.loc[duplicate_row] = dirty.loc[copied_row]
    return dirty, [("DQ1", bcs_row), ("DQ2", empty_row), ("DQ3", blank_row),
                   ("DQ4", duplicate_row)]


if __name__ == "__main__":
    dirty, planted = plant_errors(make_records())
    OUT.parent.mkdir(parents=True, exist_ok=True)
    dirty.to_csv(OUT, index=False)
    print(f"SYNTHETIC: {len(dirty)} rows, {dirty['nlis_id'].nunique()} cows, "
          f"{len(planted)} planted errors -> {OUT}")
