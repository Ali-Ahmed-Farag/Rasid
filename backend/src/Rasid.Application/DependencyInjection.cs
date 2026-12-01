using Microsoft.Extensions.DependencyInjection;

namespace Rasid.Application;

public static class DependencyInjection
{
    public static IServiceCollection AddApplication(this IServiceCollection services)
    {
        return services;
    }
}
