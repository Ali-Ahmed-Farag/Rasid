using System.Text.Json;
using Json.Schema;
using Rasid.Application.Common;
using Rasid.Application.Common.Exceptions;
using Rasid.Application.Localization;

namespace Rasid.Application.Validators;

/// <summary>Checks a report against the embedded JSON Schema (draft 2020-12), formats included.</summary>
public static class ModelQualitySchema
{
    public const string ResourceName = "model-quality-report.schema.json";

    private const string RootField = "report";
    private const int MaxDetails = 20;

    private static readonly Lazy<JsonSchema> Schema = new(Load);

    public static void EnsureValid(JsonElement report)
    {
        // A repeated name would make the stored JSON ambiguous for its readers.
        if (HasDuplicateNames(report))
        {
            throw Invalid([RootField]);
        }

        var results = Schema.Value.Evaluate(
            report,
            new EvaluationOptions { OutputFormat = OutputFormat.List, RequireFormatValidation = true });

        if (results.IsValid)
        {
            return;
        }

        var fields = new List<string>();

        foreach (var detail in results.Details ?? [])
        {
            if (!detail.IsValid && detail.Errors is { Count: > 0 })
            {
                var path = detail.InstanceLocation.ToString().Trim('/').Replace('/', '.');
                fields.Add(path.Length == 0 ? RootField : path);
            }
        }

        throw Invalid(fields.Count == 0 ? [RootField] : fields.Distinct().Take(MaxDetails));
    }

    public static ValidationFailedException Invalid(IEnumerable<string> fields) =>
        new(fields
            .Select(f => new ApiErrorDetail(f, Messages.Get(MessageKeys.Validation.ModelQualitySchema)))
            .ToArray());

    private static bool HasDuplicateNames(JsonElement element)
    {
        if (element.ValueKind == JsonValueKind.Array)
        {
            return element.EnumerateArray().Any(HasDuplicateNames);
        }

        if (element.ValueKind != JsonValueKind.Object)
        {
            return false;
        }

        var names = new HashSet<string>(StringComparer.Ordinal);

        return element.EnumerateObject().Any(p => !names.Add(p.Name) || HasDuplicateNames(p.Value));
    }

    private static JsonSchema Load()
    {
        using var stream = typeof(ModelQualitySchema).Assembly.GetManifestResourceStream(ResourceName)
            ?? throw new InvalidOperationException($"Missing embedded resource {ResourceName}.");
        using var reader = new StreamReader(stream);

        return JsonSchema.FromText(reader.ReadToEnd());
    }
}
