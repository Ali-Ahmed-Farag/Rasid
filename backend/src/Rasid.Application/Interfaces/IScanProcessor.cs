namespace Rasid.Application.Interfaces;

/// <summary>
/// بيعالج مهمة اتعمل لها claim: ينادي الـ AI، يتحقق من الرد، ثم يكمّل الفحص أو يفشّله أو يجدول retry.
/// الاستثناءات الوحيدة اللي بتطلع: OperationCanceledException (إيقاف أو ضياع lease) وأخطاء الـ DB.
/// </summary>
public interface IScanProcessor
{
    Task ProcessAsync(ClaimedJob job, string workerId, CancellationToken cancellationToken = default);
}