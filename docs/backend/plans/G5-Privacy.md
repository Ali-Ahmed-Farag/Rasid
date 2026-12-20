# G5 — الخصوصية (Privacy) | راصد Backend

> ملف افتتاح سيشن. ارفعه مع: `G0-Foundation.md` (القواعد العامة) و`PROJECT-STRUCTURE.md` (**المحدّث بعد G4**) و`Rasid-Backend-Master-Spec.md` و`Rasid-Backend-Implementation-Reference.md` (**المحدّثة بعد G4**).
> **حالة البداية:** G0..G4 متدمجين على `main`. الفحص نص/رابط/صورة شغّال لحد `Completed`.

---

## 0) بروتوكول "اطلب قبل ما تعدّل" (إلزامي)

1. **ممنوع** تكتب أو تقترح نسخة جديدة من ملف موجود قبل ما أرفع محتواه الحالي.
2. قبل كل جزء اطلع **قائمة "ملفات محتاجها"** (المسار + السبب) واستنى. مفيش افتراض لشكل أي ملف من اسمه في `PROJECT-STRUCTURE.md` أو الـ Reference.
3. لو احتجت ملف مطلبتوش في نص الشغل: **وقّف واطلبه**.
4. الملفات الجديدة بس هي اللي تتكتب من غير ما أرفع حاجة، وتتأكد الأول إن مفيش ملف بنفس الاسم (اسألني).
5. لو الـ Reference أو الـ Spec اتعارضوا مع الكود اللي هرفعه: **الكود هو الواقع**، وبلّغني.
6. **ملفات DE (`patterns.json` و`cases.json` وسكربت الـ Python) ما تتخمّنش.** لو مش مرفوعة، وقّف واسألني.
7. ردود بملفات **كاملة drop-in**، وأوامر PowerShell (بدون `&&`، الملفات بـ `Write-RepoFile` وhere-string، وممنوع `git add .`).
8. أي قرار تصميم مش مكتوب هنا: اعرضه كسؤال واستنى ردي.

```text
ملفات محتاجها قبل الجزء <P?>:
1. <المسار> — <السبب>
هستنى ترفعهم. ما هعدّل حاجة قبل كده.
```

---

## 1) هدف المجموعة

مكوّن الـ **PII scrub** على .NET: إخفاء البيانات الشخصية من النص بقواعد من فريق الـ DE، **fail-closed**، وبنتايج مطابقة لنسخة Python (parity). يغطي `BE-T-030` فقط.

**ليه مهم:** الـ scrub **إلزامي قبل حفظ أي بلاغ** وقبل حفظ ملاحظة المراجعة (G6). المكوّن بيتبني ويتختبر هنا، وبيتوصّل بالبلاغات في G6.

**اللي مش هنا:**
- ربط الـ scrub بمسار الفحص: الـ AI بيعمل scrub بنفسه (`pii_scrub_failed` بييجي منه)، مفيش scrub للـ scan في الـ Backend حسب الـ Spec.
- `DedupKeyService` و`DomainExtractor`: **اتنقلوا لـ G7** (مكانهم الطبيعي، بيتستخدموا بس في معاملة الإكمال مع الـ Ledger وfacts الاتجاهات). و`DomainExtractor` متعلّق بترخيص مكتبة PSL (X-11).
- البلاغات نفسها (G6)، وبوابة الـ CI بتاعة الـ parity مع Python لو سكربت DE مش جاهز (قسم 6، P4).

---

## 2) قبل ما تبدأ (مش جزء من الكود)

- [ ] **حدّث `PROJECT-STRUCTURE.md` والـ Reference بعد G4.** النسخ اللي اترفعت عندي لسه فيها `Post-G3` وكل بنود الصور (`ImageInspector` و`TempFileStore` و`ImageOptions` و`JobScavenger`) ⬜. السيشن لازم ياخد الحالة الفعلية، وإلا هيفتكر إن G4 ما اتعملتش.
- [ ] **اتأكد إن `patterns.json` و`cases.json` موجودين فعلًا** في الريبو. DE رد بالمواصفات (قسم 7) والمسار المقترح `data-platform/contracts/pii/` (**مؤقت** لحد قرار TD-AI-02). لو الملفين لسه ما اترفعوش، اطلبهم منهم.
- [ ] **DE بيحدّثوا مرجع Python و`cases.json` وفق D15 وعقد الـ CLI** (حالات التداخل والتجاور وحدود الـ span والـ known gap الديفاناجاري). P3 وP4 بيستنوا تسليمهم.

---

## 3) قرارات (السيشن يعرضها عليّا ويستنى ردي)

### D12 — مكان ملفات الـ PII في الاختبارات
الاختبارات لازم تقرا `patterns.json` و`cases.json` الحقيقيين من DE. نسخهم جوه `backend/tests` معناه إنهم ممكن يتفرقوا عن الأصل.
- **الترشيح:** الاختبارات تقرا الملفات **من مكانها الأصلي** في الريبو (اكتشاف مسار الجذر بالصعود من مجلد الاختبار)، من غير نسخ. وفي الإنتاج `RASID_PII_PATTERNS_PATH` بيشاور على mount في Compose (G9).

### D13 — سلوك الـ Scrubber لو الـ patterns مش محمّلة
الـ Spec: في **Production** الـ API يرفض يبدأ لو الملف ناقص أو غير صالح (fail-fast).
- في **Development/Test:** الأرشح إن الـ API يبدأ، وأي `Scrub(...)` يرمي `ScrubFailedException` (يعني fail-closed برضه) بدل ما يوقف كل التطوير. السيشن يؤكد ده معايا.

### D14 — لو pattern محتاج ميزة ممنوعة في `NonBacktracking`
`NonBacktracking` بيرفض lookahead/lookbehind، backreferences، atomic groups، conditionals، balancing groups، possessive quantifiers. لو DE بعت pattern فيه واحدة منهم، ده **`CHG`** مش حل من عندنا (الـ Spec 12.1). السلوك المقترح: التحميل يفشل برسالة واضحة بتسمّي الـ pattern (بالاسم/الـ id مش بمحتواه)، والسيشن ما يعدّلش الـ pattern.

### D15 ✅ سياسة تداخل المطابقات (متفق عليها مع DE)
قاعدة حتمية واحدة بتتنفّذ بنفس السلوك في Python و.NET:

1. اجمع كل المطابقات من كل الـ patterns على النص **المطبّع** (لكل pattern: المطابقات غير المتداخلة من اليسار لليمين).
2. رتّبها: البداية تصاعدي، ثم الطول تنازلي، ثم ترتيب الـ pattern في الملف.
3. **ادمج أي مطابقتين بيشتركوا في حرف واحد على الأقل في span واحد، والدمج متعدّي (transitive)**: لو A بتتداخل مع B وB مع C، الثلاثة span واحد. المتجاورين من غير تشارك (النهاية = بداية اللي بعدها) بيفضلوا منفصلين.
4. الـ placeholder للـ span المدموج = placeholder **أول مطابقة في مجموعة الدمج** حسب الترتيب في (2). مفيش أولوية حسب نوع الـ placeholder.
5. حدود الـ span على الأصل: من فهرس أول حرف مطابق ← لحد فهرس آخر حرف مطابق + 1. أي تشكيل أو تطويل **جوه** الـ span بيتشال معاه، واللي **بعد** آخر حرف مطابق بيفضل.
6. **ممنوع الـ patterns تنتج مطابقات بطول صفر (zero-length)** (إضافة DE). ده بيخلّي قواعد الدمج والـ offset map محددة بالكامل.
   - **عند التحميل:** أي pattern بيطابق نص فاضي = فشل التحميل برسالة تسمّي الـ `id` بس.
   - **وقت التشغيل:** لو ظهرت مطابقة بطول صفر برغم كده = `ScrubFailedException` (fail-closed)، مش تجاهل صامت.

**أمثلة (الفهارس على النص المطبّع):**
- A=[0,10) PHONE و B=[5,15) ACCOUNT ← span [0,15) ← `[PHONE]`.
- A=[0,10) PHONE و B=[0,15) ACCOUNT (نفس البداية) ← span [0,15) ← `[ACCOUNT]` (الأطول).
- A=[0,10) PHONE (pattern رقم 2) و B=[0,10) ACCOUNT (pattern رقم 5): تعادل كامل ← `[PHONE]` (ترتيب الملف).
- سلسلة: A=[0,10) و B=[8,20) و C=[18,25) ← span [0,25) ← placeholder A.
- محتواة: A=[0,20) EMAIL و B=[5,10) PHONE ← span [0,20) ← `[EMAIL]`.
- متجاورين: A=[0,10) PHONE و B=[10,15) ACCOUNT ← `[PHONE][ACCOUNT]`.

**ليه الدمج:** "الأطول بس" كان هيسيب ذيل من المطابقة التانية ظاهر (تسريب جزئي).
**على DE:** ينفّذوها في مرجع Python ويضيفوا حالات التداخل والتجاور والسلسلة والمحتواة وتعادل الترتيب وحدود الـ span مع التشكيل والتطويل في `cases.json`.

---

## 4) الـ Diagrams (مفيش جداول جديدة)

**الـ ERD:** مفيش جداول ولا أعمدة جديدة في G5. أي migration = وقّف واسأل.

**مسار الـ scrub (قلب المجموعة):**

```mermaid
flowchart LR
    A["النص الأصلي"] --> N["التطبيع للكشف فقط<br/>digits_to_ascii + strip_diacritics + strip_tatweel<br/>(مع offset map: فهرس مطبّع → فهرس أصلي)"]
    N --> R["الكشف بالـ patterns<br/>على النص المطبّع<br/>(RegexOptions.NonBacktracking)"]
    R --> M["مطابقات (start, end) على المطبّع"]
    M --> O["تحويلها للفهارس الأصلية بالـ offset map"]
    O --> S["الاستبدال بـ placeholders ثابتة<br/>على النص الأصلي"]
    S --> OUT["Text + PatternsVersion"]
    N -. أي استثناء .-> F["ScrubFailedException<br/>fail-closed"]
    R -. أي استثناء .-> F
    O -. أي استثناء .-> F
```

**نقطة جوهرية:** الكشف على النص **المطبّع**، لكن الاستبدال على **الأصلي**. الرجوع للنص المطبّع في الناتج ممنوع لأنه بيغيّر النص الرايح للـ LLM والـ embeddings (CHG وموافقة الفريق).

---

## 5) قواعد العمل (من الـ Spec 12.1 والـ BD-84، قيم ابتدائية)

- الأنماط من `patterns.json`، **بلا حقل `flags`** (`(?i)` المضمّن فقط)، وبلا `unify_alef_forms` (توحيد الألف داخل الـ regex نفسها).
- التطبيع للكشف فقط، **بالترتيب ده بالظبط:** `digits_to_ascii` ثم `strip_diacritics` ثم `strip_tatweel` (أرقام عربية-هندية `٠-٩` وفارسية `۰-۹` ← ASCII). **توحيد الألف مش خطوة تطبيع**: بيتعمل جوه الـ regex نفسها بـ `[اأإآ]`.
- الـ **offset map إلزامي في v1**. لازم يتحمّل أطوال مختلفة بعد التطبيع (حذف أحرف)، والـ surrogate pairs (UTF-16).
- placeholders ثابتة، واحد لكل pattern، من غير ترقيم ولا mapping بيتحفظ: `[EMAIL]` `[PHONE]` `[ID]` `[ACCOUNT]` `[CARD]` `[ADDRESS]` `[TOKEN]` `[SECRET]`. **كل أرقام التليفون بتتخفي في v1** (نصّاب أو ضحية).
- الـ regex في المجموعة المشتركة بين Python `re` و.NET `NonBacktracking`: ممنوع `\d` و`\s` و`\w` (استخدم نطاقات صريحة زي `[0-9٠-٩۰-۹]`)، وممنوع `\p{...}` و`\Z` و`$`/`\b` على نص متعدد الأسطر، والـ named groups بصيغة Python، وأي flags غير `(?i)` المضمّن. السيشن يتحقق من `RegexOptions.CultureInvariant` (عشان `(?i)` ما يتأثرش بثقافة الجهاز) بالـ parity.
- **fail-closed:** أي استثناء، أو patterns مش محمّلة، = `ScrubFailedException` (يتحوّل لـ `422 pii_scrub_failed` في الـ API لما G6 يستخدمه). **ولا يرجّع نص جزئي أبدًا.**
- `Regex` بـ `RegexOptions.NonBacktracking` (ضد ReDoS)، وملف الـ patterns بيتحمّل ويتبني **مرة واحدة** عند البدء (singleton)، مش في كل طلب.
- **ممنوع أي pattern يطابق نص فاضي (zero-length)** (D15، بند 6): فشل تحميل عند البدء، و`ScrubFailedException` لو ظهرت وقت التشغيل.
- `patternsVersion` بيتسجّل في اللوج (حقل مسموح في الـ allowlist) ويرجع مع كل نتيجة.
- **اللوج:** ممنوع تسجيل النص الداخل أو الخارج أو أي match أو نص pattern. بس `patternsVersion` و`errorCode`.
- حدود المدخلات اللي هتتستخدم في G6: بلاغ حتى 4000 حرف، ملاحظة مراجعة حتى 500. المكوّن لازم يكمّل في وقت معقول عليهم.
- في Production: `Pii:PatternsPath` ناقص أو غير صالح ← الـ API يرفض يبدأ (`WebApplicationExtensions`).
- **الأمان:** ده تخفيف مش ضمان. الـ UX بيكتب الحد المتبقي.

---

## 6) الأجزاء (كل جزء برانش + PR)

> قبل كل جزء: السيشن يطلب الملفات (قسم 0) ويستنى. والقرارات D12..D14 تتعرض قبل الجزء اللي بيحتاجها (D15 متفق عليه).

### P1 — العقود والتطبيع مع الـ offset map
**برانش:** `feat/backend-g5-p1-normalizer`
- Application: `PiiOptions`، `IScrubber` (`Scrub(text)` ← `ScrubResult { Text, PatternsVersion }`)، `IPiiPatternsProvider`.
- Infrastructure: `TextNormalizer` + بنية الـ offset map.
- **اختبارات (Unit):** كل خطوة تطبيع لوحدها (عربي-هندي وفارسي وتشكيل وتطويل)، الـ offset map صح لكل موضع (فهرس مطبّع ← أصلي)، نص فاضي، نص من غير تغيير، surrogate pairs وإيموجي، نص عربي مختلط بلاتيني وأرقام، وخاصية: التحويل لا يخرج عن حدود النص الأصلي.
- **القبول:** الـ offset map مغطى بحالات الحافة، والـ Architecture tests لسه خضرا.

### P2 — تحميل الـ patterns
**برانش:** `feat/backend-g5-p2-patterns-provider`
- `PiiPatternsProvider`: قراءة `patterns.json` (`version` و`normalization` و`patterns[{id, regex, replacement}]`)، والتحقق من إن `normalization` = الخطوات التلاتة بنفس الترتيب بالظبط، وإن كل pattern فيه `id` و`regex` و`replacement` من القايمة المسموحة وبلا `flags`، بناء الـ `Regex`es بـ `NonBacktracking`، وكشف `patternsVersion`. المسار قابل للتغيير من `PiiOptions` (المسار الافتراضي مؤقت).
- الـ fail-fast في Production (`WebApplicationExtensions`) والسلوك في Development حسب D13، و`PiiOptions` في الإعدادات.
- **اختبارات:** ملف صالح (من DE)، ملف ناقص، pattern بيطابق نص فاضي (zero-length) يفشل التحميل، JSON تالف، schema غلط، pattern بميزة ممنوعة (D14) يفشل برسالة تسمّي الـ pattern بس، Production = الـ API ما يبدأش، Development = يبدأ وأول `Scrub` يرمي، وإن اللوج فيه `patternsVersion` ومفيهوش محتوى أي pattern.
- **القبول:** مفيش `Regex` بيتبني من غير `NonBacktracking`.

### P3 — الـ Scrubber
**برانش:** `feat/backend-g5-p3-scrubber`
- `Scrubber`: التطبيع ← الكشف ← تحويل المطابقات للأصل ← الاستبدال، والـ fail-closed.
- **اختبارات:** حالات `cases.json` (فيها تغطية DE: أرقام عربية وفارسية، إيموجي ومسافات غريبة، تشكيل وتطويل جوه الأرقام، حالات false-negative معروفة)، تداخل وتجاور المطابقات (حسب D15)، المطابقة في أول/آخر النص، مطابقات متعددة، مطابقة عبر حدود حذف التشكيل، placeholders صح، النص الأصلي بيفضل زي ما هو برّه المطابقات (ما يتطبّعش)، أي استثناء داخلي أو مطابقة بطول صفر وقت التشغيل = `ScrubFailedException` بدون نص جزئي، **اختبار ReDoS** (مدخلات خبيثة بتخلص في ثواني قليلة)، ومدخل 4000 حرف يخلص في زمن معقول.
- **القبول:** مفيش مسار بيرجّع نص من غير ما يكمّل الـ scrub كله.

### P4 — الـ parity
**برانش:** `feat/backend-g5-p4-parity`
- `PiiParityTests` في `Rasid.Contract.Tests`: كل حالة في `cases.json` على .NET، والمقارنة بالناتج المتوقع.
- بوابة الـ CI "PII parity (.NET vs Python)": تشغيل مرجع Python على نفس `cases.json` ومقارنة النتايج **حرفيًا**. عقد الـ CLI متفق عليه (قسم 7): `pii-cases --json`، Python 3.11+ بدون حزم. **السيشن يطلب سكربت DE ويسألني عن مكانه قبل ما يضيف أي حاجة للـ workflow.** لو مش جاهز: يتسجّل كـ "معلّق" في الـ Reference وP4 يقفل بالجزء بتاع .NET بس.
- **اختبارات:** كل الحالات، وأي فرق بين .NET وPython = فشل CI برسالة تعرض رقم الحالة (من غير النص الحساس لو الحالات فيها بيانات حقيقية).
- **القبول:** أي pattern يحتاج ميزة ممنوعة بيطلع كـ `CHG` مش بيتحايل عليه.

### P5 — التسجيل والإقفال
**برانش:** `feat/backend-g5-p5-wiring`
- تسجيل `IScrubber` و`IPiiPatternsProvider` في الـ DI (singleton)، و`Pii` في `appsettings` (بدون أسرار)، و`appsettings.Development.json` لو لزم.
- اختبار معمارة: كل `Regex` في `Rasid.Infrastructure/Pii` بيتبني بـ `NonBacktracking`، ولا حاجة في `Application` بتعتمد على `System.Text.RegularExpressions` للـ PII.
- اختبار لوج: scrub لنص فيه بيانات شخصية = الـ sink ما فيهوش النص ولا الناتج.
- **القبول:** الـ CI أخضر والمكوّن جاهز لـ G6.

---

## 7) رد فريق DE وحالة كل نقطة

| # | النقطة | الاتفاق | الحالة |
|---|---|---|---|
| 1 | الملفات والـ schema | `data-platform/contracts/pii/patterns.json` و`cases.json` (مسار **مؤقت** لحد TD-AI-02). `patterns.json` = `{ version, normalization[], patterns[{ id, regex, replacement }] }`، بلا `flags` (إلا `(?i)` المضمّن). `normalization` = `digits_to_ascii` ثم `strip_diacritics` ثم `strip_tatweel` | ✅ |
| 2 | `cases.json` | كل حالة `{ id, input, expected, patternIds }`، والمقارنة **حرفية** بين Python و.NET | ✅ |
| 3 | تداخل المطابقات | D15 متفق عليه (قسم 3): دمج متعدّي، placeholder أول مطابقة، حدود الـ span، **وممنوع zero-length** | ✅ |
| 4 | مرجع Python | `pii-cases --json [--patterns PATH] [--cases PATH]` (انظر العقد تحت) | ✅ |
| 5 | بيانات الحالات | قيم آمنة/محجوزة بس، مفيش PII حقيقية. تغطية: أرقام عربية-هندية وفارسية، إيموجي ومسافات غريبة، أرقام نصّاب وضحية، false-negative معروفة، تشكيل وتطويل جوه الأرقام. **كل التليفونات بتتخفي في v1**. ممنوع PII أو ناتج الـ scrub في الـ logs | ✅ |
| 6 | توافق `NonBacktracking` | نفس النتايج في Python `re` و.NET `NonBacktracking`. الميزات الممنوعة، وممنوع `\d \s \w`، واختبارات ReDoS إلزامية. التوافق **بيتأكد بالـ parity** | ✅ |
| 7 | نطاق `digits_to_ascii` | v1 = ASCII (0-9) وعربية-هندية (٠-٩) وفارسية (۰-۹) **فقط**. الديفاناجارية (०-९) خارج v1 كـ **known gap** بحالة false-negative في `cases.json`. وصف التغطية "Arabic-Indic and Persian digits" | ✅ |

**عقد الـ CLI المتفق عليه:**
- Python 3.11+ بدون أي حزم خارجية. بدون شبكة ولا مفاتيح، وحتمي.
- `pii-cases --json [--patterns PATH] [--cases PATH]`، والافتراضي المسارين المتفق عليهم.
- stdout: JSON بس. stderr: تشخيص بدون أي نص input أو output (ids الحالات بس).
- الناتج: `{ "patternsVersion": "...", "total": N, "passed": N, "failed": N, "results": [ { "id": "CASE_001", "actual": "...", "pass": true } ] }` بترتيب `cases.json`.
- أكواد الخروج: `0` كل الحالات عدّت، `1` فيه حالة فاشلة (والـ JSON بيتطبع كامل)، `2` خطأ استخدام أو ملف مش موجود أو JSON تالف أو schema غلط (stdout فاضي).
- بوابة الـ parity بتقارن `actual` حرفيًا بين Python و.NET وبالـ `expected`.

**ملكية الشغل:** DE عنده الـ patterns والـ cases ومرجع Python والتسليم. Backend 1 عنده الـ Scrubber على .NET. Backend 2 عنده بوابة الـ parity في الـ CI.

**الحالة الرسمية:** القيم `C-DE-01..07` تفضل `B1_PROPOSED_PENDING_TEAM_REVIEW` لحد المراجعة والاعتماد. الـ Spec والـ Reference بيتحدّثوا بعد ما DE يسلّموا الـ cases ومرجع Python بالاتفاق ده.

---

## 8) معيار إقفال G5

- [ ] P1..P5 متدمجين والـ CI أخضر.
- [ ] `Scrub(text)` شغّال، fail-closed، بنتايج مطابقة لـ `cases.json`، وكل `Regex` بـ `NonBacktracking`.
- [ ] الـ parity مع Python شغّال في الـ CI (أو متسجّل "معلّق" بسبب واضح ومالك).
- [ ] D12..D15 متسجّلين في الـ Reference (D15 باتفاق DE مكتوب)، وحالة `C-DE-01..07` اتحدّثت. المربعات اتحدّثت (قسم 7 `IScrubber`/`IPiiPatternsProvider`، 12.1، 14 الـ PII)، و`PROJECT-STRUCTURE.md` اتحدّث بالملفات الجديدة.
- [ ] `DedupKeyService` و`DomainExtractor` اتنقلوا رسميًا لخطة G7 في الـ Reference.

---

## 9) نص الافتتاح

```text
أنا مكمل شغل مشروع راصد (Backend). المجموعة: G5 — الخصوصية (PII scrub).
الريبو: Ali-Ahmed-Farag/Rasid، الشغل في backend/، على Windows PowerShell و.NET 8، المسار D:\projects-frelance\Rasid.
الفريق: أنا (mohamedeltramsy71-dev) وأحمد (ahmedtawkl).

الملفات المرفقة: G5-Privacy.md وG0-Foundation.md وPROJECT-STRUCTURE.md والـ Master Spec والـ Implementation Reference (المحدّثتين بعد G4).

الحالة: G0..G4 متدمجين على main والـ CI أخضر. احنا هنبدأ الجزء: <P?>.
ملاحظات: الـ scrub بيتربط بالبلاغات في G6 مش هنا، وDedupKeyService وDomainExtractor اتنقلوا لـ G7.

التزم ببروتوكول "اطلب قبل ما تعدّل" (قسم 0): ما تكتبش ولا تقترح تعديل على أي ملف موجود قبل ما أرفعه، وملفات DE (patterns.json وcases.json وسكربت Python) ما تتخمّنش.
أي قرار مش مكتوب في الملف (D12..D14 وغيرها) اعرضه عليّا كسؤال واستنى ردي.
ابدأ بعرض D12 وD13 وD14 عليّا (D15 اتفقنا عليه مع DE، قسم 3)، وبعدها اطلب ملفات P1.
```
