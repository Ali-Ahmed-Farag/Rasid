namespace Rasid.Application.Interfaces;

public interface IClock
{
    DateTime UtcNow { get; }
}
