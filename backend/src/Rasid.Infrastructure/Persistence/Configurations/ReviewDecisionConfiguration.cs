using Microsoft.EntityFrameworkCore;
using Microsoft.EntityFrameworkCore.Metadata.Builders;
using Rasid.Domain.Entities;

namespace Rasid.Infrastructure.Persistence.Configurations;

public sealed class ReviewDecisionConfiguration : IEntityTypeConfiguration<ReviewDecision>
{
    public void Configure(EntityTypeBuilder<ReviewDecision> builder)
    {
        builder.ToTable("ReviewDecisions", table =>
        {
            table.HasCheckConstraint("CK_ReviewDecisions_Decision", "[Decision] IN (N'Accept', N'Reject')");
        });

        builder.HasKey(x => x.Id);
        builder.Property(x => x.Id).ValueGeneratedNever();

        builder.Property(x => x.ReviewerId).IsRequired();
        builder.Property(x => x.Decision).HasConversion<string>().HasMaxLength(10).IsRequired();
        builder.Property(x => x.DecidedAt).IsRequired();

        builder.HasOne<Report>()
            .WithMany()
            .HasForeignKey(x => x.ReportId)
            .OnDelete(DeleteBehavior.Cascade);
    }
}
