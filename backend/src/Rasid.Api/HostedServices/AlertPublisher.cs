using Rasid.Application.Interfaces;

namespace Rasid.Api.HostedServices;

/// <summary>Every minute: pushes the alerts whose start time has come (BD-82).</summary>
public sealed class AlertPublisher : BackgroundService
{
    private static readonly TimeSpan Interval = TimeSpan.FromMinutes(1);

    private readonly IServiceScopeFactory _scopes;
    private readonly ILogger<AlertPublisher> _logger;

    // The sender is injected so a missing configuration is reported at startup (D48).
    public AlertPublisher(IServiceScopeFactory scopes, IPushSender sender, ILogger<AlertPublisher> logger)
    {
        _scopes = scopes;
        _logger = logger;
    }

    protected override async Task ExecuteAsync(CancellationToken stoppingToken)
    {
        while (!stoppingToken.IsCancellationRequested)
        {
            try
            {
                using var scope = _scopes.CreateScope();
                var push = scope.ServiceProvider.GetRequiredService<IAlertPushService>();
                var result = await push.PublishDueAsync(stoppingToken);

                // One line per dropped batch, so they can be counted without logging anything else (D50).
                for (var i = 0; i < result.FailedBatches; i++)
                {
                    _logger.LogWarning("A push batch was dropped. {errorCode}", "push_batch_failed");
                }
            }
            catch (OperationCanceledException) when (stoppingToken.IsCancellationRequested)
            {
                break;
            }
            catch (Exception)
            {
                _logger.LogWarning("Alert publishing failed. {errorCode}", "push_run_failed");
            }

            try
            {
                await Task.Delay(Interval, stoppingToken);
            }
            catch (OperationCanceledException)
            {
                break;
            }
        }
    }
}
