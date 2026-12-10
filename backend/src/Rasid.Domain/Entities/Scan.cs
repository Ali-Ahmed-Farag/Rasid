using Rasid.Domain.Common;
using Rasid.Domain.Enums;
using Rasid.Domain.Rules;

namespace Rasid.Domain.Entities;

public class Scan : BaseEntity
{
    public const int MaxErrorCodeLength = 40;

    private readonly List<Evidence> _evidence = [];

    private Scan()
    {
        // For EF Core.
    }

    public Guid UserId { get; private set; }

    public InputType InputType { get; private set; }

    public ScanStatus Status { get; private set; }

    /// <summary>Text or link content. Cleared on Failed/Cancelled and deleted with the scan.</summary>
    public string? Content { get; private set; }

    /// <summary>Temporary image file reference (G4). Cleared on Failed/Cancelled.</summary>
    public string? TempFileRef { get; private set; }

    public DateTime DeadlineAt { get; private set; }

    public string? ErrorCode { get; private set; }

    public DateTime CreatedAt { get; private set; }

    /// <summary>Successful completion timestamp (Completed only). Null for Failed/Cancelled.</summary>
    public DateTime? CompletedAt { get; private set; }

    public ScanResult? Result { get; private set; }

    public IReadOnlyCollection<Evidence> Evidence => _evidence;

    public ScanJob? Job { get; private set; }

    public bool IsFinished => ScanTransitions.IsTerminal(Status);

    /// <summary>True when the deadline has passed (sweeper marks stuck scans as Failed ai_timeout).</summary>
    public bool IsPastDeadline(DateTime now) => now > DeadlineAt;

    /// <summary>
    /// Text/Link scans require content; Image scans require tempFileRef with no text content.
    /// DeadlineAt is computed by the service from ScanOptions.
    /// </summary>
    public static Scan Create(
        Guid userId,
        InputType inputType,
        string? content,
        string? tempFileRef,
        DateTime now,
        DateTime deadlineAt)
    {
        if (deadlineAt <= now)
        {
            throw new ArgumentException("Deadline must be after the creation time.", nameof(deadlineAt));
        }

        if (inputType == InputType.Image)
        {
            if (string.IsNullOrWhiteSpace(tempFileRef))
            {
                throw new ArgumentException("An image scan needs a temp file reference.", nameof(tempFileRef));
            }

            if (content is not null)
            {
                throw new ArgumentException("An image scan has no text content.", nameof(content));
            }
        }
        else if (string.IsNullOrWhiteSpace(content))
        {
            throw new ArgumentException("A text or link scan needs content.", nameof(content));
        }

        return new Scan
        {
            UserId = userId,
            InputType = inputType,
            Status = ScanStatus.Pending,
            Content = content,
            TempFileRef = tempFileRef,
            DeadlineAt = deadlineAt,
            CreatedAt = now,
        };
    }

    public void StartProcessing()
    {
        ScanTransitions.EnsureAllowed(Status, ScanStatus.Processing);
        Status = ScanStatus.Processing;
    }

    public void Complete(DateTime now)
    {
        ScanTransitions.EnsureAllowed(Status, ScanStatus.Completed);
        Status = ScanStatus.Completed;
        CompletedAt = now;
    }

    /// <summary>Failing clears input content and temp file reference immediately.</summary>
    public void Fail(string errorCode)
    {
        if (string.IsNullOrWhiteSpace(errorCode) || errorCode.Length > MaxErrorCodeLength)
        {
            throw new ArgumentException(
                $"Error code is required and at most {MaxErrorCodeLength} characters.",
                nameof(errorCode));
        }

        ScanTransitions.EnsureAllowed(Status, ScanStatus.Failed);
        Status = ScanStatus.Failed;
        ErrorCode = errorCode;
        ClearInput();
    }

    /// <summary>Server-side cancellation (does not abort AI), terminal, clears input immediately.</summary>
    public void Cancel()
    {
        ScanTransitions.EnsureAllowed(Status, ScanStatus.Cancelled);
        Status = ScanStatus.Cancelled;
        ClearInput();
    }

    private void ClearInput()
    {
        Content = null;
        TempFileRef = null;
    }
}