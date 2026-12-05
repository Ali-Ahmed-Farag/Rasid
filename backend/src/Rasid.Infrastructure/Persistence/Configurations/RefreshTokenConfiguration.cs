using Microsoft.EntityFrameworkCore;
using Microsoft.EntityFrameworkCore.Metadata.Builders;
using Rasid.Domain.Entities;

namespace Rasid.Infrastructure.Persistence.Configurations;

public sealed class RefreshTokenConfiguration : IEntityTypeConfiguration<RefreshToken>
{
    public void Configure(EntityTypeBuilder<RefreshToken> builder)
    {
        builder.ToTable("RefreshTokens");

        builder.HasKey(x => x.Id);
        builder.Property(x => x.Id).ValueGeneratedNever();

        builder.Ignore(x => x.IsRevoked);

        // SHA-256 hex = 64 حرف ثابت (char(64))، الرمز نفسه عمره ما بيتخزن.
        builder.Property(x => x.TokenHash)
            .HasMaxLength(64)
            .IsFixedLength()
            .IsUnicode(false)
            .IsRequired();
        builder.HasIndex(x => x.TokenHash).IsUnique();

        builder.HasIndex(x => new { x.UserId, x.SessionId });

        builder.Property(x => x.SessionId).IsRequired();
        builder.Property(x => x.CreatedAt).IsRequired();
        builder.Property(x => x.ExpiresAt).IsRequired();

        // الإبطال ذري: EF بيضيف "AND RevokedAt IS NULL" في الـ UPDATE، فلو طلبين
        // استخدموا نفس الرمز في نفس اللحظة، واحد بس بينجح (والتاني DbUpdateConcurrencyException).
        builder.Property(x => x.RevokedAt).IsConcurrencyToken();

        // DeviceId وReplacedById بدون FK عمدًا (الأجهزة بتيجي في G8).
        builder.HasOne<User>()
            .WithMany()
            .HasForeignKey(x => x.UserId)
            .OnDelete(DeleteBehavior.Cascade);
    }
}
