using Rasid.Domain.Enums;

namespace Rasid.Domain.Entities;

/// <summary>Daily count per category, written by the data pipelines. A null category means unclassified.</summary>
public class TrendDailyCategoryCount
{
    private TrendDailyCategoryCount()
    {
        // For EF Core.
    }

    public long Id { get; private set; }

    public DateOnly Day { get; private set; }

    public Category? Category { get; private set; }

    public int Count { get; private set; }

    public static TrendDailyCategoryCount Create(DateOnly day, Category? category, int count)
    {
        ArgumentOutOfRangeException.ThrowIfNegative(count);

        return new TrendDailyCategoryCount { Day = day, Category = category, Count = count };
    }
}
