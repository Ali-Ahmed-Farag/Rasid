using Microsoft.AspNetCore.Diagnostics.HealthChecks;
using Rasid.Api.Extensions;
using Rasid.Api.Middleware;

var builder = WebApplication.CreateBuilder(args);

builder.Host.UseRasidSerilog();
builder.Services.AddRasidServices(builder.Configuration);

var app = builder.Build();

// First, so that everything after it sees the client address (D56).
app.UseRasidForwardedHeaders();

app.UseMiddleware<RequestLoggingMiddleware>();
app.UseMiddleware<SecurityHeadersMiddleware>();

// اللغة (Accept-Language) لازم تتحدد قبل الـ exception handler والـ auth عشان كل الرسائل تطلع بلغة الـ request.
app.UseRasidLocalization();

app.UseMiddleware<ExceptionHandlingMiddleware>();
app.UseCors(RasidServiceCollectionExtensions.CorsPolicyName);

// Swagger في التطوير بس، أو لو Swagger:Enabled=true صراحةً.
if (app.Environment.IsDevelopment() || app.Configuration.GetValue<bool>("Swagger:Enabled"))
{
    app.UseRasidSwagger();
}

app.UseAuthentication();
app.UseAuthorization();

// After authorization: user limits need the claims, and a request without a token gets 401.
app.UseRateLimiter();

// بعد الـ auth عشان الطلب من غير توكن ياخد 401 الأول.
app.UseMiddleware<RequestBodyLimitMiddleware>();

app.MapControllers();

// live: العملية شغالة (من غير فحص DB). ready: الـ DB متصلة والـ migrations مطبقة.
app.MapHealthChecks("/health/live", new HealthCheckOptions { Predicate = _ => false });
app.MapHealthChecks("/health/ready", new HealthCheckOptions { Predicate = check => check.Tags.Contains("ready") });

// Production يرفض يبدأ لو patterns.json ناقص أو غير صالح (D13).
app.ValidatePiiPatterns();

// Production refuses to start without usable trend keys (D23).
app.ValidateTrendKeys();
app.ValidateTrendMinK();

await app.MigrateAndSeedAsync();

app.Run();

// مطلوبة عشان WebApplicationFactory<Program> في اختبارات الـ Integration.
public partial class Program;
