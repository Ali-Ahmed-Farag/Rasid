namespace Rasid.Application.Security;

/// <summary>أسماء claims الـ access token (BD-71). نفس الأسماء في الإصدار وفي قراءتها عند CurrentUser.</summary>
public static class TokenClaims
{
    public const string Subject = "sub";

    public const string Role = "role";

    public const string SessionId = "sid";

    public const string TokenId = "jti";
}
