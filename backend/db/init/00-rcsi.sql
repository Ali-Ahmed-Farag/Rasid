-- Runs against master before rasid-api connects (BD-58). Safe to run again.
-- sqlcmd variable: DatabaseName (the database named in RASID_SQL_CONNECTION).
IF DB_ID(N'$(DatabaseName)') IS NULL
    CREATE DATABASE [$(DatabaseName)];
GO

-- Only when it is off: ROLLBACK IMMEDIATE ends the open transactions of other connections.
IF EXISTS (SELECT 1 FROM sys.databases WHERE name = N'$(DatabaseName)' AND is_read_committed_snapshot_on = 0)
    ALTER DATABASE [$(DatabaseName)] SET READ_COMMITTED_SNAPSHOT ON WITH ROLLBACK IMMEDIATE;
GO
