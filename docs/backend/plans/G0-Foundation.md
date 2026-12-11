# G0 — الأساس (Foundation) | راصد Backend

> ملف افتتاح سيشن. ارفعه في أول رسالة مع `Rasid-Backend-Master-Spec.md` و`Rasid-Backend-Implementation-Reference.md`.

## 1) سياق ثابت (يتكرر في كل سيشن)

- **المشروع:** راصد، منصة فحص رسائل/لينكات/صور مشبوهة. الباك إند: ASP.NET Core 8 (Clean Architecture) + EF Core + SQL Server.
- **الريبو:** `github.com/Ali-Ahmed-Farag/Rasid` (Private). الشغل جوه فولدر `backend/`.
- **مسار الشغل المحلي:** `D:\projects-frelance\Rasid` (PowerShell، .NET SDK 8).
- **الفريق:** Mohamed (`mohamedeltramsy71-dev`) + Ahmed (`ahmedtawkl`) على الباك إند. Ali صاحب الريبو.
- **المرجع الأعلى للعقد:** `Rasid-Backend-Master-Spec.md` (v1.2.1). لو تعارض، هو الحكم.

## 2) قواعد الشغل (التزم بيها)

1. **جزء واحد = برانش واحد = PR واحد.** التسمية: `feat/backend-g0-pN-<topic>`.
2. بعد كل PR: CI أخضر (`backend-build-test` و`secret-scan`) ← Squash merge ← نتفرع من `main` المحدّث للجزء اللي بعده.
3. **خطوة خطوة بتأكيد:** ملف أو اتنين كاملين (drop-in، مش diffs)، أبني، أبعت الـ output، تتصلح.
4. **PowerShell:** مفيش `&&`. كل أمر في سطر. الملفات بتتكتب بدالة `Write-RepoFile` بـ here-string `@' ... '@` (ماتلصقش محتوى ملفات مباشرة في التيرمنال).
5. **ممنوع** `git add .` أو `git add -A`. استخدم `git add backend` أو مسار محدد، وراجع `git status` قبل الـ commit.
6. أي تغيير في **عقد** (endpoint/حقل/enum/شكل خطأ) = `CHG` ورفع إصدار الـ OpenAPI.
7. بعد كل جزء: حدّث المربعات ⬜ ← 🟩 في `Rasid-Backend-Implementation-Reference.md`.

## 3) هدف المجموعة

يتبني الأساس اللي كل المجموعات بعده بتعتمد عليه: هيكل الحل، قواعد الاعتماديات المفروضة بالاختبارات، الأخطاء الموحدة، والـ Host الأولي. يغطي `BE-T-001..005` من الـ Spec.

## 4) الأجزاء

### P0 — الريبو والـ CI ✅ (اتدمج)
- `backend-ci.yml`، `CODEOWNERS`، قالب PR، `dependabot.yml`.
- ملاحظة: Dependabot فتح PRs #2–#5 لترقية actions. **ماتتدمجش** قبل ما P1 يتدمج، وبعدها تتراجع واحد واحد على CI حقيقي (`setup-dotnet` 4→6، `checkout` 4→7، `gitleaks-action` 2→3، `upload-artifact` 4→7).
- ملاحظة: `secret-scan` محتاج `permissions: pull-requests: read` (مضاف).

### P1 — الـ Solution والمشاريع
**برانش:** `feat/backend-g0-p1-solution`

| الملف | الغرض |
|---|---|
| `backend/global.json` | تثبيت SDK 8.0 |
| `backend/Directory.Build.props` | net8.0، Nullable، `TreatWarningsAsErrors` |
| `backend/Directory.Packages.props` | Central Package Management |
| `backend/.editorconfig` و`.gitignore` | أسلوب الكود وتجاهل bin/obj |
| `src/Rasid.Domain` (+`Common/BaseEntity.cs`) | بدون أي اعتماديات |
| `src/Rasid.Application` | يعتمد على Domain فقط |
| `src/Rasid.Infrastructure` | يعتمد على Application |
| `src/Rasid.Api` (+`Program.cs` مبدئي) | يعتمد على Application وInfrastructure |
| `tests/Rasid.Domain.Tests` و`Application.Tests` و`Contract.Tests` و`Api.IntegrationTests` | اختبار smoke لكل مشروع |
| `backend/Rasid.sln` | يضم الثمانية مشاريع |

**اختبارات:** 5 اختبارات smoke (2 Domain + 1 لكل من Application وContract وApi).
**معيار القبول:** `dotnet build -warnaserror` و`dotnet test` أخضرين محليًا وعلى CI، وخطوات الـ CI تشتغل فعليًا (مش "skipping").
**حالة:** الأوامر اتبعتت، ولسه ما اتنفذتش ولا اتأكدت.

### P2 — اختبارات المعمارية
**برانش:** `feat/backend-g0-p2-architecture-tests`
- مشروع `tests/Rasid.Architecture.Tests` بـ **NetArchTest**.
- القواعد: Domain بلا references. Application يعتمد على Domain فقط (مفيش EF Core ولا ASP.NET). Api ما يعرفش Infrastructure إلا في الـ DI. الـ Controllers لا تستخدم `IAppDbContext` مباشرة.
- **القبول:** كسر أي قاعدة = البيلد يفشل (يتجرب بكسر متعمد في PR تجريبي).

### P3 — الأخطاء الموحدة
**برانش:** `feat/backend-g0-p3-errors`
- Application: `ApiError` و`ErrorCodes` و`PagedResult` والـ Exceptions (`AppException`، `NotFound`، `Forbidden`، `Conflict`، `Unauthorized`، `ValidationFailed`، `RateLimited`، `ScrubFailed`، `AiCall`).
- Api: `ExceptionHandlingMiddleware` ← جسم `{ code, message, details?, traceId? }` (مش `ProblemDetails`)، و`5xx` ما يكشفش تفاصيل.
- **اختبارات:** كل Exception ← HTTP status وcode صح، `traceId` موجود، `validation_error` فيه `details`، `5xx` من غير stack.
- **القبول:** مطابقة جدول الأكواد في Spec قسم 13.2.

### P4 — الـ Host
**برانش:** `feat/backend-g0-p4-host`
- `Program.cs` النهائي: DI للطبقات، Swagger بوثيقتين (`v1` + `internal`)، Serilog بـ allowlist للحقول (`traceId, route, status, durationMs, userRole, scanStatus, errorCode, patternsVersion`)، `/health/live`، headers الأمان، CORS من `RASID_CORS_ORIGINS`.
- **اختبارات:** `/health/live` = 200، اختبار إن اللوج ما فيهوش محتوى (sink في الذاكرة)، headers موجودة، Swagger بوثيقتين بدون `/internal` في `v1`.
- **القبول:** الـ API يشتغل والـ CI أخضر.

## 5) معيار إقفال G0

- [ ] P1..P4 كلهم متدمجين على `main` والـ CI أخضر.
- [ ] مراجعة Dependabot PRs واتدمج اللي عدّى منهم.
- [ ] المربعات في Implementation Reference اتحدّثت.

## 6) نص الافتتاح (انسخه في أول رسالة للسيشن)

```text
أنا مكمل شغل مشروع راصد (Backend). المجموعة: G0 — الأساس.
الريبو: Ali-Ahmed-Farag/Rasid، والشغل في backend/. بشتغل على Windows PowerShell و.NET 8.
الملفات المرفقة: G0-Foundation.md والـ Master Spec والـ Implementation Reference.
احنا حاليًا في الجزء: <P?>. الحالة: <خلص / محتاج مراجعة / فيه خطأ في الـ build>.
اشتغل خطوة خطوة: ملفات كاملة drop-in، وأنا هبعتلك output الـ build بعد كل خطوة.
```
