namespace Rasid.Application.Interfaces;

/// <summary>
/// Temporary storage for uploaded images. Files are named by a random GUID (the returned reference);
/// no user-supplied name or path ever reaches the file system.
/// </summary>
public interface ITempFileStore
{
    /// <summary>Streams the content to a new file and returns its reference. A partial file is removed if copying fails.</summary>
    Task<string> SaveAsync(Stream content, CancellationToken cancellationToken);

    /// <summary>Opens the file for sequential reading. Throws ArgumentException for a malformed reference and FileNotFoundException if missing.</summary>
    Stream OpenRead(string fileRef);

    /// <summary>Deletes the file. Never throws for a missing file or a malformed reference.</summary>
    Task DeleteAsync(string fileRef, CancellationToken cancellationToken);

    /// <summary>References of files last written before the given UTC cutoff (candidates for the scavenger).</summary>
    Task<IReadOnlyList<string>> ListOrphansAsync(DateTime olderThanUtc, CancellationToken cancellationToken);
}
