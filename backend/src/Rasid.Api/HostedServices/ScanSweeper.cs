using Rasid.Application.Common;
using Rasid.Application.Interfaces;

namespace Rasid.Api.HostedServices;

/// <summary>كل 5 ثواني: أي فحص Pending/Processing عدّى DeadlineAt يبقى Failed ai_timeout (Spec 6.2).</summary>
public sealed class ScanSweeper : BackgroundService
{
    private static readonly TimeSpan Interval = TimeSpan.FromSeconds(5);

    private readonly IServiceScopeFactory _scopes;
    private readonly ILogger<ScanSweeper> _logger;

    public ScanSweeper(IServiceScopeFactory scopes, ILogger<ScanSweeper> logger)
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
                var claimer = scope.ServiceProvider.GetRequiredService<IScanJobClaimer>();

                if (await claimer.FailExpiredAsync(stoppingToken) > 0)
                {
                    _logger.LogInformation("Expired scans were failed. {errorCode}", ErrorCodes.AiTimeout);
                }
            }
            catch (OperationCanceledException) when (stoppingToken.IsCancellationRequested)
            {
                break;
            }
            catch (Exception)
            {
                _logger.LogError("Scan sweeper iteration failed. {errorCode}", ErrorCodes.InternalError);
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