using Microsoft.EntityFrameworkCore.Storage.ValueConversion;

namespace Rasid.Infrastructure.Persistence.Converters;

/// <summary>
/// Every date is stored as UTC, but datetime2 doesn't keep that. Without it the JSON has no "Z"
/// and clients read the value as local time.
/// </summary>
public sealed class UtcDateTimeConverter : ValueConverter<DateTime, DateTime>
{
    public UtcDateTimeConverter()
        : base(value => value, value => DateTime.SpecifyKind(value, DateTimeKind.Utc))
    {
    }
}
