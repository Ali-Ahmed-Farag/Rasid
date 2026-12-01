using Rasid.Api.Middleware;

var builder = WebApplication.CreateBuilder(args);

var app = builder.Build();

app.UseMiddleware<ExceptionHandlingMiddleware>();

app.Run();

// مطلوبة عشان WebApplicationFactory<Program> في اختبارات الـ Integration.
public partial class Program;
