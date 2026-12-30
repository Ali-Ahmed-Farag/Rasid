using Rasid.Domain.Common;
using Rasid.Domain.Enums;

namespace Rasid.Domain.Entities;

/// <summary>A push target. A token belongs to one user at a time.</summary>
public class Device : BaseEntity
{
    public const int MaxTokenLength = 450;

    private Device()
    {
        // For EF Core.
    }

    public Guid UserId { get; private set; }

    public DevicePlatform Platform { get; private set; }

    public string Token { get; private set; } = string.Empty;

    public DateTime RegisteredAt { get; private set; }

    public static Device Create(Guid userId, DevicePlatform platform, string token, DateTime now) =>
        new() { UserId = userId, Platform = platform, Token = token, RegisteredAt = now };

    /// <summary>The same token was registered again, possibly after another user signed in.</summary>
    public void Register(Guid userId, DateTime now)
    {
        UserId = userId;
        RegisteredAt = now;
    }
}
