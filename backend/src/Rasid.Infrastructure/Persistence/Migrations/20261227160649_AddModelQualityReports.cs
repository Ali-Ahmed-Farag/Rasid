using System;
using Microsoft.EntityFrameworkCore.Migrations;

#nullable disable

namespace Rasid.Infrastructure.Persistence.Migrations
{
    /// <inheritdoc />
    public partial class AddModelQualityReports : Migration
    {
        /// <inheritdoc />
        protected override void Up(MigrationBuilder migrationBuilder)
        {
            migrationBuilder.CreateTable(
                name: "ModelQualityReports",
                columns: table => new
                {
                    Id = table.Column<Guid>(type: "uniqueidentifier", nullable: false),
                    ModelVersion = table.Column<string>(type: "nvarchar(100)", maxLength: 100, nullable: false),
                    TestSetVersion = table.Column<string>(type: "nvarchar(100)", maxLength: 100, nullable: false),
                    TestSetName = table.Column<string>(type: "nvarchar(10)", maxLength: 10, nullable: false),
                    SchemaVersion = table.Column<int>(type: "int", nullable: false),
                    ReportJson = table.Column<string>(type: "nvarchar(max)", nullable: false),
                    EvaluatedAt = table.Column<DateTime>(type: "datetime2", nullable: false),
                    PublishedAt = table.Column<DateTime>(type: "datetime2", nullable: false),
                    PublishedBy = table.Column<Guid>(type: "uniqueidentifier", nullable: false)
                },
                constraints: table =>
                {
                    table.PrimaryKey("PK_ModelQualityReports", x => x.Id);
                    table.CheckConstraint("CK_ModelQualityReports_TestSetName", "[TestSetName] IN (N'Open', N'Egy')");
                });

            migrationBuilder.CreateIndex(
                name: "IX_ModelQualityReports_ModelVersion_TestSetVersion",
                table: "ModelQualityReports",
                columns: new[] { "ModelVersion", "TestSetVersion" },
                unique: true);

            migrationBuilder.CreateIndex(
                name: "IX_ModelQualityReports_TestSetName_EvaluatedAt",
                table: "ModelQualityReports",
                columns: new[] { "TestSetName", "EvaluatedAt" },
                descending: new[] { false, true });
        }

        /// <inheritdoc />
        protected override void Down(MigrationBuilder migrationBuilder)
        {
            migrationBuilder.DropTable(
                name: "ModelQualityReports");
        }
    }
}
