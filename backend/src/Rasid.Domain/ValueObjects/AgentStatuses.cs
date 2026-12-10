using Rasid.Domain.Enums;

namespace Rasid.Domain.ValueObjects;

/// <summary>حالة الوكلاء الأربعة. مفيش progress حقيقي لكل وكيل في v1 (BD-25).</summary>
public sealed record AgentStatuses(
    AgentStatus MessageAnalyzer,
    AgentStatus LinkChecker,
    AgentStatus FactResearcher,
    AgentStatus VerdictWriter)
{
    /// <summary>فحص Pending: كل الوكلاء Pending.</summary>
    public static AgentStatuses AllPending { get; } = All(AgentStatus.Pending);

    /// <summary>فحص Processing: كل الوكلاء Running.</summary>
    public static AgentStatuses AllRunning { get; } = All(AgentStatus.Running);

    /// <summary>رد OCR الفاضي: كل الوكلاء Skipped (BD-28).</summary>
    public static AgentStatuses AllSkipped { get; } = All(AgentStatus.Skipped);

    /// <summary>كلهم وصلوا لحالة نهائية (مفيش Pending ولا Running). النتيجة المحفوظة لازم تبقى كده.</summary>
    public bool IsFinal => Enumerate().All(status => status is AgentStatus.Succeeded or AgentStatus.Failed or AgentStatus.Skipped);

    public static AgentStatuses All(AgentStatus status) => new(status, status, status, status);

    private IEnumerable<AgentStatus> Enumerate()
    {
        yield return MessageAnalyzer;
        yield return LinkChecker;
        yield return FactResearcher;
        yield return VerdictWriter;
    }
}