-- Runs after the migrations, as an admin login (BD-57). Safe to run again.
-- sqlcmd variables: DatabaseName, PipelinesPassword (from the environment, without single quotes).
USE [$(DatabaseName)];
GO

IF SUSER_ID(N'rasid_pipelines') IS NULL
    CREATE LOGIN rasid_pipelines WITH PASSWORD = N'$(PipelinesPassword)';
ELSE
    ALTER LOGIN rasid_pipelines WITH PASSWORD = N'$(PipelinesPassword)';
GO

IF USER_ID(N'rasid_pipelines') IS NULL
    CREATE USER rasid_pipelines FOR LOGIN rasid_pipelines;
ELSE
    ALTER USER rasid_pipelines WITH LOGIN = rasid_pipelines;
GO

-- Nothing else is granted, so every other table is denied by default.
GRANT SELECT ON dbo.ScanTrendFacts TO rasid_pipelines;
GRANT SELECT, INSERT, UPDATE, DELETE ON dbo.TrendDailyCategoryCounts TO rasid_pipelines;
GRANT SELECT, INSERT, UPDATE, DELETE ON dbo.TrendDailyDomainCounts TO rasid_pipelines;
GO
