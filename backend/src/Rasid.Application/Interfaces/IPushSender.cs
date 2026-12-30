namespace Rasid.Application.Interfaces;

/// <summary>InvalidTokens are dead and should be removed. Failed includes them.</summary>
public sealed record PushResult(int Sent, int Failed, IReadOnlyList<string> InvalidTokens);

public interface IPushSender
{
    /// <summary>False when Firebase is not configured (D48).</summary>
    bool IsEnabled { get; }

    /// <summary>Sends one batch. The payload is the title and the alert id only.</summary>
    Task<PushResult> SendAlertAsync(
        Guid alertId,
        string title,
        IReadOnlyList<string> tokens,
        CancellationToken cancellationToken = default);
}
