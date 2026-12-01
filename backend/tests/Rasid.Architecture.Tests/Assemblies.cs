using System.Reflection;

namespace Rasid.Architecture.Tests;

internal static class Assemblies
{
    public static readonly Assembly Domain = Assembly.Load("Rasid.Domain");
    public static readonly Assembly Application = Assembly.Load("Rasid.Application");
    public static readonly Assembly Infrastructure = Assembly.Load("Rasid.Infrastructure");
    public static readonly Assembly Api = Assembly.Load("Rasid.Api");

    public static string[] ReferencedNames(Assembly assembly) =>
        assembly.GetReferencedAssemblies()
            .Select(a => a.Name ?? string.Empty)
            .ToArray();
}