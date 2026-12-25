# G7 — الاتجاهات (+ Docker/README) | راصد Backend

> ملف افتتاح سيشن. ارفعه مع: `G0-Foundation.md` و`PROJECT-STRUCTURE.md` و`Rasid-Backend-Master-Spec.md` (**v1.2.3**) و`Rasid-Backend-Implementation-Reference.md` (**v1.2.3**).
> **حالة البداية:** G0..G6 متدمجين على `main` (آخر commit اتراجع: `a9c7d3c`).

## 0) بروتوكول "اطلب قبل ما تعدّل" (إلزامي)

1. ممنوع تكتب أو تقترح نسخة من ملف موجود قبل ما أرفع محتواه الحالي.
2. قبل كل جزء اطلع قائمة "ملفات محتاجها" (المسار + السبب) واستنى.
3. لو احتجت ملف في نص الشغل: وقّف واطلبه.
4. الملفات الجديدة بس تتكتب من غير رفع، بعد التأكد إن مفيش ملف بنفس الاسم.
5. عند التعارض مع الـ Spec أو الـ Reference: الكود هو الواقع، وبلّغني.
6. ملفات كاملة drop-in، وأوامر PowerShell (بدون `&&`، الملفات بـ `Write-RepoFile` وhere-string، وممنوع `git add .`).
7. أي قرار مش مكتوب هنا: سؤال بخيارات وترشيح، واستنى ردي.

## 1) الهدف

- كل فحص `Completed` يكتب **fact واحد بدون هوية** مرة واحدة بس (Ledger)، داخل معاملة الإكمال.
- `GET /api/admin/stats/trends` من جداول التجميع اللي بيكتبها الـ DE.
- `Dockerfile` وjob في الـ CI وREADME (أنا اللي هعملهم).
- إصلاح من مراجعة G6: حماية آخر Admin.

**مش هنا:** إدارة المستخدمين والتنبيهات والأجهزة وmodel-quality (G8)، وCompose وTLS وrate limiting وOpenAPI snapshot (G9)، وأي كود تجميع (ده بتاع الـ DE).

## 2) قبل ما تبدأ

- [ ] رفع v1.2.3 (الـ Spec والـ Reference والسجل) على `main`.
- [ ] **التفعيل:** H-02 وH-03 وH-07 لسه منتظرين X-12. نبني عادي، والتفعيل بعد الاعتماد.
- [ ] **X-11:** ترخيص مكتبة PSL يتحسم قبل P1 (D22).

## 3) قرارات (تتعرض عليّا قبل الجزء اللي محتاجها)

| # | الموضوع | الخيارات | الترشيح وسببه | الجزء |
|---|---|---|---|---|
| D22 | مكتبة PSL | (أ) `Nager.PublicSuffix` مع ملف `public_suffix_list.dat` محلي · (ب) parser خاص | **أ**: أقل كود وأخطاء، ومن غير شبكة وقت التشغيل. السيشن تتأكد من ترخيص المكتبة وملف القائمة وإصدارها قبل الإضافة | P1 |
| D23 | مفاتيح HMAC ناقصة أو غلط | (أ) Production ما يبدأش · (ب) يبدأ ويفشّل الإكمال | **أ**: الغلط يظهر عند التشغيل مش مع أول مستخدم | P3 |
| D24 | host من غير registrable domain (IP، `localhost`) | (أ) `Domain = null` · (ب) نخزن الـ host | **أ**: متسق مع BD-52، ومفيش IPs في `topDomains` | P1 |
| D25 | سكربتات `db/init` قبل Compose | (أ) تتكتب وتتختبر في G7 وتتشغل آليًا في G9 · (ب) تتأجل كلها | **أ**: الـ DE محتاج الـ login والصلاحيات | P4 |
| D26 | صورة الـ runtime | (أ) `aspnet:8.0` · (ب) Alpine · (ج) chiseled | **أ**: أقل مشاكل مع ICU وSqlClient | P6 |
| D27 | `HEALTHCHECK` | (أ) في Compose (G9) · (ب) في الـ Dockerfile | **أ**: من غير تثبيت أدوات زيادة في الصورة | P6 |
| D28 | المسارات جوه الـ container | (أ) PII `:ro` في `/app/contracts/pii`، و`RASID_TEMP_DIR=/app/tmp` · (ب) مسارات تانية | **أ** | P6 |
| D29 | job الـ Docker في الـ CI | (أ) build بس على PR، من غير push · (ب) من غير job | **أ**: يمسك كسر الـ Dockerfile بدري | P7 |
| D30 | لغة الـ README | (أ) عربي والأوامر إنجليزي · (ب) إنجليزي | **أ** | P8 |
| D31 | سباق آخر Admin | (أ) معاملة `Serializable` · (ب) lock صريح (`UPDLOCK, HOLDLOCK`) | **أ**: تعديل صغير، والـ retry الموجود يعيد القراءة. السيشن تتأكد إن الـ deadlock بيوصل للـ retry | P0 |

## 4) الـ ERD والمسار

```mermaid
erDiagram
    TrendIngestionLedger {
        bigint Id PK
        int KeyVersion "UNIQUE مع DedupKey (النوع النهائي من الـ Spec 5)"
        string DedupKey "HMAC-SHA-256 hex"
        datetime2 CommittedAt
    }
    ScanTrendFacts {
        bigint Id PK
        date Day
        nvarchar20 Category "nullable"
        nvarchar20 Verdict
        varchar253 Domain "nullable, punycode lowercase"
    }
    TrendDailyCategoryCounts {
        bigint Id PK
        date Day "UNIQUE مع Category"
        nvarchar20 Category "nullable"
        int Count
    }
    TrendDailyDomainCounts {
        bigint Id PK
        date Day "UNIQUE مع Domain"
        varchar253 Domain
        int Count
    }
```

مفيش FK بين الجداول دي ولا أي ربط بمستخدم أو فحص، وده مقصود.

```mermaid
flowchart LR
    W[Worker] --> C[معاملة الإكمال]
    C --> R[ScanResults + Evidence]
    C --> L[Ledger]
    C --> F[ScanTrendFacts]
    F --> DE[rasid-pipelines]
    DE --> A[TrendDaily*]
    A --> S[GET /api/admin/stats/trends]
```

## 5) قواعد العمل (Spec 5.3..5.5 و6.3 و9)

**معاملة الإكمال:** تحديث الفحص المشروط ← فحص الـ Ledger بكل إصدارات المفاتيح المحتفظ بها (موجود = rollback) ← النتيجة والأدلة ← Ledger بالمفتاح الحالي ← fact ← إنهاء الـ Job. أي فشل = rollback كامل.

- `DedupKey = HMAC_SHA256(secret[v], UTF8(v + ":" + scanId))` بصيغة hex. السيشن تثبّت صيغة `v` و`scanId` النصية بـ test vector.
- المفاتيح في `RASID_TREND_HMAC_KEYS` و`RASID_TREND_HMAC_CURRENT`. ما تتسجلش في اللوج. مفيش purge للـ Ledger في v1.
- `Day` = تاريخ UTC لـ `CompletedAt`. `Category = null` مع `Unsure` بس. مفيش fact لـ `Failed` أو `Cancelled`.
- `Domain`: من رابط الإدخال لفحص `Link`، وإلا أول `extracted.links`، وإلا `null`. punycode حروف صغيرة.

**الإحصائيات (Reviewer فقط):**

- `from/to` شاملين UTC، حد أقصى 366 يوم، الافتراضي آخر 30 يوم، و`from ≤ to`، وإلا `400`.
- `byCategory` للفئات الثلاثة، و`unclassifiedCount` منفصل، و`byDay` من نفس جدول الفئات.
- `topDomains` أعلى 10 بشرط المجموع `≥ RASID_TRENDS_MIN_K` (الافتراضي 5، وأقل من 3 = التطبيق ما يبدأش).
- من التجميعات بس، ومفيش بيانات = قوائم فاضية وأصفار.

**SQL:** `READ_COMMITTED_SNAPSHOT ON`. و`rasid_pipelines` له `SELECT` على الـ facts، وCRUD على جدولي التجميع، ولا حاجة غير كده. كلمة السر من البيئة.

## 6) الأجزاء (كل جزء برانش + PR + CI أخضر + merge)

| الجزء | البرانش | المحتوى | الاختبارات ومعيار القبول |
|---|---|---|---|
| P0 | `feat/backend-g7-p0-last-admin` | `UserDataDeletionService` (D31) | اتنين Admins بيحذفوا في نفس الوقت: واحد ينجح والتاني `409`، ويفضل Admin |
| P1 | `feat/backend-g7-p1-dedup-domain` | `DedupKeyService` و`DomainExtractor` وOptions | test vector ثابت، دوران المفتاح، `.com.eg`، IDN، IP، رابط غلط |
| P2 | `feat/backend-g7-p2-persistence` | الكيانات الأربعة والـ configurations والـ migration | migration من صفر على SQL حقيقي، القيود والفهارس |
| P3 | `feat/backend-g7-p3-completion` | Ledger وfact في `ScanCompletionService`، وفحص الإعدادات (D23) | مرة واحدة بالظبط، مفتاح قديم يمنع التكرار، rollback كامل، إلغاء = مفيش fact، اختبارات G3 لسه خضرا |
| P4 | `feat/backend-g7-p4-sql-init` | `db/init/00-rcsi.sql` و`01-pipelines-login.sql` | `SELECT` من `Reports` و`INSERT` في الـ facts بيفشلوا بـ login الـ DE |
| P5 | `feat/backend-g7-p5-stats` | الـ DTOs والخدمة والـ Controller | المصالحة `Σ byCategory + unclassified = Σ byDay`، `k`، التواريخ، الصلاحيات (User وAdmin = `403`) |
| P6 | `feat/backend-g7-p6-dockerfile` | `backend/Dockerfile` و`backend/.dockerignore` | multi-stage، مستخدم مش root، مفيش أسرار ولا ملفات PII في الصورة. حدد الـ build context وملف `public_suffix_list.dat` |
| P7 | `feat/backend-g7-p7-docker-ci` | job منفصل في `backend-ci.yml` (D29) | الملف كامل، والـ jobs الحالية (`backend-build-test` و`secret-scan`) من غير تغيير |
| P8 | `feat/backend-g7-p8-closing` | `backend/README.md` والـ smoke وتحديث الوثائق و`frontend-notes.md` | كل أمر في الـ README متجرب، واللي ما اتجربش مكتوب جنبه |

## 7) معيار الإقفال

- [ ] P0..P8 متدمجين والـ CI أخضر.
- [ ] كل `Completed` له fact واحد، ومفيش أي هوية في جداول الاتجاهات.
- [ ] `stats/trends` شغال ببيانات تجميع تجريبية، وصلاحيات `rasid_pipelines` متختبرة.
- [ ] D22..D31 متسجلين في الـ Reference، و`PROJECT-STRUCTURE.md` متحدث.
- [ ] رسالة جاهزة للـ DE: جداول الاتجاهات والـ login جاهزين، ومطلوب التجميع.

## 8) نص الافتتاح

```text
أنا مكمل شغل مشروع راصد (Backend). المجموعة: G7 — الاتجاهات (+ Docker/README).
الريبو: Ali-Ahmed-Farag/Rasid، الشغل في backend/، على Windows PowerShell و.NET 8، المسار D:\projects-frelance\Rasid.
أنا اللي شغال على الباك إند كله.
المرفقات: G7-Trends.md وG0-Foundation.md وPROJECT-STRUCTURE.md والـ Master Spec v1.2.3 والـ Implementation Reference v1.2.3.
التزم ببروتوكول "اطلب قبل ما تعدّل" (قسم 0).
ابدأ بعرض D31، وبعد ردي اطلب ملفات P0.
```
