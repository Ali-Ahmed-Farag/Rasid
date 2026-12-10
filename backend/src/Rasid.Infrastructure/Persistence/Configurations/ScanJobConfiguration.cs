using Microsoft.EntityFrameworkCore;
using Microsoft.EntityFrameworkCore.Metadata.Builders;
using Rasid.Domain.Entities;

namespace Rasid.Infrastructure.Persistence.Configurations;

public sealed class ScanJobConfiguration : IEntityTypeConfiguration<ScanJob>
{
    public void Configure(EntityTypeBuilder<ScanJob> builder)
    {
        builder.ToTable("ScanJobs", table =>
        {
            table.HasCheckConstraint("CK_ScanJobs_State", "[State] IN (N'Queued', N'Running', N'Completed', N'Failed', N'Cancelled')");
        });

        builder.HasKey(x => x.Id);
        builder.Property(x => x.Id).ValueGeneratedNever();

        builder.Ignore(x => x.IsFinished);

        builder.Property(x => x.ScanId).IsRequired();
        builder.HasIndex(x => x.ScanId).IsUnique().HasDatabaseName("UQ_ScanJobs_Scan");

        builder.Property(x => x.State).HasConversion<string>().HasMaxLength(20).IsRequired();
        builder.Property(x => x.AttemptCount).IsRequired().HasDefaultValue(0);
        builder.Property(x => x.NextAttemptAt).IsRequired();
        builder.Property(x => x.LeaseUntil);
        builder.Property(x => x.WorkerId).HasMaxLength(64);
        builder.Property(x => x.LastErrorCode).HasMaxLength(40);
        builder.Property(x => x.TempFileRef).HasMaxLength(100);
        builder.Property(x => x.CreatedAt).IsRequired();
        builder.Property(x => x.UpdatedAt).IsRequired();

        builder.HasIndex(x => new { x.State, x.NextAttemptAt })
            .HasDatabaseName("IX_ScanJobs_State_Next");
    }
}