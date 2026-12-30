# مرجع الباك إند — منصة راصد (Rasid)

> **ASP.NET Core 8 Web API + EF Core + SQL Server + BackgroundServices + JWT** — Clean Architecture
> هذا الملف مرجع التنفيذ للباك إند، ومطابق لـ `Rasid-Backend-Master-Spec.md` (v1.2.5) ولعقود `rasid-ai` و`rasid-pipelines`. لو فيه تعارض، الـ Master Spec هو المرجع.

## طريقة الاستخدام

- كل عنصر عليه مربع أبيض ⬜ = **لم يكتمل بعد**.
- عند الانتهاء من العنصر استبدل المربع الأبيض بمربع أخضر 🟩.
- للعد السريع: ابحث في الملف عن `⬜` وسيظهر لك عدد المتبقي، وعن `🟩` لعدد المنجز (في VS Code: `Ctrl+F`).
- شجرة الملفات (القسم 1) تتبع **إنشاء الملفات**، وباقي الأقسام تتبع **السلوك**: الـ Endpoints والقواعد والتحقق والاختبارات والتشغيل.
- الرموز: **`BD-n`** قرار Backend، **`CHG-n`** تغيير عقد، **`X-n`** قرار خارجي معلّق، **`BE-T-n`** رقم المهمة في خطة الـ Spec. كلهم تفصيلهم في `Rasid-Backend-Master-Spec.md`.
- القيم الرقمية (مهل، حدود، معدلات) **قيم ابتدائية** بتتأكد بالقياس.

---

## 1) هيكل المشروع (Structure)

```text
rasid/backend/
├── 🟩 Rasid.sln
├── 🟩 .gitignore
├── ⬜ README.md
├── 🟩 Dockerfile
├── ⬜ .dockerignore
├── db/
│   └── init/
│       ├── ⬜ 00-rcsi.sql   # READ_COMMITTED_SNAPSHOT قبل اتصال التطبيق (BD-58)
│       └── ⬜ 01-pipelines-login.sql   # login rasid_pipelines + GRANTs (BD-57)
├── src/
│   ├── ⬜ Rasid.Domain/
│   │   ├── Common/
│   │   │   ├── 🟩 BaseEntity.cs   # Id (Guid)
│   │   │   └── 🟩 InvalidStateTransitionException.cs   # اتبنت ومش مكتوبة في الأصل (G2-P1)
│   │   ├── Enums/
│   │   │   ├── 🟩 UserRole.cs
│   │   │   ├── 🟩 UserStatus.cs
│   │   │   ├── 🟩 InputType.cs
│   │   │   ├── 🟩 ScanStatus.cs
│   │   │   ├── 🟩 JobState.cs
│   │   │   ├── 🟩 Verdict.cs
│   │   │   ├── 🟩 Category.cs
│   │   │   ├── 🟩 AgentStatus.cs
│   │   │   ├── 🟩 SourceType.cs
│   │   │   ├── 🟩 ReportStatus.cs
│   │   │   ├── 🟩 IngestionState.cs
│   │   │   ├── 🟩 ReviewAction.cs
│   │   │   ├── ⬜ TestSetName.cs
│   │   │   └── 🟩 DevicePlatform.cs
│   │   ├── Rules/
│   │   │   └── 🟩 ScanTransitions.cs   # الانتقالات المسموحة بين حالات الفحص
│   │   ├── ValueObjects/   # اتبنت ومش مكتوبة في الأصل (G2-P1b)
│   │   │   ├── 🟩 AgentStatuses.cs
│   │   │   ├── 🟩 ExtractedData.cs
│   │   │   └── 🟩 LocalizedText.cs
│   │   └── Entities/
│   │       ├── 🟩 User.cs
│   │       ├── 🟩 RefreshToken.cs
│   │       ├── 🟩 Scan.cs
│   │       ├── 🟩 ScanResult.cs
│   │       ├── 🟩 Evidence.cs
│   │       ├── 🟩 ScanJob.cs
│   │       ├── 🟩 Report.cs
│   │       ├── 🟩 ReviewDecision.cs
│   │       ├── 🟩 Device.cs
│   │       ├── 🟩 Alert.cs
│   │       ├── 🟩 AuditLog.cs
│   │       ├── 🟩 ModelQualityReport.cs
│   │       ├── 🟩 TrendIngestionLedger.cs
│   │       ├── 🟩 ScanTrendFact.cs
│   │       ├── 🟩 TrendDailyCategoryCount.cs
│   │       └── 🟩 TrendDailyDomainCount.cs
│   ├── ⬜ Rasid.Application/
│   │   ├── Common/
│   │   │   ├── 🟩 PagedResult.cs   # { items, page, pageSize, total }
│   │   │   ├── 🟩 PageQuery.cs   # اتبنت ومش مكتوبة في الأصل (G2-P3)
│   │   │   ├── 🟩 ErrorCodes.cs
│   │   │   ├── 🟩 ApiError.cs   # { code, message, details?, traceId? }
│   │   │   ├── 🟩 AuditActions.cs   # اتبنت ومش مكتوبة في الأصل
│   │   │   └── Exceptions/
│   │   │       ├── 🟩 AppException.cs
│   │   │       ├── 🟩 NotFoundException.cs
│   │   │       ├── 🟩 ForbiddenException.cs
│   │   │       ├── 🟩 ConflictException.cs
│   │   │       ├── 🟩 UnauthorizedException.cs
│   │   │       ├── 🟩 ValidationFailedException.cs
│   │   │       ├── 🟩 RateLimitedException.cs
│   │   │       ├── 🟩 ScrubFailedException.cs
│   │   │       └── 🟩 AiCallException.cs   # code + retryable
│   │   ├── Security/
│   │   │   ├── 🟩 Permissions.cs   # مصفوفة الصلاحيات في مكان واحد (BD-70)
│   │   │   └── 🟩 TokenClaims.cs   # اتبنت ومش مكتوبة في الأصل
│   │   ├── Localization/   # اتبنت ومش مكتوبة في الأصل (G2-P0)
│   │   │   ├── 🟩 Messages.cs   # ResourceManager حسب CurrentUICulture + Languages (ar/en)
│   │   │   └── 🟩 MessageKeys.cs   # مفاتيح النصوص (رسالة كود الخطأ = الـ code نفسه)
│   │   ├── Resources/   # اتبنت ومش مكتوبة في الأصل (G2-P0)
│   │   │   ├── 🟩 Messages.resx   # العربي (الافتراضي/neutral)
│   │   │   └── 🟩 Messages.en.resx   # الإنجليزي (satellite assembly)
│   │   ├── Options/
│   │   │   ├── 🟩 JwtOptions.cs
│   │   │   ├── 🟩 AiOptions.cs
│   │   │   ├── 🟩 ScanOptions.cs
│   │   │   ├── 🟩 ImageOptions.cs
│   │   │   ├── 🟩 TrendOptions.cs
│   │   │   ├── ⬜ TrendHmacOptions.cs
│   │   │   ├── 🟩 RateLimitOptions.cs
│   │   │   ├── ⬜ FcmOptions.cs
│   │   │   ├── 🟩 PiiOptions.cs
│   │   │   ├── 🟩 InternalAuthOptions.cs
│   │   │   ├── ⬜ CorsOptions.cs
│   │   │   └── 🟩 SeedOptions.cs
│   │   ├── Interfaces/
│   │   │   ├── 🟩 IAppDbContext.cs
│   │   │   ├── 🟩 ICurrentUser.cs
│   │   │   ├── 🟩 IClock.cs
│   │   │   ├── 🟩 ITokenService.cs
│   │   │   ├── 🟩 IPasswordService.cs
│   │   │   ├── 🟩 IAuthService.cs
│   │   │   ├── 🟩 IScanService.cs
│   │   │   ├── 🟩 IScanProcessor.cs
│   │   │   ├── 🟩 IScanJobClaimer.cs
│   │   │   ├── 🟩 IScanCompletionService.cs   # التنفيذ في Infrastructure (ExecuteUpdateAsync)
│   │   │   ├── 🟩 IScanCanceller.cs   # اتبنت ومش مكتوبة في الأصل (إصلاح سباق الإلغاء)
│   │   │   ├── ⬜ IScanCache.cs
│   │   │   ├── 🟩 IAiGateway.cs
│   │   │   ├── 🟩 IAiResultValidator.cs
│   │   │   ├── 🟩 IImageInspector.cs
│   │   │   ├── 🟩 ITempFileStore.cs
│   │   │   ├── 🟩 IScrubber.cs   # + ScrubResult(Text, PatternsVersion)
│   │   │   ├── 🟩 IPiiPatternsProvider.cs   # IsLoaded + PatternsVersion بس (من غير Regex في Application)
│   │   │   ├── 🟩 IDomainExtractor.cs
│   │   │   ├── 🟩 IDedupKeyService.cs
│   │   │   ├── 🟩 IReportService.cs
│   │   │   ├── 🟩 IReportReviewService.cs
│   │   │   ├── 🟩 IInternalReportsService.cs
│   │   │   ├── 🟩 IUserDataDeletionService.cs
│   │   │   ├── 🟩 ITrendStatsService.cs
│   │   │   ├── 🟩 IAlertService.cs
│   │   │   ├── 🟩 IPushSender.cs
│   │   │   ├── 🟩 IDeviceService.cs
│   │   │   ├── 🟩 IUserAdminService.cs
│   │   │   ├── 🟩 IAuditLogger.cs
│   │   │   └── 🟩 IModelQualityService.cs
│   │   ├── DTOs/
│   │   │   ├── Auth/
│   │   │   │   ├── 🟩 RegisterRequest.cs
│   │   │   │   ├── 🟩 LoginRequest.cs
│   │   │   │   ├── 🟩 RefreshRequest.cs
│   │   │   │   ├── 🟩 LogoutRequest.cs
│   │   │   │   ├── 🟩 AuthResponse.cs
│   │   │   │   ├── 🟩 TokenResponse.cs
│   │   │   │   └── 🟩 UserDto.cs
│   │   │   ├── Scans/
│   │   │   │   ├── 🟩 CreateScanRequest.cs
│   │   │   │   ├── 🟩 ScanAcceptedDto.cs
│   │   │   │   ├── 🟩 ScanResultDto.cs
│   │   │   │   ├── 🟩 ScanSummaryDto.cs
│   │   │   │   ├── 🟩 SourceDto.cs
│   │   │   │   ├── 🟩 ExtractedDto.cs
│   │   │   │   ├── 🟩 AgentsDto.cs
│   │   │   │   └── 🟩 ScanErrorDto.cs
│   │   │   ├── Ai/
│   │   │   │   ├── 🟩 AiTextRequest.cs
│   │   │   │   ├── 🟩 AiLinkRequest.cs
│   │   │   │   ├── 🟩 AiAnalysisResult.cs   # + AiSourceDto/AiExtractedDto/AiAgentsDto
│   │   │   │   ├── 🟩 AiErrorBody.cs
│   │   │   │   ├── 🟩 AiHealthDto.cs
│   │   │   │   ├── 🟩 AiJson.cs   # اتبنت ومش مكتوبة في الأصل (G3-P1)
│   │   │   │   └── 🟩 ValidatedAiResult.cs   # اتبنت ومش مكتوبة في الأصل (G3-P1)
│   │   │   ├── Reports/
│   │   │   │   ├── 🟩 CreateReportRequest.cs
│   │   │   │   ├── 🟩 ReportCreatedDto.cs
│   │   │   │   ├── 🟩 ReportSummaryDto.cs
│   │   │   │   ├── 🟩 AdminReportSummaryDto.cs
│   │   │   │   ├── 🟩 AdminReportDetailDto.cs
│   │   │   │   ├── 🟩 AnalysisSnapshotDto.cs
│   │   │   │   └── 🟩 ReviewReportRequest.cs
│   │   │   ├── Internal/
│   │   │   │   ├── 🟩 AcceptedReportDto.cs
│   │   │   │   └── 🟩 ReportOutcomeRequest.cs
│   │   │   ├── Trends/
│   │   │   │   ├── 🟩 TrendsReportDto.cs
│   │   │   │   ├── ⬜ CategoryCountDto.cs
│   │   │   │   ├── ⬜ DomainCountDto.cs
│   │   │   │   └── ⬜ DayCountDto.cs
│   │   │   ├── Alerts/
│   │   │   │   ├── 🟩 AlertSummaryDto.cs
│   │   │   │   ├── 🟩 AlertDetailDto.cs
│   │   │   │   └── 🟩 CreateAlertRequest.cs
│   │   │   ├── Devices/
│   │   │   │   ├── 🟩 RegisterDeviceRequest.cs
│   │   │   │   └── 🟩 DeviceCreatedDto.cs
│   │   │   ├── Admin/
│   │   │   │   ├── 🟩 UserAdminSummaryDto.cs
│   │   │   │   ├── 🟩 ChangeRoleRequest.cs
│   │   │   │   ├── 🟩 RoleChangedDto.cs
│   │   │   │   ├── 🟩 AuditLogItem.cs
│   │   │   │   └── ⬜ ModelQualityReportDto.cs
│   │   │   └── Users/
│   │   │       ├── 🟩 DeleteMyDataRequest.cs
│   │   │       └── 🟩 DeleteMyDataResponse.cs
│   │   ├── Validators/
│   │   │   ├── 🟩 RegisterRequestValidator.cs
│   │   │   ├── 🟩 LoginRequestValidator.cs
│   │   │   ├── 🟩 RefreshRequestValidator.cs
│   │   │   ├── 🟩 LogoutRequestValidator.cs
│   │   │   ├── 🟩 CreateScanRequestValidator.cs
│   │   │   ├── 🟩 CreateReportRequestValidator.cs
│   │   │   ├── 🟩 ReviewReportRequestValidator.cs
│   │   │   ├── 🟩 ReportOutcomeRequestValidator.cs
│   │   │   ├── 🟩 CreateAlertRequestValidator.cs
│   │   │   ├── 🟩 RegisterDeviceRequestValidator.cs
│   │   │   ├── 🟩 ChangeRoleRequestValidator.cs
│   │   │   ├── 🟩 DeleteMyDataRequestValidator.cs
│   │   │   ├── 🟩 PageQueryValidator.cs
│   │   │   ├── 🟩 TrendRangeValidator.cs
│   │   │   ├── 🟩 RuleBuilderExtensions.cs   # اتبنت ومش مكتوبة في الأصل
│   │   │   └── 🟩 ValidationExtensions.cs   # اتبنت ومش مكتوبة في الأصل
│   │   ├── Services/
│   │   │   ├── 🟩 AuthService.cs
│   │   │   ├── 🟩 PasswordPolicy.cs
│   │   │   ├── 🟩 ScanService.cs
│   │   │   ├── 🟩 ScanProcessor.cs
│   │   │   ├── (ScanCompletionService اتنقلت لـ Infrastructure/Persistence)
│   │   │   ├── 🟩 AiResultValidator.cs
│   │   │   ├── 🟩 ReportSnapshot.cs   # allow-list snapshot (AD-28, D16)
│   │   │   ├── 🟩 ReportService.cs
│   │   │   ├── 🟩 ReportReviewService.cs
│   │   │   ├── 🟩 InternalReportsService.cs
│   │   │   ├── 🟩 UserDataDeletionService.cs
│   │   │   ├── 🟩 TrendStatsService.cs
│   │   │   ├── 🟩 AlertService.cs
│   │   │   ├── 🟩 DeviceService.cs
│   │   │   ├── 🟩 UserAdminService.cs
│   │   │   ├── 🟩 AuditLogger.cs
│   │   │   └── 🟩 ModelQualityService.cs
│   │   └── 🟩 DependencyInjection.cs
│   ├── ⬜ Rasid.Infrastructure/
│   │   ├── Persistence/
│   │   │   ├── 🟩 AppDbContext.cs
│   │   │   ├── 🟩 AppDbContextFactory.cs   # اتبنت ومش مكتوبة في الأصل
│   │   │   ├── 🟩 DbSeeder.cs
│   │   │   ├── 🟩 ScanJobClaimer.cs   # raw SQL: claim / heartbeat / sweep (قسم 6.2 في الـ Spec)
│   │   │   ├── 🟩 ScanCanceller.cs   # تنفيذ IScanCanceller في Infrastructure (اتبنت ومش مكتوبة في الأصل، إصلاح سباق الإلغاء)
│   │   │   ├── Configurations/
│   │   │   │   ├── 🟩 UserConfiguration.cs
│   │   │   │   ├── 🟩 RefreshTokenConfiguration.cs
│   │   │   │   ├── 🟩 ScanConfiguration.cs
│   │   │   │   ├── 🟩 ScanResultConfiguration.cs
│   │   │   │   ├── 🟩 EvidenceConfiguration.cs
│   │   │   │   ├── 🟩 ScanJobConfiguration.cs
│   │   │   │   ├── 🟩 ReportConfiguration.cs
│   │   │   │   ├── 🟩 ReviewDecisionConfiguration.cs
│   │   │   │   ├── 🟩 DeviceConfiguration.cs
│   │   │   │   ├── 🟩 AlertConfiguration.cs
│   │   │   │   ├── 🟩 AuditLogConfiguration.cs
│   │   │   │   ├── 🟩 ModelQualityReportConfiguration.cs
│   │   │   │   ├── 🟩 TrendIngestionLedgerConfiguration.cs
│   │   │   │   ├── 🟩 ScanTrendFactConfiguration.cs
│   │   │   │   ├── 🟩 TrendDailyCategoryCountConfiguration.cs
│   │   │   │   └── 🟩 TrendDailyDomainCountConfiguration.cs
│   │   │   ├── Converters/   # اتبنت ومش مكتوبة في الأصل (G2-P2)
│   │   │   │   └── 🟩 ScanJsonConverters.cs
│   │   │   └── Migrations/   # يولّدها EF Core
│   │   ├── Services/
│   │   │   ├── 🟩 JwtTokenService.cs
│   │   │   ├── 🟩 PasswordService.cs
│   │   │   ├── 🟩 SystemClock.cs
│   │   │   ├── 🟩 DedupKeyService.cs   # HMAC-SHA256 بإصدارات مفاتيح (BD-50)
│   │   │   ├── 🟩 DomainExtractor.cs   # Public Suffix List (BD-52)
│   │   │   └── ⬜ ScanCache.cs   # P2 اختياري (BD-15)
│   │   ├── Ai/
│   │   │   └── 🟩 AiGateway.cs   # HttpClient typed + headers + خريطة الأخطاء
│   │   ├── Images/
│   │   │   ├── 🟩 ImageInspector.cs   # magic bytes + header (BD-40/41)
│   │   │   └── 🟩 TempFileStore.cs   # api-tmp بأسماء GUID
│   │   ├── Pii/
│   │   │   ├── 🟩 Scrubber.cs   # NonBacktracking + offset map + دمج المطابقات (BD-90، قسم 12.1)
│   │   │   ├── 🟩 TextNormalizer.cs   # digits_to_ascii ثم strip_diacritics ثم strip_tatweel ثم strip_invisible_marks (BD-92، BD-95)
│   │   │   ├── 🟩 PiiPatternsProvider.cs   # تحميل patterns.json وفحص الإصدار (صارم، Q3)
│   │   │   ├── 🟩 PiiPatternDefinition.cs   # اتبنت ومش مكتوبة في الأصل (G5-P2)
│   │   │   └── 🟩 PiiRegexDialect.cs   # رفض الميزات الممنوعة، يرجّع تصنيف بس (D14، اتبنت ومش مكتوبة في الأصل)
│   │   ├── Push/
│   │   │   └── 🟩 FcmPushSender.cs   # FirebaseAdmin (BD-81)
│   │   └── 🟩 DependencyInjection.cs
│   └── ⬜ Rasid.Api/
│       ├── Controllers/
│       │   ├── 🟩 AuthController.cs   # /api/auth
│       │   ├── 🟩 ScansController.cs   # /api/scans
│       │   ├── 🟩 UsersController.cs   # /api/users/me/data
│       │   ├── 🟩 ReportsController.cs   # /api/reports
│       │   ├── 🟩 AlertsController.cs   # /api/alerts (عام)
│       │   ├── 🟩 DevicesController.cs   # /api/devices
│       │   ├── 🟩 AdminReportsController.cs   # /api/admin/reports
│       │   ├── 🟩 AdminStatsController.cs   # /api/admin/stats/trends + model-quality
│       │   ├── 🟩 AdminModelQualityController.cs   # POST /api/admin/model-quality (CHG-01)
│       │   ├── 🟩 AdminUsersController.cs   # /api/admin/users
│       │   ├── 🟩 AdminAlertsController.cs   # /api/admin/alerts
│       │   ├── 🟩 AdminAuditLogsController.cs   # /api/admin/audit-logs
│       │   ├── 🟩 InternalReportsController.cs   # /internal/reports (خارج Swagger العام)
│       │   └── 🟩 (بدل HealthController.cs) MapHealthChecks في Program.cs: /health/live و/health/ready
│       ├── HostedServices/
│       │   ├── 🟩 ScanWorker.cs
│       │   ├── 🟩 ScanSweeper.cs   # deadline → Failed ai_timeout
│       │   ├── 🟩 JobScavenger.cs   # ملفات مؤقتة + Jobs قديمة
│       │   ├── 🟩 AlertPublisher.cs   # Push للتنبيهات المستحقة
│       │   └── 🟩 AiHealthProbe.cs   # لوج فقط
│       ├── Middleware/
│       │   ├── 🟩 ExceptionHandlingMiddleware.cs
│       │   ├── 🟩 ErrorHttpMapping.cs   # اتبنت ومش مكتوبة في الأصل
│       │   ├── 🟩 ApiErrorResponse.cs   # اتبنت ومش مكتوبة في الأصل
│       │   ├── 🟩 RequestLoggingMiddleware.cs   # اتبنت ومش مكتوبة في الأصل
│       │   ├── 🟩 SecurityHeadersMiddleware.cs   # اتبنت ومش مكتوبة في الأصل
│       │   └── 🟩 ContentLanguageMiddleware.cs   # Content-Language وVary: Accept-Language (اتبنت ومش مكتوبة في الأصل، G2-P0)
│       ├── Security/
│       │   ├── 🟩 ServiceKeyAuthHandler.cs   # X-Service-Key للمسارات الداخلية
│       │   └── 🟩 DbUserTokenValidation.cs   # التحقق من الدور والحالة من DB في OnTokenValidated (بدل DbRoleAuthorizationHandler)
│       ├── Services/
│       │   └── 🟩 CurrentUser.cs
│       ├── Extensions/
│       │   ├── 🟩 JwtExtensions.cs
│       │   ├── 🟩 AuthorizationExtensions.cs   # policies من Permissions
│       │   ├── 🟩 RateLimitingExtensions.cs
│       │   ├── 🟩 SwaggerExtensions.cs   # وثيقتين: v1 للعملاء + internal
│       │   ├── 🟩 LoggingExtensions.cs   # Serilog بـ allowlist (BD-84)
│       │   ├── 🟩 WebApplicationExtensions.cs   # migrate + seed + health + fail-fast للـ patterns
│       │   └── 🟩 LocalizationExtensions.cs   # UseRasidLocalization: اللغة من Accept-Language فقط (اتبنت ومش مكتوبة في الأصل، G2-P0)
│       ├── Logging/
│       │   └── 🟩 AllowlistLogEventSink.cs   # اتبنت ومش مكتوبة في الأصل
│       ├── Health/
│       │   └── 🟩 DatabaseReadyHealthCheck.cs   # اتبنت ومش مكتوبة في الأصل
│       ├── Swagger/
│       │   └── 🟩 (3 فلاتر، الثالث AcceptLanguageOperationFilter من G2-P0)   # اتبنت ومش مكتوبة في الأصل
│       ├── ⬜ appsettings.json
│       ├── ⬜ appsettings.Development.json
│       └── 🟩 Program.cs
└── tests/
    ├── ⬜ Rasid.Domain.Tests/
    │   └── 🟩 ScanTransitionsTests.cs
    ├── ⬜ Rasid.Application.Tests/
    │   ├── 🟩 AiResultValidatorTests.cs
    │   ├── ⬜ AiErrorMappingTests.cs
    │   ├── 🟩 ScanProcessorRetryTests.cs
    │   ├── 🟩 DedupKeyTests.cs
    │   ├── 🟩 PermissionsMatrixTests.cs
    │   ├── 🟩 MessagesTests.cs   # تطابق مفاتيح ar/en والـ placeholders (اتبنت ومش مكتوبة في الأصل، G2-P0)
    │   ├── 🟩 LocalizedMessagesTests.cs   # الـ validators والـ exceptions باللغتين (اتبنت ومش مكتوبة في الأصل، G2-P0)
    │   ├── 🟩 TrendStatsApiTests.cs
    │   └── ⬜ LogsContainNoContentTests.cs
    ├── ⬜ Rasid.Contract.Tests/
    │   ├── 🟩 PiiParityTests.cs   # نفس cases.json على .NET وPython (البوابة في backend-ci.yml)
    │   ├── ⬜ AiResponseSchemaTests.cs
    │   └── 🟩 OpenApiSnapshotTests.cs
    ├── 🟩 Rasid.Infrastructure.Tests/   # اتبنت ومش مكتوبة في الأصل
    ├── 🟩 Rasid.Architecture.Tests/
    └── ⬜ Rasid.Api.IntegrationTests/   # Testcontainers.MsSql + WireMock (AI stub)
        ├── Fixtures/
        │   ├── 🟩 SqlServerFixture.cs
        │   ├── ⬜ AiStubFixture.cs
        │   └── ⬜ AuthHelper.cs
        ├── 🟩 AuthorizationMatrixTests.cs   # فعليًا جوه AuthApiTests
        ├── 🟩 AuthLocalizationApiTests.cs   # مسار الـ Auth باللغتين على SQL Server (اتبنت ومش مكتوبة في الأصل، G2-P0)
        ├── 🟩 LocalizationMiddlewareTests.cs   # Accept-Language على pipeline صغير من غير DB (اتبنت ومش مكتوبة في الأصل، G2-P0)
        ├── 🟩 ScanClaimConcurrencyTests.cs
        ├── 🟩 ScanRecoveryTests.cs
        ├── 🟩 CompletionTransactionTests.cs
        ├── 🟩 CancelDeleteRaceTests.cs
        ├── 🟩 ScanCancelRaceTests.cs   # اتبنت ومش مكتوبة في الأصل (إصلاح سباق الإلغاء)
        ├── 🟩 DeadlineTests.cs   # جوه ScanPipelineTests.cs
        ├── 🟩 ImageUploadTests.cs
        ├── 🟩 ReportsApiTests.cs + ReportServiceTests.cs + ReportReviewServiceTests.cs + AdminReportsApiTests.cs
        ├── 🟩 InternalReportsApiTests.cs + InternalReportsServiceTests.cs
        ├── 🟩 UsersApiTests.cs + UserDataDeletionServiceTests.cs
        ├── ⬜ TrendsApiTests.cs
        └── ⬜ SqlPermissionsTests.cs   # rasid_pipelines خارج حدوده
```

---

## 2) مراحل تنفيذ الباك إند

القاعدة: **شريحة رأسية بدري** — الواجهات والـ UX محتاجين API شغال من أول يوم، فنبدأ بـ AI stub وأمثلة ردود.

- ⬜ **0. الأساس** (`BE-T-001..005`) — اجتماع الحسم، هيكل المستودع و`.env.example`، هيكل الحل + Swagger فاضي + الأخطاء الموحدة، **AI stub**، ملف الأمثلة
- ⬜ **1. الشريحة الأساسية** (`BE-T-010..016`) — Entities وأول Migrations، Auth، Scans للنص والرابط، `ScanWorker` (claim/lease/retry/deadline)، `AiGateway` على الـ stub، معاملة الإكمال، الإلغاء ← **نقطة تسليم M1:** الفرونت وFlutter يسجلوا ويفحصوا ويشوفوا نتيجة (من الـ stub)
- ⬜ **2. الصور والـ AI الحقيقي** (`BE-T-020..024`) — جداول الاتجاهات والـ Ledger وlogin الـ pipelines وRCSI، `POST /api/scans/image`، worker الصور والـ scavenger، دمج `rasid-ai` الحقيقي، rate limiting والكاش
- 🟩 **3. البلاغات والـ DE** (`BE-T-030..034`) — **G5 خلص (BE-T-030):** `IScrubber` وparity، البلاغات، مراجعة الإدارة، المسارات الداخلية، حذف بيانات المستخدم
- ⬜ **4. الاتجاهات والإدارة والتنبيهات** (`BE-T-040..043`) — `trends`، المستخدمين والتدقيق، تقرير الجودة، التنبيهات + FCM
- ⬜ **5. تحصين وتشغيل** (`BE-T-050..054`) — بوابات CI، سيناريوهات الاختبار الإلزامية، Compose الكامل وrunbook، قياس latency والذاكرة، مراجعة أمان. **G9-A:** ‏rate limiting وOpenAPI gate وrunbook ومراجعة الأمان خلصوا، وCompose الكامل وقياس latency والذاكرة مؤجلين للمرحلة B

> ما فيش تواريخ (X-09). الأولوية لـ **المرحلتين 0 و1** عشان باقي الفريق يتحرك.

---

## 3) قرارات معمارية وقواعد عامة

- 🟩 **الاعتماديات:** `Domain` بلا اعتماديات ← `Application` يعتمد على `Domain` فقط (يستخدم `IAppDbContext` بدل الاعتماد على Infrastructure) ← `Infrastructure` و`Api` يعتمدان على `Application`.
- 🟩 **لا Repositories:** الخدمات تستعلم عن `IAppDbContext` مباشرة (`AsNoTracking` للقراءة، و`Select` إلى DTO). الاستثناء الوحيد: الـ claim والـ sweep في `ScanJobClaimer` لأنهم raw SQL ذري.
- 🟩 **التنفيذ الخلفي جوه نفس العملية:** `BackgroundService`s داخل `rasid-api` + جدول `ScanJobs` في SQL Server (H-02، BD-10). مفيش Hangfire ولا broker ولا Outbox.
- 🟩 **الفحص مش بيتنفذ داخل الـ Request:** `POST /api/scans` بيكتب `Scans` + `ScanJobs` في معاملة واحدة ويرجّع `202`، والـ `ScanWorker` بيعالج.
- 🟩 **فشل الـ AI مش بيرجع `5xx` للعميل:** بيظهر في `ScanResult.status = Failed` مع `error` (قسم 6.5 في الـ Spec).
- 🟩 **الـ Backend بيتحقق من رد الـ AI** قبل الحفظ، وأي مخالفة = `Failed: internal_error` بدون retry (BD-24).
- 🟩 **(D4: اتنفذت في G3 بدون الـ Ledger والـ fact، ومؤجلين لـ G7) معاملة الإكمال واحدة:** تحديث الحالة + النتيجة + الأدلة + الـ Ledger + الـ fact + الـ Job (BD-50).
- 🟩 **الـ Enums تُخزَّن نصوصًا** `nvarchar(20)` (`HasConversion<string>()`) لأن الـ DE بيقرأ `ScanTrendFacts` مباشرة (`'Scam'` و`'Dangerous'`)، وتُرسل في الـ JSON بالاسم. (للموجود)
- 🟩 **المعرفات:** `Guid` لكل الجداول ما عدا جداول الاتجاهات الثلاثة والـ Ledger (`bigint identity`، DDL في الملحق ب هو المرجع). ردودها opaque strings.
- 🟩 **الوقت:** `datetime2` بتوقيت UTC عبر `IClock`، والـ JSON ISO 8601 UTC.
- ⬜ **مفيش Soft Delete** للبيانات الشخصية (الحذف فعلي وفوري). الاستثناء: `Alerts.DeletedAt` (CHG-02) مع Global Query Filter.
- 🟩 **المحتوى ما يتسجلش أبدًا:** `Content` و`OcrText` ونص البلاغ والرموز والمفاتيح وأجسام الطلبات خارج أي log (BD-84).
- 🟩 **الأخطاء** تمر عبر `ExceptionHandlingMiddleware` وتخرج بجسم العقد `{ code, message, details?, traceId? }` (مش `ProblemDetails`).
- 🟩 **ملكية المورد:** غير المالك يشوف `404 not_found` مش `403`.
- 🟩 **المسارات الداخلية** `/internal/*` بوثيقة Swagger منفصلة وبـ `X-Service-Key` (مفتاح مختلف عن مفتاح الـ AI).
- 🟩 **الصلاحيات** من `Permissions` فقط، وفصل Reviewer عن Admin بدون وراثة (BD-70)، وتتحقق من الدور والحالة من DB في مسارات الإدارة (BD-73).
- 🟩 **ما فيش `Idempotency-Key`** في v1: الفحص المكرر فحص جديد، والعميل يعطّل الزر (BD-17).
- 🟩 **اللغتين (ar/en)، قرار D1 (2026-12-08):** اللغة من هيدر `Accept-Language` بس (`ar` و`en` فقط، `en-*` = `en`، وأي لغة تانية أو هيدر غايب = `ar`). مفيش `?culture=` ولا cookie، ومفيش أي تغيير في `Users` أو عقد `register`/`me`. كل رد فيه `Content-Language` و`Vary: Accept-Language`.
- 🟩 **مكان النصوص، قرار D2 (2026-12-08):** النصوص الثابتة (رسائل الأخطاء والـ validation وعناوين المصادر المكتوبة عندنا) في `Resources/Messages.resx` (عربي، الافتراضي) و`Messages.en.resx` عبر `Messages.Get(key)` على `CurrentUICulture`. النصوص الديناميكية (ملخص الفحص وأسبابه، تنبيهات الإدارة) بتتخزن في الـ DB باللغتين (G2-P1 وG8). **الـ `code` ثابت دايمًا وبس الـ `message` بيتترجم**، وأي تغيير في `code` أو شكل جسم الخطأ = `CHG`.
- 🟩 **التنفيذ:** `Messages` كلاس ثابت (BCL فقط، من غير حزم ولا اعتماد على ASP.NET، فمتوافق مع BD-09) عشان الـ validators والـ `AuthService` يفضلوا بـ constructors من غير parameters. الـ Api بيظبط `CurrentUICulture` في `UseRasidLocalization` قبل `ExceptionHandlingMiddleware`، والافتراضي العام للكود برا الـ request هو العربي.
- 🟩 **D3 (ملخص الفحص وأسبابه باللغتين من `rasid-ai`، CHG-10، تأكيد DS/DE 2026-12-10):** التخزين المتسامح كخريطة JSON (`SummaryJson`/`ReasonsJson`) يقبل لغة واحدة أو لغتين، والـ API يرجّع بلغة `Accept-Language`. التثبيت النهائي للرد باللغتين من `rasid-ai` بعد قياس DS.
- 🟩 **العقد الثنائي للتكامل (2026-12-25، قرار الـ Backend):** التكامل مع `rasid-ai` على وضع `offline-bilingual-draft` (العقد `1.1.0-draft`). `AiGateway` و`AiResultValidator` اتجربوا على الـ runtime في الوضعين والردود عدّت. ترقيته للعقد الأساسي بعد قياسات DS وبتنسيق مسبق، ومش اعتماد من الفريق.
- 🟩 **D8 (header الصورة):** parser خاص بيقرا الـ header بس (PNG `IHDR`، JPEG `SOFn`، WebP `VP8/VP8L/VP8X`) من غير مكتبة خارجية.
- 🟩 **D9:** أي تعارض بين الامتداد أو `Content-Type` والـ magic bytes، أو `Content-Type` ناقص ← `415`.
- 🟩 **D10:** تحقق ← ملف مؤقت ← معاملة `Scans` + `ScanJobs` ← `202`، ولو المعاملة فشلت الملف بيتمسح.
- 🟩 **D11:** `Rasid.AiStub` بيختار رد الصورة من علامة `stub:<keyword>` جوه الـ bytes.

---

## 3.1) قرارات G5 — الخصوصية (PII scrub)

- 🟩 **D12 أ:** اختبارات الـ PII بتقرا `patterns.json` و`cases.json` من مكانهم الأصلي في الريبو (بالصعود من مجلد الاختبار)، بدون نسخ. المسار مؤقت (`data-engineering/contracts/pii/`، بيتحسم مع TD-AI-02).
- 🟩 **D13 أ:** Production يرفض يبدأ لو الـ patterns ناقصة أو غير صالحة. باقي البيئات تبدأ، وأي `Scrub` يرمي `ScrubFailedException` (fail-closed).
- 🟩 **D14 أ:** pattern بميزة ممنوعة في `NonBacktracking` = فشل تحميل برسالة فيها الـ `id` وتصنيف بس (من غير نص الـ regex)، ولا نعدّل الـ pattern من عندنا (`CHG` لـ DE).
- 🟩 **D15:** سياسة تداخل المطابقات = BD-90 (دمج متعدّي، placeholder أول مطابقة، حدود الـ span على الأصل، zero-length ممنوع).
- 🟩 **Q1:** `offset map` = `int[]` بطول `Text.Length + 1` على مستوى UTF-16. **Q2:** `patternIds` في `cases.json` = metadata بس. **Q3:** تحميل صارم (مفاتيح غريبة، ids مكررة، replacement خارج القايمة، `normalization` بنفس الترتيب = رفض).
- 🟩 **Q5 ب / Q6 أ:** الفحص في `PiiStartupExtensions.ValidatePiiPatterns()` قبل الـ migrations، والـ provider بيحمّل في الـ constructor (singleton).
- 🟩 **Q9 ب / Q10 أ / Q11 أ:** بوابة الـ parity في `backend-ci.yml` (مفيش Backend 2): `PiiParityTests` بيكتب نتايج .NET، وخطوة Python بتقارن `actual` حرفيًا، وأي تعديل في `data-engineering/contracts/pii/` أو `data-engineering/pii/` بيشغّل الـ CI.
- 🟩 **Q12 أ:** لوج البدء = `patternsVersion` (أو `errorCode` لو فشل)، من غير أي regex أو محتوى.
- 🟩 **UTF-16 (P6، patterns 1.1.0):** العدّ بـ UTF-16 units في Python و.NET.
- 🟩 **Partial Redaction Guard (P6):** على الـ merged span، لو أول حرف بعده في النص المطبّع مش فاصل معتمد (space/tab/NBSP/LF/CR/`، . ; : ! ؟ , ?`/نهاية النص) = `ScrubFailedException`. النطاق 7 patterns: `token_labeled` `password_labeled` `session_labeled` `secret_labeled` `id_labeled` `account_labeled` `card_labeled`. المستثنى: `address_labeled` (بعد توسيعها لـ `[^\n]*`) و`email` و`phone_*` و`token_jwt`. حالات الفشل في Python unit tests وفي .NET، مش في `cases.json`.
- 🟩 **النقل لـ G7:** `DedupKeyService` و`DomainExtractor` (بيتستخدموا في معاملة الإكمال مع الـ Ledger والـ facts، وPSL مرتبط بـ X-11).
- 🟩 **الحالة الرسمية:** `C-DE-01..07` وBD-90..95 **معتمدين في X-13** (2026-12-26). X-12 لسه مفتوح ومستقل.

## 3.2) قرارات G6 — البلاغات

- 🟩 **D16 أ:** روابط لقطة البلاغ تتقلّص للـ host بس (`Uri.IdnHost`، حروف صغيرة، من غير تكرار، وغير القابل للقراءة يتساب). من غير PSL (الـ PSL في G7).
- 🟩 **D17 أ:** فئة المراجع تغلب فئة اللقطة، وإلا فئة اللقطة، وإلا `400`.
- 🟩 **D18-1 أ:** أي بلاغ من `scanId` يتقص بعد الـ scrub عند 4000 code point من غير خطأ، ومن غير ما يقسم placeholder أو surrogate pair.
- 🟩 **D18-2 أ:** بلاغ على صورة الـ OCR بتاعها فاضي = `409 conflict` (من غير كود جديد).
- 🟩 **D20 أ:** الفهرس الفريد المفلتر بشرط `UserId IS NOT NULL AND ScanId IS NOT NULL`.
- 🟩 **P2-1 أ:** حد النص المباشر (10..4000 code point) يتقاس بعد `Trim` وقبل الـ scrub. ولو الـ scrub طوّله فوق 4000 يتقص زي D18-1.
- 🟩 **P2-2 أ:** الملاحظة تتقاس قبل الـ scrub (UTF-16، حد 500)، ولو طولت بعده تتقص من غير ما تقسم placeholder.
- 🟩 **P2-3 أ:** `Reject` بيتجاهل `category` و`note` (والملاحظة ما تعدّيش على الـ scrub).
- 🟩 **P2-4 أ:** `text` الفاضي مع `scanId` يعتبر مش موجود.
- 🟩 **P4-1 أ:** `Accept` لبلاغ من غير فئة (لا من المراجع ولا من اللقطة) = `400` على الحقل `category` برسالة `validation.review.category_required`.
- 🟩 **D19 أ:** `service.key_failed` بـ `ActorId = Guid.Empty` و`TargetType = "internal"`، وصف واحد على الأكتر في الدقيقة لكل IP (العدّاد في الذاكرة).
- 🟩 **P5-1 أ:** `X-Pending-Count` = عدد المستني بعد الدفعة اللي رجعت.
- 🟩 **P5-2 أ:** `Discarded` لبلاغ موجود ومش `Accepted/Pending` = `409` من غير حذف. بلاغ غير موجود = `204`.
- 🟩 **P5-3 أ:** `limit` برّه 1..500 = `400 validation_error`.
- 🟩 **P5-4:** المسارات الداخلية بترفض كل الطلبات لو المفتاح فاضي أو مساوي لمفتاح الـ AI.
- 🟩 **D21 أ:** `deletedCounts.devices = 0` لحد G8.
- 🟩 **P6-1 أ:** `DELETE /api/users/me/data` لدور `User` بس، وفحص آخر Admin جوه الخدمة.
- 🟩 **P6-2 أ:** `deletedCounts.sessions` = عدد الـ sessions النشطة المختلفة.
- 🟩 **P6-3 أ:** الفحوصات بتتمسح مباشرة جوه معاملة الحذف الواحدة من غير `IScanCanceller`، والملفات المؤقتة بعد الـ commit.

---

## 3.3) قرارات G7 — الاتجاهات وDocker

- 🟩 **D22 أ:** ‏`Nager.PublicSuffix` 3.3.0 مع ملف PSL محلي (`Infrastructure/Data/public_suffix_list.dat`).
- 🟩 **D23 أ:** Production ما يبدأش لو مفاتيح الاتجاهات ناقصة أو ضعيفة.
- 🟩 **D24 أ:** `Domain = null` لو مفيش registrable domain.
- 🟩 **D25 أ:** سكربتات `db/init` اتكتبت واتختبرت في G7، وتشغيلها الآلي في G9.
- 🟩 **D26 أ:** صورة التشغيل `aspnet:8.0`.
- 🟩 **D27 أ:** ‏`HEALTHCHECK` في Compose (G9)، مش في الـ `Dockerfile`.
- 🟩 **D28 أ:** ملفات الـ PII تتركب read-only في `/app/contracts/pii`، و`RASID_TEMP_DIR=/app/tmp`.
- 🟩 **D29 أ:** job للـ Docker في الـ CI من غير push.
- 🟩 **D30 أ:** ‏`backend/README.md` بالعربي والأوامر إنجليزي.
- 🟩 **D31 أ:** حذف Admin جوه معاملة `Serializable` عشان ما يتمسحش آخر Admin.
- 🟩 **D32 أ:** القسم الخاص في الـ PSL محسوب.
- 🟩 **D33 أ:** ‏`scanId` بصيغة `D` في رسالة الـ HMAC.
- 🟩 **D34 أ:** سر الـ HMAC 32 حرف على الأقل (نص UTF-8).
- 🟩 **D35 أ:** في Development التطبيق بيقوم من غير مفاتيح، وإكمال الفحص بيفشل.
- 🟩 **D36 أ:** فحص `Link` من غير registrable domain = `null`.
- 🟩 **D37 أ:** سكربتات `db/init` بتاخد متغيرات `sqlcmd` (`DatabaseName`، `PipelinesPassword`).
- 🟩 **D38 أ:** السكربتات آمنة لو اتشغلت تاني.
- 🟩 **D39 أ:** ‏`GRANT` بس، من غير `DENY` صريح.
- 🟩 **D40 أ:** ‏`byDay` فيها الأيام اللي ليها بيانات بس.
- 🟩 **D41 أ:** ‏`from` أو `to` الناقص بيتحسب من التاني.
- 🟩 **D42 أ:** الـ build context هو `backend/`.
- 🟩 **D43 أ:** tag عائم `8.0`.
- 🟩 **D44 أ:** job الـ Docker بيشتغل دايمًا، وبيبني بس لما مدخلات الصورة تتغير.
- 🟩 **D45 أ:** الـ CI بيشغّل الصورة كمان ويفحص المستخدم وملفات الـ PII و`/health/live`.
- 🟩 **D46 أ:** ‏`smoke.ps1 -Trends`.

---

## 3.4) قرارات G8 — الإدارة وجودة الموديل والتنبيهات

> الأرقام هنا ليها البادئة `G8-` عشان `D47` و`D48` مستخدمين كمان في خطة G7.

- 🟩 **G8-D47 أ:** كل الإرسال خلف `IPushSender`، والإرسال الحقيقي يتجرب لما حساب Firebase يتوفر.
- 🟩 **G8-D48 أ:** إعدادات FCM ناقصة: التطبيق يقوم بـ warning والـ push متوقف.
- 🟩 **G8-D49 أ:** التنبيه المنتهي ما يتبعتش ويتعلّم إنه اتعامل معاه. وكمان اللي عدّى على بدايته 24 ساعة.
- 🟩 **G8-D50 أ:** at-most-once: حجز `PushSentAt` قبل الإرسال.
- 🟩 **G8-D51 أ:** `JsonSchema.Net` 8.0.5، مع التحقق من `format`.
- 🟩 **G8-D52 أ:** الـ schema embedded resource مع test إنه مطابق لـ `ai/contracts`.
- 🟩 **G8-D53 أ:** `Serializable` لأي تغيير بيشيل دور Admin، مع نفس retry بتاع D31.
- 🟩 **G8-D54 أ:** `from/to` في سجل التدقيق أيام UTC شاملة.
- 🟩 المستخدمين: الأحدث أولًا، ونفس الدور = `200` من غير تغيير أو audit.
- 🟩 `action` غير معروف في سجل التدقيق = `400`.
- 🟩 `POST model-quality` الناجح بيرجّع التقرير نفسه.
- 🟩 التنبيهات: المجدول `404`، و`endsAt` في الماضي `400`، والتاريخ من غير `Z` أو offset `400`، و`description` مطلوب.
- 🟩 الأجهزة: `logout` بـ `deviceId` بيمسح جهاز المستخدم نفسه، وإعادة التسجيل `201` بنفس `id`، ومن غير حد لعدد الأجهزة.
- 🟩 كل التواريخ في الردود UTC بـ `Z`.
- 🟩 `FirebaseAdmin` 3.5.0: من 3.6.0 الـ registration tokens بقت deprecated لصالح FIDs، والانتقال ليها محتاج `CHG`.

---

## 3.5) قرارات G9 — المرحلة A (MonsterASP المجاني)

- 🟩 **D55 أ:** عدادات الـ rate limit في الذاكرة بـ `Microsoft.AspNetCore.RateLimiting`.
- 🟩 **D56 أ:** ‏`ForwardedHeaders` من شبكات معروفة بس (`ForwardedHeaders:KnownNetworks`). مقفول على MonsterASP لأن مفيش proxy.
- 🟩 **A1:** ‏refresh لكل IP، وlogin وregister كل واحد بعداده، وطلب الإلغاء مش داخل حدود الفحص، والصور بتتحسب ضمن حدود الفحص، والطلبات الفاشلة بتتحسب.
- 🟩 **D57 أ:** ‏snapshot للمستندين (`v1` و`internal`) في `backend/openapi/`، وأي تغيير محتاج رفع `info.version`.
- 🟩 **D58 أ:** الـ migrations عند بدء التطبيق.
- 🟩 **D61 أ:** الأسرار متغيرات بيئة من لوحة التحكم.
- 🟩 **D63:** ‏`rasid-ai` على Vercel بوضع `offline-bilingual-draft`.
- 🟩 **D64 أ:** أول Admin بتشغيلة واحدة في `Staging` وبعدها `Production`.
- 🟩 **D65 أ:** النشر بـ Web Deploy (`backend/tools/deploy-monster.ps1`).
- 🟩 **A4:** حد الصور على الاستضافة `Image__MaxBytes=4194304`، ورسالة `file_too_large` من غير رقم، وSwagger مفتوح مؤقتًا، والتشغيل في `docs/backend/RUNBOOK.md`.
- ⬜ **المرحلة B (VPS):** مؤجلة، ومعاها D59 وD60 وD62.

---

## 4) الحزم (NuGet) و`Program.cs`

|     | الحزمة                                                                | الاستخدام                                                      |
| --- | --------------------------------------------------------------------- | -------------------------------------------------------------- |
| 🟩  | `Microsoft.EntityFrameworkCore.SqlServer` + `.Design`                 | الاتصال بـ SQL Server والـ Migrations                          |
| 🟩  | `Microsoft.AspNetCore.Authentication.JwtBearer`                       | المصادقة بـ JWT (HS256)                                        |
| 🟩  | `FluentValidation` + `FluentValidation.DependencyInjectionExtensions` | التحقق من المدخلات                                             |
| 🟩  | `Serilog.AspNetCore`                                                  | السجلات (Logging) بـ allowlist للحقول                          |
| 🟩  | `Swashbuckle.AspNetCore`                                              | وثيقتين: `v1` للعملاء و`internal`                              |
| 🟩  | `FirebaseAdmin` 3.5.0                                                       | Push لأندرويد (FCM)                                            |
| 🟩  | بدون مكتبة: parser خاص (D8)                                           | قراءة header الصورة فقط، من غير decode (X-11 للصور اتقفل)      |
| ⬜  | مكتبة Public Suffix List مثل `Nager.PublicSuffix`                     | استخراج النطاق المسجّل (**X-11: تحقق من الترخيص**)             |
| 🟩  | `Microsoft.AspNetCore.RateLimiting` (مدمجة)                           | Rate limiting                                                  |
| 🟩  | `xunit` + `Testcontainers.MsSql` + `Microsoft.AspNetCore.Mvc.Testing` | الاختبارات                                                     |
| ⬜  | `WireMock.Net`                                                        | AI stub في الاختبارات                                          |
| 🟩  | `JsonSchema.Net` 8.0.5 (MIT)                                | Contract tests وتقرير الجودة                                   |

```csharp
// Program.cs (مختصر)
builder.Host.UseSerilog((ctx, cfg) => cfg.ConfigureRasidLogging(ctx.Configuration));   // allowlist
builder.Services.AddApplication(builder.Configuration);
builder.Services.AddInfrastructure(builder.Configuration);                               // DbContext + AiGateway + Scrubber + ...
builder.Services.AddAuthentication(JwtBearerDefaults.AuthenticationScheme)
    .AddJwtBearer(/* HS256 + issuer/audience */)
    .AddScheme<AuthenticationSchemeOptions, ServiceKeyAuthHandler>("ServiceKey", null);
builder.Services.AddRasidAuthorization();                                                // policies من Permissions
builder.Services.AddRasidRateLimiting(builder.Configuration);
builder.Services.AddRasidSwagger();                                                      // v1 + internal
builder.Services.AddCors(/* RASID_CORS_ORIGINS */);
builder.Services.AddHostedService<ScanWorker>();
builder.Services.AddHostedService<ScanSweeper>();
builder.Services.AddHostedService<JobScavenger>();
builder.Services.AddHostedService<AlertPublisher>();
builder.Services.AddHostedService<AiHealthProbe>();
...
app.UseMiddleware<ExceptionHandlingMiddleware>();
app.UseCors(); app.UseAuthentication(); app.UseAuthorization(); app.UseRateLimiter();
app.MapControllers();
app.MapHealthChecks("/health/live"); /* + /health/ready (DB + migrations) */
await app.MigrateAndSeedAsync();                                                          // + fail-fast لو patterns.json ناقص في Production
```

- 🟩 ضبط `Program.cs` (DI للطبقات، JWT، Authorization Policies، Serilog، Swagger بوثيقتين).
- ⬜ ضبط `Program.cs` (ServiceKey، Rate Limiting، Hosted Services الخمسة). **G3:** اتسجّل ScanWorker وScanSweeper وAiHealthProbe بإعداد `Workers:Enabled` (الافتراضي true).

---

## 5) الـ Enums

كلها تُخزَّن نصوصًا وتُرسل بالاسم.

- 🟩 `UserRole` — User، Reviewer، Admin
- 🟩 `UserStatus` — Active، Disabled (في v1 دايمًا Active)
- 🟩 `InputType` — Text، Link، Image
- 🟩 `ScanStatus` — Pending، Processing، Completed، Failed، Cancelled
- 🟩 `JobState` — Queued، Running، Completed، Failed، Cancelled
- 🟩 `Verdict` — Safe، Suspicious، Dangerous، Unsure
- 🟩 `Category` — Scam، Misinformation، Normal (و`null` مسموح فقط مع `Verdict = Unsure`)
- 🟩 `AgentStatus` — Pending، Running، Succeeded، Failed، Skipped
- 🟩 `SourceType` — ThreatFeed، FactCheck، KnowledgeBase، UserReports، ModelAnalysis
- 🟩 `ReportStatus` — PendingReview، Accepted، Rejected
- 🟩 `IngestionState` — None، Pending، Ingested
- 🟩 `ReviewAction` — Accept، Reject
- ⬜ `TestSetName` — Open، Egy
- 🟩 `DevicePlatform` — Android

---

## 6) الـ Entities والجداول (16)

> الأعمدة والأنواع والقيود الكاملة. التواريخ `datetime2` UTC. المعرفات `uniqueidentifier` إلا لو مكتوب غير كده. السكريبت الكامل في ملحق الـ DDL.

### 6.1 المستخدمون والمصادقة

#### 🟩 Users

| العمود       | النوع            | القيود               | ملاحظات                                       |
| ------------ | ---------------- | -------------------- | --------------------------------------------- |
| Id           | uniqueidentifier | PK                   |                                               |
| Email        | nvarchar(256)    | NN, UQ               | بيتطبّع lowercase قبل الحفظ والمقارنة         |
| DisplayName  | nvarchar(60)     | NN                   | من `register`، بيتخزن ولا يرجع في ردود v1     |
| PasswordHash | nvarchar(500)    | NN                   | ناتج `PasswordHasher`                         |
| Role         | nvarchar(20)     | NN, default `User`   | `User` / `Reviewer` / `Admin`                 |
| Status       | nvarchar(20)     | NN, default `Active` | `Active` / `Disabled` (في v1 دايمًا `Active`) |
| CreatedAt    | datetime2        | NN                   |                                               |
| UpdatedAt    | datetime2        | NULL                 | بيتحدث عند تغيير الدور                        |

#### 🟩 RefreshTokens

| العمود                | النوع            | القيود                 | ملاحظات                               |
| --------------------- | ---------------- | ---------------------- | ------------------------------------- |
| Id                    | uniqueidentifier | PK                     |                                       |
| UserId                | uniqueidentifier | NN, FK→Users (Cascade) |                                       |
| SessionId             | uniqueidentifier | NN, Index              | كل عائلة تدوير لها نفس الـ SessionId  |
| TokenHash             | char(64)         | NN, UQ                 | SHA-256 hex، لا يُخزَّن الرمز نفسه    |
| DeviceId              | uniqueidentifier | NULL                   | بدون FK (مرجع اختياري لجهاز الـ Push) |
| CreatedAt / ExpiresAt | datetime2        | NN                     | الصلاحية 30 يوم                       |
| RevokedAt             | datetime2        | NULL                   | concurrency token                     |
| ReplacedById          | uniqueidentifier | NULL                   | الرمز اللي حلّ محله عند التدوير       |

### 6.2 الفحوص

#### 🟩 Scans

| العمود      | النوع            | القيود                 | ملاحظات                                                                                       |
| ----------- | ---------------- | ---------------------- | --------------------------------------------------------------------------------------------- |
| Id          | uniqueidentifier | PK                     | معرّف الفحص (opaque)                                                                          |
| UserId      | uniqueidentifier | NN, FK→Users (Cascade) |                                                                                               |
| InputType   | nvarchar(10)     | NN                     | `Text` / `Link` / `Image`                                                                     |
| Status      | nvarchar(20)     | NN                     | `Pending` / `Processing` / `Completed` / `Failed` / `Cancelled`                               |
| Content     | nvarchar(max)    | NULL                   | نص أو رابط. يتصفّر عند `Failed`/`Cancelled`، ويتحذف مع الفحص                                  |
| TempFileRef | nvarchar(100)    | NULL                   | مرجع ملف الصورة المؤقت في `api-tmp`                                                           |
| DeadlineAt  | datetime2        | NN                     | `CreatedAt` + 28s (نص/رابط) أو 85s (صورة)                                                     |
| ErrorCode   | nvarchar(40)     | NULL                   | `ai_timeout` / `ai_unavailable` / `pii_scrub_failed` / `image_unsupported` / `internal_error` |
| CreatedAt   | datetime2        | NN                     |                                                                                               |
| CompletedAt | datetime2        | NULL                   |                                                                                               |

#### 🟩 ScanResults

| العمود        | النوع            | القيود                 | ملاحظات                                              |
| ------------- | ---------------- | ---------------------- | ---------------------------------------------------- |
| ScanId        | uniqueidentifier | PK, FK→Scans (Cascade) | علاقة واحد لواحد                                     |
| Verdict       | nvarchar(20)     | NN                     |                                                      |
| Category      | nvarchar(20)     | NULL                   | `CHECK (Category IS NOT NULL OR Verdict = 'Unsure')` |
| Confidence    | decimal(5,4)     | NN                     | من 0 إلى 1                                           |
| SummaryJson   | nvarchar(max)    | NN                     | خريطة لغة ← نص (JSON)، ≤ 280 حرف لكل لغة (CHG-10)    |
| ReasonsJson   | nvarchar(max)    | NN                     | ≤ 5 عناصر                                            |
| ExtractedJson | nvarchar(max)    | NN                     | `claims/links/phones/entities`                       |
| AgentsJson    | nvarchar(max)    | NN                     | حالة الوكلاء الأربعة                                 |
| OcrText       | nvarchar(max)    | NULL                   | داخلي، لا يُعاد للعميل ولا يُسجَّل، ≤ 20,000 حرف     |

#### 🟩 Evidence

| العمود  | النوع            | القيود                 | ملاحظات                                                                        |
| ------- | ---------------- | ---------------------- | ------------------------------------------------------------------------------ |
| Id      | uniqueidentifier | PK                     |                                                                                |
| ScanId  | uniqueidentifier | NN, FK→Scans (Cascade) | Index                                                                          |
| Type    | nvarchar(20)     | NN                     | `ThreatFeed` / `FactCheck` / `KnowledgeBase` / `UserReports` / `ModelAnalysis` |
| Title   | nvarchar(300)    | NN                     |                                                                                |
| Url     | nvarchar(2048)   | NULL                   | إلزامي لـ `ThreatFeed`، و`null` لـ `ModelAnalysis` و`UserReports`              |
| Ordinal | int              | NN                     | ترتيب العرض (≤ 8 مصادر)                                                        |

#### 🟩 ScanJobs

| العمود                | النوع            | القيود                     | ملاحظات                                                     |
| --------------------- | ---------------- | -------------------------- | ----------------------------------------------------------- |
| Id                    | uniqueidentifier | PK                         |                                                             |
| ScanId                | uniqueidentifier | NN, UQ, FK→Scans (Cascade) | Job واحد لكل فحص                                            |
| State                 | nvarchar(20)     | NN                         | `Queued` / `Running` / `Completed` / `Failed` / `Cancelled` |
| AttemptCount          | int              | NN, default 0              | الحد الأقصى 2                                               |
| NextAttemptAt         | datetime2        | NN                         | يُستخدم في الـ claim وbackoff 2 ثانية                       |
| LeaseUntil            | datetime2        | NULL                       | lease 30s، heartbeat كل 10s                                 |
| WorkerId              | nvarchar(64)     | NULL                       |                                                             |
| LastErrorCode         | nvarchar(40)     | NULL                       |                                                             |
| TempFileRef           | nvarchar(100)    | NULL                       | نفس قيمة `Scans.TempFileRef`، ويتصفّر معها                  |
| CreatedAt / UpdatedAt | datetime2        | NN                         |                                                             |

### 6.3 البلاغات والمراجعة

#### 🟩 Reports

| العمود               | النوع            | القيود                    | ملاحظات                                      |
| -------------------- | ---------------- | ------------------------- | -------------------------------------------- |
| Id                   | uniqueidentifier | PK                        | = `reportId` المستقر مع الـ DE               |
| UserId               | uniqueidentifier | NULL, FK→Users (Restrict) | يتصفّر عند `Ingested`                        |
| ScanId               | uniqueidentifier | NULL, FK→Scans (SetNull)  | مرجع داخلي، حذف الفحص لا يمسح البلاغ         |
| Status               | nvarchar(20)     | NN                        | `PendingReview` / `Accepted` / `Rejected`    |
| CleanedText          | nvarchar(max)    | NULL                      | بعد الـ scrub. يتحذف مع `Reject`             |
| Category             | nvarchar(20)     | NULL                      | من اللقطة أو من المراجع. يتحذف مع `Reject`   |
| AnalysisSnapshotJson | nvarchar(max)    | NULL                      | لقطة بقائمة سماح، تتحذف بعد القرار           |
| ConsentGiven         | bit              | NN                        | لازم `1`                                     |
| IngestionState       | nvarchar(20)     | NN, default `None`        | `None` / `Pending` / `Ingested`              |
| DatasetVersion       | nvarchar(64)     | NULL                      | `[A-Za-z0-9._-]{1,64}`                       |
| ReviewNote           | nvarchar(500)    | NULL                      | بعد scrub، يتحذف مع `Reject` وبعد `Ingested` |
| CreatedAt            | datetime2        | NN                        |                                              |
| ReviewedAt           | datetime2        | NULL                      | وترتيب FIFO للـ DE بيعتمد عليه               |
| ReviewedBy           | uniqueidentifier | NULL                      | بدون FK                                      |
| RowVersion           | rowversion       | NN                        | لمنع مراجعتين متزامنتين (`409`)              |

#### 🟩 ReviewDecisions

| العمود     | النوع            | القيود                   | ملاحظات                           |
| ---------- | ---------------- | ------------------------ | --------------------------------- |
| Id         | uniqueidentifier | PK                       |                                   |
| ReportId   | uniqueidentifier | NN, FK→Reports (Cascade) | `Discarded` بيحذف البلاغ وقراراته |
| ReviewerId | uniqueidentifier | NN                       | بدون FK                           |
| Decision   | nvarchar(10)     | NN                       | `Accept` / `Reject`               |
| DecidedAt  | datetime2        | NN                       | **بدون نص ولا ملاحظة**            |

### 6.4 الأجهزة والتنبيهات والتدقيق والجودة

#### 🟩 Devices

| العمود       | النوع            | القيود                 | ملاحظات                                                                                                 |
| ------------ | ---------------- | ---------------------- | ------------------------------------------------------------------------------------------------------- |
| Id           | uniqueidentifier | PK                     |                                                                                                         |
| UserId       | uniqueidentifier | NN, FK→Users (Cascade) |                                                                                                         |
| Platform     | nvarchar(10)     | NN                     | `Android`                                                                                               |
| Token        | nvarchar(450)    | NN, UQ                 | رمز FCM (~160–250 حرف). نفس الـ token لمستخدم تاني = ينتقل للمستخدم الجديد. الحد 450 عشان الفهرس الفريد |
| RegisteredAt | datetime2        | NN                     |                                                                                                         |

#### 🟩 Alerts

| العمود      | النوع            | القيود | ملاحظات               |
| ----------- | ---------------- | ------ | --------------------- |
| Id          | uniqueidentifier | PK     |                       |
| Title       | nvarchar(120)    | NN     | 3–120                 |
| Description | nvarchar(2000)   | NN     |                       |
| StartsAt    | datetime2        | NN     | الافتراضي وقت الإنشاء |
| EndsAt      | datetime2        | NULL   | `≥ StartsAt`          |
| CreatedAt   | datetime2        | NN     |                       |
| CreatedBy   | uniqueidentifier | NN     | بدون FK               |
| PushSentAt  | datetime2        | NULL   | بيتحط بعد الإرسال     |
| DeletedAt   | datetime2        | NULL   | حذف منطقي (CHG-02)    |

#### 🟩 AuditLogs

| العمود     | النوع            | القيود    | ملاحظات                                                                                                                                                  |
| ---------- | ---------------- | --------- | -------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Id         | uniqueidentifier | PK        |                                                                                                                                                          |
| ActorId    | uniqueidentifier | NN        | **بدون FK** (حذف المستخدم ما يكسرش الـ audit)                                                                                                            |
| Action     | nvarchar(50)     | NN, Index | `role.change` / `report.review` / `alert.create` / `alert.delete` / `quality.publish` / `user.delete_data` / `auth.refresh_reuse` / `service.key_failed` |
| TargetType | nvarchar(50)     | NULL      |                                                                                                                                                          |
| TargetId   | nvarchar(100)    | NULL      | معرّف opaque بدون محتوى                                                                                                                                  |
| CreatedAt  | datetime2        | NN        | Index                                                                                                                                                    |

#### 🟩 ModelQualityReports

| العمود                    | النوع            | القيود | ملاحظات                                  |
| ------------------------- | ---------------- | ------ | ---------------------------------------- |
| Id                        | uniqueidentifier | PK     |                                          |
| ModelVersion              | nvarchar(100)    | NN     | `rasid-YYYYMMDD-<shortsha>-rN`           |
| TestSetVersion            | nvarchar(100)    | NN     | UQ مع `ModelVersion`                     |
| TestSetName               | nvarchar(10)     | NN     | `Open` / `Egy`                           |
| SchemaVersion             | int              | NN     | `reportSchemaVersion` = 1                |
| ReportJson                | nvarchar(max)    | NN     | التقرير كما هو بعد التحقق من JSON Schema |
| EvaluatedAt / PublishedAt | datetime2        | NN     |                                          |
| PublishedBy               | uniqueidentifier | NN     | بدون FK                                  |

"الأحدث" = أكبر `EvaluatedAt` لكل `TestSetName`.

### 6.5 الاتجاهات

#### 🟩 TrendIngestionLedger

| العمود      | النوع        | القيود       | ملاحظات                                                  |
| ----------- | ------------ | ------------ | -------------------------------------------------------- |
| Id          | bigint       | PK, identity |                                                          |
| KeyVersion  | nvarchar(10) | NN           | `v1`، `v2` ...                                           |
| DedupKey    | char(64)     | NN           | `HMAC_SHA256(secret[v], UTF8(v + ":" + scanId))` hex     |
| CommittedAt | datetime2    | NN           | **UQ (KeyVersion, DedupKey)**، بلا `userId` ولا `scanId` |

#### 🟩 ScanTrendFacts

| العمود   | النوع        | القيود       | ملاحظات                                                                         |
| -------- | ------------ | ------------ | ------------------------------------------------------------------------------- |
| Id       | bigint       | PK, identity |                                                                                 |
| Day      | date         | NN, Index    | تاريخ UTC لـ `CompletedAt`                                                      |
| Category | nvarchar(20) | NULL         | `null` فقط مع `Unsure`                                                          |
| Verdict  | nvarchar(20) | NN           |                                                                                 |
| Domain   | varchar(253) | NULL         | punycode ASCII lowercase. للقراءة فقط عند الـ DE، وما فيش `userId` ولا `scanId` |

#### 🟩 TrendDailyCategoryCounts

| العمود   | النوع        | القيود       | ملاحظات                             |
| -------- | ------------ | ------------ | ----------------------------------- |
| Id       | bigint       | PK, identity | يكتبه الـ DE                        |
| Day      | date         | NN           | **UQ (Day, Category)**              |
| Category | nvarchar(20) | NULL         | `NULL` = غير مصنف (صف واحد لكل يوم) |
| Count    | int          | NN, `>= 0`   |                                     |

#### 🟩 TrendDailyDomainCounts

| العمود | النوع        | القيود       | ملاحظات                                              |
| ------ | ------------ | ------------ | ---------------------------------------------------- |
| Id     | bigint       | PK, identity | يكتبه الـ DE                                         |
| Day    | date         | NN           | **UQ (Day, Domain)**                                 |
| Domain | varchar(253) | NN           |                                                      |
| Count  | int          | NN, `> 0`    | `Suspicious` و`Dangerous` فقط بعد استبعاد shorteners |

### 6.6 العلاقات

|     | من      | إلى                | النوع                 | عند الحذف                              |
| --- | ------- | ------------------ | --------------------- | -------------------------------------- |
| 🟩  | Users   | Scans              | واحد لمتعدد           | Cascade                                |
| 🟩  | Users   | RefreshTokens      | واحد لمتعدد           | Cascade                                |
| 🟩  | Users   | Devices            | واحد لمتعدد           | Cascade                                |
| 🟩  | Users   | Reports            | واحد لمتعدد (اختياري) | Restrict (الحذف بقواعد قسم 8.4 صراحةً) |
| 🟩  | Scans   | ScanResults        | واحد لواحد            | Cascade                                |
| 🟩  | Scans   | Evidence           | واحد لمتعدد           | Cascade                                |
| 🟩  | Scans   | ScanJobs           | واحد لواحد            | Cascade                                |
| 🟩  | Scans   | Reports (`ScanId`) | واحد لمتعدد (اختياري) | **SetNull**                            |
| 🟩  | Reports | ReviewDecisions    | واحد لمتعدد           | Cascade                                |

> `AuditLogs.ActorId` و`ReviewDecisions.ReviewerId` و`Reports.ReviewedBy` و`Alerts.CreatedBy` و`ModelQualityReports.PublishedBy` **بدون FK** عمدًا.

### 6.7 الفهارس المهمة

- 🟩 `Users(Email)` فريد.
- 🟩 `RefreshTokens(TokenHash)` فريد، و`RefreshTokens(UserId, SessionId)`.
- 🟩 `Scans(UserId, CreatedAt DESC)` للسجل، و`Scans(Status, DeadlineAt)` للـ sweeper.
- 🟩 `ScanJobs(State, NextAttemptAt)` للـ claim، و`ScanJobs(ScanId)` فريد.
- 🟩 `Reports(UserId, ScanId)` **فريد مفلتر** `WHERE UserId IS NOT NULL AND ScanId IS NOT NULL`، و`Reports(Status, IngestionState, ReviewedAt)` لـ FIFO.
- 🟩 `Devices(Token)` فريد.
- 🟩 `AuditLogs(Action, CreatedAt DESC)`.
- 🟩 `ModelQualityReports(ModelVersion, TestSetVersion)` فريد، و`(TestSetName, EvaluatedAt DESC)`.
- 🟩 `TrendIngestionLedger(KeyVersion, DedupKey)` فريد.
- 🟩 `ScanTrendFacts(Day) INCLUDE (Category, Verdict, Domain)`.
- 🟩 `TrendDailyCategoryCounts(Day, Category)` فريد، و`TrendDailyDomainCounts(Day, Domain)` فريد.

### 6.8 `AppDbContext` والـ Configurations

- ⬜ تسجيل الـ 16 `DbSet` وتطبيق الـ Configurations عبر `ApplyConfigurationsFromAssembly`.
- 🟩 تحويل كل الـ Enums لنصوص `HasConversion<string>()` بأطوال القسم 6. (للموجود)
- 🟩 Global Query Filter: `Alerts.DeletedAt == null`.
- 🟩 `RowVersion` على `Reports` (`IsRowVersion()`).
- 🟩 التعامل مع `DbUpdateConcurrencyException` على `Reports` كـ `409 conflict`.
- 🟩 الـ Check Constraints: `Users.Role` و`Users.Status`.
- ⬜ الـ Check Constraints: `Scans.Status` و`Scans.InputType` و`ScanJobs.State` و`Reports.Status` و`Reports.IngestionState` و`ScanResults` (`Category`/`Verdict`) و`Trend*Counts.Count`.
- ⬜ `CreatedAt` و`UpdatedAt` من `IClock` في `SaveChangesAsync`.
- ⬜ حقول `decimal(5,4)` لـ `Confidence`.
- ⬜ جداول الاتجاهات الثلاثة مملوكة لـ Backend 1 من ناحية الـ migrations، وصلاحيات الكتابة عليها للـ DE بس (BD-57).
- 🟩 `00-rcsi.sql` و`01-pipelines-login.sql` في `db/init` (مش داخل الـ migrations).

---

## 7) الواجهات والخدمات (Interfaces & Services)

#### ⬜ `IAppDbContext` — Application/Interfaces

- ⬜ `DbSet<T>` لكل الـ 16 Entity
- 🟩 `SaveChangesAsync(ct)`
- 🟩 `BeginTransactionAsync(ct)` (للإكمال والحذف وتغيير حالة البلاغ)
- 🟩 `Database` (للـ raw SQL في `ScanJobClaimer`)

#### 🟩 `ICurrentUser` — Api/Services

- 🟩 `UserId` و`Role` و`IsAuthenticated` من الـ JWT Claims
- 🟩 `IsReviewer` / `IsAdmin` (بدون وراثة)

#### 🟩 `IClock` — Infrastructure

- 🟩 `UtcNow` (لتسهيل الاختبارات)

#### 🟩 `ITokenService` — Infrastructure

- 🟩 `CreateAccessToken(User, sessionId)` (HS256، 15 دقيقة، claims: `sub` و`role` و`sid` و`jti`)
- 🟩 `GenerateRefreshToken()` (256 bit عشوائي)
- 🟩 `Hash(token)` (SHA-256 hex)

#### 🟩 `IPasswordService` — Infrastructure

- 🟩 `Hash(password)` / `Verify(hash, password)`

#### 🟩 `IAuthService` — Application

- 🟩 `RegisterAsync(RegisterRequest)` (email فريد وlowercase، `409 conflict` لو مكرر)
- 🟩 `LoginAsync(LoginRequest)` (رسالة موحدة `401 unauthorized` عند الغلط)
- 🟩 `RefreshAsync(refreshToken)` (تدوير + كشف إعادة الاستخدام: إبطال كل جلسات المستخدم + `auth.refresh_reuse`)
- 🟩 `LogoutAsync(refreshToken, deviceId?)` (إبطال الجلسة وحذف الجهاز)
- 🟩 `GetMeAsync()`

#### 🟩 `IScanService` — Application

- 🟩 `CreateAsync(CreateScanRequest)` (نص/رابط: يكتب `Scans` + `ScanJobs` في معاملة ← `202`)
- 🟩 `CreateImageAsync(file)` (يتحقق من الصورة قبل إنشاء أي شيء، ثم temp + Scan + Job)
- 🟩 `GetAsync(id)` (مالك فقط، `404` لغيره)
- 🟩 `ListAsync(page, pageSize)` (بدون `Cancelled`)
- 🟩 `DeleteAsync(id)` (يلغي الـ Job ثم يحذف الصف والملف)
- 🟩 `CancelAsync(id)` (قسم 6.4 في الـ Spec)

#### 🟩 `IScanJobClaimer` — Infrastructure

- 🟩 `ClaimNextAsync(workerId)` (claim ذري `UPDLOCK, READPAST` + يحول الـ Scan لـ `Processing`)
- 🟩 `HeartbeatAsync(jobId, workerId)` (يمدّد `LeaseUntil`)
- 🟩 `ScheduleRetryAsync(jobId, workerId, delay, errorCode)` (يرجّع `Queued`)
- 🟩 `FailExpiredAsync()` (deadline عدّى ← `Failed ai_timeout`)
- 🟩 `PurgeFinishedAsync(olderThan)` (حذف Jobs المنتهية بعد 24 ساعة)

#### 🟩 `IScanProcessor` — Application

- 🟩 `ProcessAsync(job, workerId, ct)`: يقرأ المحتوى، يحسب مهلة HTTP = `min(25s/80s, المتبقي − 2s)`، ينادي `IAiGateway`، يتحقق بـ `IAiResultValidator`، ثم `Complete` أو `Fail` أو retry.
- 🟩 قاعدة الـ retry: مرة واحدة، على `503` و`429` وخطأ اتصال فقط، وبشرط المتبقي ≥ 10s (نص/رابط) أو ≥ 30s (صورة).

#### 🟩 `IAiGateway` — Infrastructure

- 🟩 `AnalyzeTextAsync(content, requestId, timeout)` ← `POST /v1/analyze/text`
- 🟩 `AnalyzeLinkAsync(url, requestId, timeout)` ← `POST /v1/analyze/link`
- 🟩 `AnalyzeImageAsync(stream, contentType, requestId, timeout)` ← `POST /v1/analyze/image` (multipart)
- 🟩 `GetHealthAsync()` ← `GET /v1/health`
- 🟩 الهيدرات: `X-Service-Key` و`X-Request-Id` (GUID لكل محاولة). **ممنوع** أي `userId` أو `scanId`.
- 🟩 خريطة الأخطاء ترمي `AiCallException(code, retryable)` (جدول 10.4 في الـ Spec).

#### 🟩 `IAiResultValidator` — Application

- 🟩 `Validate(AiAnalysisResult, inputType)` (قواعد 10.3 في الـ Spec: enums، `confidence` في `[0,1]`، `category=null` مع `Unsure` فقط، أنواع وروابط المصادر، حدود الحقول، `ocrText` للصورة فقط)

#### 🟩 `IScanCompletionService` — Application

- 🟩 (بدون الـ Ledger، D4) `CompleteAsync(scanId, workerId, result)`: معاملة الإكمال (قسم 6.3). يرجّع `false` (بدون كتابة) لو الفحص اتلغى/اتحذف/الـ lease اتنقل/تكرار في الـ Ledger.
- 🟩 `FailAsync(scanId, workerId, errorCode)`: `Failed` + تنظيف المحتوى والملف.

#### ⬜ `IScanCache` — Infrastructure (P2 اختياري)

- ⬜ `TryGet` / `Set` (per-user، مفتاح HMAC مش النص، TTL 10 دقايق، نص/رابط فقط)

#### 🟩 `IImageInspector` / `ITempFileStore` — Infrastructure

- 🟩 `InspectAsync(stream)`: magic bytes (JPEG/PNG/WebP) + قراءة الـ header فقط + أقصى ضلع 4096 + أقصى 16 مليون بكسل + رفض animated ← يرمي `413` / `415` / `422 image_unsupported`
- 🟩 `SaveAsync(stream)` ← مرجع GUID في `RASID_TEMP_DIR`
- 🟩 `OpenRead(ref)` / `DeleteAsync(ref)` / `ListOrphansAsync()`

#### 🟩 `IScrubber` / `IPiiPatternsProvider` — Infrastructure (G5)

- 🟩 `Scrub(text)` ← `{ Text, PatternsVersion }`: تطبيع للكشف فقط ثم استبدال على النص الأصلي بـ offset map. أي خطأ ← `ScrubFailedException` (fail-closed).
  - 🟩 التطبيع بالترتيب `digits_to_ascii` ثم `strip_diacritics` ثم `strip_tatweel` ثم `strip_invisible_marks` (BD-95). الأرقام المدعومة: ASCII وعربية-هندية وفارسية فقط (BD-92).
  - 🟩 دمج المطابقات (BD-90): تجميع، ترتيب (البداية ثم الأطول ثم ترتيب الملف)، دمج متعدّي لأي مطابقتين بيشتركوا في حرف، المتجاورين منفصلين، placeholder أول مطابقة، حدود الـ span على الأصل.
  - 🟩 مطابقة بطول صفر وقت التشغيل ← `ScrubFailedException` (BD-93).
- 🟩 `PiiPatternsProvider`: تحميل `patterns.json` عند البدء، تسجيل `patternsVersion`، ورفض التشغيل في Production لو ناقص.
  - 🟩 التحقق من الـ schema (`version` و`normalization` و`patterns[{id, regex, replacement}]`): `normalization` = الخطوات التلاتة بنفس الترتيب، بلا `flags`، والـ placeholders من القايمة المسموحة.
  - 🟩 رفض أي pattern بيطابق نص فاضي عند التحميل برسالة فيها الـ `id` بس (BD-93).

#### 🟩 `IDomainExtractor` / `IDedupKeyService` — Infrastructure

- ⬜ `ExtractRegistrableDomain(url)` ← punycode lowercase أو `null`
- ⬜ `Compute(scanId)` ← `(KeyVersion الحالي, DedupKey)`، و`RetainedVersions` للفحص على كل الإصدارات

#### 🟩 `IReportService` — Application

- 🟩 `CreateAsync(CreateReportRequest)` (قسم 8 — قواعد البلاغ)
- 🟩 `ListMineAsync(page, pageSize)`

#### 🟩 `IReportReviewService` — Application

- 🟩 `ListAsync(status?, page, pageSize)` (الافتراضي `PendingReview`، الأقدم أولًا)
- 🟩 `GetAsync(id)` (بدون `scanId` ولا نتيجة حية)
- 🟩 `ReviewAsync(id, ReviewReportRequest)` (Accept/Reject + `ReviewDecisions` + `report.review`)

#### 🟩 `IInternalReportsService` — Application

- 🟩 `GetAcceptedAsync(limit)` (FIFO، `X-Pending-Count`)
- 🟩 `SetOutcomeAsync(id, ReportOutcomeRequest)` (جدول 8.3 في الـ Spec)

#### 🟩 `IUserDataDeletionService` — Application

- 🟩 `DeleteAsync(DeleteMyDataRequest)` (قسم 8.4: معاملة واحدة، يحذف الحساب، وآخر Admin `409`)

#### 🟩 `ITrendStatsService` — Application

- ⬜ `GetAsync(from, to)`: من جداول التجميع فقط، `byDay` من جدول الفئات، `k` على الدومين (`RASID_TRENDS_MIN_K`)

#### 🟩 `IAlertService` / `IPushSender` / `IDeviceService` — Application / Infrastructure

- 🟩 `AlertService`: `ListActiveAsync` (النشط فقط) / `GetAsync` / `CreateAsync` / `DeleteAsync` (soft)
- 🟩 `AlertPushService.PublishDueAsync`: المستحق، دفعات 500، وحذف التوكنات الغير صالحة
- 🟩 `IPushSender.SendAlertAsync(alertId, title, tokens)` ← يرجّع المرسل والفاشل والتوكنات الغير صالحة
- 🟩 `DeviceService.RegisterAsync(request)` (ينقل الـ token لمستخدم جديد لو موجود). مسح الجهاز مع `logout` (`deviceId`) ومع حذف الحساب

#### 🟩 `IUserAdminService` / `IAuditLogger` / `IModelQualityService` — Application

- 🟩 `UserAdminService`: `ListAsync(page, pageSize, role?)` / `ChangeRoleAsync(id, role)` (ممنوع دور نفسك وآخر Admin، BD-89)
- 🟩 `AuditLogger`: `LogAsync(action, targetType, targetId)`
- 🟩 `AuditLogQueryService.ListAsync(filter, page)`: `action?, from?, to?`
- 🟩 `ModelQualityService`: `PublishAsync(json)` (JSON Schema، `409` للتكرار) / `GetCurrentAsync(testSet?)` (أحدث `Egy` ثم `Open` ثم `404 model_quality_unavailable`)

---

## 8) قواعد العمل (Business Rules)

### الحسابات والجلسات

- 🟩 التسجيل ذاتي (`POST /api/auth/register`) وبيعمل دور `User` فقط. Reviewer وAdmin بيتعينوا من Admin.
- 🟩 الإيميل بيتطبّع lowercase، والمقارنة غير حساسة للحالة. كلمة السر 8 أحرف على الأقل فيها حرف ورقم.
- 🟩 مفيش إعادة تعيين ولا تغيير كلمة سر ولا تأكيد بريد ولا تعديل ملف شخصي في v1 (قسم 16.1 في الـ Spec).
- 🟩 الـ refresh بيدور في كل استخدام. رمز ملغي أو مستخدم قبل كده ← إبطال كل جلسات المستخدم + `auth.refresh_reuse`.
- 🟩 أول Admin من `RASID_SEED_ADMIN_EMAIL/PASSWORD` لو مفيش Admin (تطوير/عرض فقط).
- 🟩 `Reviewer` و`Admin` منفصلين بدون وراثة. الدور بيتفحص من DB في مسارات الإدارة (BD-73).

### الفحوص

- ⬜ `Text` ≤ 4000 حرف، `Link` ≤ 2048، `http/https` فقط، بدون userinfo ولا مسافات داخلية.
- 🟩 الصورة: 10 MiB، JPEG/PNG/WebP، أقصى ضلع 4096، أقصى 16 مليون بكسل، مفيش animated. الرفض **قبل** إنشاء Scan: `413` / `415` / `422`.
- ⬜ `Scans.DeadlineAt` = `CreatedAt` + 28s (نص/رابط) أو 85s (صورة)، أقل من حدود الـ polling (30s و90s).
- ⬜ الـ Link بيتفحص مبدئيًا فقط عند الـ Backend، وكل SSRF عند `rasid-ai`.
- ⬜ الفحص المكرر فحص جديد (مفيش دمج).
- 🟩 `Pending`: حقول التحليل `null` والقوائم فاضية وكل `agents` = `Pending`. `Processing`: كل `agents` = `Running`. النهائي من الـ AI. **مفيش progress لكل وكيل في v1.**
- 🟩 `Unsure` فحص ناجح (`Completed`) مش خطأ، وعدّاده في `unclassifiedCount` لما `category=null`.
- 🟩 رد OCR الفاضي (`Unsure`، `confidence=0`، كل الوكلاء `Skipped`) بيتقبل ويتكمل `Completed`.
- 🟩 `ocrText` داخلي: ما بيترجعش للعميل ولا يتسجل.
- 🟩 `Failed`/`Cancelled`: المحتوى والملف بيتمسحوا فورًا.
- 🟩 الإلغاء خادمي بس (ما بيوقفش الـ AI)، والنتيجة المتأخرة بتتجاهل. إلغاء `Cancelled` مرة تانية `200`، وإلغاء `Completed`/`Failed` ← `409`.

### تنفيذ الـ Jobs

- 🟩 claim ذري، lease 30s، heartbeat 10s، `maxAttempts = 2`، backoff 2s، تزامن 3 (نص/رابط حتى 2 + صورة 1).
- 🟩 بعد الـ claim: لو `DeadlineAt` عدّى أو `AttemptCount > 2` ← `Failed` بدل التنفيذ.
- 🟩 الـ sweeper كل 5s: أي فحص `Pending/Processing` عدّى `DeadlineAt` ← `Failed ai_timeout`.
- 🟩 عند restart: الـ Jobs اللي lease بتاعها انتهى بتتسترد بنفس الـ claim، وتفشل لو الـ deadline عدّى.
- ⬜ الـ scavenger كل 5 دقايق: يمسح ملفات `api-tmp` اللي مالهاش Job صالح أو عدّى عليها 15 دقيقة، ويحذف Jobs المنتهية بعد 24 ساعة.
- 🟩 ما فيش `scanId` ولا `userId` في أي طلب للـ AI.

### البلاغات والمراجعة

- 🟩 بالظبط واحد من `scanId` أو `text`، و`consentGiven = true`.
- 🟩 `scanId` لازم يخص المستخدم وحالته `Completed`، ومفيش بلاغ مكرر لنفس (المستخدم، الفحص) ← `409`.
- 🟩 النص من `Scans.Content` (أو `OcrText` للصورة). بلاغ بنص مباشر: 10 إلى 4000 حرف بعد التنظيف. الصورة الأصلية ما بتتحفظش.
- 🟩 الـ scrub إلزامي وfail-closed: `422 pii_scrub_failed` ولا يُحفظ شيء.
- 🟩 اللقطة بقائمة سماح: كما هي `verdict/category/confidence/sources/agents`، وبعد scrub `summary/reasons/extracted.claims`، وتتحذف `phones` و`entities`، و`links` تتقلّص للنطاق. بلاغ نصي مباشر: اللقطة `null`.
- 🟩 `Accept` لازم معاه فئة (من اللقطة أو من المراجع) وإلا `400`. بعدها تتحذف اللقطة و`IngestionState = Pending`.
- 🟩 `Reject` بيحذف `CleanedText` و`Category` واللقطة والملاحظة، ويبقى الصف بالحالة والتواريخ فقط.
- 🟩 مراجعة بلاغ مش `PendingReview` ← `409`.
- 🟩 ملاحظة المراجعة ≤ 500 حرف وبتتنقّى بالـ scrub.
- 🟩 لا `scanId` ولا نتيجة حية في أي رد إداري.
- 🟩 بلاغاتي: `Accepted` المستوعب بيختفي، و`Rejected` بيظهر بالحالة بس.

### المسارات الداخلية (الـ DE)

- 🟩 `GET /internal/reports/accepted?limit=` (الافتراضي 100، الأقصى 500): `Accepted` + `Pending` بس، FIFO بـ `ReviewedAt` ثم `Id`، و`X-Pending-Count`.
- 🟩 `outcome = Ingested` + `datasetVersion` إلزامي: `204`، يصفّر `UserId` و`ScanId`، `IngestionState = Ingested`. مكرر بنفس النسخة `204`. نسخة مختلفة `409`. بلاغ غير موجود `404`.
- 🟩 `outcome = Discarded`: `204` ويحذف البلاغ (حتى لو غير موجود).
- 🟩 `datasetVersion` غير صالح ← `400`.
- 🟩 مفتاح الخدمة غلط ← `401` + `service.key_failed` (بدون المفتاح).

### حذف بيانات المستخدم

- 🟩 `DELETE /api/users/me/data` بيحذف **الحساب** وكل بياناته غير المستوعبة في معاملة واحدة، وبياخد `{ confirmation: true }`.
- 🟩 الترتيب: يلغي Jobs ويحذف الفحوصات والملفات ← الرموز والأجهزة ← بلاغات `PendingReview` و`Rejected` و`Accepted` غير المستوعبة ← صف `Users`. (مسح الأجهزة اتضاف في G8)
- ⬜ ما بيلمسش `Accepted` المستوعب ولا `ScanTrendFacts` ولا العدادات.
- 🟩 آخر Admin ما يتحذفش (`409`). و`AuditLogs` بتفضل.

### الاتجاهات

- 🟩 fact واحد لكل `Completed` فقط (بالمعاملة)، بدون `Failed`/`Cancelled`.
- 🟩 `Domain` = registrable domain بـ PSL وlowercase punycode: من الرابط المدخل لـ `Link`، وإلا أول `extracted.links`، وإلا `null`.
- 🟩 `byCategory` الفئات الثلاث بس، و`unclassifiedCount` منفصل، و`byDay` من جدول الفئات نفسه، فالمصالحة `Σ byCategory + unclassified = Σ byDay` مضمونة.
- 🟩 `topDomains` أعلى 10 بحد `k = 5` (الحد الأدنى المسموح 3، والـ API يرفض التشغيل لو أقل).
- 🟩 `from/to` شاملين UTC، أقصى 366 يوم، الافتراضي آخر 30 يوم، `from ≤ to` وإلا `400`.
- 🟩 الـ Backend بيقرأ التجميعات فقط ولا يعدّل facts.

### التنبيهات والـ Push

- 🟩 القائمة العامة بتعرض **النشط فقط** (`startsAt ≤ الآن < endsAt`)، و`GET /{id}` بيعرض أي تنبيه بدأ حتى لو انتهى، والمجدول `404`.
- 🟩 `AlertPublisher` كل دقيقة: التنبيهات اللي `startsAt` حان و`PushSentAt IS NULL` و`DeletedAt IS NULL`.
- 🟩 الـ payload: العنوان + `alertId` بس. التوكنات غير الصالحة بتتحذف.
- 🟩 الحذف soft (`DeletedAt`) + `alert.delete`.

### الإدارة

- 🟩 تغيير الدور: Admin فقط، ممنوع دور نفسك وشيل آخر Admin (`409`)، ويتسجل `role.change`.
- 🟩 نشر تقرير الجودة: JSON Schema ثم تخزين كما هو. `409` لو (`modelVersion`, `testSetVersion`) موجود. التقرير ما فيهوش نص من Test Set.
- 🟩 `GET model-quality`: أحدث `Egy`، وإلا أحدث `Open`، وإلا `404 model_quality_unavailable`.

### الـ PII scrub (BD-90..93)

> `C-DE-01..07` وBD-90..95 معتمدين في X-13 (2026-12-26). أي تغيير = `CHG`.

- 🟩 **placeholders** ثابتة: `[EMAIL]` `[PHONE]` `[ID]` `[ACCOUNT]` `[CARD]` `[ADDRESS]` `[TOKEN]` `[SECRET]`. كل أرقام التليفون بتتخفي في v1.
- 🟩 **التطبيع للكشف فقط** بالترتيب: `digits_to_ascii` ثم `strip_diacritics` ثم `strip_tatweel` ثم `strip_invisible_marks`. توحيد الألف جوه الـ regex بـ `[اأإآ]`.
- 🟩 **نطاق الأرقام (BD-92):** ASCII وعربية-هندية (`٠-٩`) وفارسية (`۰-۹`). الديفاناجارية خارج v1 (known gap بحالة false-negative).
- 🟩 **التداخل (BD-90):** دمج متعدّي لأي مطابقتين بيشتركوا في حرف، والمتجاورين منفصلين، وplaceholder أول مطابقة (البداية ثم الأطول ثم ترتيب الملف).
- 🟩 **بدون zero-length (BD-93):** فشل تحميل لأي pattern بيطابق نص فاضي، و`ScrubFailedException` لو ظهرت وقت التشغيل.
- 🟩 **قايمة الـ placeholders مغلقة (BD-94، القرار النهائي لـ C-DE-04):** `[EMAIL]` `[PHONE]` `[ID]` `[ACCOUNT]` `[CARD]` `[ADDRESS]` `[TOKEN]` `[SECRET]` بس. أي `replacement` خارجها = فشل تحميل في .NET وPython. أي إضافة = `CHG`.
- 🟩 **علامات Unicode المخفية (BD-95، `patternsVersion 1.2.0`):** للكشف فقط، 22 code point بالظبط: `U+00AD`، `U+061C`، `U+200B..U+200F`، `U+202A..U+202E`، `U+2060..U+2064`، `U+2066..U+2069`، `U+FEFF`. ما تتوسعش لـ `UnicodeCategory.Format`. أي loader أو ملف أنماط من غير الأربع خطوات بالترتيب = فشل تحميل.
- 🟩 **مرجع Python (BD-91):** `pii-cases --json [--patterns PATH] [--cases PATH]`، Python 3.11+ بدون حزم، وأكواد خروج `0/1/2`.
- 🟩 ممنوع تسجيل النص الداخل أو الخارج أو أي match في اللوج. المسموح `patternsVersion` و`errorCode`.

### الخصوصية والتسجيل

- ⬜ الـ logs فيها فقط: `traceId, route, status, durationMs, userRole, scanStatus, errorCode, patternsVersion`.
- 🟩 `AuditLogs` بدون محتوى ولا رموز.
- ⬜ ما فيش بيانات شخصية في الاتجاهات: لا `userId` ولا `scanId`.

---

## 9) الـ Endpoints (REST)

> كل المسارات العامة تحت `/api`، والداخلية تحت `/internal`، والصحة تحت `/health`. كل ما عدا (التسجيل، الدخول، التجديد، التنبيهات العامة) يحتاج `Authorization: Bearer <token>`. كل مسار فيه `{id}` يتحقق من **ملكية المورد** وليس الدور فقط. القوائم بصيغة `{ items, page, pageSize, total }` و`pageSize` ≤ 50.

### 9.1 المصادقة Auth

|     | Method | Route                | الصلاحية | الوصف / الحقول                                                                                                                      |
| --- | ------ | -------------------- | -------- | ----------------------------------------------------------------------------------------------------------------------------------- |
| 🟩  | `POST` | `/api/auth/register` | عام      | body: `email, password, displayName` ← `201 { user, accessToken, refreshToken, expiresInSeconds }`. `409 conflict` لو الإيميل مكرر  |
| 🟩  | `POST` | `/api/auth/login`    | عام      | body: `email, password` ← `200 { user, accessToken, refreshToken, expiresInSeconds }`. بيانات غلط ← `401 unauthorized` برسالة موحدة |
| 🟩  | `POST` | `/api/auth/refresh`  | عام      | body: `refreshToken` ← `200 { accessToken, refreshToken, expiresInSeconds }` مع تدوير الرمز                                         |
| 🟩  | `POST` | `/api/auth/logout`   | User     | body: `refreshToken, deviceId?` ← `204` وبيبطل الجلسة ويحذف الجهاز                                                                  |
| 🟩  | `GET`  | `/api/auth/me`       | User     | `200 { id, email, role, createdAt }`                                                                                                |

### 9.2 الفحوص Scans

|     | Method   | Route                    | الصلاحية | الوصف / الحقول                                                                                                                        |
| --- | -------- | ------------------------ | -------- | ------------------------------------------------------------------------------------------------------------------------------------- |
| 🟩  | `POST`   | `/api/scans`             | User     | body: `inputType (Text\|Link), content` ← `202 { id, status: Pending, inputType, createdAt }`                                         |
| 🟩  | `POST`   | `/api/scans/image`       | User     | multipart: حقل `file` واحد ← `202`. `413 file_too_large` / `415 unsupported_media_type` / `422 image_unsupported` **قبل** إنشاء الفحص |
| 🟩  | `GET`    | `/api/scans/{id}`        | المالك   | `200 ScanResult` (بدون `ocrText`). `Failed` و`Cancelled` بيرجعوا `200` برضه                                                           |
| 🟩  | `GET`    | `/api/scans`             | User     | query: `page, pageSize` ← `{ items: ScanSummary[] }` (`id, status, inputType, verdict, category, createdAt`) بدون `Cancelled`         |
| 🟩  | `DELETE` | `/api/scans/{id}`        | المالك   | `204` ويحذف الفحص ومحتواه فورًا. البلاغ `PendingReview` بنسخته المستقلة يفضل                                                          |
| 🟩  | `POST`   | `/api/scans/{id}/cancel` | المالك   | `200 ScanResult` بحالة `Cancelled` (`Completed`/`Failed` ← `409`)                                                                     |

### 9.3 حساب المستخدم

|     | Method   | Route                | الصلاحية       | الوصف / الحقول                                                                                                                                  |
| --- | -------- | -------------------- | -------------- | ----------------------------------------------------------------------------------------------------------------------------------------------- |
| 🟩  | `DELETE` | `/api/users/me/data` | User           | body: `{ confirmation: true }` ← `200 { deleted: true, deletedCounts: { scans, reports, devices, sessions } }`. بيحذف الحساب. آخر Admin ← `409` |
| 🟩  | `POST`   | `/api/devices`       | User (Android) | body: `platform (Android), token` ← `201 { id, registeredAt }`                                                                                  |

### 9.4 البلاغات

|     | Method | Route               | الصلاحية | الوصف / الحقول                                                                                                                 |
| --- | ------ | ------------------- | -------- | ------------------------------------------------------------------------------------------------------------------------------ |
| 🟩  | `POST` | `/api/reports`      | User     | body: `scanId? \| text?, consentGiven: true` ← `201 { id, status: PendingReview, createdAt }`. `422 pii_scrub_failed` (CHG-08) |
| 🟩  | `GET`  | `/api/reports/mine` | User     | query: `page, pageSize` ← `{ items: ReportSummary[] }` (`id, status, createdAt, reviewedAt?`)                                  |

### 9.5 التنبيهات (عام)

|     | Method | Route              | الصلاحية | الوصف / الحقول                                                                                                       |
| --- | ------ | ------------------ | -------- | -------------------------------------------------------------------------------------------------------------------- |
| 🟩  | `GET`  | `/api/alerts`      | عام      | query اختيارية: `page, pageSize` ← النشط فقط، `AlertSummary` (`id, title, description, startsAt, endsAt, createdAt`) |
| 🟩  | `GET`  | `/api/alerts/{id}` | عام      | `200 AlertDetail` (أي تنبيه منشور حتى المنتهي)                                                                       |

### 9.6 الإدارة — Reviewer

|     | Method   | Route                            | الصلاحية | الوصف / الحقول                                                                                                                                       |
| --- | -------- | -------------------------------- | -------- | ---------------------------------------------------------------------------------------------------------------------------------------------------- |
| 🟩  | `GET`    | `/api/admin/reports`             | Reviewer | query: `status?, page, pageSize` (الافتراضي `PendingReview`، الأقدم أولًا) ← `AdminReportSummary` (`id, status, submittedAt`)                        |
| 🟩  | `GET`    | `/api/admin/reports/{id}`        | Reviewer | `AdminReportDetail`: `id, status, cleanedText, analysisSnapshot, category, consentGiven, decision?, note?, submittedAt, reviewedAt?` (بدون `scanId`) |
| 🟩  | `PUT`    | `/api/admin/reports/{id}/review` | Reviewer | body: `decision (Accept\|Reject), category?, note?` ← `200 AdminReportDetail` بعد القرار. `Accept` من غير فئة ← `400`. غير `PendingReview` ← `409`   |
| 🟩  | `GET`    | `/api/admin/stats/trends`        | Reviewer | query: `from, to` (UTC شاملين) ← `TrendsReport`                                                                                                      |
| 🟩  | `POST`   | `/api/admin/alerts`              | Reviewer | body: `title, description, startsAt?, endsAt?` ← `201 AlertDetail`                                                                                   |
| 🟩  | `DELETE` | `/api/admin/alerts/{id}`         | Reviewer | `204` (حذف منطقي، CHG-02)                                                                                                                            |

### 9.7 الإدارة — Admin

|     | Method | Route                            | الصلاحية | الوصف / الحقول                                                                                                                      |
| --- | ------ | -------------------------------- | -------- | ----------------------------------------------------------------------------------------------------------------------------------- |
| 🟩  | `GET`  | `/api/admin/stats/model-quality` | Admin    | query: `testSet?=open\|egy` ← `200 ModelQualityReport`: أحدث `egy`، وإلا أحدث `open`، وإلا `404 model_quality_unavailable` (CHG-09) |
| 🟩  | `POST` | `/api/admin/model-quality`       | Admin    | body: تقرير JSON (`reportSchemaVersion: 1`) ← `201`، `400` لو مخالف للـ Schema، `409` لو مكرر (CHG-01)                              |
| 🟩  | `GET`  | `/api/admin/users`               | Admin    | query: `role?, page, pageSize` ← `UserAdminSummary` (`id, email, role, createdAt, status`)                                          |
| 🟩  | `PUT`  | `/api/admin/users/{id}/role`     | Admin    | body: `role (User\|Reviewer\|Admin)` ← `200 { id, role, updatedAt }`. دور نفسك أو آخر Admin ← `409`                                 |
| 🟩  | `GET`  | `/api/admin/audit-logs`          | Admin    | query: `action?, from?, to?, page, pageSize` ← `AuditLogItem` (`id, actorId, action, targetType, targetId, createdAt`)              |

### 9.8 الداخلي (`rasid-pipelines` فقط)

> خارج Swagger العام. `X-Service-Key = RASID_INTERNAL_SERVICE_KEY`. المفتاح غلط/ناقص ← `401`.

|     | Method | Route                            | الصلاحية     | الوصف / الحقول                                                                                                                                                                           |
| --- | ------ | -------------------------------- | ------------ | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 🟩  | `GET`  | `/internal/reports/accepted`     | مفتاح الخدمة | query: `limit` (100 / أقصى 500) ← `200 [{ reportId, cleanedText, category }]` FIFO + `X-Pending-Count`. بدون `UserId` ولا `ScanId` ولا timestamps                                        |
| 🟩  | `POST` | `/internal/reports/{id}/outcome` | مفتاح الخدمة | body: `{ outcome: Ingested, datasetVersion }` أو `{ outcome: Discarded, datasetVersion? }` ← `204`. `409` نسخة مختلفة، `404` لـ `Ingested` على بلاغ محذوف، `400` لـ `datasetVersion` غلط |

### 9.9 الصحة (للـ Compose، خارج `/api` وخارج Swagger)

|     | Method | Route           | الصلاحية | الوصف                              |
| --- | ------ | --------------- | -------- | ---------------------------------- |
| 🟩  | `GET`  | `/health/live`  | عام      | العملية شغالة                      |
| 🟩  | `GET`  | `/health/ready` | عام      | الـ DB متصلة والـ migrations مطبقة |

> إجمالي المسارات: **28** عام تحت `/api` + **2** داخلي + **2** صحة = **32**.

### مصفوفة الصلاحيات (`Permissions`)

|     | المورد                                                                     | User       | Reviewer | Admin              |
| --- | -------------------------------------------------------------------------- | ---------- | -------- | ------------------ |
| ⬜  | التسجيل والدخول والتجديد والتنبيهات العامة                                 | ✔          | ✔        | ✔                  |
| ⬜  | فحوصاتي، الإلغاء، الحذف، بلاغاتي، الأجهزة، حذف بياناتي                     | ✔ (المالك) | —        | —                  |
| ⬜  | قائمة البلاغات الإدارية ولقطتها ومراجعتها، الاتجاهات، إنشاء وحذف التنبيهات | —          | ✔        | —                  |
| 🟩  | جودة النموذج (قراءة/نشر)، المستخدمون والأدوار، `AuditLogs`                 | —          | —        | ✔                  |
| 🟩  | `/internal/reports/*`                                                      | —          | —        | — (مفتاح خدمة فقط) |

لو الفريق قرر وراثة Admin لـ Reviewer (X-10)، بيتغير `Permissions` وSwagger وواجهة React 2 واختبارات الصلاحية مع بعض.

---

## 10) العمل الخلفي (Background Services) وحدود الـ Polling

كل الخدمات `BackgroundService` جوه `rasid-api` (مفيش broker). الـ `ScanWorker` وصف تفصيله في قسم 6 من الـ Spec.

### الخدمات

|     | الخدمة           | الدورة      | الوظيفة                                                                   |
| --- | ---------------- | ----------- | ------------------------------------------------------------------------- |
| 🟩  | `ScanWorker`     | ~1s لو فاضي | claim ← heartbeat 10s ← `ScanProcessor` (حتى 3 تزامن: 2 نص/رابط + 1 صورة) |
| 🟩  | `ScanSweeper`    | 5s          | أي فحص عدّى `DeadlineAt` ← `Failed ai_timeout`                            |
| 🟩  | `JobScavenger`   | 5 دقايق     | ملفات `api-tmp` اليتيمة (أو أقدم من 15 دقيقة)، وJobs المنتهية بعد 24 ساعة |
| 🟩  | `AlertPublisher` | دقيقة       | Push للتنبيهات المستحقة (قسم 11)                                          |
| 🟩  | `AiHealthProbe`  | 30s         | `GET /v1/health` للوج فقط. `degraded` ما بيمنعش استقبال الفحوصات          |

### الـ Polling عند العملاء

|     | الحالة       | القاعدة                                                     |
| --- | ------------ | ----------------------------------------------------------- |
| ⬜  | نص / رابط    | `GET /api/scans/{id}` كل 2 ثانية لحد 30 ثانية               |
| ⬜  | صورة         | كل 3 ثواني لحد 90 ثانية                                     |
| ⬜  | التوقف       | عند `Completed` أو `Failed` أو `Cancelled`                  |
| ⬜  | بعد 10 ثواني | رسالة طمأنة وزر إلغاء                                       |
| ⬜  | انتهاء الحد  | الـ Backend بيحوّل العالق لـ `Failed` بنفسه (مفيش فشل HTTP) |

### أولويات الـ Worker

- 🟩 الـ deadline أولًا: لو الفحص عدّى `DeadlineAt` ما يتنفذش.
- 🟩 مهلة HTTP للـ AI = `min(25s / 80s، المتبقي حتى الـ deadline − 2s)`.
- 🟩 النتيجة المتأخرة (بعد الإلغاء/الحذف/تغيّر مالك الـ lease) بتتجاهل ولا تكتب شيء.

---

## 11) الإشعارات (Push) وتنبيهات الحملات

> مفيش إيميلات ولا SignalR في v1. الإشعار الوحيد: Push لأندرويد عند نشر تنبيه حملة.

### مسار الحدث

```text
Reviewer ينشئ تنبيه  ←  POST /api/admin/alerts   (+ audit: alert.create)
   └─ AlertPublisher (كل دقيقة): startsAt حان + PushSentAt فاضي + DeletedAt فاضي
        └─ FcmPushSender.SendAlertAsync  ←  Devices (Android) بدفعات 500
             ├─ نجاح: PushSentAt = الآن
             └─ UNREGISTERED / INVALID_ARGUMENT: حذف الـ token من Devices
```

### قواعد

- 🟩 الـ payload: `title` + `data: { type: "alert", alertId }` فقط. **ممنوع** أي بيانات شخصية.
- 🟩 التنبيه اللي `startsAt` بتاعه في المستقبل بيتأخر لحد ما يحين.
- 🟩 التنبيه المحذوف (`DeletedAt`) ما يتبعتش ولا يظهر.
- 🟩 الإرسال مرة واحدة على الأكثر: `PushSentAt` بيتحجز قبل الإرسال. المنتهي أو اللي عدّى على بدايته 24 ساعة يتعلّم من غير إرسال.
- 🟩 من غير إعدادات FCM الـ publisher ما يلمسش التنبيهات.
- ⬜ الإرسال الحقيقي ما اتجربش (X-04 مفتوح).
- ⬜ التبعية: Firebase project وservice account (X-04)، و`google-services.json` عند Flutter. بدونهم الـ Push بس هو اللي بيتوقف.

### رسائل الخطأ الافتراضية (`ScanResult.error.message`)

الصياغة النهائية مسؤولية الـ UX، والعميل يقدر يبدلها بالـ `code`.

|     | `code`              | رسالة افتراضية                                         |
| --- | ------------------- | ------------------------------------------------------ |
| ⬜  | `ai_timeout`        | الفحص أخد وقت أطول من المعتاد. جرّب تاني.              |
| ⬜  | `ai_unavailable`    | الخدمة مش متاحة دلوقتي. جرّب كمان شوية.                |
| ⬜  | `pii_scrub_failed`  | مقدرناش نحمي البيانات الحساسة في الرسالة، فما اتفحصتش. |
| 🟩  | `image_unsupported` | الصورة مش واضحة أو مش مدعومة.                          |
| ⬜  | `internal_error`    | حصلت مشكلة عندنا. جرّب تاني.                           |

---

## 12) قواعد التحقق (Validation) والملفات

تُنفَّذ بـ FluentValidation في السيرفر، وتُكرَّر في الواجهة لتحسين التجربة فقط، والسيرفر هو المرجع. `400 validation_error` مع `details: [{ field, message }]`.

### الحقول

|     | الكيان / الحقل                 | القاعدة                                                                   |
| --- | ------------------------------ | ------------------------------------------------------------------------- |
| 🟩  | `email`                        | مطلوب، صيغة صحيحة، حتى 256، يُخزَّن lowercase                             |
| 🟩  | `password`                     | 8 أحرف على الأقل، فيها حرف ورقم، حتى 64                                   |
| 🟩  | `displayName`                  | مطلوب، من 2 إلى 60                                                        |
| 🟩  | `refreshToken`                 | مطلوب                                                                     |
| 🟩  | `deviceId` (logout)            | اختياري، GUID                                                             |
| 🟩  | الفحص: `inputType`             | `Text` أو `Link` فقط (الصورة مسار منفصل)                                  |
| 🟩  | الفحص `Text`: `content`        | مطلوب، حتى 4000 حرف (Unicode code points)                                 |
| 🟩  | الفحص `Link`: `content`        | مطلوب، حتى 2048، URL مطلق `http/https`، بدون userinfo، بدون مسافات داخلية |
| 🟩  | `page` / `pageSize`            | `page ≥ 1`، `pageSize` من 1 إلى 50 والأكتر `400` (الافتراضي 20)           |
| 🟩  | البلاغ: `scanId` / `text`      | بالظبط واحد منهم                                                          |
| 🟩  | البلاغ: `consentGiven`         | لازم `true`                                                               |
| 🟩  | البلاغ: `text`                 | من 10 إلى 4000 بعد التنظيف                                                |
| 🟩  | المراجعة: `decision`           | `Accept` أو `Reject`                                                      |
| 🟩  | المراجعة: `category`           | `Scam`/`Misinformation`/`Normal`، إلزامي في `Accept` لو مش في اللقطة      |
| 🟩  | المراجعة: `note`               | حتى 500، وبيتنقّى بالـ scrub                                              |
| 🟩  | `outcome`                      | `Ingested` أو `Discarded`                                                 |
| 🟩  | `datasetVersion`               | `[A-Za-z0-9._-]{1,64}`، إلزامي مع `Ingested`                              |
| ⬜  | التنبيه: `title`               | من 3 إلى 120                                                              |
| ⬜  | التنبيه: `description`         | من 1 إلى 2000                                                             |
| ⬜  | التنبيه: `startsAt` / `endsAt` | `startsAt` اختياري (الافتراضي الآن)، و`endsAt ≥ startsAt`                 |
| ⬜  | الجهاز: `platform`             | `Android` فقط                                                             |
| ⬜  | الجهاز: `token`                | مطلوب، حتى 450 (حد الفهرس الفريد)                                         |
| ⬜  | الدور: `role`                  | `User` / `Reviewer` / `Admin`                                             |
| ⬜  | `from` / `to` (الاتجاهات)      | تاريخان UTC، `from ≤ to`، أقصى 366 يوم                                    |
| 🟩  | حذف البيانات: `confirmation`   | لازم `true`                                                               |
| ⬜  | تقرير الجودة                   | JSON Schema من DS (`reportSchemaVersion = 1`)                             |

### الملفات (الصور)

|     | الاستخدام  | الأنواع         | الحد الأقصى                                              | مكان الحفظ                                 |
| --- | ---------- | --------------- | -------------------------------------------------------- | ------------------------------------------ |
| 🟩  | صورة الفحص | JPEG, PNG, WebP | 10 MiB، أقصى ضلع 4096، أقصى 16 مليون بكسل، مفيش animated | `RASID_TEMP_DIR` (مؤقت 15 دقيقة، اسم GUID) |

يُتحقق من **الامتداد والـ ContentType والـ Magic Bytes** (قراءة الـ header فقط)، وتُحذف الصورة بعد النجاح أو الفشل أو الإلغاء. `rasid-ai` بيعيد التحقق بنفس الأرقام.

---

## 13) معايير الـ API وأكواد الأخطاء

### 13.1 الاتفاقيات العامة

|     | البند         | القاعدة                                                                                             |
| --- | ------------- | --------------------------------------------------------------------------------------------------- |
| 🟩  | صيغة البيانات | JSON `camelCase`، الـ Enums نصوص بالاسم (`"Dangerous"`)، الحقول الفاضية `null`                      |
| 🟩  | التواريخ      | ISO 8601 UTC مثل `2026-11-04T10:00:00Z`                                                             |
| 🟩  | الترقيم       | `page` من 1، `pageSize` الافتراضي 20 والأقصى 50. الرد `{ items, page, pageSize, total }`            |
| ⬜  | النجاح        | `200` للجلب والتعديل، `201` للإنشاء، `202` لقبول الفحص، `204` للحذف بدون محتوى                      |
| 🟩  | الأخطاء       | جسم `{ code, message, details?, traceId? }` بدون `ProblemDetails`. `5xx` ما يكشفش التفاصيل الداخلية |
| 🟩  | رفع الملفات   | `multipart/form-data`، حقل `file` واحد، حد الجسم 11 MiB للـ image و64 KiB لباقي المسارات            |
| ⬜  | `Retry-After` | مع `429` لو متوفر                                                                                   |
| ⬜  | المعرفات      | GUID كنص opaque. ما بيتعرضش `scanId` غير كمرجع اختياري في البلاغ                                    |
| 🟩  | CORS          | origins من `RASID_CORS_ORIGINS` فقط                                                                 |
| ⬜  | التزامن       | العمليات الحساسة (الإكمال، الحذف، مراجعة البلاغ) داخل معاملة وبتحقق من التكرار                      |
| ⬜  | رموز جديدة    | أي `code` جديد = تغيير عقد (`CHG`) يتبلّغ لكل التراكات                                              |

### 13.2 أكواد الأخطاء (code)

|     | الكود                       | HTTP | المعنى                                                                                                |
| --- | --------------------------- | ---- | ----------------------------------------------------------------------------------------------------- |
| 🟩  | `validation_error`          | 400  | جسم أو حقل أو معامل غير صالح (التفاصيل في `details`)                                                  |
| 🟩  | `unauthorized`              | 401  | المصادقة مفقودة أو غير صالحة (ومنها بيانات دخول غلط، ومفتاح خدمة غلط)                                 |
| 🟩  | `forbidden`                 | 403  | الدور لا يملك صلاحية العملية                                                                          |
| 🟩  | `not_found`                 | 404  | المورد غير موجود أو لا يملكه المستخدم                                                                 |
| 🟩  | `conflict`                  | 409  | تعارض في الحالة (إلغاء بعد الاكتمال، بلاغ مكرر، إيميل مكرر، آخر Admin، مراجعة غير `PendingReview`...) |
| 🟩  | `file_too_large`            | 413  | الصورة أكبر من 10 MiB                                                                                 |
| 🟩  | `unsupported_media_type`    | 415  | نوع/magic bytes غلط                                                                                   |
| 🟩  | `image_unsupported`         | 422  | أبعاد/بكسلات زيادة أو ملف تالف أو animated                                                            |
| 🟩  | `rate_limited`              | 429  | تجاوز حد الطلبات (+ `Retry-After`)                                                                    |
| 🟩  | `ai_timeout`                | 504  | انتهت مهلة الـ AI (داخلي، بيظهر في `ScanResult.error`)                                                |
| 🟩  | `ai_unavailable`            | 503  | الـ AI أو المزود غير متاح (داخلي، بيظهر في `ScanResult.error`)                                        |
| 🟩  | `pii_scrub_failed`          | 422  | تعذر الـ scrub الإلزامي (فحص: `Failed`، بلاغ: `422` مباشر)                                            |
| 🟩  | `internal_error`            | 500  | عطل داخلي غير مصنف                                                                                    |
| 🟩  | `model_quality_unavailable` | 404  | لا يوجد تقرير جودة منشور بعد                                                                          |

---

## 14) الأمان

|     | المجال            | الإجراء                                                                                                                                                           |
| --- | ----------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 🟩  | كلمات المرور      | `PasswordHasher` الافتراضي، حد أدنى 8 أحرف فيها حرف ورقم، رسالة موحدة عند الدخول الغلط (لا تكشف أيهما).                                                           |
| 🟩  | الجلسات           | Access Token 15 دقيقة (HS256، مفتاح ≥ 32 بايت من البيئة) + Refresh 30 يوم بتدوير في كل استخدام، يُخزَّن SHA-256 منه، وكشف إعادة الاستخدام يبطل كل جلسات المستخدم. |
| 🟩  | الصلاحيات         | Policies من `Permissions` + فحص ملكية المورد داخل الخدمات. مسارات Reviewer/Admin بتتحقق من الدور والحالة من DB مش من التوكن بس. غير المالك يشوف `404`.            |
| 🟩  | فصل الأدوار       | Reviewer وAdmin بدون وراثة (BD-70).                                                                                                                               |
| 🟩  | المسارات الداخلية | `X-Service-Key` بمقارنة constant-time + شبكة Compose، ومفتاح مختلف عن مفتاح الـ AI. محاولة بمفتاح غلط تتسجل `service.key_failed` بدون المفتاح.                    |
| 🟩  | الـ PII (H-01)    | scrub إلزامي وfail-closed قبل أي حفظ بلاغ، `NonBacktracking` ضد ReDoS، patterns من ملف الـ DE بـ parity في CI (`pii-cases --json`)، ودمج المطابقات المتداخلة (BD-90)، ومنع المطابقات بطول صفر (BD-93). التخفيف مش ضمان، والـ UX يكتب الحد المتبقي.        |
| 🟩  | الصور             | تحقق من magic bytes وقراءة header فقط في .NET (الـ decode في `rasid-ai`)، اسم GUID، ملف مؤقت يتمسح بعد المعالجة، ولا تُحفظ صورة أبدًا في قاعدة البيانات.          |
| ⬜  | SSRF              | كله عند `rasid-ai` (H-05). الـ Backend بيرفض فقط الـ URL غير المطلق أو بـ userinfo.                                                                               |
| ⬜  | الاتجاهات         | بدون `userId` ولا `scanId`، `k ≥ 3` (الافتراضي 5)، الـ HMAC بإصدارات مفاتيح، ما فيش purge للـ Ledger في v1.                                                       |
| 🟩  | صلاحيات SQL       | login `rasid_pipelines`: `SELECT` على `ScanTrendFacts` و`SELECT/INSERT/UPDATE/DELETE` على جدولي التجميع فقط. اختبار قبول بيفشل خارج الحدود دي.                    |
| 🟩  | الـ logs          | Serilog بـ allowlist للحقول. ممنوع `Content` و`OcrText` ونص البلاغ والرموز والمفاتيح وأجسام الطلبات. `EnableSensitiveDataLogging = false`.                        |
| ⬜  | Rate limiting     | `Microsoft.AspNetCore.RateLimiting` بالحدود في قسم 15، و`429` + `Retry-After`.                                                                                    |
| 🟩  | Headers           | `X-Content-Type-Options: nosniff`، `Cache-Control: no-store` على ردود الفحوصات، `Referrer-Policy: no-referrer`، وHSTS على الـ VPS خلف TLS.                        |
| 🟩  | CORS              | origins من `RASID_CORS_ORIGINS` فقط.                                                                                                                              |
| 🟩  | الأسرار           | خارج Git: `dotnet user-secrets` محليًا وأسرار البيئة على الـ VPS. `.env.example` فيه أسماء بس.                                                                    |
| 🟩  | الاعتماديات       | `dotnet list package --vulnerable` في الـ CI.                                                                                                                     |
| ⬜  | النسخ الاحتياطي   | `BACKUP DATABASE` دوري لـ volume ثم نسخة خارج الـ VPS.                                                                                                            |

---

## 15) الإعدادات وبيانات البداية

### 15.1 `appsettings.json`

القيم السرية والمتغيرة بتيجي من متغيرات البيئة `RASID_*` (قسم 14 في الـ Spec)، والملف ده فيه الأسماء والقيم الافتراضية بس.

```json
{
  "ConnectionStrings": { "Default": "<RASID_SQL_CONNECTION>" },
  "Jwt": {
    "Issuer": "rasid",
    "Audience": "rasid-clients",
    "SigningKey": "<RASID_JWT_SIGNING_KEY، 32 بايت على الأقل>",
    "AccessTokenMinutes": 15,
    "RefreshTokenDays": 30
  },
  "Ai": {
    "BaseUrl": "http://rasid-ai:8000",
    "ServiceKey": "<RASID_AI_SERVICE_KEY>",
    "TimeoutTextSeconds": 25,
    "TimeoutImageSeconds": 80
  },
  "Scan": {
    "DeadlineTextSeconds": 28,
    "DeadlineImageSeconds": 85,
    "LeaseSeconds": 30,
    "HeartbeatSeconds": 10,
    "MaxAttempts": 2,
    "RetryBackoffSeconds": 2,
    "ConcurrencyText": 2,
    "ConcurrencyImage": 1,
    "TextMaxChars": 4000,
    "LinkMaxChars": 2048
  },
  "Image": {
    "MaxBytes": 10485760,
    "MaxSide": 4096,
    "MaxPixels": 16000000,
    "TempDir": "/var/rasid/tmp",
    "TempTtlMinutes": 15
  },
  "Trends": {
    "MinK": 5,
    "HmacCurrent": "v1",
    "HmacKeys": { "v1": "<RASID_TREND_HMAC_KEYS>" }
  },
  "Internal": { "ServiceKey": "<RASID_INTERNAL_SERVICE_KEY>" },
  "Pii": {
    "PatternsPath": "/config/pii/patterns.json",
    "CasesPath": "/config/pii/cases.json"
  },
  "RateLimiting": {
    "ScansPerMinute": 10,
    "ScansPerDay": 200,
    "ImagesPerMinute": 5,
    "AuthPerMinutePerIp": 10,
    "RefreshPerMinute": 30,
    "ReportsPerHour": 10,
    "AlertsPublicPerMinute": 60
  },
  "Fcm": {
    "ProjectId": "<RASID_FCM_PROJECT_ID>",
    "CredentialsPath": "<RASID_FCM_CREDENTIALS_PATH>"
  },
  "Cors": { "Origins": ["<RASID_CORS_ORIGINS>"] },
  "Seed": {
    "AdminEmail": "<RASID_SEED_ADMIN_EMAIL>",
    "AdminPassword": "<RASID_SEED_ADMIN_PASSWORD>"
  }
}
```

- 🟩 `Trends:MinK` أقل من 3 ← الـ API يرفض يبدأ.
- 🟩 `Pii:PatternsPath` ناقص أو غير صالح في Production ← الـ API يرفض يبدأ (fail-fast).
- ⬜ مفاتيح الـ LLM (`RASID_LLM_*`) **مش** بتتقرا في `rasid-api`، بتتحقن لـ `rasid-ai` بس.

### 15.2 بيانات البداية (Seed)

|     | ما يُنشأ                                | التفاصيل                                                                            |
| --- | --------------------------------------- | ----------------------------------------------------------------------------------- |
| 🟩  | حساب Admin                              | من قسم `Seed`، فقط لو مفيش أي Admin. للتطوير والعرض بس.                             |
| 🟩  | حسابات تجريبية                          | في بيئة `Development` فقط: User وReviewer تجريبيين. لا تُنفَّذ أبدًا في Production. |
| ⬜  | مجلدات الملفات                          | إنشاء `RASID_TEMP_DIR` إن لم يوجد.                                                  |
| 🟩  | `00-rcsi.sql` و`01-pipelines-login.sql` | بتشتغل من `db/init` قبل أول اتصال للتطبيق وبعد الـ migrations (الثاني).             |

### 15.3 بيئة التطوير المحلية

```bash
# قاعدة البيانات فقط
docker compose --profile core up -d rasid-db
# سكربتات التهيئة (RCSI ثم لاحقًا login الـ pipelines بعد الـ migrations)
# الباك إند
dotnet ef migrations add Initial -p src/Rasid.Infrastructure -s src/Rasid.Api
dotnet ef database update          -p src/Rasid.Infrastructure -s src/Rasid.Api
dotnet run --project src/Rasid.Api

# مع الـ AI والـ pipelines (pipelines بتحتاج ai معاها)
docker compose --profile ai --profile pipelines up
```

- ⬜ الاتصال المحلي بـ `rasid-db` على `127.0.0.1:1433` فقط. على جهاز المطور الحماية من العناوين الخاصة هي H-05 في كود `rasid-ai` بس.
- ⬜ على ويندوز: WSL2 + Docker Desktop، وvolumes بأسماء، و`.gitattributes` بـ `* text=auto eol=lf`.
- ⬜ الأسرار محليًا بـ `dotnet user-secrets`، و`.env` مش في Git.

---

## 16) الاختبارات ومعايير القبول

|     | الوحدة     | السيناريو                                                                         | النتيجة المتوقعة                                                                    |
| --- | ---------- | --------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------- |
| 🟩  | Auth       | تسجيل بإيميل مكرر                                                                 | `409 conflict`                                                                      |
| 🟩  | Auth       | دخول ببيانات غلط                                                                  | `401 unauthorized` برسالة موحدة                                                     |
| 🟩  | Auth       | refresh برمز مستخدم قبل كده                                                       | `401` وكل جلسات المستخدم تتبطل + `auth.refresh_reuse`                               |
| 🟩  | الصلاحيات  | كل endpoint × كل دور (مصفوفة مولّدة)                                              | المسموح `2xx` والباقي `403`/`401` حسب `Permissions`                                 |
| 🟩  | الملكية    | مستخدم يطلب فحص غيره                                                              | `404 not_found`                                                                     |
| 🟩  | الفحص      | `POST /api/scans` نص صحيح                                                         | `202` + `Scans` و`ScanJobs` في معاملة واحدة                                         |
| 🟩  | الفحص      | رابط فيه userinfo أو مش http/https                                                | `400 validation_error`                                                              |
| 🟩  | الفحص      | نص أكبر من 4000                                                                   | `400`                                                                               |
| 🟩  | الصور      | 11 MiB / نوع غلط / أبعاد أكبر من 4096 / animated                                  | `413` / `415` / `422` **قبل** إنشاء Scan                                            |
| 🟩  | Worker     | Workers متوازيين على نفس الـ Job                                                  | claim واحد بس                                                                       |
| 🟩  | Worker     | restart بعد claim                                                                 | الـ Job يتسترد أو يفشل بعد المحاولات/المهلة، ولا نتيجة تانية                        |
| 🟩  | Worker     | deadline عدّى والفحص عالق                                                         | `Failed` بـ `ai_timeout`                                                            |
| 🟩  | الإلغاء    | نتيجة AI بعد `Cancelled` أو الحذف                                                 | ما تكتبش شيء                                                                        |
| 🟩  | الإلغاء    | cancel على `Cancelled` / `Completed`                                              | `200` / `409`                                                                       |
| ⬜  | الإكمال    | إكمال مكرر لنفس الفحص                                                             | الـ Ledger يمنع fact تاني                                                           |
| 🟩  | الإكمال    | فشل في نص المعاملة                                                                | لا `Completed` ولا ledger ولا fact                                                  |
| 🟩  | الـ AI     | وكيل `Failed` لكن الرد صالح                                                       | `Completed`                                                                         |
| 🟩  | الـ AI     | رد غلط schema (`category=null` مع `Safe`...)                                      | `Failed: internal_error` بدون retry                                                 |
| 🟩  | الـ AI     | `503` ثم نجاح                                                                     | retry مرة واحدة                                                                     |
| 🟩  | الـ AI     | `504` / `pii_scrub_failed`                                                        | `Failed` بدون retry                                                                 |
| ⬜  | الـ AI     | رد OCR فاضي (`confidence=0`، `Skipped`)                                           | `Completed`، `Unsure`                                                               |
| 🟩  | البلاغ     | `scanId` و`text` معًا، أو `consentGiven=false`                                    | `400`                                                                               |
| 🟩  | البلاغ     | بلاغ على فحص مش `Completed`                                                       | `409`                                                                               |
| 🟩  | البلاغ     | بلاغ مكرر لنفس الفحص                                                              | `409`                                                                               |
| 🟩  | البلاغ     | فشل الـ scrub                                                                     | `422 pii_scrub_failed` ولا يُحفظ شيء                                                |
| 🟩  | البلاغ     | لقطة البلاغ                                                                       | `phones` و`entities` اتحذفوا، و`links` اتقلّصت للنطاق، ولا `scanId` في ردود الإدارة |
| 🟩  | المراجعة   | `Accept` بدون فئة                                                                 | `400`                                                                               |
| 🟩  | المراجعة   | `Reject`                                                                          | النص والفئة واللقطة والملاحظة اتحذفوا، والحالة بس باقية                             |
| 🟩  | المراجعة   | مراجعة بلاغ مش `PendingReview`                                                    | `409`                                                                               |
| 🟩  | الداخلي    | `GET accepted`                                                                    | FIFO، `limit` يتحترم، `X-Pending-Count` موجود                                       |
| 🟩  | الداخلي    | `outcome` `Ingested` مرتين بنفس النسخة / بنسخة مختلفة / لبلاغ محذوف               | `204` / `409` / `404`                                                               |
| 🟩  | الداخلي    | `Discarded` لبلاغ محذوف                                                           | `204`                                                                               |
| 🟩  | الداخلي    | مفتاح خدمة غلط                                                                    | `401` + `service.key_failed`                                                        |
| 🟩  | الحذف      | `DELETE /api/users/me/data`                                                       | يحذف غير المستوعب ويبقي المستوعب بلا هوية، ويمنع آخر Admin                          |
| ⬜  | الاتجاهات  | بيانات اختبار في التجميعات                                                        | `Σ byCategory + unclassified = Σ byDay`، وأي دومين تحت k مختفي                      |
| ⬜  | الاتجاهات  | `from > to` أو أكتر من 366 يوم                                                    | `400`                                                                               |
| 🟩  | التنبيهات  | القائمة العامة                                                                    | النشط فقط، والمحذوف مش بيظهر                                                        |
| 🟩  | التنبيهات  | `startsAt` في المستقبل                                                            | الـ Push بيتأخر لحد ما يحين                                                         |
| 🟩  | Push       | token غير صالح                                                                    | يتحذف من `Devices`                                                                  |
| 🟩  | الإدارة    | Admin يغيّر دور نفسه أو يشيل آخر Admin                                            | `409`                                                                               |
| 🟩  | الجودة     | نشر تقرير مخالف للـ Schema / مكرر                                                 | `400` / `409`                                                                       |
| 🟩  | الجودة     | `GET` من غير تقرير `egy`                                                          | يرجّع أحدث `open` مع `testSetName`، ولو مفيش خالص `404 model_quality_unavailable`   |
| 🟩  | SQL        | login `rasid_pipelines` يجرّب `SELECT` من `Reports` و`INSERT` في `ScanTrendFacts` | الاتنين بيفشلوا                                                                     |
| 🟩  | الـ logs   | أي request فيه نص/OCR/بلاغ                                                        | sink الاختبار ما فيهوش المحتوى                                                      |
| ⬜  | Rate limit | 11 فحص في الدقيقة لنفس المستخدم                                                   | `429` + `Retry-After`                                                               |
| ⬜  | العقد      | OpenAPI snapshot                                                                  | أي تغيير من غير رفع `info.version` يفشل الـ CI                                      |
| 🟩  | العقد      | PII parity                                                                        | نفس `cases.json` على .NET وPython بنتايج متطابقة                                    |
| 🟩  | الـ scrub  | تداخل جزئي، كلي، سلسلة (A↔B↔C)، تعادل كامل | span واحد وplaceholder أول مطابقة (BD-90) |
| 🟩  | الـ scrub  | مطابقتين متجاورتين من غير تشارك | placeholders منفصلة |
| 🟩  | الـ scrub  | تشكيل وتطويل جوه الـ span وبعد آخر حرف مطابق | الأول بيتشال والتاني بيفضل |
| 🟩  | الـ scrub  | pattern بيطابق نص فاضي في `patterns.json` | فشل التحميل برسالة فيها الـ `id` بس (BD-93) |
| 🟩  | الـ scrub  | مطابقة بطول صفر وقت التشغيل | `ScrubFailedException` |
| 🟩  | الـ scrub  | `normalization` بترتيب غلط أو `flags` في الملف | فشل التحميل |
| 🟩  | الـ scrub  | رقم ديفاناجاري داخل نمط تليفون | ما بيتخفيش (known gap، BD-92) |

### الاختبارات الآلية المقترحة

- ⬜ **Unit Tests** (xUnit): انتقالات الحالة، `AiResultValidator`، خريطة أخطاء الـ AI، حساب HMAC، مصفوفة `Permissions`، المصالحة الحسابية للاتجاهات، منع تسجيل المحتوى. (جزئيًا: بحسب ما اتعمل)
- ⬜ **Integration Tests** (`Testcontainers.MsSql` + WireMock): الـ claim المتزامن، الاسترداد، معاملة الإكمال، سباق الإلغاء/الحذف، البلاغات والمسارات الداخلية، حذف الحساب، صلاحيات SQL، مصفوفة الصلاحيات. (جزئيًا: بحسب ما اتعمل)
- 🟩 **Contract Tests**: JSON Schema لرد الـ AI، OpenAPI snapshot، PII parity.
- ⬜ **E2E** (سكربت): تسجيل ← فحص ← polling ← بلاغ ← مراجعة ← outcome ← اتجاهات.

### بوابات الـ CI (Backend 2)

- 🟩 `dotnet build` + كل الاختبارات.
- 🟩 تطبيق الـ migrations على SQL Server فاضي. (بتتغطى باختبار)
- ⬜ OpenAPI snapshot diff.
- 🟩 PII parity (.NET vs Python على `cases.json`) عبر `pii-cases --json` (BD-91).
- ⬜ `verify-manifests --manifests-only` (من DE) + وجود digest `verify-data` في Git.
- 🟩 `dotnet list package --vulnerable`.
- 🟩 فحص أسرار (لا مفاتيح في Git).

---

## 17) التشغيل والنشر (Docker Compose على VPS)

### 17.1 الخدمات والمتطلبات

|     | الخدمة                                   | Profile   | الشبكات                               | ملاحظات                                                                                                       |
| --- | ---------------------------------------- | --------- | ------------------------------------- | ------------------------------------------------------------------------------------------------------------- |
| ⬜  | `rasid-db`                               | core      | `net-data`                            | `mssql/server:2022-latest`، `MSSQL_PID=Developer` محليًا و`Express` على الـ VPS، `MSSQL_MEMORY_LIMIT_MB=2048` |
| ⬜  | `rasid-api`                              | core      | `net-data` + `net-ai` + `net-egress`  | المنفذ المنشور الوحيد `8080`، يعتمد على `rasid-db` healthy، وmigrations عند البدء                             |
| ⬜  | `rasid-ai`                               | ai        | `net-ai` + `net-kb` + `net-egress`    | مالكه DS، root read-only                                                                                      |
| ⬜  | `rasid-qdrant` / `rasid-kb-init`         | ai        | `net-kb`                              | مالكهم DE                                                                                                     |
| ⬜  | `rasid-models-init`                      | ai        | `net-egress`                          | one-shot يملا `rasid-models` (سكربت DS)                                                                       |
| ⬜  | `rasid-pipelines` / `rasid-pipelines-db` | pipelines | `net-data` + `net-kb` + `net-pipe-db` | **بلا egress عام**، وبتحتاج profile `ai` معاها                                                                |

- ⬜ Volumes بأسماء: `rasid-db-data`، `qdrant-data`، `pipelines-db-data`، `api-tmp`، `rasid-models` (read-only للـ ai والـ pipelines).
- ⬜ كل خدمة فيها `healthcheck` و`depends_on: condition: service_healthy`.
- ⬜ Reverse proxy للـ TLS (مقترح Caddy كـ profile `edge`) والخدمات الداخلية HTTP داخل الشبكة (X-06).
- ⬜ **SSRF:** قاعدة `DOCKER-USER` على الـ VPS تمنع `rasid-ai` من RFC1918 وlink-local وmetadata.

### ميزانية الذاكرة التقديرية للـ VPS 8 GB (تقديرات لازم تتقاس)

|     | الخدمة                                      | تقدير       |
| --- | ------------------------------------------- | ----------- |
| ⬜  | SQL Server (سقف 2 GB)                       | ~2.0 GB     |
| ⬜  | `rasid-ai` بـ `multilingual-e5-small` + OCR | ~1.2–1.8 GB |
| ⬜  | `rasid-ai` بـ `bge-m3` + OCR                | ~3.0–3.5 GB |
| ⬜  | Qdrant                                      | ~0.3–1.0 GB |
| ⬜  | `rasid-pipelines` + PostgreSQL              | ~0.6 GB     |
| ⬜  | `rasid-api` + النظام                        | ~1.2 GB     |

مع `bge-m3` المجموع قريب من 8 GB أو أكتر (BD-06). القرار بعد قياس فعلي.

### 17.2 خطوات التشغيل

1. ⬜ تجهيز `.env` من `.env.example` (أسرار البيئة، مفاتيح مختلفة للـ AI والداخلي والـ JWT والـ HMAC).
2. ⬜ `docker compose --profile core up -d rasid-db` وتشغيل `00-rcsi.sql`.
3. ⬜ تشغيل `rasid-api` (بيطبّق الـ migrations)، وبعدها `01-pipelines-login.sql`.
4. ⬜ `docker compose --profile ai up -d` (kb-init وmodels-init بيشتغلوا مرة واحدة).
5. ⬜ `docker compose --profile pipelines up -d`.
6. ⬜ تشغيل Smoke Tests.

### 17.3 قائمة الفحص بعد التشغيل (Smoke Tests)

|     | الفحص           | كيف                                                 | المتوقع                                      |
| --- | --------------- | --------------------------------------------------- | -------------------------------------------- |
| ⬜  | الصحة           | `GET /health/ready`                                 | `200` (DB متصلة والـ migrations مطبقة)       |
| 🟩  | Swagger         | فتح `/swagger/v1`                                   | مفيش مسارات `/internal`                      |
| ⬜  | التسجيل والدخول | `register` ثم `login`                               | توكنات صالحة                                 |
| ⬜  | فحص نص          | `POST /api/scans` ثم polling                        | `Completed` خلال الحد، أو `Failed` برمز واضح |
| ⬜  | فحص صورة        | `POST /api/scans/image`                             | `202` ثم نتيجة خلال 90 ثانية                 |
| ⬜  | الإلغاء والحذف  | `cancel` ثم `DELETE`                                | المحتوى والملف اتمسحوا                       |
| 🟩  | بلاغ ومراجعة    | بلاغ ← `Accept`                                     | `IngestionState = Pending`                   |
| 🟩  | الـ DE          | `GET /internal/reports/accepted` بمفتاح الخدمة      | المصفوفة، و`401` بمفتاح غلط                  |
| ⬜  | الاتجاهات       | `GET /api/admin/stats/trends`                       | الأرقام متطابقة (مصالحة)                     |
| 🟩  | Push            | إنشاء تنبيه مع جهاز مسجل                            | إشعار على الأندرويد                          |
| ⬜  | الشبكة          | من داخل `rasid-ai`: اتصال بـ `rasid-db` وبعنوان خاص | فاشل                                         |
| ⬜  | الأسرار         | فحص الـ logs                                        | مفيش محتوى ولا مفاتيح                        |

### 17.4 المراقبة والنسخ الاحتياطي

- ⬜ Serilog إلى ملفات يومية مع حذف الأقدم من 30 يومًا، بالحقول المسموحة فقط.
- ⬜ `AiHealthProbe` للوج، و`/health/*` للـ Compose.
- ⬜ `BACKUP DATABASE` دوري لـ volume ثم نسخة خارج الـ VPS.
- ⬜ مراقبة ذاكرة الـ VPS ومساحة SQL Express (حد القاعدة) بشكل دوري.

---

## 18) الربط مع الفرق والقرارات المعلّقة

### 18.1 الربط

|     | الفريق                 | الـ Backend بيسلّم                                                 | الـ Backend محتاج                                                        |
| --- | ---------------------- | ------------------------------------------------------------------ | ------------------------------------------------------------------------ |
| ⬜  | DS (`rasid-ai`)        | OpenAPI + AI stub مطابق للعقد، حدود الحقول والمهل                  | `ai/openapi.yaml` + ملفات stub + JSON Schema تقرير الجودة + تسليم الخدمة |
| ⬜  | DE (`rasid-pipelines`) | migrations الاتجاهات + login مقيّد + `/internal/reports/*`         | `patterns.json` و`cases.json` + Dockerfiles + أوامر CI                   |
| ⬜  | React وFlutter         | OpenAPI وأمثلة الردود (الملحق أ) وقواعد الـ polling والأخطاء       | قائمة الصفحات النهائية                                                   |
| ⬜  | UX/UI                  | أمثلة ردود لكل حالة، الحدود، مفيش progress لكل وكيل، النص كنص عادي | نصوص الأخطاء الافتراضية وصياغتها                                         |

### 18.2 قرارات معلّقة (خارج سلطة الـ Backend)

|     | القرار                                                 | بيعطّل                            |
| --- | ------------------------------------------------------ | --------------------------------- |
| ⬜  | **X-01** مزود LLM والنموذج                             | تفعيل `rasid-ai` الحقيقي          |
| ⬜  | **X-02** مزودو Threat Feeds وFact Check ومالك بياناتهم | وكيلا linkChecker وfactResearcher |
| ⬜  | **X-03** شراء الـ VPS                                  | العرض الجماعي                     |
| ⬜  | **X-04** Firebase project وservice account             | الـ Push                          |
| ⬜  | **X-05** نص إفصاح المزود وموافقة البلاغ                | شاشات التسجيل والبلاغ             |
| ⬜  | **X-06** دومين وTLS                                    | Flutter على جهاز حقيقي            |
| ⬜  | **X-07 / X-08** بروتوكول `test_egy` وتراخيص المصادر    | التقييم النهائي وبناء المعرفة     |
| ⬜  | **X-09** موعد التسليم                                  | كل التقديرات                      |
| ⬜  | **X-10** فصل Reviewer عن Admin                         | واجهة React 2 واختبارات الصلاحية  |
| ⬜  | **X-11** ترخيص مكتبة PSL (الصور اتقفلت بـ D8)          | BD-52                             |
| ⬜  | **X-12** اعتماد H-04 وH-07 (وH-02/H-03) رسميًا         | تفعيل البلاغات والاتجاهات         |
| 🟩  | **X-13** اعتماد عقد الـ PII (`C-DE-01..07` وBD-90..95)، ‏2026-12-26: Backend: Mohamed (2026-12-26)، وDE: Ali Ahmed Farag (2026-12-26)، وDS: Amr Nabil (2026-12-26) | مقفول |

---

## ملحق أ) أمثلة Request / Response

### التسجيل والدخول

```text
POST /api/auth/register
{ "email": "user@example.com", "password": "Passw0rdX", "displayName": "أحمد" }

201 Created
{ "user": { "id": "3b1c2f7e-...", "email": "user@example.com", "role": "User", "createdAt": "2026-11-04T10:00:00Z" },
  "accessToken": "eyJhbGciOi...", "refreshToken": "q8Zt1v...", "expiresInSeconds": 900 }

POST /api/auth/refresh
{ "refreshToken": "q8Zt1v..." }
200 OK
{ "accessToken": "eyJhbGciOi...", "refreshToken": "n3Wk9d...", "expiresInSeconds": 900 }
```

### إنشاء فحص ومتابعته

```text
POST /api/scans
{ "inputType": "Text", "content": "مبروك كسبت جايزة، ادخل على اللينك..." }

202 Accepted
{ "id": "7d1c9b3e-5a0e-4a53-9a77-0f3a1f0b6c11", "status": "Pending", "inputType": "Text", "createdAt": "2026-11-04T10:00:00Z" }

GET /api/scans/7d1c9b3e-...   (أثناء المعالجة)
{
  "id": "7d1c9b3e-...", "status": "Processing", "inputType": "Text", "createdAt": "2026-11-04T10:00:00Z",
  "verdict": null, "category": null, "confidence": null, "summary": null,
  "reasons": [], "sources": [],
  "extracted": { "claims": [], "links": [], "phones": [], "entities": [] },
  "agents": { "messageAnalyzer": "Running", "linkChecker": "Running", "factResearcher": "Running", "verdictWriter": "Running" },
  "error": null
}
```

### نتيجة مكتملة — Dangerous

```json
{
  "id": "7d1c9b3e-...",
  "status": "Completed",
  "inputType": "Text",
  "createdAt": "2026-11-04T10:00:00Z",
  "verdict": "Dangerous",
  "category": "Scam",
  "confidence": 0.93,
  "summary": "الرسالة دي شبه نصب. متدوسش على اللينك.",
  "reasons": [
    "اللينك بيقلّد اسم محفظة إلكترونية.",
    "الرسالة بتستعجلك تدخل بياناتك."
  ],
  "sources": [
    {
      "type": "ThreatFeed",
      "title": "قائمة تصيّد",
      "url": "https://example.org/feed"
    },
    { "type": "ModelAnalysis", "title": "تحليل النظام", "url": null }
  ],
  "extracted": {
    "claims": ["ربحت جايزة"],
    "links": ["http://fake-wallet.example/win"],
    "phones": [],
    "entities": []
  },
  "agents": {
    "messageAnalyzer": "Succeeded",
    "linkChecker": "Succeeded",
    "factResearcher": "Succeeded",
    "verdictWriter": "Succeeded"
  },
  "error": null
}
```

### نتيجة Unsure / Failed / Cancelled

```json
// Unsure (فحص ناجح، category=null مسموح)
{ "status": "Completed", "verdict": "Unsure", "category": null, "confidence": 0.31,
  "summary": "مفيش أدلة كفاية نحكم بيها. اتأكد من المصدر.",
  "sources": [ { "type": "KnowledgeBase", "title": "مصدر من قاعدة المعرفة", "url": null } ],
  "agents": { "messageAnalyzer": "Succeeded", "linkChecker": "Skipped", "factResearcher": "Failed", "verdictWriter": "Succeeded" }, "error": null }

// Failed
{ "status": "Failed", "verdict": null, "category": null, "confidence": null, "summary": null,
  "reasons": [], "sources": [],
  "error": { "code": "ai_timeout", "message": "الفحص أخد وقت أطول من المعتاد. جرّب تاني." } }

// Cancelled
{ "status": "Cancelled", "verdict": null, "category": null, "confidence": null, "summary": null,
  "reasons": [], "sources": [], "error": null }
```

### الإلغاء والحذف

```text
POST /api/scans/7d1c9b3e-.../cancel
200 OK   { ...ScanResult بحالة Cancelled... }

POST /api/scans/7d1c9b3e-.../cancel    (بعد الاكتمال)
409 Conflict
{ "code": "conflict", "message": "الفحص خلص بالفعل.", "traceId": "00-4bf9..." }

DELETE /api/scans/7d1c9b3e-...
204 No Content
```

### البلاغ والمراجعة

```text
POST /api/reports
{ "scanId": "7d1c9b3e-...", "consentGiven": true }
201 Created
{ "id": "a91f0c52-...", "status": "PendingReview", "createdAt": "2026-11-04T10:05:00Z" }

GET /api/admin/reports/a91f0c52-...        (Reviewer)
{ "id": "a91f0c52-...", "status": "PendingReview",
  "cleanedText": "مبروك كسبت جايزة، ادخل على [LINK]...",
  "analysisSnapshot": { "verdict": "Dangerous", "category": "Scam", "confidence": 0.93,
                        "sources": [ ... ], "agents": { ... },
                        "summary": "...", "reasons": [ ... ],
                        "extracted": { "claims": [ ... ], "links": [ "fake-wallet.example" ] } },
  "category": "Scam", "consentGiven": true, "decision": null, "note": null,
  "submittedAt": "2026-11-04T10:05:00Z", "reviewedAt": null }

PUT /api/admin/reports/a91f0c52-.../review
{ "decision": "Accept", "category": "Scam", "note": "نصب واضح" }
200 OK   { ...AdminReportDetail (analysisSnapshot = null)... }
```

### المسارات الداخلية (الـ DE)

```text
GET /internal/reports/accepted?limit=100        X-Service-Key: <RASID_INTERNAL_SERVICE_KEY>
200 OK      X-Pending-Count: 3
[ { "reportId": "a91f0c52-...", "cleanedText": "...", "category": "Scam" } ]

POST /internal/reports/a91f0c52-.../outcome
{ "outcome": "Ingested", "datasetVersion": "ds-2026-11-04" }
204 No Content

POST /internal/reports/a91f0c52-.../outcome      (بلاغ اتحذف مع حساب مستخدم)
{ "outcome": "Ingested", "datasetVersion": "ds-2026-11-04" }
404 Not Found   { "code": "not_found", "message": "...", "traceId": "..." }   // الـ DE يمسح نقطة Qdrant ونسخة staging
```

### الاتجاهات وتقرير الجودة

```text
GET /api/admin/stats/trends?from=2026-10-05&to=2026-11-04       (Reviewer)
200 OK
{ "from": "2026-10-05", "to": "2026-11-04",
  "byCategory": [ { "category": "Scam", "count": 42 }, { "category": "Misinformation", "count": 17 }, { "category": "Normal", "count": 30 } ],
  "unclassifiedCount": 6,
  "topDomains": [ { "domain": "fake-wallet.example", "count": 9 } ],
  "byDay": [ { "date": "2026-11-03", "count": 12 } ] }
// Σ byCategory (89) + unclassifiedCount (6) = Σ byDay (95)

GET /api/admin/stats/model-quality                               (Admin)
200 OK     { "modelVersion": "rasid-20261104-ab12cd3-r1", "testSetVersion": "test_egy-v1", "testSetName": "Egy", ... }
404        { "code": "model_quality_unavailable", "message": "مفيش تقرير جودة منشور لسه.", "traceId": "..." }
```

### التنبيهات والأجهزة وحذف البيانات

```text
POST /api/admin/alerts          (Reviewer)
{ "title": "حملة نصب باسم محفظة", "description": "انتبه من رسايل...", "startsAt": null, "endsAt": null }
201 Created
{ "id": "5c2e...", "title": "حملة نصب باسم محفظة", "description": "انتبه من رسايل...",
  "startsAt": "2026-11-04T11:00:00Z", "endsAt": null, "createdAt": "2026-11-04T11:00:00Z" }

POST /api/devices
{ "platform": "Android", "token": "fcm-token..." }
201 Created   { "id": "d41a...", "registeredAt": "2026-11-04T11:02:00Z" }

DELETE /api/users/me/data
{ "confirmation": true }
200 OK   { "deleted": true, "deletedCounts": { "scans": 12, "reports": 1, "devices": 1, "sessions": 2 } }
```

### أخطاء عامة

```text
400 Bad Request
{ "code": "validation_error", "message": "المدخلات غير صالحة.",
  "details": [ { "field": "content", "message": "مطلوب" } ],
  "traceId": "00-4bf92f3577b34da6a3ce929d0e0e4736-00f067aa0ba902b7-01" }

429 Too Many Requests      Retry-After: 30
{ "code": "rate_limited", "message": "كتر عليك الطلبات، جرّب بعد شوية.", "traceId": "..." }
```

---

## ملحق ب) سكريبت قاعدة البيانات (T-SQL)

- ⬜ المرجع التنفيذي هو **EF Core Migrations**؛ هذا السكريبت للمراجعة أو للطوارئ.
- ⬜ توليد سكريبت الـ Migrations: `dotnet ef migrations script --idempotent -o schema.sql`

```sql
-- Rasid | SQL Server 2022 | مرجع للـ Schema (الأساس هو EF Core Migrations)

CREATE TABLE dbo.Users (
  Id uniqueidentifier NOT NULL DEFAULT NEWSEQUENTIALID() PRIMARY KEY,
  Email nvarchar(256) NOT NULL,
  DisplayName nvarchar(60) NOT NULL,
  PasswordHash nvarchar(500) NOT NULL,
  Role nvarchar(20) NOT NULL DEFAULT N'User' CHECK (Role IN (N'User', N'Reviewer', N'Admin')),
  Status nvarchar(20) NOT NULL DEFAULT N'Active' CHECK (Status IN (N'Active', N'Disabled')),
  CreatedAt datetime2 NOT NULL DEFAULT SYSUTCDATETIME(),
  UpdatedAt datetime2 NULL,
  CONSTRAINT UQ_Users_Email UNIQUE (Email)
);

CREATE TABLE dbo.RefreshTokens (
  Id uniqueidentifier NOT NULL DEFAULT NEWSEQUENTIALID() PRIMARY KEY,
  UserId uniqueidentifier NOT NULL REFERENCES dbo.Users(Id) ON DELETE CASCADE,
  SessionId uniqueidentifier NOT NULL,
  TokenHash char(64) NOT NULL,
  DeviceId uniqueidentifier NULL,
  CreatedAt datetime2 NOT NULL DEFAULT SYSUTCDATETIME(),
  ExpiresAt datetime2 NOT NULL,
  RevokedAt datetime2 NULL,
  ReplacedById uniqueidentifier NULL,
  CONSTRAINT UQ_RefreshTokens_TokenHash UNIQUE (TokenHash)
);
CREATE INDEX IX_RefreshTokens_User_Session ON dbo.RefreshTokens(UserId, SessionId);

CREATE TABLE dbo.Scans (
  Id uniqueidentifier NOT NULL DEFAULT NEWSEQUENTIALID() PRIMARY KEY,
  UserId uniqueidentifier NOT NULL REFERENCES dbo.Users(Id) ON DELETE CASCADE,
  InputType nvarchar(10) NOT NULL CHECK (InputType IN (N'Text', N'Link', N'Image')),
  Status nvarchar(20) NOT NULL CHECK (Status IN (N'Pending', N'Processing', N'Completed', N'Failed', N'Cancelled')),
  Content nvarchar(max) NULL,
  TempFileRef nvarchar(100) NULL,
  DeadlineAt datetime2 NOT NULL,
  ErrorCode nvarchar(40) NULL,
  CreatedAt datetime2 NOT NULL DEFAULT SYSUTCDATETIME(),
  CompletedAt datetime2 NULL
);
CREATE INDEX IX_Scans_User_CreatedAt ON dbo.Scans(UserId, CreatedAt DESC);
CREATE INDEX IX_Scans_Status_Deadline ON dbo.Scans(Status, DeadlineAt);

CREATE TABLE dbo.ScanResults (
  ScanId uniqueidentifier NOT NULL PRIMARY KEY REFERENCES dbo.Scans(Id) ON DELETE CASCADE,
  Verdict nvarchar(20) NOT NULL CHECK (Verdict IN (N'Safe', N'Suspicious', N'Dangerous', N'Unsure')),
  Category nvarchar(20) NULL CHECK (Category IS NULL OR Category IN (N'Scam', N'Misinformation', N'Normal')),
  Confidence decimal(5,4) NOT NULL CHECK (Confidence BETWEEN 0 AND 1),
  SummaryJson nvarchar(max) NOT NULL,
  ReasonsJson nvarchar(max) NOT NULL,
  ExtractedJson nvarchar(max) NOT NULL,
  AgentsJson nvarchar(max) NOT NULL,
  OcrText nvarchar(max) NULL,
  CONSTRAINT CK_ScanResults_Category CHECK (Category IS NOT NULL OR Verdict = N'Unsure')
);

CREATE TABLE dbo.Evidence (
  Id uniqueidentifier NOT NULL DEFAULT NEWSEQUENTIALID() PRIMARY KEY,
  ScanId uniqueidentifier NOT NULL REFERENCES dbo.Scans(Id) ON DELETE CASCADE,
  Type nvarchar(20) NOT NULL CHECK (Type IN (N'ThreatFeed', N'FactCheck', N'KnowledgeBase', N'UserReports', N'ModelAnalysis')),
  Title nvarchar(300) NOT NULL,
  Url nvarchar(2048) NULL,
  Ordinal int NOT NULL
);
CREATE INDEX IX_Evidence_Scan ON dbo.Evidence(ScanId, Ordinal);

CREATE TABLE dbo.ScanJobs (
  Id uniqueidentifier NOT NULL DEFAULT NEWSEQUENTIALID() PRIMARY KEY,
  ScanId uniqueidentifier NOT NULL REFERENCES dbo.Scans(Id) ON DELETE CASCADE,
  State nvarchar(20) NOT NULL CHECK (State IN (N'Queued', N'Running', N'Completed', N'Failed', N'Cancelled')),
  AttemptCount int NOT NULL DEFAULT 0,
  NextAttemptAt datetime2 NOT NULL,
  LeaseUntil datetime2 NULL,
  WorkerId nvarchar(64) NULL,
  LastErrorCode nvarchar(40) NULL,
  TempFileRef nvarchar(100) NULL,
  CreatedAt datetime2 NOT NULL DEFAULT SYSUTCDATETIME(),
  UpdatedAt datetime2 NOT NULL DEFAULT SYSUTCDATETIME(),
  CONSTRAINT UQ_ScanJobs_Scan UNIQUE (ScanId)
);
CREATE INDEX IX_ScanJobs_State_Next ON dbo.ScanJobs(State, NextAttemptAt);

CREATE TABLE dbo.Reports (
  Id uniqueidentifier NOT NULL DEFAULT NEWSEQUENTIALID() PRIMARY KEY,
  UserId uniqueidentifier NULL REFERENCES dbo.Users(Id),
  ScanId uniqueidentifier NULL REFERENCES dbo.Scans(Id) ON DELETE SET NULL,
  Status nvarchar(20) NOT NULL CHECK (Status IN (N'PendingReview', N'Accepted', N'Rejected')),
  CleanedText nvarchar(max) NULL,
  Category nvarchar(20) NULL CHECK (Category IS NULL OR Category IN (N'Scam', N'Misinformation', N'Normal')),
  AnalysisSnapshotJson nvarchar(max) NULL,
  ConsentGiven bit NOT NULL CHECK (ConsentGiven = 1),
  IngestionState nvarchar(20) NOT NULL DEFAULT N'None' CHECK (IngestionState IN (N'None', N'Pending', N'Ingested')),
  DatasetVersion nvarchar(64) NULL,
  ReviewNote nvarchar(500) NULL,
  CreatedAt datetime2 NOT NULL DEFAULT SYSUTCDATETIME(),
  ReviewedAt datetime2 NULL,
  ReviewedBy uniqueidentifier NULL,
  RowVersion rowversion NOT NULL
);
CREATE UNIQUE INDEX UX_Reports_User_Scan ON dbo.Reports(UserId, ScanId) WHERE UserId IS NOT NULL AND ScanId IS NOT NULL;
CREATE INDEX IX_Reports_Status_Ingestion ON dbo.Reports(Status, IngestionState, ReviewedAt);

CREATE TABLE dbo.ReviewDecisions (
  Id uniqueidentifier NOT NULL DEFAULT NEWSEQUENTIALID() PRIMARY KEY,
  ReportId uniqueidentifier NOT NULL REFERENCES dbo.Reports(Id) ON DELETE CASCADE,
  ReviewerId uniqueidentifier NOT NULL,
  Decision nvarchar(10) NOT NULL CHECK (Decision IN (N'Accept', N'Reject')),
  DecidedAt datetime2 NOT NULL DEFAULT SYSUTCDATETIME()
);

CREATE TABLE dbo.Devices (
  Id uniqueidentifier NOT NULL DEFAULT NEWSEQUENTIALID() PRIMARY KEY,
  UserId uniqueidentifier NOT NULL REFERENCES dbo.Users(Id) ON DELETE CASCADE,
  Platform nvarchar(10) NOT NULL CHECK (Platform IN (N'Android')),
  Token nvarchar(450) NOT NULL,   -- 900 بايت: داخل حد الفهرس الفريد
  RegisteredAt datetime2 NOT NULL DEFAULT SYSUTCDATETIME(),
  CONSTRAINT UQ_Devices_Token UNIQUE (Token)
);

CREATE TABLE dbo.Alerts (
  Id uniqueidentifier NOT NULL DEFAULT NEWSEQUENTIALID() PRIMARY KEY,
  Title nvarchar(120) NOT NULL,
  Description nvarchar(2000) NOT NULL,
  StartsAt datetime2 NOT NULL,
  EndsAt datetime2 NULL,
  CreatedAt datetime2 NOT NULL DEFAULT SYSUTCDATETIME(),
  CreatedBy uniqueidentifier NOT NULL,
  PushSentAt datetime2 NULL,
  DeletedAt datetime2 NULL,
  CONSTRAINT CK_Alerts_Dates CHECK (EndsAt IS NULL OR EndsAt >= StartsAt)
);

CREATE TABLE dbo.AuditLogs (
  Id uniqueidentifier NOT NULL DEFAULT NEWSEQUENTIALID() PRIMARY KEY,
  ActorId uniqueidentifier NOT NULL,            -- بدون FK عمدًا
  Action nvarchar(50) NOT NULL,
  TargetType nvarchar(50) NULL,
  TargetId nvarchar(100) NULL,
  CreatedAt datetime2 NOT NULL DEFAULT SYSUTCDATETIME()
);
CREATE INDEX IX_AuditLogs_Action_CreatedAt ON dbo.AuditLogs(Action, CreatedAt DESC);

CREATE TABLE dbo.ModelQualityReports (
  Id uniqueidentifier NOT NULL DEFAULT NEWSEQUENTIALID() PRIMARY KEY,
  ModelVersion nvarchar(100) NOT NULL,
  TestSetVersion nvarchar(100) NOT NULL,
  TestSetName nvarchar(10) NOT NULL CHECK (TestSetName IN (N'Open', N'Egy')),
  SchemaVersion int NOT NULL,
  ReportJson nvarchar(max) NOT NULL,
  EvaluatedAt datetime2 NOT NULL,
  PublishedAt datetime2 NOT NULL DEFAULT SYSUTCDATETIME(),
  PublishedBy uniqueidentifier NOT NULL,
  CONSTRAINT UQ_ModelQuality_Model_TestSet UNIQUE (ModelVersion, TestSetVersion)
);
CREATE INDEX IX_ModelQuality_TestSet_Eval ON dbo.ModelQualityReports(TestSetName, EvaluatedAt DESC);

CREATE TABLE dbo.TrendIngestionLedger (
  Id bigint IDENTITY(1,1) PRIMARY KEY,
  KeyVersion nvarchar(10) NOT NULL,
  DedupKey char(64) NOT NULL,
  CommittedAt datetime2 NOT NULL DEFAULT SYSUTCDATETIME(),
  CONSTRAINT UQ_TrendLedger UNIQUE (KeyVersion, DedupKey)
);

CREATE TABLE dbo.ScanTrendFacts (
  Id bigint IDENTITY(1,1) PRIMARY KEY,
  [Day] date NOT NULL,
  Category nvarchar(20) NULL,
  Verdict nvarchar(20) NOT NULL,
  Domain varchar(253) NULL
);
CREATE INDEX IX_ScanTrendFacts_Day ON dbo.ScanTrendFacts([Day]) INCLUDE (Category, Verdict, Domain);

CREATE TABLE dbo.TrendDailyCategoryCounts (
  Id bigint IDENTITY(1,1) PRIMARY KEY,
  [Day] date NOT NULL,
  Category nvarchar(20) NULL,           -- NULL = غير مصنف (Unsure)
  [Count] int NOT NULL CHECK ([Count] >= 0),
  CONSTRAINT CK_TrendCat CHECK (Category IS NULL OR Category IN (N'Scam', N'Misinformation', N'Normal'))
);
CREATE UNIQUE INDEX UX_TrendCat_Day ON dbo.TrendDailyCategoryCounts([Day], Category);

CREATE TABLE dbo.TrendDailyDomainCounts (
  Id bigint IDENTITY(1,1) PRIMARY KEY,
  [Day] date NOT NULL,
  Domain varchar(253) NOT NULL,
  [Count] int NOT NULL CHECK ([Count] > 0)
);
CREATE UNIQUE INDEX UX_TrendDom_Day ON dbo.TrendDailyDomainCounts([Day], Domain);
```

### سكربتات التهيئة (`db/init`)

```sql
-- 00-rcsi.sql: مرة واحدة قبل ما rasid-api يتصل (اسم القاعدة افتراض)
ALTER DATABASE [rasid] SET READ_COMMITTED_SNAPSHOT ON WITH ROLLBACK IMMEDIATE;

-- 01-pipelines-login.sql: بعد الـ migrations
CREATE LOGIN rasid_pipelines WITH PASSWORD = '<من البيئة>';
CREATE USER  rasid_pipelines FOR LOGIN rasid_pipelines;
GRANT SELECT ON dbo.ScanTrendFacts TO rasid_pipelines;
GRANT SELECT, INSERT, UPDATE, DELETE ON dbo.TrendDailyCategoryCounts TO rasid_pipelines;
GRANT SELECT, INSERT, UPDATE, DELETE ON dbo.TrendDailyDomainCounts   TO rasid_pipelines;
-- أي جدول تاني: ما فيش GRANT
```

---

_نهاية المرجع._
