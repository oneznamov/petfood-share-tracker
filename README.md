# Share tracker: brand share in a pet store chain

Sector: B2C, pet food. All data is synthetic and the brands are fictional.

The chain sends a sales CSV every week. SQL Server loads the file, adds new items to the mapping and calculates each brand's share of its category.

```
CSV → BULK INSERT → stg.sales → checks → map.item → trk.sales → trk.v_brand_share
              (all inside trk.run_import, started by SQL Agent)
```

## How it works

- **Reloading.** A corrected file replaces its own weeks, without duplicates.
- **New items.** An unknown code goes into `map.item` without a brand and appears in the report as "Unmapped", so the total still matches the file. `map.v_unmapped` lists what to fill in.
- **Errors.** An empty file, duplicates, bad numbers or a week that does not start on Monday stop the import. The data stays unchanged, the reason goes to `trk.import_log`, and the SQL Agent job is marked as failed.
- **Overlapping runs.** A manual import and the job cannot run at the same time.

## Design decisions

- **All logic is in one procedure.** Manual runs, SQL Agent and the tests execute the same code.
- **A new item does not stop the import.** The report is needed on Monday morning and the mapping can be filled in later: the view then applies it to every week.
- **The log is written outside the import transaction.** The reason for a failure survives the rollback.
- **Errors are passed on with `THROW`.** Otherwise SQL Agent would report success.

The SQL Server login needs `ADMINISTER BULK OPERATIONS` and access to the file folder. Item and store codes must be in Latin characters: `BULK INSERT` on Linux does not support `CODEPAGE`.

## Running it

Requires Python 3.9+ and SQL Server 2017 or later.

```bash
pip install -r requirements.txt
export MSSQL_PASSWORD='...'            # also MSSQL_HOST, MSSQL_PORT, MSSQL_USER, MSSQL_DB
export IMPORT_DIR='/var/opt/import'    # file folder as SQL Server itself sees it
python -m etl.run
```

Copy `data/week_*.csv` to that folder first. The tests also need the files from `tests/files/` there. They clear the tables, so run `python -m pytest` on a separate database.

`sql/agent/create_job.sql` creates the weekly job: set the database and file path in it. `sql/agent/job_status.sql` shows the latest result.

GitHub Actions runs the tests on SQL Server 2022, including a job run through SQL Agent.
