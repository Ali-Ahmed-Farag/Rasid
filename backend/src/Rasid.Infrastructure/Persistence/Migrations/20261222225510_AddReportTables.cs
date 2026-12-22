using System;
using Microsoft.EntityFrameworkCore.Migrations;

#nullable disable

namespace Rasid.Infrastructure.Persistence.Migrations
{
    /// <inheritdoc />
    public partial class AddReportTables : Migration
    {
        /// <inheritdoc />
        protected override void Up(MigrationBuilder migrationBuilder)
        {
            migrationBuilder.CreateTable(
                name: "Reports",
                columns: table => new
                {
                    Id = table.Column<Guid>(type: "uniqueidentifier", nullable: false),
                    UserId = table.Column<Guid>(type: "uniqueidentifier", nullable: true),
                    ScanId = table.Column<Guid>(type: "uniqueidentifier", nullable: true),
                    Status = table.Column<string>(type: "nvarchar(20)", maxLength: 20, nullable: false),
                    CleanedText = table.Column<string>(type: "nvarchar(max)", nullable: true),
                    Category = table.Column<string>(type: "nvarchar(20)", maxLength: 20, nullable: true),
                    AnalysisSnapshotJson = table.Column<string>(type: "nvarchar(max)", nullable: true),
                    ConsentGiven = table.Column<bool>(type: "bit", nullable: false),
                    IngestionState = table.Column<string>(type: "nvarchar(20)", maxLength: 20, nullable: false),
                    DatasetVersion = table.Column<string>(type: "nvarchar(64)", maxLength: 64, nullable: true),
                    ReviewNote = table.Column<string>(type: "nvarchar(500)", maxLength: 500, nullable: true),
                    CreatedAt = table.Column<DateTime>(type: "datetime2", nullable: false),
                    ReviewedAt = table.Column<DateTime>(type: "datetime2", nullable: true),
                    ReviewedBy = table.Column<Guid>(type: "uniqueidentifier", nullable: true),
                    RowVersion = table.Column<byte[]>(type: "rowversion", rowVersion: true, nullable: false)
                },
                constraints: table =>
                {
                    table.PrimaryKey("PK_Reports", x => x.Id);
                    table.CheckConstraint("CK_Reports_Category", "[Category] IS NULL OR [Category] IN (N'Scam', N'Misinformation', N'Normal')");
                    table.CheckConstraint("CK_Reports_ConsentGiven", "[ConsentGiven] = 1");
                    table.CheckConstraint("CK_Reports_IngestionState", "[IngestionState] IN (N'None', N'Pending', N'Ingested')");
                    table.CheckConstraint("CK_Reports_Status", "[Status] IN (N'PendingReview', N'Accepted', N'Rejected')");
                    table.ForeignKey(
                        name: "FK_Reports_Scans_ScanId",
                        column: x => x.ScanId,
                        principalTable: "Scans",
                        principalColumn: "Id",
                        onDelete: ReferentialAction.SetNull);
                    table.ForeignKey(
                        name: "FK_Reports_Users_UserId",
                        column: x => x.UserId,
                        principalTable: "Users",
                        principalColumn: "Id",
                        onDelete: ReferentialAction.Restrict);
                });

            migrationBuilder.CreateTable(
                name: "ReviewDecisions",
                columns: table => new
                {
                    Id = table.Column<Guid>(type: "uniqueidentifier", nullable: false),
                    ReportId = table.Column<Guid>(type: "uniqueidentifier", nullable: false),
                    ReviewerId = table.Column<Guid>(type: "uniqueidentifier", nullable: false),
                    Decision = table.Column<string>(type: "nvarchar(10)", maxLength: 10, nullable: false),
                    DecidedAt = table.Column<DateTime>(type: "datetime2", nullable: false)
                },
                constraints: table =>
                {
                    table.PrimaryKey("PK_ReviewDecisions", x => x.Id);
                    table.CheckConstraint("CK_ReviewDecisions_Decision", "[Decision] IN (N'Accept', N'Reject')");
                    table.ForeignKey(
                        name: "FK_ReviewDecisions_Reports_ReportId",
                        column: x => x.ReportId,
                        principalTable: "Reports",
                        principalColumn: "Id",
                        onDelete: ReferentialAction.Cascade);
                });

            migrationBuilder.CreateIndex(
                name: "IX_Reports_ScanId",
                table: "Reports",
                column: "ScanId");

            migrationBuilder.CreateIndex(
                name: "IX_Reports_Status_Ingestion",
                table: "Reports",
                columns: new[] { "Status", "IngestionState", "ReviewedAt" });

            migrationBuilder.CreateIndex(
                name: "UX_Reports_User_Scan",
                table: "Reports",
                columns: new[] { "UserId", "ScanId" },
                unique: true,
                filter: "[UserId] IS NOT NULL AND [ScanId] IS NOT NULL");

            migrationBuilder.CreateIndex(
                name: "IX_ReviewDecisions_ReportId",
                table: "ReviewDecisions",
                column: "ReportId");
        }

        /// <inheritdoc />
        protected override void Down(MigrationBuilder migrationBuilder)
        {
            migrationBuilder.DropTable(
                name: "ReviewDecisions");

            migrationBuilder.DropTable(
                name: "Reports");
        }
    }
}
