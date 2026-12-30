# Rasid | راصد — مواصفة الـ Backend الشاملة (Backend Master Spec) v1.2.6

| الحقل | القيمة |
|---|---|
| المسار | Backend كامل: Backend 1 (النواة) + Backend 2 (البوابة والمهام والتشغيل) |
| صاحب القرار | **Backend 1 (Backend Lead)** — يحسم كل القرارات الخاصة بالـ Backend والعقود المشتركة معه |
| التاريخ | 2026-11-04 (v1.0) · 2026-11-05 (v1.1 وv1.1.1: ردود DS/DE) · **2026-11-06 (v1.2: مراجعة نهائية وتنظيف)** · 2026-12-18 (v1.2.2: قرارات PII المتفق عليها مع DE) · 2026-12-25 (v1.2.3: BD-94 وX-13 وتوضيحات G6) · 2026-12-26 (v1.2.4: BD-95 وتوضيحات G7) · 2026-12-27 (v1.2.5: اعتماد X-13) · 2026-12-30 (v1.2.6: CHG-11) |
| المصادر | `Rasid-Architecture-v1.0-Final.md` + `Rasid-Team-Decisions-Register.md` + ملفات الـ Data Science الثلاثة + ملفات الـ Data Engineer (project/design) + ردود DS/DE على الـ Backend (2026-11-05 و2026-11-06) |
| الملف المكمّل | `Rasid-Backend-Requests-to-DE-and-DS.md` (اللي لازم الـ DE والـ DS يعدّلوه عندهم عشان يتوافق مع الـ Backend) |

## 0. إزاي تقرأ الوثيقة

- **`AD-n`** = قرار معماري معتمد (1–43) في المعمارية. الوثيقة دي **ما بتغيّرهوش**.
- **`BD-n`** = قرار Backend جديد من هنا. بيقفل بند كان `TBD` أو `مفتوح` أو `موصى به`. الأرقام جواه **قيم ابتدائية** بتتغير بعد القياس، ومش موافقة فريق. الفريق بيراجعها في اجتماع واحد.
- **`CHG-n`** = تغيير أو إضافة في العقد المنشور لازم يتبلّغ لكل التراكات قبل الدمج (قسم 12 في المعمارية).
- **`X-n`** = حاجة بره سلطة الـ Backend (مزود، شراء، نص قانوني) محتاجة قرار من طرف تاني (قسم 17).
- الوثيقة تصميم وليست كود. مفيش حاجة هنا اتنفذت أو اتختبرت.

## 0.1 تغييرات v1.1 وv1.1.1 (ردود DS/DE)

| # | التغيير | السبب | أين |
|---|---|---|---|
| 1 | `sources[].type` بقت **5 أنواع** (إضافة `KnowledgeBase`) وقواعد `url` لكل نوع | **تصحيح خطأ مني** في v1.0: القرارين 5 و29 | BD-33، 10.3 |
| 2 | معاملة تجميع **واحدة لليوم** تغطي الجدولين | القرار 30 (كنت كاتب معاملة لكل جدول) | BD-59، 9.2 |
| 3 | DDL صريح لجداول التجميع + `READ_COMMITTED_SNAPSHOT` | أسئلة DE: Q-3 وQ-4 | BD-58، 5.4، 5.5 |
| 4 | `patterns.json` بلا `flags` وبلا `unify_alef_forms`، والتطبيع للكشف فقط | القرار 32 | 11، 12.1 |
| 5 | الشبكات: `rasid-ai` بـ egress allowlist، و`pipelines` بلا egress عام | اعتراض DS/DE (صح) | BD-86، 4.2 |
| 6 | `rasid-kb-init` وvolume النماذج `rasid-models` | Q-16 وQ-9 | BD-87، BD-88 |
| 7 | تقرير الجودة **لكل test set** مع `?testSet=` | Q-11 | BD-83، CHG-09 |
| 8 | **اتسحب** قياس "بدون scrub" | بيخالف H-01 (PII لمزود خارجي) | ملف الطلبات REQ-DS-30 |
| 9 | CI: `verify-manifests --manifests-only` + digest في Git | البيانات خارج Git (القرار 34) | 15.3 |
| 10 | رد OCR الفاضي: `confidence=0` وكل الوكلاء `Skipped` | Q-8 | BD-28 |
| 11 | العملاء يعرضوا `summary`/`reasons` كنص عادي | Q-6 | BD-34، ملحق B |
| 12 | الترتيب FIFO لـ `GET accepted`، وسلوك `outcome` الكامل | Q-13 وQ-14 | BD-60، 8.3 |
| 13 | `NonBacktracking` يقيّد الـ patterns (بدون lookarounds/backreferences/atomic)، والـ offset map **إلزامي** في v1 | ملاحظة DS/DE | 12.1، REQ-DE-02 |
| 14 | تقرير الجودة: fallback لـ `open` لو `egy` لسه مش موجود | الـ dashboard كان هيرجّع 404 | BD-83 |
| 15 | شبكات منفصلة لكل علاقة، وprofiles (`pipelines` مع `ai`)، وأصول الـ OCR وroot read-only مع tmpfs | ملاحظات DS/DE | BD-04، BD-86، BD-88 |

## 0.2 حالة الوثيقة (v1.2)

- **اتفاق الـ Backend مع DS/DE:** اتأكد في ردهم الأخير (2026-11-06): مفيش تعارض مفتوح، وكل بنود الطلبات اتوافق عليها. ده اتفاق على الورق، مش على الكود.
- **بانتظار قرار الفريق:** X-01 وX-02 وX-03 وX-07 وX-08 وX-10 وX-12 (قسم 17). التنفيذ بيمشي بالتوازي، والتفعيل بعد الاعتماد.
- **ما اتراجعتش مع React وFlutter وUX** لسه. لازم يستلموا العقد وملحق B.
- **المعمارية الأصلية** (`Rasid-Architecture-v1.0-Final.md`) ما اتحدّثتش بالـ `CHG-01..09`، فيه نسختين من الحقيقة لحد ما الاجتماع يحسم.
- **لسه ما اتقاسش:** latency الفحص (حد 30 ثانية)، وذاكرة الـ VPS، وتطابق `NonBacktracking` مع Python في `cases.json`.
- **v1.2 تصحيحات داخلية:** مراجع `db/init`، وأعمدة الشبكات في جدول Compose (+`rasid-models-init`)، وإزالة `IsCurrent` من `ModelQualityReports`، وتوصيف "تبنّي" بدل "اعتماد" لـ H-02/H-03/H-04/H-07، وقسم 7.6 للـ Admin، وBD-89.
- **v1.2.1 (مطابقة العقد الرسمي):** اتضاف `Users.DisplayName` (طلب `register` بياخده والعقد ما فيهوش عمود)، وكود الخطأ `model_quality_unavailable` (404) بدل `not_found` لتقرير الجودة، وشكل `user` في ردود Auth.
- **v1.2.2 (قرارات الـ PII المتفق عليها مع DE، 2026-12-18):** BD-90 (سياسة تداخل المطابقات)، BD-91 (عقد مرجع Python `pii-cases --json`)، BD-92 (نطاق `digits_to_ascii`)، BD-93 (منع المطابقات بطول صفر)، وتفصيلهم في 3.9 و12.1. **القيم `C-DE-01..07` لسه `B1_PROPOSED_PENDING_TEAM_REVIEW`** لحد المراجعة والاعتماد الرسمي من الفريق، فده تسجيل للاتفاق مش اعتماد نهائي. مرجع Python و`cases.json` لسه بيتحدّثوا عند DE، والمراجعة قبل كتابة أي كود.
- **v1.2.3 (2026-12-25):** BD-94 (قايمة الـ placeholders مغلقة في v1، وده القرار النهائي لـ `C-DE-04`)، وتحديث BD-91 (أي patterns غير صالحة = exit `2`)، وبند **X-13** (الاعتماد الرسمي لـ `C-DE-01..07` وBD-90..94، وX-12 ما بيشملهمش)، وتوضيح `Discarded` في 8.3 وروابط اللقطة في 8.1 حسب المنفذ في G6.
- **v1.2.4 (2026-12-26):** BD-95 (خطوة `strip_invisible_marks` و`patternsVersion 1.2.0`)، ونطاق X-13 بقى BD-90..95، وتوضيحات المنفذ في G7: القسم الخاص في الـ PSL محسوب (D32)، و`byDay` فيها الأيام اللي ليها بيانات بس (D40)، و`from` أو `to` الناقص بيتحسب من التاني (D41).
- **v1.2.5 (2026-12-27):** اعتماد **X-13**: `C-DE-01..07` وBD-90..95 و`patternsVersion 1.2.0` بقوا معتمدين. Backend: Mohamed (2026-12-26)، وDE: Ali Ahmed Farag (2026-12-26)، وDS: Amr Nabil (2026-12-26). الاعتماد ما بيشملش X-12 ولا H-01 ولا Production Readiness.
- **v1.2.6 (2026-12-30):** تسجيل **CHG-11** (تشديد عقد `Source` في `rasid-ai`)، من غير تغيير في كود أو API الـ Backend.

## 1. ملخص تنفيذي

اللي اتقرر في الـ Backend، بسطور:

1. **التنفيذ:** `BackgroundService` جوه `rasid-api` + جدول `ScanJobs` في SQL Server (H-02: متبنّى من Backend 1، بانتظار اعتماد الفريق X-12). مفيش Hangfire ولا broker.
2. **الاتجاهات:** `TrendIngestionLedger` بـ HMAC-SHA-256 بإصدارات مفاتيح، وحقيقة واحدة لكل فحص مكتمل في معاملة واحدة (H-03: متبنّى، بانتظار X-12).
3. **البلاغات:** H-04 متبنّى من ناحية الـ Backend (بانتظار X-12): `reportId` ثابت، و`outcome` idempotent، و`GET` بـ `limit`.
4. **الصور:** 10 MiB، JPEG/PNG/WebP، أقصى ضلع 4096، أقصى 16 مليون بكسل، ومؤقت 15 دقيقة (H-06 قيم ابتدائية).
5. **الأدوار:** Reviewer وAdmin منفصلين بدون وراثة (H-08)، والمصفوفة في كود واحد يتبدّل بسهولة.
6. **المهل:** deadline للفحص 28 ثانية (نص/رابط) و85 ثانية (صورة)، تحت حدود الـ polling (30 و90).
7. **الربط مع الـ AI:** `X-Service-Key` + `X-Request-Id`، جسم خطأ موحد `{code,message,details?,traceId?}`، والـ Backend يتحقق من رد الـ AI قبل ما يحفظه.
8. **الاتجاهات للعرض:** `byDay` و`byCategory` و`unclassifiedCount` كلهم من جدول واحد، فالمصالحة مضمونة بالبناء. و`k=5` بحد أدنى 3.
9. **حذف البيانات:** `DELETE /api/users/me/data` بيحذف الحساب كله، ويمنع حذف آخر Admin.
10. **الإشعارات:** FCM لأندرويد فقط من جدول `Devices`، وبـ `AlertPublisher` بيبعت لما يحين `startsAt`.
11. **الميزانية:** KVM 2 كفاية **فقط** لو الـ embeddings خفيف (`multilingual-e5-small`). مع `bge-m3` الأحسن الشريحة الأعلى أو قياس فعلي الأول.
12. **ثغرات في العقد اتلاقت** (قسم 16): مفيش حذف تنبيه، ولا مسار نشر تقرير الجودة، ولا إعادة تعيين كلمة السر، ولا progress حقيقي لكل وكيل.
13. **القراءة والكتابة في الاتجاهات:** معاملة تجميع واحدة لليوم، والـ DB على `READ_COMMITTED_SNAPSHOT` فالقارئ ما بيتحجزش (BD-58/59).
14. **الشبكات:** `rasid-ai` يوصل Qdrant والإنترنت العام ومحظور عليه DB وAPI. و`rasid-pipelines` بلا egress عام (BD-86).

أهم 3 مخاطر: **(1)** مفيش كود لسه ولا ملف `task` للـ DE، **(2)** مهلة 30 ثانية ضيقة على LLM + Fact Check + CPU embeddings، **(3)** الـ VPS 8 GB.

## 2. سلطة القرار وحدود المسؤولية

### 2.1 سلطة Backend 1

Backend 1 هو **Backend Lead**. بيحسم:

- شكل الـ API والـ DB وسلوك الـ Backend في كل الحالات.
- أي عقد بين الـ Backend وأي تراك تاني (AI، Data Engineer، Frontend، Flutter، UX).
- ترتيب البناء بين Backend 1 وBackend 2.

**اللي مش بيحسمه لوحده:**
- تغيير قرار معتمد (AD 1–43): بيمر بإدارة التغيير.
- إضافة endpoint عام أو تغيير حقل أو enum: بيتسجل `CHG` وبيتبلّغ للكل قبل الدمج. الموافقة بتتاخد في اجتماع الفريق (ده مقترح من هنا، مش من المعمارية).
- **اللي مالكه DS أو DE يفضل عندهم:** payload الـ Qdrant، الـ patterns، اختيار النموذج، الـ Test Sets، والتقييم. الـ Backend بيحسم الواجهة والعقد معاهم فقط.
- قرارات خارجية (مزود، شراء، نصوص قانونية): قسم 17.

> **تنبيه للفريق:** المعمارية الأصلية بتوزع بعض الاتفاقات على Backend 2 (VPS، Compose، Windows) وبتخلي القرارات جماعية. الوثيقة دي بتركّز السلطة عند Backend 1 بطلبك. لازم الفريق يعرف ده صراحة في الاجتماع.

### 2.2 تقسيم التنفيذ بين Backend 1 وBackend 2

| المجال | Backend 1 | Backend 2 |
|---|---|---|
| Auth والأدوار والجلسات | ✅ | |
| تصميم SQL Server والـ migrations | ✅ | |
| Scans (إنشاء، عرض، حذف، إلغاء) | ✅ | |
| Reports كاملة + المسارات الداخلية | ✅ | |
| PII scrub على .NET + parity | ✅ | CI |
| جداول الاتجاهات (migrations) | ✅ | |
| `ScanJobs` والمنفذ الدائم (Worker) | تصميم الجدول | ✅ التنفيذ |
| بوابة AI (HttpClient، مهل، retry، خريطة أخطاء) | | ✅ |
| معاملة الإكمال + Ledger + fact | | ✅ |
| Rate limiting والكاش | | ✅ |
| Admin APIs (trends، users، alerts، audit، model-quality) | | ✅ |
| Push (FCM) والتنبيهات | | ✅ |
| root Compose و`.env.example` وCI والأسرار | | ✅ |
| Swagger وأمثلة الردود | ✅ العقد العام | ✅ الداخلي والأمثلة |
| Dockerfile لـ `rasid-api` | ✅ | |

**قاعدة التعارض:** لو حاجة اتكتبت في الجدول ده تحت التراكين، Backend 1 يحسمها.

## 3. سجل القرارات (BD)

الحالة لكل صف: **مقترح من B1**، قيمته ابتدائية تتأكد بالقياس أو باجتماع الفريق.

### 3.1 العملية والبنية

| ID | القرار | التفصيل | يقفل |
|---|---|---|---|
| BD-01 | سلطة القرار | Backend 1 هو الحاسم للعقود والـ Backend (قسم 2.1) | AGR-1/4/9 جزئيًا |
| BD-02 | تجميد العقد | بنهاية Phase 0: OpenAPI **1.0.0** مجمّد، وأي تغيير بعده `CHG` ويرفع `info.version` | AD-22، قسم 12 |
| BD-03 | شكل المستودع | Monorepo: `backend/` `ai/` `data-platform/` `web/` `mobile/` `config/` `docs/` + `docker-compose.yml` و`.env.example` و`.github/workflows` | TD-AI-02 |
| BD-04 | Compose | profiles: `core` (db, api) · `ai` (ai, qdrant, kb-init, models-init) · `pipelines` (pipelines, pipelines-db). **`pipelines` بتحتاج `ai` معاها** (Qdrant وkb-init)، فالتشغيل `docker compose --profile ai --profile pipelines up` (يتكتب في الـ runbook). الشبكات حسب BD-86، ومنفذ واحد منشور هو `rasid-api:8080` | TD-AI-02 |
| BD-05 | قاعدة البيانات في العرض | `MSSQL_PID=Developer` محليًا، و`Express` على الـ VPS (ترخيص أنضف + سقف ذاكرة للـ buffer pool)، و`MSSQL_MEMORY_LIMIT_MB=2048` | AGR-1 |
| BD-06 | الـ VPS | **KVM 2 بشرط** `multilingual-e5-small`. لو `bge-m3` يتعمل: يتقاس أول 25 يوم، ولو الذاكرة ما كفتش نرقّي أو نرجع لـ e5-small. شراء بأقصر مدة قابلة للاسترداد. **لو e5-small اتختار:** `embeddings.json` لازم يحدد `queryPrefix` و`passagePrefix` (E5 بيحتاجهم) وده قرار DS/DE | TD-AI-01 |
| BD-07 | ويندوز | WSL2 + Docker Desktop، `named volumes` للخدمات ذات الحالة، `.gitattributes` بـ `* text=auto eol=lf`، الأوامر عبر `docker compose` | AGR-9 |
| BD-08 | المكدس | .NET 8، EF Core 8 (SQL Server)، FluentValidation، Serilog، Swashbuckle، xUnit، Testcontainers.MsSql، WireMock.Net | — |

### 3.2 تنفيذ الفحوص (H-02)

| ID | القرار | التفصيل | يقفل |
|---|---|---|---|
| BD-10 | تبنّي H-02 (بانتظار X-12) | `BackgroundService` + `ScanJobs`. claim ذري، lease، retry، استرداد. لا Hangfire ولا Outbox | TD-BE-01 |
| BD-11 | معاملات المهمة | lease **30s** وheartbeat كل **10s**، `maxAttempts=2`، backoff **2s**، تزامن **3** (نص/رابط حتى 2 + صورة 1)، حذف الـ Job المنتهي بعد **24h** | OQ-04/30 |
| BD-12 | المهل | `deadline` للفحص = **28s** نص/رابط و**85s** صورة. مهلة HTTP للـ AI = **25s / 80s** (أو المتبقي حتى الـ deadline ناقص ثانيتين، أيهما أقل) | OQ-08، TBD-05 |
| BD-13 | إعادة المحاولة | مرة واحدة فقط، وبس على `503` و`429` وخطأ اتصال، وبس لو المتبقي ≥ 10s (نص/رابط) أو ≥ 30s (صورة). ما فيش retry على `ai_timeout` أو `pii_scrub_failed` أو `400/422` | TBD-06 |
| BD-14 | الإلغاء والحذف | قسم 6.4. `Cancelled` نهائي، وأي نتيجة متأخرة بتتجاهل | AD-16 |
| BD-15 | الكاش | **اختياري P2**. per-user، مفتاح HMAC (مش النص)، TTL **10 دقايق**، للنص والرابط فقط، في الذاكرة | AD-38، TBD-27 |
| BD-16 | Rate limits | `POST /api/scans*`: 10/دقيقة و200/يوم لكل مستخدم (الصور 5/دقيقة). `login/register`: 10/دقيقة لكل IP. `refresh`: 30/دقيقة. `reports`: 10/ساعة. `alerts` العامة: 60/دقيقة لكل IP. ويرجع `429` + `Retry-After` | TBD-27 |
| BD-17 | Idempotency للعميل | مفيش `Idempotency-Key` في v1. الفحص المكرر فحص جديد. العميل يعطّل الزر | AD-22 |

### 3.3 عقد الـ AI

| ID | القرار | التفصيل | يقفل |
|---|---|---|---|
| BD-20 | مصادقة الخدمة | الهيدر **`X-Service-Key`**. مفتاحان منفصلين: `RASID_AI_SERVICE_KEY` (api → ai) و`RASID_INTERNAL_SERVICE_KEY` (pipelines → api). مقارنة constant-time | TBD-01 |
| BD-21 | التتبع | الهيدر **`X-Request-Id`** (GUID لكل محاولة، مش `scanId`). الـ AI يسجله ويرجعه ويحطه `traceId` في الأخطاء | TBD-02 |
| BD-22 | جسم الخطأ من الـ AI | نفس الجسم العام `{code,message,details?,traceId?}` وبنفس الأكواد (قسم 10.4) | TBD-03 |
| BD-23 | Idempotency للـ AI | مفيش. الـ AI stateless، والـ Backend يضمن Job واحد نشط لكل `scanId` بالـ lease. النتيجة تتحفظ بس لو الـ lease لسه ملكه | TBD-04، OQ-40 |
| BD-24 | تحقق الـ Backend من الرد | schema صارم قبل الحفظ. لو غلط → `Failed` بـ `internal_error` (من غير retry) | OQ-25 جزئيًا |
| BD-25 | agents | `Pending` → كل الوكلاء `Pending`، و`Processing` → كلهم `Running`، والنهائي من الـ AI. مفيش progress لكل وكيل في v1 | CHG-05 |
| BD-26 | شكل `extracted` | `claims: string[]`، `links: string[]` (URLs مطلقة مطبّعة: lowercase للـ scheme والـ host، حذف `userinfo` و`#fragment`، إبقاء الـ path والـ query؛ بترتيب الظهور وبدون تكرار)، `phones: string[]`، `entities: string[]` | OQ-10/11، TBD-22 |
| BD-27 | حدود الحقول | `summary` ≤ 280 حرف · `reasons` ≤ 5 كل واحد ≤ 160 · `sources` ≤ 8 مع dedup بـ (type,url\|title) · `claims` ≤ 5 · `links` ≤ 5 · `phones` ≤ 5 · `entities` ≤ 10. العدّ بـ Unicode code points | TBD-23 |
| BD-28 | OCR فاضي | لو OCR أقل من 5 حروف غير مسافات: الـ AI يرجع `200` بـ `Unsure` و`category=null` و`confidence=0` و`ocrText=""` وكل `agents` = `Skipped`. الفحص `Completed`، والـ validator بيقبله. مش خطأ | OQ-41 |
| BD-29 | عدد الروابط | أقصى **3** روابط تتفحص: رابط الإدخال أولًا ثم أول روابط مستخرجة بالترتيب | OQ-31، TBD-21 |
| BD-30 | الصحة | الـ Backend يسأل `/v1/health` عند البدء وكل 30s للمراقبة فقط. `degraded` ما بيمنعش استقبال الفحوصات | OQ-33، TBD-24 |
| BD-31 | `activeModel` | = `modelSlug` الفعلي (مثلًا `bge-m3`). للعرض الإداري/اللوج فقط | OQ-32، TBD-30 |
| BD-32 | ميزانية الرموز | `RASID_LLM_TOKEN_BUDGET` ابتدائيًا **6000** رمز لكل فحص (دخل+خرج)، وتتعدل بالقياس. الـ AI يحسمها ويرجع `429` لو المزود حدّه وصل | OQ-30، TBD-28 |
| BD-33 | أنواع المصادر | 5 قيم: `ThreatFeed\|FactCheck\|KnowledgeBase\|UserReports\|ModelAnalysis`. `url`: **إلزامي** (absolute http/https) لـ `ThreatFeed`، nullable لـ `FactCheck` و`KnowledgeBase`، و`null` لـ `ModelAnalysis` و`UserReports`. العميل يعرض العنوان بدون رابط لما `url=null` | AD-5/29، Q-1/2 |
| BD-34 | عرض النص | العملاء يعرضوا `summary` و`reasons` و`sources[].title` **كنص عادي** (بدون HTML أو Markdown). الـ AI بيمنع Markdown/HTML/URLs/أرقام تليفونات في المخرج | Q-6 |
| BD-35 | `phones` و`ocrText` | `extracted.phones` تُستخرج محليًا قبل الـ scrub ولا تروح للـ LLM ولا للـ logs، وتتخزن داخليًا وتُعرض لصاحب الفحص فقط. `ocrText` خام مقصوص 20,000 داخلي، لا يُعاد للعميل ولا يُسجَّل | Q-5/7، OQ-11 |

### 3.4 الصور والمدخلات

| ID | القرار | التفصيل | يقفل |
|---|---|---|---|
| BD-40 | حدود الصورة (H-06) | 10 MiB · JPEG/PNG/WebP · أقصى ضلع 4096 · أقصى 16 مليون بكسل · رفض animated · temp TTL 15 دقيقة · scavenger كل 5 دقايق | TD-BE-03 |
| BD-41 | التحقق من الصورة | magic bytes + قراءة الـ header فقط (`Identify`) بدون decode كامل في .NET. الـ decode الفعلي في `rasid-ai`. ويحدّث الترخيص قبل اختيار المكتبة | H-06 |
| BD-42 | حدود النص | `Text` ≤ **4000** حرف، `Link` ≤ **2048** حرف، `http/https` بس، بدون userinfo، بدون مسافات داخلية | OQ |
| BD-43 | تحقق العناوين | الـ Backend يرفض أي شيء مش absolute URL. SSRF كله على `rasid-ai` (H-05) | AD، H-05 |

### 3.5 الاتجاهات (H-03/H-07)

| ID | القرار | التفصيل | يقفل |
|---|---|---|---|
| BD-50 | تبنّي H-03 (بانتظار X-12) | Ledger بـ `HMAC-SHA-256` (رسالة = `keyVersion + ":" + scanId`)، فريد `(KeyVersion, DedupKey)`، في معاملة الإكمال نفسها. مفتاح واحد حالي + السابقة محفوظة | TD-BE-02 |
| BD-51 | احتفاظ الـ Ledger | **ما فيش purge في v1** (الصف صغير، والـ facts بتفضل). دوران المفتاح بيضيف إصدارًا جديدًا ويبقي القديم | H-03 |
| BD-52 | النطاق | registrable domain بمكتبة PSL (والقسم الخاص محسوب، D32)، حروف صغيرة. `Link` من الرابط المدخل، وإلا أول `extracted.links`، وإلا `null` | AD-23 |
| BD-53 | تبنّي H-07 (جهة Backend، بانتظار X-12) | `byCategory` الفئات الـ 3 بس، و`unclassifiedCount` منفصل، و`byDay` من جدول الفئات نفسه، و`topDomains` أعلى 10 | TD-DS-01 |
| BD-54 | نطاق التقرير | `from/to` شاملين UTC · أقصى 366 يوم · الافتراضي آخر 30 يوم · `from ≤ to` وإلا `400` | OQ |
| BD-55 | قيمة k | `RASID_TRENDS_MIN_K=5` والـ API يرفض التشغيل لو أقل من 3 | TD-DE-03 |
| BD-56 | جداول التجميع | PK بديل (identity) + `UNIQUE INDEX (Day, Category)`، لأن SQL Server بيسمح بـ NULL واحد في الفهرس الفريد. DDL الكامل في 5.4 | AD-23، Q-3 |
| BD-57 | صلاحيات SQL | login منفصل `rasid_pipelines`: `SELECT` على `ScanTrendFacts`، و`SELECT/INSERT/UPDATE/DELETE` على جدولي التجميع، وغير كده `DENY` | AD-30 |
| BD-58 | RCSI | `ALTER DATABASE ... SET READ_COMMITTED_SNAPSHOT ON` في `db/init/00-rcsi.sql` قبل ما التطبيق يتصل. القراءة ما بتتحجزش أثناء `DELETE + INSERT` للتجميع | Q-4 |
| BD-59 | معاملة التجميع | معاملة واحدة لليوم تغطي جدولي التجميع (DELETE+INSERT للاتنين، والفشل = rollback للاتنين) | AD-30 |

### 3.6 البلاغات والحذف

| ID | القرار | التفصيل | يقفل |
|---|---|---|---|
| BD-60 | تبنّي H-04 (جهة Backend، بانتظار X-12) | `reportId` ثابت · `GET ?limit=` (الافتراضي 100، الأقصى 500، **FIFO** بتاريخ القبول الداخلي ثم `Id`) · outcome idempotent (قسم 8.3) · `datasetVersion` نص `[A-Za-z0-9._-]{1,64}` وغلطه `400` | TD-DE-01، Q-13/14 |
| BD-61 | أهلية البلاغ | `scanId` لازم يخص المستخدم ويكون `Completed`، ومفيش بلاغ مكرر لنفس (المستخدم، الفحص) → `409` | AD-2/20 |
| BD-62 | طول النص | بلاغ بنص مباشر: 10 إلى 4000 حرف بعد التنظيف | OQ |
| BD-63 | تصنيف المراجعة | `Accept` لازم يبقى معاه فئة (من اللقطة أو من المراجع)، وإلا `400` | AD |
| BD-64 | ملاحظة المراجعة | ≤ 500 حرف وبتتنقّى بالـ scrub، وبتتحذف مع `Reject` وبعد `Ingested` | AD-24/25 |
| BD-65 | حذف كل البيانات | `DELETE /api/users/me/data` بيحذف **الحساب** وكل بياناته غير المستوعبة. آخر Admin ما يتحذفش (`409`) | AD-24 |
| BD-66 | الاحتفاظ التلقائي | **لا TTL تلقائي** لمحتوى الفحص في v1 (الاحتفاظ يدوي) | TD-X-02 |
| BD-67 | فشل الـ scrub في البلاغ | `422 pii_scrub_failed` ولا يُحفظ شيء | AD-19 |

### 3.7 الهوية والصلاحيات

| ID | القرار | التفصيل | يقفل |
|---|---|---|---|
| BD-70 | الأدوار (H-08) | **منفصلة بدون وراثة**. مصفوفة صلاحيات في كود واحد (`Permissions`)، فلو الفريق غيّر رأيه يتبدل سطر واحد واختبارات | TD-BE-04 |
| BD-71 | JWT | HS256 بمفتاح ≥ 32 بايت من البيئة، access **15 دقيقة**، refresh **30 يوم** | OQ مدد الرموز |
| BD-72 | Refresh | تدوير في كل استخدام، تخزين SHA-256 للرمز بس، وكشف إعادة استخدام رمز ملغي = إبطال كل جلسات المستخدم | AD |
| BD-73 | الدور في التوكن | endpoints الـ Reviewer/Admin بتتحقق من الدور والحالة من DB (مش من التوكن بس) | — |
| BD-74 | كلمة السر | الحد الأدنى 8 حروف فيها حرف ورقم، `PasswordHasher` الافتراضي. **مفيش إعادة تعيين كلمة السر في v1** (قسم 16) | — |
| BD-75 | Seed | أول Admin من `RASID_SEED_ADMIN_EMAIL/PASSWORD` لو مفيش Admin، للتطوير والعرض بس | — |
| BD-76 | Pagination | `page` يبدأ من 1، الافتراضي 20، الأقصى 50، وأكتر منه → `400` | — |
| BD-77 | المعرفات والوقت | GUID opaque كنص، الوقت ISO 8601 UTC، enums كنصوص بالاسم كما في العقد، الحقول camelCase | AD |
| BD-89 | حماية الأدوار | Admin ما يغيّرش دور نفسه ولا يشيل آخر Admin (`409`). تغيير الدور بيتسجل `role.change` | AD، قسم 7.6 |

### 3.8 التنبيهات والمنصة

| ID | القرار | التفصيل | يقفل |
|---|---|---|---|
| BD-80 | التنبيهات | العام يعرض النشط فقط (`startsAt ≤ الآن ≤ endsAt`)، و`GET /{id}` بيعرض أي تنبيه منشور | AD |
| BD-81 | Push | FCM من جدول `Devices` عبر `FirebaseAdmin`، دفعات 500، وحذف التوكن لما يرجع `UNREGISTERED`. الـ payload: العنوان + `alertId` بس | AD-18 |
| BD-82 | `AlertPublisher` | خدمة خلفية كل دقيقة تبعت التنبيهات اللي `startsAt` بتاعها حان و`PushSentAt` فاضي | — |
| BD-83 | تقرير الجودة | يتخزن في `ModelQualityReports` **بتقرير لكل test set**، وينتشر عبر `POST /api/admin/model-quality` (Admin) بعد JSON Schema. الفرادة على (`ModelVersion`, `TestSetVersion`). `GET` من غير `testSet`: أحدث تقرير `egy`، **ولو مفيش `egy` لسه فأحدث `open`** (الرد فيه `testSetName` والـ dashboard بيعرضه). مفيش ولا واحد → `404 model_quality_unavailable`. `?testSet=open\|egy` صريح ومفيش تقرير ليه → `404 model_quality_unavailable` (CHG-09). `modelVersion` بلاحقة `-rN` | AD-3، OQ-16، Q-11 |
| BD-84 | السجلات والتدقيق | قسم 12.3: allowlist للحقول، ممنوع أي محتوى، `traceId` في كل خطأ | AD |
| BD-85 | الـ health | `/health/live` و`/health/ready` خارج `/api` وخارج Swagger للـ Compose healthchecks | CHG-04 |
| BD-86 | الشبكات | شبكات منفصلة لكل علاقة، كلها `internal: true` ما عدا الـ egress: `net-data` (db, api, pipelines) · `net-ai` (api, ai) · `net-kb` (ai, qdrant, pipelines, kb-init) · `net-pipe-db` (pipelines, pipelines-db) · `net-egress` (ai، وapi للـ FCM، والمنفذ المنشور). فـ`rasid-ai` مالوش مسار شبكي لـ `rasid-db` ولا `rasid-pipelines-db`، و`rasid-pipelines` مالوش egress. العناوين الخاصة والـ metadata: `DOCKER-USER` على الـ VPS، وعلى جهاز المطور الحماية منها هي H-05 في الكود فقط (موثّق) | REQ-DS-23/DE-25 |
| BD-87 | init الـ Qdrant | `rasid-kb-init` (one-shot، profile `ai`) ينشئ الـ collections والـ alias `claims_current` **لو مش موجودين بس**، وعمره ما بيحرّك alias موجود (تحريكه للإنتاج قرار DE بعد التقييم، DE-T-064). بيشتغل في أي بيئة بتشغّل profile `ai` (ومنها الـ VPS)، عشان Qdrant الفاضي ما يخلّيش `rasid-ai` `degraded`. `rasid-ai` يستناه بـ `service_completed_successfully` | Q-16 |
| BD-88 | نماذج الـ embeddings والـ OCR | volume `rasid-models` (`HF_HOME=/models`) **read-only** على `rasid-ai` و`rasid-pipelines`، والخدمتين offline (`HF_HUB_OFFLINE=1` و`TRANSFORMERS_OFFLINE=1`). الـ volume بيتملا بـ **`rasid-models-init`** (profile `ai`، إنترنت و`rw` مرة واحدة)، وسكربته **`ai/scripts/fetch_models`** مسؤولية DS بحسب `config/embeddings.json` وإعداد الـ OCR، وبيغطي **كل** الأصول (embeddings + أصول محرك الـ OCR) ويثبّت revision لكل نموذج. محرك الـ OCR ليه cache خاص، فالـ root filesystem لـ `rasid-ai` `read_only: true` مع `tmpfs` لمسارات الكتابة (`/tmp` وغيرها). Backend 2 بيوصّله في Compose | Q-9، رد DS/DE |

### 3.9 الـ PII scrub (اتفاق مع DE)

> الحالة: `C-DE-01..07` وBD-90..95 **معتمدين في X-13** (2026-12-26). أي تغيير = `CHG`.

| ID | القرار | التفصيل | يقفل |
|---|---|---|---|
| BD-90 | سياسة تداخل المطابقات (D15) | (1) تجميع كل المطابقات من كل الـ patterns على النص **المطبّع**. (2) ترتيبها: البداية تصاعدي، ثم الطول تنازلي، ثم ترتيب الـ pattern في الملف. (3) **دمج** أي مطابقتين بيشتركوا في حرف واحد على الأقل في span واحد، **والدمج متعدّي** (A↔B وB↔C = span واحد). المتجاورين من غير تشارك (النهاية = بداية اللي بعدها) بيفضلوا منفصلين. (4) placeholder الـ span المدموج = placeholder **أول مطابقة في المجموعة** حسب الترتيب في (2)، من غير أولوية حسب نوع الـ placeholder. (5) حدود الـ span على الأصل: من فهرس أول حرف مطابق لحد فهرس آخر حرف مطابق + 1، فالتشكيل والتطويل **جوه** الـ span بيتشالوا معاه، واللي **بعد** آخر حرف مطابق بيفضل | رد DE 2026-12، REQ-DE-02 |
| BD-91 | مرجع Python (CLI) | `pii-cases --json [--patterns PATH] [--cases PATH]`. Python 3.11+ بالمكتبة القياسية فقط، بدون شبكة ولا مفاتيح، وحتمي. stdout: JSON بس `{ patternsVersion, total, passed, failed, results: [ { id, actual, pass } ] }` بترتيب `cases.json`. stderr: تشخيص بدون نص input أو output. كود الخروج: `0` كل الحالات عدّت، `1` فيه حالة فاشلة (والـ JSON بيتطبع كامل)، `2` خطأ استخدام أو ملف أو JSON أو schema أو patterns غير صالحة (مطابقة بطول صفر حسب BD-93، placeholder خارج القايمة حسب BD-94، `flags`، `normalization` غلط) (stdout فاضي). بوابة الـ parity (Backend 2) بتقارن `actual` حرفيًا بين Python و.NET وبالـ `expected` | رد DE 2026-12، قسم 15.3 |
| BD-92 | نطاق `digits_to_ascii` | v1: ASCII (`0-9`) وعربية-هندية (`٠-٩`) وفارسية (`۰-۹`) **فقط**. الديفاناجارية (`०-९`) خارج v1 كـ **known gap** بحالة false-negative في `cases.json` | رد DE 2026-12 |
| BD-93 | منع المطابقات بطول صفر | أي pattern بيطابق نص فاضي = فشل تحميل برسالة فيها الـ `id` بس (والـ API يرفض يبدأ في Production). ولو ظهرت مطابقة بطول صفر وقت التشغيل = `ScrubFailedException` (fail-closed)، مش تجاهل صامت | رد DE 2026-12 |
| BD-94 | قايمة الـ placeholders (C-DE-04) | القايمة **مغلقة** في v1 وفيها 8 قيم بس: `[EMAIL]` `[PHONE]` `[ID]` `[ACCOUNT]` `[CARD]` `[ADDRESS]` `[TOKEN]` `[SECRET]`. أي `replacement` خارجها = فشل تحميل (في .NET وفي مرجع Python). عبارة "or others as needed" في وثائق DE صياغة قديمة بتتشال. **إضافة أي placeholder = `CHG`**: تعديل 12.1 وBD-94 وقايمة الـ provider ومرجع Python و`cases.json` والـ Reference مع بعض، ومفيش قيمة جديدة بتتشحن قبل كده | رد DE 2026-12، X-13 |
| BD-95 | علامات Unicode المخفية | خطوة تطبيع رابعة `strip_invisible_marks` بعد `strip_tatweel`، **للكشف فقط**، وبتشيل 22 code point بالظبط: `U+00AD`، `U+061C`، `U+200B..U+200F`، `U+202A..U+202E`، `U+2060..U+2064`، `U+2066..U+2069`، `U+FEFF`. الاستبدال على النص الأصلي: العلامة جوه المطابقة بتتشال معاها، واللي براها بتفضل. القايمة مغلقة وأي إضافة = `CHG` | CHG (BD-95) |
| — | Partial Redaction Guard (`patternsVersion 1.1.0`) | على الـ merged span مع الاحتفاظ بكل guarded contributors. النطاق: `token_labeled` `password_labeled` `session_labeled` `secret_labeled` `id_labeled` `account_labeled` `card_labeled`. المستثنى: `address_labeled` و`email` و`phone_*` و`token_jwt`. أول حرف بعد الـ span في النص المطبّع لازم يكون space أو tab أو NBSP أو LF أو CR أو `، . ; : ! ؟ , ?` أو نهاية النص، وإلا `ScrubFailedException`. القايمة ثابتة في الكود والـ Spec، مش حقل في `patterns.json` | اتفاق مع DE (G5) |

## 4. بنية المشروع والبيئة

### 4.1 المستودع (BD-03)

```text
rasid/
├── backend/                       ← Backend 1 + 2
│   ├── src/
│   │   ├── Rasid.Domain/          كيانات وقواعد الحالة (بلا اعتماديات)
│   │   ├── Rasid.Application/     حالات الاستخدام، واجهات (IAiGateway, IScrubber, IClock...)
│   │   ├── Rasid.Infrastructure/  EF Core، AiGateway، FCM، Scrubber، ImageInspector، Cache
│   │   └── Rasid.Api/             Controllers، Auth، Middleware، Swagger، HostedServices
│   ├── tests/
│   │   ├── Rasid.Domain.Tests/
│   │   ├── Rasid.Application.Tests/
│   │   ├── Rasid.Api.IntegrationTests/   Testcontainers.MsSql + WireMock (AI stub)
│   │   └── Rasid.Contract.Tests/         PII parity + JSON Schema + OpenAPI snapshot
│   ├── db/init/                   سكريبتات logins وصلاحيات SQL (قسم 5.3 و5.5)
│   └── Dockerfile
├── ai/                            ← Data Scientist (rasid-ai, FastAPI)
├── data-platform/                 ← Data Engineer (pipelines, contracts/pii, testsets, shorteners)
├── web/  (react-public, react-admin)
├── mobile/ (flutter)
├── config/embeddings.json         يتركب read-only
├── docker-compose.yml  .env.example  .gitattributes
├── .github/workflows/
└── docs/
```

`Rasid.Api` يستضيف الـ HostedServices: `ScanWorker` وJobScavenger وAlertPublisher وAiHealthProbe. كلها داخل نفس العملية (AD-4/H-02).

### 4.2 Compose (BD-04/05)

| الخدمة | Profile | الصورة | الشبكة | ملاحظات |
|---|---|---|---|---|
| `rasid-db` | core | `mssql/server:2022-latest` | `net-data` | `MSSQL_PID`، `MSSQL_MEMORY_LIMIT_MB=2048`، منفذ 1433 على `127.0.0.1` للتطوير فقط |
| `rasid-api` | core | بناء من `backend/Dockerfile` | `net-data` + `net-ai` + `net-egress` (+ منفذ 8080) | يعتمد على `rasid-db` healthy، وmigrations عند البدء |
| `rasid-ai` | ai | بناء من `ai/Dockerfile` | `net-ai` + `net-kb` + `net-egress` | مالك الـ Dockerfile: DS. `/docs` و`/openapi.json` مقفولين، وroot read-only مع tmpfs (BD-88) |
| `rasid-qdrant` | ai | Qdrant | `net-kb` | المالك DE |
| `rasid-kb-init` | ai | one-shot من DE | `net-kb` | ينشئ collections وalias `claims_current` لو مش موجودين (BD-87) |
| `rasid-models-init` | ai | one-shot (سكربت DS) | `net-egress` | يملا `rasid-models` (rw) مرة واحدة، وبعدها الخدمات بتركّبه `:ro` (BD-88) |
| `rasid-pipelines` | pipelines | بناء من DE | `net-data` + `net-kb` + `net-pipe-db` | يوصل `rasid-api` و`rasid-db` (login مقيّد) و`rasid-qdrant` و`rasid-pipelines-db`، **بلا egress عام** |
| `rasid-pipelines-db` | pipelines | `postgres:16` | `net-pipe-db` | metadata للمنسق بس |

- Volumes اسمها (named): `rasid-db-data`، `qdrant-data`، `pipelines-db-data`، `api-tmp` (صور مؤقتة)، `rasid-models` (read-only للـ ai والـ pipelines). الـ Test Sets بـ mount منفصل `:ro` (القرار 34).
- كل خدمة فيها `healthcheck`. و`depends_on: condition: service_healthy`.
- **الشبكات (BD-86):** شبكات منفصلة لكل علاقة (`net-data` و`net-ai` و`net-kb` و`net-pipe-db` و`net-egress`) فعزل الـ DB على مستوى الشبكة شغال في أي بيئة. **SSRF للعناوين الخاصة:** على الـ VPS قاعدة `DOCKER-USER` (iptables) تمنع `rasid-ai` من RFC1918 وlink-local و`169.254.169.254`، وبتتوثق في runbook (Backend 2). على جهاز المطور الحماية منها هي H-05 في الكود فقط.

### 4.3 ميزانية الذاكرة التقديرية للـ VPS 8 GB (BD-06)

**أرقام تقريبية، لازم تتقاس** (مش من قياس فعلي):

| الخدمة | تقدير |
|---|---|
| SQL Server (سقف 2 GB) | ~2.0 GB |
| `rasid-ai` بـ `bge-m3` + OCR | ~3.0–3.5 GB |
| `rasid-ai` بـ `multilingual-e5-small` + OCR | ~1.2–1.8 GB |
| Qdrant (بحسب عدد النقاط) | ~0.3–1.0 GB |
| `rasid-pipelines` + PostgreSQL | ~0.6 GB |
| `rasid-api` | ~0.4 GB |
| النظام + Docker | ~0.8 GB |

مع `bge-m3` المجموع قريب من 8 GB أو أكتر، ومع e5-small فيه هامش. وده أساس قرار BD-06. بوابة القبول: يتشغّل الـ Compose كامل ويتعمل load test صغير قبل اعتماد النموذج المحلي.

## 5. نموذج البيانات

### 5.1 الجداول

كل المفاتيح `uniqueidentifier`، والنصوص `nvarchar`، والأوقات `datetime2` بتوقيت UTC.

| الجدول | الأعمدة الأساسية | القيود/الفهارس |
|---|---|---|
| **Users** | Id, Email (طبيعي lowercase), DisplayName (nvarchar(60)), PasswordHash, Role (`User\|Reviewer\|Admin`), Status (`Active\|Disabled`), CreatedAt, UpdatedAt | فريد على Email |
| **RefreshTokens** | Id, UserId, SessionId, TokenHash (SHA-256), DeviceId?, ExpiresAt, RevokedAt?, ReplacedById? | فريد على TokenHash، فهرس على (UserId, SessionId) |
| **Scans** | Id, UserId, InputType, Status, Content? (نص/رابط)، TempFileRef?، DeadlineAt, ErrorCode?, CreatedAt, CompletedAt? | فهرس (UserId, CreatedAt DESC)، فهرس (Status, DeadlineAt) |
| **ScanResults** | ScanId (PK/FK, cascade)، Verdict, Category?, Confidence, Summary, ReasonsJson, ExtractedJson, AgentsJson, OcrText? | OcrText داخلي ولا يُعاد |
| **Evidence** | Id, ScanId (cascade), Type, Title, Url?, Ordinal | |
| **ScanJobs** | Id, ScanId **فريد**, State (`Queued\|Running\|Completed\|Failed\|Cancelled`), AttemptCount, NextAttemptAt, LeaseUntil?, WorkerId?, LastErrorCode?, TempFileRef?, CreatedAt, UpdatedAt | فهرس (State, NextAttemptAt) |
| **Reports** | Id, UserId?, ScanId? (`ON DELETE SET NULL`)، Status (`PendingReview\|Accepted\|Rejected`)، CleanedText?، Category?، AnalysisSnapshotJson?، ConsentGiven, IngestionState (`None\|Pending\|Ingested`)، DatasetVersion?، ReviewNote?، CreatedAt, ReviewedAt?, ReviewedBy?, RowVersion | فريد مفلتر على (UserId, ScanId) لما ScanId مش null |
| **ReviewDecisions** | Id, ReportId, ReviewerId, Decision, DecidedAt | بدون نص ولا ملاحظة |
| **Devices** | Id, UserId, Platform (`Android`), Token (nvarchar(450)), RegisteredAt | فريد على Token |
| **Alerts** | Id, Title, Description, StartsAt, EndsAt?, CreatedAt, CreatedBy, PushSentAt?, DeletedAt? | |
| **AuditLogs** | Id, ActorId (بدون FK)، Action, TargetType, TargetId, CreatedAt | لا محتوى |
| **ModelQualityReports** | Id, ModelVersion, TestSetVersion, TestSetName (`Open\|Egy`), SchemaVersion, ReportJson, EvaluatedAt, PublishedAt, PublishedBy | فريد على (ModelVersion, TestSetVersion). "الأحدث" = أكبر `EvaluatedAt` لكل `TestSetName` |
| **TrendIngestionLedger** | Id, KeyVersion, DedupKey, CommittedAt | **فريد (KeyVersion, DedupKey)**، بلا userId/scanId |
| **ScanTrendFacts** | Id, Day (`date`)، Category? , Verdict, Domain? | بلا userId/scanId، **ما بتتعدلش**. فهرس على Day |
| **TrendDailyCategoryCounts** | Id (identity)، Day, Category?, Count | فريد `(Day, Category)` (NULL واحد لكل يوم) |
| **TrendDailyDomainCounts** | Id (identity)، Day, Domain, Count | فريد `(Day, Domain)` |

**قواعد مهمة:**
- `Reports.ScanId` مرجع داخلي بس: حذف الفحص بيصفّره ما يمسحش البلاغ.
- `Reports.UserId` يتصفّر عند `Ingested`.
- ما فيش `FK` من `AuditLogs.ActorId` لـ `Users` (الحذف مش بيكسر الـ audit).
- `ScanResults` يُحذف مع `Scans` (cascade). و`Evidence` كذلك.

### 5.2 الـ migrations

- EF Core migrations تتطبق عند بدء `rasid-api` (أو خطوة init في Compose). pipelines ما تتشغّلش قبل `rasid-api` healthy (بيعتمد على migrations).
- `ScanJobs` و`TrendIngestionLedger` و`ScanTrendFacts` وجداول التجميع كلها جوه migrations الـ B1.

### 5.3 SQL logins (BD-57)

```sql
-- db/init/01-pipelines-login.sql (يتشغل بعد migrations)
CREATE LOGIN rasid_pipelines WITH PASSWORD = '<من البيئة>';
CREATE USER  rasid_pipelines FOR LOGIN rasid_pipelines;
GRANT SELECT ON dbo.ScanTrendFacts TO rasid_pipelines;
GRANT SELECT, INSERT, UPDATE, DELETE ON dbo.TrendDailyCategoryCounts TO rasid_pipelines;
GRANT SELECT, INSERT, UPDATE, DELETE ON dbo.TrendDailyDomainCounts   TO rasid_pipelines;
-- أي جدول تاني: ما فيش GRANT (الافتراضي DENY)
```

اختبار قبول: login الـ pipelines يجرّب `SELECT` من `Reports` و`INSERT` في `ScanTrendFacts` ويفشل الاتنين.

### 5.4 DDL الحقائق وجداول التجميع (BD-56)

```sql
CREATE TABLE dbo.ScanTrendFacts (
  Id bigint IDENTITY PRIMARY KEY,
  [Day] date NOT NULL,
  Category nvarchar(20) NULL,
  Verdict nvarchar(20) NOT NULL,
  Domain varchar(253) NULL);            -- punycode ASCII lowercase
CREATE INDEX IX_ScanTrendFacts_Day ON dbo.ScanTrendFacts([Day]) INCLUDE (Category, Verdict, Domain);

CREATE TABLE dbo.TrendDailyCategoryCounts (
  Id bigint IDENTITY PRIMARY KEY,
  [Day] date NOT NULL,
  Category nvarchar(20) NULL,           -- NULL = غير مصنف (Unsure)
  [Count] int NOT NULL CHECK ([Count] >= 0),
  CONSTRAINT CK_TrendCat CHECK (Category IS NULL OR Category IN ('Scam','Misinformation','Normal')));
CREATE UNIQUE INDEX UX_TrendCat_Day ON dbo.TrendDailyCategoryCounts([Day], Category);

CREATE TABLE dbo.TrendDailyDomainCounts (
  Id bigint IDENTITY PRIMARY KEY,
  [Day] date NOT NULL,
  Domain varchar(253) NOT NULL,
  [Count] int NOT NULL CHECK ([Count] > 0));
CREATE UNIQUE INDEX UX_TrendDom_Day ON dbo.TrendDailyDomainCounts([Day], Domain);
```

الدومين بيتخزن **punycode ASCII lowercase** (IDN → punycode). والفهرس الفريد بيسمح بصف `Category = NULL` واحد لكل يوم.

### 5.5 RCSI (BD-58)

```sql
-- db/init/00-rcsi.sql: يشتغل مرة قبل ما rasid-api يتصل
ALTER DATABASE [rasid] SET READ_COMMITTED_SNAPSHOT ON WITH ROLLBACK IMMEDIATE;
```

(اسم القاعدة `rasid` افتراض، ويتبدل لو `RASID_SQL_CONNECTION` بيستخدم اسم تاني.) ده بيضمن إن قراءة `/api/admin/stats/trends` أثناء `DELETE + INSERT` بتشوف نسخة متسقة قبل المعاملة، فالمصالحة `Σ byCategory + unclassified = Σ byDay` تفضل صحيحة.


## 6. دورة حياة الفحص

### 6.1 حالات الفحص

| من | حدث | إلى | الضمان |
|---|---|---|---|
| — | `POST /api/scans*` | `Pending` | `Scans` + `ScanJobs` في معاملة واحدة قبل `202` |
| `Pending` | Worker يعمل claim | `Processing` | UPDATE ذري على صف واحد (قسم 6.2) |
| `Pending`/`Processing` | إلغاء المالك | `Cancelled` | قبل أي تنظيف، نهائي |
| `Processing` | رد AI صالح | `Completed` | معاملة الإكمال (6.3) |
| `Pending`/`Processing` | فشل، أو deadline، أو `pii_scrub_failed` | `Failed` | يحفظ `ErrorCode` وينظف المحتوى والملف |
| حالة نهائية | أي حدث متأخر | بدون تغيير | رفض أي regression |

### 6.2 الـ claim والاسترداد

```sql
-- claim ذري (Worker كل ~1s لو فاضي)
WITH next AS (
  SELECT TOP (1) *
  FROM dbo.ScanJobs WITH (ROWLOCK, UPDLOCK, READPAST)
  WHERE (State = 'Queued'  AND NextAttemptAt <= SYSUTCDATETIME())
     OR (State = 'Running' AND LeaseUntil   <  SYSUTCDATETIME())
  ORDER BY NextAttemptAt
)
UPDATE next
SET State='Running', WorkerId=@worker, AttemptCount=AttemptCount+1,
    LeaseUntil=DATEADD(SECOND,30,SYSUTCDATETIME()), UpdatedAt=SYSUTCDATETIME()
OUTPUT inserted.*;
```

**قواعد المنفذ:**
1. بعد الـ claim: لو `Scan.DeadlineAt` عدّى أو `AttemptCount > 2` → `Failed` بدل التنفيذ.
2. الـ heartbeat كل 10s بيمدّد `LeaseUntil` بشرط `WorkerId` لسه بتاعه.
3. Sweeper (كل 5s): أي `Scan` فيه `DeadlineAt < الآن` وحالته `Pending/Processing` → `Failed` بـ `ai_timeout`.
4. عند restart: الـ Jobs اللي lease بتاعها انتهى بتتسترد بنفس الـ claim (الشرط التاني). لو الـ deadline عدّى بتتفشّل.
5. الـ scavenger (كل 5 دقايق): يمسح ملفات `api-tmp` اللي مالهاش Job صالح أو عدّى عليها 15 دقيقة، ويحذف Jobs المنتهية بعد 24 ساعة.

### 6.3 معاملة الإكمال (BD-50)

```text
BEGIN TRAN
  1) UPDATE Scans SET Status='Completed' ... WHERE Id=@id AND Status='Processing'
     AND EXISTS(Job WHERE ScanId=@id AND WorkerId=@me AND State='Running')   -- لو 0 صف: ROLLBACK وتجاهل النتيجة
  2) لكل KeyVersion محتفظ به: هل (KeyVersion, HMAC) موجود في Ledger؟
        موجود → ROLLBACK (تكرار)، لا نتيجة ولا fact
  3) INSERT ScanResults + Evidence
  4) INSERT TrendIngestionLedger (KeyVersion الحالي، DedupKey)
  5) INSERT ScanTrendFacts (Day=UTC، Category، Verdict، Domain)
  6) UPDATE ScanJobs SET State='Completed'
COMMIT
```

- فشل أي خطوة = ROLLBACK كامل، والـ Job يتسترد بالـ lease.
- `DedupKey = HMAC_SHA256(secret[v], UTF8(v + ":" + scanId))` بصيغة hex.
- مفاتيح الـ HMAC في `RASID_TREND_HMAC_KEYS` (JSON إصدار → سر) و`RASID_TREND_HMAC_CURRENT`.
- لا fact لـ `Failed`/`Cancelled`.

### 6.4 الإلغاء والحذف (BD-14)

| العملية | الحالة الحالية | النتيجة |
|---|---|---|
| `POST /scans/{id}/cancel` | `Pending`/`Processing` | `Cancelled` + `200` + حذف المحتوى والملف |
| نفس الطلب | `Cancelled` | `200` (idempotent) |
| نفس الطلب | `Completed`/`Failed` | `409 conflict` |
| `DELETE /scans/{id}` | أي حالة | يلغي الـ Job أولًا ثم يحذف الصف ومحتواه. البلاغ `PendingReview` يفضل بنسخته |
| رد AI بعد الإلغاء/الحذف | — | الـ UPDATE (الخطوة 1) يرجع 0 صف → بيتجاهل |

> الإلغاء خادمي بس: ما بيوقفش الـ AI فعلًا (مفيش `cancellationToken` في v1). ممكن الـ AI يكمّل ويصرف رموز. وده مكتوب للواجهات: «اتلغى» مش «اتوقف».

### 6.5 رموز خطأ الفحص (`ScanResult.error`)

| `code` | رسالة افتراضية (UX تملك الصياغة النهائية) |
|---|---|
| `ai_timeout` | الفحص أخد وقت أطول من المعتاد. جرّب تاني. |
| `ai_unavailable` | الخدمة مش متاحة دلوقتي. جرّب كمان شوية. |
| `pii_scrub_failed` | مقدرناش نحمي البيانات الحساسة في الرسالة، فما اتفحصتش. |
| `image_unsupported` | الصورة مش واضحة أو مش مدعومة. |
| `internal_error` | حصلت مشكلة عندنا. جرّب تاني. |

## 7. عقد الـ API العام: القرارات التفصيلية

المسارات وأشكال الردود الأساسية زي ما هي في المعمارية (قسم 6). هنا اللي اتقرر فوقها.

### 7.1 قواعد عامة

- كل الاستجابات `application/json; charset=utf-8`. الأخطاء `{ code, message, details?, traceId? }` وبالأكواد في المعمارية.
- `details` للـ `validation_error` فقط: `[{ field, message }]`.
- ملكية المورد: غير المالك يشوف `404 not_found` (لا `403`).
- الـ CORS: origins من `RASID_CORS_ORIGINS` بس.
- حجم الجسم: 64 KiB لكل endpoint، و11 MiB لـ `/api/scans/image`.

### 7.2 Auth

| المسار | القرارات |
|---|---|
| `register` | email صالح وفريد (`409 conflict` لو مكرر)، `displayName` 2–60. الرد 201 `{ user, accessToken, refreshToken, expiresInSeconds }`. `user` = `{ id, email, role, createdAt }` (نفس `me`). `displayName` بيتخزن في `Users.DisplayName` ولا يرجع في ردود v1 (العقد ما بيرجّعوش) |
| `login` | بيانات غلط → `401 unauthorized` برسالة موحدة |
| `refresh` | تدوير. رمز ملغي أو مستخدم قبل كده → `401` وإبطال الجلسات (BD-72) |
| `logout` | بيبطل جلسة الـ refresh الحالية ويحذف جهاز `deviceId` لو اتبعت |
| `me` | `{ id, email, role, createdAt }` |

### 7.3 Scans

| المسار | القرارات |
|---|---|
| `POST /api/scans` | `Text` ≤ 4000، `Link` ≤ 2048، `http/https` فقط، بدون userinfo. `400 validation_error` لو غلط. الرد `202` |
| `POST /api/scans/image` | حقل `file` واحد. `413 file_too_large` / `415 unsupported_media_type` / `422 image_unsupported` **قبل** إنشاء Scan |
| `GET /scans/{id}` | `Pending`: حقول التحليل `null` والقوائم فاضية وagents `Pending`. `Processing`: agents `Running`. `Failed`: `error` معبّى. `Cancelled`: بدون محتوى |
| `GET /scans` | بدون `Cancelled`. ترتيب `createdAt` تنازلي |
| `DELETE /scans/{id}` | `204` |
| `POST /scans/{id}/cancel` | جدول 6.4 |

### 7.4 باقي المسارات

| المسار | القرارات |
|---|---|
| `POST /api/reports` | قسم 8.1 |
| `GET /api/reports/mine` | `Accepted` المستوعب بيختفي. `Rejected` يظهر بالحالة بس |
| `GET /api/alerts` / `{id}` | قسم 13 |
| `POST /api/devices` | الجهاز بنفس الـ token لمستخدم تاني بيتنقل للمستخدم الجديد (`201`) |
| `DELETE /api/users/me/data` | `{ confirmation: true }` مطلوب. الرد `{ deleted:true, deletedCounts:{ scans, reports, devices, sessions } }` |
| `/api/admin/*` | قسم 8 و9 و13 |

### 7.5 Swagger

- وثيقة واحدة للعملاء (`/swagger/v1`)، والـ `/internal/*` بوثيقة منفصلة ما بتظهرش للعملاء (`/swagger/internal`).
- كل endpoint فيه أمثلة ردود حقيقية (الملحق A)، وبتتولد من اختبارات Contract.

### 7.6 Admin (users، audit، model-quality)

| المسار | القرارات |
|---|---|
| `GET /api/admin/users` | Admin. pagination (BD-76)، وفلتر اختياري `role`. الرد `{ id, email, role, status, createdAt }` |
| `PUT /api/admin/users/{id}/role` | Admin. القيم `User\|Reviewer\|Admin`. ممنوع تغيير دور نفسك أو شيل آخر Admin (`409`، BD-89). بيتسجل `role.change`، وبيسري على endpoints الـ Reviewer/Admin فورًا (BD-73) وعلى التوكن عند الـ refresh الجاي |
| `GET /api/admin/audit-logs` | Admin. pagination، وفلتر `action` و`from/to`. الرد `{ id, actorId, action, targetType, targetId, createdAt }` |
| `POST /api/admin/model-quality` | Admin (CHG-01). `201` عند النشر، `400 validation_error` لو الـ JSON مخالف للـ Schema، `409 conflict` لو (`modelVersion`, `testSetVersion`) موجود. التقرير بيتخزن كما هو، وبيتسجل `quality.publish` |
| `GET /api/admin/stats/model-quality` | Admin. حسب BD-83: أحدث `egy`، وإلا أحدث `open`، وإلا `404 model_quality_unavailable`، ومع `?testSet=` صريح |

## 8. البلاغات والمسارات الداخلية

### 8.1 إنشاء البلاغ (`POST /api/reports`)

1. تحقق: بالظبط واحد من `scanId` أو `text`، و`consentGiven=true`.
2. لو `scanId`: لازم يخص المستخدم وحالته `Completed` (وإلا `404`/`409`). مفيش بلاغ مكرر لنفس الفحص (`409`).
   - النص من `Scans.Content` (أو `OcrText` لو صورة). الصورة الأصلية مش بتتحفظ أبدًا.
3. الـ Backend يشغّل **scrub** (patterns الـ DE) على النص. لو فشل أو ملف الـ patterns مش محمّل → `422 pii_scrub_failed` ولا يُحفظ شيء.
4. يُحفظ `CleanedText` + **لقطة AI** من قائمة السماح (AD-28):
   - كما هي: `verdict, category, confidence, sources, agents`.
   - بعد scrub: `summary, reasons, extracted.claims`.
   - تتحذف `phones` و`entities`، و`links` تتقلّص للـ host فقط (D16، من غير PSL).
   - لو البلاغ بنص مباشر: اللقطة `null`.
5. الحالة `PendingReview`، `IngestionState=None`. الرد `201 { id, status, createdAt }`.
6. ما فيش `scanId` أبدًا في ردود الإدارة.

### 8.2 المراجعة (`PUT /api/admin/reports/{id}/review`)

| الحالة | التصرف |
|---|---|
| غير `PendingReview` | `409 conflict` (تحقق بـ `RowVersion`) |
| `Accept` | لازم فئة (BD-63). تتحفظ `Category` و`ReviewedBy/At`. اللقطة تتحذف. `IngestionState=Pending`. الملاحظة بعد scrub |
| `Reject` | يتحذف `CleanedText` و`Category` و`AnalysisSnapshot` و`Note`. يفضل الصف بالحالة والتواريخ فقط (للعرض في «بلاغاتي») |
| كل الحالتين | صف في `ReviewDecisions` (بلا نص) + `AuditLogs: report.review` |

الصلاحية: Reviewer فقط. ما فيش وراثة لـ Admin (BD-70).

### 8.3 المسارات الداخلية (BD-60)

مقيّدة بـ `X-Service-Key = RASID_INTERNAL_SERVICE_KEY` وشبكة Compose، وخارج Swagger العام. المفتاح غلط أو ناقص → `401`.

**`GET /internal/reports/accepted?limit=100`**
- بيرجع `[{ reportId, cleanedText, category }]` للـ `Accepted` اللي `IngestionState=Pending` فقط، بترتيب **FIFO**: تاريخ القبول الداخلي (`ReviewedAt`) ثم `Id`.
- `limit` الافتراضي 100، الأقصى 500. الرد مصفوفة زي القرار 27 (CHG-03: الـ query param).
- هيدر إضافي `X-Pending-Count` بعدد الباقي.
- مفيش `UserId` ولا `ScanId` ولا timestamps.
- الـ consumer بيكرر لحد ما المصفوفة تفضى (لأن الـ outcome بيشيل العنصر).

**`POST /internal/reports/{id}/outcome`**

| الطلب | الشرط | النتيجة |
|---|---|---|
| `Ingested` + `datasetVersion` (إلزامي) | البلاغ `Accepted/Pending` | `204`. يصفّر `UserId` و`ScanId`، يحفظ `DatasetVersion`، `IngestionState=Ingested` |
| `Ingested` مكرر بنفس النسخة | | `204` بلا تغيير |
| `Ingested` بنسخة مختلفة | | `409 conflict` (محتاج إعادة معالجة معلنة) |
| `Ingested` والبلاغ **غير موجود** (اتحذف مع حساب المستخدم) | | `404 not_found` |
| `Discarded` (`datasetVersion` اختياري) | البلاغ `Accepted/Pending` | `204`، ويحذف البلاغ |
| `Discarded` والبلاغ موجود ومش `Accepted/Pending` | | `409 conflict` ولا يُحذف شيء |
| `Discarded` والبلاغ غير موجود | | `204` (الحالة النهائية متحققة) |

- `datasetVersion` غير صالح (مش `[A-Za-z0-9._-]{1,64}`) → `400 validation_error`: الـ consumer يوقف ويبلّغ. **الرفض الدائم** (scrub/تسرب/جودة) = `Discarded`، و**الفشل المؤقت** (مثلًا Qdrant واقع) = لا outcome ويفضل البلاغ للدورة الجاية.

> **سباق حذف الحساب:** لو `rasid-pipelines` عملت upsert في Qdrant والمستخدم حذف حسابه قبل الـ outcome، الـ Backend يرجّع `404` على `Ingested`. **لازم** الـ pipeline يحذف النقطة `UUIDv5(RasidReportNamespace, reportId)` من Qdrant ويسجّل الحدث (مطلوب في ملف الـ DE).

> **نسخة dataset staging (Q-15):** لو الـ DE بيحتفظ بنسخة versioned من النص لإعادة بناء الـ collection، النسخة دي كمان تتمسح في نفس حدث الـ `404`. ترتيب الكتابة عندهم: staging قبل `outcome`، تثبيت بعد `204`، ومسح الاتنين عند `404`. ونص الموافقة (X-05) لازم يوضح إن البلاغ المقبول بيدخل في dataset.

### 8.4 حذف حساب المستخدم (`DELETE /api/users/me/data`)

معاملة واحدة بالترتيب:
1. يلغي ويحذف Jobs وفحوصات المستخدم وملفاتها المؤقتة.
2. يحذف `RefreshTokens` و`Devices`.
3. يحذف بلاغات `PendingReview` و`Rejected` و`Accepted` غير المستوعبة.
4. **لا يمس** `Accepted` المستوعب (اتصفّر منه الـ UserId أصلًا) ولا `ScanTrendFacts` ولا العدادات.
5. يحذف صف `Users`. و`AuditLogs` تفضل (ActorId بلا FK).
6. حماية: لو المستخدم هو **آخر Admin** → `409 conflict` ولا يُحذف شيء.
7. يسجل `AuditLogs: user.delete_data` بـ `ActorId` فقط.

## 9. الاتجاهات

### 9.1 كتابة الحقائق
- **الكاتب:** معاملة الإكمال (قسم 6.3) فقط. صف واحد لكل `Completed`.
- `Day` = تاريخ UTC لـ `CompletedAt`. `Category` null فقط مع `Unsure`.
- `Domain` من PSL (BD-52).

### 9.2 تجميع الـ DE
- يقرأ `ScanTrendFacts` ويعيد بناء اليوم: `DELETE + INSERT` داخل **معاملة واحدة لليوم تغطي الجدولين** (BD-59؛ الفشل = rollback للاتنين). الـ DB على `READ_COMMITTED_SNAPSHOT` فالقارئ ما بيتحجزش (BD-58).
- **قواعد التجميع** (تفصيلها في ملف الـ DE):
  - `TrendDailyCategoryCounts`: كل `Completed`، مجمّعة بـ (Day, Category) ومعاها صف `Category=NULL` لغير المصنف.
  - `TrendDailyDomainCounts`: `Verdict ∈ {Suspicious, Dangerous}` و`Domain` مش null ومش في قائمة shorteners.

### 9.3 `GET /api/admin/stats/trends` (Reviewer)

```text
byCategory        = SUM(Count) GROUP BY Category  WHERE Category IS NOT NULL
unclassifiedCount = SUM(Count) WHERE Category IS NULL
byDay             = SUM(Count) GROUP BY Day      (من نفس جدول الفئات)
topDomains        = SUM(Count) GROUP BY Domain HAVING SUM(Count) >= k  ORDER BY SUM DESC TOP 10
```

- **المصالحة مضمونة بالبناء:** `Σ byCategory + unclassifiedCount = Σ byDay`، لأن الثلاثة من نفس الجدول.
- `byDay` فيها الأيام اللي ليها بيانات بس (D40)، و`from` أو `to` الناقص بيتحسب من التاني بفترة 30 يوم (D41).
- `from/to` شاملين، UTC، حد أقصى 366 يوم، والافتراضي آخر 30 يوم، وإلا `400`.
- الـ Backend بيقرأ التجميعات فقط ولا يعدّل facts.
- ما فيش بيانات حتى الآن → قوائم فاضية وأصفار.

## 10. التكامل مع `rasid-ai` (IC-01 بالقيم النهائية)

### 10.1 الطلبات

| المسار | الطلب |
|---|---|
| `POST /v1/analyze/text` | `{ "content": "..." }` |
| `POST /v1/analyze/link` | `{ "url": "..." }` |
| `POST /v1/analyze/image` | `multipart/form-data` حقل `file` |
| `GET /v1/health` | بدون جسم |

**الهيدرات:** `X-Service-Key` (إلزامي) · `X-Request-Id` (GUID) · `Content-Type`/`Accept: application/json`.
القاعدة: ما فيش `scanId` ولا `userId` ولا أي هوية في أي طلب للـ AI.

### 10.2 المهل والمحاولات

| | نص/رابط | صورة |
|---|---|---|
| Deadline الفحص | 28s | 85s |
| مهلة HTTP | 25s | 80s |
| ميزانية الـ AI الداخلية (مطلوبة من DS) | ≤ 20s | ≤ 70s |
| إعادة محاولة | مرة، لو المتبقي ≥ 10s | مرة، لو المتبقي ≥ 30s |

**بوابة قياس:** DS يسلّم latency p50/p95 للنص والرابط والصورة على الـ VPS المقصود. لو p95 للنص أكتر من 20s، الحل `CHG` يرفع حد الـ polling (مثلًا 45s)، **مش** تضييق المنطق.

### 10.3 التحقق من الرد (BD-24)

الـ Backend يرفض ويعتبر `internal_error` (بدون retry) لو:
- `verdict` أو `category` أو `agents.*` خارج القيم المسموحة.
- `confidence` خارج `[0,1]`.
- `category=null` مع `verdict ≠ Unsure`.
- `sources[].type` خارج `ThreatFeed|FactCheck|KnowledgeBase|UserReports|ModelAnalysis`.
- `sources[].url` مخالف لـ BD-33: غير مطلق أو مش `http/https`، أو `null` في `ThreatFeed`، أو مش `null` في `ModelAnalysis` و`UserReports`.
- تجاوز حدود BD-27.
- `ocrText` مش null على `/text` أو `/link`.

### 10.4 خريطة الأخطاء

| الـ AI يرد | الـ Backend يعمل |
|---|---|
| `200` صالح | `Completed` (حتى لو وكيل `Failed` أو الحكم `Unsure`) |
| `400 validation_error` | `Failed: internal_error` (خطأ في كودنا) |
| `401 unauthorized` | `Failed: internal_error` + تنبيه تشغيلي (مفتاح غلط). لا retry |
| `413 file_too_large` / `415` / `422 image_unsupported` | `Failed` بنفس الكود (دفاع إضافي، المفروض اتمسك قبل كده) |
| `422 pii_scrub_failed` | `Failed: pii_scrub_failed` بدون retry |
| `429 rate_limited` / `503 ai_unavailable` / خطأ اتصال | retry مرة حسب 10.2، ثم `Failed: ai_unavailable` |
| `504 ai_timeout` / تجاوز المهلة | `Failed: ai_timeout` بدون retry |
| `500` / رد مش JSON / schema غلط | `Failed: internal_error` |

فشل الـ AI مش بيرجع كـ `5xx` للعميل: بيظهر في `ScanResult.status=Failed`.

### 10.5 الصور
الـ Backend بعد التحقق بيحفظ الملف في `api-tmp` باسم GUID عشوائي، وبيمرره للـ AI بـ streaming من الملف، ويحذفه بعد النجاح أو الفشل أو الإلغاء. الـ AI ما بيخزنش صورة.

## 11. التكامل مع Data Engineer

| الموضوع | اتفاق الـ Backend |
|---|---|
| البلاغات المقبولة | قسم 8.3 |
| الاتجاهات | قسم 9، وlogin `rasid_pipelines` من قسم 5.3 |
| **PII patterns** | الـ DE يسلّم `contracts/pii/patterns.json` و`cases.json`. **بلا حقل `flags`** (`(?i)` المضمّن فقط) وبلا `unify_alef_forms` (توحيد الألف داخل الـ regex نفسها). الـ Backend يحمّلهم عند البدء ويسجّل `patternsVersion`. لو الملف ناقص → الـ API يرفض يبدأ في الإنتاج التفاصيل (الـ schema والـ placeholders والتطبيع والدمج) في 12.1 وBD-90..93. |
| **parity** | CI يشغّل نفس `cases.json` على .NET وPython ويقارن النتايج حرفيًا (الكشف على النص المطبّع، والاستبدال على الأصلي) المرجع الأمر `pii-cases --json` (BD-91). |
| `embeddings.json` | mounted read-only من `config/embeddings.json` |
| Dockerfiles | الـ DE يسلّم Dockerfile وhealthcheck للـ pipelines وPostgreSQL، وإعداد Qdrant بإصدار مثبّت، و`rasid-kb-init`. Backend 2 يضيفهم في Compose |
| فحص manifests | CI يشغّل `verify-manifests --manifests-only` (بنية الـ manifests، ثبات النسخ، عدم تكرار hash، وجود digest تقرير التسرب). فحص المحتوى `verify-data` عند الـ DE على جهاز فيه البيانات، والـ digest بيتثبّت في Git |
| شبكة | `rasid-pipelines` يوصل `rasid-api:8080` و`rasid-db:1433` و`rasid-qdrant` و`rasid-pipelines-db` فقط، بلا egress عام (BD-86) |
| Test Sets | mount منفصل `:ro`، وتجميدها بخطوة معزولة (القرار 34) |
| مواعيد التجميع | قسم B.3 في ملف الطلبات |

## 12. الأمن والخصوصية والتشغيل

### 12.1 الـ scrub على .NET (`IScrubber`)
- يقرأ الأنماط من `patterns.json`. **التطبيع للكشف فقط** (بالترتيب ده بالظبط: `digits_to_ascii` ثم `strip_diacritics` ثم `strip_tatweel` ثم `strip_invisible_marks` (BD-95). الأرقام: عربية-هندية وفارسية → ASCII، BD-92. توحيد الألف مش خطوة تطبيع، بيتعمل جوه الـ regex بـ `[اأإآ]`): الـ regex بتشتغل على النص المطبّع، والاستبدال بيتم على **النص الأصلي** عبر offset map (فهرس مطبّع → فهرس أصلي). الـ offset map **إلزامي في v1**، لأن الرجوع للنص المطبّع بيغيّر النص الرايح للـ LLM والـ embeddings، وده ما ينفعش غير بـ `CHG` وموافقة الفريق.
- placeholders ثابتة، واحد لكل pattern، من غير ترقيم ولا mapping بيتحفظ: `[EMAIL]` `[PHONE]` `[ID]` `[ACCOUNT]` `[CARD]` `[ADDRESS]` `[TOKEN]` `[SECRET]`. **القايمة مغلقة في v1** (BD-94). **كل أرقام التليفون بتتخفي في v1** (نصّاب أو ضحية).
- fail-closed: أي استثناء أو عدم تحميل = `pii_scrub_failed`.
- `Regex` بـ `RegexOptions.NonBacktracking` (يمنع ReDoS). ومعناه إن `patterns.json` لازم تفضل في **المجموعة المدعومة**: بدون lookahead/lookbehind، backreferences، atomic groups، conditionals، balancing groups، possessive quantifiers (REQ-DE-02). parity في CI هو الحكم، وأي pattern يحتاج ميزة ممنوعة = `CHG`.
- `patterns.json` = `{ version, normalization[], patterns[{ id, regex, replacement }] }`. بلا `flags` (إلا `(?i)` المضمّن). الـ Backend بيتحقق عند التحميل إن `normalization` هي الخطوات التلاتة بنفس الترتيب، وإن كل pattern فيه `id` و`regex` و`replacement` من القايمة المسموحة، ويفشل لو لأ. و`cases.json`: كل حالة `{ id, input, expected, patternIds }` والمقارنة حرفية.
- تداخل المطابقات: دمج متعدّي وplaceholder أول مطابقة (BD-90). المطابقات بطول صفر ممنوعة تحميلًا وتشغيلًا (BD-93).
- **Partial Redaction Guard** (تفصيله في 3.9): قطع جزئي لقيمة حساسة بعد نمط `_labeled` = `ScrubFailedException`.
- **إصدار الأنماط:** `patternsVersion = 1.2.0`. أي تغيير في pattern = version bump وتحديث اختبارات .NET في نفس الـ PR. `address_labeled` لنهاية السطر، و`id_labeled` فيها «الرقم القومي» و«رقم قومي» (الرقم القومي من غير label = known gap).
- العدّ بوحدات UTF-16 في Python و.NET.
- الـ regex في **المجموعة المشتركة** بين Python `re` و.NET `NonBacktracking`: ممنوع `\d` و`\s` و`\w` (نطاقات صريحة زي `[0-9٠-٩۰-۹]`)، و`\p{...}` و`\Z`، و`$` و`\b` على نص متعدد الأسطر، والـ named groups بصيغة Python، وأي flags غير `(?i)`. اختبارات ReDoS إلزامية.
- ممنوع تسجيل النص الداخل أو الخارج أو أي match في اللوج. المسموح `patternsVersion` و`errorCode` بس.
- ده تخفيف مش ضمان: الـ UX يكتب الحد المتبقي.

### 12.2 الحماية
- كلمات السر: `PasswordHasher`. أسرار البيئة بس.
- headers: `X-Content-Type-Options: nosniff`، `Cache-Control: no-store` على ردود الفحوصات، `Referrer-Policy: no-referrer`. وHSTS على الـ VPS خلف TLS.
- TLS: يتنهي على الـ VPS بـ reverse proxy (مقترح Caddy كـ profile `edge`)، والخدمات الداخلية HTTP داخل الشبكة (قسم 17: X-06).
- الـ rate limiting بيستخدم `Microsoft.AspNetCore.RateLimiting` وبيرجع جسم الخطأ العام.

### 12.3 السجلات والتدقيق (BD-84)
- Serilog، حقول مسموحة: `traceId, route, status, durationMs, userRole, scanStatus, errorCode, patternsVersion`.
- **ممنوع** في أي log: `Content`، `OcrText`، نص بلاغ، رمز، مفتاح، جسم الطلب. Request body logging مقفول. EF `EnableSensitiveDataLogging=false`.
- `AuditLogs`: `role.change` · `report.review` · `alert.create` · `alert.delete` · `quality.publish` · `user.delete_data` · `auth.refresh_reuse` · `service.key_failed` (بدون المفتاح).
- كل خطأ `5xx` بيرجع `traceId` وبيتسجل بالتفاصيل داخليًا.

### 12.4 Health والمراقبة
- `/health/live` (العملية شغالة) و`/health/ready` (DB متصلة والـ migrations مطبقة).
- `AiHealthProbe` يسجّل حالة الـ AI في اللوج فقط.

## 13. التنبيهات والإشعارات

| الموضوع | القرار |
|---|---|
| الإنشاء | `POST /api/admin/alerts` (Reviewer): `title` 3–120، `description` ≤ 2000، `startsAt` الافتراضي الآن، `endsAt ≥ startsAt` |
| القائمة العامة | النشط فقط، ترتيب `startsAt` تنازلي |
| `GET /{id}` | أي تنبيه منشور (حتى المنتهي) |
| الحذف | `DELETE /api/admin/alerts/{id}` (CHG-02) soft delete + `alert.delete` في التدقيق |
| الإرسال | `AlertPublisher` كل دقيقة: التنبيهات `startsAt ≤ الآن` و`PushSentAt IS NULL` و`DeletedAt IS NULL` |
| الإرسال الفعلي | `FirebaseAdmin`، دفعات 500، payload: `title` + `data: { type:"alert", alertId }` |
| التوكنات | `UNREGISTERED`/`INVALID_ARGUMENT` → تتحذف من `Devices` |
| التبعيات | Firebase project وservice account (X-04)، و`google-services.json` عند Flutter |

## 14. الإعدادات والمتغيرات (`.env.example`)

| المتغير | الاستخدام / القيمة الابتدائية |
|---|---|
| `RASID_SQL_CONNECTION` | اتصال التطبيق بـ `rasid-db` |
| `RASID_PIPELINES_SQL_CONNECTION` | اتصال الـ DE بـ login `rasid_pipelines` |
| `RASID_JWT_SIGNING_KEY` / `_ISSUER` / `_AUDIENCE` | ≥ 32 بايت |
| `RASID_ACCESS_TOKEN_MINUTES` / `RASID_REFRESH_TOKEN_DAYS` | 15 / 30 |
| `RASID_AI_BASE_URL` | `http://rasid-ai:8000` |
| `RASID_AI_SERVICE_KEY` | api → ai |
| `RASID_INTERNAL_SERVICE_KEY` | pipelines → api |
| `RASID_TREND_HMAC_KEYS` / `RASID_TREND_HMAC_CURRENT` | سر لكل إصدار، والإصدار الحالي |
| `RASID_TRENDS_MIN_K` | 5 |
| `RASID_PII_PATTERNS_PATH` / `RASID_PII_CASES_PATH` | مسار ملفات الـ DE |
| `Image__MaxBytes` / `Image__MaxDimension` / `Image__MaxPixels` | 10485760 / 4096 / 16000000 (على MonsterASP: ‏`Image__MaxBytes=4194304`) |
| `RASID_TEMP_DIR` / `RASID_TEMP_TTL_MINUTES` | `/app/tmp` في Docker (D28)، ومن غيره فولدر `rasid-tmp` تحت temp النظام / 15 |
| `RASID_SCAN_DEADLINE_TEXT_S` / `_IMAGE_S` | 28 / 85 |
| `RASID_AI_TIMEOUT_TEXT_S` / `_IMAGE_S` | 25 / 80 |
| `RASID_JOB_LEASE_S` / `_HEARTBEAT_S` / `_MAX_ATTEMPTS` | 30 / 10 / 2 |
| `RASID_WORKER_CONCURRENCY_TEXT` / `_IMAGE` | 2 / 1 |
| `RASID_CORS_ORIGINS` | قايمة origins |
| `RASID_FCM_PROJECT_ID` / `RASID_FCM_CREDENTIALS_PATH` | Firebase |
| `RASID_SEED_ADMIN_EMAIL` / `RASID_SEED_ADMIN_PASSWORD` | تطوير/عرض فقط |
| `RASID_DATA_DIR` | `/data` |
| `RASID_API_BASE_URL` | `http://rasid-api:8080` (لـ pipelines) |
| `RASID_QDRANT_URL` | `http://rasid-qdrant:6333` (ai + pipelines) |
| `RASID_FACTCHECK_API_KEY` / `RASID_URLHAUS_AUTH_KEY` / `RASID_THREATFEED_DIR` | لـ `rasid-ai`، حسب قرار X-02 |
| `PREFECT_API_DATABASE_CONNECTION_URL` / `POSTGRES_USER` / `POSTGRES_PASSWORD` / `POSTGRES_DB` | لـ Prefect وPostgreSQL (DE) لو شغّال |
| `HF_HOME` | `/models` (volume `rasid-models` read-only) |
| `RASID_LLM_PROVIDER` / `_MODEL` / `_API_KEY` / `_TOKEN_BUDGET` / `_MAX_RETRIES` | تتحقن لـ `rasid-ai` فقط، **مش** لـ `rasid-api` |
| `MSSQL_PID` / `MSSQL_MEMORY_LIMIT_MB` / `MSSQL_SA_PASSWORD` | قسم 4.2 |

القيم السرية في `.env` المحلي أو أسرار البيئة. `.env.example` فيه أسماء بس. مفيش `.env` في Git.

## 15. الاختبار وبوابات الـ CI

### 15.1 الطبقات
- **Unit:** state machine، حساب HMAC، الـ scrubber، validators، خريطة الأخطاء، حساب الاتجاهات.
- **Integration (Testcontainers.MsSql + WireMock للـ AI):** تتشغل على SQL Server حقيقي.
- **Contract:** JSON Schema لرد الـ AI، وsnapshot لـ OpenAPI، وPII parity.
- **E2E:** سكربت واحد: تسجيل → فحص → polling → بلاغ → مراجعة → outcome → اتجاهات.

### 15.2 سيناريوهات إلزامية (من الملحق B في المعمارية)

| السيناريو | نوع الاختبار |
|---|---|
| claim مزدوج بين Workers متوازيين ما يحصلش | Integration (تزامن) |
| restart للمنفذ: Job يتسترد أو يفشل بعد المحاولات/المهلة، ولا نتيجة ثانية | Integration |
| نتيجة متأخرة بعد `Cancelled` أو حذف: ما تكتبش شيء | Integration |
| إكمال مكرر لنفس الـ scan: ledger يمنع fact تاني | Integration |
| فشل المعاملة في نص الإكمال: لا `Completed` ولا ledger ولا fact | Integration |
| Deadline: فحص عالق → `Failed ai_timeout` | Integration |
| فشل وكيل واحد: `Completed` | Contract (WireMock) |
| رد OCR الفاضي (`confidence=0`، كل الوكلاء `Skipped`): `Completed` | Contract (WireMock) |
| `429/503` ثم نجاح: retry مرة واحدة | Integration |
| رد AI غلط schema → `internal_error` | Unit/Contract |
| إنشاء بلاغ بـ `scanId` أو `text`: لقطة وscrub صح، ولا `scanId` في ردود الإدارة | Integration |
| `Reject` يحذف النص واللقطة. `Accept` يحذف اللقطة | Integration |
| `outcome`: idempotent و`409` للنسخة المختلفة و`404` للمحذوف | Integration |
| حذف الحساب: بيحذف غير المستوعب ويبقي المستوعب بلا هوية، ويمنع آخر Admin | Integration |
| صلاحيات SQL: `rasid_pipelines` يفشل خارج حدوده | Integration (SQL) |
| الصلاحيات: كل endpoint × كل دور (مصفوفة اختبار مولّدة) | Integration |
| 413/415/422 للصور قبل إنشاء Scan | Integration |
| الـ logs ما فيهاش محتوى (اختبار على sink في الذاكرة) | Unit |

### 15.3 بوابات الـ CI (Backend 2)
1. `dotnet build` + كل الاختبارات.
2. تطبيق migrations على SQL Server فاضي.
3. **OpenAPI snapshot diff:** تغيير من غير رفع `info.version` يفشل البناء.
4. **PII parity** (.NET vs Python على `cases.json`)، ومرجع Python بالأمر `pii-cases --json` (BD-91).
5. **فحص manifests:** `verify-manifests --manifests-only` (من DE): بنية + ثبات النسخ + عدم تكرار hash + وجود digest التسرب. فحص المحتوى (`verify-data`) عند الـ DE، وdigest تقريره في Git (بند إلزامي في تعريف الإنجاز).
6. فحص ثغرات الحزم (`dotnet list package --vulnerable`).
7. فحص أسرار (لا مفاتيح في Git).

## 16. طلبات تغيير العقد (CHG)

كل واحد منهم محتاج إبلاغ الكل قبل الدمج. الأول هو الأهم.

| ID | التغيير | السبب | مين يتأثر |
|---|---|---|---|
| CHG-01 | **جديد:** `POST /api/admin/model-quality` (Admin، JSON حسب Schema) | العقد بيعرض التقرير بس ومفيش طريقة تنشره | DS، React 2 |
| CHG-02 | **جديد:** `DELETE /api/admin/alerts/{id}` (Reviewer) | تنبيه غلط (معلومة خاطئة) مفيش طريقة تشيله | React 2، UX |
| CHG-03 | `GET /internal/reports/accepted?limit=` + `X-Pending-Count` | حد أقصى للنقل | DE |
| CHG-04 | `/health/live` و`/health/ready` (خارج `/api` وSwagger) | Compose healthchecks | B2 |
| CHG-05 | توضيح: `agents` أثناء `Pending` كلها `Pending` وأثناء `Processing` كلها `Running` (مفيش progress حقيقي) | مثال المعمارية بيوحي بـ progress لكن استدعاء الـ AI متزامن واحد | UX، React، Flutter |
| CHG-06 | تعريف `extracted` (مصفوفات نصوص) وحدود الأطوال | العقد سايبه مفتوح | DS، UX |
| CHG-07 | إضافة `reportSchemaVersion: 1` لـ `ModelQualityReport` | H-07، يسمح بالتطور | DS، React 2 |
| CHG-08 | استخدام `pii_scrub_failed (422)` أيضًا على `POST /api/reports` | نفس المبدأ fail-closed | React، Flutter |
| CHG-09 | `GET /api/admin/stats/model-quality?testSet=open\|egy` (من غير `testSet`: أحدث `egy`، وإلا أحدث `open`، وإلا `404 model_quality_unavailable`) + حقل `testSetName` في التقرير + فرادة (`modelVersion`, `testSetVersion`) | عندنا `test_open` و`test_egy` والعقد كان فيه `testSetVersion` واحدة، و`test_egy` مش متاح قبل TD-DE-02 | DS، React 2 |
| CHG-11 | تشديد عقد `Source` في `rasid-ai`: ‏`additionalProperties: false`، وعنوان `UserReports` ثابت «بلاغات مستخدمين مجهولي الهوية تمت مراجعتها» و`url = null`. مفيش تغيير في API الـ Backend، وهو بيعرض العنوان المترجم من عنده (PR #169) | تثبيت شكل المصدر العام وعنوان البلاغات (C-DE-14). معتمد من Backend وDE | DS، DE |

### 16.1 ثغرات في العقد **مش** هتتضاف في v1 (قرارات صريحة)

| الثغرة | القرار |
|---|---|
| لا نسيت/تغيير كلمة السر | خارج v1. لو اتطلب: endpoint + قناة إرسال بريد (لسه مفيش) |
| لا تعطيل مستخدم | عمود `Status` موجود وقيمته دايمًا `Active` في v1 |
| لا تعديل تنبيه | الحذف (CHG-02) + إنشاء جديد |
| لا تأكيد بريد إلكتروني | خارج v1. التسجيل بدون تحقق (احتمال حسابات وهمية، مقبول للعرض) |
| لا تحديث الملف الشخصي | خارج v1 |

## 17. قرارات تحتاج طرف خارجي (X)

| ID | السؤال | مين | بيعطّل إيه |
|---|---|---|---|
| X-01 | مزود LLM والنموذج، مع مراجعة الاحتفاظ والتدريب | DS + الفريق | تفعيل `rasid-ai` الحقيقي |
| X-02 | مزودو Threat Feeds وFact Check، ومين بيملك بيانات القوائم. ميل DS وDE: **(ب)** تنزيل القوائم دوريًا بالـ DE وقراءتها محليًا بـ `rasid-ai` (خصوصية وlatency أحسن)، مع مراجعة تراخيصها وتوضيح إن AD-41 للنصوص مش للقوائم | الفريق + DS + DE | وكيلا linkChecker وfactResearcher. بدونه أغلب الروابط `Unsure` |
| X-03 | شراء الـ VPS وميزانيته | الفريق | العرض الجماعي |
| X-04 | مين بينشئ Firebase project وservice account | Flutter + B2 | الـ Push |
| X-05 | نص إفصاح المزود الخارجي وموافقة البلاغ وحدود الـ scrub | UX/UI + الفريق | شاشات التسجيل والبلاغ |
| X-06 | دومين وTLS للعرض على الـ VPS | الفريق | Flutter على جهاز حقيقي |
| X-07 | بروتوكول `test_egy` وموافقات التصنيف | DE | التقييم النهائي |
| X-08 | تراخيص datasets المرشحة | DE | بناء المعرفة |
| X-09 | موعد التسليم النهائي وجدول زمني | الفريق | كل التقديرات |
| X-10 | تأكيد فصل Reviewer/Admin (BD-70) | الفريق | واجهة React 2 |
| X-11 | ترخيص مكتبة قراءة الصور ومكتبة PSL | B1 | BD-41/52 |
| X-12 | اعتماد H-04 وH-07 (وH-02/H-03 من جهتنا) رسميًا من الفريق. التنفيذ بيبني الواجهات قبلها لكن التفعيل بعدها | الفريق | تفعيل مسارات البلاغات والاتجاهات |
| X-13 | ✅ **معتمد (2026-12-26):** `C-DE-01..07` وBD-90..95 و`patternsVersion 1.2.0` (PR #163). Backend: Mohamed (2026-12-26)، وDE: Ali Ahmed Farag (2026-12-26)، وDS: Amr Nabil (2026-12-26). ما بيشملش X-12 ولا H-01 ولا Production Readiness | الفريق + DE + Backend | مقفول |

## 18. خطة البناء

القاعدة: **شريحة رأسية بدري.** الواجهات والـ UX محتاجين API شغال بردود حقيقية من أول يوم، فبنبدأ بـ **AI stub** و**Swagger بأمثلة**، مش بالتفاصيل.

### Phase 0 — أساس (قبل أي حاجة)

| ID | المالك | المهمة | يعتمد على |
|---|---|---|---|
| BE-T-001 | B1 | اجتماع حسم: اعتماد BD وCHG وX-10 وX-12 | — |
| BE-T-002 | B2 | هيكل المستودع و`.gitattributes` و`.env.example` و`docker-compose` أولي (db + api فاضي) | 001 |
| BE-T-003 | B1 | هيكل الحل (4 مشاريع) + Swagger فاضي + أنواع الأخطاء الموحدة | 001 |
| BE-T-004 | B2 | **AI stub** (WireMock أو خدمة صغيرة): ردود Safe/Suspicious/Dangerous/Unsure/Failed بنفس عقد 10 | 001 |
| BE-T-005 | B1 | ملف الأمثلة (الملحق A) ونشره للـ UX والفرونت | 003 |

### Phase 1 — الشريحة الأساسية (مع stub)

| ID | المالك | المهمة | يعتمد على |
|---|---|---|---|
| BE-T-010 | B1 | migrations: Users، RefreshTokens، Scans، ScanResults، Evidence، ScanJobs | 003 |
| BE-T-011 | B1 | Auth كامل (register/login/refresh/logout/me) + Permissions matrix | 010 |
| BE-T-012 | B1 | `POST /api/scans` للنص والرابط + validation + `GET` + `GET list` + `DELETE` | 010، 011 |
| BE-T-013 | B2 | `ScanWorker`: claim/lease/heartbeat/retry/deadline/sweeper | 010 |
| BE-T-014 | B2 | `AiGateway` + خريطة الأخطاء + تحقق الرد (قسم 10) على الـ stub | 004 |
| BE-T-015 | B2 | معاملة الإكمال (Scans + ScanResults + Evidence + Job). الـ Ledger وScanTrendFacts يتضافوا بعد BE-T-020 | 013 |
| BE-T-016 | B1 | الإلغاء `POST /scans/{id}/cancel` وحالات السباق | 012، 013 |

**نقطة تسليم M1:** Flutter وReact يقدروا يسجلوا، يفحصوا نص/رابط، يعملوا polling ويشوفوا نتيجة (من الـ stub).

### Phase 2 — الصور والـ AI الحقيقي

| ID | المالك | المهمة | يعتمد على |
|---|---|---|---|
| BE-T-020 | B1 | migrations: ScanTrendFacts، جداول التجميع (DDL قسم 5.4)، Ledger، login `rasid_pipelines`، و`00-rcsi.sql`. **وبعدها B2 يكمّل BE-T-015 بالـ Ledger والـ facts** | 010 |
| BE-T-021 | B1 | `POST /api/scans/image` + `ImageInspector` (magic bytes، header، حدود) + temp storage | 012 |
| BE-T-022 | B2 | worker الصور (stream من الملف) + scavenger | 013، 021 |
| BE-T-023 | B2 | دمج `rasid-ai` الحقيقي بدل الـ stub + اختبار contract | DS يسلّم الخدمة |
| BE-T-024 | B2 | rate limiting (BD-16) + الكاش اختياري (P2) | 012 |

### Phase 3 — البلاغات والـ DE

| ID | المالك | المهمة | يعتمد على |
|---|---|---|---|
| BE-T-030 | B1 | `IScrubber` + تحميل patterns + parity tests | ملفات DE |
| BE-T-031 | B1 | `POST /api/reports` + `GET /reports/mine` + اللقطة | 030، 012 |
| BE-T-032 | B1 | Admin reports (list/detail/review) + ReviewDecisions + Audit | 031 |
| BE-T-033 | B1 | `/internal/reports/*` + `X-Service-Key` + ترتيب FIFO + `400/404/409` حسب 8.3 | 031 |
| BE-T-034 | B1 | `DELETE /api/users/me/data` + حماية آخر Admin | 031 |

### Phase 4 — الاتجاهات والإدارة والتنبيهات

| ID | المالك | المهمة | يعتمد على |
|---|---|---|---|
| BE-T-040 | B2 | `GET /admin/stats/trends` (من التجميعات فقط + k) | 020، DE aggregates |
| BE-T-041 | B2 | Admin users/role + audit-logs endpoints | 011 |
| BE-T-042 | B2 | ModelQualityReports + `POST/GET` (CHG-01) + JSON Schema validation | schema من DS |
| BE-T-043 | B2 | Alerts (create/list/get/delete) + `AlertPublisher` + FCM + Devices | X-04 |

### Phase 5 — تحصين وتشغيل

| ID | المالك | المهمة | يعتمد على |
|---|---|---|---|
| BE-T-050 | B2 | CI gates (قسم 15.3) | 002 |
| BE-T-051 | B1+B2 | سيناريوهات الاختبار الإلزامية (15.2) | كل ما فات |
| BE-T-052 | B2 | Compose الكامل: الشبكات (BD-86)، `rasid-kb-init`، volume النماذج، `rasid-pipelines` + runbook + قاعدة `DOCKER-USER` | تسليمات DE وDS |
| BE-T-053 | B2 | اختبار حمل صغير وقياس latency وذاكرة الـ VPS (BD-06) | 023 |
| BE-T-054 | B1 | مراجعة أمان: logs، صلاحيات، headers، أسرار | 051 |

> مفيش تواريخ هنا (X-09). الأولوية لـ **Phase 0 و1** عشان باقي الفريق يتحرك.

## 19. المخاطر

| # | الخطر | الأثر | التخفيف |
|---|---|---|---|
| 1 | مفيش كود لسه، وملف `task` للـ DE ما اتراجعش | تأخير | Phase 0/1 فورًا، وشريحة رأسية |
| 2 | مهلة 30s ضيقة على LLM + Fact Check + CPU | فحوص Failed كتير | قياس بدري، وحد الـ polling قابل للرفع بـ CHG |
| 3 | VPS 8 GB | انهيار أو تأخر | BD-06: e5-small، وقياس قبل اعتماد bge-m3 |
| 4 | الـ scrub يضعف إشارات النصب (أرقام/أسماء) | جودة أقل | ablation عند DS، والـ parity |
| 5 | حمل Backend 2 كبير (Worker، Compose، CI، Push، Admin) | عنق زجاجة | Backend 1 يشيل Dockerfile وCI الأساسي لو اتأخر |
| 6 | الإلغاء ما بيوقفش الـ AI فعلًا | تكلفة رموز | موثّق ومقبول، وتحسين لاحقًا بعقد تعاوني |
| 7 | Firebase يعتمد على حساب خارجي | تأخير الـ Push | X-04 بدري |
| 8 | حسابات وهمية (بدون تأكيد بريد) | إساءة | rate limits، وقبول للعرض |
| 9 | `linkChecker` بدون محتوى الصفحة وبدون Threat Feeds | أغلب الروابط `Unsure` | حسم X-02 (خيار ب) |

## 20. تعريف الإنجاز للـ Backend

- كل endpoint عام له مستهلك وصلاحية وschema وأمثلة، وSwagger مطابق.
- مسار كامل شغال: تسجيل → فحص (نص/رابط/صورة) → polling → نتيجة → بلاغ → مراجعة → outcome → اتجاهات.
- الإلغاء والحذف وإعادة التشغيل وفشل المزود كلها متغطية باختبارات.
- لا محتوى ولا أسرار في أي log.
- `rasid_pipelines` يفشل خارج حدوده (اختبار).
- PII parity و`verify-manifests --manifests-only` وOpenAPI snapshot بيعدّوا في CI، وdigest `verify-data` مثبّت في Git.
- Compose بيشغّل كل الخدمات، وmigrations بتتطبق من صفر.
- latency وذاكرة الـ VPS مقاسين، وقيم BD الابتدائية اتأكدت أو اتغيّرت بـ CHG.
- القرارات المعلّقة (X-01..X-12) اتحسمت، والـ `CHG-01..09` اتبلّغت لكل التراكات واتحدّثت في المعمارية.

---

## ملحق A — أمثلة ردود (للـ UX والواجهات)

**`202` بعد `POST /api/scans`**
```json
{ "id": "7d1c9b3e-5a0e-4a53-9a77-0f3a1f0b6c11", "status": "Pending", "inputType": "Text", "createdAt": "2026-11-04T10:00:00Z" }
```

**`GET /api/scans/{id}` — Processing**
```json
{
  "id": "7d1c9b3e-5a0e-4a53-9a77-0f3a1f0b6c11", "status": "Processing", "inputType": "Text",
  "verdict": null, "category": null, "confidence": null, "summary": null,
  "reasons": [], "sources": [], "extracted": null,
  "agents": { "messageAnalyzer": "Running", "linkChecker": "Running", "factResearcher": "Running", "verdictWriter": "Running" },
  "error": null, "createdAt": "2026-11-04T10:00:00Z"
}
```

**Completed — Dangerous**
```json
{
  "id": "7d1c9b3e-...", "status": "Completed", "inputType": "Text",
  "verdict": "Dangerous", "category": "Scam", "confidence": 0.93,
  "summary": "الرسالة دي شبه نصب. متدوسش على اللينك.",
  "reasons": ["اللينك بيقلّد اسم محفظة إلكترونية.", "الرسالة بتستعجلك تدخل بياناتك."],
  "sources": [
    { "type": "ThreatFeed", "title": "قائمة تصيّد", "url": "https://example.org/feed" },
    { "type": "ModelAnalysis", "title": "تحليل النظام", "url": null }
  ],
  "extracted": { "claims": ["ربحت جايزة"], "links": ["http://fake-wallet.example/win"], "phones": [], "entities": [] },
  "agents": { "messageAnalyzer": "Succeeded", "linkChecker": "Succeeded", "factResearcher": "Succeeded", "verdictWriter": "Succeeded" },
  "error": null, "createdAt": "2026-11-04T10:00:00Z"
}
```

**Completed — Unsure (الأدلة ضعيفة)**
```json
{
  "id": "...", "status": "Completed", "inputType": "Image",
  "verdict": "Unsure", "category": null, "confidence": 0.31,
  "summary": "مفيش أدلة كفاية نحكم بيها. اتأكد من المصدر.",
  "reasons": ["مفيش تحقق سابق من الادعاء ده."],
  "sources": [ { "type": "KnowledgeBase", "title": "مصدر من قاعدة المعرفة", "url": null }, { "type": "ModelAnalysis", "title": "تحليل النظام", "url": null } ],
  "extracted": { "claims": [], "links": [], "phones": [], "entities": [] },
  "agents": { "messageAnalyzer": "Succeeded", "linkChecker": "Skipped", "factResearcher": "Failed", "verdictWriter": "Succeeded" },
  "error": null, "createdAt": "2026-11-04T10:05:00Z"
}
```

**Failed**
```json
{
  "id": "...", "status": "Failed", "inputType": "Link",
  "verdict": null, "category": null, "confidence": null, "summary": null,
  "reasons": [], "sources": [], "extracted": null,
  "agents": { "messageAnalyzer": "Pending", "linkChecker": "Pending", "factResearcher": "Pending", "verdictWriter": "Pending" },
  "error": { "code": "ai_timeout", "message": "الفحص أخد وقت أطول من المعتاد. جرّب تاني." },
  "createdAt": "2026-11-04T10:10:00Z"
}
```

**خطأ عام**
```json
{ "code": "validation_error", "message": "المدخلات غير صالحة.", "details": [ { "field": "content", "message": "مطلوب" } ], "traceId": "00-4bf92f3577b34da6a3ce929d0e0e4736-00f067aa0ba902b7-01" }
```

> قيم حالة الوكيل المعتمدة في عقد الـ AI: `Pending|Running|Succeeded|Failed|Skipped`. الـ Backend بيستخدم `Pending`/`Running` أثناء المعالجة (CHG-05)، والنهائي بييجي من الـ AI.

## ملحق B — ملاحظات للواجهات (React / Flutter / UX)

1. **الـ polling:** كل 2 ثانية (نص/رابط) لحد 30، وكل 3 ثواني (صورة) لحد 90. بعد 10 ثواني: رسالة طمأنة وزر إلغاء. الـ Backend بيحوّل العالق لـ `Failed` بنفسه.
2. **ما فيش progress لكل وكيل.** أثناء الفحص حالة واحدة (جاري التحليل)، وما تصمّموش شاشة بتقدم لكل وكيل.
3. **`Unsure` فحص ناجح** (Completed)، مش خطأ.
4. **الـ 401:** حاول `refresh` مرة، لو فشل ارجع لشاشة الدخول.
5. **الإلغاء:** «اتلغى» مش «اتوقف». الحذف بيمسح المحتوى فورًا، والبلاغ المرسل قبل كده بيفضل.
6. **حذف كل البيانات = حذف الحساب.** لازم شاشة تأكيد واضحة. بعدها لازم تسجيل جديد.
7. **حدود:** نص 4000، رابط 2048، صورة 10 MiB (JPEG/PNG/WebP)، pageSize ≤ 50. افحص ده على العميل، لكن الـ Backend هو المرجع.
8. **أدوار:** Reviewer = البلاغات والاتجاهات والتنبيهات. Admin = المستخدمين والجودة والتدقيق. ما فيش وراثة، فالـ nav بيتبني على `role`.
9. **مفيش:** نسيت كلمة السر، تعديل الملف الشخصي، تعديل تنبيه (قسم 16.1).
10. **الصور والروابط:** الـ API ما بيرجّعش `ocrText` أبدًا، والروابط في `sources` هي صفحات المصدر العامة فقط.
11. **نص عادي:** اعرض `summary` و`reasons` و`sources[].title` كنص عادي (لا HTML ولا Markdown ولا `dangerouslySetInnerHTML`)، و`sources[].url` كرابط فقط لما يكون مش `null`.
