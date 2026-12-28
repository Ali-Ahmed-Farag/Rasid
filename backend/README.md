# Rasid Backend

‏API منصة راصد: ASP.NET Core 8 وEF Core 8 على SQL Server، بطريقة Clean Architecture.

الأوامر كلها PowerShell، ومن داخل فولدر `backend/` إلا لو مكتوب غير كده.

> سطر `Read-Host` بيستنى منك إدخال، فشغّله **لوحده** وبعدين الصق الباقي.

## المتطلبات

- Git وDocker Desktop (على ويندوز: WSL2)
- .NET 8 SDK
- أداة EF: ‏`dotnet tool install --global dotnet-ef --version 8.*` (للـ migrations بس)

## الهيكل

| الفولدر | المحتوى |
|---|---|
| `src/Rasid.Domain` | الكيانات والقواعد، من غير أي اعتماديات |
| `src/Rasid.Application` | الخدمات والـ DTOs والـ validators |
| `src/Rasid.Infrastructure` | قاعدة البيانات والـ AI gateway والـ PII والصور |
| `src/Rasid.Api` | الـ controllers والإعدادات والـ workers |
| `tests/` | اختبارات xUnit |
| `tools/` | ‏`Rasid.AiStub` (بديل `rasid-ai` للتطوير) و`smoke.ps1` |
| `db/init/` | سكربتات SQL للتهيئة |

## 1) Build والاختبارات

```powershell
dotnet build Rasid.sln -c Release -warnaserror
dotnet test Rasid.sln -c Release
```

الاختبارات محتاجة Docker شغال (Testcontainers بيشغّل SQL Server 2022).

## 2) SQL Server محلي

لو عندك SQL Server جاهز، استخدم الـ connection string بتاعه وعدّي القسم ده. اختار كلمة سر من **حروف وأرقام بس**، 8 على الأقل وفيها كبير وصغير ورقم.

```powershell
$sqlPassword = Read-Host "SQL sa password"
```

```powershell
docker run -d --name rasid-db -e ACCEPT_EULA=Y -e "MSSQL_SA_PASSWORD=$sqlPassword" `
  -p 127.0.0.1:14333:1433 mcr.microsoft.com/mssql/server:2022-latest
Start-Sleep 30

docker cp db/init rasid-db:/tmp/init
docker exec rasid-db /opt/mssql-tools18/bin/sqlcmd -C -b -S localhost -U sa -P $sqlPassword `
  -v DatabaseName=Rasid -i /tmp/init/00-rcsi.sql
```

‏`00-rcsi.sql` بيعمل القاعدة لو مش موجودة، ويشغّل `READ_COMMITTED_SNAPSHOT`. يتشغل **قبل** ما الـ API يتصل.

الـ container مربوط على IPv4 بس، فاستخدم `127.0.0.1` مش `localhost`. ولو فتحت terminal جديد، رجّع كلمة السر من الـ container:

```powershell
$sqlPassword = docker exec rasid-db printenv MSSQL_SA_PASSWORD
```

## 3) متغيرات البيئة

**مفيش أي سر يتكتب في الريبو.** اضبطها في الـ terminal اللي هيشغّل الـ API:

```powershell
function New-Secret {
    $bytes = New-Object byte[] 32
    [Security.Cryptography.RandomNumberGenerator]::Create().GetBytes($bytes)
    [Convert]::ToBase64String($bytes)
}

$env:RASID_SQL_CONNECTION       = "Server=127.0.0.1,14333;Database=Rasid;User Id=sa;Password=$sqlPassword;TrustServerCertificate=True"
$env:RASID_JWT_SIGNING_KEY      = New-Secret
$env:RASID_AI_BASE_URL          = "http://localhost:8000"
$env:RASID_AI_SERVICE_KEY       = "stub-key"
$env:RASID_INTERNAL_SERVICE_KEY = New-Secret
$env:RASID_PII_PATTERNS_PATH    = (Resolve-Path ..\data-engineering\contracts\pii\patterns.json).Path
$env:RASID_TREND_HMAC_CURRENT   = "v1"
$env:RASID_TREND_HMAC_KEYS      = @{ v1 = New-Secret } | ConvertTo-Json -Compress
```

وبعدين كلمة سر حسابات التطوير (حروف وأرقام، 8 على الأقل):

```powershell
$env:RASID_SEED_DEV_PASSWORD = Read-Host "Dev accounts password"
```

| المتغير | الافتراضي | ملاحظات |
|---|---|---|
| `RASID_SQL_CONNECTION` | | **إلزامي** |
| `RASID_JWT_SIGNING_KEY` | | **إلزامي**، 32 بايت على الأقل |
| `RASID_JWT_ISSUER` / `RASID_JWT_AUDIENCE` | `rasid` / `rasid-clients` | |
| `RASID_ACCESS_TOKEN_MINUTES` / `RASID_REFRESH_TOKEN_DAYS` | `15` / `30` | |
| `RASID_AI_BASE_URL` | `http://rasid-ai:8000` | محليًا: الـ stub |
| `RASID_AI_SERVICE_KEY` | | مفتاح `rasid-ai` |
| `RASID_AI_TIMEOUT_TEXT_S` / `RASID_AI_TIMEOUT_IMAGE_S` | `25` / `80` | |
| `RASID_SCAN_DEADLINE_TEXT_S` / `RASID_SCAN_DEADLINE_IMAGE_S` | `28` / `85` | |
| `RASID_INTERNAL_SERVICE_KEY` | | لمسارات `/internal/*`، ولازم يختلف عن مفتاح الـ AI |
| `RASID_PII_PATTERNS_PATH` | | إلزامي في Production |
| `RASID_TEMP_DIR` | فولدر `rasid-tmp` تحت temp النظام | ملفات الصور المؤقتة |
| `RASID_TREND_HMAC_KEYS` / `RASID_TREND_HMAC_CURRENT` | | شوف «مفاتيح الاتجاهات» |
| `RASID_FCM_PROJECT_ID` / `RASID_FCM_CREDENTIALS_PATH` | | Push. لو ناقصين أو الملف مش مقروء، التطبيق يقوم والـ push متوقف. ملف الـ service account ما يترفعش على Git |
| `RASID_TRENDS_MIN_K` | `5` | أقل من `3` = التطبيق ما يبدأش |
| `RASID_CORS_ORIGINS` | فاضي | مفصولة بفاصلة |
| `RASID_SEED_ADMIN_EMAIL` / `RASID_SEED_ADMIN_PASSWORD` | | أول Admin، ومش في Production |
| `RASID_SEED_DEV_PASSWORD` | | حسابات `user@rasid.local` و`reviewer@rasid.local`، في Development بس |

### مفاتيح الاتجاهات

بتمنع عدّ نفس الفحص مرتين. كل سر 32 حرف على الأقل.

- من غير مفاتيح صالحة: **Production ما يبدأش**، وفي Development التطبيق بيقوم بس **إكمال الفحوصات بيفشل**.
- للتغيير: ضيف `v2` في `RASID_TREND_HMAC_KEYS`، **وسيب `v1`**، وخلي `RASID_TREND_HMAC_CURRENT="v2"`. ما تمسحش إصدار قديم.

## 4) التشغيل

Terminal للـ stub:

```powershell
dotnet run --project tools/Rasid.AiStub        # http://localhost:8000
```

Terminal للـ API (بعد متغيرات قسم 3):

```powershell
dotnet run --project src/Rasid.Api             # http://localhost:64495
```

الـ migrations بتتطبق لوحدها عند البدء (إلا لو `Database__MigrateOnStartup=false`).

| الرابط | الاستخدام |
|---|---|
| `http://localhost:64495/swagger` | التوثيق (Development بس) |
| `http://localhost:64495/health/live` | العملية شغالة |
| `http://localhost:64495/health/ready` | القاعدة متصلة والـ migrations متطبقة |

## 5) Smoke

والـ API والـ stub شغالين:

```powershell
powershell -ExecutionPolicy Bypass -File tools\smoke.ps1
powershell -ExecutionPolicy Bypass -File tools\smoke.ps1 -Reports
powershell -ExecutionPolicy Bypass -File tools\smoke.ps1 -Trends
powershell -ExecutionPolicy Bypass -File tools\smoke.ps1 -Admin
```

‏`-Reports` و`-Trends` محتاجين `RASID_SEED_DEV_PASSWORD` في terminal السكربت، و`-Reports` محتاج كمان `RASID_INTERNAL_SERVICE_KEY`، وبنفس قيم الـ API.

‏`-Admin` محتاج `RASID_SEED_ADMIN_EMAIL` و`RASID_SEED_ADMIN_PASSWORD` في الـ terminalين. اضبطهم **قبل** تشغيل الـ API عشان يعمل الحساب (كلمة السر: من 8 لـ 64 حرف وفيها حرف ورقم). لو الإيميل موجود قبل كده، كلمة سره القديمة هي اللي شغالة. السكربت بينشر تقرير جودة `smoke` بتاريخ قديم وبيفضل في القاعدة، ولو الـ push متفعل ممكن التنبيه التجريبي يتبعت، فشغّله على dev بس.

### Push (FCM)

محتاج مشروع Firebase وملف service account (لسه معلق: X-04). حط الملف **برّه الريبو** واضبط:

```powershell
$env:RASID_FCM_PROJECT_ID       = Read-Host "Firebase project id"
$env:RASID_FCM_CREDENTIALS_PATH = Read-Host "Path to service account json"
```

من غيرهم التنبيهات شغالة، والإرسال بس هو اللي متوقف. **الإرسال الحقيقي لسه ما اتجربش.**

## 6) Login للـ pipelines (الـ DE)

بعد ما الـ API يطبّق الـ migrations:

```powershell
$pipelinesPassword = Read-Host "rasid_pipelines password (letters and digits)"
```

```powershell
docker exec rasid-db /opt/mssql-tools18/bin/sqlcmd -C -b -S localhost -U sa -P $sqlPassword `
  -v DatabaseName=Rasid "PipelinesPassword=$pipelinesPassword" -i /tmp/init/01-pipelines-login.sql
```

‏`rasid_pipelines` له `SELECT` على `ScanTrendFacts`، وقراءة وكتابة على `TrendDailyCategoryCounts` و`TrendDailyDomainCounts`، **ولا حاجة تانية**. السكربتين آمنين لو اتشغلوا تاني.

## 7) Docker

من **جذر الريبو**:

```powershell
docker build -t rasid-api backend
docker run -d --name rasid-api -p 8088:8080 `
  -v "${PWD}\data-engineering\contracts\pii:/app/contracts/pii:ro" `
  -e ASPNETCORE_ENVIRONMENT=Development `
  -e Database__MigrateOnStartup=false `
  -e Workers__Enabled=false `
  -e RASID_SQL_CONNECTION="Server=unused;Database=unused;Integrated Security=true" `
  -e RASID_JWT_SIGNING_KEY="$([guid]::NewGuid().ToString('N'))" `
  rasid-api
Start-Sleep 5
curl.exe -i -m 10 http://localhost:8088/health/live
docker rm -f rasid-api
```

ده فحص إن الصورة بتقوم بس، من غير قاعدة. الصورة بتشتغل بمستخدم مش root، ومفيهاش أسرار ولا ملفات PII. التشغيل الكامل بـ Docker Compose لسه (G9).

## 8) Migration جديدة

```powershell
dotnet ef migrations add <Name> -p src/Rasid.Infrastructure -s src/Rasid.Api
```

محتاجة `RASID_SQL_CONNECTION` متظبط (أي قيمة تكفي للتوليد).

## التوثيق

- العقد: [`docs/backend/Rasid-Backend-Master-Spec.md`](../docs/backend/Rasid-Backend-Master-Spec.md)
- مرجع التنفيذ والقرارات: [`docs/backend/Rasid-Backend-Implementation-Reference.md`](../docs/backend/Rasid-Backend-Implementation-Reference.md)
- هيكل الملفات: [`docs/backend/PROJECT-STRUCTURE.md`](../docs/backend/PROJECT-STRUCTURE.md)
- ملاحظات الواجهات: [`docs/frontend/frontend-notes.md`](../docs/frontend/frontend-notes.md)
