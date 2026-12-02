using Microsoft.Extensions.DependencyInjection;
using Rasid.Application.Interfaces;
using Rasid.Infrastructure.Services;

namespace Rasid.Infrastructure;

public static class DependencyInjection
{
    public static IServiceCollection AddInfrastructure(this IServiceCollection services)
    {
        services.AddSingleton<IClock, SystemClock>();

        return services;
    }
}
