"""Creates the objects, loads the mapping and imports every weekly file."""
import csv
import os

from .db import connect, create_database, run_scripts
from .generate import DATA, WEEKS


def load_mapping(conn, path):
    with open(path, newline="", encoding="utf-8-sig") as f, conn.cursor() as cur:
        for r in csv.DictReader(f):
            args = (r["brand"] or None, r["category"] or None, r["item_code"])
            cur.execute("UPDATE map.item SET brand=%s, category=%s WHERE item_code=%s", args)
            if cur.rowcount == 0:
                cur.execute("INSERT map.item (brand, category, item_code) VALUES (%s,%s,%s)", args)


def main():
    folder = os.environ["IMPORT_DIR"]  # as SQL Server sees it
    create_database()
    with connect() as conn, conn.cursor() as cur:
        run_scripts(conn)
        load_mapping(conn, DATA / "item_mapping.csv")
        for week in WEEKS:
            cur.execute("EXEC trk.run_import @file_path=%s", (f"{folder}/week_{week}.csv",))
        for title, sql in (
            ("Частка брендів, останній тиждень", "SELECT category, brand, share FROM trk.v_brand_share "
             "WHERE week_start = (SELECT MAX(week_start) FROM trk.sales) ORDER BY category, share DESC"),
            ("Товари без мапінгу", "SELECT item_code, value FROM map.v_unmapped ORDER BY value DESC"),
        ):
            print(title)
            cur.execute(sql)
            for row in cur.fetchall():
                print("  ", *row)


if __name__ == "__main__":
    main()
