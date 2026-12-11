# G3 — المحرك (Engine) | راصد Backend

> ملف افتتاح سيشن. ارفعه مع: `G0-Foundation.md` (القواعد العامة) و`PROJECT-STRUCTURE.md` (الهيكل الفعلي بعد G2) و`Rasid-Backend-Master-Spec.md` و`Rasid-Backend-Implementation-Reference.md` (المحدّثة).
> **حالة البداية:** G0 وG1 وG2 متدمجين على `main`. الـ Reference فيه G2 كاملة (دعم اللغتين، جداول الفحص، `ScanService`، `ScansController`).

---

## 0) بروتوكول "اطلب قبل ما تعدّل" (إلزامي)

1. **ممنوع** تكتب أو تقترح نسخة جديدة من ملف موجود قبل ما أرفع محتواه الحالي.
2. قبل كل جزء اطلع **قائمة "ملفات محتاجها"** (المسار + السبب) واستنى. مفيش افتراض لشكل أي ملف من اسمه في `PROJECT-STRUCTURE.md` أو الـ Reference.
3. لو احتجت ملف مطلبتوش في نص الشغل: **وقّف واطلبه**.
4. الملفات الجديدة بس هي اللي تتكتب من غير ما أرفع حاجة، وتتأكد الأول إن مفيش ملف بنفس الاسم (اسألني).
5. لو الـ Reference أو الـ Spec اتعارضوا مع الكود اللي هرفعه: **الكود هو الواقع**، وبلّغني بالتعارض.
6. ردود بملفات **كاملة drop-in**، وأوامر PowerShell (بدون `&&`، الملفات بـ `Write-RepoFile` وhere-string، وممنوع `git add .`).
7. أي قرار تصميم مش مكتوب هنا: اعرضه عليّا كسؤال، ما تحسمهوش لوحدك.

**قالب الطلب:**
```text
ملفات محتاجها قبل الجزء <P?>:
1. <المسار> — <السبب>
هستنى ترفعهم. ما هعدّل حاجة قبل كده.
```

---

## 1) هدف المجموعة

الفحص بيتحرك من `Pending` لحد `Completed` أو `Failed` فعليًا: الـ Worker بياخد الـ Job، وينادي `rasid-ai`، ويتحقق من الرد، ويكمّل الفحص في معاملة واحدة، والـ sweeper يفشّل العالق. يغطي `BE-T-013` و`BE-T-014` و`BE-T-015` (من غير الـ Ledger).

**اللي مش هنا:** الصور (G4)، الـ scrub (G5)، الـ Ledger وfacts الاتجاهات (G7)، الـ rate limiting (G9)، `JobScavenger` (G4).

**ناتج المجموعة = نقطة تسليم M1:** الفرونت وFlutter يسجلوا ويفحصوا نص/رابط ويشوفوا نتيجة (من الـ stub).

---

## 2) قبل ما تبدأ (مش جزء من الكود)

- [ ] PR تثبيت `FluentAssertions 6.12.2` (`chore/pin-fluentassertions-6`، اتعمله push): استنى CI أخضر وادمجه. (النسخة 8.x تجارية من Xceed.)
- [ ] راجع PRs الـ Dependabot القديمة (ترقيات actions) **دلوقتي بما إن الـ CI بيبني ويختبر فعلًا**: كل واحدة لوحدها، وادمج اللي بيعدّي، وارفض اللي بيكسر.
- [ ] ابعت رد DS الأخير (`1.1.0`) للـ Reference/Spec لو لسه ما اتسجلش (CHG-10).

---

## 3) قرارات (السيشن يعرضها عليّا ويستنى ردي)

### D4 — معاملة الإكمال بدون الـ Ledger
حسب الـ Spec (BE-T-015): الإكمال في G3 = `Scans` + `ScanResults` + `Evidence` + `ScanJobs`. **الـ Ledger وfact الاتجاهات بيتضافوا في G7** ويتعدّل `ScanCompletionService` وقتها مع إعادة تشغيل اختبارات الإكمال.
- **الترشيح:** نمشي كده. البديل إننا نقدّم جداول الاتجاهات الآن، وده بيكبّر G3 ويحتاج `DomainExtractor` (ترخيص مكتبة PSL، X-11 لسه معلّق).

### D5 — الـ stub اللي الفرونت هيشتغل عليه
الفرونت محتاج `rasid-ai` وهمي يرد بـ Safe/Suspicious/Dangerous/Unsure/Failed. الـ Compose لسه مش موجود (G9).
- **أ) مشروع صغير `backend/tools/Rasid.AiStub`** (minimal API، `dotnet run`، ردود جاهزة حسب كلمات في النص). **الترشيح**، لأنه شغّال على ويندوز من غير Docker.
- ب) WireMock standalone بملفات mappings في الريبو.
- **اختبارات الـ Integration** بتستخدم `WireMock.Net` داخل العملية في الحالتين (زي الـ Spec).

### D6 — رد الـ AI لو الشكلين اتخلطوا
CHG-10: الـ validator بيقبل النص العادي (لغة واحدة) و`{ar,en}`. **لو `summary` شكل و`reasons` شكل تاني في نفس الرد؟** DS التزموا ما يخلطوش.
- **الترشيح:** نرفضه `internal_error` بدون retry (مع BD-24 والتحقق الصارم)، ونكتب اختبار يثبّته.

### D7 — تشغيل الـ Worker في الاختبارات
`BackgroundService`s داخل نفس العملية هتشتغل في كل اختبار بيستخدم `WebApplicationFactory`. السيشن يقترح آلية تعطيل/تفعيل (إعداد) بعد ما يشوف `RasidFactory` وملفات الـ Host.

---

## 4) الـ Diagrams (مفيش جداول جديدة في G3)

**الـ ERD:** بدون تغيير عن G2. G3 بيقرأ ويكتب في `Scans` و`ScanResults` و`Evidence` و`ScanJobs` بس. أي migration جديدة = سبب نوقف عنده ونسأل.

**حالة الـ Job والفحص:**

```mermaid
stateDiagram-v2
    direction LR
    state "ScanJob" as J {
        [*] --> Queued
        Queued --> Running: claim (lease 30s)
        Running --> Running: heartbeat كل 10s
        Running --> Queued: retry (backoff 2s)
        Running --> Completed: رد AI صالح
        Running --> Failed: خطأ نهائي / deadline
        Queued --> Cancelled: إلغاء المالك
        Running --> Cancelled: إلغاء المالك
        Running --> Running: lease انتهى (استرداد بعد restart)
    }
```

```mermaid
stateDiagram-v2
    [*] --> Pending: POST /api/scans
    Pending --> Processing: Worker claim
    Pending --> Cancelled
    Processing --> Cancelled
    Processing --> Completed: معاملة الإكمال
    Pending --> Failed: deadline (sweeper)
    Processing --> Failed: خطأ AI / deadline
    Completed --> [*]
    Failed --> [*]
    Cancelled --> [*]
```

**مسار فحص ناجح:**

```mermaid
sequenceDiagram
    participant W as ScanWorker
    participant C as ScanJobClaimer
    participant P as ScanProcessor
    participant G as AiGateway
    participant A as rasid-ai
    participant S as CompletionService
    W->>C: ClaimNextAsync(workerId)
    C-->>W: Job + Scan → Processing
    W->>P: ProcessAsync(job)
    P->>G: AnalyzeText/Link (timeout = min(25s, المتبقي − 2s))
    G->>A: POST /v1/analyze/... (X-Service-Key + X-Request-Id)
    A-->>G: 200 النتيجة
    G-->>P: AiAnalysisResult
    P->>P: AiResultValidator.Validate
    P->>S: CompleteAsync (معاملة واحدة)
    S-->>P: true / false (تجاهل لو اتلغى أو الـ lease اتنقل)
```

---

## 5) قواعد العمل (من الـ Spec، قيم ابتدائية بتتأكد بالقياس)

**الـ claim والـ lease**
- claim ذري `UPDLOCK, READPAST` على `ScanJobs` (Spec 6.2): `Queued` وقت `NextAttemptAt`، أو `Running` ولـ `LeaseUntil` انتهى. بيحوّل الـ Scan لـ `Processing`.
- lease 30s، heartbeat كل 10s (بشرط `WorkerId` لسه صاحبه)، `maxAttempts = 2`، backoff 2s، تزامن نص/رابط = 2.
- بعد الـ claim: لو `DeadlineAt` عدّى أو `AttemptCount > 2` ← `Failed` بدل التنفيذ.
- عند restart: الـ Jobs اللي lease بتاعها انتهى بتتسترد بنفس الـ claim، وتفشل لو الـ deadline عدّى.

**الـ sweeper (كل 5s):** أي `Scan` حالته `Pending/Processing` وعدّى `DeadlineAt` ← `Failed` بـ `ai_timeout`، ومحتواه يتمسح.

**الـ processor**
- مهلة HTTP = `min(25s, المتبقي حتى الـ deadline − 2s)`.
- retry **مرة واحدة** بس على `503` و`429` وخطأ اتصال، وبشرط المتبقي ≥ 10s. مفيش retry على `ai_timeout` ولا `pii_scrub_failed` ولا `400/422`.
- الطلب للـ AI: `POST /v1/analyze/text {content}` أو `/link {url}`. هيدرات `X-Service-Key` و`X-Request-Id` (GUID جديد لكل محاولة). **ممنوع** أي `scanId` أو `userId`.

**خريطة أخطاء الـ AI** (Spec 10.4)

| الـ AI يرد | النتيجة |
|---|---|
| `200` صالح (حتى لو وكيل `Failed` أو الحكم `Unsure`) | `Completed` |
| `400` | `Failed: internal_error` |
| `401` | `Failed: internal_error` + تنبيه تشغيلي (مفتاح غلط)، بدون retry |
| `413`/`415`/`422 image_unsupported` | `Failed` بنفس الكود |
| `422 pii_scrub_failed` | `Failed: pii_scrub_failed` بدون retry |
| `429` / `503` / خطأ اتصال | retry مرة، ثم `Failed: ai_unavailable` |
| `504` / تجاوز المهلة | `Failed: ai_timeout` بدون retry |
| `500` / مش JSON / schema غلط | `Failed: internal_error` |

**التحقق من الرد (BD-24 + CHG-10)** يرفض (`internal_error` بدون retry) لو: enum غلط، `confidence` خارج `[0,1]`، `category=null` مع `verdict ≠ Unsure`، `sources[].type` غلط، `sources[].url` مخالف لـ BD-33، تجاوز حدود BD-27، أو `ocrText` موجود على `/text` و`/link`. **CHG-10:** `summary` و`reasons` يتقبلوا نص عادي (يتخزّن كلغة `ar`) أو `{ar,en}` (أو لغة واحدة في الخريطة)، **ونفس عدد الـ `reasons` في اللغتين**، وحدود 280/160 لكل لغة.

**الإكمال (D4: من غير Ledger)**
```text
BEGIN TRAN
  1) UPDATE Scans SET Status='Completed', CompletedAt=... WHERE Id=@id AND Status='Processing'
     AND EXISTS(Job WHERE ScanId=@id AND WorkerId=@me AND State='Running')
     -- لو 0 صف: ROLLBACK وتجاهل النتيجة (اتلغى/اتحذف/الـ lease اتنقل)
  2) INSERT ScanResults + Evidence
  3) UPDATE ScanJobs SET State='Completed'
COMMIT
```
`FailAsync`: `Failed` + `ErrorCode` + تصفير `Content` و`TempFileRef` + Job `Failed`. فشل أي خطوة = ROLLBACK كامل والـ Job يتسترد بالـ lease.

**اللوج:** حقول مسموحة بس (`traceId, route, status, durationMs, scanStatus, errorCode`). **ممنوع** `Content` ولا نص الرد ولا `X-Service-Key`. الـ Architecture tests الموجودة بتفضل خضرا.

**`AiHealthProbe` (كل 30s):** `GET /v1/health` للوج فقط، و`degraded` ما بيمنعش استقبال الفحوصات.

---

## 6) الأجزاء (كل جزء برانش + PR)

> قبل كل جزء: السيشن يطلب الملفات (قسم 0) ويستنى. والقرارات D4..D7 تتعرض قبل الجزء اللي بيحتاجها.

### P1 — عقد الـ AI والتحقق
**برانش:** `feat/backend-g3-p1-ai-contract`
- Application: `AiOptions`، DTOs (`AiTextRequest`, `AiLinkRequest`, `AiAnalysisResult` بدعم CHG-10، `AiErrorBody`, `AiHealthDto`)، `IAiGateway`، `IAiResultValidator`، `AiResultValidator`.
- **اختبارات:** `AiResultValidatorTests` (كل قاعدة في قسم 5 بحالة ناجحة وفاشلة، الشكل القديم والجديد، لغة واحدة، عدد `reasons` غير متساوي، الخلط حسب D6)، و`AiResponseSchemaTests` (Contract، JSON Schema لو DS سلّم، وإلا من الأمثلة).
- **القبول:** مطابقة قسم 10.3 والـ BD-33 والـ BD-27.

### P2 — `AiGateway`
**برانش:** `feat/backend-g3-p2-ai-gateway`
- Infrastructure: `AiGateway` (typed `HttpClient`، الهيدرات، المهلة، خريطة الأخطاء ← `AiCallException(code, retryable)`)، تسجيله في الـ DI.
- **اختبارات:** `AiStubFixture` (WireMock.Net) + `AiErrorMappingTests` لكل صف في جدول الخريطة، والتأكد إن الطلب مفيهوش `scanId`/`userId`، و`X-Request-Id` جديد لكل محاولة، ومفتاح الخدمة مش بيتسرّب في أي log أو رسالة خطأ.
- **القبول:** كل صفوف الجدول مغطاة.

### P3 — الـ claim والاسترداد
**برانش:** `feat/backend-g3-p3-job-claimer`
- `IScanJobClaimer` + `ScanJobClaimer` (raw SQL: claim، heartbeat، schedule retry، fail expired).
- **اختبارات (Integration على SQL حقيقي):** `ScanClaimConcurrencyTests` (Workers متوازيين على نفس الـ Job = claim واحد بس)، `ScanRecoveryTests` (lease انتهى بعد restart = يتسترد، ولو الـ deadline عدّى = يفشل)، heartbeat بشرط `WorkerId`، `AttemptCount`.
- **القبول:** لا claim مزدوج في أي سباق.

### P4 — الإكمال والفشل
**برانش:** `feat/backend-g3-p4-completion`
- `IScanCompletionService` + `ScanCompletionService` (`CompleteAsync` و`FailAsync`).
- **اختبارات (Integration):** `CompletionTransactionTests` (فشل في نص المعاملة = لا `Completed` ولا `ScanResults`)، `CancelDeleteRaceTests` (نتيجة بعد `Cancelled` أو الحذف = ما تكتبش شيء)، إكمال مكرر، lease اتنقل لـ worker تاني، `FailAsync` يمسح المحتوى.
- **القبول:** سيناريوهات الإكمال والإلغاء في قسم 16 من الـ Reference.

### P5 — الـ Processor والـ Worker والـ sweeper
**برانش:** `feat/backend-g3-p5-worker`
- Application: `IScanProcessor` + `ScanProcessor` (المهلة، الـ retry، الخريطة).
- Api: `ScanWorker` و`ScanSweeper` و`AiHealthProbe`، وتسجيلهم، وإعدادات `Scan`/`Ai` في `appsettings` (بدون أسرار).
- **اختبارات:** `ScanProcessorRetryTests` (`503` ثم نجاح = retry مرة، `504` و`pii_scrub_failed` = بدون retry، المتبقي أقل من 10s = بدون retry)، `DeadlineTests` (فحص عالق = `Failed ai_timeout`)، **مسار كامل** (POST ← الـ Worker ← `Completed`) على WireMock، وفحص بوكيل `Failed` لكن الرد صالح = `Completed`، ورد schema غلط = `internal_error`.
- **القبول:** مسار الفحص كامل من الـ API وحتى `Completed`، والـ CI أخضر.

### P6 — الـ stub وإقفال M1
**برانش:** `feat/backend-g3-p6-ai-stub`
- حسب D5: الـ stub (`Rasid.AiStub` أو بديله) + سكربت smoke بسيط (تسجيل ← فحص ← polling ← نتيجة) + أمثلة الردود للفرونت.
- **القبول:** الفرونت يقدر يشغّل الـ API والـ stub محليًا ويشوف الحالات الخمس (Safe/Suspicious/Dangerous/Unsure/Failed).

---

## 7) معيار إقفال G3

- [ ] P1..P6 متدمجين والـ CI أخضر.
- [ ] مسار الفحص كامل شغّال (نص ورابط) على الـ stub.
- [ ] المربعات في Reference اتحدّثت (قسم 7، 10، 16) و`PROJECT-STRUCTURE.md` اتحدّث بالملفات الجديدة.
- [ ] D4 مسجل في الـ Reference: الـ Ledger مؤجل لـ G7.
- [ ] ملاحظة للفرونت: الـ polling (2 ثانية لحد 30)، `Pending`/`Processing` بيرجّعوا `agents` كلها `Pending`/`Running`، و`Failed` فيه `error.code` ثابت و`message` مترجم.

---

## 8) نص الافتتاح

```text
أنا مكمل شغل مشروع راصد (Backend). المجموعة: G3 — المحرك (Worker + AiGateway + الإكمال).
الريبو: Ali-Ahmed-Farag/Rasid، الشغل في backend/، على Windows PowerShell و.NET 8، المسار D:\projects-frelance\Rasid.
الفريق: أنا (mohamedeltramsy71-dev) وأحمد (ahmedtawkl).

الملفات المرفقة: G3-Engine.md وG0-Foundation.md وPROJECT-STRUCTURE.md والـ Master Spec والـ Implementation Reference (المحدّثة).

الحالة: G0 وG1 وG2 متدمجين على main والـ CI أخضر. احنا هنبدأ الجزء: <P?>.
ملاحظة: CHG-10 (summary/reasons بلغتين) متسامح في الـ validator، والـ Ledger مؤجل لـ G7 (D4).

التزم ببروتوكول "اطلب قبل ما تعدّل" (قسم 0): ما تكتبش ولا تقترح تعديل على أي ملف موجود قبل ما أرفعه.
أي قرار تصميم مش مكتوب في الملف (D4..D7 وغيرها) اعرضه عليّا كسؤال واستنى ردي.
ابدأ بعرض D4 وD5 وD6 عليّا، وبعدها اطلب ملفات P1.
```
