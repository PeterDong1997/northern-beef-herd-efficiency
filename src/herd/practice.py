"""SYNTHETIC practice muster table for the workbook's Practice data sheet.

Not real records. Generated with a fixed seed so the answers in the private
practice guide stay valid. Three planted weight entry errors are the data
quality problem for the third PivotTable exercise.
"""
import random

YEARS = [2023, 2024, 2025]
PADDOCKS = ["SYN-PDK-A", "SYN-PDK-B", "SYN-PDK-C", "SYN-PDK-D", "SYN-PDK-E"]
CLASSES = ["Heifer", "First-calf cow", "Mature cow"]
COLUMNS = ["data_label", "record_id", "year", "paddock", "animal_class",
           "animal_id", "pd_result", "fate", "weight_kg"]

EMPTY_BASE = {"Heifer": 0.13, "First-calf cow": 0.25, "Mature cow": 0.18}
EMPTY_PADDOCK_ADD = {"SYN-PDK-D": 0.10, "SYN-PDK-B": -0.05}   # paddock D runs emptier
DIED_BASE = {"Heifer": 0.04, "First-calf cow": 0.09, "Mature cow": 0.06}
DIED_YEAR_MULT = {2023: 1.0, 2024: 1.6, 2025: 0.8}            # 2024 is the poor year
WEIGHT_MEAN = {"Heifer": 330, "First-calf cow": 390, "Mature cow": 440}
# (index in the table, kind): weight typed with an extra digit, or a slipped decimal
PLANTED = {37: "x10", 215: "x10", 402: "x10", 551: "div10"}


def make_practice_records(seed=2026):
    rng = random.Random(seed)
    rows = []
    for year in YEARS:
        for paddock in PADDOCKS:
            for cls in CLASSES:
                for _ in range(rng.randint(8, 22)):
                    p_empty = EMPTY_BASE[cls] + EMPTY_PADDOCK_ADD.get(paddock, 0.0)
                    p_died = DIED_BASE[cls] * DIED_YEAR_MULT[year]
                    n = len(rows) + 1
                    rows.append({
                        "data_label": "SYNTHETIC", "record_id": n, "year": year,
                        "paddock": paddock, "animal_class": cls,
                        "animal_id": f"SYN-{year}-{n:04d}",
                        "pd_result": "Empty" if rng.random() < p_empty else "Pregnant",
                        "fate": "Died" if rng.random() < p_died else "Alive",
                        "weight_kg": round(rng.gauss(WEIGHT_MEAN[cls], 25)),
                    })
    for index, kind in PLANTED.items():
        w = rows[index]["weight_kg"]
        rows[index]["weight_kg"] = w * 10 if kind == "x10" else round(w / 10, 1)
    return rows


def expected_answers(rows):
    """Answers for the three PivotTable exercises, from the rows themselves."""
    def rate(group, key, value):
        out = {}
        for r in rows:
            g = group(r)
            tot, hit = out.get(g, (0, 0))
            out[g] = (tot + 1, hit + (r[key] == value))
        return {g: (hit, tot, hit / tot) for g, (tot, hit) in sorted(out.items())}
    return {
        "empty_by_paddock": rate(lambda r: r["paddock"], "pd_result", "Empty"),
        "died_by_class_year": rate(lambda r: (r["animal_class"], r["year"]), "fate", "Died"),
        "weight_outliers": [(r["record_id"], r["animal_class"], r["weight_kg"])
                            for r in rows if not 150 <= r["weight_kg"] <= 700],
    }
