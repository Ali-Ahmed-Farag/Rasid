namespace Rasid.Application.Interfaces;

public enum CancelOutcome
{
    /// <summary>اتلغى دلوقتي (Pending/Processing ← Cancelled).</summary>
    Cancelled,

    /// <summary>كان ملغي قبل كده (idempotent).</summary>
    AlreadyCancelled,

    /// <summary>خلص (Completed/Failed) فمينفعش يتلغي.</summary>
    AlreadyFinished,

    /// <summary>مش موجود أو مش بتاع المستخدم.</summary>
    NotFound,
}

/// <summary>
/// إلغاء ذري: UPDATE شرطي على الحالة، فالإلغاء ما يكتبش فوق فحص خلص بين القراءة والكتابة.
/// </summary>
public interface IScanCanceller
{
    Task<CancelOutcome> TryCancelAsync(Guid scanId, Guid userId, CancellationToken cancellationToken = default);
}