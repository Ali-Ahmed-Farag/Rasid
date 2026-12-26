using FluentValidation;
using Microsoft.EntityFrameworkCore;
using Microsoft.Extensions.Options;
using Rasid.Application.DTOs.Trends;
using Rasid.Application.Interfaces;
using Rasid.Application.Options;
using Rasid.Application.Validators;
using Rasid.Domain.Enums;

namespace Rasid.Application.Services;

/// <summary>Reads the daily aggregates only (the pipelines write them). Facts are never read here.</summary>
public sealed class TrendStatsService : ITrendStatsService
{
    private const int TopDomainCount = 10;

    private static readonly Category[] Categories = [Category.Scam, Category.Misinformation, Category.Normal];

    private readonly IAppDbContext _db;
    private readonly IClock _clock;
    private readonly IValidator<TrendRange> _validator;
    private readonly int _minK;

    public TrendStatsService(
        IAppDbContext db,
        IClock clock,
        IValidator<TrendRange> validator,
        IOptions<TrendOptions> options)
    {
        _db = db;
        _clock = clock;
        _validator = validator;
        _minK = options.Value.MinK;
    }

    public async Task<TrendsReportDto> GetAsync(DateOnly? from, DateOnly? to, CancellationToken cancellationToken = default)
    {
        var range = Resolve(from, to);
        _validator.EnsureValid(range);

        // One read for the three category views, so they always add up.
        var rows = await _db.TrendDailyCategoryCounts
            .AsNoTracking()
            .Where(x => x.Day >= range.From && x.Day <= range.To)
            .ToListAsync(cancellationToken);

        var domains = await _db.TrendDailyDomainCounts
            .AsNoTracking()
            .Where(x => x.Day >= range.From && x.Day <= range.To)
            .GroupBy(x => x.Domain)
            .Select(g => new { Domain = g.Key, Count = g.Sum(x => x.Count) })
            .Where(x => x.Count >= _minK)
            .OrderByDescending(x => x.Count)
            .ThenBy(x => x.Domain)
            .Take(TopDomainCount)
            .ToListAsync(cancellationToken);

        return new TrendsReportDto(
            range.From,
            range.To,
            Categories
                .Select(c => new CategoryCountDto(c, rows.Where(x => x.Category == c).Sum(x => x.Count)))
                .ToArray(),
            rows.Where(x => x.Category is null).Sum(x => x.Count),
            domains.Select(x => new DomainCountDto(x.Domain, x.Count)).ToArray(),
            rows.GroupBy(x => x.Day)
                .OrderBy(g => g.Key)
                .Select(g => new DayCountDto(g.Key, g.Sum(x => x.Count)))
                .ToArray());
    }

    private TrendRange Resolve(DateOnly? from, DateOnly? to)
    {
        var end = to ?? DateOnly.FromDateTime(_clock.UtcNow);
        var span = TrendRange.DefaultDays - 1;
        var start = from ?? DateOnly.FromDayNumber(Math.Max(end.DayNumber - span, 0));

        return new TrendRange(start, end);
    }
}
