namespace Rasid.Application.Interfaces;

public sealed record PushRunResult(int Sent, int Failed, int FailedBatches, int Removed);

public interface IAlertPushService
{
    /// <summary>Sends every due alert at most once (D50). Does nothing while push is disabled.</summary>
    Task<PushRunResult> PublishDueAsync(CancellationToken cancellationToken = default);
}
