using Microsoft.EntityFrameworkCore;
using Microsoft.EntityFrameworkCore.Metadata.Builders;
using Rasid.Domain.Entities;

namespace Rasid.Infrastructure.Persistence.Configurations;

public sealed class ScanConfiguration : IEntityTypeConfiguration<Scan>
{
    public void Configure(EntityTypeBuilder<Scan> builder)
    {
        builder.ToTable("Scans", table =>
        {
            table.HasCheckConstraint("CK_Scans_InputType", "[InputType] IN (N'Text', N'Link', N'Image')");
            table.HasCheckConstraint("CK_Scans_Status", "[Status] IN (N'Pending', N'Processing', N'Completed', N'Failed', N'Cancelled')");
        });

        builder.HasKey(x => x.Id);
        builder.Property(x => x.Id).ValueGeneratedNever();

        builder.Ignore(x => x.IsFinished);

        builder.Property(x => x.UserId).IsRequired();
        builder.Property(x => x.InputType).HasConversion<string>().HasMaxLength(10).IsRequired();
        builder.Property(x => x.Status).HasConversion<string>().HasMaxLength(20).IsRequired();
        builder.Property(x => x.Content);
        builder.Property(x => x.TempFileRef).HasMaxLength(100);
        builder.Property(x => x.DeadlineAt).IsRequired();
        builder.Property(x => x.ErrorCode).HasMaxLength(40);
        builder.Property(x => x.CreatedAt).IsRequired();
        builder.Property(x => x.CompletedAt);

        builder.HasIndex(x => new { x.UserId, x.CreatedAt })
            .HasDatabaseName("IX_Scans_User_CreatedAt")
            .IsDescending(false, true);

        builder.HasIndex(x => new { x.Status, x.DeadlineAt })
            .HasDatabaseName("IX_Scans_Status_Deadline");

        builder.HasOne<User>()
            .WithMany()
            .HasForeignKey(x => x.UserId)
            .OnDelete(DeleteBehavior.Cascade);

        builder.HasOne(x => x.Result)
            .WithOne()
            .HasForeignKey<ScanResult>(x => x.ScanId)
            .OnDelete(DeleteBehavior.Cascade);

        builder.HasMany(x => x.Evidence)
            .WithOne()
            .HasForeignKey(x => x.ScanId)
            .OnDelete(DeleteBehavior.Cascade);

        builder.HasOne(x => x.Job)
            .WithOne()
            .HasForeignKey<ScanJob>(x => x.ScanId)
            .OnDelete(DeleteBehavior.Cascade);
    }
}