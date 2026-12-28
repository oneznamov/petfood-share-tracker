"""Builds data/ from the source file: python -m etl.prepare iowa_liquor_sales_2026.zip

Source: State of Iowa, Iowa Liquor Sales, 2026 (CC BY 4.0)
https://catalog.data.gov/dataset/iowa-liquor-sales-2026
Keeps purchases of the Hy-Vee stores in Des Moines for five weeks. The mapping is
built from the first four weeks, so items first sold in week five arrive unmapped.
"""
import csv
import io
import sys
import zipfile
from collections import defaultdict
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / "data"
FIRST_WEEK = date(2026, 8, 31)
WEEKS = [(FIRST_WEEK + timedelta(weeks=n)).isoformat() for n in range(5)]
# The first three digits of the state category code.
CATEGORY = {"101": "Whiskey", "102": "Tequila", "103": "Vodka", "104": "Gin", "105": "Brandy",
            "106": "Rum", "107": "Cocktails", "108": "Liqueurs and schnapps"}


def write(name, header, rows):
    with open(DATA / name, "w", newline="", encoding="utf-8") as f:
        csv.writer(f, lineterminator="\n").writerows([header, *rows])


def main(source):
    DATA.mkdir(exist_ok=True)
    sales = {w: defaultdict(lambda: [0, Decimal(0)]) for w in WEEKS}
    items = {}
    with zipfile.ZipFile(source) as z:
        for name in z.namelist():
            with z.open(name) as raw:
                for r in csv.DictReader(io.TextIOWrapper(raw, "utf-8-sig")):
                    if not r["store_name"].upper().startswith("HY-VEE") or r["store_city"].upper() != "DES MOINES":
                        continue
                    day = date.fromisoformat(r["ordered_on"][:10])
                    week = (day - timedelta(days=day.weekday())).isoformat()
                    if week not in sales:
                        continue
                    total = sales[week][r["store_no"], r["item_no"]]
                    total[0] += int(float(r["sales_bottles"]))
                    total[1] += Decimal(r["sales_dollars"])
                    if week != WEEKS[-1]:
                        items[r["item_no"]] = (r["item_no"], " ".join(r["vendor_name"].split()),
                                               CATEGORY.get(r["category_code"][:3], "Other"))
    write("item_mapping.csv", ["item_code", "supplier", "category"], sorted(items.values()))
    for week, totals in sales.items():
        rows = [[week, store, item, units, value] for (store, item), (units, value) in sorted(totals.items())]
        for name in [f"week_{week}.csv"] + (["week_latest.csv"] if week == WEEKS[-1] else []):
            write(name, ["week_start", "store_code", "item_code", "units", "value"], rows)


if __name__ == "__main__":
    main(sys.argv[1])
