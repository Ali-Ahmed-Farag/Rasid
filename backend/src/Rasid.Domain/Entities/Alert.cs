using Rasid.Domain.Common;

namespace Rasid.Domain.Entities;

/// <summary>A public warning. Deleting is soft (CHG-02). All times are UTC.</summary>
public class Alert : BaseEntity
{
    public const int MinTitleLength = 3;
    public const int MaxTitleLength = 120;
    public const int MaxDescriptionLength = 2000;

    private Alert()
    {
        // For EF Core.
    }

    public string Title { get; private set; } = string.Empty;

    public string Description { get; private set; } = string.Empty;

    public DateTime StartsAt { get; private set; }

    public DateTime? EndsAt { get; private set; }

    public DateTime CreatedAt { get; private set; }

    public Guid CreatedBy { get; private set; }

    public DateTime? PushSentAt { get; private set; }

    public DateTime? DeletedAt { get; private set; }

    public static Alert Create(
        string title,
        string description,
        DateTime startsAt,
        DateTime? endsAt,
        Guid createdBy,
        DateTime now)
    {
        if (endsAt < startsAt)
        {
            throw new ArgumentException("An alert can't end before it starts.", nameof(endsAt));
        }

        return new Alert
        {
            Title = title,
            Description = description,
            StartsAt = startsAt,
            EndsAt = endsAt,
            CreatedBy = createdBy,
            CreatedAt = now,
        };
    }

    public void Delete(DateTime now) => DeletedAt ??= now;

    /// <summary>Sent, or deliberately skipped. Either way it is never picked up again.</summary>
    public void MarkPushHandled(DateTime now) => PushSentAt ??= now;
}
