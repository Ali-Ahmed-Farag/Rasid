using Microsoft.AspNetCore.Diagnostics.HealthChecks;
using Rasid.Api.Extensions;
using Rasid.Api.Middleware;

var builder = WebApplication.CreateBuilder(args);

builder.Host.UseRasidSerilog();
builder.Services.AddRasidServices(builder.Configuration);

var app = builder.Build();

app.UseMiddleware<RequestLoggingMiddleware>();
app.UseMiddleware<SecurityHeadersMiddleware>();
app.UseMiddleware<ExceptionHandlingMiddleware>();
app.UseCors(RasidServiceCollectionExtensions.CorsPolicyName);

// Swagger في التطوير بس، أو لو Swagger:Enabled=true صراحةً.
if (app.Environment.IsDevelopment() || app.Configuration.GetValue<bool>("Swagger:Enabled"))
{
    app.UseRasidSwagger();
}

app.MapControllers();

// Liveness بس: العملية شغالة (من غير فحص DB). الـ readiness بييجي مع الـ DB في G1.
app.MapHealthChecks("/health/live", new HealthCheckOptions { Predicate = _ => false });

app.Run();

// مطلوبة عشان WebApplicationFactory<Program> في اختبارات الـ Integration.
public partial class Program;
