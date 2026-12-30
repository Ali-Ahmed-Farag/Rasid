using FluentValidation;
using Microsoft.Extensions.DependencyInjection;
using Rasid.Application.Interfaces;
using Rasid.Application.Services;
using Rasid.Application.Validators;

namespace Rasid.Application;

public static class DependencyInjection
{
    public static IServiceCollection AddApplication(this IServiceCollection services)
    {
        services.AddValidatorsFromAssemblyContaining<RegisterRequestValidator>();

        services.AddScoped<IAuthService, AuthService>();
        services.AddScoped<IScanService, ScanService>();
        services.AddScoped<IReportService, ReportService>();
        services.AddScoped<IReportReviewService, ReportReviewService>();
        services.AddScoped<IInternalReportsService, InternalReportsService>();
        services.AddScoped<IUserDataDeletionService, UserDataDeletionService>();
        services.AddScoped<IUserAdminService, UserAdminService>();
        services.AddScoped<IAuditLogQueryService, AuditLogQueryService>();
        services.AddScoped<IModelQualityService, ModelQualityService>();
        services.AddScoped<IAlertService, AlertService>();
        services.AddScoped<IAlertPushService, AlertPushService>();
        services.AddScoped<IDeviceService, DeviceService>();
        services.AddScoped<ITrendStatsService, TrendStatsService>();
        services.AddScoped<IAuditLogger, AuditLogger>();
        services.AddSingleton<IAiResultValidator, AiResultValidator>();
        services.AddScoped<IScanProcessor, ScanProcessor>();

        return services;
    }
}
