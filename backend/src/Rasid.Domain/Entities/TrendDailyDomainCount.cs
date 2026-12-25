namespace Rasid.Domain.Entities;

/// <summary>Daily count per domain, written by the data pipelines.</summary>
public class TrendDailyDomainCount
{
    private TrendDailyDomainCount()
    {
        // For EF Core.
    }

    public long Id { get; private set; }

    public DateOnly Day { get; private set; }

    public string Domain { get; private set; } = string.Empty;

    public int Count { get; private set; }

    public static TrendDailyDomainCount Create(DateOnly day, string domain, int count)
    {
        ArgumentException.ThrowIfNullOrWhiteSpace(domain);
        ArgumentOutOfRangeException.ThrowIfNegativeOrZero(count);

        return new TrendDailyDomainCount { Day = day, Domain = domain, Count = count };
    }
}
