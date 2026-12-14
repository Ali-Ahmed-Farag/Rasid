using Microsoft.EntityFrameworkCore;
using Rasid.Application.Common;
using Rasid.Application.Interfaces;

namespace Rasid.Api.HostedServices;

/// <summary>
/// عند البدء وبعدها كل 5 دقايق (Spec 6.2): يمسح ملفات الصور المؤقتة اليتيمة أو القديمة، ويحذف
/// المهام المنتهية بعد 24 ساعة. ما بيسجلش أسماء ملفات ولا مسارات.
/// </summary>
public sealed class JobScavenger : BackgroundService
{
    private static readonly TimeSpan Interval = TimeSpan.FromMinutes(5);

    // الملف بيتحفظ قبل الـ transaction، فالمهلة دي بتحمي رفع لسه شغال.
    private static readonly TimeSpan OrphanGrace = TimeSpan.FromMinutes(1);

    private static readonly TimeSpan FileTtl = TimeSpan.FromMinutes(15);

    private static readonly TimeSpan FinishedJobTtl = TimeSpan.FromHours(24);

    private readonly IServiceScopeFactory _scopes;
    private readonly ILogger<JobScavenger> _logger;

    public JobScavenger(IServiceScopeFactory scopes, ILogger<JobScavenger> logger)
    {
        _scopes = scopes;
        _logger = logger;
    }

    /// <summary>دورة واحدة. فشل خطوة أو ملف ما بيوقفش الباقي.</summary>
    public async Task RunOnceAsync(CancellationToken cancellationToken)
    {
        await RunStepAsync(DeleteFilesAsync, cancellationToken);
        await RunStepAsync(PurgeJobsAsync, cancellationToken);
    }

    protected override async Task ExecuteAsync(CancellationToken stoppingToken)
    {
        try
        {
            while (!stoppingToken.IsCancellationRequested)
            {
                await RunOnceAsync(stoppingToken);
                await Task.Delay(Interval, stoppingToken);
            }
        }
        catch (OperationCanceledException) when (stoppingToken.IsCancellationRequested)
        {
            // إيقاف التطبيق.
        }
    }

    private async Task RunStepAsync(
        Func<IServiceProvider, CancellationToken, Task> step,
        CancellationToken cancellationToken)
    {
        try
        {
            using var scope = _scopes.CreateScope();
            await step(scope.ServiceProvider, cancellationToken);
        }
        catch (OperationCanceledException) when (cancellationToken.IsCancellationRequested)
        {
            throw;
        }
        catch (Exception)
        {
            LogFailure();
        }
    }

    private async Task DeleteFilesAsync(IServiceProvider services, CancellationToken cancellationToken)
    {
        var files = services.GetRequiredService<ITempFileStore>();
        var now = services.GetRequiredService<IClock>().UtcNow;

        // القايمة قبل قراءة الـ DB: أي Job اتكتب بعدها هيبان في القراءة.
        var candidates = await files.ListOrphansAsync(now - OrphanGrace, cancellationToken);
        if (candidates.Count == 0)
        {
            return;
        }

        var expired = (await files.ListOrphansAsync(now - FileTtl, cancellationToken))
            .ToHashSet(StringComparer.Ordinal);

        // الـ TempFileRef بيتصفّر لما المهمة تخلص، فأي قيمة موجودة تبع مهمة لسه صالحة.
        var active = (await services.GetRequiredService<IAppDbContext>().ScanJobs
                .AsNoTracking()
                .Where(job => job.TempFileRef != null)
                .Select(job => job.TempFileRef!)
                .ToListAsync(cancellationToken))
            .ToHashSet(StringComparer.Ordinal);

        foreach (var fileRef in candidates)
        {
            if (active.Contains(fileRef) && !expired.Contains(fileRef))
            {
                continue;
            }

            try
            {
                await files.DeleteAsync(fileRef, cancellationToken);
            }
            catch (Exception ex) when (ex is not OperationCanceledException)
            {
                LogFailure();
            }
        }
    }

    private async Task PurgeJobsAsync(IServiceProvider services, CancellationToken cancellationToken)
    {
        var now = services.GetRequiredService<IClock>().UtcNow;

        await services.GetRequiredService<IScanJobClaimer>()
            .PurgeFinishedAsync(now - FinishedJobTtl, cancellationToken);
    }

    private void LogFailure() =>
        _logger.LogError("Job scavenger step failed. {errorCode}", ErrorCodes.InternalError);
}
