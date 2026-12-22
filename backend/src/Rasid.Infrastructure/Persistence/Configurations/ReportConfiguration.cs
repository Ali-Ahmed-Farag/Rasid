using Microsoft.EntityFrameworkCore;
using Microsoft.EntityFrameworkCore.Metadata.Builders;
using Rasid.Domain.Entities;

namespace Rasid.Infrastructure.Persistence.Configurations;

public sealed class ReportConfiguration : IEntityTypeConfiguration<Report>
{
    public void Configure(EntityTypeBuilder<Report> builder)
    {
        builder.ToTable("Reports", table =>
        {
            table.HasCheckConstraint("CK_Reports_Status", "[Status] IN (N'PendingReview', N'Accepted', N'Rejected')");
            table.HasCheckConstraint("CK_Reports_Category", "[Category] IS NULL OR [Category] IN (N'Scam', N'Misinformation', N'Normal')");
            table.HasCheckConstraint("CK_Reports_ConsentGiven", "[ConsentGiven] = 1");
            table.HasCheckConstraint("CK_Reports_IngestionState", "[IngestionState] IN (N'None', N'Pending', N'Ingested')");
        });

        builder.HasKey(x => x.Id);
        builder.Property(x => x.Id).ValueGeneratedNever();

        builder.Property(x => x.Status).HasConversion<string>().HasMaxLength(20).IsRequired();
        builder.Property(x => x.CleanedText);
        builder.Property(x => x.Category).HasConversion<string>().HasMaxLength(20);
        builder.Property(x => x.AnalysisSnapshotJson);
        builder.Property(x => x.ConsentGiven).IsRequired();
        builder.Property(x => x.IngestionState).HasConversion<string>().HasMaxLength(20).IsRequired();
        builder.Property(x => x.DatasetVersion).HasMaxLength(Report.MaxDatasetVersionLength);
        builder.Property(x => x.ReviewNote).HasMaxLength(Report.MaxReviewNoteLength);
        builder.Property(x => x.CreatedAt).IsRequired();
        builder.Property(x => x.ReviewedAt);
        builder.Property(x => x.ReviewedBy);
        builder.Property(x => x.RowVersion).IsRowVersion();

        builder.HasIndex(x => new { x.UserId, x.ScanId })
            .HasDatabaseName("UX_Reports_User_Scan")
            .IsUnique()
            .HasFilter("[UserId] IS NOT NULL AND [ScanId] IS NOT NULL");

        builder.HasIndex(x => new { x.Status, x.IngestionState, x.ReviewedAt })
            .HasDatabaseName("IX_Reports_Status_Ingestion");

        builder.HasOne<User>()
            .WithMany()
            .HasForeignKey(x => x.UserId)
            .OnDelete(DeleteBehavior.Restrict);

        builder.HasOne<Scan>()
            .WithMany()
            .HasForeignKey(x => x.ScanId)
            .OnDelete(DeleteBehavior.SetNull);
    }
}
