using System.Text;
using System.Text.Json;
using System.Text.Json.Nodes;

// rasid-ai وهمي للتطوير المحلي (G3-P6). مش جزء من الـ solution ومش للإنتاج.
// الرد بشكل CHG-10 ({ar,en}). الكلمات المفتاحية في النص أو الرابط بتحدد الرد.
// الصورة (D11): اسم الملف ما بيوصلش، فبندوّر جوه الـ bytes على stub:scam | stub:maybe | stub:unsure |
// stub:fail | stub:timeout. أي صورة تانية ترجع Safe.
var builder = WebApplication.CreateBuilder(args);
var app = builder.Build();

var serviceKey = Environment.GetEnvironmentVariable("STUB_SERVICE_KEY") ?? "stub-key";

bool Authorized(HttpRequest request) =>
    request.Headers.TryGetValue("X-Service-Key", out var key) && key == serviceKey;

IResult Unauthorized() =>
    Results.Json(new { code = "unauthorized", message = "Invalid service key." }, statusCode: 401);

app.MapGet("/v1/health", (HttpRequest request) =>
    Authorized(request) ? Results.Ok(new { status = "ok", activeModel = "stub" }) : Unauthorized());

app.MapPost("/v1/analyze/text", async (HttpRequest request, CancellationToken ct) =>
    Authorized(request) ? await AnalyzeAsync(request, "content", ct) : Unauthorized());

app.MapPost("/v1/analyze/link", async (HttpRequest request, CancellationToken ct) =>
    Authorized(request) ? await AnalyzeAsync(request, "url", ct) : Unauthorized());

app.MapPost("/v1/analyze/image", async (HttpRequest request, CancellationToken ct) =>
    Authorized(request) ? await AnalyzeImageAsync(request, ct) : Unauthorized());

app.Run("http://localhost:8000");

static async Task<IResult> AnalyzeAsync(HttpRequest request, string field, CancellationToken ct)
{
    string input;

    try
    {
        var body = await JsonNode.ParseAsync(request.Body, cancellationToken: ct);
        input = body?[field]?.GetValue<string>() ?? string.Empty;
    }
    catch (Exception ex) when (ex is JsonException or InvalidOperationException)
    {
        return Results.Json(new { code = "validation_error", message = "Invalid body." }, statusCode: 400);
    }

    return await DecideAsync(input.ToLowerInvariant(), ocrText: null, ct);
}

static async Task<IResult> AnalyzeImageAsync(HttpRequest request, CancellationToken ct)
{
    var file = request.HasFormContentType ? (await request.ReadFormAsync(ct)).Files.GetFile("file") : null;

    if (file is null)
    {
        return Results.Json(new { code = "validation_error", message = "Invalid body." }, statusCode: 400);
    }

    using var buffer = new MemoryStream();
    await file.CopyToAsync(buffer, ct);

    var bytes = Encoding.Latin1.GetString(buffer.ToArray());
    var keyword = new[] { "scam", "maybe", "unsure", "fail", "timeout" }
        .FirstOrDefault(word => bytes.Contains("stub:" + word, StringComparison.OrdinalIgnoreCase));

    return await DecideAsync(keyword ?? string.Empty, ocrText: "stub ocr text", ct);
}

static async Task<IResult> DecideAsync(string text, string? ocrText, CancellationToken ct)
{
    if (Has(text, "fail", "فشل"))
    {
        return Results.Json(new { code = "ai_unavailable", message = "Stub failure." }, statusCode: 503);
    }

    if (Has(text, "timeout"))
    {
        await Task.Delay(Timeout.Infinite, ct);
    }

    if (Has(text, "scam", "نصب"))
    {
        return Results.Ok(Result(
            "Dangerous", "Scam", 0.93,
            ("الرسالة دي شبه نصب. متدوسش على اللينك.", "This looks like a scam. Do not click the link."),
            new[]
            {
                ("اللينك بيقلّد اسم محفظة إلكترونية.", "The link imitates an e-wallet."),
                ("الرسالة بتستعجلك تدخل بياناتك.", "The message pushes you to enter your data."),
            },
            threat: true, ocrText));
    }

    if (Has(text, "maybe", "ممكن"))
    {
        return Results.Ok(Result(
            "Suspicious", "Misinformation", 0.62,
            ("الرسالة فيها حاجات مشبوهة. اتأكد من المصدر.", "This message looks suspicious. Check the source."),
            new[] { ("مفيش مصدر واضح للمعلومة.", "There is no clear source for the claim.") },
            threat: false, ocrText));
    }

    if (Has(text, "unsure", "مش متأكد"))
    {
        return Results.Ok(Result(
            "Unsure", null, 0.31,
            ("مفيش أدلة كفاية نحكم بيها. اتأكد من المصدر.", "Not enough evidence to decide. Verify the source."),
            Array.Empty<(string, string)>(),
            threat: false, ocrText));
    }

    return Results.Ok(Result(
        "Safe", "Normal", 0.9,
        ("الرسالة دي تبدو آمنة.", "This message looks safe."),
        Array.Empty<(string, string)>(),
        threat: false, ocrText));
}

static bool Has(string text, params string[] words) => words.Any(text.Contains);

static object Result(
    string verdict,
    string? category,
    double confidence,
    (string Ar, string En) summary,
    (string Ar, string En)[] reasons,
    bool threat,
    string? ocrText)
{
    var sources = new List<object>();

    if (threat)
    {
        sources.Add(new { type = "ThreatFeed", title = "قائمة تصيّد", url = "https://example.org/feed" });
    }

    sources.Add(new { type = "ModelAnalysis", title = "تحليل النظام", url = (string?)null });

    return new
    {
        verdict,
        category,
        confidence,
        summary = new { ar = summary.Ar, en = summary.En },
        reasons = reasons.Select(r => new { ar = r.Ar, en = r.En }).ToArray(),
        sources,
        extracted = new { claims = Array.Empty<string>(), links = Array.Empty<string>(), phones = Array.Empty<string>(), entities = Array.Empty<string>() },
        agents = new
        {
            messageAnalyzer = "Succeeded",
            linkChecker = threat ? "Succeeded" : "Skipped",
            factResearcher = "Succeeded",
            verdictWriter = "Succeeded",
        },
        ocrText,
    };
}
