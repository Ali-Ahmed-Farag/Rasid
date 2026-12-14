using Rasid.Domain.Enums;

namespace Rasid.Application.Interfaces;

/// <summary>أنواع الفحوص اللي الـ Worker عايز يعمل لها claim.</summary>
public enum ClaimFilter
{
    Any = 0,
    Image = 1,
    TextAndLink = 2,
}

/// <summary>مهمة اتعمل لها claim: كل اللي الـ ScanProcessor محتاجه من غير ما يقرا الـ DB تاني.</summary>
public sealed record ClaimedJob(
    Guid JobId,
    Guid ScanId,
    InputType InputType,
    string? Content,
    string? TempFileRef,
    DateTime DeadlineAt,
    int AttemptCount);

/// <summary>
/// claim ذري وheartbeat وretry وsweep للـ ScanJobs (Spec 6.2). التنفيذ raw SQL في Infrastructure.
/// كل العمليات بتتحقق من ملكية الـ lease (WorkerId) وبترجّع false لو اتنقلت.
/// </summary>
public interface IScanJobClaimer
{
    /// <summary>
    /// يعمل claim لأقدم مهمة جاهزة (Queued وقتها حان، أو Running ولـ lease انتهى) ويحوّل الفحص لـ Processing.
    /// المهام اللي deadline بتاعها عدّى أو استنفدت المحاولات بتتفشّل وتتخطى. null لو مفيش حاجة جاهزة.
    /// </summary>
    Task<ClaimedJob?> ClaimNextAsync(
        string workerId,
        ClaimFilter filter = ClaimFilter.Any,
        CancellationToken cancellationToken = default);

    /// <summary>يمدّد الـ lease. false لو الـ Worker مش صاحب المهمة (lease اتنقل أو المهمة خلصت).</summary>
    Task<bool> HeartbeatAsync(Guid jobId, string workerId, CancellationToken cancellationToken = default);

    /// <summary>يرجّع المهمة لـ Queued بعد delay (الفحص يفضل Processing). false لو الـ Worker مش صاحبها.</summary>
    Task<bool> ScheduleRetryAsync(Guid jobId, string workerId, TimeSpan delay, string errorCode, CancellationToken cancellationToken = default);

    /// <summary>أي فحص Pending/Processing عدّى deadline بتاعه يبقى Failed ai_timeout. بيرجّع عدد الفحوص.</summary>
    Task<int> FailExpiredAsync(CancellationToken cancellationToken = default);

    /// <summary>يحذف المهام المنتهية (Completed/Failed/Cancelled) اللي آخر تحديث ليها قبل الوقت ده. الفحص نفسه بيفضل.</summary>
    Task<int> PurgeFinishedAsync(DateTime olderThanUtc, CancellationToken cancellationToken = default);
}
