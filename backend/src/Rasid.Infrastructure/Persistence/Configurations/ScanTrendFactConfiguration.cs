using Microsoft.EntityFrameworkCore;
using Microsoft.EntityFrameworkCore.Metadata.Builders;
using Rasid.Domain.Entities;

namespace Rasid.Infrastructure.Persistence.Configurations;

public sealed class ScanTrendFactConfiguration : IEntityTypeConfiguration<ScanTrendFact>
{
    public void Configure(EntityTypeBuilder<ScanTrendFact> builder)
    {
        builder.ToTable("ScanTrendFacts");

        builder.HasKey(x => x.Id);

        builder.Property(x => x.Day).IsRequired();
        builder.Property(x => x.Category).HasConversion<string>().HasMaxLength(20);
        builder.Property(x => x.Verdict).HasConversion<string>().HasMaxLength(20).IsRequired();
        builder.Property(x => x.Domain).HasMaxLength(ScanTrendFact.MaxDomainLength).IsUnicode(false);

        builder.HasIndex(x => x.Day)
            .HasDatabaseName("IX_ScanTrendFacts_Day")
            .IncludeProperties(x => new { x.Category, x.Verdict, x.Domain });
    }
}
