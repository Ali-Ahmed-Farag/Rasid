# G8 — الإدارة وجودة الموديل والتنبيهات | راصد Backend

> ملف افتتاح سيشن. ارفعه مع: `G0-Foundation.md` و`PROJECT-STRUCTURE.md` و`Rasid-Backend-Master-Spec.md` (**v1.2.4**) و`Rasid-Backend-Implementation-Reference.md` (**v1.2.4**).
> **حالة البداية:** G0..G7 متدمجين على `main` (آخر commit اتراجع: `5e47b82`).
> **قبل P1:** يفضل PR بتاع BD-95 يكون اتحسم، علشان ما تبنيش فوق `patternsVersion` قديم.

## 0) بروتوكول "اطلب قبل ما تعدّل" (إلزامي)

1. ممنوع تكتب أو تقترح نسخة من ملف موجود قبل ما أرفع محتواه الحالي.
2. قبل كل جزء اطلع قائمة "ملفات محتاجها" (المسار + السبب) واستنى.
3. لو احتجت ملف في نص الشغل: وقّف واطلبه.
4. الملفات الجديدة بس تتكتب من غير رفع، بعد التأكد إن مفيش ملف بنفس الاسم.
5. عند التعارض مع الـ Spec أو الـ Reference: الكود هو الواقع، وبلّغني.
6. ملفات كاملة drop-in، وأوامر PowerShell (بدون `&&`، الملفات بـ `Write-RepoFile` وhere-string، وممنوع `git add .`).
7. أي قرار مش مكتوب هنا: سؤال بخيارات وترشيح، واستنى ردي.

## 1) الهدف

- Admin: قائمة المستخدمين، تغيير الدور، وسجل التدقيق.
- تقرير جودة الموديل: نشر وعرض.
- Reviewer: إنشاء وحذف التنبيهات، والعرض العام، وتسجيل الأجهزة، وإرسال FCM.

**مش هنا:** Rate limiting وCompose وTLS وOpenAPI snapshot (G9).

## 2) قرارات (تتعرض عليّا قبل الجزء اللي محتاجها)

| # | الموضوع | الخيارات | الترشيح وسببه | الجزء |
|---|---|---|---|---|
| D47 | X-04 (Firebase) لسه مش محسوم | (أ) نبني كله خلف `IPushSender`، والإرسال الحقيقي يتجرب لما الحساب يتوفر · (ب) نأجل التنبيهات كلها | **أ**: الواجهات ما تقفش على حساب خارجي | P4 |
| D48 | إعدادات FCM ناقصة | (أ) التطبيق يقوم والـ push متوقف مع warning · (ب) Production ما يبدأش | **أ**: التنبيهات تفضل شغالة من غير push | P6 |
| D49 | تنبيه انتهى قبل ما يتبعت | (أ) ما يتبعتش ويتعلّم إنه اتعامل معاه · (ب) يتبعت | **أ**: يمنع إشعارات قديمة لما FCM يتفعّل | P6 |
| D50 | ضمان الإرسال | (أ) at-most-once: حجز `PushSentAt` بتحديث مشروط قبل الإرسال · (ب) at-least-once | **أ**: تكرار التنبيه أسوأ من ضياع دفعة في v1، والدفعات الفاشلة تتسجل بالعدد بس | P6 |
| D51 | مكتبة JSON Schema (draft 2020-12) | (أ) `JsonSchema.Net` · (ب) `NJsonSchema` | **أ** لدعمها 2020-12. **لازم التأكد من ترخيص الإصدار المختار قبل الإضافة** | P3 |
| D52 | مكان الـ schema وقت التشغيل | (أ) embedded resource في الباك إند مع test إنه مطابق لـ `ai/contracts` · (ب) mount وقت التشغيل | **أ**: الـ build context هو `backend/` (D42) | P3 |
| D53 | سباق تغيير الدور مع حذف الحساب | (أ) `Serializable` لأي تغيير بيشيل دور Admin، مع نفس الـ retry بتاع D31 · (ب) lock صريح | **أ**: متسق مع D31 | P1 |
| D54 | `from/to` في سجل التدقيق | (أ) أيام UTC شاملة زي الاتجاهات · (ب) timestamps كاملة | **أ** | P2 |

**معلق خارج الباك إند:** X-10 (فصل Reviewer وAdmin)، وH-07 (الـ schema لسه مكتوب عليه Draft). نبني على الموجود، وأي تغيير = `CHG`.

## 3) الـ ERD

```mermaid
erDiagram
    Users ||--o{ Devices : has
    Devices {
        guid Id PK
        guid UserId FK
        string Platform "Android"
        nvarchar450 Token "UNIQUE"
        datetime2 RegisteredAt
    }
    Alerts {
        guid Id PK
        string Title
        string Description
        datetime2 StartsAt
        datetime2 EndsAt "nullable"
        datetime2 CreatedAt
        guid CreatedBy
        datetime2 PushSentAt "nullable"
        datetime2 DeletedAt "nullable"
    }
    ModelQualityReports {
        guid Id PK
        string ModelVersion "UNIQUE مع TestSetVersion"
        string TestSetVersion
        string TestSetName "Open أو Egy"
        int SchemaVersion
        string ReportJson
        datetime2 EvaluatedAt
        datetime2 PublishedAt
        guid PublishedBy
    }
```

## 4) قواعد العمل

- **الأدوار (BD-89):** Admin ما يغيّرش دور نفسه، وما يتشالش آخر Admin (`409`). التغيير يتسجل `role.change` ويسري على endpoints الـ Reviewer/Admin فورًا.
- **المستخدمين:** pagination (BD-76) وفلتر `role`. الرد `{ id, email, role, status, createdAt }` بس.
- **التدقيق:** pagination، وفلتر `action` و`from/to`. من غير أي محتوى.
- **جودة الموديل (BD-83 وCHG-09):** `201`، والمخالف للـ schema = `400`، والتكرار على (`modelVersion`, `testSetVersion`) = `409`. التقرير يتخزن كما هو ويتسجل `quality.publish`. القراءة: أحدث `egy`، وإلا أحدث `open`، وإلا `404 model_quality_unavailable`. و"الأحدث" = أكبر `EvaluatedAt`.
- **التنبيهات (قسم 13):** `title` من 3 لـ 120، و`description` لحد 2000، و`endsAt ≥ startsAt`. العام بيعرض النشط بس، و`GET /{id}` بيعرض أي منشور. الحذف soft مع `alert.delete`.
- **الأجهزة:** نفس الـ token لمستخدم تاني بيتنقل له (`201`).
- **حذف الحساب (8.4):** لازم يمسح `Devices` كمان، لأن الجدول ما كانش موجود وقت G6.
- **الإرسال:** كل دقيقة، دفعات 500، والـ payload العنوان و`alertId` بس. `UNREGISTERED` و`INVALID_ARGUMENT` يحذفوا التوكن. التوكن ما يتسجلش في اللوج.

## 5) الأجزاء (كل جزء برانش + PR + CI أخضر + merge)

| الجزء | البرانش | المحتوى | الاختبارات ومعيار القبول |
|---|---|---|---|
| P1 | `feat/backend-g8-p1-admin-users` | قائمة المستخدمين وتغيير الدور (D53) | الصلاحيات، النفس وآخر Admin = `409`، حذف وتنزيل متزامنين يفضل Admin |
| P2 | `feat/backend-g8-p2-audit` | `GET audit-logs` | الفلاتر والحدود، Admin فقط |
| P3 | `feat/backend-g8-p3-model-quality` | الجدول والـ migration و`POST`/`GET` | المثالين في `ai/contracts/examples` يعدّوا، مخالف `400`، تكرار `409`، fallback |
| P4 | `feat/backend-g8-p4-alerts` | التنبيهات العامة والإدارية | التوقيتات، soft delete، الصلاحيات |
| P5 | `feat/backend-g8-p5-devices` | `POST /api/devices` وتعديل حذف الحساب | نقل التوكن، التوكن بيتمسح مع الحساب |
| P6 | `feat/backend-g8-p6-push` | `IPushSender` و`FirebaseAdmin` و`AlertPublisher` وتوثيق المتغيرات | دفعات، مرة واحدة، تنبيه منتهي، توكن ميت، إعدادات ناقصة |
| P7 | `feat/backend-g8-p7-closing` | smoke وREADME و`PROJECT-STRUCTURE.md` والـ Reference و`frontend-notes.md` | كل الأوامر متجربة |

## 6) معيار الإقفال

- [ ] P1..P7 متدمجين والـ CI أخضر.
- [ ] D47..D54 متسجلين في الـ Reference.
- [ ] مفيش أسرار Firebase في الريبو أو الصورة.
- [ ] لو X-04 لسه مفتوح: مكتوب صراحة إن الإرسال الحقيقي ما اتجربش.
- [ ] رسائل جاهزة: React 2 (الـ Admin)، Flutter (الأجهزة والإشعار)، DS (نشر التقرير).

## 7) نص الافتتاح

```text
أنا مكمل شغل مشروع راصد (Backend). المجموعة: G8 — الإدارة وجودة الموديل والتنبيهات.
الريبو: Ali-Ahmed-Farag/Rasid، الشغل في backend/، على Windows PowerShell و.NET 8، المسار D:\projects-frelance\Rasid.
المرفقات: G8-Admin-Alerts.md وG0-Foundation.md وPROJECT-STRUCTURE.md والـ Master Spec v1.2.4 والـ Implementation Reference v1.2.4.
التزم ببروتوكول "اطلب قبل ما تعدّل" (قسم 0).
ابدأ بعرض D53، وبعد ردي اطلب ملفات P1.
```
