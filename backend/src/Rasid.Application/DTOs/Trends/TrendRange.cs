namespace Rasid.Application.DTOs.Trends;

/// <summary>Inclusive UTC days, after the defaults were applied.</summary>
public sealed record TrendRange(DateOnly From, DateOnly To)
{
    public const int DefaultDays = 30;

    public const int MaxDays = 366;

    public int Days => To.DayNumber - From.DayNumber + 1;
}
