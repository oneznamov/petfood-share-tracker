-- Last result of the job. run_status: 0 failed, 1 succeeded, 2 retry, 3 cancelled.
SELECT TOP (1) j.name, h.run_status, h.run_date, h.run_time, h.message
FROM msdb.dbo.sysjobs j
JOIN msdb.dbo.sysjobhistory h ON h.job_id = j.job_id AND h.step_id = 0
WHERE j.name = N'Spirits share: weekly import'
ORDER BY h.instance_id DESC;
