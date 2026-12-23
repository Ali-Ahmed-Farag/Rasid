namespace Rasid.Application.DTOs.Internal;

public enum ReportOutcome
{
    Ingested,
    Discarded,
}

public sealed record ReportOutcomeRequest(ReportOutcome? Outcome, string? DatasetVersion);
