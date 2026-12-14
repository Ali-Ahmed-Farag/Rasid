# G4 — الصور (Vision) | راصد Backend

> ملف افتتاح سيشن. ارفعه مع: `G0-Foundation.md` (القواعد العامة) و`PROJECT-STRUCTURE.md` (الهيكل الفعلي بعد G3) و`Rasid-Backend-Master-Spec.md` و`Rasid-Backend-Implementation-Reference.md` (المحدّثة).
> **حالة البداية:** G0..G3 متدمجين على `main`. الفحص نص/رابط شغّال من الـ API لحد `Completed` على الـ stub.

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

فحص الصور من الأول للآخر: رفع الصورة والتحقق منها **قبل** إنشاء أي فحص، حفظها مؤقتًا، تمريرها لـ `rasid-ai`، تخزين نتيجة الـ OCR داخليًا، ومسح الملف في كل الحالات. يغطي `BE-T-021` و`BE-T-022`.

**اللي مش هنا:** rate limiting للصور (5/دقيقة، G9)، volume الـ `api-tmp` في Compose (G9)، استخدام `OcrText` في البلاغات (G6)، الـ scrub (G5).

---

## 2) قبل ما تبدأ

- [ ] راجع علامات العناوين في الـ Reference (فيه عناوين ⬜ وتحتها بنود 🟩 من G2/G3، زي `IScanProcessor` و`IAiGateway`) وصحّحها لو عايز تعدّ المتبقي بـ `Ctrl+F`.
- [ ] في `PROJECT-STRUCTURE.md` جدول الإنجازات مرتّب G3 قبل G2: ترتيب شكلي، صلّحه وانت بتحدّثه.

---

## 3) قرارات (السيشن يعرضها عليّا ويستنى ردي)

### D8 — قراءة header الصورة
الـ Spec (BD-41): magic bytes + قراءة الـ header فقط من غير decode كامل في .NET (الـ decode في `rasid-ai`).

| الخيار | الوصف | ملاحظة |
|---|---|---|
| أ) مكتبة (`SixLabors.ImageSharp` `Identify`) | جاهزة وبتغطي الصيغ | **ترخيصها لازم يتراجع (X-11)** قبل ما نعتمدها |
| **ب) parser بسيط بإيدينا** للـ header بس (PNG `IHDR`، JPEG `SOFn`، WebP `VP8/VP8L/VP8X`) | بدون اعتماد خارجي وبدون مشكلة ترخيص | **الترشيح.** بيحل X-11 للصور، ويلزمه اختبارات كويسة على حالات الحافة |
| ج) مكتبة تانية | | تتراجع تراخيصها زي (أ) |

الكشف عن animated: PNG فيه chunk `acTL` (APNG)، وWebP `VP8X` بعلم animation. صيغة GIF أصلًا مرفوضة (مش من الأنواع المسموحة).

### D9 — تعارض الـ Content-Type مع الـ magic bytes
الـ Spec بيقول يُتحقق من **الامتداد والـ ContentType والـ Magic Bytes**. لو الـ `Content-Type` المرسل مختلف عن اللي بيقوله الـ magic bytes؟
- **الترشيح:** `415 unsupported_media_type`. الـ magic bytes هو الحكم على النوع، وأي تعارض يُرفض.

### D10 — ترتيب الحفظ والتسجيل
عشان ما يفضلش ملف يتيم ولا Scan من غير ملف: **الترتيب المقترح:** تحقق ← حفظ الملف المؤقت ← معاملة (`Scans` + `ScanJobs`) ← `202`. ولو المعاملة فشلت يتمسح الملف فورًا (في `catch`)، والـ scavenger شبكة أمان للباقي. السيشن يعرض ده ويؤكد عليّا.

### D11 — تمديد الـ stub
الـ `Rasid.AiStub` محتاج `/v1/analyze/image`. اسم الملف مبيتبعتش للـ AI (GUID)، فالسيشن يقترح إزاي الـ stub يختار الرد (مثلًا من حجم الملف أو أول بايتات) وأوافق.

---

## 4) الـ Diagrams (مفيش جداول جديدة في G4)

**الـ ERD:** بدون تغيير. الأعمدة اللي بيستخدمها G4 موجودة أصلًا حسب الـ Reference: `Scans.TempFileRef` و`ScanJobs.TempFileRef` و`ScanResults.OcrText`، و`Scans.InputType = Image`. السيشن يتأكد منها في ملفات الـ Configurations وملف الـ migration قبل ما يفترض إنها موجودة، وأي migration جديدة = وقّف واسأل.

**دورة حياة الملف المؤقت:**

```mermaid
stateDiagram-v2
    direction LR
    [*] --> Saved: بعد التحقق (اسم GUID في TempDir)
    Saved --> Deleted: Completed
    Saved --> Deleted: Failed
    Saved --> Deleted: Cancelled
    Saved --> Deleted: DELETE /scans/{id}
    Saved --> Deleted: فشل معاملة الإنشاء
    Saved --> Deleted: Scavenger (بدون Job صالح أو أقدم من 15 دقيقة)
    Deleted --> [*]
```

**مسار رفع الصورة:**

```mermaid
sequenceDiagram
    participant C as Client
    participant A as ScansController
    participant I as ImageInspector
    participant T as TempFileStore
    participant S as ScanService
    participant D as DB
    C->>A: POST /api/scans/image (multipart، حقل file)
    A->>I: Inspect (magic bytes + header فقط)
    I-->>A: 413 / 415 / 422 (قبل أي كتابة)
    A->>T: Save (اسم GUID)
    A->>S: CreateImageAsync
    S->>D: معاملة: Scans + ScanJobs (DeadlineAt = +85s)
    D-->>S: ok (أو فشل: يتمسح الملف)
    S-->>C: 202 { id, status: Pending, inputType: Image }
```

---

## 5) قواعد العمل (من الـ Spec، قيم ابتدائية)

**الصورة والتحقق (الرفض قبل إنشاء أي Scan)**
- JPEG/PNG/WebP فقط، حد 10 MiB (`413 file_too_large`)، نوع/magic bytes غلط (`415 unsupported_media_type`)، أقصى ضلع 4096، أقصى 16 مليون بكسل، ملف تالف أو animated (`422 image_unsupported`).
- حقل `file` واحد في `multipart/form-data`. حد جسم الطلب 11 MiB للمسار ده، و64 KiB لباقي المسارات (السيشن يتأكد الأول إذا كان حد الـ 64 KiB متنفّذ في G0..G3).
- القراءة بـ streaming، من غير تحميل الملف كله في الذاكرة.

**الملفات المؤقتة**
- اسم GUID عشوائي في `RASID_TEMP_DIR` (يتنشئ لو مش موجود عند البدء). لا اسم الملف الأصلي، ولا مسارات من المستخدم.
- الملف بيتمسح عند: `Completed` أو `Failed` أو `Cancelled` أو حذف الفحص أو فشل إنشاؤه. ما بيتخزنش في الـ DB أبدًا.

**الفحص**
- `DeadlineAt = CreatedAt + 85s`، ومهلة HTTP للـ AI = `min(80s, المتبقي − 2s)`. ميزانية الـ AI الداخلية ≤ 70s.
- retry مرة واحدة بس على `503` و`429` وخطأ اتصال، وبشرط المتبقي ≥ **30s**. بدون retry على `ai_timeout` و`image_unsupported` و`pii_scrub_failed`.
- الـ Worker: تزامن الصور = **1** (نص/رابط حتى 2).
- الـ AI بيتبعتله الملف بـ streaming كـ `multipart/form-data` حقل `file`. هيدرات `X-Service-Key` و`X-Request-Id`، وممنوع أي `scanId` أو `userId`.

**رد الـ AI للصورة**
- `ocrText` مسموح على `/image` بس (على `/text` و`/link` غير مقبول)، مقصوص عند 20,000 حرف، **داخلي**: بيتخزن في `ScanResults.OcrText` وما بيتعرضش للعميل ولا بيتسجل في أي log.
- OCR أقل من 5 حروف: الـ AI بيرجّع `200` بـ `Unsure` و`category=null` و`confidence=0` و`ocrText=""` وكل الوكلاء `Skipped`. الـ validator بيقبله والفحص `Completed` (مش خطأ).
- الـ `summary` و`reasons` بنفس تسامح CHG-10 زي النص.

**الـ Scavenger (كل 5 دقايق)**
- يمسح ملفات `TempDir` اللي مالهاش Job صالح أو أقدم من 15 دقيقة.
- يحذف الـ Jobs المنتهية (`Completed`/`Failed`/`Cancelled`) بعد 24 ساعة (`IScanJobClaimer.PurgeFinishedAsync`: السيشن يشوف لو موجودة من G3).

**اللوج:** `ocrText` واسم الملف ومحتواه ممنوعين في أي log. حقول مسموحة بس.

**للواجهات (ملاحظة):** polling الصور كل 3 ثواني لحد 90 ثانية، بعد 10 ثواني رسالة طمأنة وزر إلغاء.

---

## 6) الأجزاء (كل جزء برانش + PR)

> قبل كل جزء: السيشن يطلب الملفات (قسم 0) ويستنى. والقرارات D8..D11 تتعرض قبل الجزء اللي بيحتاجها.

### P1 — فحص الصورة والملفات المؤقتة
**برانش:** `feat/backend-g4-p1-image-inspection`
- Application: `ImageOptions`، `IImageInspector`، `ITempFileStore`.
- Infrastructure: `ImageInspector` (حسب D8)، `TempFileStore` (`SaveAsync` / `OpenRead` / `DeleteAsync` / `ListOrphansAsync`).
- **اختبارات (Unit):** كل صيغة بملف صالح صغير (يتولّد من bytes في الاختبار)، magic bytes غلط، ضلع 4096 مقبول و4097 مرفوض، 16 مليون بكسل مقبول وفوقها مرفوض (header مصنوع، من غير ملف ضخم)، animated (APNG وWebP) مرفوض، ملف مقطوع/تالف، تعارض الـ Content-Type (D9). `TempFileStore`: أسماء GUID، مفيش path traversal، delete لملف مش موجود لا يرمي، `ListOrphansAsync`.
- **القبول:** كل حدود الـ Spec مغطاة، ولا ملف بيتفك (decode) في .NET.

### P2 — إرسال الصورة للـ AI والتحقق من الرد
**برانش:** `feat/backend-g4-p2-ai-image`
- `IAiGateway.AnalyzeImageAsync(stream, contentType, requestId, timeout)` + تنفيذه (multipart streaming).
- `AiResultValidator`: قواعد `ocrText` (مسموح على الصورة فقط، ≤ 20,000)، وحالة الـ OCR الفاضي.
- **اختبارات (WireMock):** الـ multipart فيه حقل `file` بس والهيدرات صح ومفيش `scanId`/`userId`، خريطة الأخطاء نفسها زي النص (`ai_timeout`, `ai_unavailable`, `pii_scrub_failed`, `image_unsupported`)، رد OCR الفاضي مقبول، `ocrText` على `/text` مرفوض.
- **القبول:** نفس مستوى تغطية خريطة الأخطاء بتاعة G3.

### P3 — إنشاء فحص الصورة وتنظيف الملف
**برانش:** `feat/backend-g4-p3-create-image-scan`
- `IScanService.CreateImageAsync(file)` (الترتيب حسب D10، `DeadlineAt = +85s`).
- مسح الملف في: الإلغاء، الحذف، `FailAsync`، `CompleteAsync`، وفشل معاملة الإنشاء.
- **اختبارات (Integration):** الرفض (413/415/422) **ما يسيبش** صف `Scans` ولا ملف، فشل المعاملة بعد الحفظ يمسح الملف، cancel وdelete وfail وcomplete بيمسحوا الملف، `Scans.TempFileRef` و`ScanJobs.TempFileRef` بيتصفّروا.
- **القبول:** مفيش ملف يتيم في أي مسار من المسارات دي.

### P4 — الـ Processor والـ Worker للصور
**برانش:** `feat/backend-g4-p4-image-processing`
- فرع الصورة في `ScanProcessor` (قراءة الملف stream، المهلة 80s، retry ≥ 30s)، وتخزين `OcrText` داخليًا، وتزامن الصور = 1 في `ScanWorker`.
- **اختبارات:** مسار كامل صورة (POST ← Worker ← `Completed`) على WireMock، `OcrText` متخزن وما بيرجعش في `GET`، OCR فاضي = `Completed` بـ `Unsure`، retry (≥30s = مرة، أقل = بدون)، `DeadlineTests` للصور (85s)، صورتين في نفس الوقت = واحدة بس بتتنفذ.
- **القبول:** الصور بتعدّي نفس سيناريوهات الفشل اللي النص بيعدّيها.

### P5 — الـ endpoint
**برانش:** `feat/backend-g4-p5-image-endpoint`
- `POST /api/scans/image` في `ScansController` (حقل `file`، حد 11 MiB للمسار ده)، Swagger بأمثلة، `Cache-Control: no-store`.
- **اختبارات:** `ImageUploadTests` (11 MiB = 413، نوع غلط = 415، أبعاد/animated/تالف = 422، **ولا صف Scan** في الحالات دي)، بدون `file` أو أكتر من ملف = `400 validation_error`، بدون توكن = `401`، `202` بالشكل الصح، توسعة مصفوفة الصلاحيات، الـ logs ما فيهاش محتوى أو اسم ملف، الرسائل بلغة `Accept-Language`.
- **القبول:** Swagger فيه الـ endpoint والـ CI أخضر.

### P6 — الـ Scavenger وإقفال المجموعة
**برانش:** `feat/backend-g4-p6-scavenger`
- `JobScavenger` (كل 5 دقايق، تحت `Workers:Enabled`)، و`PurgeFinishedAsync`، وتمديد `Rasid.AiStub` و`smoke.ps1` للصور (D11).
- **اختبارات:** ملف يتيم أقدم من 15 دقيقة يتمسح، ملف Job صالح بيفضل، Jobs منتهية أقدم من 24 ساعة بتتحذف والأحدث لأ، خطأ في ملف واحد ما يوقفش الباقي.
- **القبول:** الفرونت يقدر يرفع صورة على الـ stub ويشوف النتيجة.

---

## 7) معيار إقفال G4

- [ ] P1..P6 متدمجين والـ CI أخضر.
- [ ] مسار الصورة كامل: رفع ← `202` ← polling ← `Completed`/`Failed` ← الملف اتمسح.
- [ ] لا ملف يتيم في أي مسار (اختبارات).
- [ ] المربعات في الـ Reference اتحدّثت (قسم 7، 12، 10، `JobScavenger`، `ImageInspector`) و`PROJECT-STRUCTURE.md` اتحدّث، وقرار D8 اتسجل (ولو اخترنا (ب) نحدّث X-11 في الصور).
- [ ] ملاحظة للفرونت: `multipart` بحقل `file`، حد 10 MiB، الصيغ المسموحة، أكواد `413/415/422`، polling 3 ثواني لحد 90.

---

## 8) نص الافتتاح

```text
أنا مكمل شغل مشروع راصد (Backend). المجموعة: G4 — الصور (Vision).
الريبو: Ali-Ahmed-Farag/Rasid، الشغل في backend/، على Windows PowerShell و.NET 8، المسار D:\projects-frelance\Rasid.
الفريق: أنا (mohamedeltramsy71-dev) وأحمد (ahmedtawkl).

الملفات المرفقة: G4-Vision.md وG0-Foundation.md وPROJECT-STRUCTURE.md والـ Master Spec والـ Implementation Reference (المحدّثة).

الحالة: G0..G3 متدمجين على main والـ CI أخضر. احنا هنبدأ الجزء: <P?>.
ملاحظات: الـ Ledger مؤجل لـ G7، الـ Workers بتتحكم فيها Workers:Enabled، وCHG-10 متسامح في الـ validator.

التزم ببروتوكول "اطلب قبل ما تعدّل" (قسم 0): ما تكتبش ولا تقترح تعديل على أي ملف موجود قبل ما أرفعه.
أي قرار مش مكتوب في الملف (D8..D11 وغيرها) اعرضه عليّا كسؤال واستنى ردي.
ابدأ بعرض D8 وD9 وD10 عليّا، وبعدها اطلب ملفات P1.
```
