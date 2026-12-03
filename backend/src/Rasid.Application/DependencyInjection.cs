using FluentValidation;
using Microsoft.Extensions.DependencyInjection;
using Rasid.Application.Validators;

namespace Rasid.Application;

public static class DependencyInjection
{
    public static IServiceCollection AddApplication(this IServiceCollection services)
    {
        services.AddValidatorsFromAssemblyContaining<RegisterRequestValidator>();

        return services;
    }
}
