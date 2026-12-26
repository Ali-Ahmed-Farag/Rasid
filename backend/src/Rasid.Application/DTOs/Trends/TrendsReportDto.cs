namespace Rasid.Application.DTOs.Trends;

public sealed record TrendsReportDto(
    DateOnly From,
    DateOnly To,
    IReadOnlyList<CategoryCountDto> ByCategory,
    int UnclassifiedCount,
    IReadOnlyList<DomainCountDto> TopDomains,
    IReadOnlyList<DayCountDto> ByDay);
