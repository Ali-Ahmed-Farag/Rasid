namespace Rasid.Application.DTOs.Auth;

public sealed record TokenResponse(string AccessToken, string RefreshToken, int ExpiresInSeconds);
