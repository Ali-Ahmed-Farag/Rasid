using Microsoft.Extensions.Options;
using Rasid.Application.Common;
using Rasid.Application.Interfaces;
using Rasid.Application.Options;

namespace Rasid.Api.HostedServices;

/// <summary>
/// بيشغّل ConcurrencyText حلقات للنص والرابط وConcurrencyImage (= 1) للصور: claim ← heartbeat ← ScanProcessor. مفيش محتوى في اللوج
/// (errorCode بس من قائمة السماح)، والاستثناءات نفسها مش بتتسجل.
/// </summary>
public sealed class ScanWorker : BackgroundService
{
    private static readonly TimeSpan IdleDelay = TimeSpan.FromSeconds(1);

    private static readonly TimeSpan ErrorDelay = TimeSpan.FromSeconds(2);

    private readonly IServiceScopeFactory _scopes;
    private readonly ScanOptions _options;
    private readonly ILogger<ScanWorker> _logger;

    public ScanWorker(IServiceScopeFactory scopes, IOptions<ScanOptions> options, ILogger<ScanWorker> logger)
    {
        _scopes = scopes;
        _options = options.Value;
        _logger = logger;
    }

    protected override Task ExecuteAsync(CancellationToken stoppingToken)
    {
        var machine = Environment.MachineName;

        if (machine.Length > 30)
        {
            machine = machine[..30];
        }

        var prefix = $"{machine}-{Guid.NewGuid().ToString("N")[..8]}";
        // حلقات منفصلة: الصورة المستنية ما تتعملهاش claim، والنص ما يتعطلش وراها.
        var filters = Enumerable.Repeat(ClaimFilter.TextAndLink, Math.Max(1, _options.ConcurrencyText))
            .Concat(Enumerable.Repeat(ClaimFilter.Image, Math.Max(1, _options.ConcurrencyImage)));

        var loops = filters
            .Select((filter, i) => Task.Run(() => RunLoopAsync($"{prefix}-{i}", filter, stoppingToken), CancellationToken.None))
            .ToArray();

        return Task.WhenAll(loops);
    }

    private async Task RunLoopAsync(string workerId, ClaimFilter filter, CancellationToken stoppingToken)
    {
        while (!stoppingToken.IsCancellationRequested)
        {
            try
            {
                if (!await RunOnceAsync(workerId, filter, stoppingToken))
                {
                    await Task.Delay(IdleDelay, stoppingToken);
                }
            }
            catch (OperationCanceledException) when (stoppingToken.IsCancellationRequested)
            {
                break;
            }
            catch (Exception)
            {
                _logger.LogError("Scan worker iteration failed. {errorCode}", ErrorCodes.InternalError);

                try
                {
                    await Task.Delay(ErrorDelay, stoppingToken);
                }
                catch (OperationCanceledException)
                {
                    break;
                }
            }
        }
    }

    /// <summary>true لو اشتغل على مهمة، false لو مفيش حاجة جاهزة.</summary>
    private async Task<bool> RunOnceAsync(string workerId, ClaimFilter filter, CancellationToken stoppingToken)
    {
        using var scope = _scopes.CreateScope();

        var claimer = scope.ServiceProvider.GetRequiredService<IScanJobClaimer>();
        var job = await claimer.ClaimNextAsync(workerId, filter, stoppingToken);

        if (job is null)
        {
            return false;
        }

        var processor = scope.ServiceProvider.GetRequiredService<IScanProcessor>();

        using var jobCts = CancellationTokenSource.CreateLinkedTokenSource(stoppingToken);
        var heartbeat = HeartbeatAsync(job.JobId, workerId, jobCts);

        try
        {
            await processor.ProcessAsync(job, workerId, jobCts.Token);
        }
        catch (OperationCanceledException) when (!stoppingToken.IsCancellationRequested)
        {
            _logger.LogWarning("Scan job lease was lost; the late result is ignored.");
        }
        finally
        {
            jobCts.Cancel();
            await heartbeat;
        }

        return true;
    }

    /// <summary>scope وDbContext مستقلين (الـ DbContext مش thread-safe). لو الـ lease ضاع بيلغي المعالجة.</summary>
    private async Task HeartbeatAsync(Guid jobId, string workerId, CancellationTokenSource jobCts)
    {
        var token = jobCts.Token;

        try
        {
            using var scope = _scopes.CreateScope();
            var claimer = scope.ServiceProvider.GetRequiredService<IScanJobClaimer>();
            var interval = TimeSpan.FromSeconds(Math.Max(1, _options.HeartbeatSeconds));

            while (!token.IsCancellationRequested)
            {
                await Task.Delay(interval, token);

                if (!await claimer.HeartbeatAsync(jobId, workerId, token))
                {
                    jobCts.Cancel();
                    return;
                }
            }
        }
        catch (OperationCanceledException)
        {
        }
        catch (Exception)
        {
            _logger.LogError("Scan heartbeat failed. {errorCode}", ErrorCodes.InternalError);
        }
    }
}
