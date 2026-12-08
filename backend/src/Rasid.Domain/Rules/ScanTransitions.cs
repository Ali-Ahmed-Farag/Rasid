using Rasid.Domain.Common;
using Rasid.Domain.Enums;

namespace Rasid.Domain.Rules;

/// <summary>
/// الانتقالات المسموحة بين حالات الفحص (قسم 6.1 في الـ Spec). الحالات النهائية
/// (Completed وFailed وCancelled) ما بيطلعش منها انتقال أبدًا: أي نتيجة متأخرة بتتجاهل.
/// </summary>
public static class ScanTransitions
{
    private static readonly IReadOnlyDictionary<ScanStatus, ScanStatus[]> Allowed =
        new Dictionary<ScanStatus, ScanStatus[]>
        {
            [ScanStatus.Pending] = [ScanStatus.Processing, ScanStatus.Failed, ScanStatus.Cancelled],
            [ScanStatus.Processing] = [ScanStatus.Completed, ScanStatus.Failed, ScanStatus.Cancelled],
            [ScanStatus.Completed] = [],
            [ScanStatus.Failed] = [],
            [ScanStatus.Cancelled] = [],
        };

    public static bool IsTerminal(ScanStatus status) => Allowed[status].Length == 0;

    public static bool IsAllowed(ScanStatus from, ScanStatus to) => Allowed[from].Contains(to);

    public static void EnsureAllowed(ScanStatus from, ScanStatus to)
    {
        if (!IsAllowed(from, to))
        {
            throw new InvalidStateTransitionException("Scan", from.ToString(), to.ToString());
        }
    }
}