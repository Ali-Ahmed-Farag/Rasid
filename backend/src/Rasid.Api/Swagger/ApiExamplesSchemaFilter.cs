using System.Text.Json;
using System.Text.Json.Serialization;
using Microsoft.OpenApi.Any;
using Microsoft.OpenApi.Models;
using Rasid.Application.Common;
using Rasid.Application.DTOs.Admin;
using Rasid.Application.DTOs.Alerts;
using Rasid.Application.DTOs.Auth;
using Rasid.Application.DTOs.Devices;
using Rasid.Application.DTOs.Reports;
using Rasid.Application.DTOs.Scans;
using Rasid.Application.DTOs.Trends;
using Rasid.Application.DTOs.Users;
using Rasid.Domain.Enums;
using Swashbuckle.AspNetCore.SwaggerGen;

namespace Rasid.Api.Swagger;

/// <summary>
/// أمثلة الطلبات والردود لكل endpoints العملاء. القيم توضيحية بس، مش توكنات ولا بيانات حقيقية.
/// الأمثلة objects من نفس الـ DTOs، فأي تغيير في شكلها بيظهر وقت الـ build.
/// </summary>
public sealed class ApiExamplesSchemaFilter : ISchemaFilter
{
    private static readonly JsonSerializerOptions Json = new(JsonSerializerDefaults.Web)
    {
        Converters = { new JsonStringEnumConverter() },
    };

    private static readonly IReadOnlyDictionary<Type, string> Examples = Build();

    public void Apply(OpenApiSchema schema, SchemaFilterContext context)
    {
        if (Examples.TryGetValue(context.Type, out var json))
        {
            IOpenApiAny example = OpenApiAnyFactory.CreateFromJson(json);
            schema.Example = example;
        }
    }

    private static Dictionary<Type, string> Build()
    {
        var examples = new Dictionary<Type, string>();

        void Add<T>(T value) => examples[typeof(T)] = JsonSerializer.Serialize(value, Json);

        void AddPage<T>(T item) => Add(new PagedResult<T>([item], 1, 20, 1));

        var id = Guid.Parse("3b1c2f7e-5a0e-4a53-9a77-0f3a1f0b6c11");
        var created = new DateTime(2026, 11, 4, 10, 0, 0, DateTimeKind.Utc);
        var later = created.AddHours(2);
        var day = DateOnly.FromDateTime(created);
        var agents = new AgentsDto(
            AgentStatus.Succeeded, AgentStatus.Succeeded, AgentStatus.Succeeded, AgentStatus.Succeeded);
        var source = new SourceDto(SourceType.ThreatFeed, "Threat feed match", "https://example.com/report");
        const string Summary = "الرسالة بتطلب كود التحقق، وده أسلوب احتيال معروف.";
        const string Reason = "طلب إرسال كود خاص.";
        const string Message = "مبروك كسبت جايزة، ابعت الكود اللي وصلك.";

        var user = new UserDto(id, "user@example.com", "User", created);
        Add(new RegisterRequest("user@example.com", "Passw0rdX", "أحمد"));
        Add(new LoginRequest("user@example.com", "Passw0rdX"));
        Add(new RefreshRequest("refresh-token-example"));
        Add(new LogoutRequest("refresh-token-example"));
        Add(user);
        Add(new AuthResponse(user, "access-token-example", "refresh-token-example", 900));
        Add(new TokenResponse("access-token-example", "refresh-token-example", 900));

        Add(new CreateScanRequest(InputType.Text, Message));
        Add(new ScanAcceptedDto(id, ScanStatus.Pending, InputType.Text, created));
        Add(new ScanResultDto(
            id,
            ScanStatus.Completed,
            InputType.Text,
            created,
            Verdict.Dangerous,
            Category.Scam,
            0.93m,
            Summary,
            [Reason],
            [source],
            new ExtractedDto(["كسبت جايزة"], [], [], []),
            agents,
            null));
        AddPage(new ScanSummaryDto(
            id, ScanStatus.Completed, InputType.Text, Verdict.Dangerous, Category.Scam, created));

        Add(new CreateReportRequest(null, Message, true));
        Add(new ReportCreatedDto(id, ReportStatus.PendingReview, created));
        AddPage(new ReportSummaryDto(id, ReportStatus.Accepted, created, later));

        AddPage(new AdminReportSummaryDto(id, ReportStatus.PendingReview, created));
        Add(new AdminReportDetailDto(
            id,
            ReportStatus.PendingReview,
            Message,
            new AnalysisSnapshotDto(
                Verdict.Dangerous,
                Category.Scam,
                0.93m,
                Summary,
                [Reason],
                [source],
                new SnapshotExtractedDto(["كسبت جايزة"], []),
                agents),
            null,
            true,
            null,
            null,
            created,
            null));
        Add(new ReviewReportRequest(ReviewAction.Accept, Category.Scam, "احتيال واضح."));

        AddPage(new UserAdminSummaryDto(id, "user@example.com", UserRole.User, UserStatus.Active, created));
        Add(new ChangeRoleRequest(UserRole.Reviewer));
        Add(new RoleChangedDto(id, UserRole.Reviewer, later));
        AddPage(new AuditLogItem(id, id, "user.role_changed", "user", id.ToString(), created));
        Add(new TrendsReportDto(
            day,
            day,
            [new CategoryCountDto(Category.Scam, 12)],
            3,
            [new DomainCountDto("example.com", 7)],
            [new DayCountDto(day, 15)]));

        var startsAt = created;
        Add(new CreateAlertRequest("تحذير من رسائل الجوايز", "ماتبعتش أي كود لحد.", startsAt, null));
        Add(new AlertDetailDto(id, "تحذير من رسائل الجوايز", "ماتبعتش أي كود لحد.", startsAt, null, created));
        AddPage(new AlertSummaryDto(id, "تحذير من رسائل الجوايز", "ماتبعتش أي كود لحد.", startsAt, null, created));

        Add(new RegisterDeviceRequest("Android", "device-token-example"));
        Add(new DeviceCreatedDto(id, created));
        Add(new DeleteMyDataRequest(true));
        Add(new DeleteMyDataResponse(true, new DeletedCountsDto(4, 1, 1, 2)));

        Add(new ApiError(
            "validation_error",
            "المدخلات غير صالحة.",
            [new ApiErrorDetail("email", "الإيميل مطلوب.")],
            "00-4bf92f3577b34da6a3ce929d0e0e4736-00f067aa0ba902b7-01"));

        // Model quality is a free JSON document (the DS schema): this mirrors ai/contracts/examples.
        examples[typeof(JsonElement)] = ModelQualityExample;

        return examples;
    }

    private const string ModelQualityExample = """
        {"reportSchemaVersion":1,"modelVersion":"rasid-20261224-0000000-r1","datasetVersion":"synthetic-dataset_v1.0",
        "testSetVersion":"synthetic-open-v1","testSetName":"open",
        "components":{"llm":"synthetic-llm","promptVersion":"synthetic-prompt-v1",
        "baselineVersion":"synthetic-baseline-v1","embeddingModel":"synthetic-embedding"},
        "evaluatedAt":"2026-12-24T00:00:00Z",
        "metrics":{"category":{"perClass":[
        {"category":"Scam","precision":0.8,"recall":0.8,"f1":0.8,"support":10},
        {"category":"Misinformation","precision":0.8,"recall":0.8,"f1":0.8,"support":10},
        {"category":"Normal","precision":0.8,"recall":0.8,"f1":0.8,"support":10}],
        "macroF1":0.8,"weightedF1":0.8,
        "confusionMatrix":{"labels":["Scam","Misinformation","Normal"],"rows":[[8,1,1],[1,8,1],[1,1,8]]}},
        "unsure":{"rate":0.0,"coverage":1.0}}}
        """;
}
