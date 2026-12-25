using Microsoft.EntityFrameworkCore;
using Microsoft.EntityFrameworkCore.Metadata.Builders;
using Rasid.Domain.Entities;

namespace Rasid.Infrastructure.Persistence.Configurations;

public sealed class TrendIngestionLedgerConfiguration : IEntityTypeConfiguration<TrendIngestionLedger>
{
    public void Configure(EntityTypeBuilder<TrendIngestionLedger> builder)
    {
        builder.ToTable("TrendIngestionLedger");

        builder.HasKey(x => x.Id);

        builder.Property(x => x.KeyVersion).HasMaxLength(TrendIngestionLedger.MaxKeyVersionLength).IsRequired();
        builder.Property(x => x.DedupKey)
            .HasMaxLength(TrendIngestionLedger.DedupKeyLength)
            .IsUnicode(false)
            .IsFixedLength()
            .IsRequired();
        builder.Property(x => x.CommittedAt).HasDefaultValueSql("SYSUTCDATETIME()");

        builder.HasIndex(x => new { x.KeyVersion, x.DedupKey })
            .HasDatabaseName("UQ_TrendLedger")
            .IsUnique();
    }
}
