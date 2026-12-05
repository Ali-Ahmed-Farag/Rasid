using Rasid.Application.Interfaces;
using Rasid.Domain.Enums;

namespace Rasid.Api.IntegrationTests.TestSupport;

public sealed class TestCurrentUser : ICurrentUser
{
    public Guid? UserId { get; set; }

    public Guid? SessionId { get; set; }

    public UserRole? Role { get; set; }

    public bool IsAuthenticated => UserId.HasValue;

    public bool IsReviewer => Role == UserRole.Reviewer;

    public bool IsAdmin => Role == UserRole.Admin;
}
