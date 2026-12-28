# Share tracker: supplier share in a retail chain

Sector: B2C, spirits. Real data: weekly orders of the Hy-Vee stores in Des Moines, Iowa, 31 August to 4 October 2026.

A CSV arrives every week. SQL Server loads the file, adds new items to the mapping and calculates each supplier's share of its category.

```
CSV → BULK INSERT → stg.sales → checks → map.item → trk.sales → trk.v_supplier_share
              (all inside trk.run_import, started by SQL Agent)
```

## How it works

- **Reloading.** A corrected file replaces its own weeks, without duplicates.
- **New items.** An unknown code goes into `map.item` without a supplier and appears in the report as "Unmapped", so the total still matches the file. `map.v_unmapped` lists what to fill in. In the sample, 100 items first appear in week five.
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

## Data

[Iowa Liquor Sales, 2026](https://catalog.data.gov/dataset/iowa-liquor-sales-2026), State of Iowa, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).

The figures are what stores order from the state wholesaler, not sales to shoppers. Changes: rows are summed by week, store and item, and detailed categories are grouped by the first three digits of their code. `python -m etl.prepare <source.zip>` rebuilds `data/`.
