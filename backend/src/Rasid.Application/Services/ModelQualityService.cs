using System.Globalization;
using System.Text.Json;
using Microsoft.EntityFrameworkCore;
using Rasid.Application.Common;
using Rasid.Application.Common.Exceptions;
using Rasid.Application.Interfaces;
using Rasid.Application.Localization;
using Rasid.Application.Validators;
using Rasid.Domain.Entities;
using Rasid.Domain.Enums;

namespace Rasid.Application.Services;

public sealed class ModelQualityService : IModelQualityService
{
    private readonly IAppDbContext _db;
    private readonly ICurrentUser _currentUser;
    private readonly IClock _clock;
    private readonly IAuditLogger _audit;

    public ModelQualityService(IAppDbContext db, ICurrentUser currentUser, IClock clock, IAuditLogger audit)
    {
        _db = db;
        _currentUser = currentUser;
        _clock = clock;
        _audit = audit;
    }

    public async Task<JsonElement> PublishAsync(JsonElement report, CancellationToken cancellationToken = default)
    {
        var actorId = _currentUser.UserId ?? throw new ForbiddenException();
        ModelQualitySchema.EnsureValid(report);

        // The schema guarantees these fields and their types.
        var modelVersion = report.GetProperty("modelVersion").GetString()!;
        var testSetVersion = report.GetProperty("testSetVersion").GetString()!;
        var testSet = report.GetProperty("testSetName").GetString() == "egy" ? TestSetName.Egy : TestSetName.Open;

        // A valid date-time can still be one .NET can't hold, such as a leap second.
        if (!DateTimeOffset.TryParse(
                report.GetProperty("evaluatedAt").GetString(),
                CultureInfo.InvariantCulture,
                DateTimeStyles.AssumeUniversal,
                out var evaluatedAt))
        {
            throw ModelQualitySchema.Invalid(["evaluatedAt"]);
        }

        if (await ExistsAsync(modelVersion, testSetVersion, cancellationToken))
        {
            throw Duplicate();
        }

        var entity = ModelQualityReport.Create(
            modelVersion,
            testSetVersion,
            testSet,
            // "const": 1 also accepts 1.0, which GetInt32 rejects.
            (int)report.GetProperty("reportSchemaVersion").GetDouble(),
            report.GetRawText(),
            evaluatedAt.UtcDateTime,
            actorId,
            _clock.UtcNow);
        _db.ModelQualityReports.Add(entity);

        try
        {
            // Saves the report and the audit row together.
            await _audit.LogAsync(
                actorId,
                AuditActions.QualityPublish,
                nameof(ModelQualityReport),
                entity.Id.ToString(),
                cancellationToken);
        }
        catch (DbUpdateException)
        {
            _db.ChangeTracker.Clear();

            // Lost a race on the unique index.
            if (await ExistsAsync(modelVersion, testSetVersion, cancellationToken))
            {
                throw Duplicate();
            }

            throw;
        }

        return report;
    }

    public async Task<JsonElement> GetCurrentAsync(string? testSet, CancellationToken cancellationToken = default)
    {
        TestSetName? wanted = testSet switch
        {
            null => null,
            "open" => TestSetName.Open,
            "egy" => TestSetName.Egy,
            _ => throw new ValidationFailedException("testSet", Messages.Get(MessageKeys.Validation.TestSetInvalid)),
        };

        var json = wanted is { } name
            ? await LatestAsync(name, cancellationToken)
            : await LatestAsync(TestSetName.Egy, cancellationToken)
                ?? await LatestAsync(TestSetName.Open, cancellationToken);

        if (json is null)
        {
            throw new NotFoundException(code: ErrorCodes.ModelQualityUnavailable);
        }

        using var document = JsonDocument.Parse(json);

        return document.RootElement.Clone();
    }

    private static ConflictException Duplicate() => new(Messages.Get(MessageKeys.ModelQuality.Duplicate));

    private Task<bool> ExistsAsync(string modelVersion, string testSetVersion, CancellationToken cancellationToken) =>
        _db.ModelQualityReports.AnyAsync(
            x => x.ModelVersion == modelVersion && x.TestSetVersion == testSetVersion,
            cancellationToken);

    private Task<string?> LatestAsync(TestSetName testSet, CancellationToken cancellationToken) =>
        _db.ModelQualityReports
            .AsNoTracking()
            .Where(x => x.TestSetName == testSet)
            .OrderByDescending(x => x.EvaluatedAt)
            .ThenByDescending(x => x.PublishedAt)
            .Select(x => (string?)x.ReportJson)
            .FirstOrDefaultAsync(cancellationToken);
}
