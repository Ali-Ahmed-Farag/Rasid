# G2 — قلب الفحص (Scan Core) + دعم اللغتين | راصد Backend

> ملف افتتاح سيشن. ارفعه مع `G0-Foundation.md` (القواعد العامة) و`Rasid-Backend-Master-Spec.md` و`Rasid-Backend-Implementation-Reference.md` (النسخة المحدّثة بالمربعات).
> **حالة البداية:** G0 وG1 خلصوا ومتدمجين (حسب الـ Reference: Auth، Users، RefreshTokens، AuditLogs، الأخطاء الموحدة، الـ Host، `Architecture.Tests`، `Infrastructure.Tests`).

---

## 0) بروتوكول "اطلب قبل ما تعدّل" (إلزامي في السيشن ده)

السيشن **ما يشوفش الكود** إلا لما أديه الملفات. فالقواعد:

1. **ممنوع** تقترح تعديل أو تكتب نسخة جديدة من ملف موجود قبل ما أرفعلك محتواه الحالي.
2. قبل أي جزء، اطلع **قائمة "ملفات محتاجها"** فيها: المسار، وليه محتاجه. وتستنى. مفيش افتراض لشكل أي ملف من ذاكرتك أو من اسمه في الـ Reference.
3. لو اتضح في نص الشغل إنك محتاج ملف مطلبتوش: **وقّف واطلبه**. ما تكمّلش بتخمين.
4. الملفات الجديدة بس هي اللي تتكتب من غير ما أرفع حاجة قبلها، وتتأكد الأول إن مفيش ملف بنفس الاسم موجود (اسألني).
5. كل رد بملفات: **كاملة drop-in** مش diffs، ومعاها أوامر PowerShell (بدون `&&`، ملفات بـ `Write-RepoFile` وhere-string).
6. لو الـ Reference أو الـ Spec بيتعارض مع الكود اللي أنا رفعته، **الكود الفعلي هو الواقع**، وبلّغني بالتعارض بدل ما تصلّحه بصمت.

**قالب الطلب:**

```text
ملفات محتاجها قبل الجزء <P?>:
1. <المسار> — <السبب>
2. ...
هستنى ترفعهم. ما هعدّل حاجة قبل كده.
```

---

## 1) هدف المجموعة

جزئين في نفس المجموعة:

- **P0 — دعم اللغتين (عربي/إنجليزي)**: تعديل على اللي اتبنى في G0/G1، عشان الفرونت ياخد الرسائل والبيانات باللغة اللي المستخدم شغّالها.
- **P1..P5 — قلب الفحص**: `Scans` و`ScanResults` و`Evidence` و`ScanJobs`، وإنشاء الفحص (نص/رابط) وعرضه وقائمته وحذفه وإلغاؤه. يغطي `BE-T-012` و`BE-T-016`. **الـ Worker والـ AI مش هنا (G3)**، والصور في G4.

---

## 2) القرارات (اتحسمت)

### D1 ✅ تحديد لغة المستخدم: هيدر `Accept-Language`
- اللغات المدعومة: `ar` و`en` فقط. `en-US` وأي `en-*` = `en`. أي لغة تانية أو هيدر غايب = **`ar`** (الافتراضي).
- **بدون** أي تغيير في جدول `Users` أو عقد `register`/`me`، وبيشتغل قبل تسجيل الدخول (أخطاء `register`/`login`).
- **متابعة في G8:** الـ Push بيتبعت من غير request، فلغة الإشعار تتخزن على `Devices` وقت التسجيل من نفس الهيدر.

### D2 ✅ مكان النصوص
- **نصوص ثابتة** (رسائل الـ Validation، رسائل الأخطاء، `ScanResult.error.message`، عناوين المصادر اللي بنكتبها زي "تحليل النظام"): **ملفات موارد** في الكود بمفتاح لكل نص (غالبًا = الـ `code`). مش في الـ DB.
- **نصوص ديناميكية** (ملخص الفحص وأسبابه، وبعدين تنبيهات الإدارة): **تتخزن في الـ DB باللغتين**.
- `code` ثابت دايمًا ما بيتترجمش. اللي بيتغير هو `message` بس.

### D3 ✅ مبدئيًا: ملخص الفحص وأسبابه باللغتين من `rasid-ai` (CHG-10)
فريق DS وافق على التغيير. **لسه ناقص قياس منهم قبل التثبيت النهائي.**

**الشكل المتفق عليه:**
```json
"summary": { "ar": "...", "en": "..." },
"reasons": [ { "ar": "...", "en": "..." } ]
```
- الحدود لكل لغة: `summary` ≤ 280 حرف، و`reasons` حتى 5 كل واحد ≤ 160. نص عادي (بدون Markdown/HTML/URLs/أرقام تليفونات، BD-34).
- حالة الـ OCR الفاضي (`Unsure`، `confidence=0`): نفس الشكل باللغتين.
- **عناوين المصادر:** `ThreatFeed` و`FactCheck` بلغة المصدر الأصلية (ما بتتترجمش). `ModelAnalysis` ثابتة وبنترجمها في الـ Backend بالموارد حسب `type`. **عناوين `KnowledgeBase`: بانتظار رد DS** (ثابتة ولا ديناميكية؟).

**شرط التثبيت (قياس DS):** latency (p50/p95) وعدد الرموز لكل فحص بالرد باللغتين مقابل لغة واحدة، على نفس الـ VPS. القيود: ميزانية 6000 رمز، مهلة الفحص 28s، ومهلة الـ AI الداخلية ≈ 20s (نص/رابط) و70s (صورة).

**الخطة البديلة لو p95 للنص عدّى 20s:** الـ request يبعت `lang` والـ AI يرجّع لغة واحدة، والـ DB تخزن لغة الرد في عمود `Language`. ده تغيير عقد تاني، ويتقرر بعد القياس.

**انتقال العقد:** التغيير breaking للحقلين (التحقق عندنا صارم). لازم إصدار جديد للعقد، وتحديث الـ stub والـ `openapi.yaml` عند DS، وفترة انتقال متفق عليها قبل ما الـ Backend يرفض الشكل القديم.

**أثر D3 على الشغل:**
- **P0 مش متأثر.** يبدأ فورًا.
- **P1 ما يبدأش قبل ما قياس DS يوصل** والـ CHG-10 يتسجل (شرط بدء). السيشن لو لقى ده ناقص يوقف ويسألني.

---

## 3) الـ ERD (جداول المجموعة)

```mermaid
erDiagram
    Users ||--o{ Scans : "has (Cascade)"
    Scans ||--o| ScanResults : "has (Cascade)"
    Scans ||--o{ Evidence : "has (Cascade)"
    Scans ||--o| ScanJobs : "has (Cascade, UQ)"
    Scans {
        uniqueidentifier Id PK
        uniqueidentifier UserId FK
        nvarchar10 InputType "Text|Link|Image"
        nvarchar20 Status "Pending|Processing|Completed|Failed|Cancelled"
        nvarcharmax Content "nullable، يتصفّر عند Failed/Cancelled"
        nvarchar100 TempFileRef "nullable (صور، G4)"
        datetime2 DeadlineAt "CreatedAt + 28s (نص/رابط)"
        nvarchar40 ErrorCode "nullable"
        datetime2 CreatedAt
        datetime2 CompletedAt "nullable"
    }
    ScanResults {
        uniqueidentifier ScanId PK,FK
        nvarchar20 Verdict "Safe|Suspicious|Dangerous|Unsure"
        nvarchar20 Category "nullable مع Unsure فقط"
        decimal54 Confidence "0..1"
        nvarchar400 Summary "حسب قرار D3"
        nvarcharmax ReasonsJson "حسب قرار D3"
        nvarcharmax ExtractedJson
        nvarcharmax AgentsJson
        nvarcharmax OcrText "داخلي (G4)"
    }
    Evidence {
        uniqueidentifier Id PK
        uniqueidentifier ScanId FK
        nvarchar20 Type "ThreatFeed|FactCheck|KnowledgeBase|UserReports|ModelAnalysis"
        nvarchar300 Title "حسب قرار D3"
        nvarchar2048 Url "nullable حسب النوع"
        int Ordinal "ترتيب العرض (حد أقصى 8)"
    }
    ScanJobs {
        uniqueidentifier Id PK
        uniqueidentifier ScanId FK,UK
        nvarchar20 State "Queued|Running|Completed|Failed|Cancelled"
        int AttemptCount "default 0"
        datetime2 NextAttemptAt
        datetime2 LeaseUntil "nullable"
        nvarchar64 WorkerId "nullable"
        nvarchar40 LastErrorCode "nullable"
        nvarchar100 TempFileRef "nullable"
        datetime2 CreatedAt
        datetime2 UpdatedAt
    }
```

- الأعمدة المعلّمة "حسب قرار D3" (`Summary` و`ReasonsJson` وعناوين `Evidence`) **ما تتثبّتش** قبل قياس DS: التصور المبدئي عمودين `…Ar`/`…En` (للـ JSON: بنية `{ar,en}` لكل عنصر)، ولو رجعنا للخطة البديلة يتضاف `Language` بدالهم.
- القيود: `CHECK` على `Scans.Status` و`Scans.InputType` و`ScanJobs.State`، و`CK_ScanResults_Category (Category IS NOT NULL OR Verdict='Unsure')`.
- فهارس: `Scans(UserId, CreatedAt DESC)` و`Scans(Status, DeadlineAt)` و`ScanJobs(State, NextAttemptAt)` و`ScanJobs(ScanId)` فريد و`Evidence(ScanId, Ordinal)`.
- **مش هنا:** `Reports.ScanId` (SetNull) بييجي مع G6.
- الـ Enums الجديدة (نصوص): `InputType` و`ScanStatus` و`JobState` و`Verdict` و`Category` و`AgentStatus` و`SourceType`.

---

## 4) الـ Endpoints (G2)

| Method | Route | الصلاحية | الرد |
|---|---|---|---|
| POST | `/api/scans` | User | `202 { id, status: Pending, inputType, createdAt }` |
| GET | `/api/scans/{id}` | المالك | `200 ScanResult` (`404` لغير المالك) |
| GET | `/api/scans` | User | `{ items, page, pageSize, total }` بدون `Cancelled` |
| DELETE | `/api/scans/{id}` | المالك | `204` |
| POST | `/api/scans/{id}/cancel` | المالك | `200 ScanResult` بحالة `Cancelled`. `Cancelled` تاني = `200`. `Completed`/`Failed` = `409` |

`POST /api/scans/image` في G4.

## 5) قواعد العمل (G2)

- `Text` ≤ 4000 حرف، `Link` ≤ 2048، `http/https` فقط، بدون userinfo ولا مسافات داخلية. `inputType` = `Text` أو `Link` فقط.
- `POST` بيكتب `Scans` + `ScanJobs` في **معاملة واحدة** ويرجّع `202`. `DeadlineAt = CreatedAt + 28s`. الفحص ما بيتنفذش في الـ request.
- الفحص المكرر فحص جديد (مفيش `Idempotency-Key`).
- `Pending`: حقول التحليل `null` والقوائم فاضية وكل `agents = Pending`. `Processing`: كل `agents = Running`. مفيش progress لكل وكيل.
- `Failed`/`Cancelled`: `Content` والملف بيتمسحوا. `GET` على `Failed`/`Cancelled` بيرجّع `200`.
- الإلغاء خادمي بس (ما بيوقفش الـ AI). `ScanTransitions` يرفض أي regression من حالة نهائية.
- `DELETE`: يلغي الـ Job الأول ثم يحذف الصف (cascade). البلاغ بنسخته المستقلة يفضل (مع G6).
- ملكية المورد: غير المالك يشوف `404 not_found` مش `403`.
- لا محتوى في أي log. `Cache-Control: no-store` على ردود الفحوصات.
- كل `message` في الردود (أخطاء، validation، `ScanResult.error`) بتتقدّم بلغة هيدر `Accept-Language` (الافتراضي `ar`). الـ `code` ثابت.

---

## 6) الأجزاء (كل جزء برانش + PR)

> قبل كل جزء: السيشن يطلب الملفات (قسم 0) ويستنى.

### P0 — دعم اللغتين (retrofit)
**برانش:** `feat/backend-g2-p0-i18n`
D1 وD2 اتحسموا، وD3 **مش شرط** لـ P0. يبدأ فورًا.

الخطوات (كل واحدة ملفات قليلة):
1. **تحديد اللغة:** middleware يقرأ `Accept-Language`: `ar` و`en` فقط، `en-*` = `en`، أي غير كده أو غايب = `ar`. يحط الـ culture. + `ICurrentLanguage` (أو ما يماثله) في Application.
2. **المترجم:** abstraction في Application (`IMessageLocalizer` مثلًا) + ملفات الموارد بمفتاح لكل `ErrorCodes` والرسائل الموجودة، عربي وإنجليزي.
3. **ربطه بالأخطاء:** `ApiError.message` و`ScanResult.error.message` (مفاتيح `ai_timeout`...) يتترجموا حسب اللغة.
4. **ربطه بالـ Validators:** رسائل FluentValidation بالمفتاح، وتتحدد من اللغة الحالية.
5. **رسائل `AuthService`:** أي رسالة ثابتة مكتوبة فيه تتحول لمفتاح.

الملفات اللي غالبًا هتتطلب (**السيشن يقرر القائمة الفعلية بعد ما يقرأ، ودي تلميح بس**): `ErrorCodes.cs` و`ApiError.cs` و`AppException.cs` و`ValidationFailedException.cs` و`ExceptionHandlingMiddleware.cs` و`ErrorHttpMapping.cs` و`ApiErrorResponse.cs` و`RuleBuilderExtensions.cs` و`ValidationExtensions.cs` والـ Validators الأربعة و`PasswordPolicy.cs` و`AuthService.cs` و`Application/DependencyInjection.cs` و`Program.cs` و`WebApplicationExtensions.cs` و`Directory.Packages.props` وملفات اختبار الأخطاء والـ Auth الموجودة.

**اختبارات:**
- لكل مفتاح موجود: ترجمة عربي **وإنجليزي** (اختبار يفشل لو مفتاح ناقص في أي لغة).
- `Accept-Language`: `ar` و`en` و`en-US` و`fr` (يرجع للافتراضي) وغايب.
- نفس الـ `validation_error` بنفس `details[].field` بلغتين مختلفتين، و`code` ما يتغيّرش أبدًا (الـ code ثابت، الـ message بس بيتترجم).
- رسالة الدخول الغلط الموحدة (`401`) بلغتين.
- ما فيش تسريب: الـ logs ما فيهاش الرسالة المترجمة للمستخدم بمحتواه.

**معيار القبول:** كل اختبارات G0/G1 القديمة لسه خضرا، وكل رسائل الأخطاء والـ validation الموجودة بتتقدّم باللغتين. **أي `code` أو شكل جسم خطأ ما يتغيّرش** (غير كده = `CHG`).

### P1 — Domain
**برانش:** `feat/backend-g2-p1-domain`
- الـ Enums السبعة، `ScanTransitions`، الـ Entities الأربعة (`Scan` و`ScanResult` و`Evidence` و`ScanJob`) بسلوك (مثلًا `Scan.Cancel()`).
- **شرط بدء P1:** قياس DS وصل وCHG-10 اتسجل. وقتها تتثبّت أعمدة النص الديناميكي (الـ Ar/En أو `Language`) والسيشن يطلب مني الملفات والقياس قبل ما يكتب.
- **اختبارات:** `ScanTransitionsTests` (كل انتقال مسموح ومرفوض، النهائي ما يرجعش)، قواعد الـ entities.
- **القبول:** مصفوفة الانتقالات مطابقة لقسم 6.1 في الـ Spec.

### P2 — Persistence
**برانش:** `feat/backend-g2-p2-persistence`
- Configurations الأربعة، تسجيل الـ `DbSet`، Migration جديدة، الـ check constraints والفهارس.
- **اختبارات (Integration على SQL حقيقي):** الـ migration تتطبق، القيود (`Category`/`Verdict`، الحالات)، `ScanJobs(ScanId)` فريد، الـ cascade من `Users` ومن `Scans`.
- **القبول:** Migration من صفر + CI أخضر.

### P3 — عقود Application
**برانش:** `feat/backend-g2-p3-contracts`
- DTOs: `CreateScanRequest` و`ScanAcceptedDto` و`ScanResultDto` و`ScanSummaryDto` و`SourceDto` و`ExtractedDto` و`AgentsDto` و`ScanErrorDto`، و`ScanOptions`، و`IScanService`، و`CreateScanRequestValidator` و`PageQueryValidator` (**برسائل باللغتين من P0**).
- **اختبارات:** كل قاعدة بحالة ناجحة وفاشلة (4000/4001، userinfo، scheme، مسافات)، `pageSize` ≤ 50، الرسائل باللغتين.

### P4 — `ScanService`
**برانش:** `feat/backend-g2-p4-scan-service`
- `CreateAsync` (معاملة واحدة) و`GetAsync` (الشكل حسب الحالة، 404 لغير المالك) و`ListAsync` و`DeleteAsync` و`CancelAsync`.
- **اختبارات:** Unit + Integration: معاملة الإنشاء ذرّية، ملكية، `Pending`/`Processing` بالشكل الصح، cancel (`Cancelled` ← `200`، `Completed`/`Failed` ← `409`)، delete يمسح الصف والـ Job، القائمة بدون `Cancelled` وبترتيب تنازلي.
- **القبول:** سيناريوهات الفحص (من قسم 16 في الـ Reference) الخاصة بـ G2 خضرا.

### P5 — الـ API
**برانش:** `feat/backend-g2-p5-scans-api`
- `ScansController` والتسجيل في الـ DI و`Cache-Control: no-store`، وأمثلة Swagger.
- **اختبارات:** مسار كامل (create ← get ← list ← cancel ← delete)، `401` بدون توكن، `404` لمالك تاني، **توسعة مصفوفة الصلاحيات** لتشمل endpoints الفحوصات، وإن الـ logs ما فيهاش `Content`.
- **القبول:** Swagger فيه الخمس endpoints، والـ CI أخضر.

---

## 7) معيار إقفال G2

- [ ] D1 وD2 متسجلين (قرار + تاريخ) في الـ Reference/Spec، وD3 اتثبّت بعد قياس DS وCHG-10 اتسجل وتحدّث الـ OpenAPI والـ stub.
- [ ] P0..P5 متدمجين و CI أخضر.
- [ ] المربعات في Implementation Reference اتحدّثت (6.2، 7، 9.2، enums، فهارس)، وأي ملف اتبنى ومش مكتوب في الأصل اتضاف بعلامة "اتبنت ومش مكتوبة في الأصل".
- [ ] ملاحظة للفرونت: هيدر `Accept-Language`، وإن `code` ثابت والـ `message` هو اللي بيتغير.

---

## 8) نص الافتتاح

```text
أنا مكمل شغل مشروع راصد (Backend). المجموعة: G2 — قلب الفحص + دعم اللغتين.
الريبو: Ali-Ahmed-Farag/Rasid، الشغل في backend/، على Windows PowerShell و.NET 8.
الملفات المرفقة: G2-ScanCore.md وG0-Foundation.md والـ Master Spec والـ Implementation Reference (المحدّثة).
G0 وG1 اتقفلوا. احنا في الجزء: <P?>. الحالة: <خلص / محتاج مراجعة / فيه خطأ في الـ build>.
التزم ببروتوكول "اطلب قبل ما تعدّل" في قسم 0: ما تكتبش ولا تقترح تعديل على ملف موجود قبل ما أرفعه.
القرارات اتحسمت (قسم 2): D1 هيدر Accept-Language والافتراضي عربي، وD2 الموارد للنصوص الثابتة والـ DB للديناميكية، وD3 مبدئيًا بانتظار قياس DS. ما تعيدش فتحها.
ابدأ بـ P0 واطلب ملفاته. ولو وصلت P1 والقياس ناقص، وقّف واسألني.
```
