-- Weekly import, Mondays at 07:00. Set the database and the file path before running.
DECLARE @db sysname = N'spirits_share',
        @file nvarchar(400) = N'/var/opt/import/week_latest.csv',
        @job sysname = N'Spirits share: weekly import';
DECLARE @command nvarchar(max) =
    N'EXEC trk.run_import @file_path = N''' + REPLACE(@file, '''', '''''') + N''';';

IF EXISTS (SELECT 1 FROM msdb.dbo.sysjobs WHERE name = @job)
    EXEC msdb.dbo.sp_delete_job @job_name = @job;

EXEC msdb.dbo.sp_add_job @job_name = @job;
EXEC msdb.dbo.sp_add_jobstep @job_name = @job, @step_name = N'Import', @subsystem = N'TSQL',
     @database_name = @db, @command = @command, @retry_attempts = 2, @retry_interval = 10;
EXEC msdb.dbo.sp_add_jobschedule @job_name = @job, @name = N'Mondays 07:00',
     @freq_type = 8, @freq_interval = 2, @freq_recurrence_factor = 1, @active_start_time = 70000;
EXEC msdb.dbo.sp_add_jobserver @job_name = @job, @server_name = N'(local)';
