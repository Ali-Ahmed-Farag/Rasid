# Rasid Backend — Project Structure (Post-G3)

> **Status:** G0 (Foundation), G1 (Auth & Identity), G2 (Scan Core + Bilingual AR/EN), and G3 (Engine: AiGateway, claim/lease, completion, Worker, Sweeper, AI stub) completed and merged into `main`.
> **Stack:** ASP.NET Core 8 · EF Core 8 (SQL Server) · FluentValidation · Serilog · Swashbuckle · xUnit · Testcontainers.MsSql

---

## Root (`backend/`)

```text
backend/
├── .editorconfig
├── .gitignore
├── .gitkeep
├── Directory.Build.props          # net8.0, LangVersion 12, Nullable, TreatWarningsAsErrors
├── Directory.Packages.props       # Central Package Management + Transitive Pinning
├── global.json
└── Rasid.sln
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
│   ├── Evidence.cs
│   ├── RefreshToken.cs
│   ├── Scan.cs
│   ├── ScanJob.cs
│   ├── ScanResult.cs
│   └── User.cs
├── Enums/
│   ├── AgentStatus.cs
│   ├── Category.cs
│   ├── InputType.cs
│   ├── JobState.cs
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
│   ├── IScanCanceller.cs
│   ├── IScanCompletionService.cs
│   ├── IScanJobClaimer.cs
│   ├── IScanProcessor.cs
│   ├── IAppDbContext.cs
│   ├── IAuditLogger.cs
│   ├── IAuthService.cs
│   ├── IClock.cs
│   ├── ICurrentUser.cs
│   ├── IPasswordService.cs
│   ├── IScanService.cs
│   └── ITokenService.cs
├── Localization/
│   ├── MessageKeys.cs
│   └── Messages.cs
├── Options/
│   ├── AiOptions.cs
│   ├── JwtOptions.cs
│   ├── ScanOptions.cs
│   └── SeedOptions.cs
├── Resources/
│   ├── Messages.resx              # Arabic (default / neutral)
│   └── Messages.en.resx           # English
├── Security/
│   ├── Permissions.cs
│   └── TokenClaims.cs
├── Services/
│   ├── AiResultValidator.cs
│   ├── ScanProcessor.cs
│   ├── AuditLogger.cs
│   ├── AuthService.cs
│   ├── PasswordPolicy.cs
│   └── ScanService.cs
└── Validators/
    ├── CreateScanRequestValidator.cs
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
├── Persistence/
│   ├── ScanCanceller.cs
│   ├── ScanCompletionService.cs
│   ├── ScanJobClaimer.cs
│   ├── AppDbContext.cs
│   ├── AppDbContextFactory.cs
│   ├── DbSeeder.cs
│   ├── Configurations/
│   │   ├── AuditLogConfiguration.cs
│   │   ├── EvidenceConfiguration.cs
│   │   ├── RefreshTokenConfiguration.cs
│   │   ├── ScanConfiguration.cs
│   │   ├── ScanJobConfiguration.cs
│   │   ├── ScanResultConfiguration.cs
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
│       └── AppDbContextModelSnapshot.cs
└── Services/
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
│   └── ScansController.cs
├── Extensions/
│   ├── AuthorizationExtensions.cs
│   ├── JwtExtensions.cs
│   ├── LocalizationExtensions.cs
│   ├── LoggingExtensions.cs
│   ├── RasidServiceCollectionExtensions.cs
│   ├── SwaggerExtensions.cs
│   └── WebApplicationExtensions.cs
├── Health/
│   └── DatabaseReadyHealthCheck.cs
├── HostedServices/
│   ├── AiHealthProbe.cs
│   ├── ScanSweeper.cs
│   └── ScanWorker.cs
├── Logging/
│   └── AllowlistLogEventSink.cs
├── Middleware/
│   ├── ApiErrorResponse.cs
│   ├── ContentLanguageMiddleware.cs
│   ├── ErrorHttpMapping.cs
│   ├── ExceptionHandlingMiddleware.cs
│   ├── RequestLoggingMiddleware.cs
│   └── SecurityHeadersMiddleware.cs
├── Security/
│   └── DbUserTokenValidation.cs
├── Services/
│   └── CurrentUser.cs
└── Swagger/
    ├── AcceptLanguageOperationFilter.cs
    ├── AuthExamplesSchemaFilter.cs
    └── BearerSecurityOperationFilter.cs
```

---

## Tools (`backend/tools/`, outside `Rasid.sln`)

```text
tools/
├── Rasid.AiStub/    # fake rasid-ai on :8000 (keywords -> verdicts), `dotnet run`
└── smoke.ps1        # register -> scan -> poll for the five states
```

---

## Test Projects (`backend/tests/`)

```text
tests/
├── Rasid.Domain.Tests/
│   ├── Rasid.Domain.Tests.csproj
│   ├── AgentStatusesTests.cs
│   ├── BaseEntityTests.cs
│   ├── EvidenceTests.cs
│   ├── ExtractedDataTests.cs
│   ├── IdentityEntitiesTests.cs
│   ├── LocalizedTextTests.cs
│   ├── ScanEntityTests.cs
│   ├── ScanJobEntityTests.cs
│   ├── ScanResultTests.cs
│   └── ScanTransitionsTests.cs
├── Rasid.Application.Tests/
│   ├── Rasid.Application.Tests.csproj
│   ├── AuditActionsTests.cs
│   ├── CreateScanRequestValidatorTests.cs
│   ├── LocalizedMessagesTests.cs
│   ├── LoginRefreshLogoutValidatorsTests.cs
│   ├── MessagesTests.cs
│   ├── PageQueryValidatorTests.cs
│   ├── PasswordPolicyTests.cs
│   ├── PermissionsMatrixTests.cs
│   ├── RegisterRequestValidatorTests.cs
│   ├── SmokeTests.cs
│   └── ValidationExtensionsTests.cs
├── Rasid.Infrastructure.Tests/
│   ├── Rasid.Infrastructure.Tests.csproj
│   ├── JwtTokenServiceTests.cs
│   ├── PasswordServiceTests.cs
│   └── TestSupport/
│       └── FakeClock.cs
├── Rasid.Architecture.Tests/
│   ├── Rasid.Architecture.Tests.csproj
│   ├── Assemblies.cs
│   ├── DependencyRulesTests.cs
│   └── SecretHandlingRulesTests.cs
├── Rasid.Contract.Tests/
│   ├── Rasid.Contract.Tests.csproj
│   └── SmokeTests.cs
└── Rasid.Api.IntegrationTests/
    ├── Rasid.Api.IntegrationTests.csproj
    ├── ApiSurfaceTests.cs
    ├── AuthApiTests.cs
    ├── AuthLocalizationApiTests.cs
    ├── AuthServiceTests.cs
    ├── ExceptionHandlingMiddlewareTests.cs
    ├── HostTests.cs
    ├── LocalizationMiddlewareTests.cs
    ├── PersistenceTests.cs
    ├── RequestLoggingTests.cs
    ├── ScanCancelRaceTests.cs
    ├── ScanPersistenceTests.cs
    ├── ScanServiceTests.cs
    ├── ScansApiTests.cs
    ├── SeedTests.cs
    ├── Fixtures/
    │   ├── SqlServerCollection.cs
    │   └── SqlServerFixture.cs
    └── TestSupport/
        ├── AuthApiFactory.cs
        ├── AuthHarness.cs
        ├── FakeClock.cs
        ├── InMemoryLogSink.cs
        ├── RasidFactory.cs
        ├── TestControllers.cs
        └── TestCurrentUser.cs
```

---

## Completed Milestones Summary

| Group  | Scope            | Key Deliverables                                                                                                                                                                                                                                                       |
| ------ | ---------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **G0** | Foundation       | Clean Architecture solution, unified `ApiError`, `ExceptionHandlingMiddleware`, Serilog allowlist sink, Swagger (`v1` + `internal`), health checks, Architecture tests.                                                                                                |
| **G1** | Auth & Identity  | `Users`, `RefreshTokens`, `AuditLogs`, JWT HS256 + refresh rotation & reuse detection, `Permissions` matrix, DB role/status validation (`BD-73`), `AuthController`.                                                                                                    |
| **G3** | Engine           | `AiGateway`, strict `AiResultValidator` (CHG-10), `ScanJobClaimer` (atomic claim/lease/retry/sweep), `ScanCompletionService` (no Ledger yet, D4), `ScanProcessor`, `ScanWorker`/`ScanSweeper`/`AiHealthProbe` (`Workers:Enabled`), `tools/Rasid.AiStub` + `smoke.ps1`. |
| **G2** | Scan Core + i18n | `Accept-Language` (`ar`/`en`) + `.resx` resources, `LocalizedText` (CHG-10 tolerant JSON), `Scans`/`ScanResults`/`Evidence`/`ScanJobs` + migration `AddScanCoreTables`, `ScanService`, `ScansController` (5 endpoints).                                                |
