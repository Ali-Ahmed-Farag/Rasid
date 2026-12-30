# راصد | حالة المشروع

> آخر تحديث: 2026-12-27 · مبني على اللي موجود في `main`، مش على المخطط.

## 1) ملخص

| التراك | التوثيق | التنفيذ | الحالة |
|---|:---:|:---:|---|
| Backend | 🟩 | 🟨 | G0–G8 خلصوا |
| Data Science | 🟩 | 🟨 | Runtime offline بـ Docker للتكامل؛ التحليل الحقيقي لسه |
| Data Engineering | 🟩 | 🟨 | PII وSource Registry وAcceptance Gate (محلي ومؤقت) |
| UX/UI | 🟩 | 🟨 | F-05 وF-10 بالإنجليزي (فاتح وغامق) |
| React | 🟩 | ⬜ | لسه مفيش كود |
| Flutter | 🟩 | ⬜ | لسه مفيش كود |
| التشغيل | 🟩 | 🟨 | CI للـ Backend والـ DE والـ DS، و`Dockerfile` للـ API؛ مفيش Docker Compose |

🟩 خلص · 🟨 جزئي · ⬜ لسه

## 2) Backend

**اللي اتعمل**

- `api/auth`: ‏register · login · refresh · logout · me
- `api/scans`: فحص نص/رابط، فحص صورة، عرض، سجل، حذف، إلغاء
- المعالجة في الخلفية (Worker وJobs) والربط بعقد `rasid-ai` مع AI stub للاختبارات
- إخفاء البيانات الشخصية (PII) بنفس قواعد الـ DE
- دعم العربي والإنجليزي في الـ API
- G6 P1–P7: البلاغات (إنشاء و«بلاغاتي»)، مراجعة الإدارة (`api/admin/reports`)، والمسارات الداخلية (`internal/reports`) بمفتاح خدمة، وحذف حساب المستخدم وبياناته (`DELETE api/users/me/data`)
- G7: الاتجاهات (fact مجهول لكل فحص مكتمل، `GET api/admin/stats/trends`، سكربتات `db/init`)، و`backend/Dockerfile` وjob ليه في الـ CI، و[`backend/README.md`](../backend/README.md)
- `backend/tools/smoke.ps1 -Reports` سكربت بيغطي دورة البلاغات كاملة: التسجيل، الفحص، إنشاء البلاغ، المراجعة، `accepted`، و`outcome` بنوعيه `Ingested` و`Discarded`.
- G8: المستخدمين وتغيير الدور، سجل التدقيق، تقرير جودة الموديل، التنبيهات، الأجهزة، وإرسال الـ push (الإرسال الحقيقي ما اتجربش: X-04)، و`smoke.ps1 -Admin`

**الناقص**

- التشغيل والنشر (G9)

## 3) Data Science

**اتسلم على `main`:**

- Baseline عقد OpenAPI v1.0.0 مع الـ Backend (DS-T-001 ‏Complete، ‏PR #138).
- Offline Docker HTTP runtime للتكامل والاختبار (PR #132): ‏`health` و`analyze/text` و`analyze/link` و`analyze/image`، وOCR محلي عربي وإنجليزي، ووضع تجريبي للغتين.
- Draft لـ Model Quality Report JSON Schema (DS-T-017، ‏PR #127).
- تهيئة الـ PII المشتركة من DE مع التحقق من `patternsVersion=1.1.0`، وrequest-level observability في أوضاع الـ offline (PR #139).
- تسجيل اتفاق OQ-33 لمراقبة Backend v1 (PR #140). التحقق من المراقبة في الإنتاج وdependency logging متأجلين لـ DS-T-019.
- الأربع agents والـ orchestrator وRetriever وVerdict Writer: تنفيذ offline جزئي ومختبر.

**حدود المنفذ:** الـ runtime ‏offline ومش جاهز للإنتاج ولا بيعمل تحليل حقيقي (بيرجع `Unsure`). تكامل الـ PII هنا مش اكتمال H-01 ولا DS-T-004، ومفيش تفعيل لمزود خارجي. DS-T-003 لسه In progress لحد ما DS-T-002 يكتمل أو يصدر استثناء مكتوب معتمد.

**العقد:** النشط v1.0.0 بلغة واحدة. عقد اللغتين v1.1.0 ‏draft مش العقد الأساسي لسه، والـ Backend معتمده للتكامل (وضع `offline-bilingual-draft`)، وترقيته بعد القياسات.

**الناقص:**

- [ ] تكامل C# الفعلي end-to-end (DS-T-019)؛ الـ `AiGateway` والـ validator اتجربوا على الـ runtime، والتطبيق الكامل لسه
- [ ] Runtime ومراقبة الإنتاج
- [ ] ربط مزود LLM (X-01) ومزودي Threat Feeds وFact Check (X-02)
- [ ] تكامل مصادر المعرفة والـ Embeddings
- [ ] اعتماد H-01 واستكمال تكامل الخصوصية
- [ ] اعتماد H-07، والتحقق الدلالي من تقرير الجودة، والتقييم الحقيقي (DS-T-015..018)
- [ ] تفعيل عقد اللغتين كعقد أساسي
- [ ] مراجعة الأمان والتسليم وحلقة مشاكل الداتا (DS-T-021، 022، 024)

سجل المهام التفصيلي: `data-science/IMPLEMENTATION_PROGRESS.md`.

## 4) Data Engineering

**منفذ:**

- عقد الـ PII: `patternsVersion=1.1.0`، ‏13 pattern و56 case، وتنفيذ Python المرجعي والـ CLI (`pii-cases --json`) والـ HANDOFF (DE-T-050، ‏PR #96). الـ Backend parity ‏56/56، واختبارات الـ PII ‏179/179.
- CI خاص بالـ DE (`de-ci.yml`، ‏DE-T-072).
- Source Registry وFail-Closed Acceptance Gate (DE-T-020، ‏PR #133): ‏13 حقل من Design §5، ‏schema version ‏1.0.0، ‏51 اختبار جديد، و280 اختبار ناجحين على Python 3.9.6 و3.11.18.

**حدود المنفذ:** الـ Registry شريحة محلية ومؤقتة، مش اعتماد لمسار مشترك. مفيش مصدر حقيقي اتقبل أو اتعمد ترخيصه، و`ACCEPTED` معناها إن شكل الأدلة المقدمة مكتمل بس. ده كله مش اكتمال H-01 للإنتاج.

**لسه:** التحقق من المصادر والتراخيص (DE-T-021)، `rasid-pipelines`، الـ Dockerfiles وخدمات PostgreSQL/Qdrant (DE-T-071)، الـ datasets والـ test sets، استيعاب البلاغات، وحساب الاتجاهات. TD-AI-02 مفتوح، وقيم B1 مستنية اعتماد X-12.

## 5) الواجهات

- اتقرر إن التطبيق **عربي وإنجليزي**. النسخة العربي RTL لسه ما اتصممتش.
- باقي شاشات F، وشاشات الموقع والإدارة، ما اتراجعتش أو لسه ما اتعملتش.

## 6) اختلافات التنفيذ عن المخطط

| المخطط | الموجود فعلًا |
|---|---|
| `data-platform/` | `data-engineering/` |
| `web/` | `frontend/` |
| `mobile/` | `flutter/` |
| `data-platform/contracts/pii` | `data-engineering/contracts/pii` (الهيكل النهائي لسه مفتوح: TD-AI-02) |
| واجهة بالعامية المصرية | عربي وإنجليزي |
