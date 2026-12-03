namespace Rasid.Application.DTOs.Auth;

public sealed record AuthResponse(UserDto User, string AccessToken, string RefreshToken, int ExpiresInSeconds);
