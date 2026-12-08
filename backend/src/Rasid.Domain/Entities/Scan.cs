using Rasid.Domain.Common;
using Rasid.Domain.Enums;
using Rasid.Domain.Rules;

namespace Rasid.Domain.Entities;

public class Scan : BaseEntity
{
    public const int MaxErrorCodeLength = 40;

    private Scan()
    {
        // لـ EF Core.
    }

    public Guid UserId { get; private set; }

    public InputType InputType { get; private set; }

    public ScanStatus Status { get; private set; }

    /// <summary>نص أو رابط. بيتصفّر مع Failed وCancelled، وبيتحذف مع الفحص.</summary>
    public string? Content { get; private set; }

    /// <summary>مرجع ملف الصورة المؤقت (G4). بيتصفّر مع Failed وCancelled.</summary>
    public string? TempFileRef { get; private set; }

    public DateTime DeadlineAt { get; private set; }

    public string? ErrorCode { get; private set; }

    public DateTime CreatedAt { get; private set; }

    /// <summary>وقت الاكتمال الناجح بس (Completed). Failed وCancelled ما بيحطوش قيمة.</summary>
    public DateTime? CompletedAt { get; private set; }

    public bool IsFinished => ScanTransitions.IsTerminal(Status);

    /// <summary>الـ Deadline عدّى (الـ sweeper بيحوّل العالق لـ Failed ai_timeout).</summary>
    public bool IsPastDeadline(DateTime now) => now > DeadlineAt;

    /// <summary>
    /// نص/رابط بيحتاجوا content، والصورة بتحتاج tempFileRef ومن غير content.
    /// الـ deadlineAt بتحسبه الخدمة من ScanOptions.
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

    /// <summary>الفشل بيمسح المحتوى والملف فورًا.</summary>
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

    /// <summary>الإلغاء خادمي بس (ما بيوقفش الـ AI)، نهائي، وبيمسح المحتوى والملف.</summary>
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