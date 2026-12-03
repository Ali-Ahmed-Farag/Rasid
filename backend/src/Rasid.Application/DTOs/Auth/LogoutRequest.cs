namespace Rasid.Application.DTOs.Auth;

public sealed record LogoutRequest(string RefreshToken, Guid? DeviceId = null);
