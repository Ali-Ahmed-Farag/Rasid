using System.Data;
using System.Data.Common;
using Microsoft.EntityFrameworkCore;
using Microsoft.EntityFrameworkCore.Storage;
using Microsoft.Extensions.Options;
using Rasid.Application.Common;
using Rasid.Application.Interfaces;
using Rasid.Application.Options;
using Rasid.Domain.Enums;

namespace Rasid.Infrastructure.Persistence;

/// <summary>
/// raw SQL ذري على ScanJobs (الاستثناء الوحيد من "مفيش Repositories"). مفيش logger عمدًا:
/// ما نسجلش أي محتوى. الوقت من IClock.
/// </summary>
public sealed class ScanJobClaimer : IScanJobClaimer
{
    private const int MaxClaimIterations = 50;

    private const string ClaimSql = """
        DECLARE @claimed TABLE (Id uniqueidentifier, ScanId uniqueidentifier, AttemptCount int, LastErrorCode nvarchar(40));

        WITH candidate AS (
            SELECT TOP (1) *
            FROM dbo.ScanJobs WITH (ROWLOCK, UPDLOCK, READPAST)
            WHERE ((State = N'Queued' AND NextAttemptAt <= @now)
                OR (State = N'Running' AND LeaseUntil < @now))
              -- مهمة الصورة هي اللي ليها TempFileRef طول ما هي Queued أو Running.
              AND (@filter = 0
                OR (@filter = 1 AND TempFileRef IS NOT NULL)
                OR (@filter = 2 AND TempFileRef IS NULL))
            ORDER BY NextAttemptAt
        )
        UPDATE candidate
        SET State = N'Running', WorkerId = @worker, AttemptCount = AttemptCount + 1,
            LeaseUntil = @lease, UpdatedAt = @now
        OUTPUT inserted.Id, inserted.ScanId, inserted.AttemptCount, inserted.LastErrorCode INTO @claimed;

        UPDATE s SET Status = N'Processing'
        FROM dbo.Scans s INNER JOIN @claimed c ON c.ScanId = s.Id
        WHERE s.Status = N'Pending';

        SELECT c.Id, c.ScanId, c.AttemptCount, c.LastErrorCode, s.Status, s.InputType, s.Content, s.TempFileRef, s.DeadlineAt
        FROM @claimed c INNER JOIN dbo.Scans s ON s.Id = c.ScanId;
        """;

    private const string FailClaimedSql = """
        UPDATE dbo.Scans
        SET Status = N'Failed', ErrorCode = @code, Content = NULL, TempFileRef = NULL
        WHERE Id = @scanId AND Status IN (N'Pending', N'Processing');

        UPDATE dbo.ScanJobs
        SET State = N'Failed', LastErrorCode = @code, LeaseUntil = NULL, WorkerId = NULL, TempFileRef = NULL, UpdatedAt = @now
        WHERE Id = @jobId;
        """;

    private const string DiscardClaimedSql = """
        UPDATE dbo.ScanJobs
        SET State = N'Cancelled', LeaseUntil = NULL, WorkerId = NULL, TempFileRef = NULL, UpdatedAt = @now
        WHERE Id = @jobId;
        """;

    private const string FailExpiredSql = """
        DECLARE @failed TABLE (Id uniqueidentifier, TempFileRef nvarchar(100));

        UPDATE dbo.Scans
        SET Status = N'Failed', ErrorCode = @code, Content = NULL, TempFileRef = NULL
        OUTPUT inserted.Id, deleted.TempFileRef INTO @failed
        WHERE Status IN (N'Pending', N'Processing') AND DeadlineAt < @now;

        UPDATE j
        SET State = N'Failed', LastErrorCode = @code, LeaseUntil = NULL, WorkerId = NULL, TempFileRef = NULL, UpdatedAt = @now
        FROM dbo.ScanJobs j INNER JOIN @failed f ON f.Id = j.ScanId
        WHERE j.State IN (N'Queued', N'Running');

        SELECT TempFileRef FROM @failed;
        """;

    private readonly AppDbContext _db;
    private readonly IClock _clock;
    private readonly ScanOptions _options;
    private readonly ITempFileStore _tempFiles;

    public ScanJobClaimer(AppDbContext db, IClock clock, IOptions<ScanOptions> options, ITempFileStore tempFiles)
    {
        _db = db;
        _clock = clock;
        _options = options.Value;
        _tempFiles = tempFiles;
    }

    public async Task<ClaimedJob?> ClaimNextAsync(
        string workerId,
        ClaimFilter filter = ClaimFilter.Any,
        CancellationToken cancellationToken = default)
    {
        for (var i = 0; i < MaxClaimIterations; i++)
        {
            var (job, skipped) = await TryClaimOnceAsync(workerId, filter, cancellationToken);

            if (job is not null)
            {
                return job;
            }

            if (!skipped)
            {
                return null;
            }
        }

        return null;
    }

    public async Task<bool> HeartbeatAsync(Guid jobId, string workerId, CancellationToken cancellationToken = default)
    {
        var now = _clock.UtcNow;
        var lease = now.AddSeconds(_options.LeaseSeconds);

        var rows = await _db.Database.ExecuteSqlInterpolatedAsync(
            $"UPDATE dbo.ScanJobs SET LeaseUntil = {lease}, UpdatedAt = {now} WHERE Id = {jobId} AND WorkerId = {workerId} AND State = N'Running'",
            cancellationToken);

        return rows > 0;
    }

    public async Task<bool> ScheduleRetryAsync(Guid jobId, string workerId, TimeSpan delay, string errorCode, CancellationToken cancellationToken = default)
    {
        var now = _clock.UtcNow;
        var next = now.Add(delay);

        var rows = await _db.Database.ExecuteSqlInterpolatedAsync(
            $"UPDATE dbo.ScanJobs SET State = N'Queued', NextAttemptAt = {next}, LeaseUntil = NULL, WorkerId = NULL, LastErrorCode = {errorCode}, UpdatedAt = {now} WHERE Id = {jobId} AND WorkerId = {workerId} AND State = N'Running'",
            cancellationToken);

        return rows > 0;
    }

    public async Task<int> FailExpiredAsync(CancellationToken cancellationToken = default)
    {
        var now = _clock.UtcNow;

        await using var transaction = await _db.Database.BeginTransactionAsync(cancellationToken);

        await using var command = CreateCommand(
            transaction,
            FailExpiredSql,
            ("@code", ErrorCodes.AiTimeout),
            ("@now", now));

        var count = 0;
        var fileRefs = new List<string>();

        await using (var reader = await command.ExecuteReaderAsync(cancellationToken))
        {
            while (await reader.ReadAsync(cancellationToken))
            {
                count++;

                if (!reader.IsDBNull(0))
                {
                    fileRefs.Add(reader.GetString(0));
                }
            }
        }

        await transaction.CommitAsync(cancellationToken);

        foreach (var fileRef in fileRefs)
        {
            await _tempFiles.DeleteAsync(fileRef, CancellationToken.None);
        }

        return count;
    }

    public Task<int> PurgeFinishedAsync(DateTime olderThanUtc, CancellationToken cancellationToken = default) =>
        _db.Database.ExecuteSqlInterpolatedAsync(
            $"DELETE FROM dbo.ScanJobs WHERE State IN (N'Completed', N'Failed', N'Cancelled') AND UpdatedAt < {olderThanUtc}",
            cancellationToken);

    private async Task<(ClaimedJob? Job, bool Skipped)> TryClaimOnceAsync(
        string workerId,
        ClaimFilter filter,
        CancellationToken cancellationToken)
    {
        var now = _clock.UtcNow;
        var lease = now.AddSeconds(_options.LeaseSeconds);

        await using var transaction = await _db.Database.BeginTransactionAsync(cancellationToken);

        ClaimRow? row = null;

        await using (var claim = CreateCommand(
            transaction,
            ClaimSql,
            ("@now", now),
            ("@lease", lease),
            ("@worker", workerId),
            ("@filter", (int)filter)))
        {
            await using var reader = await claim.ExecuteReaderAsync(cancellationToken);

            if (await reader.ReadAsync(cancellationToken))
            {
                row = new ClaimRow(
                    reader.GetGuid(0),
                    reader.GetGuid(1),
                    reader.GetInt32(2),
                    reader.IsDBNull(3) ? null : reader.GetString(3),
                    reader.GetString(4),
                    Enum.Parse<InputType>(reader.GetString(5)),
                    reader.IsDBNull(6) ? null : reader.GetString(6),
                    reader.IsDBNull(7) ? null : reader.GetString(7),
                    reader.GetDateTime(8));
            }
        }

        if (row is null)
        {
            await transaction.CommitAsync(cancellationToken);
            return (null, false);
        }

        // الفحص اتلغى/خلص قبل الـ claim: المهمة تتقفل بدون تنفيذ.
        if (row.ScanStatus != nameof(ScanStatus.Processing))
        {
            await ExecuteAsync(transaction, DiscardClaimedSql, ("@jobId", row.JobId), ("@now", now));
            await transaction.CommitAsync(cancellationToken);
            await DeleteTempFileAsync(row.TempFileRef);
            return (null, true);
        }

        // الـ deadline عدّى أو المحاولات خلصت: Failed بدل التنفيذ.
        var deadlinePassed = now > row.DeadlineAt;

        if (deadlinePassed || row.AttemptCount > _options.MaxAttempts)
        {
            var code = deadlinePassed ? ErrorCodes.AiTimeout : row.LastErrorCode ?? ErrorCodes.InternalError;

            await ExecuteAsync(
                transaction,
                FailClaimedSql,
                ("@code", code),
                ("@scanId", row.ScanId),
                ("@jobId", row.JobId),
                ("@now", now));

            await transaction.CommitAsync(cancellationToken);
            await DeleteTempFileAsync(row.TempFileRef);
            return (null, true);
        }

        await transaction.CommitAsync(cancellationToken);

        return (new ClaimedJob(row.JobId, row.ScanId, row.InputType, row.Content, row.TempFileRef, row.DeadlineAt, row.AttemptCount), false);

        async Task ExecuteAsync(IDbContextTransaction tx, string sql, params (string Name, object Value)[] parameters)
        {
            await using var command = CreateCommand(tx, sql, parameters);
            await command.ExecuteNonQueryAsync(cancellationToken);
        }
    }

    private Task DeleteTempFileAsync(string? fileRef) =>
        fileRef is null ? Task.CompletedTask : _tempFiles.DeleteAsync(fileRef, CancellationToken.None);

    private DbCommand CreateCommand(IDbContextTransaction transaction, string sql, params (string Name, object Value)[] parameters)
    {
        var command = _db.Database.GetDbConnection().CreateCommand();
        command.Transaction = transaction.GetDbTransaction();
        command.CommandText = sql;

        foreach (var (name, value) in parameters)
        {
            var parameter = command.CreateParameter();
            parameter.ParameterName = name;
            parameter.Value = value;

            // datetime2 صريح (الافتراضي datetime بيقرّب لـ 3.33ms).
            if (value is DateTime)
            {
                parameter.DbType = DbType.DateTime2;
            }

            command.Parameters.Add(parameter);
        }

        return command;
    }

    private sealed record ClaimRow(
        Guid JobId,
        Guid ScanId,
        int AttemptCount,
        string? LastErrorCode,
        string ScanStatus,
        InputType InputType,
        string? Content,
        string? TempFileRef,
        DateTime DeadlineAt);
}
