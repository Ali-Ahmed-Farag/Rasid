using Rasid.Application.DTOs.Trends;

namespace Rasid.Application.Interfaces;

public interface ITrendStatsService
{
    /// <summary>Trends between two UTC days, both included. A missing day is filled with a default.</summary>
    Task<TrendsReportDto> GetAsync(DateOnly? from, DateOnly? to, CancellationToken cancellationToken = default);
}
