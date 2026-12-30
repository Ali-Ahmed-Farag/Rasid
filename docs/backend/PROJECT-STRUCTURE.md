# Rasid Backend — Project Structure (Post-G8)

> **Status:** G0 (Foundation), G1 (Auth & Identity), G2 (Scan Core + Bilingual AR/EN), G3 (Engine: AiGateway, claim/lease, completion, Worker, Sweeper, AI stub), G4 (Vision: image scans, temp files, scavenger), G5 (Privacy: PII scrub component, parity gate, Partial Redaction Guard), G6 (Reports: create report, admin review, internal routes, account deletion), G7 (Trends + Docker/README), and G8 (Admin users, audit logs, model quality, alerts, devices, push) completed and merged into `main`.
> **Stack:** ASP.NET Core 8 · EF Core 8 (SQL Server) · FluentValidation · Serilog · Swashbuckle · xUnit · Testcontainers.MsSql

---

## Root (`backend/`)

```text
backend/
├── .dockerignore
├── .editorconfig
├── .gitignore
├── .gitkeep
├── Directory.Build.props          # net8.0, LangVersion 12, Nullable, TreatWarningsAsErrors
├── Directory.Packages.props       # Central Package Management + Transitive Pinning
├── Dockerfile                     # multi-stage, non-root (context: backend/)
├── README.md
├── global.json
├── Rasid.sln
└── db/init/
    ├── 00-rcsi.sql
    └── 01-pipelines-login.sql
```

---

## Source Projects (`backend/src/`)

### 1. `Rasid.Domain` (Zero dependencies)

```text
src/Rasid.Domain/
├── Rasid.Domain.csproj
├── Common/
│   ├── BaseEntity.cs
│   └── InvalidStateTransitionException.cs
├── Entities/
│   ├── AuditLog.cs
│   ├── Alert.cs
│   ├── Device.cs
│   ├── ModelQualityReport.cs
│   ├── Evidence.cs
│   ├── RefreshToken.cs
│   ├── Report.cs
│   ├── ReviewDecision.cs
│   ├── Scan.cs
│   ├── ScanJob.cs
│   ├── ScanResult.cs
│   ├── ScanTrendFact.cs
│   ├── TrendDailyCategoryCount.cs
│   ├── TrendDailyDomainCount.cs
│   ├── TrendIngestionLedger.cs
│   └── User.cs
├── Enums/
│   ├── AgentStatus.cs
│   ├── Category.cs
│   ├── DevicePlatform.cs
│   ├── TestSetName.cs
│   ├── IngestionState.cs
│   ├── InputType.cs
│   ├── JobState.cs
│   ├── ReportStatus.cs
│   ├── ReviewAction.cs
│   ├── ScanStatus.cs
│   ├── SourceType.cs
│   ├── UserRole.cs
│   ├── UserStatus.cs
│   └── Verdict.cs
├── Rules/
│   └── ScanTransitions.cs
└── ValueObjects/
    ├── AgentStatuses.cs
    ├── ExtractedData.cs
    └── LocalizedText.cs
```

### 2. `Rasid.Application` (Depends on `Rasid.Domain` only)

```text
src/Rasid.Application/
├── Rasid.Application.csproj
├── DependencyInjection.cs
├── Common/
│   ├── ApiError.cs
│   ├── AuditActions.cs
│   ├── ErrorCodes.cs
│   ├── PageQuery.cs
│   ├── PagedResult.cs
│   ├── ScrubbedText.cs
│   └── Exceptions/
│       ├── AiCallException.cs
│       ├── AppException.cs
│       ├── ConflictException.cs
│       ├── ForbiddenException.cs
│       ├── NotFoundException.cs
│       ├── RateLimitedException.cs
│       ├── ScrubFailedException.cs
│       ├── UnauthorizedException.cs
│       └── ValidationFailedException.cs
├── DTOs/
│   ├── Admin/
│   │   ├── AuditLogFilter.cs
│   │   ├── AuditLogItem.cs
│   │   ├── ChangeRoleRequest.cs
│   │   ├── RoleChangedDto.cs
│   │   └── UserAdminSummaryDto.cs
│   ├── Alerts/
│   │   ├── AlertDetailDto.cs
│   │   ├── AlertSummaryDto.cs
│   │   └── CreateAlertRequest.cs
│   ├── Devices/
│   │   ├── DeviceCreatedDto.cs
│   │   └── RegisterDeviceRequest.cs
│   ├── Ai/
│   │   ├── AiAnalysisResult.cs
│   │   ├── AiErrorBody.cs
│   │   ├── AiHealthDto.cs
│   │   ├── AiJson.cs
│   │   ├── AiLinkRequest.cs
│   │   ├── AiTextRequest.cs
│   │   └── ValidatedAiResult.cs
│   ├── Auth/
│   │   ├── AuthResponse.cs
│   │   ├── LoginRequest.cs
│   │   ├── LogoutRequest.cs
│   │   ├── RefreshRequest.cs
│   │   ├── RegisterRequest.cs
│   │   ├── TokenResponse.cs
│   │   └── UserDto.cs
│   ├── Images/
│   │   ├── ImageFormat.cs
│   │   ├── ImageFormatExtensions.cs
│   │   ├── ImageInspectionResult.cs
│   │   └── ImageUpload.cs
│   ├── Internal/
│   │   ├── AcceptedReportDto.cs
│   │   └── ReportOutcomeRequest.cs
│   ├── Reports/
│   │   ├── AdminReportDetailDto.cs
│   │   ├── AdminReportSummaryDto.cs
│   │   ├── AnalysisSnapshotDto.cs
│   │   ├── CreateReportRequest.cs
│   │   ├── ReportCreatedDto.cs
│   │   ├── ReportSummaryDto.cs
│   │   └── ReviewReportRequest.cs
│   ├── Trends/
│   │   ├── CategoryCountDto.cs
│   │   ├── DayCountDto.cs
│   │   ├── DomainCountDto.cs
│   │   ├── TrendRange.cs
│   │   └── TrendsReportDto.cs
│   ├── Users/
│   │   ├── DeleteMyDataRequest.cs
│   │   └── DeleteMyDataResponse.cs
│   └── Scans/
│       ├── AgentsDto.cs
│       ├── CreateScanRequest.cs
│       ├── ExtractedDto.cs
│       ├── ScanAcceptedDto.cs
│       ├── ScanErrorDto.cs
│       ├── ScanResultDto.cs
│       ├── ScanSummaryDto.cs
│       └── SourceDto.cs
├── Interfaces/
│   ├── IAiGateway.cs
│   ├── IAiResultValidator.cs
│   ├── IAlertPushService.cs
│   ├── IAlertService.cs
│   ├── IAuditLogQueryService.cs
│   ├── IDeviceService.cs
│   ├── IModelQualityService.cs
│   ├── IPushSender.cs
│   ├── IUserAdminService.cs
│   ├── IScanCanceller.cs
│   ├── IScanCompletionService.cs
│   ├── IScanJobClaimer.cs
│   ├── IScanProcessor.cs
│   ├── IAppDbContext.cs
│   ├── IAuditLogger.cs
│   ├── IAuthService.cs
│   ├── IClock.cs
│   ├── IDedupKeyService.cs
│   ├── IDomainExtractor.cs
│   ├── ITrendStatsService.cs
│   ├── ICurrentUser.cs
│   ├── IPasswordService.cs
│   ├── IScanService.cs
│   ├── IReportService.cs
│   ├── IReportReviewService.cs
│   ├── IInternalReportsService.cs
│   ├── IUserDataDeletionService.cs
│   ├── IImageInspector.cs
│   ├── IPiiPatternsProvider.cs
│   ├── IScrubber.cs
│   ├── ITempFileStore.cs
│   └── ITokenService.cs
├── Localization/
│   ├── MessageKeys.cs
│   └── Messages.cs
├── Options/
│   ├── AiOptions.cs
│   ├── ImageOptions.cs
│   ├── PiiOptions.cs
│   ├── JwtOptions.cs
│   ├── ScanOptions.cs
│   ├── InternalAuthOptions.cs
│   ├── SeedOptions.cs
│   └── TrendOptions.cs
├── Resources/
│   ├── Messages.resx              # Arabic (default / neutral)
│   └── Messages.en.resx           # English
├── Schemas/
│   └── model-quality-report.schema.json
├── Security/
│   ├── Permissions.cs
│   └── TokenClaims.cs
├── Services/
│   ├── AiResultValidator.cs
│   ├── AlertPushService.cs
│   ├── AlertService.cs
│   ├── AuditLogQueryService.cs
│   ├── DeviceService.cs
│   ├── ModelQualityService.cs
│   ├── UserAdminService.cs
│   ├── ScanProcessor.cs
│   ├── AuditLogger.cs
│   ├── ReportSnapshot.cs
│   ├── ReportService.cs
│   ├── ReportReviewService.cs
│   ├── InternalReportsService.cs
│   ├── UserDataDeletionService.cs
│   ├── AuthService.cs
│   ├── TrendStatsService.cs
│   ├── PasswordPolicy.cs
│   └── ScanService.cs
└── Validators/
    ├── CreateScanRequestValidator.cs
    ├── AuditLogFilterValidator.cs
    ├── ChangeRoleRequestValidator.cs
    ├── CreateAlertRequestValidator.cs
    ├── ModelQualitySchema.cs
    ├── RegisterDeviceRequestValidator.cs
│   ├── TrendRangeValidator.cs
│   ├── CreateReportRequestValidator.cs
│   ├── DeleteMyDataRequestValidator.cs
│   ├── ReportOutcomeRequestValidator.cs
│   ├── ReviewReportRequestValidator.cs
    ├── LoginRequestValidator.cs
    ├── LogoutRequestValidator.cs
    ├── PageQueryValidator.cs
    ├── RefreshRequestValidator.cs
    ├── RegisterRequestValidator.cs
    ├── RuleBuilderExtensions.cs
    └── ValidationExtensions.cs
```

### 3. `Rasid.Infrastructure`

```text
src/Rasid.Infrastructure/
├── Rasid.Infrastructure.csproj
├── DependencyInjection.cs
├── Ai/
│   └── AiGateway.cs
├── Data/
│   └── public_suffix_list.dat
├── Images/
│   ├── ImageInspector.cs
│   └── TempFileStore.cs
├── Push/
│   └── FcmPushSender.cs
├── Pii/
│   ├── PiiPatternDefinition.cs
│   ├── PiiPatternsProvider.cs
│   ├── PiiRegexDialect.cs
│   ├── Scrubber.cs
│   └── TextNormalizer.cs
├── Persistence/
│   ├── ScanCanceller.cs
│   ├── ScanCompletionService.cs
│   ├── ScanJobClaimer.cs
│   ├── AppDbContext.cs
│   ├── AppDbContextFactory.cs
│   ├── DbSeeder.cs
│   ├── Configurations/
│   │   ├── AuditLogConfiguration.cs
│   │   ├── AlertConfiguration.cs
│   │   ├── DeviceConfiguration.cs
│   │   ├── ModelQualityReportConfiguration.cs
│   │   ├── EvidenceConfiguration.cs
│   │   ├── RefreshTokenConfiguration.cs
│   │   ├── ReportConfiguration.cs
│   │   ├── ReviewDecisionConfiguration.cs
│   │   ├── ScanConfiguration.cs
│   │   ├── ScanJobConfiguration.cs
│   │   ├── ScanResultConfiguration.cs
│   │   ├── ScanTrendFactConfiguration.cs
│   │   ├── TrendDailyCategoryCountConfiguration.cs
│   │   ├── TrendDailyDomainCountConfiguration.cs
│   │   ├── TrendIngestionLedgerConfiguration.cs
│   │   └── UserConfiguration.cs
│   ├── Converters/
│   │   └── ScanJsonConverters.cs
│   └── Migrations/
│       ├── 20261201225431_Initial.cs
│       ├── 20261201225431_Initial.Designer.cs
│       ├── 20261205133803_RefreshTokenRevokedAtConcurrencyToken.cs
│       ├── 20261205133803_RefreshTokenRevokedAtConcurrencyToken.Designer.cs
│       ├── 20261210225854_AddScanCoreTables.cs
│       ├── 20261210225854_AddScanCoreTables.Designer.cs
│       ├── 20261222225510_AddReportTables.cs
│       ├── 20261222225510_AddReportTables.Designer.cs
│       ├── 20261225204205_AddTrendTables.cs
│       ├── 20261225204205_AddTrendTables.Designer.cs
│       ├── 20261227160649_AddModelQualityReports.cs
│       ├── 20261227160649_AddModelQualityReports.Designer.cs
│       ├── 20261227163226_AddAlerts.cs
│       ├── 20261227163226_AddAlerts.Designer.cs
│       ├── 20261227171157_AddDevices.cs
│       ├── 20261227171157_AddDevices.Designer.cs
│       ├── 20261227210744_MarkPushSentAsConcurrencyToken.cs
│       ├── 20261227210744_MarkPushSentAsConcurrencyToken.Designer.cs
│       └── AppDbContextModelSnapshot.cs
└── Services/
    ├── DedupKeyService.cs
    ├── DomainExtractor.cs
    ├── JwtTokenService.cs
    ├── PasswordService.cs
    └── SystemClock.cs
```

### 4. `Rasid.Api`

```text
src/Rasid.Api/
├── Rasid.Api.csproj
├── Program.cs
├── Properties/
│   └── launchSettings.json
├── Controllers/
│   ├── AuthController.cs
│   ├── AdminAlertsController.cs
│   ├── AdminAuditLogsController.cs
│   ├── AdminModelQualityController.cs
│   ├── AdminUsersController.cs
│   ├── AlertsController.cs
│   ├── DevicesController.cs
│   ├── AdminReportsController.cs
│   ├── AdminStatsController.cs
│   ├── InternalReportsController.cs
│   ├── ReportsController.cs
│   ├── ScansController.cs
│   └── UsersController.cs
├── Extensions/
│   ├── AuthorizationExtensions.cs
│   ├── JwtExtensions.cs
│   ├── LocalizationExtensions.cs
│   ├── LoggingExtensions.cs
│   ├── RasidServiceCollectionExtensions.cs
│   ├── SwaggerExtensions.cs
│   ├── PiiStartupExtensions.cs
│   ├── TrendStartupExtensions.cs
│   └── WebApplicationExtensions.cs
├── Health/
│   └── DatabaseReadyHealthCheck.cs
├── HostedServices/
│   ├── AiHealthProbe.cs
│   ├── AlertPublisher.cs
│   ├── JobScavenger.cs
│   ├── ScanSweeper.cs
│   └── ScanWorker.cs
├── Logging/
│   └── AllowlistLogEventSink.cs
├── Middleware/
│   ├── ApiErrorResponse.cs
│   ├── ContentLanguageMiddleware.cs
│   ├── ErrorHttpMapping.cs
│   ├── ExceptionHandlingMiddleware.cs
│   ├── RequestBodyLimitMiddleware.cs
│   ├── RequestLoggingMiddleware.cs
│   └── SecurityHeadersMiddleware.cs
├── Security/
│   ├── DbUserTokenValidation.cs
│   ├── ServiceKeyAuthHandler.cs
│   └── ServiceKeyFailureThrottle.cs
├── Services/
│   └── CurrentUser.cs
├── Uploads/
│   ├── ImageUploadForm.cs
│   └── RequestBodyLimits.cs
└── Swagger/
    ├── AcceptLanguageOperationFilter.cs
    ├── AuthExamplesSchemaFilter.cs
    ├── BearerSecurityOperationFilter.cs
    ├── ServiceKeySecurityFilters.cs
    └── ImageUploadOperationFilter.cs
```

---

## Tools (`backend/tools/`, outside `Rasid.sln`)

```text
tools/
├── Rasid.AiStub/    # fake rasid-ai on :8000 (text/link/image keywords -> verdicts), `dotnet run`
└── smoke.ps1        # register -> scan -> poll for the five states (-Reports, -Trends, -Admin)
```

---

## Test Projects (`backend/tests/`)

```text
tests/
|-- Rasid.Api.IntegrationTests/
|   |-- ApiSurfaceTests.cs
|   |-- AuthApiTests.cs
|   |-- AuthLocalizationApiTests.cs
|   |-- AuthServiceTests.cs
|   |-- CancelDeleteRaceTests.cs
|   |-- CompletionTransactionTests.cs
|   |-- DbInitScriptTests.cs
|   |-- TrendCompletionTests.cs
|   |-- TrendPersistenceTests.cs
|   |-- TrendStatsApiTests.cs
|   |-- TestSupport/TestTrendKeys.cs
|   |-- ExceptionHandlingMiddlewareTests.cs
|   |-- Fixtures/SqlServerCollection.cs
|   |-- Fixtures/SqlServerFixture.cs
|   |-- HostTests.cs
|   |-- ImagePipelineTests.cs
|   |-- ImageScanServiceTests.cs
|   |-- ImageUploadTests.cs
|   |-- JobScavengerTests.cs
|   |-- LocalizationMiddlewareTests.cs
|   |-- PersistenceTests.cs
|   |-- Rasid.Api.IntegrationTests.csproj
|   |-- RequestLoggingTests.cs
|   |-- ScanCancelRaceTests.cs
|   |-- ScanClaimConcurrencyTests.cs
|   |-- ScanPersistenceTests.cs
|   |-- ScanPipelineTests.cs
|   |-- ScanRecoveryTests.cs
|   |-- ScansApiTests.cs
|   |-- ScanServiceTests.cs
|   |-- PiiWiringTests.cs
|   |-- ReportPersistenceTests.cs
|   |-- ReportLoggingTests.cs
|   |-- ReportsApiTests.cs
|   |-- ReportServiceTests.cs
|   |-- ReportReviewServiceTests.cs
|   |-- AdminReportsApiTests.cs
|   |-- AdminAuditLogsApiTests.cs
|   |-- AdminUsersApiTests.cs
|   |-- AlertPushTests.cs
|   |-- AlertsApiTests.cs
|   |-- DeviceDeletionConcurrencyTests.cs
|   |-- DevicesApiTests.cs
|   |-- HugePageApiTests.cs
|   |-- ModelQualityApiTests.cs
|   |-- UserAdminConcurrencyTests.cs
|   |-- UtcDateTimeTests.cs
|   |-- InternalReportsServiceTests.cs
|   |-- InternalReportsApiTests.cs
|   |-- ServiceKeyFailureThrottleTests.cs
|   |-- UserDataDeletionServiceTests.cs
|   |-- UsersApiTests.cs
|   |-- SeedTests.cs
|   |-- TestHostConfigurationTests.cs
|   |-- TestSupport/AuthApiFactory.cs
|   |-- TestSupport/AuthHarness.cs
|   |-- TestSupport/ClaimerHarness.cs
|   |-- TestSupport/CompletionHarness.cs
|   |-- TestSupport/FakeClock.cs
|   |-- TestSupport/InMemoryLogSink.cs
|   |-- TestSupport/PipelineHarness.cs
|   |-- TestSupport/RasidFactory.cs
|   |-- TestSupport/TestControllers.cs
|   |-- TestSupport/TestCurrentUser.cs
|   |-- TestSupport/TestFiles.cs
|   |-- TestSupport/TestHostDefaults.cs
|   |-- xunit.runner.json
|-- Rasid.Application.Tests/
|   |-- AiResultValidatorTests.cs
|   |-- ModelQualitySchemaTests.cs
|   |-- PageQueryTests.cs
|   |-- AuditActionsTests.cs
|   |-- CreateScanRequestValidatorTests.cs
|   |-- LocalizedMessagesTests.cs
|   |-- LoginRefreshLogoutValidatorsTests.cs
|   |-- MessagesTests.cs
|   |-- PageQueryValidatorTests.cs
|   |-- ReportSnapshotTests.cs
|   |-- ScrubbedTextTests.cs
|   |-- ReportValidatorsTests.cs
|   |-- PasswordPolicyTests.cs
|   |-- PermissionsMatrixTests.cs
|   |-- Rasid.Application.Tests.csproj
|   |-- RegisterRequestValidatorTests.cs
|   |-- ScanProcessorRetryTests.cs
|   |-- SmokeTests.cs
|   |-- ValidationExtensionsTests.cs
|-- Rasid.Architecture.Tests/
|   |-- Assemblies.cs
|   |-- DependencyRulesTests.cs
|   |-- Rasid.Architecture.Tests.csproj
|   |-- PiiRulesTests.cs
|   |-- SecretHandlingRulesTests.cs
|-- Rasid.Contract.Tests/
|   |-- PiiParityTests.cs
|   |-- Rasid.Contract.Tests.csproj
|   |-- SmokeTests.cs
|-- Rasid.Domain.Tests/
|   |-- AgentStatusesTests.cs
|   |-- BaseEntityTests.cs
|   |-- EvidenceTests.cs
|   |-- ExtractedDataTests.cs
|   |-- IdentityEntitiesTests.cs
|   |-- LocalizedTextTests.cs
|   |-- Rasid.Domain.Tests.csproj
|   |-- ReportEntityTests.cs
|   |-- TrendEntityTests.cs
|   |-- ScanEntityTests.cs
|   |-- ScanJobEntityTests.cs
|   |-- ScanResultTests.cs
|   |-- ScanTransitionsTests.cs
|-- Rasid.Infrastructure.Tests/
|   |-- AiGatewayImageTests.cs
|   |-- DedupKeyTests.cs
|   |-- FcmInvalidTokensTests.cs
|   |-- DomainExtractorTests.cs
|   |-- AiGatewayTests.cs
|   |-- Images/CountingStream.cs
|   |-- Images/ImageBytes.cs
|   |-- Images/ImageInspectorTests.cs
|   |-- Images/TempFileStoreTests.cs
|   |-- Pii/PartialRedactionGuardTests.cs
|   |-- Pii/PiiContractFiles.cs
|   |-- Pii/PiiPatternsProviderTests.cs
|   |-- Pii/ScrubberTests.cs
|   |-- Pii/TextNormalizerTests.cs
|   |-- JwtTokenServiceTests.cs
|   |-- PasswordServiceTests.cs
|   |-- Rasid.Infrastructure.Tests.csproj
|   |-- TestSupport/FakeClock.cs
```

---

## Completed Milestones Summary

| Group  | Scope            | Key Deliverables                                                                                                                                                                                                                                                       |
| ------ | ---------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **G0** | Foundation       | Clean Architecture solution, unified `ApiError`, `ExceptionHandlingMiddleware`, Serilog allowlist sink, Swagger (`v1` + `internal`), health checks, Architecture tests.                                                                                                |
| **G1** | Auth & Identity  | `Users`, `RefreshTokens`, `AuditLogs`, JWT HS256 + refresh rotation & reuse detection, `Permissions` matrix, DB role/status validation (`BD-73`), `AuthController`.                                                                                                    |
| **G2** | Scan Core + i18n | `Accept-Language` (`ar`/`en`) + `.resx` resources, `LocalizedText` (CHG-10 tolerant JSON), `Scans`/`ScanResults`/`Evidence`/`ScanJobs` + migration `AddScanCoreTables`, `ScanService`, `ScansController` (5 endpoints).                                                |
| **G3** | Engine           | `AiGateway`, strict `AiResultValidator` (CHG-10), `ScanJobClaimer` (atomic claim/lease/retry/sweep), `ScanCompletionService` (no Ledger yet, D4), `ScanProcessor`, `ScanWorker`/`ScanSweeper`/`AiHealthProbe` (`Workers:Enabled`), `tools/Rasid.AiStub` + `smoke.ps1`. |
| **G4** | Vision           | Header-only `ImageInspector` (D8), `TempFileStore`, `AnalyzeImageAsync`, image scans (`POST /api/scans/image`), 64 KiB / 11 MiB body limits, `JobScavenger`, image support in AiStub + `smoke.ps1`.                                                                    |
| **G5** | Privacy          | `PiiOptions`, `IScrubber` (`ScrubResult`), `IPiiPatternsProvider`, `Infrastructure/Pii` (`TextNormalizer` + offset map, `PiiPatternsProvider` strict load, `PiiRegexDialect`, `Scrubber` with BD-90 merge, fail-closed), `PiiStartupExtensions` (Production fail-fast, `patternsVersion` log), `PiiParityTests` + .NET/Python parity step in `backend-ci.yml`, `PiiRulesTests`. Partial Redaction Guard (P6, patterns 1.1.0). |
| **G6** | Reports | `Report` + `ReviewDecision`, `ReportStatus`/`IngestionState`/`ReviewAction`, EF configurations, migration `AddReportTables`, domain and persistence tests. Report/internal/user DTOs, service interfaces, validators, allow-list `ReportSnapshot`. `ReportService` + `ReportsController` (`POST /api/reports`, `GET /api/reports/mine`). `ReportReviewService` + `AdminReportsController` (`/api/admin/reports`, Reviewer only, `report.review` audit). `InternalReportsService` + `InternalReportsController` (`/internal/reports/*`), `ServiceKeyAuthHandler` + throttled `service.key_failed` audit, internal Swagger document. `UserDataDeletionService` + `UsersController` (`DELETE /api/users/me/data`, one transaction, last admin `409`). `smoke.ps1 -Reports` covers the full report path. |
| **G7** | Trends + Docker | Trend ledger, facts and daily aggregate tables (`AddTrendTables`), `DedupKeyService`, `DomainExtractor`, fact written in the completion transaction, `AdminStatsController` (`GET /api/admin/stats/trends`, Reviewer only), `db/init` scripts and the restricted `rasid_pipelines` login, last-admin race fix, `Dockerfile`, `docker-build` CI job, `README.md`, `smoke.ps1 -Trends`. |
| **G8** | Admin, quality, alerts | Admin users and role change, `GET /api/admin/audit-logs`, model quality publish/read (`JsonSchema.Net`), public and Reviewer alerts, `POST /api/devices`, `AlertPublisher` + `FcmPushSender` (real FCM delivery not tested), UTC dates with `Z`, `smoke.ps1 -Admin`. |
