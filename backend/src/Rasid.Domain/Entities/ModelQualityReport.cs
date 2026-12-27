using Rasid.Domain.Common;
using Rasid.Domain.Enums;

namespace Rasid.Domain.Entities;

/// <summary>A published evaluation report, one per test set. The JSON is kept as it was sent.</summary>
public class ModelQualityReport : BaseEntity
{
    private ModelQualityReport()
    {
        // For EF Core.
    }

    public string ModelVersion { get; private set; } = string.Empty;

    public string TestSetVersion { get; private set; } = string.Empty;

    public TestSetName TestSetName { get; private set; }

    public int SchemaVersion { get; private set; }

    public string ReportJson { get; private set; } = string.Empty;

    public DateTime EvaluatedAt { get; private set; }

    public DateTime PublishedAt { get; private set; }

    public Guid PublishedBy { get; private set; }

    public static ModelQualityReport Create(
        string modelVersion,
        string testSetVersion,
        TestSetName testSetName,
        int schemaVersion,
        string reportJson,
        DateTime evaluatedAt,
        Guid publishedBy,
        DateTime now) =>
        new()
        {
            ModelVersion = modelVersion,
            TestSetVersion = testSetVersion,
            TestSetName = testSetName,
            SchemaVersion = schemaVersion,
            ReportJson = reportJson,
            EvaluatedAt = evaluatedAt,
            PublishedBy = publishedBy,
            PublishedAt = now,
        };
}
