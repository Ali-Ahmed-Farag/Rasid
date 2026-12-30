using System.Text.Json;
using System.Text.Json.Nodes;
using Rasid.Application.Common.Exceptions;
using Rasid.Application.Validators;

namespace Rasid.Application.Tests;

public sealed class ModelQualitySchemaTests
{
    private static string Contracts(params string[] parts)
    {
        var directory = new DirectoryInfo(AppContext.BaseDirectory);

        while (directory is not null && !Directory.Exists(Path.Combine(directory.FullName, "ai", "contracts")))
        {
            directory = directory.Parent;
        }

        directory.Should().NotBeNull("the tests run inside the repository");

        return Path.Combine([directory!.FullName, "ai", "contracts", .. parts]);
    }

    private static JsonObject Example(string testSet) =>
        JsonNode.Parse(File.ReadAllText(Contracts("examples", $"model-quality-{testSet}.example.json")))!.AsObject();

    private static Action Validating(string json) => () =>
    {
        using var document = JsonDocument.Parse(json);
        ModelQualitySchema.EnsureValid(document.RootElement);
    };

    [Fact]
    public void The_embedded_schema_is_the_contract_one()
    {
        using var stream = typeof(ModelQualitySchema).Assembly
            .GetManifestResourceStream(ModelQualitySchema.ResourceName)!;
        using var reader = new StreamReader(stream);

        static string Lines(string text) => text.Replace("\r\n", "\n").TrimEnd();

        Lines(reader.ReadToEnd()).Should().Be(Lines(File.ReadAllText(Contracts("model-quality-report.schema.json"))));
    }

    [Theory]
    [InlineData("open")]
    [InlineData("egy")]
    public void The_contract_examples_are_valid(string testSet)
    {
        Validating(Example(testSet).ToJsonString()).Should().NotThrow();
    }

    [Theory]
    [InlineData("evaluatedAt", "\"2026-13-99T00:00:00Z\"")]
    [InlineData("modelVersion", "\"rasid-1\"")]
    [InlineData("reportSchemaVersion", "2")]
    [InlineData("testSetName", "\"other\"")]
    public void A_wrong_value_is_reported_on_its_field(string field, string value)
    {
        var report = Example("egy");
        report[field] = JsonNode.Parse(value);

        Validating(report.ToJsonString()).Should().Throw<ValidationFailedException>()
            .Which.Details.Should().Contain(d => d.Field == field);
    }

    [Theory]
    [InlineData("null")]
    [InlineData("[]")]
    [InlineData("{}")]
    [InlineData("{\"a\":1,\"a\":2}")]
    public void Anything_that_is_not_a_report_is_rejected(string json)
    {
        Validating(json).Should().Throw<ValidationFailedException>();
    }

    [Fact]
    public void An_unexpected_field_is_rejected()
    {
        var report = Example("open");
        report["extra"] = 1;

        Validating(report.ToJsonString()).Should().Throw<ValidationFailedException>();
    }
}
