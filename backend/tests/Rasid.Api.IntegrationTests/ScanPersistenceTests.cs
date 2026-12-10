using Microsoft.Data.SqlClient;
using Microsoft.EntityFrameworkCore;
using Rasid.Api.IntegrationTests.Fixtures;
using Rasid.Domain.Entities;
using Rasid.Domain.Enums;
using Rasid.Domain.ValueObjects;

namespace Rasid.Api.IntegrationTests;

public sealed class ScanPersistenceTests : IClassFixture<SqlServerFixture>
{
    private static readonly DateTime Now = new(2026, 12, 10, 12, 0, 0, DateTimeKind.Utc);

    private readonly SqlServerFixture _fixture;

    public ScanPersistenceTests(SqlServerFixture fixture)
    {
        _fixture = fixture;
    }

    [Fact]
    public async Task Scan_result_evidence_and_job_round_trip_with_bilingual_json()
    {
        var connectionString = await _fixture.CreateMigratedDatabaseAsync();

        var user = User.Create("scan-user@example.com", "Ali", "hash", Now);
        var scan = Scan.Create(user.Id, InputType.Text, "win a prize", null, Now, Now.AddSeconds(28));
        var job = ScanJob.Create(scan.Id, null, Now);
        var summary = LocalizedText.Bilingual("ملخص بالعربي", "English summary");
        var reasons = new[]
        {
            LocalizedText.Bilingual("سبب 1", "Reason 1"),
            LocalizedText.Bilingual("سبب 2", "Reason 2"),
        };
        var extracted = ExtractedData.Create(
            new[] { "claim 1" },
            new[] { "https://example.org/win" },
            new[] { "+201000000000" },
            new[] { "Wallet" });
        var agents = new AgentStatuses(
            AgentStatus.Succeeded,
            AgentStatus.Succeeded,
            AgentStatus.Skipped,
            AgentStatus.Succeeded);

        var result = ScanResult.Create(
            scan.Id,
            Verdict.Dangerous,
            Category.Scam,
            0.9325m,
            summary,
            reasons,
            extracted,
            agents,
            "raw ocr text");

        var evidence1 = Evidence.Create(scan.Id, SourceType.ThreatFeed, "Phishing feed", "https://example.org/feed", 0);
        var evidence2 = Evidence.Create(scan.Id, SourceType.ModelAnalysis, "Model analysis", null, 1);

        await using (var write = SqlServerFixture.CreateContext(connectionString))
        {
            write.Users.Add(user);
            write.Scans.Add(scan);
            write.ScanJobs.Add(job);
            write.ScanResults.Add(result);
            write.Evidence.AddRange(evidence1, evidence2);
            await write.SaveChangesAsync();
        }

        await using (var read = SqlServerFixture.CreateContext(connectionString))
        {
            var loaded = await read.Scans
                .AsNoTracking()
                .Include(x => x.Result)
                .Include(x => x.Evidence)
                .Include(x => x.Job)
                .SingleAsync(x => x.Id == scan.Id);

            loaded.Result.Should().NotBeNull();
            loaded.Result!.Verdict.Should().Be(Verdict.Dangerous);
            loaded.Result.Category.Should().Be(Category.Scam);
            loaded.Result.Confidence.Should().Be(0.9325m);
            loaded.Result.Summary.Should().Be(summary);
            loaded.Result.Reasons.Should().Equal(reasons);
            loaded.Result.Extracted.Claims.Should().Equal("claim 1");
            loaded.Result.Extracted.Links.Should().Equal("https://example.org/win");
            loaded.Result.Extracted.Phones.Should().Equal("+201000000000");
            loaded.Result.Extracted.Entities.Should().Equal("Wallet");
            loaded.Result.Agents.Should().Be(agents);
            loaded.Result.OcrText.Should().Be("raw ocr text");

            loaded.Evidence.OrderBy(e => e.Ordinal).Select(e => e.Type)
                .Should().Equal(SourceType.ThreatFeed, SourceType.ModelAnalysis);

            loaded.Job.Should().NotBeNull();
            loaded.Job!.State.Should().Be(JobState.Queued);
            loaded.Job.AttemptCount.Should().Be(0);
        }
    }

    [Fact]
    public async Task Single_language_result_and_null_category_for_unsure_round_trip()
    {
        var connectionString = await _fixture.CreateMigratedDatabaseAsync();

        var user = User.Create("unsure@example.com", "Ali", "hash", Now);
        var scan = Scan.Create(user.Id, InputType.Image, null, "tmp-1", Now, Now.AddSeconds(85));
        var result = ScanResult.Create(
            scan.Id,
            Verdict.Unsure,
            null,
            0m,
            LocalizedText.Single("ar", "لم يتم العثور على نص"),
            Array.Empty<LocalizedText>(),
            null,
            AgentStatuses.AllSkipped,
            string.Empty);

        await using (var write = SqlServerFixture.CreateContext(connectionString))
        {
            write.Users.Add(user);
            write.Scans.Add(scan);
            write.ScanResults.Add(result);
            await write.SaveChangesAsync();
        }

        await using (var read = SqlServerFixture.CreateContext(connectionString))
        {
            var loaded = await read.ScanResults.AsNoTracking().SingleAsync(x => x.ScanId == scan.Id);

            loaded.Verdict.Should().Be(Verdict.Unsure);
            loaded.Category.Should().BeNull();
            loaded.Summary.Languages.Should().Equal("ar");
            loaded.Reasons.Should().BeEmpty();
            loaded.Agents.Should().Be(AgentStatuses.AllSkipped);
        }
    }

    [Fact]
    public async Task ScanJobs_enforces_unique_scan_id()
    {
        var connectionString = await _fixture.CreateMigratedDatabaseAsync();

        var user = User.Create("unique-job@example.com", "Ali", "hash", Now);
        var scan = Scan.Create(user.Id, InputType.Text, "hello", null, Now, Now.AddSeconds(28));

        await using (var write = SqlServerFixture.CreateContext(connectionString))
        {
            write.Users.Add(user);
            write.Scans.Add(scan);
            write.ScanJobs.Add(ScanJob.Create(scan.Id, null, Now));
            await write.SaveChangesAsync();
        }

        await using (var duplicate = SqlServerFixture.CreateContext(connectionString))
        {
            duplicate.ScanJobs.Add(ScanJob.Create(scan.Id, null, Now));

            Func<Task> act = () => duplicate.SaveChangesAsync();

            await act.Should().ThrowAsync<DbUpdateException>();
        }
    }

    [Fact]
    public async Task Check_constraints_reject_invalid_category_status_and_job_state()
    {
        var connectionString = await _fixture.CreateMigratedDatabaseAsync();

        var user = User.Create("checks@example.com", "Ali", "hash", Now);
        var scan = Scan.Create(user.Id, InputType.Text, "hello", null, Now, Now.AddSeconds(28));

        await using (var write = SqlServerFixture.CreateContext(connectionString))
        {
            write.Users.Add(user);
            write.Scans.Add(scan);
            await write.SaveChangesAsync();
        }

        await using var ctx = SqlServerFixture.CreateContext(connectionString);

        var summaryJson = "{\"ar\":\"x\"}";
        var emptyArray = "[]";
        var emptyObject = "{}";

        // Null category with non-Unsure verdict must fail CK_ScanResults_Category.
        Func<Task> invalidCategory = () => ctx.Database.ExecuteSqlInterpolatedAsync(
            $"INSERT INTO dbo.ScanResults (ScanId, Verdict, Category, Confidence, SummaryJson, ReasonsJson, ExtractedJson, AgentsJson) VALUES ({scan.Id}, N'Safe', NULL, 0.9, {summaryJson}, {emptyArray}, {emptyObject}, {emptyObject})");

        // Invalid scan status must fail CK_Scans_Status.
        Func<Task> invalidScanStatus = () => ctx.Database.ExecuteSqlInterpolatedAsync(
            $"UPDATE dbo.Scans SET Status = N'Bogus' WHERE Id = {scan.Id}");

        // Invalid job state must fail CK_ScanJobs_State.
        Func<Task> invalidJobState = () => ctx.Database.ExecuteSqlInterpolatedAsync(
            $"INSERT INTO dbo.ScanJobs (Id, ScanId, State, AttemptCount, NextAttemptAt, CreatedAt, UpdatedAt) VALUES ({Guid.NewGuid()}, {scan.Id}, N'Bogus', 0, {Now}, {Now}, {Now})");

        await invalidCategory.Should().ThrowAsync<SqlException>();
        await invalidScanStatus.Should().ThrowAsync<SqlException>();
        await invalidJobState.Should().ThrowAsync<SqlException>();
    }

    [Fact]
    public async Task Deleting_scan_cascades_to_result_evidence_and_job()
    {
        var connectionString = await _fixture.CreateMigratedDatabaseAsync();

        var user = User.Create("cascade-scan@example.com", "Ali", "hash", Now);
        var scan = Scan.Create(user.Id, InputType.Text, "hello", null, Now, Now.AddSeconds(28));

        await using (var write = SqlServerFixture.CreateContext(connectionString))
        {
            write.Users.Add(user);
            write.Scans.Add(scan);
            write.ScanJobs.Add(ScanJob.Create(scan.Id, null, Now));
            write.ScanResults.Add(ScanResult.Create(
                scan.Id,
                Verdict.Safe,
                Category.Normal,
                0.95m,
                LocalizedText.Single("ar", "آمن"),
                Array.Empty<LocalizedText>(),
                null,
                AgentStatuses.All(AgentStatus.Succeeded),
                null));
            write.Evidence.Add(Evidence.Create(scan.Id, SourceType.ModelAnalysis, "Analysis", null, 0));
            await write.SaveChangesAsync();
        }

        await using (var del = SqlServerFixture.CreateContext(connectionString))
        {
            var entity = await del.Scans.SingleAsync(x => x.Id == scan.Id);
            del.Scans.Remove(entity);
            await del.SaveChangesAsync();
        }

        await using (var verify = SqlServerFixture.CreateContext(connectionString))
        {
            (await verify.ScanResults.CountAsync()).Should().Be(0);
            (await verify.Evidence.CountAsync()).Should().Be(0);
            (await verify.ScanJobs.CountAsync()).Should().Be(0);
        }
    }

    [Fact]
    public async Task Deleting_user_cascades_to_scans_and_children()
    {
        var connectionString = await _fixture.CreateMigratedDatabaseAsync();

        var user = User.Create("cascade-user@example.com", "Ali", "hash", Now);
        var scan = Scan.Create(user.Id, InputType.Link, "https://example.org", null, Now, Now.AddSeconds(28));

        await using (var write = SqlServerFixture.CreateContext(connectionString))
        {
            write.Users.Add(user);
            write.Scans.Add(scan);
            write.ScanJobs.Add(ScanJob.Create(scan.Id, null, Now));
            await write.SaveChangesAsync();
        }

        await using (var del = SqlServerFixture.CreateContext(connectionString))
        {
            var entity = await del.Users.SingleAsync(x => x.Id == user.Id);
            del.Users.Remove(entity);
            await del.SaveChangesAsync();
        }

        await using (var verify = SqlServerFixture.CreateContext(connectionString))
        {
            (await verify.Scans.CountAsync()).Should().Be(0);
            (await verify.ScanJobs.CountAsync()).Should().Be(0);
        }
    }
}