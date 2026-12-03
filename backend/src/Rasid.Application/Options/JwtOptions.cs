namespace Rasid.Application.Options;

public sealed class JwtOptions
{
    public const string SectionName = "Jwt";

    /// <summary>أقل طول مقبول لمفتاح التوقيع (BD-71).</summary>
    public const int MinSigningKeyBytes = 32;

    public string Issuer { get; set; } = "rasid";

    public string Audience { get; set; } = "rasid-clients";

    public string SigningKey { get; set; } = string.Empty;

    public int AccessTokenMinutes { get; set; } = 15;

    public int RefreshTokenDays { get; set; } = 30;
}
