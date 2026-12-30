using System.Text.Encodings.Web;
using System.Text.Json;
using System.Text.Json.Nodes;
using Microsoft.AspNetCore.Hosting;
using Microsoft.AspNetCore.Mvc.Testing;
using Rasid.Api.IntegrationTests.TestSupport;

namespace Rasid.Api.IntegrationTests;

/// <summary>
/// The committed documents in backend/openapi are the contract (D57). Changing the API without raising
/// info.version fails here. After raising it, rewrite the files with RASID_UPDATE_OPENAPI=1.
/// </summary>
public sealed class OpenApiSnapshotTests
{
    private const string UpdateVariable = "RASID_UPDATE_OPENAPI";

    private static readonly JsonSerializerOptions Indented = new()
    {
        WriteIndented = true,
        Encoder = JavaScriptEncoder.UnsafeRelaxedJsonEscaping,
    };

    static OpenApiSnapshotTests() => TestHostDefaults.DisableConfigReload();

    public enum SnapshotState
    {
        Same,
        VersionNotRaised,
        Outdated,
    }

    [Theory]
    [InlineData("v1")]
    [InlineData("internal")]
    public async Task The_document_matches_the_committed_snapshot(string document)
    {
        var current = await DocumentAsync(document);
        var path = Path.Combine(BackendFolder(), "openapi", $"{document}.json");
        var committed = File.Exists(path) ? JsonNode.Parse(await File.ReadAllTextAsync(path)) : null;
        var state = committed is null ? SnapshotState.Outdated : Compare(committed, current);

        state.Should().NotBe(
            SnapshotState.VersionNotRaised,
            "the {0} contract changed, so info.version must be raised (CHG)",
            document);

        if (Environment.GetEnvironmentVariable(UpdateVariable) == "1")
        {
            Directory.CreateDirectory(Path.GetDirectoryName(path)!);
            var text = current.ToJsonString(Indented).ReplaceLineEndings("\n");
            await File.WriteAllTextAsync(path, text + "\n");
            return;
        }

        state.Should().Be(SnapshotState.Same, "run the tests with {0}=1 and commit the file", UpdateVariable);
    }

    [Theory]
    [InlineData("1.0.0", "a", "1.0.0", "a", SnapshotState.Same)]
    [InlineData("1.0.0", "a", "1.0.0", "b", SnapshotState.VersionNotRaised)]
    [InlineData("1.1.0", "a", "1.0.0", "b", SnapshotState.VersionNotRaised)]
    [InlineData("1.0.0", "a", "1.1.0", "b", SnapshotState.Outdated)]
    public void A_change_needs_a_higher_version(
        string oldVersion, string oldPath, string newVersion, string newPath, SnapshotState expected)
    {
        static JsonNode Document(string version, string path) => new JsonObject
        {
            ["info"] = new JsonObject { ["version"] = version },
            ["paths"] = new JsonObject { [path] = new JsonObject() },
        };

        Compare(Document(oldVersion, oldPath), Document(newVersion, newPath)).Should().Be(expected);
    }

    [Fact]
    public async Task Every_client_request_and_success_reply_has_an_example()
    {
        var document = await DocumentAsync("v1");
        var missing = new List<string>();

        foreach (var (path, item) in document["paths"]!.AsObject())
        {
            foreach (var (method, operation) in item!.AsObject())
            {
                var bodies = operation!["responses"]!.AsObject()
                    .Where(response => response.Key.StartsWith('2'))
                    .Select(response => (Name: response.Key, Body: response.Value))
                    .Append((Name: "request", Body: operation["requestBody"]));

                foreach (var (name, body) in bodies)
                {
                    var schema = body?["content"]?["application/json"]?["schema"];
                    if (schema is not null && !HasExample(document, schema))
                    {
                        missing.Add($"{method} {path} {name}");
                    }
                }
            }
        }

        missing.Should().BeEmpty();
    }

    private static bool HasExample(JsonNode document, JsonNode schema)
    {
        if (schema["$ref"] is { } reference)
        {
            var name = reference.GetValue<string>().Split('/')[^1];
            return HasExample(document, document["components"]!["schemas"]![name]!);
        }

        return schema["example"] is not null
            || (schema["items"] is { } items && HasExample(document, items));
    }

    private static SnapshotState Compare(JsonNode committed, JsonNode current)
    {
        if (JsonNode.DeepEquals(committed, current))
        {
            return SnapshotState.Same;
        }

        return VersionOf(current) > VersionOf(committed) ? SnapshotState.Outdated : SnapshotState.VersionNotRaised;
    }

    private static Version VersionOf(JsonNode document) =>
        Version.Parse(document["info"]!["version"]!.GetValue<string>());

    // A plain host: RasidFactory adds test controllers, which are not part of the contract.
    private static async Task<JsonNode> DocumentAsync(string document)
    {
        await using var factory = new WebApplicationFactory<Program>().WithWebHostBuilder(builder =>
        {
            builder.UseEnvironment("Development");
            builder.UseSetting(
                "RASID_SQL_CONNECTION",
                "Server=127.0.0.1,1;Database=unused;User Id=sa;Password=Unused-Passw0rd;TrustServerCertificate=true");
            builder.UseSetting("RASID_JWT_SIGNING_KEY", "openapi-snapshot-signing-key-0123456789");
            builder.UseSetting("Database:MigrateOnStartup", "false");
            builder.UseSetting("Workers:Enabled", "false");
        });

        return JsonNode.Parse(await factory.CreateClient().GetStringAsync($"/swagger/{document}/swagger.json"))!;
    }

    private static string BackendFolder()
    {
        var directory = new DirectoryInfo(AppContext.BaseDirectory);

        while (directory is not null && !File.Exists(Path.Combine(directory.FullName, "Rasid.sln")))
        {
            directory = directory.Parent;
        }

        return directory?.FullName ?? throw new InvalidOperationException("backend/Rasid.sln was not found.");
    }
}
