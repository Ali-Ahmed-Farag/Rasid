namespace Rasid.Application.Options;

/// <summary>إعدادات الاتصال بـ rasid-ai. المفتاح بيتقرا من البيئة (RASID_AI_SERVICE_KEY) ومبيتسجلش في أي log.</summary>
public sealed class AiOptions
{
    public const string SectionName = "Ai";

    public string BaseUrl { get; set; } = "http://rasid-ai:8000";

    public string ServiceKey { get; set; } = string.Empty;

    public int TimeoutTextSeconds { get; set; } = 25;

    public int TimeoutImageSeconds { get; set; } = 80;
}