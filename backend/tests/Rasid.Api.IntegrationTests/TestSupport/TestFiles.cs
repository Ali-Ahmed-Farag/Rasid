using Rasid.Application.Options;
using Rasid.Infrastructure.Images;
using MsOptions = Microsoft.Extensions.Options.Options;

namespace Rasid.Api.IntegrationTests.TestSupport;

/// <summary>مخزن ملفات مشترك للاختبارات اللي مش بتفحص الملفات نفسها.</summary>
internal static class TestFiles
{
    public static TempFileStore Store { get; } = CreateStore(Path.Combine(Path.GetTempPath(), "rasid-tests-shared"));

    public static TempFileStore CreateStore(string directory) =>
        new(MsOptions.Create(new ImageOptions { TempDir = directory }));
}
