using Rasid.Application.Interfaces;

namespace Rasid.Infrastructure.Services;

public sealed class SystemClock : IClock
{
    public DateTime UtcNow => DateTime.UtcNow;
}
