using Microsoft.Extensions.Options;
using Rasid.Application.Interfaces;
using Rasid.Application.Options;

namespace Rasid.Infrastructure.Images;

/// <summary>
/// File-system temp storage for uploaded images. A file is "{guid-N}.tmp" inside the configured directory.
/// References are validated strictly (lowercase 32-hex GUID), so a user-controlled value can never
/// escape the directory. File content, names and paths are never logged here.
/// </summary>
public sealed class TempFileStore : ITempFileStore
{
    private const string Extension = ".tmp";
    private const int BufferSize = 81920;

    private readonly string _directory;

    public TempFileStore(IOptions<ImageOptions> options)
    {
        var configured = options.Value.TempDir;

        _directory = Path.GetFullPath(
            string.IsNullOrWhiteSpace(configured)
                ? Path.Combine(Path.GetTempPath(), "rasid-tmp")
                : configured);

        Directory.CreateDirectory(_directory);
    }

    public async Task<string> SaveAsync(Stream content, CancellationToken cancellationToken)
    {
        ArgumentNullException.ThrowIfNull(content);

        Directory.CreateDirectory(_directory);

        var fileRef = Guid.NewGuid().ToString("N");
        var path = PathFor(fileRef);

        try
        {
            await using (var target = new FileStream(
                path,
                FileMode.CreateNew,
                FileAccess.Write,
                FileShare.None,
                BufferSize,
                FileOptions.Asynchronous | FileOptions.SequentialScan))
            {
                await content.CopyToAsync(target, BufferSize, cancellationToken);
                await target.FlushAsync(cancellationToken);
            }
        }
        catch
        {
            TryDelete(path);
            throw;
        }

        return fileRef;
    }

    public Stream OpenRead(string fileRef)
    {
        if (!IsValidRef(fileRef))
        {
            throw new ArgumentException("Malformed temp file reference.", nameof(fileRef));
        }

        // FileShare.Delete lets a cancel or delete remove the file while a worker still reads it.
        return new FileStream(
            PathFor(fileRef),
            FileMode.Open,
            FileAccess.Read,
            FileShare.Read | FileShare.Delete,
            BufferSize,
            FileOptions.Asynchronous | FileOptions.SequentialScan);
    }

    public Task DeleteAsync(string fileRef, CancellationToken cancellationToken)
    {
        // Cleanup must run even when the caller is cancelled, so the token is intentionally not observed.
        _ = cancellationToken;

        if (IsValidRef(fileRef))
        {
            TryDelete(PathFor(fileRef));
        }

        return Task.CompletedTask;
    }

    public Task<IReadOnlyList<string>> ListOrphansAsync(DateTime olderThanUtc, CancellationToken cancellationToken)
    {
        var result = new List<string>();

        if (Directory.Exists(_directory))
        {
            foreach (var file in new DirectoryInfo(_directory).EnumerateFiles("*" + Extension))
            {
                cancellationToken.ThrowIfCancellationRequested();

                var name = Path.GetFileNameWithoutExtension(file.Name);

                if (string.Equals(file.Extension, Extension, StringComparison.OrdinalIgnoreCase)
                    && IsValidRef(name)
                    && file.LastWriteTimeUtc < olderThanUtc)
                {
                    result.Add(name);
                }
            }
        }

        return Task.FromResult<IReadOnlyList<string>>(result);
    }

    private string PathFor(string fileRef) => Path.Combine(_directory, fileRef + Extension);

    private static bool IsValidRef(string? fileRef) =>
        fileRef is { Length: 32 }
        && Guid.TryParseExact(fileRef, "N", out var guid)
        && guid.ToString("N") == fileRef;

    private static void TryDelete(string path)
    {
        try
        {
            File.Delete(path);
        }
        catch (IOException)
        {
            // Best effort: the scavenger removes leftovers.
        }
        catch (UnauthorizedAccessException)
        {
            // Best effort: the scavenger removes leftovers.
        }
    }
}
