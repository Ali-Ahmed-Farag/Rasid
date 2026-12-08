namespace Rasid.Domain.Enums;

/// <summary>الفئة. null مسموح فقط مع Verdict.Unsure (قيد على مستوى الجدول في P2).</summary>
public enum Category
{
    Scam,
    Misinformation,
    Normal,
}