# RUNBOOK — راصد Backend على MonsterASP.NET المجاني

> G9 المرحلة A. آخر تحقق على الاستضافة: 2026-12-30.
> **ده مش Production Readiness.** الموقع للتطوير والتكامل بس، ومن غير بيانات حقيقية.

## 1) نظرة سريعة

| البند | القيمة |
|---|---|
| الرابط | `https://r-asid.runasp.net` |
| Swagger | `https://r-asid.runasp.net/swagger` (مفتوح مؤقتًا للـ React وFlutter) |
| قاعدة البيانات | MSSQL على نفس الاستضافة |
| الـ AI | `https://rasid-ai-one.vercel.app` بوضع `offline-bilingual-draft` |

## 2) متغيرات البيئة

من لوحة التحكم: **Websites ← الموقع ← Scripting ← Environment variables**. بعد أي تغيير اعمل **Restart**.
الأسرار مكانها هنا بس (D61). ممنوع تدخل Git أو الشات.

| المتغير | القيمة |
|---|---|
| `ASPNETCORE_ENVIRONMENT` | `Production` |
| `RASID_SQL_CONNECTION` | **سر** — من صفحة القاعدة (الـ local) |
| `RASID_JWT_SIGNING_KEY` | **سر** — 32 بايت على الأقل |
| `RASID_INTERNAL_SERVICE_KEY` | **سر** — لازم يختلف عن مفتاح الـ AI |
| `RASID_AI_BASE_URL` | `https://rasid-ai-one.vercel.app` |
| `RASID_AI_SERVICE_KEY` | **سر** — نفس القيمة اللي على Vercel |
| `RASID_TREND_HMAC_CURRENT` | `v1` |
| `RASID_TREND_HMAC_KEYS` | **سر** — `{"v1":"..."}` |
| `RASID_PII_PATTERNS_PATH` | `contracts/pii/patterns.json` |
| `Image__MaxBytes` | `4194304` |
| `Swagger__Enabled` | `true` |
| `RASID_CORS_ORIGINS` | فاضي دلوقتي. يتضاف فيه origin الـ React لما يتنشر |

## 3) النشر

المطلوب: .NET 8 SDK وWeb Deploy، وWebDeploy متفعل من صفحة **Deploy** للموقع.

```powershell
Set-Location D:\projects-frelance\Rasid
git switch main
git pull
powershell -ExecutionPolicy Bypass -File backend\tools\deploy-monster.ps1 -SiteId site123083
```

- السكريبت بيسأل على كلمة سر WebDeploy كل مرة ومش بيخزنها.
- الـ migrations بتتطبق لوحدها عند بدء التطبيق (D58).

### أول مرة بس (قاعدة فاضية)

1. حط `ASPNETCORE_ENVIRONMENT=Staging` و`RASID_SEED_ADMIN_EMAIL` و`RASID_SEED_ADMIN_PASSWORD` (D64).
2. انشر، واتأكد إن دخول الـ Admin شغال.
3. رجّع `Production`، وامسح متغيرين الـ seed، واعمل **Restart**.

## 4) التأكد بعد النشر

```powershell
$base = "https://r-asid.runasp.net"
(Invoke-WebRequest "$base/health/ready" -UseBasicParsing).Content
curl.exe -s -o NUL -w "%{http_code} %{redirect_url}`n" http://r-asid.runasp.net/health/ready
Invoke-RestMethod https://rasid-ai-one.vercel.app/v1/health
```

المتوقع: `Healthy`، وبعدها `307` لرابط `https`، والـ AI `degraded` (طبيعي في الوضع التجريبي).

فحص نص بيوزر عادي (الـ Admin بياخد `403` على الفحوصات):

```powershell
$email = Read-Host "User email"
$sec = Read-Host "Password" -AsSecureString
$pass = [System.Net.NetworkCredential]::new('', $sec).Password
$login = Invoke-RestMethod "$base/api/auth/login" -Method Post -ContentType "application/json" -Body (@{ email = $email; password = $pass } | ConvertTo-Json)
$h = @{ Authorization = "Bearer $($login.accessToken)" }
$scan = Invoke-RestMethod "$base/api/scans" -Method Post -Headers $h -ContentType "application/json" -Body (@{ inputType = "Text"; content = "You won a prize, send your code" } | ConvertTo-Json)
Start-Sleep -Seconds 20
Invoke-RestMethod "$base/api/scans/$($scan.id)" -Headers $h
```

المتوقع: `Completed` و`Unsure`.

## 5) الرجوع لنسخة أقدم

```powershell
git switch --detach <commit>
powershell -ExecutionPolicy Bypass -File backend\tools\deploy-monster.ps1 -SiteId site123083
git switch main
```

الـ migrations **مش بترجع** مع الكود. لو النسخة الأقدم قبل migration جديدة، راجع التوافق الأول.

## 6) تغيير الأسرار

- **`RASID_JWT_SIGNING_KEY`:** الـ access tokens القديمة كلها بتبطل.
- **`RASID_AI_SERVICE_KEY`:** يتغير على Vercel وعلى اللوحة في نفس الوقت.
- **`RASID_TREND_HMAC_KEYS`:** ضيف إصدار جديد (`v2`) وخليه `CURRENT`، وسيب القديم.
- **لو سر اتسرّب أو اتعمله commit:** غيّره فورًا. مسحه من الملفات مش كفاية لأن الريبو public والـ history مقروءة.

## 7) أعطال شائعة

| العرض | السبب المحتمل | الحل |
|---|---|---|
| `/health/ready` = `Unhealthy` | القاعدة أو الـ migrations | راجع `RASID_SQL_CONNECTION` |
| الفحص بيفشل | `RASID_AI_BASE_URL` أو المفتاح | راجع القيمتين، وافتح `/v1/health` |
| `403` على `/api/scans` | داخل بحساب Admin | ادخل بيوزر عادي |
| `413` على رفع صورة | أكبر من 4 MiB | صغّر الصورة |
| `429` | rate limit | استنى حسب `Retry-After` |
| أول طلب بطيء | التطبيق كان واقف (idle) | طبيعي على المجاني |

## 8) المراجعة الأمنية (2026-12-30)

| البند | النتيجة |
|---|---|
| الـ authorization | الـ controllers عليها policy. الـ anonymous: register وlogin وrefresh والتنبيهات العامة، وعليهم rate limit |
| ملكية البيانات | الفحوصات والبلاغات بتتفلتر بـ `UserId` |
| JWT | بيتحقق من issuer وaudience وsignature وlifetime، وHS256 بس |
| Refresh token | استخدام token ملغي بيلغي كل الـ sessions |
| HTTPS | طلب HTTP بيرجع `307` لـ HTTPS، وHSTS شغال في Production |
| CORS | مقفول طالما `RASID_CORS_ORIGINS` فاضي |
| الأسرار | فحص الـ Git history (523 commit، من غير `docs`) بأنماط محددة: مفيش نتايج. مش ضمان كامل |
| الـ packages | `dotnet list package --vulnerable --include-transitive`: مفيش ثغرات معروفة |

### مخاطر متبقية ومقبولة للمرحلة دي

- **الـ clients لازم يستخدموا `https` من الأول.** الـ redirect بيحصل بعد ما طلب HTTP (بكلمة السر) يكون اتبعت.
- مفيش account lockout. الحماية rate limit لكل IP.
- Swagger مفتوح. يتقفل (`Swagger__Enabled=false`) بعد ما الـ clients تخلص.
- التطبيق بيتصل بالقاعدة بيوزر واحد وبيطبق الـ migrations بيه.
- مخاطر الـ AI المتبقية عند DS تتراجع قبل أي نشر على VPS.

## 9) قيود الخطة المجانية

- التطبيق بيقف بعد 30 دقيقة من غير طلبات، فالـ workers و`AlertPublisher` بيقفوا معاه.
- عدادات الـ rate limit في الذاكرة وبتتصفر مع أي restart.
- الصور لحد 4 MiB بسبب حد Vercel (4.5 MB للطلب).
- الـ AI تجريبي: كل النتايج `Unsure`.
- `00-rcsi.sql` و`01-pipelines-login.sql` **ما اتطبقوش** على الاستضافة.
- الذاكرة (حد 256 MB) ما اتقاستش تحت ضغط.

## 10) اللي اتجرب واللي لأ

**اتجرب على الرابط:** register، وlogin، ودخول Admin، وإنشاء بلاغ، وفحص نص ولينك وصورة، ورفض صورة أكبر من الحد، و`429` على login.

**ما اتجربش على الرابط:**

| الجزء | السبب |
|---|---|
| الـ pipelines والمسارات الداخلية | الـ pipelines مش منشورة |
| الـ push (FCM) | مفيش حساب Firebase (X-04) |
| مراجعة البلاغات والاتجاهات والتنبيهات | متغطية باختبارات الـ Integration بس |
| اختبار الحمل (BD-06) | مؤجل للمرحلة B |

## 11) المرحلة B (مؤجلة)

VPS وCompose وCaddy/TLS وتشغيل AI وQdrant والـ pipelines واختبار الحمل.
