namespace Rasid.Domain.Common;

/// <summary>
/// انتقال حالة غير مسموح (مثلًا الرجوع من حالة نهائية). استثناء داخلي: الخدمات بتفحص الأول
/// وترد بـ conflict، فعمره ما بيوصل للعميل بنصه.
/// </summary>
public sealed class InvalidStateTransitionException : InvalidOperationException
{
    public InvalidStateTransitionException(string entity, string from, string to)
        : base($"Invalid {entity} transition: {from} -> {to}.")
    {
        Entity = entity;
        From = from;
        To = to;
    }

    public string Entity { get; }

    public string From { get; }

    public string To { get; }
}