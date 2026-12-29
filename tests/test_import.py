import os
import time

import pymssql
import pytest

from etl.db import SQL_DIR, connect, create_database, run_scripts

FOLDER = os.environ["IMPORT_DIR"]


@pytest.fixture(scope="module")
def conn():
    create_database()
    with connect() as c:
        run_scripts(c)
        yield c


@pytest.fixture(autouse=True)
def clean(conn):
    with conn.cursor() as cur:
        cur.execute("DELETE trk.sales; DELETE map.item; DELETE trk.import_log")
        cur.execute("INSERT map.item (item_code, supplier, category) "
                    "VALUES ('T1', N'A', N'Food'), ('T2', N'B', N'Food')")


def fetch(conn, sql):
    with conn.cursor() as cur:
        cur.execute(sql)
        return cur.fetchall()


def load(conn, name):
    with conn.cursor() as cur:
        cur.execute("EXEC trk.run_import @file_path=%s", (f"{FOLDER}/{name}",))


def supplier_shares(conn):
    return {r[0]: float(r[1]) for r in fetch(conn, "SELECT supplier, share FROM trk.v_supplier_share")}


def test_share_and_corrected_file(conn):
    load(conn, "first.csv")
    assert supplier_shares(conn) == {"A": 0.6, "B": 0.4}
    load(conn, "corrected.csv")
    assert supplier_shares(conn) == {"A": 0.5, "B": 0.5, "Unmapped": 1.0}
    assert float(fetch(conn, "SELECT SUM(value) FROM trk.sales")[0][0]) == 125


def test_new_item_waits_for_mapping(conn):
    load(conn, "corrected.csv")
    assert fetch(conn, "SELECT item_code FROM map.v_unmapped") == [("T3",)]
    assert fetch(conn, "SELECT status, row_count, new_items FROM trk.import_log") == [("done", 3, 1)]
    with conn.cursor() as cur:
        cur.execute("UPDATE map.item SET supplier=N'B', category=N'Food' WHERE item_code='T3'")
    assert supplier_shares(conn) == {"A": 0.4, "B": 0.6}


@pytest.mark.parametrize("name, message", [
    ("bad_units.csv", "bad values: 1"), ("not_monday.csv", "bad values: 1"),
    ("duplicate.csv", "duplicate"), ("empty.csv", "no rows"), ("missing.csv", "missing.csv"),
])
def test_failed_import_changes_only_the_log(conn, name, message):
    load(conn, "first.csv")
    with pytest.raises(pymssql.Error):
        load(conn, name)
    assert supplier_shares(conn) == {"A": 0.6, "B": 0.4}
    assert fetch(conn, "SELECT COUNT(*) FROM map.item") == [(2,)]
    status, text = fetch(conn, "SELECT TOP 1 status, message FROM trk.import_log ORDER BY import_id DESC")[0]
    assert status == "failed" and message in text


def when_ready(cur, sql):
    """The Agent starts later than SQL Server and refuses commands until then."""
    for attempt in range(60):
        try:
            return cur.execute(sql)
        except pymssql.Error as error:
            # 14258: the Agent is starting, 22022: it is not running yet
            if attempt == 59 or not any(code in str(error) for code in ("14258", "22022")):
                raise
            time.sleep(0.5)


def test_agent_job_runs_the_import(conn):
    status_sql = (SQL_DIR / "agent" / "job_status.sql").read_text(encoding="utf-8")
    with conn.cursor() as cur:
        when_ready(cur, (SQL_DIR / "agent" / "create_job.sql").read_text(encoding="utf-8"))
        when_ready(cur, "EXEC msdb.dbo.sp_start_job @job_name=N'Spirits share: weekly import'")
    for _ in range(30):
        rows = fetch(conn, status_sql)
        if rows:
            break
        time.sleep(1)
    assert rows and rows[0][1] == 1, rows
    assert fetch(conn, "SELECT status FROM trk.import_log") == [("done",)]
