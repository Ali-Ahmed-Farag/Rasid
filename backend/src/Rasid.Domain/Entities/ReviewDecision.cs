using Rasid.Domain.Common;
using Rasid.Domain.Enums;

namespace Rasid.Domain.Entities;

/// <summary>Who decided what and when. Intentionally holds no text and no note.</summary>
public class ReviewDecision : BaseEntity
{
    private ReviewDecision()
    {
        // For EF Core.
    }

    public Guid ReportId { get; private set; }

    public Guid ReviewerId { get; private set; }

    public ReviewAction Decision { get; private set; }

    public DateTime DecidedAt { get; private set; }

    internal static ReviewDecision Create(Guid reportId, Guid reviewerId, ReviewAction decision, DateTime now) =>
        new()
        {
            ReportId = reportId,
            ReviewerId = reviewerId,
            Decision = decision,
            DecidedAt = now,
        };
}
