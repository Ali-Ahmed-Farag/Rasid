using Rasid.Domain.Common;
using Rasid.Domain.Enums;

namespace Rasid.Domain.Entities;

/// <summary>
/// مهمة تنفيذ الفحص (H-02). الـ claim والـ heartbeat والـ sweep بيتعملوا بـ raw SQL ذري
/// (ScanJobClaimer في G3)، فالكيان بيغطي الإنشاء والإنهاء بس.
/// </summary>
public class ScanJob : BaseEntity
{
    public const int MaxErrorCodeLength = 40;

    private ScanJob()
    {
        // لـ EF Core.
    }

    /// <summary>Job واحد لكل فحص (فريد في الجدول).</summary>
    public Guid ScanId { get; private set; }

    public JobState State { get; private set; }

    public int AttemptCount { get; private set; }

    public DateTime NextAttemptAt { get; private set; }

    public DateTime? LeaseUntil { get; private set; }

    public string? WorkerId { get; private set; }

    public string? LastErrorCode { get; private set; }

    /// <summary>نفس قيمة Scan.TempFileRef، وبتتصفّر معاها.</summary>
    public string? TempFileRef { get; private set; }

    public DateTime CreatedAt { get; private set; }

    public DateTime UpdatedAt { get; private set; }

    public bool IsFinished => State is JobState.Completed or JobState.Failed or JobState.Cancelled;

    public static ScanJob Create(Guid scanId, string? tempFileRef, DateTime now)
    {
        return new ScanJob
        {
            ScanId = scanId,
            State = JobState.Queued,
            AttemptCount = 0,
            NextAttemptAt = now,
            TempFileRef = tempFileRef,
            CreatedAt = now,
            UpdatedAt = now,
        };
    }

    /// <summary>
    /// بيلغي لو لسه Queued أو Running. بيرجّع false لو خلص قبل كده (الحذف بيلغي الـ Job الأول
    /// حتى لو خلص في نفس اللحظة).
    /// </summary>
    public bool Cancel(DateTime now)
    {
        if (IsFinished)
        {
            return false;
        }

        Finish(JobState.Cancelled, now);
        return true;
    }

    /// <summary>الإكمال من Running بس (الـ lease لسه ملك الـ Worker).</summary>
    public void Complete(DateTime now)
    {
        if (State != JobState.Running)
        {
            throw new InvalidStateTransitionException("ScanJob", State.ToString(), JobState.Completed.ToString());
        }

        Finish(JobState.Completed, now);
    }

    /// <summary>الفشل من Queued (deadline عدّى قبل الـ claim) أو Running.</summary>
    public void Fail(string errorCode, DateTime now)
    {
        if (string.IsNullOrWhiteSpace(errorCode) || errorCode.Length > MaxErrorCodeLength)
        {
            throw new ArgumentException(
                $"Error code is required and at most {MaxErrorCodeLength} characters.",
                nameof(errorCode));
        }

        if (IsFinished)
        {
            throw new InvalidStateTransitionException("ScanJob", State.ToString(), JobState.Failed.ToString());
        }

        LastErrorCode = errorCode;
        Finish(JobState.Failed, now);
    }

    private void Finish(JobState state, DateTime now)
    {
        State = state;
        LeaseUntil = null;
        WorkerId = null;
        TempFileRef = null;
        UpdatedAt = now;
    }
}