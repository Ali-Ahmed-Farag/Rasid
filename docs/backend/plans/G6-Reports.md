# G6 — البلاغات (Reports) | راصد Backend

> ملف افتتاح سيشن. ارفعه مع: `G0-Foundation.md` (القواعد العامة) و`PROJECT-STRUCTURE.md` (**Post-G5**) و`Rasid-Backend-Master-Spec.md` و`Rasid-Backend-Implementation-Reference.md` (**المحدّثة بعد G5**)، وملف "قرارات G5 المتفق عليها مع DE" (الملخص اللي كتبته بعد G5).
> **حالة البداية:** G0..G5 متدمجين على `main`. `IScrubber` جاهز ومسجّل، والـ parity شغّال في `backend-ci.yml`.

---

## 0) بروتوكول "اطلب قبل ما تعدّل" (إلزامي)

1. **ممنوع** تكتب أو تقترح نسخة جديدة من ملف موجود قبل ما أرفع محتواه الحالي.
2. قبل كل جزء اطلع **قائمة "ملفات محتاجها"** (المسار + السبب) واستنى. مفيش افتراض لشكل أي ملف من اسمه في `PROJECT-STRUCTURE.md` أو الـ Reference.
3. لو احتجت ملف مطلبتوش في نص الشغل: **وقّف واطلبه**.
4. الملفات الجديدة بس هي اللي تتكتب من غير ما أرفع حاجة، وتتأكد الأول إن مفيش ملف بنفس الاسم (اسألني).
5. لو الـ Reference أو الـ Spec اتعارضوا مع الكود اللي هرفعه: **الكود هو الواقع**، وبلّغني.
6. ردود بملفات **كاملة drop-in**، وأوامر PowerShell (بدون `&&`، الملفات بـ `Write-RepoFile` وhere-string، وممنوع `git add .`).
7. أي قرار تصميم مش مكتوب هنا: اعرضه كسؤال واستنى ردي.

```text
ملفات محتاجها قبل الجزء <P?>:
1. <المسار> — <السبب>
هستنى ترفعهم. ما هعدّل حاجة قبل كده.
```

---

## 1) هدف المجموعة

دورة البلاغ كاملة: المستخدم يبلّغ عن فحص أو نص (بعد scrub إلزامي)، المراجع يقبل أو يرفض، والـ DE (`rasid-pipelines`) ياخد المقبول عبر مسارات داخلية بمفتاح خدمة ويرجّع النتيجة، وحذف حساب المستخدم يمسح كل بياناته غير المستوعبة. يغطي `BE-T-031..034`.

**ناتج المجموعة:** المسار `تسجيل ← فحص ← بلاغ ← مراجعة ← outcome` شغّال (من غير الاتجاهات).

**اللي مش هنا:** `DedupKeyService` و`DomainExtractor` والـ Ledger والاتجاهات (G7)، الأجهزة والتنبيهات وإدارة المستخدمين (G8)، rate limiting للبلاغات 10/ساعة (G9).

---

## 2) قبل ما تبدأ (مش جزء من الكود)

- [ ] **الـ Spec لسه ما اتسجلش فيه** الـ Partial Redaction Guard ولا `patternsVersion 1.1.0`، والـ Reference اللي اتشاف عندي لسه `v1.2.2` من غير BD-94 وX-13. سجّلهم (الـ guard وإصدار الـ patterns في §3.9/§12.1، وBD-94 وX-13 في §3.9/§17).
- [ ] **في الـ Reference:** بند `IReportReviewService.GetAsync(id)` تحت قسم 7 معلّم 🟩 وهو لسه ما اتبنيش. رجّعه ⬜.
- [ ] **اختلاف بين الـ Reference والـ DDL:** فهرس `Reports(UserId, ScanId)` الفريد المفلتر مكتوب في §6.7 بشرط `WHERE ScanId IS NOT NULL`، وفي الـ DDL (ملحق ب) بشرط `WHERE UserId IS NOT NULL AND ScanId IS NOT NULL`. (قرار D20 تحت.)
- [ ] `PROJECT-STRUCTURE.md`: جدول الإنجازات مرتّب G5 قبل G4. ترتيب شكلي، صلّحه وانت بتحدّثه.

---

## 3) قرارات (السيشن يعرضها عليّا ويستنى ردي)

### D16 — "تقليص الروابط للنطاق" في لقطة البلاغ
الـ Spec: `links` في اللقطة تتقلّص للنطاق (مثال: `fake-wallet.example`). لكن الـ registrable domain بـ PSL (`DomainExtractor`) اتنقل لـ G7 ومعلّق على ترخيص المكتبة (X-11).
- **الترشيح:** في G6 نستخدم **الـ host بس** (من `Uri`، حروف صغيرة، punycode)، من غير PSL. الـ PSL في G7 للاتجاهات بس.

### D17 — فئة الـ `Accept`
`Accept` لازم معاه فئة "من اللقطة أو من المراجع" (BD-63). **لو الاتنين موجودين ومختلفين؟**
- **الترشيح:** فئة المراجع (لو بعتها) هي اللي تكسب، وإلا من اللقطة، وإلا `400`.

### D18 — نص البلاغ من صورة أطول من 4000
حد 4000 في الـ Spec مكتوب على **البلاغ بنص مباشر**. لكن `OcrText` ممكن يوصل 20,000، فبلاغ من فحص صورة ممكن يعدّي الحد.
- **الترشيح:** نقص النص **بعد الـ scrub** عند 4000 من غير ما نقطع placeholder في النص، من غير خطأ (المستخدم مش بيعدّل النص). والحد الأدنى 10 ينطبق على النص المباشر بس. السيشن يعرضه ويؤكد.

### D19 — `service.key_failed` في الـ `AuditLogs`
`AuditLogs.ActorId` عمود NN، ومفيش actor لمفتاح خدمة غلط. وكل محاولة فاشلة هتكتب صف.
- **الترشيح:** `ActorId = Guid.Empty`، و`TargetType = "internal"`، مع **حماية من الإغراق** (مثلًا صف واحد على الأكتر في الدقيقة لنفس مصدر الطلب، والباقي يتعدّ بس)، عشان محاولات بالجملة ما تملاش الجدول. السيشن يقترح الشكل بعد ما يشوف `AuditLogger`.

### D20 — شرط الفهرس الفريد المفلتر لـ `Reports`
- **الترشيح:** نمشي بشرط الـ DDL: `UserId IS NOT NULL AND ScanId IS NOT NULL`، لأن `UserId` بيتصفّر عند `Ingested`. بعدها نصلّح §6.7 في الـ Reference.

### D21 — حذف الحساب قبل ما الأجهزة (G8) تتبني
`deletedCounts.devices` موجود في الرد، لكن `Devices` لسه ما اتبنتش.
- **الترشيح:** `devices` يرجع `0` في G6، وG8 يضيف العدّ الفعلي (والحذف بيحصل أصلًا بالـ cascade لما يتمسح صف `Users`).

---

## 4) الـ ERD والـ Diagrams

```mermaid
erDiagram
    Users |o--o{ Reports : "UserId (Restrict، يتصفّر عند Ingested)"
    Scans |o--o{ Reports : "ScanId (SetNull)"
    Reports ||--o{ ReviewDecisions : "has (Cascade)"
    Reports {
        uniqueidentifier Id PK "= reportId المستقر مع DE"
        uniqueidentifier UserId FK "nullable"
        uniqueidentifier ScanId FK "nullable، مرجع داخلي"
        nvarchar20 Status "PendingReview|Accepted|Rejected"
        nvarcharmax CleanedText "nullable، يتحذف مع Reject"
        nvarchar20 Category "nullable، يتحذف مع Reject"
        nvarcharmax AnalysisSnapshotJson "nullable، تتحذف بعد القرار"
        bit ConsentGiven "لازم 1"
        nvarchar20 IngestionState "None|Pending|Ingested"
        nvarchar64 DatasetVersion "nullable"
        nvarchar500 ReviewNote "nullable بعد scrub"
        datetime2 CreatedAt
        datetime2 ReviewedAt "nullable، أساس FIFO"
        uniqueidentifier ReviewedBy "nullable، بدون FK"
        rowversion RowVersion "لمنع مراجعتين متزامنتين"
    }
    ReviewDecisions {
        uniqueidentifier Id PK
        uniqueidentifier ReportId FK
        uniqueidentifier ReviewerId "بدون FK"
        nvarchar10 Decision "Accept|Reject"
        datetime2 DecidedAt "بدون نص ولا ملاحظة"
    }
```

- `ReviewDecisions` **بدون نص ولا ملاحظة** عمدًا.
- فهارس: `Reports(Status, IngestionState, ReviewedAt)` لـ FIFO، و`UX_Reports_User_Scan` الفريد المفلتر (D20).
- Check constraints: `Reports.Status` و`Reports.IngestionState` و`ConsentGiven = 1`، و`ReviewDecisions.Decision`.
- Enums جديدة (نصوص): `ReportStatus` و`IngestionState` و`ReviewAction`.

**دورة حياة البلاغ:**

```mermaid
stateDiagram-v2
    [*] --> PendingReview: POST /api/reports (بعد scrub)
    PendingReview --> Accepted: Accept (+ فئة) ← IngestionState = Pending
    PendingReview --> Rejected: Reject ← يتحذف النص والفئة واللقطة والملاحظة
    Accepted --> Accepted: outcome=Ingested ← IngestionState = Ingested (UserId وScanId = null)
    Accepted --> [*]: outcome=Discarded ← البلاغ يتحذف
    PendingReview --> [*]: حذف حساب المستخدم
    Rejected --> [*]: حذف حساب المستخدم
    Accepted --> [*]: حذف الحساب (لو لسه Pending)
```

**مسار البلاغ من الفحص:**

```mermaid
sequenceDiagram
    participant U as User
    participant R as ReportService
    participant S as IScrubber
    participant D as DB
    U->>R: POST /api/reports { scanId, consentGiven }
    R->>D: فحص مملوك + Completed + مفيش بلاغ مكرر
    R->>S: Scrub(Content أو OcrText)
    S-->>R: CleanedText (أو ScrubFailedException ← 422 ولا يُحفظ شيء)
    R->>S: Scrub(summary / reasons / claims) لكل لغة
    R->>D: INSERT Report (PendingReview, ConsentGiven, لقطة بقائمة سماح)
    R-->>U: 201 { id, status, createdAt }
```

---

## 5) الـ Endpoints (G6)

| Method | Route | الصلاحية | الرد |
|---|---|---|---|
| POST | `/api/reports` | User | `201 { id, status: PendingReview, createdAt }`. `422 pii_scrub_failed` |
| GET | `/api/reports/mine` | User | `{ items: ReportSummary[] }` (`id, status, createdAt, reviewedAt?`) |
| GET | `/api/admin/reports` | Reviewer | `status?` (الافتراضي `PendingReview`، الأقدم أولًا) ← `AdminReportSummary` |
| GET | `/api/admin/reports/{id}` | Reviewer | `AdminReportDetail` (بدون `scanId`) |
| PUT | `/api/admin/reports/{id}/review` | Reviewer | `200 AdminReportDetail`. `Accept` بدون فئة `400`، غير `PendingReview` `409` |
| GET | `/internal/reports/accepted` | مفتاح الخدمة | `[{ reportId, cleanedText, category }]` FIFO + `X-Pending-Count` |
| POST | `/internal/reports/{id}/outcome` | مفتاح الخدمة | `204` (جدول 8.3 في الـ Spec) |
| DELETE | `/api/users/me/data` | User | `200 { deleted, deletedCounts }`. آخر Admin `409` |

`/internal/*` خارج Swagger العام (وثيقة `internal`)، ومفتاحه `RASID_INTERNAL_SERVICE_KEY` مختلف عن مفتاح الـ AI، والمقارنة constant-time.

---

## 6) قواعد العمل (من الـ Spec 8.1..8.4، قيم ابتدائية)

**إنشاء البلاغ**
- بالظبط واحد من `scanId` أو `text`، و`consentGiven = true`.
- `scanId` لازم يخص المستخدم (غيره `404`) وحالته `Completed` (غير كده `409`)، ومفيش بلاغ مكرر لنفس (المستخدم، الفحص) ← `409`.
- النص من `Scans.Content` (نص/رابط) أو `OcrText` (صورة). الصورة الأصلية ما بتتحفظش أبدًا. بلاغ بنص مباشر: 10 إلى 4000 بعد التنظيف (D18 للصور).
- **الـ scrub إلزامي وfail-closed** (`IScrubber`): أي فشل ← `422 pii_scrub_failed` ولا يُحفظ **أي شيء**.
- **لقطة التحليل بقائمة سماح:** كما هي `verdict/category/confidence/sources/agents`. وبعد scrub (لكل لغة في الخرائط): `summary/reasons/extracted.claims`. وتتحذف `phones` و`entities`، و`links` تتقلّص للنطاق (D16). بلاغ نصي مباشر: اللقطة `null`.

**المراجعة (Reviewer فقط، بدون وراثة لـ Admin)**
- مراجعة بلاغ مش `PendingReview` ← `409` (بـ `RowVersion`، و`DbUpdateConcurrencyException` ← `409 conflict`).
- `Accept`: لازم فئة (D17) وإلا `400`. تتحفظ `Category` و`ReviewedBy/At`. اللقطة تتحذف. `IngestionState = Pending`. ملاحظة المراجع ≤ 500 وبتتنقّى بالـ scrub.
- `Reject`: يتحذف `CleanedText` و`Category` واللقطة والملاحظة، ويفضل الصف بالحالة والتواريخ فقط.
- الحالتين: صف في `ReviewDecisions` (بلا نص) + `AuditLogs: report.review`.
- لا `scanId` ولا نتيجة حية في أي رد إداري.
- «بلاغاتي»: `Accepted` المستوعب بيختفي، و`Rejected` بيظهر بالحالة بس.

**المسارات الداخلية (الـ DE)**
- `GET accepted?limit=` (الافتراضي 100، الأقصى 500): `Accepted` + `IngestionState = Pending` بس، FIFO بـ `ReviewedAt` ثم `Id`، و`X-Pending-Count`. بدون `UserId` ولا `ScanId` ولا timestamps.
- `outcome = Ingested` + `datasetVersion` (`[A-Za-z0-9._-]{1,64}`، إلزامي): `204`، يصفّر `UserId` و`ScanId`، `IngestionState = Ingested`. مكرر بنفس النسخة `204`. نسخة مختلفة `409`. بلاغ غير موجود `404`.
- `outcome = Discarded`: `204` ويحذف البلاغ (حتى لو غير موجود).
- `datasetVersion` غير صالح ← `400`. مفتاح الخدمة غلط/ناقص ← `401` + `service.key_failed` (بدون المفتاح، D19).

**حذف الحساب (`DELETE /api/users/me/data`، معاملة واحدة، `{ confirmation: true }`)**
1. يلغي ويحذف Jobs وفحوصات المستخدم وملفاتها المؤقتة.
2. يحذف `RefreshTokens` (والأجهزة، D21).
3. يحذف بلاغات `PendingReview` و`Rejected` و`Accepted` غير المستوعبة.
4. **لا يمس** `Accepted` المستوعب (UserId اتصفّر أصلًا)، ولا `ScanTrendFacts` ولا العدادات.
5. يحذف صف `Users`. و`AuditLogs` بتفضل (`user.delete_data` بـ `ActorId` بس).
6. آخر Admin ما يتحذفش ← `409` ولا يُحذف شيء.

**اللوج:** ممنوع نص البلاغ أو ناتج الـ scrub أو الملاحظة أو مفتاح الخدمة. المسموح الحقول الموجودة في الـ allowlist بس.

**الـ Spec يذكر:** لو `rasid-pipelines` عملت upsert في Qdrant والمستخدم حذف حسابه قبل الـ outcome، الـ Backend يرجّع `404` على `Ingested`، والـ DE يمسح النقطة ونسخة الـ staging عندهم. ده مسؤولية DE، والـ Backend بس يضمن الـ `404`.

---

## 7) الأجزاء (كل جزء برانش + PR)

> قبل كل جزء: السيشن يطلب الملفات (قسم 0) ويستنى. والقرارات D16..D21 تتعرض قبل الجزء اللي بيحتاجها.

### P1 — Domain والـ Persistence
**برانش:** `feat/backend-g6-p1-persistence`
- الـ Enums الثلاثة، `Report` و`ReviewDecision` (بسلوك: `Accept` و`Reject` و`MarkIngested` وانتقالات الحالة)، الـ Configurations، `RowVersion`، الفهارس والـ check constraints (D20)، تسجيل الـ `DbSet`، Migration جديدة.
- **اختبارات:** Domain (الانتقالات المسموحة والمرفوضة، `Reject` يمسح الحقول، `Accept` يتطلب فئة)، Integration على SQL حقيقي (الـ migration من صفر، القيود، فرادة (UserId, ScanId) المفلترة، `SetNull` عند حذف فحص، `Restrict` من `Users`، `Cascade` على `ReviewDecisions`، `RowVersion` يرفض تحديثين متزامنين).
- **القبول:** Migration من صفر + CI أخضر.

### P2 — العقود واللقطة
**برانش:** `feat/backend-g6-p2-contracts`
- DTOs (`CreateReportRequest`, `ReportCreatedDto`, `ReportSummaryDto`, `AdminReportSummaryDto`, `AdminReportDetailDto`, `AnalysisSnapshotDto`, `ReviewReportRequest`, `AcceptedReportDto`, `ReportOutcomeRequest`, `DeleteMyDataRequest/Response`)، الـ Validators (**برسائل باللغتين**)، `IReportService` و`IReportReviewService` و`IInternalReportsService` و`IUserDataDeletionService`، و**بانّي اللقطة بقائمة السماح** (دالة نقية).
- **اختبارات:** كل قاعدة validation بحالة ناجحة وفاشلة (واحد من `scanId`/`text`، `consentGiven`، 10..4000، `decision`، `note` ≤ 500، `datasetVersion`، `confirmation`)، وبانّي اللقطة (الحقول المسموحة بس، `phones` و`entities` اتحذفوا، `links` ← host حسب D16، الخرائط اللغوية بتتعمل لها scrub لكل لغة، بلاغ نصي ← `null`).
- **القبول:** مطابقة جدول القواعد في قسم 12 من الـ Reference.

### P3 — إنشاء البلاغ و«بلاغاتي»
**برانش:** `feat/backend-g6-p3-report-service`
- `ReportService` (`CreateAsync` و`ListMineAsync`) و`ReportsController` (`POST` و`GET mine`).
- **اختبارات (Integration):** بلاغ من فحص نص/رابط/صورة، `404` لفحص غيره، `409` لفحص مش `Completed`، `409` لبلاغ مكرر، `400` لـ `scanId` و`text` معًا أو `consentGiven=false`، **فشل الـ scrub = `422` ولا صف اتكتب**، لقطة صح، حد النص (D18)، «بلاغاتي» (`Accepted` المستوعب بيختفي و`Rejected` بالحالة بس)، الـ logs ما فيهاش النص، الرسائل باللغتين.
- **القبول:** سيناريوهات البلاغ في قسم 16 من الـ Reference خضرا.

### P4 — مراجعة الإدارة
**برانش:** `feat/backend-g6-p4-review`
- `ReportReviewService` (`ListAsync`/`GetAsync`/`ReviewAsync`) و`AdminReportsController` وتحديث `Permissions` (Reviewer فقط) و`report.review` في الـ Audit.
- **اختبارات:** `Accept` بدون فئة `400`، فئة المراجع مقابل اللقطة (D17)، `Reject` يمسح النص والفئة واللقطة والملاحظة، مراجعة بلاغ مش `PendingReview` `409`، **مراجعتين متزامنتين** = واحدة بس تنجح (`RowVersion`)، ملاحظة بـ scrub (وفشله `422`)، لا `scanId` في أي رد، `ReviewDecisions` بدون نص، **مصفوفة الصلاحيات** (User و Admin = `403` على مسارات Reviewer، وReviewer = `2xx`).
- **القبول:** مسار المراجعة كامل.

### P5 — المسارات الداخلية
**برانش:** `feat/backend-g6-p5-internal`
- `InternalAuthOptions`، `ServiceKeyAuthHandler` (constant-time، من غير تسجيل المفتاح)، `InternalReportsService` و`InternalReportsController` (وثيقة Swagger `internal`)، و`service.key_failed` (D19).
- **اختبارات:** `GET accepted` (FIFO، `limit` يتحترم والأقصى 500، `X-Pending-Count`، لا `UserId`/`ScanId`/timestamps)، `outcome` كل صفوف جدول 8.3 (Ingested ثم مكرر ثم نسخة مختلفة ثم بلاغ محذوف، Discarded لبلاغ موجود وغير موجود، `400` لنسخة غلط)، مفتاح غلط أو ناقص `401` + audit بدون المفتاح، وإن `/internal` مش ظاهر في `/swagger/v1`، ومفتاح الـ AI مرفوض على المسارات الداخلية.
- **القبول:** DE يقدر يشغّل `GET accepted` و`outcome` على بيئة اختبار.

### P6 — حذف بيانات المستخدم
**برانش:** `feat/backend-g6-p6-user-deletion`
- `UserDataDeletionService` و`UsersController` (`DELETE /api/users/me/data`) في معاملة واحدة (D21)، وإعادة استخدام `IScanCanceller` و`ITempFileStore` لإلغاء الـ Jobs ومسح الملفات.
- **اختبارات (Integration):** يحذف الفحوصات والملفات والرموز والبلاغات غير المستوعبة، **يبقي** البلاغ المستوعب (`Ingested`) بدون هوية، آخر Admin `409` ولا يُحذف شيء، `confirmation=false` `400`، فحص `Processing` بيتلغي وملفه بيتمسح، الـ `AuditLogs` تفضل، `deletedCounts` صح، وبعد الحذف التوكن القديم `401`.
- **القبول:** سيناريو الحذف في قسم 16 خضرا.

### P7 — الإقفال
**برانش:** `feat/backend-g6-p7-closing`
- سكربت smoke للمسار الكامل (تسجيل ← فحص ← بلاغ ← مراجعة ← `GET accepted` ← `outcome`)، وتمديد `tools/smoke.ps1` لو مناسب، وقسم **"ملاحظات الواجهات: البلاغات (G6)"** في `frontend-notes.md` (الحدود، أكواد `409/422`، سلوك `Accepted` المستوعب في «بلاغاتي»، وإن الحذف = حذف الحساب).
- **القبول:** المسار الكامل شغّال على الـ stub، والـ CI أخضر.

---

## 8) معيار إقفال G6

- [ ] P1..P7 متدمجين والـ CI أخضر.
- [ ] مسار البلاغ كامل: بلاغ ← مراجعة ← `GET accepted` ← `outcome` (وكمان `Discarded`).
- [ ] مفيش أي مسار بيحفظ نص من غير ما يعدّي على `IScrubber`، وفشله بيوقف الحفظ (اختبارات).
- [ ] المراجعة المتزامنة `409`، والحذف بيبقي المستوعب بدون هوية، وآخر Admin محمي.
- [ ] D16..D21 متسجّلين في الـ Reference. المربعات اتحدّثت (قسم 6.3 و7 و8 و9.3/9.4/9.6/9.8 والاختبارات)، و`PROJECT-STRUCTURE.md` اتحدّث بالملفات الجديدة.
- [ ] `frontend-notes.md` فيه قسم G6، وDE اتبلّغوا إن المسارات الداخلية جاهزة.

---

## 9) نص الافتتاح

```text
أنا مكمل شغل مشروع راصد (Backend). المجموعة: G6 — البلاغات (Reports).
الريبو: Ali-Ahmed-Farag/Rasid، الشغل في backend/، على Windows PowerShell و.NET 8، المسار D:\projects-frelance\Rasid.
أنا اللي شغال على الباك إند كله (Backend 1 وBackend 2).

الملفات المرفقة: G6-Reports.md وG0-Foundation.md وPROJECT-STRUCTURE.md (Post-G5) والـ Master Spec والـ Implementation Reference (المحدّثة بعد G5) وملخص قرارات G5 مع DE.

الحالة: G0..G5 متدمجين على main والـ CI أخضر. احنا هنبدأ الجزء: <P?>.
ملاحظات: IScrubber جاهز ومسجّل (ScrubFailedException = 422 pii_scrub_failed)، الـ Ledger والـ DomainExtractor مؤجلين لـ G7، والأجهزة في G8.

التزم ببروتوكول "اطلب قبل ما تعدّل" (قسم 0): ما تكتبش ولا تقترح تعديل على أي ملف موجود قبل ما أرفعه.
أي قرار مش مكتوب في الملف (D16..D21 وغيرها) اعرضه عليّا كسؤال واستنى ردي.
ابدأ بعرض D16 وD17 وD18 عليّا، وبعدها اطلب ملفات P1.
```
