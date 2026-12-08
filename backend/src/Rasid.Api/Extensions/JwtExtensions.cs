using System.Text;
using Microsoft.AspNetCore.Authentication.JwtBearer;
using Microsoft.Extensions.Options;
using Microsoft.IdentityModel.Tokens;
using Rasid.Api.Middleware;
using Rasid.Api.Security;
using Rasid.Application.Common;
using Rasid.Application.Localization;
using Rasid.Application.Options;
using Rasid.Application.Security;

namespace Rasid.Api.Extensions;

public static class JwtExtensions
{
    public static IServiceCollection AddRasidJwt(this IServiceCollection services)
    {
        // الإعدادات بتتقرا من الـ IConfiguration النهائي (وقت الاستخدام) وبتتفحص عند بدء التشغيل:
        // لو المفتاح أقصر من 32 بايت الـ host مبيشتغلش.
        services.AddOptions<JwtOptions>()
            .Configure<IConfiguration>(ConfigureJwtOptions)
            .Validate(
                IsValid,
                "Jwt settings are invalid: SigningKey must be at least 32 bytes, and Issuer/Audience must be set.")
            .ValidateOnStart();

        services.AddAuthentication(JwtBearerDefaults.AuthenticationScheme).AddJwtBearer();

        services.AddOptions<JwtBearerOptions>(JwtBearerDefaults.AuthenticationScheme)
            .Configure<IOptions<JwtOptions>>(ConfigureBearer);

        return services;
    }

    private static void ConfigureJwtOptions(JwtOptions options, IConfiguration configuration)
    {
        configuration.GetSection(JwtOptions.SectionName).Bind(options);

        options.Issuer = configuration["RASID_JWT_ISSUER"] ?? options.Issuer;
        options.Audience = configuration["RASID_JWT_AUDIENCE"] ?? options.Audience;
        options.SigningKey = configuration["RASID_JWT_SIGNING_KEY"] ?? options.SigningKey;

        if (int.TryParse(configuration["RASID_ACCESS_TOKEN_MINUTES"], out var minutes))
        {
            options.AccessTokenMinutes = minutes;
        }

        if (int.TryParse(configuration["RASID_REFRESH_TOKEN_DAYS"], out var days))
        {
            options.RefreshTokenDays = days;
        }
    }

    private static bool IsValid(JwtOptions options) =>
        !string.IsNullOrWhiteSpace(options.Issuer)
        && !string.IsNullOrWhiteSpace(options.Audience)
        && Encoding.UTF8.GetByteCount(options.SigningKey ?? string.Empty) >= JwtOptions.MinSigningKeyBytes
        && options.AccessTokenMinutes > 0
        && options.RefreshTokenDays > 0;

    private static void ConfigureBearer(JwtBearerOptions bearer, IOptions<JwtOptions> jwtOptions)
    {
        var jwt = jwtOptions.Value;

        // الأسماء زي ما هي في التوكن (sub وrole وsid) من غير mapping لأنواع ClaimTypes.
        bearer.MapInboundClaims = false;

        bearer.TokenValidationParameters = new TokenValidationParameters
        {
            ValidateIssuer = true,
            ValidIssuer = jwt.Issuer,
            ValidateAudience = true,
            ValidAudience = jwt.Audience,
            ValidateIssuerSigningKey = true,
            IssuerSigningKey = new SymmetricSecurityKey(Encoding.UTF8.GetBytes(jwt.SigningKey)),
            ValidAlgorithms = new[] { SecurityAlgorithms.HmacSha256 },
            ValidateLifetime = true,
            RequireExpirationTime = true,
            ClockSkew = TimeSpan.FromSeconds(30),
            NameClaimType = TokenClaims.Subject,
            RoleClaimType = TokenClaims.Role,
        };

        bearer.Events = new JwtBearerEvents
        {
            OnTokenValidated = DbUserTokenValidation.ValidateAsync,

            // الرسالة بتتقرا وقت الرد عشان تطلع بلغة الـ request (الـ code ثابت).
            OnChallenge = async context =>
            {
                context.HandleResponse();
                context.Response.Headers.WWWAuthenticate = "Bearer";

                await ApiErrorResponse.WriteAsync(
                    context.HttpContext,
                    StatusCodes.Status401Unauthorized,
                    ErrorCodes.Unauthorized,
                    Messages.Get(ErrorCodes.Unauthorized));
            },

            OnForbidden = context => ApiErrorResponse.WriteAsync(
                context.HttpContext,
                StatusCodes.Status403Forbidden,
                ErrorCodes.Forbidden,
                Messages.Get(ErrorCodes.Forbidden)),
        };
    }
}