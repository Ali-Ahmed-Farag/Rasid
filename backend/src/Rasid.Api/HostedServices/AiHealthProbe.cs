using Microsoft.Extensions.Options;
using Rasid.Application.Common;
using Rasid.Application.Common.Exceptions;
using Rasid.Application.Interfaces;
using Rasid.Application.Options;

namespace Rasid.Api.HostedServices;

/// <summary>كل 30 ثانية: GET /v1/health للوج فقط. degraded ما بيمنعش استقبال الفحوصات (BD-30).</summary>
public sealed class AiHealthProbe : BackgroundService
{
    private static readonly TimeSpan Interval = TimeSpan.FromSeconds(30);

    private readonly IServiceScopeFactory _scopes;
    private readonly AiOptions _options;
    private readonly ILogger<AiHealthProbe> _logger;

    public AiHealthProbe(IServiceScopeFactory scopes, IOptions<AiOptions> options, ILogger<AiHealthProbe> logger)
    {
        _scopes = scopes;
        _options = options.Value;
        _logger = logger;
    }

    protected override async Task ExecuteAsync(CancellationToken stoppingToken)
    {
        while (!stoppingToken.IsCancellationRequested)
        {
            if (!string.IsNullOrWhiteSpace(_options.ServiceKey))
            {
                try
                {
                    using var scope = _scopes.CreateScope();
                    var gateway = scope.ServiceProvider.GetRequiredService<IAiGateway>();
                    var health = await gateway.GetHealthAsync(stoppingToken);

                    _logger.LogInformation("AI health probe finished. {status}", health.Status ?? "unknown");
                }
                catch (OperationCanceledException) when (stoppingToken.IsCancellationRequested)
                {
                    break;
                }
                catch (AiCallException ex)
                {
                    _logger.LogWarning("AI health probe failed. {errorCode}", ex.Code);
                }
                catch (Exception)
                {
                    _logger.LogWarning("AI health probe failed. {errorCode}", ErrorCodes.InternalError);
                }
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