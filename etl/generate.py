"""Creates synthetic files in data/. The seed is fixed, so output is stable."""
import csv
import random
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / "data"
WEEKS = ["2026-06-01", "2026-06-08", "2026-06-15"]
BRANDS = {"Сухий корм": ["Мурчик", "Хвостик", "Лапа"], "Вологий корм": ["Мурчик", "Смаколик"]}


def write(name, header, rows):
    with open(DATA / name, "w", newline="", encoding="utf-8") as f:
        csv.writer(f, lineterminator="\n").writerows([header, *rows])


def main():
    rnd = random.Random(3)
    DATA.mkdir(exist_ok=True)
    items = [(f"PF{i:03}", b, c) for i, (b, c) in enumerate(
        [(b, c) for c, brands in BRANDS.items() for b in brands for _ in range(4)], 1)]
    write("item_mapping.csv", ["item_code", "brand", "category"], items)
    for week in WEEKS:
        codes = [i[0] for i in items] + (["PF900"] if week == WEEKS[-1] else [])  # a new item
        rows = []
        for store in range(1, 9):
            for n, code in enumerate(codes):
                units = rnd.randint(2, 60)
                rows.append([week, f"ST{store:02}", code, units, f"{units * (90 + n * 12)}.00"])
        for name in [f"week_{week}.csv"] + (["week_latest.csv"] if week == WEEKS[-1] else []):
            write(name, ["week_start", "store_code", "item_code", "units", "value"], rows)


if __name__ == "__main__":
    main()
