-- One import: clear staging, BULK INSERT, check, add new items to the mapping,
-- replace the weeks found in the file. A failure changes nothing but the log.
CREATE OR ALTER PROCEDURE trk.run_import @file_path nvarchar(400)
AS
BEGIN
    SET NOCOUNT ON;
    SET XACT_ABORT ON;
    DECLARE @id int, @rows int, @bad int, @new int, @lock int, @msg nvarchar(2000), @sql nvarchar(max);

    INSERT trk.import_log (file_path) VALUES (@file_path);
    SET @id = SCOPE_IDENTITY();

    BEGIN TRY
        BEGIN TRANSACTION;

        -- Staging is shared, so a manual run must not overlap with the job.
        EXEC @lock = sp_getapplock @Resource = 'trk.run_import', @LockMode = 'Exclusive', @LockTimeout = 0;
        IF @lock < 0 THROW 50001, 'Another import is running', 1;

        TRUNCATE TABLE stg.sales;
        SET @sql = N'BULK INSERT stg.sales FROM ''' + REPLACE(@file_path, '''', '''''')
                 + N''' WITH (FORMAT = ''CSV'', FIRSTROW = 2, ROWTERMINATOR = ''0x0a'', MAXERRORS = 0, TABLOCK)';
        EXEC sp_executesql @sql;

        SELECT @rows = COUNT(*),
               @bad = SUM(CASE WHEN TRY_CONVERT(date, week_start, 23) IS NULL
                                 OR DATEDIFF(day, '19000101', TRY_CONVERT(date, week_start, 23)) % 7 <> 0
                                 OR NULLIF(store_code, '') IS NULL
                                 OR NULLIF(item_code, '') IS NULL
                                 OR ISNULL(TRY_CONVERT(decimal(18,3), NULLIF(units, '')), -1) < 0
                                 OR ISNULL(TRY_CONVERT(decimal(18,2), NULLIF(value, '')), -1) < 0
                               THEN 1 ELSE 0 END)
        FROM stg.sales;
        IF @rows = 0 THROW 50002, 'File has no rows', 1;
        IF @bad > 0
        BEGIN
            SET @msg = CONCAT('Rows with bad values: ', @bad);
            THROW 50003, @msg, 1;
        END;
        IF EXISTS (SELECT 1 FROM stg.sales
                   GROUP BY week_start, store_code, item_code HAVING COUNT(*) > 1)
            THROW 50004, 'File has duplicate rows', 1;

        INSERT map.item (item_code)
        SELECT DISTINCT s.item_code FROM stg.sales s
        WHERE NOT EXISTS (SELECT 1 FROM map.item m WHERE m.item_code = s.item_code);
        SET @new = @@ROWCOUNT;

        DELETE t FROM trk.sales t
        WHERE t.week_start IN (SELECT CONVERT(date, week_start, 23) FROM stg.sales);

        INSERT trk.sales (week_start, store_code, item_code, units, value)
        SELECT CONVERT(date, week_start, 23), store_code, item_code,
               CONVERT(decimal(18,3), units), CONVERT(decimal(18,2), value)
        FROM stg.sales;

        UPDATE trk.import_log
        SET status = 'done', row_count = @rows, new_items = @new, finished_at = SYSUTCDATETIME()
        WHERE import_id = @id;
        COMMIT;
    END TRY
    BEGIN CATCH
        IF @@TRANCOUNT > 0 ROLLBACK;
        UPDATE trk.import_log
        SET status = 'failed', message = ERROR_MESSAGE(), finished_at = SYSUTCDATETIME()
        WHERE import_id = @id;
        THROW;  -- SQL Agent must see the failure too
    END CATCH;
END;
GO
