# Rasid | راصد — المعمارية النهائية المرشحة v1.0
## الوثيقة المعمارية المشتركة

هذه الوثيقة هي مرجع التنفيذ المشترك للمشروع، وتضم 43 قرارًا معماريًا نهائيًا، إضافة إلى توصيات وقرارات فريق معلَّمة بحالتها الصريحة. ترتيبها: عقد وقرارات مشتركة، ثم مسؤوليات ومسارات التسليم لكل تراك، ثم ملاحق التكامل والتغييرات. أسماء العقود والحقول في الكود تبقى بالإنجليزية كما هي هنا، والواجهات ورسائل المستخدم بالعربية المصرية الواضحة.

> **تحديث 2026-12-23:** متن الوثيقة هو التصميم الأصلي. الحالة الفعلية والتعديلات بعده في **«E. ملحق التنفيذ»** آخر الملف، ولو فيه اختلاف في وصف الوضع الحالي فالملحق هو الأحدث.

## الملخص التنفيذي وحالة الجاهزية

تحافظ هذه النسخة على Rasid كمنصة Android/React و.NET/FastAPI مع Qdrant وSQL Server وPrefect/PostgreSQL. لا تضيف microservice أو message broker أو قاعدة بيانات أو نموذج AI جديدًا. تختار النسخة خطًا تشغيليًا واحدًا موصى به: `BackgroundService` دائم ومدعوم بـ SQL Server `ScanJobs`؛ يبقى Hangfire بديلًا في سجل قرارات الفريق فقط ولا يظهر في تدفق التنفيذ الرئيسي.

التصنيف: **جاهزة للتنفيذ بعد اتفاق الفريق**. الحواجز محصورة في القرارات ذات الأثر المشترك المسجلة في «قرارات الفريق المطلوبة»: اعتماد baseline تنفيذ Jobs، ledger الاتجاهات، عقد استيعاب البلاغات، قيم حدود الصور والجلب، عقد مقاييس الجودة، وصلاحيات Admin. أما H-01 لحماية PII وH-05 لحماية SSRF فهما متطلبان أمنيان إلزاميان لا يجوز تجاوزهما.

هذه وثيقة تصميم وليست دليل تنفيذ: لا تدعي وجود كود أو CI أو اختبارات أو موافقة فريق. لا يبدأ أي تراك عقدًا غير منشور أو قرارًا معلّقًا قبل اعتماده وتسجيله.

## A. القسم المشترك

### 1. نظرة عامة وحدود النطاق

Rasid منصة `Flutter` لأندرويد وموقع `React` لتحليل رسائل وروابط وصور مشبوهة. تستقبل المنصة المحتوى، وترسله إلى خدمة ذكاء اصطناعي متعددة الوكلاء، ثم تعرض حكمًا من أربعة مستويات مع الأسباب والمصادر:

- `Safe` — آمن
- `Suspicious` — مشبوه
- `Dangerous` — خطير
- `Unsure` — مش متأكد

المنصة تساعد المستخدم على التحقق واتخاذ قرار واعٍ؛ لا تحجب الرسائل أو الروابط تلقائيًا ولا تتخذ إجراءً نيابة عن المستخدم. الحكم تقدير مبني على الأدلة المتاحة. عند نقص الأدلة تكون النتيجة `Unsure` بدل التخمين.

النطاق الأساسي: تحليل `Text` و`Link` و`Image`، سجل الفحوصات، الإبلاغ بموافقة صريحة، مراجعة البلاغات، تنبيهات الحملات، ولوحة اتجاهات وتقارير تقييم التحليل. `Android` هو هدف `Flutter` الملزم، بما في ذلك `WhatsApp` `Share Target`. `React` هو بديل استخدام iPhone؛ دعم `iOS` هدف مستقبلي غير مضمون. التنبيهات الفورية `Push` على `Android` فقط.

### 2. سياق النظام ومخطط المكونات

~~~mermaid
flowchart LR
    U[المستخدم] --> F[Flutter Android]
    U --> W[React Web]
    F -->|REST JSON / multipart| API[rasid-api .NET]
    W -->|REST JSON| API
    API --> DB[(SQL Server)]
    API --> JOBS[(ScanJobs في SQL Server)]
    EXEC[BackgroundService دائم داخل rasid-api] -->|claim / lease| JOBS
    EXEC -->|Text / Link / Image| AI[rasid-ai FastAPI]
    AI -->|read / search| V[(rasid-qdrant)]
    PIPE -->|write / ingestion / collections / alias| V
    DE[مهندس البيانات] -->|SELECT facts / write aggregates| TREND[جداول الاتجاهات]
    API -->|Completion transaction + Trend ledger| TREND
    TREND --> API
    AI --> EXT[Threat feeds و Fact Check]
    AI --> LLM[External LLM provider]
    API --> PUSH[Android Push]
    PUSH --> F
    DS[عالم البيانات: prompts وRAG والتقييم] --> AI
    DS --> MQ[Evaluation report JSON]
    MQ --> API
    DE[مهندس البيانات] --> PIPE[rasid-pipelines]
    PIPE -->|orchestrator metadata| PDB[(rasid-pipelines-db PostgreSQL)]
~~~

حدود الاتصال:

- العملاء يتصلون بـ .NET API فقط. لا يتصل React أو Flutter بخدمة Python أو Qdrant مباشرة.
- Backend يتصل بـ FastAPI عبر REST. تملك خدمة `rasid-ai` القراءة والبحث في `Qdrant` واتصال مزود LLM الخارجي، وتتولى `rasid-pipelines` الكتابة (الإدخال وإنشاء المجموعات والـ alias) إلى `Qdrant` وفق القرار 6.
- يدير Data Engineer تجهيز البيانات وعقد حمولة `Qdrant`؛ وينفذ `rasid-pipelines` الإدخال والتجميع وإدارة المجموعات والـ alias، ويحفظ orchestrator بياناته الوصفية في PostgreSQL منفصل عن بيانات التطبيق.
- rasid-ai وحده يستدعي مزود LLM. لا يرسل Backend مفاتيح الخدمات الخارجية إلى العملاء.
- SQL Server هو قاعدة بيانات التطبيق؛ PostgreSQL مخصص لبيانات orchestrator الوصفية.
- `ScanJobs` المقترح داخل SQL Server الحالي هو مصدر الحقيقة الدائم لتنفيذ الفحص، و`BackgroundService` داخل `rasid-api` هو baseline الموصى به في H-02. لا يستخدم baseline `ScanOutbox` أو message broker؛ يبقى Hangfire بديلًا في سجل قرارات الفريق فقط.

### 3. تدفق الطلب من البداية للنهاية

~~~mermaid
sequenceDiagram
    actor U as المستخدم
    participant C as Flutter أو React
    participant B as rasid-api
    participant D as SQL Server
    participant W as BackgroundService دائم داخل rasid-api
    participant A as rasid-ai
    participant V as Qdrant
    participant L as مزود LLM خارجي
    participant E as rasid-pipelines

    U->>C: نص أو رابط أو صورة
    C->>B: POST /api/scans أو /api/scans/image
    B->>D: معاملة واحدة: Scan Pending + ScanJob
    B-->>C: 202 { id, status: Pending, inputType, createdAt }
    W->>D: claim Job بمهلة lease ويدوّن Processing
    W->>A: POST /v1/analyze/text أو link أو image
    A->>V: استرجاع أدلة وادعاءات
    A->>A: scrub إلزامي قبل أي LLM أو embeddings خارجي
    A->>L: نص منقح والادعاءات والأدلة اللازمة للتحليل
    A-->>W: حقول التحليل وagents وocrText
    W->>D: معاملة إكمال: نتيجة + Completed + Trend ledger/fact
    loop Polling حسب نوع المدخل
        C->>B: GET /api/scans/{id}
        B-->>C: الحالة والنتيجة أو الخطأ؛ لا يعيد ocrText
    end
    C-->>U: الحكم والأسباب والمصادر
    opt المستخدم يبلغ بموافقته
        U->>C: إرسال بلاغ
        C->>B: POST /api/reports
        B->>D: حفظ نسخة النص المنظف ولقطة AI مستقلة للمراجعة
    end
    opt بعد قبول المراجع والمراجعة الثانية
        E->>B: GET /internal/reports/accepted
        B-->>E: reportId وcleanedText وcategory
        E->>E: scrub ثانٍ ومراجعة جودة
        E->>V: upsert البلاغ المقبول في المجموعة
        E->>B: POST outcome: Ingested مع datasetVersion إلزامي أو Discarded مع datasetVersion اختياري
        B->>D: Ingested يمسح UserId وScanId؛ Discarded يحذف البلاغ
    end
~~~

إذا ألغى المستخدم الفحص، يعيّن Backend حالة إلغاء دائمة داخل معاملة قبل حذف المحتوى ومورد الصورة المؤقت. يمنع المنفذ من claim أي Job ملغى؛ وإذا كانت المعالجة بدأت، تقارن معاملة الإكمال الحالة والإصدار التشغيلي قبل الكتابة فتتجاهل النتيجة المتأخرة. إذا انتهى التحليل قبل طلب الإلغاء، يرفض Backend الإلغاء بحالة تعارض؛ يستطيع المستخدم حذف الفحص ومحتواه عبر DELETE.

#### عقد الإلغاء في v1.0

- الإلغاء الخادمي هو العقد المعتمد: يثبت Backend `Cancelled` للـ `Scan` و`ScanJob` داخل معاملة قبل تنظيف المحتوى ومرجع الصورة المؤقت، ولا يكتب `ScanResult` مكتملًا أو `TrendIngestionLedger` أو `ScanTrendFact` بعد الحالة النهائية.
- لا يوجد في v1.0 `cancellationToken` أو request correlation contract بين Backend و`rasid-ai`، ولذلك لا يدّعي التصميم إيقاف مهمة AI عن بُعد أو خفض كلفتها حتمًا. يجوز للعامل إيقاف انتظار الاتصال المحلي بأفضل جهد، لكن قد يستمر `rasid-ai` أو مزود خارجي في العمل.
- تحمي معاملة الإكمال النتيجة المتأخرة بشرط الحالة غير النهائية والإصدار التشغيلي/ملكية الـ lease؛ إن كان الفحص `Cancelled` أو أي حالة نهائية أخرى، تُهمل الحمولة ولا تغيّر صفًا ولا تنشئ حقيقة اتجاه.
- أي إلغاء تعاوني مستقبلي يتطلب عقد FastAPI موثّقًا مستقلًا يتضمن correlation ID، وآلية نقل الإلغاء، واستجابة/حالة يمكن تتبعها، ثم إدارة تغيير وموافقة الفريق؛ لا يفترضه أي عميل أو عامل في هذه النسخة.

#### دورة حياة الفحص والتنفيذ الدائم — baseline موصى به H-02 بانتظار موافقة الفريق

| الحالة الحالية | الحدث والمالك | الحالة التالية | الضمان المطلوب |
|---|---|---|---|
| لا يوجد | `POST /api/scans` أو `/image` من Backend | `Pending` | يحفظ `Scan` و`ScanJob` في معاملة SQL Server واحدة قبل `202`. يفشل الطلب إذا لم تحفظ المعاملة. |
| `Pending` | منفذ Job يملك lease صالحًا | `Processing` | claim ذري لصف واحد فقط، و`scanId` فريد في `ScanJobs`؛ لا ينفذ Job آخر الفحص نفسه. |
| `Pending` أو `Processing` | إلغاء من مالك الفحص | `Cancelled` | يثبت الإلغاء قبل تنظيف المحتوى؛ الحالة نهائية ولا تنشأ نتيجة أو حقيقة اتجاه. |
| `Processing` | AI يعيد نتيجة صالحة | `Completed` | معاملة واحدة تتحقق من عدم الإلغاء ومن عدم وجود إكمال سابق، ثم تحفظ النتيجة وتسجل ledger/fact. |
| `Pending` أو `Processing` | تجاوز retry أو timeout أو فشل حماية PII | `Failed` | تحفظ `error.code` فقط، ثم تنظف المحتوى والملف المؤقت؛ لا تنشأ حقيقة اتجاه. |
| `Completed` أو `Failed` أو `Cancelled` | أي نتيجة أو retry متأخر | لا تغيير | الحالات نهائية؛ يرفض المنفذ state regression ولا يعيد إنشاء نتيجة أو fact. |
| أي حالة | `DELETE /api/scans/{id}` من المالك | حذف المحتوى والسجل وفق قواعد الاحتفاظ | يلغي Job أولًا، ويحافظ على نسخة `PendingReview` المستقلة فقط. |

`ScanJobs` سجل تشغيل دائم مقترح في SQL Server، يتضمن `scanId` الفريد و`state` و`attemptCount` و`nextAttemptAt` و`leaseUntil` و`workerId` و`lastErrorCode` ومرجع ملف الصورة المؤقت إن وجد. عند بدء كل instance، يقرأ `BackgroundService` صفًا مستحقًا فقط ويحوّله ذريًا إلى `Processing` مع `workerId` وlease؛ الشرط الذري يمنع claim مزدوجًا. يجدّد العامل lease خلال التحليل، ويعيد instance آخر Claim صف منتهي lease فقط بعد تحقق الحالة. يعيد Retry محدودًا مع backoff محفوظ في `nextAttemptAt`، ويحوله إلى `Failed` عند بلوغ الحد أو deadline. إذا فشلت معاملة الإكمال فلا تثبت `Completed` أو fact، ويبقى الـ Job قابلًا للاسترداد. لا يضيف baseline message broker أو Outbox أو قاعدة بيانات جديدة.

بديل Hangfire موثق في سجل قرارات الفريق للمقارنة فقط ولا يظهر في التدفق الرئيسي. لا يبدأ أي عميل في افتراض سلوك مختلف قبل اعتماد H-02.

### 4. القرارات المعتمدة

هذه القرارات نهائية وتُطبّق على جميع التراكات.

1. **`OCR` داخل خدمة `Python`:** يرسل `Backend` الصورة إلى `/v1/analyze/image` لمعالجتها في الذاكرة أو ملف مؤقت. تحذف الصورة الأصلية بعد انتهاء الفحص، ولا تحفظ خدمة `rasid-ai` صورة. — يقلل الاحتفاظ بمحتوى حساس.
2. **الإبلاغ ومشاركة التحذير:** يقبل `POST /api/reports` حقل `scanId` اختياريًا؛ عند وجوده ينشئ `Backend` نسخة مستقلة منظفة ولقطة من نتيجة `AI`، وعند غيابه يحمل النص مباشرة. مشاركة التحذير على العميل بلا `endpoint`. — يفصل مشاركة المستخدم عن معالجة الخادم.
3. **تقرير جودة الإصدار:** يصدر عالم البيانات ملف `JSON` بعد كل تقييم، مربوطًا بمعرّف إصدار يشمل نموذج `LLM` و`prompt` و`baseline` و`embedding` وإصدار البيانات ومجموعة الاختبار. يخزنه `Backend` ويقدمه من `GET /api/admin/stats/model-quality` دون استدعاء حي. — يجعل نتائج التقييم قابلة للتكرار.
4. **`Polling` وتعطل الفحوصات:** نص/رابط كل ثانيتين بحد أقصى 30 ثانية؛ صورة كل 3 ثوانٍ بحد أقصى 90 ثانية. يحول `Backend` الفحوصات العالقة إلى `Failed` برسالة واضحة. بعد 10 ثوانٍ يعرض العميل رسالة طمأنة وزر إلغاء. — يحدد توقعات الانتظار.
5. **أنواع المصادر:** قيم `sources[].type` ثابتة: `ThreatFeed`، `FactCheck`، `KnowledgeBase`، `UserReports`، `ModelAnalysis`. في `ModelAnalysis` و`UserReports` تكون `url` بقيمة `null`؛ عنوان `UserReports` جملة عامة ثابتة لا تقتبس بلاغًا. يشير رابط `ThreatFeed` إلى الصفحة العامة للمصدر، لا الرابط الضار. — يحافظ على عرض مصادر آمن.
6. **قاعدة البحث الدلالي:** `Qdrant` خدمة Docker مستقلة يملكها `Data Engineer`. القراءة والبحث من `rasid-ai` وحدها؛ والكتابة (الإدخال وإنشاء المجموعات والـ alias) من `rasid-pipelines` وحدها، داخل شبكة Compose الداخلية؛ ولا يتصل بها .NET أو العملاء. — يحصر البحث الدلالي في خدمة AI ويحدد مسار الإدخال.
7. **ملكية `embedding model`:** يختار `Data Engineer` النموذج وإعداداته؛ يستخدم `Data Scientist` الإعداد المشترك نفسه ولا يغيره منفردًا. — يضمن تطابق الفهرسة والاستعلام.
8. **تغيير `embedding model`:** يقيس `Data Scientist` الاسترجاع العربي ويشارك النتائج؛ يقاس البديل قبل التغيير ويملك `Data Engineer` القرار وتبديل المجموعة. — يربط التغيير بقياس.
9. **بيئات التطوير:** `Docker Compose` لكل مطور و`VPS` للعرض والاختبار. تفاصيل النشر النهائي مؤجلة. — لا يفرض بيئة إنتاج مبكرًا.
10. **ملكية `Docker` و`CI`:** يملك `Backend 2` ‏root Compose و.env.example وCI؛ كل تراك يملك Dockerfile خدمته. يعمل React وFlutter خارج Compose. — يمنع تداخل الملكية.
11. **منصات `Flutter`:** Android هو الهدف الملزم وWhatsApp Share Target ضمنه؛ iOS هدف مستقبلي غير مضمون، وReact بديل iPhone. — يطابق التنفيذ الأجهزة المتاحة.
12. **مصادر البيانات:** تستخدم مجموعات عربية مفتوحة المصدر وبلاغات بموافقة لقاعدة المعرفة ومجموعتي الاختبار وبيانات baseline وأمثلة prompts. البيانات حقيقية بالكامل، مفتوحة المصدر أو جُمعت بموافقة؛ بلا بيانات اصطناعية. — يثبت المصدر وشروط الاستخدام.
13. **المخرج المعماري:** ملف overall-architecture.md بالعربية، يبدأ بالعقد والقرارات المشتركة ثم أقسام التراكات والملاحق. — يوفر مرجعًا واحدًا.
14. **مسؤولية جودة البيانات:** Data Engineer مسؤول عن جودة بيانات المعرفة ومجموعات التقييم وbaselines. يبلغ Data Scientist عن المشكلات التي يكتشفها في التقييم أو إعداد baselines. — يمنع فجوات الملكية.
15. **عقد `ScanResult`:** تعيد FastAPI حقول التحليل و`ocrText`. تكون قيمة ocrText نص OCR للصورة و`null` للنص والرابط. يحفظه Backend مع الفحص ولا يعيده للعميل؛ ويمرر حقول التحليل الأخرى دون تعديل. — يفصل دورة الحياة ويحد من كشف OCR.
16. **إلغاء حقيقي:** `POST /api/scans/{id}/cancel` يضيف `Cancelled`؛ يزيل Backend المهمة أو يتجاهل نتيجة Python المتأخرة ويحذف المحتوى فورًا. — يحقق معنى الإلغاء.
17. **موافقة البلاغ:** يغطي consentGiven المراجعة واستخدام النص المنظف ضمن مجموعات البيانات: المعرفة والتقييم وبيانات baselines وأمثلة prompts. لا تحفظ الصورة الأصلية مع البلاغ. تحذف البلاغات غير المستوعبة عند حذف بيانات المستخدم، وتبقى المستوعبة بعد إخفاء الهوية. — يوضح حدود الاستخدام والحذف.
18. **التنبيهات:** Push على Android عبر Flutter فقط؛ React يعرض التنبيهات داخل الموقع. يحذف device token عند الخروج وحذف البيانات. — يحصر الإشعارات في المنصة المتاحة.
19. **تنظيف PII عند استقبال البلاغ:** ينفذ Backend مسحًا أوليًا قبل تخزين النص، ولا يحفظ نسخة خام. لا يرى Reviewer أو Admin إلا النص المنظف؛ يراجع Data Engineer النص ثانية قبل الاستيعاب. — يقلل تخزين البيانات الحساسة.
20. **مصدر نص البلاغ:** عند وجود scanId يأخذ Backend النص المخزن مع الفحص وينظفه؛ وعند غيابه ينظف النص المدخل. لا يسمح بتعديل النص المستخرج من scanId. — يضمن مصدرًا واضحًا للنص.
21. **ملكية قواعد scrub:** Backend 1 يطبق قواعد PII التي يسلمها Data Engineer، ويستخدم .NET وPython ملفات patterns وحالات اختبار مشتركة. — يوحد التنظيف.
22. **رموز error.code:** القيم موثقة في عقد API؛ أي رمز جديد تغيير عقد يسلمه Backend 2 في Swagger. — يمنع اختلاف معالجة الأخطاء.
23. **حقائق الاتجاهات والتجميع:** ينشئ Backend 1 في migrations جداول ScanTrendFacts وTrendDailyCategoryCounts وTrendDailyDomainCounts. يضيف Backend 2 صفًا بلا userId أو scanId لكل Completed، بأعمدة day كتاريخ UTC وcategory وverdict وdomain nullable؛ وdomain هو النطاق المسجل (registrable domain وفق Public Suffix List وبأحرف صغيرة) للرابط الأساسي في الفحص: الرابط المدخل عند inputType=Link، وإلا أول عنصر في extracted.links بترتيب ظهوره، ويبقى null عند غياب الرابط. لا يستبعد Backend أي نطاق عند الكتابة. الحقائق لا تعدل بعد كتابتها. يقرأ Data Engineer الحقائق ويكتب في جدولي التجميع فقط. تشمل الفئات كل Completed؛ وتشمل النطاقات Suspicious وDangerous فقط، بعد أن يستبعد Data Engineer نطاقات الـ shorteners بقائمة بنسخة يملكها. يخفي Backend من topDomains أي نطاق يقل عدده في الفترة المطلوبة عن k، وهي قيمة إعداد. حذف الحساب لا يزيل مساهمته من الأعداد المجهولة ولا يتطلب إعادة احتساب الأيام السابقة. — يحمي الخصوصية ويحدد من يطبق كل قاعدة.
24. **حذف البلاغات عند حذف كل البيانات:** يحذف Backend PendingReview وRejected وكل Accepted غير المستوعب. يبقى Accepted المستوعب بعد scrub ومراجعة Data Engineer وفك الارتباط؛ لا يبقى بلاغ مرفوض بعد القرار. — يحسم الاحتفاظ بعد حذف الحساب.
25. **حذف الفحص ومحتواه:** يحذف DELETE /api/scans/{id} الفحص ومحتواه فورًا، بما فيه النص والرابط وOCR. لا يتأثر بلاغ PendingReview المرتبط لأن له نسخة نص منظفة ولقطة AI مستقلة. بعد القرار يحتفظ Rejected بالحالة فقط وتحذف نصوصه ولقطته؛ ويحتفظ Accepted بالنص المنظف والفئة حتى الاستيعاب وتُحذف لقطته. — يفصل سجل الفحص عن نسخة البلاغ.
26. **قاعدة بيانات المنسق:** يحفظ المنسق (Prefect وفق القرار 40) metadata في PostgreSQL مستقل للمنسق فقط. يضيف Backend 2 خدمتي rasid-pipelines وrasid-pipelines-db إلى root Compose و.env.example؛ يملك Data Engineer Dockerfiles والإعداد. تبقى SQL Server قاعدة التطبيق. — يفصل بيانات التشغيل عن التطبيق.
27. **تسليم البلاغات المقبولة:** يملك Backend 1 دورة Reports. GET /internal/reports/accepted يعيد Accepted غير المستوعب مع المعرّف والنص المنظف والفئة فقط. POST /internal/reports/{id}/outcome يستقبل Ingested أو Discarded وdatasetVersion اختياريًا. المساران داخليان خارج Swagger العام، بمفتاح خدمة من البيئة وشبكة Compose داخلية. Ingested يمسح UserId وScanId ويبقي النص والفئة؛ Discarded يحذف البلاغ. علامة Pending|Ingested داخلية. — يحدد إشارة الاستيعاب دون وصول مباشر للجدول.
28. **محتوى الفحص ولقطة البلاغ:** يحتفظ الفحص بالنص/الرابط/OCR حتى الحذف؛ تحذف محتويات Failed وCancelled فورًا. ينشئ Backend عند البلاغ نسخة منظفة ولقطة من قائمة سماح: verdict/category/confidence/sources/agents كما هي؛ summary/reasons/extracted.claims بعد scrub؛ يحذف phones وentities ويختزل extracted.links إلى النطاق. يرى Reviewer وAdmin اللقطة فقط، بلا scanId في استجابات الإدارة. — يجعل نسخة المراجعة مستقلة ويبين مدة الاحتفاظ.
29. **أنواع المصادر وحمولة Qdrant:** ModelAnalysis وUserReports بلا url؛ UserReports عنوانه جملة عامة لا تقتبس بلاغًا؛ ThreatFeed يربط صفحة المصدر العامة. يملك Data Engineer حمولة Qdrant: sourceType, title, url nullable, text, category, sourceName, license, datasetVersion, ingestedAt. يبني Data Scientist sources[] من الحمولة والأدلة المسترجعة. — يمنع كشف بلاغات المستخدم.
30. **خط اتجاهات محكوم الصلاحيات:** حساب Data Engineer يقرأ ScanTrendFacts فقط ويملك SELECT/INSERT/UPDATE/DELETE على جدولي التجميع فقط، من الشبكة الداخلية وبعد migrations، ولا صلاحية له على أي جدول آخر. يعاد تجميع اليوم داخل معاملة واحدة DELETE + INSERT. قواعد الحقائق والاستبعاد والإخفاء وفق القرار 23. — يحدد الصلاحيات ويمنع تكرار القواعد.
31. **فصل مجموعات الاختبار:** تبنى test_open من مجموعات مفتوحة وtest_egy من رسائل واقعية باللهجة المصرية يجمعها الفريق. يثبت كل إصدار بmanifest وSHA-256 لكل ملف، والتقسيم حسب claim/fact-check لا article. تستبعد أمثلة الاختبار وتكراراتها القريبة من knowledge base وbaseline data وprompt examples؛ يختبر التطابق وembedding threshold التي يقيسها Data Engineer، ويفشل البناء عند التداخل. كل نسخة ثابتة؛ يمكن إنشاء نسخة لاحقة من تقارير لم تستخدم ثم استبعادها من بقية المجموعات. الأرقام الرئيسية من test_egy وكل رقم يحمل إصدار Test Set. — يمنع تسرب بيانات الاختبار.
32. **تطابق regex:** يملك Data Engineer ملف patterns وملف test cases input→expected. تحدد الملفات تطبيع Arabic-Indic digits والتشكيل والتطويل. تستخدم regex subset مشتركًا بلا variable-length lookbehind أو flags خاصة. يشغل Backend 2 الحالات على .NET وPython في CI ويفشل عند اختلافها. — يوحد scrub.
33. **إعداد embeddings والمجموعات:** يركب ملف الإعداد المشترك read-only في كل حاوية تحتاجه، ويضم modelId (اسم النموذج الفعلي) وmodelSlug (أحرف صغيرة وأرقام وواصلات فقط) وversion وvectorSize. المجموعة claims_v1_<modelSlug> والalias claims_current. تقرأ rasid-ai من alias فقط، وتتحقق vectorSize عند البدء؛ health يعرض active model. يبدل Data Engineer alias بعد القياس وإنشاء collection جديدة؛ اختيار النموذج وفق القرار 7 والتغيير وفق القرار 8. — يضمن توافق المتجهات.
34. **تخزين datasets وإصداراتها:** مجلدات اسم/إصدار وmanifest SHA-256 لكل ملف محفوظ في Git؛ البيانات نفسها بموقع ونسخة احتياطية يختارهما Data Engineer. DVC اختياري مع بقاء قاعدة manifest. Test Set read-only؛ CI يفحص ثبات hash وعدم ظهوره في manifests أخرى. — يجعل البيانات قابلة للتتبع.
35. **تقييم embeddings:** يختار Data Engineer مرشحًا أوليًا ويبدأ Data Scientist به فورًا، والتقييم بالتوازي. يستخدم أزواج claim/fact-check تلقائيًا وعينة بشرية معنونة صغيرة من استعلامات اللهجة المصرية الواقعية تعدها المجموعة خلال بضع جلسات. — يسمح ببدء الخدمة دون انتظار.
36. **محرك التحليل:** يستدعي rasid-ai وحده LLM API خارجيًا لتحليل الرسائل واستخراج الادعاءات وكتابة الحكم؛ لا يستدعيه .NET. يقتصر الاستشهاد على الأدلة المسترجعة من قاعدة Qdrant وThreat Feeds وFact Check API، وضعف الدليل ينتج Unsure. يقرأ provider/model من config والمفتاح من أسرار البيئة؛ لا تثبت القيم في الكود ولا تظهر في Git أو السجلات أو العملاء. لا يعدل المشروع أوزان نموذج اللغة. — يحصر الوصول في خدمة واحدة.
37. **البيانات المرسلة للمزود:** يرسل الحد الأدنى اللازم: محتوى الرسالة والادعاءات والأدلة المسترجعة؛ لا يرسل معرفات أو بريدًا أو رموزًا أو بيانات حساب. يوضح نص الخصوصية عند التسجيل وقبل أول فحص استخدام مزود AI خارجي، ويشمل OCR/embeddings الخارجيين إن اختيرا؛ لا تخزن rasid-ai صورة. — يوضح مسار المحتوى.
38. **توافر المزود وتكلفته:** يربط فشل المزود أو rate limit أو timeout بـ ai_unavailable أو ai_timeout. يملك Backend 2 rate limiting لكل مستخدم وكاش المحتوى المتطابق وفق العزل. يفرض rasid-ai token budget ومحاولات محدودة من config. تبقى polling limits؛ تغييرها عبر change management فقط. فشل وكيل واحد لا يفشل الفحص. — يضبط الاعتماد الخارجي والتكلفة.
39. **خطوط أساس ونطاق التقييم:** يعد Data Scientist baseline نصيًا بـ TF-IDF وlogistic regression من datasets مفتوحة وبلاغات مقبولة، وbaseline لمخاطر الروابط بخصائص URL/domain يتعلم من روابط ThreatFeed مقابل روابط سليمة. تستخدم للمقارنة وقد تدخل link checker كإشارة؛ استخدام baselines في verdict إنتاجي سؤال مفتوح. يقارن التقييم baselines بالنظام الكامل ويقيس ablation: LLM فقط، ثم إضافة retrieval، ثم link checker، ثم fact research؛ ويشمل per-class precision/recall/F1 وconfusion matrix وcalibration وتقييمًا بشريًا للشرح على test_open وtest_egy. — يقيس أثر المكونات دون تعديل أوزان النموذج اللغوي.
40. **المنسق وقاعدته:** يعتمد Data Engineer `Prefect` 3.x (الإصدار الفرعي المحدد يُتحقق منه ويُثبّت عند البناء)، ويشغّل `rasid-pipelines-db` على `PostgreSQL 16` لبيانات المنسق الوصفية فقط، تطبيقًا للقرار 26. ينشأ `pg_trgm` بسكريبت init ويتحقق CI من وجوده. تُكتب كل خطوة كدالة Python مستقلة قابلة للتشغيل عبر CLI، ويكون المنسق غلافًا فقط. — يقلل عدد الخدمات واستهلاك الذاكرة على VPS مشترك.
41. **قبول مصادر البيانات:** لا يدخل مصدر في التدريب أو الاختبار أو قاعدة المعرفة إلا إذا كان نصه عربيًا كتبه بشر أصلًا (وتُستبعد النصوص المترجمة آليًا أو المولّدة بنموذج لغوي)، وكان الترخيص يسمح بالاستخدام مع حفظ شرط الإسناد، وأصله موثقًا، واجتاز `scrub` المشترك. المصدر المعلّق إلى حين التحقق لا يدخل أي build. — يطبق القرار 12 بصرامة ويغلق فجوة التراخيص.
42. **أحجام وتوازن مجموعات الاختبار:** `test_egy` بحد أدنى 100 مثال لكل فئة وهدف 150؛ و`test_open` بحد أدنى 100 وهدف 200 لكل فئة. إن لم تبلغ فئة الحد الأدنى، يُعرض عددها الحقيقي مع تنبيه ولا تُملأ بمترجم أو مولّد. الاختبار متوازن بين الفئات؛ أما التدريب والمعرفة فلا توازن مصطنع فيها، وتستخدم `class weights` للـ baselines. لا تدخل المصادر ذات التصنيف الضعيف على مستوى الموقع في `Test Sets`. تبدأ عينة تقييم embeddings بنحو 100 زوج وتتوسع إلى 200 إذا كان الفرق بين أفضل المرشحين أقل من نحو 10 نقاط؛ والتعادل داخل الضوضاء يحسم بمعايير التشغيل (الترخيص والحجم وبساطة الإعداد). — يعطي فواصل ثقة يمكن الدفاع عنها.
43. **مرشح embeddings الأولي:** يبدأ Data Engineer محليًا بـ `BAAI/bge-m3` (dense، تشابه `cosine`، `vectorSize=1024`؛ ترخيص MIT يتحقق منه ضمن بوابة القرار 41)، ويقيسه مقابل `multilingual-e5-large` و`Qwen3-Embedding-0.6B` وفق القرار 35، ويمكن إضافة `multilingual-e5-small` خيارًا أخف إن ضاقت الذاكرة. يضبط الإعداد الأولي `modelId=BAAI/bge-m3` و`modelSlug=bge-m3` ونسخة commit مثبتة، والمجموعة `claims_v1_bge-m3` والـ alias `claims_current`. `embedding` المحلي لا يستدعي مزود embeddings خارجيًا؛ لذلك لا يضيف إفصاحًا مستقلًا عن embeddings، مع بقاء الإفصاح المنصوص عليه في القرار 37 لمزود LLM. اعتماده النهائي مشروط بالقياس وفق القرار 8 وبحسم ميزانية VPS (الاتفاق 1). — يتيح بدء rasid-ai دون تثبيت نهائي للنموذج.

#### قرارات التحصين v1.0 وحالاتها

هذه ليست إعادة ترقيم للقرارات 1–43 ولا موافقة ضمنية من الفريق. تستخدم الحالات الآتية بوضوح: **معتمد** للقرارات 1–43؛ **متطلب إلزامي** لحاجز أمان لا يجوز تجاوزه عند التنفيذ؛ **مقترح بانتظار موافقة الفريق** لتغيير يؤثر في جداول أو عقود أو اختيار مكتبة؛ و**سؤال مفتوح** حين لا تكفي الوثيقة للحسم.

- **H-01 — متطلب إلزامي: scrub قبل LLM أو embeddings خارجي.** لا يرسل `rasid-ai` إلى أي مزود LLM أو embeddings خارجي محتوى مستخدم أو أدلة مشتقة منه قبل تطبيق scrub في الذاكرة، مع fail-closed عند تعذر الحماية. لا يضيف خدمة خصوصية مستقلة. OCR الخارجي استثناء منفصل لا يعتمد قبل مراجعة خصوصية وموافقة صريحة، لأن الصورة لا يمكن scrub لها نصيًا قبل OCR. — يعالج ARC-01؛ الملاك: Backend 1 وData Scientist وBackend 2.
- **H-02 — موصى به بانتظار موافقة الفريق: تنفيذ Jobs دائم.** يوحّد النص والرابط والصورة في `ScanJobs` داخل SQL Server؛ `BackgroundService` دائم في `rasid-api` هو baseline الموصى به وSQL Server هو مصدر الحقيقة الوحيد للتنفيذ وحالة العمل. يوثق Hangfire بديلًا خارج التدفق الرئيسي. — يعالج ARC-02؛ الملاك: Backend 1 وBackend 2.
- **H-03 — موصى به بانتظار موافقة الفريق: ledger للاتجاهات.** ينشأ `TrendIngestionLedger` داخل SQL Server التطبيق، منفصلًا عن `ScanTrendFacts` المجهولة، بمفتاح `dedupKey = HMAC-SHA-256(keyVersion || ":" || scanId)` ومفتاح فريد مركب `(keyVersion, dedupKey)`. — يعالج ARC-03؛ الملاك: Backend 1 وBackend 2 وData Engineer.
- **H-04 — موصى به بانتظار موافقة الفريق: استيعاب بلاغات idempotent.** يكون `reportId` مفتاح idempotency ثابتًا، وتستخدم `rasid-pipelines` UUIDv5 حتميًا لنقطة Qdrant؛ يلزم `datasetVersion` عند `Ingested` فقط ويظل اختياريًا عند `Discarded` فقط، وتظل إعادة البناء عبر collection جديد وalias. يفسر ذلك كلمة «اختياريًا» في القرار 27 من دون تعديل القرار المعتمد. — يعالج ARC-04؛ الملاك: Backend 1 وData Engineer.
- **H-05 — متطلب إلزامي: جلب URL آمن.** يجري `rasid-ai` التحقق من URL وDNS والـ redirects قبل أي جلب، ويمنع كل عنوان غير عام أو داخلي. — يعالج ARC-05؛ الملاك: Data Scientist وBackend 2.
- **H-06 — مقترح بانتظار موافقة الفريق: سياسة صور قابلة للضبط.** يطبق Backend و`rasid-ai` حدود الملف وفك الصورة والتخزين المؤقت والتنظيف وفق القسم 9؛ القيم العددية المقترحة ليست اعتمادًا نهائيًا قبل benchmark. — يعالج ARC-06؛ الملاك: Backend 1 وBackend 2 وData Scientist وFlutter.
- **H-07 — موصى به بانتظار موافقة الفريق: فصل verdict عن category في التقييم.** يبقى `verdict` تقييم المخاطر و`category` تصنيف المحتوى؛ يفصل تقرير الجودة المقاييس ويقيس `Unsure` كامتناع، ويعرض trends غير المصنفة في `unclassifiedCount` لا كفئة enum. — يعالج ARC-07؛ الملاك: Data Scientist وBackend 2 وUX/UI.
- **H-08 — سؤال مفتوح: وراثة صلاحيات Admin.** العقد الحالي يحدد مسارات Reviewer وAdmin ولا يقرر إن كان Admin يرث صلاحيات Reviewer. يبقى access الأدنى فقط حتى يعتمد الفريق مصفوفة الصلاحيات في القسم 6. — الملاك: Backend 1 وBackend 2 وUX/UI.

### 5. القرارات المؤجلة

تظل تفاصيل النشر النهائي مؤجلة حتى نهاية المشروع. الأسئلة التشغيلية واختيارات التنفيذ التي لم تحسم، مع مالك كل سؤال، مدرجة في قسم «الأسئلة المفتوحة والمخاطر» في نهاية الوثيقة. لا تثبت قيمة لم تعتمد بعد.

### 6. عقد API المشترك

#### قواعد عامة

- المسارات العامة تحت /api وتستخدم JSON UTF-8 ووقت ISO 8601 UTC؛ الصور multipart/form-data.
- تتطلب مسارات المستخدم Authorization: Bearer، عدا التسجيل والدخول والتجديد والتنبيهات العامة.
- المعرفات opaque strings؛ يستخدم id للفحص، ولا يستخدم scanId إلا كمرجع اختياري في البلاغ.
- القوائم { items, page, pageSize, total }؛ تبدأ page من 1 ويوثق Backend الحد الأقصى لـ pageSize.
- يسجل كل تعديل حساس في AuditLogs من دون محتوى أو رموز. يملك Backend الهوية والصلاحيات ودورة حياة الفحص و`ScanJobs` المقترحة؛ وتملك FastAPI حقول التحليل وscrub المحتوى قبل أي LLM أو embeddings خارجي.
- يعيد GET /api/scans/{id} الحالة حتى عند Failed أو Cancelled؛ فشل المهمة ليس فشل HTTP.
- يخزن Backend نص/رابط الفحص أو OCR معه حتى يحذفه المستخدم. لا يعيد ocrText للعميل. تحذف محتويات Failed وCancelled فورًا.
- المسارات الداخلية أسفل هذا القسم منفصلة عن Swagger الموجه للعملاء.
- لا تعني إعادة إرسال العميل للطلب نفسه تلقائيًا أنه الفحص ذاته؛ منع التكرار المقصود هنا يخص إعادة تنفيذ Job للـ `scanId` نفسه، لا دمج فحوص المستخدم المنفصلة.

#### Enums والأنواع

- verdict: Safe | Suspicious | Dangerous | Unsure
- category: Scam | Misinformation | Normal
- status: Pending | Processing | Completed | Failed | Cancelled
- inputType: Text | Link | Image
- source type: ThreatFeed | FactCheck | KnowledgeBase | UserReports | ModelAnalysis
- role: User | Reviewer | Admin
- report status: PendingReview | Accepted | Rejected
- قرار المراجعة: Accept | Reject
- agents status: Pending | Running | Succeeded | Failed | Skipped

#### نتيجة الفحص وحالاتها

ScanResult هو جسم GET /api/scans/{id}. الحقول العامة التالية موجودة في كل حالة:

~~~json
{
  "id": "opaque-id",
  "status": "Processing",
  "inputType": "Image",
  "createdAt": "2026-10-28T10:00:00Z",
  "verdict": null,
  "category": null,
  "confidence": null,
  "summary": null,
  "reasons": [],
  "sources": [],
  "extracted": { "claims": [], "links": [], "phones": [], "entities": [] },
  "agents": {
    "messageAnalyzer": "Succeeded",
    "linkChecker": "Running",
    "factResearcher": "Pending",
    "verdictWriter": "Pending"
  },
  "error": null
}
~~~

- لا يظهر ocrText في رد العميل. يحفظ داخليًا مع الفحص عند الصورة، وFastAPI يعيده null للنص والرابط.
- Pending وProcessing: حقول التحليل null والقوائم فارغة؛ agents تعرض حالة كل وكيل.
- Completed: حقول التحليل مكتملة؛ `Unsure` حكم عادي ويبقى status=Completed. عند عدم كفاية الأدلة لتصنيف المحتوى نفسه تكون `category=null` مسموحة مع `verdict=Unsure` فقط؛ أما الأحكام الأخرى فتستخدم إحدى قيم category الثلاث.
- Failed: حقول التحليل null والقوائم فارغة؛ يتضمن error رمزًا ثابتًا ورسالة مفهومة، وتحذف محتويات الفحص.
- Cancelled: حقول التحليل null وerror=null؛ تحذف المحتويات ولا يظهر الفحص في التاريخ.
- عنصر المصدر { type, title, url }. url=null لـ ModelAnalysis وUserReports؛ عنوان UserReports جملة عامة ثابتة. رابط ThreatFeed لصفحة المصدر العامة.
- extracted يحتوي claims وlinks وphones وentities. confidence بين 0 و1 ولا يعرض كاحتمال مضمون.

#### المسارات والطلبات والردود العامة

| الطريقة والمسار | الصلاحية | الطلب | النجاح |
|---|---|---|---|
| POST /api/auth/register | عام | { email, password, displayName } | 201 { user, accessToken, refreshToken, expiresInSeconds } |
| POST /api/auth/login | عام | { email, password } | 200 { user, accessToken, refreshToken, expiresInSeconds } |
| POST /api/auth/refresh | عام | { refreshToken } | 200 { accessToken, refreshToken, expiresInSeconds } مع تدوير الرمز |
| POST /api/auth/logout | User | { refreshToken, deviceId? } | 204؛ إبطال الجلسة وحذف رمز الجهاز المحدد إن وجد |
| GET /api/auth/me | User | لا يوجد | 200 { id, email, role, createdAt } |
| POST /api/scans | User | { inputType: Text\|Link, content } | 202 { id, status: Pending, inputType, createdAt } |
| POST /api/scans/image | User | multipart: ملف واحد باسم file | 202 { id, status: Pending, inputType: Image, createdAt } |
| GET /api/scans/{id} | مالك الفحص | لا يوجد | 200 ScanResult بلا ocrText |
| GET /api/scans?page={n}&pageSize={m} | User | معاملات pagination | 200 { items: ScanSummary[], page, pageSize, total } |
| DELETE /api/scans/{id} | مالك الفحص | لا يوجد | 204؛ حذف الفحص ومحتواه فورًا؛ لا يتأثر بلاغ PendingReview بنسخته المستقلة |
| POST /api/scans/{id}/cancel | مالك الفحص | لا يوجد | 200 ScanResult بحالة Cancelled |
| DELETE /api/users/me/data | User | { confirmation: true } | 200 { deleted: true, deletedCounts }؛ يحذف البلاغات غير المستوعبة ويبقي المقبول المستوعب مجهول الهوية |
| POST /api/reports | User | { scanId?, text?, consentGiven: true } | 201 { id, status: PendingReview, createdAt } |
| GET /api/reports/mine?page={n}&pageSize={m} | User | معاملات pagination | 200 { items: ReportSummary[], page, pageSize, total } |
| GET /api/alerts?page={n}&pageSize={m} | عام | معاملات اختيارية | 200 { items: AlertSummary[], page, pageSize, total } |
| GET /api/alerts/{id} | عام | لا يوجد | 200 AlertDetail |
| POST /api/devices | User على Android | { platform: Android, token } | 201 { id, registeredAt } |
| GET /api/admin/reports?status={s}&page={n}&pageSize={m} | Reviewer | فلاتر pagination اختيارية | 200 { items: AdminReportSummary[], page, pageSize, total } |
| GET /api/admin/reports/{id} | Reviewer | لا يوجد | 200 AdminReportDetail |
| PUT /api/admin/reports/{id}/review | Reviewer | { decision, category?, note? } | 200 AdminReportDetail بعد القرار |
| GET /api/admin/stats/trends?from={d1}&to={d2} | Reviewer | تاريخ بداية ونهاية UTC | 200 TrendsReport |
| GET /api/admin/stats/model-quality | Admin | لا يوجد | 200 ModelQualityReport الحالي |
| GET /api/admin/users?page={n}&pageSize={m} | Admin | معاملات pagination | 200 { items: UserAdminSummary[], page, pageSize, total } |
| PUT /api/admin/users/{id}/role | Admin | { role: User\|Reviewer\|Admin } | 200 { id, role, updatedAt } |
| POST /api/admin/alerts | Reviewer | { title, description, startsAt?, endsAt? } | 201 AlertDetail |
| GET /api/admin/audit-logs?page={n}&pageSize={m} | Admin | معاملات pagination | 200 { items: AuditLogItem[], page, pageSize, total } |

#### مصفوفة الصلاحيات الموحدة

| المورد أو العملية | User | Reviewer | Admin | قاعدة الملكية |
|---|---|---|---|---|
| التسجيل والدخول والتجديد والتنبيهات العامة | مسموح حسب العقد | مسموح حسب العقد | مسموح حسب العقد | لا تفترض هوية إلا حيث يطلب المسار ذلك. |
| فحوصات المستخدم، الإلغاء، الحذف، البلاغات الخاصة، الأجهزة، حذف البيانات | مسموح للمالك فقط | غير مسموح بعقد مستقل | غير مسموح بعقد مستقل | يتحقق Backend من ملكية المورد؛ لا يكشف `not_found` ملكية الغير. |
| قائمة البلاغات الإدارية ولقطتها ومراجعتها، الاتجاهات، إنشاء التنبيهات | غير مسموح | مسموح | **سؤال H-08:** لا يرث Admin هذه الصلاحيات تلقائيًا قبل قرار الفريق. | لا تعرض اللقطة `scanId` أو نتيجة Scan حية. |
| جودة النموذج، المستخدمون والأدوار، AuditLogs | غير مسموح | غير مسموح | مسموح | يسجل كل تعديل حساس في AuditLogs. |
| `/internal/reports/*` | غير مسموح | غير مسموح | غير مسموح | `rasid-pipelines` فقط، بمفتاح خدمة وشبكة داخلية؛ ليس دور مستخدم. |

حتى حسم H-08، لا يطبق Backend وراثة صلاحيات غير مكتوبة ولا يستبدل `403` بسلوك ضمني. إذا قرر الفريق أن Admin يرث Reviewer، يحدث جدول المسارات وSwagger وواجهات React 2 واختبارات الصلاحية معًا.

قيود خاصة:

- في POST /api/scans يكون inputType Text أو Link فقط وcontent مطلوبًا.
- في POST /api/reports يجب توفير scanId أو text وليس كليهما. عند وجود scanId يأخذ Backend النص من الفحص وينظفه؛ وعند غيابه ينظف النص المدخل. يشترط consentGiven=true. لا يقبل المسار الصورة الأصلية ولا يحفظ نسخة خام.
- يتحقق Backend من نوع الصورة وحجمها وmagic bytes قبل قبولها؛ حدود الحجم والأبعاد وفك الصورة تضبط وفق H-06، ولا يعتمد أمنها على تحقق العميل.
- يتحقق Backend من أن Link صالح مبدئيًا فقط؛ يطبق `rasid-ai` كل قواعد SSRF وDNS وredirect في H-05 عند الجلب الفعلي. لا يكفي قبول URL في API للسماح بالاتصال به.
- عند Accept يحذف Backend لقطة AI ويبقي النص المنظف والفئة حتى الاستيعاب. عند Reject يبقى status فقط.
- AdminReportDetail: النص المنظف وanalysisSnapshot والفئة والموافقة والحالة وقرار المراجعة والملاحظة والتواريخ. لا يتضمن scanId أو نتيجة الفحص الحية. اللقطة تسمح بـ verdict/category/confidence/sources/agents كما هي، وsummary/reasons/extracted.claims بعد scrub؛ تحذف extracted.phones وextracted.entities وتختزل extracted.links إلى النطاق. تحذف اللقطة بعد القرار.
- AdminReportSummary: { id, status, submittedAt }؛ بلا نص أو بيانات هوية إضافية أو scanId.
- ReportSummary: { id, status, createdAt, reviewedAt? }. يحتفظ Rejected بالحالة لعرضها في «بلاغاتي» دون نص أو فئة أو لقطة؛ ويختفي Accepted من قائمة المستخدم بعد الاستيعاب وفك الربط.
- ScanSummary: { id, status, inputType, verdict, category, createdAt }؛ لا يظهر Cancelled في القائمة.
- TrendsReport: { from, to, byCategory:[{category,count}], unclassifiedCount, topDomains:[{domain,count}], byDay:[{date,count}] }. النطاق شامل UTC. `byCategory` يحوي قيم category الثلاث غير الفارغة فقط؛ و`unclassifiedCount` هو مجموع Completed التي يكون فيها `verdict=Unsure` و`category=null`. تشمل `byDay` كل Completed، ويجب أن يساوي مجموع `byCategory.count` زائد `unclassifiedCount` مجموع `byDay.count` في الفترة نفسها. تشمل النطاقات Suspicious وDangerous فقط. يستبعد Data Engineer نطاقات URL shorteners وقت التجميع بقائمة يملكها؛ ولا يعيد Backend في topDomains نطاقًا يقل عدده في الفترة المطلوبة عن k. هذا امتداد H-07 موصى به ويتطلب versioned API contract قبل التنفيذ.
- ScanTrendFacts: صف لكل Completed، بالأعمدة الحالية day (تاريخ UTC فقط)، category nullable، verdict، وdomain nullable؛ لا userId ولا scanId. تكون category null فقط عندما يكون verdict=Unsure ولا تكفي الأدلة لتصنيف المحتوى؛ لا تمثل enum جديدًا. domain هو النطاق المسجل وفق Public Suffix List وبأحرف صغيرة للرابط الأساسي: الرابط المدخل عند inputType=Link، وإلا أول عنصر في extracted.links بترتيب ظهوره، ويبقى null عند غياب الرابط. لا يستبعد Backend نطاقًا وقت الكتابة. يضيف Backend 2 الصف عند الاكتمال وبعد تطبيق migrations؛ لا صف لـ Failed أو Cancelled.
- TrendDailyCategoryCounts بمفتاح (day, category nullable) وcount لكل Completed: صفوف category غير الفارغة للفئات الثلاث، وصف `category=null` واحد لغير المصنف. لا يضيف صف null فئة enum جديدة. TrendDailyDomainCounts بمفتاح (day, domain) وcount لنتائج Suspicious وDangerous فقط بعد استبعاد shorteners وقت التجميع وفق القرار 23. ينشئ Backend 1 الجداول الثلاثة في migrations.
- اتصال خط البيانات عبر شبكة Compose الداخلية وبعد migrations؛ صلاحيات قراءة ScanTrendFacts والكتابة على جدولي التجميع فقط وفق القرار 30. يعيد pipeline بناء اليوم بمعاملة DELETE + INSERT دون تعديل facts؛ حذف المستخدم لا يزيل مساهمته من العدادات المجهولة.
- ModelQualityReport: { modelVersion, datasetVersion, testSetVersion, components:{llm,promptVersion,baselineVersion,embeddingModel}, evaluatedAt, metrics:{ category:{perClass:[{category,precision,recall,f1,support}],macroF1,weightedF1,confusionMatrix:{labels,rows}}, verdict?:{perClass:[{verdict,precision,recall,f1,support}],macroF1,weightedF1,confusionMatrix:{labels,rows}}, unsure:{rate,coverage} }, calibration?:[{metric,value}] }. modelVersion هو release identifier الذي يغطي مكونات النظام ونسختي البيانات والاختبار. `category` إلزامي للتقييم ذي labels المحتوى؛ أما `verdict` فيظهر فقط عندما توجد risk labels مستقلة؛ و`Unsure` يقاس كامتناع عبر rate/coverage لا كـ ground-truth category. هذا contract H-07 موصى به ويتطلب إصدارًا معلنًا في OpenAPI وSwagger قبل التنفيذ. يخزن Backend JSON ويعيد المقاييس والمصفوفة والمعايرة كما أصدرها Data Scientist. قبل أول تقرير يعاد 404 مع model_quality_unavailable.
- AlertSummary: { id, title, description, startsAt, endsAt, createdAt }; AlertDetail يعيدها كاملة.
- UserAdminSummary: { id, email, role, createdAt, status }. AuditLogItem: { id, actorId, action, targetType, targetId, createdAt }.

#### خريطة المستهلكين لكل Endpoint

| Endpoint أو مجموعة مسارات | الشاشة أو التدفق المستهلك |
|---|---|
| /api/auth/register و/api/auth/login و/api/auth/refresh و/api/auth/logout و/api/auth/me | التسجيل والدخول واستعادة الجلسة وعرض الحساب وحماية الصفحات. |
| POST /api/scans وPOST /api/scans/image وGET /api/scans/{id} | نموذج الفحص وشاشة التحميل والنتيجة وFlutter Share Target. |
| GET /api/scans وDELETE /api/scans/{id} وPOST /api/scans/{id}/cancel | سجل الفحوصات وحذف المحتوى فورًا وإلغاء الجاري؛ البلاغ المرتبط يبقى بنسخته المستقلة. |
| DELETE /api/users/me/data | إعدادات الحساب وتأكيد حذف البيانات. |
| POST /api/reports وGET /api/reports/mine | نموذج الإبلاغ والموافقة وشاشة «بلاغاتي». |
| GET /api/alerts وGET /api/alerts/{id} | صفحة التنبيهات وتفاصيل التنبيه. |
| POST /api/devices | تسجيل Android Push من Flutter؛ لا مستهلك ويب. |
| GET /api/admin/reports وGET /api/admin/reports/{id} وPUT /api/admin/reports/{id}/review | لوحة React 2 ولقطة البلاغ وقرار المراجعة. |
| GET /api/admin/stats/trends | لوحة الاتجاهات في React 2. |
| GET /api/admin/stats/model-quality | صفحة تقرير الإصدار في React 2. |
| GET /api/admin/users وPUT /api/admin/users/{id}/role | إدارة المستخدمين في React 2. |
| POST /api/admin/alerts | نموذج إنشاء التنبيه في React 2. |
| GET /api/admin/audit-logs | سجل العمليات في React 2. |

#### المسارات الداخلية

هذه المسارات لخدمة خطوط البيانات فقط، خارج Swagger الموجه للعملاء، ومقيدة بمفتاح خدمة من متغير بيئة وبشبكة Compose الداخلية. يملك Backend 1 جدول Reports ومساريه؛ لا يكتب Data Engineer مباشرة في جداول التطبيق.

| الطريقة والمسار | المستدعي | الطلب | النجاح |
|---|---|---|---|
| GET /internal/reports/accepted | rasid-pipelines بمفتاح الخدمة | لا يوجد | 200 [{ reportId, cleanedText, category }]؛ المقبول غير المستوعب فقط، بلا UserId أو ScanId أو timestamps |
| POST /internal/reports/{id}/outcome | rasid-pipelines بمفتاح الخدمة | `Ingested`: { outcome: Ingested, datasetVersion }؛ `Discarded`: { outcome: Discarded, datasetVersion? } | 204؛ Ingested يمسح UserId وScanId ويبقي النص والفئة؛ Discarded يحذف البلاغ |

| Endpoint داخلي | المستهلك |
|---|---|
| GET /internal/reports/accepted وPOST /internal/reports/{id}/outcome | Data Engineer pipeline بعد scrub ثانٍ ومراجعة؛ لا يستدعيهما عميل. |

#### عقد استيعاب البلاغات idempotent — baseline موصى به H-04 بانتظار موافقة الفريق

- `reportId` هو مفتاح idempotency الثابت. تنشئ `rasid-pipelines` معرّف نقطة Qdrant حتميًا `UUIDv5(RasidReportNamespace, reportId)`؛ إعادة المحاولة تكتب النقطة نفسها ولا تنشئ نقطة ثانية.
- `datasetVersion` يعرّف نسخة المصدر والمعالجة التي استوعبت البلاغ. يكون مطلوبًا في `outcome=Ingested`، ويظل اختياريًا فقط في `Discarded`. لا تغير إعادة المحاولة نسخة dataset لإدخال قائم.
- إذا نجح `upsert` وفشل `outcome`، يبقى البلاغ ظاهرًا في GET ويعاد تشغيل upsert بالـ point ID نفسه، ثم يعاد outcome. `Ingested` المكرر بالنسخة نفسها يعيد 204 بلا تغيير؛ النسخة المختلفة تعيد conflict وتحتاج عملية إعادة معالجة معلنة.
- لا تعدل `rasid-pipelines` Reports مباشرة. لإعادة بناء Dataset أو embeddings، تنشئ Collection جديدة بإعداد/version جديدين، تعيد إدخال المصادر المعتمدة، تتحقق، ثم تبدل `claims_current` وفق القرار 33. لا تبدل alias قبل نجاح القياس.

#### الأخطاء ورموز HTTP

جسم الخطأ { code, message, details?, traceId? }. لا تضع نص الرسالة أو الصورة أو الأسرار في رسائل الخطأ أو السجلات.

| error.code | HTTP | المعنى |
|---|---:|---|
| validation_error | 400 | جسم أو حقل أو معامل غير صالح. |
| unauthorized | 401 | المصادقة مفقودة أو غير صالحة. |
| forbidden | 403 | الدور لا يملك صلاحية العملية. |
| not_found | 404 | المورد غير موجود أو لا يملكه المستخدم. |
| conflict | 409 | تعارض في حالة المورد أو العملية. |
| file_too_large | 413 | الصورة تتجاوز الحد المسموح. |
| unsupported_media_type | 415 | نوع الملف غير مقبول. |
| image_unsupported | 422 | صورة غير قابلة للمعالجة. |
| rate_limited | 429 | تجاوز حد الطلبات. |
| ai_timeout | 504 | انتهت مهلة خدمة AI أو المزود الخارجي. |
| ai_unavailable | 503 | خدمة AI أو المزود غير متاح. |
| pii_scrub_failed | 422 داخليًا؛ ثم ScanResult=Failed | تعذر scrub الإلزامي أو فشل التحقق قبل إرسال محتوى إلى LLM أو embeddings خارجي؛ لا يكشف الرد العنصر الحساس. |
| internal_error | 500 | عطل داخلي غير مصنف. |
| model_quality_unavailable | 404 | لا يوجد تقرير جودة منشور بعد. |

فشل التحليل يظهر في ScanResult.status=Failed مع error؛ لا يعاد كـ 5xx من GET الحالة. يعاد Retry-After عند تجاوز المعدل إذا توفر. لا تكشف أخطاء 5xx التفاصيل الداخلية. أي error.code جديد تغيير عقد يعلن لجميع التراكات.

#### قواعد Polling والإلغاء

- نص ورابط: GET كل ثانيتين بحد أقصى 30 ثانية؛ صورة: كل 3 ثوانٍ بحد أقصى 90 ثانية.
- يتوقف العميل عند Completed أو Failed أو Cancelled. بعد 10 ثوانٍ يعرض رسالة طمأنة وزر إلغاء.
- عند انتهاء الحد يعرض العميل رسالة انتظار منتهية؛ يحول Backend الفحص العالق إلى Failed برسالة واضحة.
- يلغي Backend المهمة المعلقة أو يتجاهل نتيجة Python المتأخرة ويحذف المحتوى الملغى. يعتمد قرار الفشل أو الإلغاء على الحالة النهائية المخزنة، لا على وصول الرد أولًا.
- يعيد `BackgroundService` Jobs ذات `leaseUntil` المنتهي إلى Pending ما لم تكن تجاوزت حد المحاولات أو انتهت مهلة الفحص، وعندئذ تصبح Failed. هذه قاعدة baseline H-02 ولا تكتمل قبل موافقة الفريق على التنفيذ.

### 7. عقد خدمة AI وكيف يطابق Backend

تملك FastAPI تحليل الرسائل واستخراج الادعاءات وكتابة الحكم وOCR وRAG والقراءة من Qdrant والمصادر. rasid-ai وحدها تستدعي LLM API خارجيًا. يأتي provider واسم النموذج والمفتاح وحد الرموز وعدد المحاولات من الإعدادات؛ لا يستدعي .NET Backend المزود. لا يستشهد النموذج إلا بالأدلة المسترجعة، وضعف الدليل ينتج Unsure.

| طريقة ومسار FastAPI | الطلب | الرد |
|---|---|---|
| POST /v1/analyze/text | { content } | حقول التحليل وocrText=null |
| POST /v1/analyze/link | { url } | حقول التحليل وocrText=null |
| POST /v1/analyze/image | multipart file | حقول التحليل وocrText من الصورة |
| GET /v1/health | لا يوجد | { status: ok\|degraded, version, activeModel } |

~~~json
{
  "verdict": "Suspicious",
  "category": "Scam",
  "confidence": 0.71,
  "summary": "الرسالة فيها علامات تستدعي الحذر.",
  "reasons": ["الرابط لا يطابق الجهة المذكورة."],
  "sources": [
    { "type": "FactCheck", "title": "عنوان التحقق", "url": "https://example.org/check" },
    { "type": "ModelAnalysis", "title": "تحليل النظام", "url": null }
  ],
  "extracted": { "claims": [], "links": [], "phones": [], "entities": [] },
  "agents": {
    "messageAnalyzer": "Succeeded",
    "linkChecker": "Succeeded",
    "factResearcher": "Failed",
    "verdictWriter": "Succeeded"
  },
  "ocrText": null
}
~~~

- يمرر Backend حقول التحليل للعميل كما وردت ويحفظ ocrText داخليًا مع الفحص ولا يعيده. تحذف الصورة الأصلية بعد انتهاء الفحص ولا تحتفظ خدمة AI بصورة.
- تبني sources[] من الأدلة المسترجعة فقط. حمولة Qdrant التي يملكها Data Engineer هي sourceType وtitle وurl nullable وtext وcategory وsourceName وlicense وdatasetVersion وingestedAt؛ وتطابق قواعد المصدر في القرار 29.
- ملف embeddings المشترك mounted read-only. تقرأ الخدمة alias claims_current فقط، وتتحقق vectorSize عند البدء وترفض البدء عند عدم التطابق. يعرض /v1/health النموذج النشط.
- يسجل فشل وكيل واحد في agents ولا يوقف بقية المسار. إذا بقيت الأدلة كافية يعاد حكم مكتمل؛ وإذا لم تكف يكون Unsure مع Completed.
- فشل المزود أو rate limit أو timeout يرجع ai_unavailable أو ai_timeout ليربطه Backend بحالة Failed. يفرض rasid-ai حد رموز لكل طلب وعدد محاولات محدودًا من config.
- يقتصر ما يرسل للمزود على النص المنقح والادعاءات والأدلة اللازمة؛ لا يرسل هوية أو بيانات حساب. scrub قبل المزود متطلب إلزامي وفق H-01، ولا يبقى سؤالًا مفتوحًا.
- توثق OpenAPI الطلبات والردود والأخطاء؛ أي تغيير يتبع إدارة التغيير في القسم 12.

#### حماية PII قبل LLM أو embeddings خارجي — متطلب H-01

- يحتفظ Backend بمحتوى الفحص وفق سياسة الاحتفاظ الحالية، ويمنع ظهوره في logs أو AuditLogs أو cache keys أو رسائل الخطأ. يمرر الطلب داخليًا إلى `rasid-ai` بمفتاح الخدمة؛ لا يرسل Backend المحتوى إلى مزود خارجي.
- ينفذ `rasid-ai` scrub داخل الذاكرة مباشرة قبل استدعاء أي LLM أو embeddings خارجي. تشمل الحماية على الأقل: البريد، أرقام الهواتف، أرقام الهوية والحسابات والبطاقات، عناوين محددة، access/refresh tokens، كلمات السر، session identifiers، وأي معرّف يطابق patterns المشتركة. يراجع Backend 1 وData Engineer patterns وحالات الاختبار وفق القرارين 19 و21 و32.
- يستخدم redaction للبيانات التي لا يلزم معناها في التحليل، وplaceholder replacement ثابتًا داخل الطلب للكيانات التي يلزم اتساقها، مثل `[PHONE_1]`. لا تستخدم tokenization قابلة للعكس خارج ذاكرة الطلب. لا يحفظ mapping على القرص أو SQL أو Qdrant أو logs؛ إن أنشئ mapping مؤقت فيبقى في ذاكرة `rasid-ai` للطلب نفسه ويُتلف عند انتهائه، ولا يصل إليه أي عميل أو مزود أو Data Engineer.
- إذا تعذر تشغيل scrub أو التحقق منه، يفشل المسار fail-closed بـ `pii_scrub_failed` قبل أي استدعاء LLM أو embeddings خارجي. لا يعني نجاح patterns كشفًا كاملًا لـ PII؛ يوضح الإفصاح للمستخدم الحد المتبقي، وتراجع العينات المنقحة واختبارات false negatives دوريًا من دون الاحتفاظ بنص خام إضافي.
- يبقى OCR داخل `rasid-ai` وفق القرار 1. لا يرسل صورة إلى OCR خارجي في v1.0 ما لم يعتمد الفريق استثناءً مستقلًا يحدد الموافقة الصريحة ونقل الصورة وسياسة المزود والاحتفاظ؛ لا تحل redaction النصية محل هذا القرار.
- النص المنقح في Reports يخضع لمسح Backend الأول ثم مراجعة Data Engineer الثانية. لا يحول scrub الفاشل إلى بلاغ أو مثال تقييم أو prompt أو معرفة. تبقى مدة حفظ محتوى Scan والبلاغات وقواعد الحذف كما في القرارات 17 و24 و25؛ لا تضيف H-01 مخزن mapping أو مدة احتفاظ جديدة.

#### جلب URL آمن داخل Link Analyzer — متطلب H-05

- يتحقق Backend مبدئيًا من طول URL وصيغته، لكن `rasid-ai` هو نقطة الحماية الحاسمة قبل أي DNS أو اتصال. يقبل `http` و`https` فقط، ويرفض `localhost` وبيانات اعتماد ضمن URL والمنافذ غير المسموح بها وأي عنوان IP حرفي أو اسم نطاق لا يحل إلى عنوان عام صالح.
- يحل Link Analyzer سجلات A وAAAA بنفس resolver المقيّد الذي سيستخدمه الاتصال، ويرفض loopback وunspecified وmulticast وlink-local وRFC1918 وCGNAT وULA وعناوين شبكات Docker/Compose والعناوين المحجوزة وCloud metadata، بما فيها `169.254.169.254` وأسماء metadata المعروفة. لا يقبل العنوان إذا كانت نتيجة واحدة غير عامة.
- يعطل العميل HTTP الـ redirects التلقائية وenvironment proxies (`trust_env=false` أو ما يعادله). يفتح الاتصال إلى IP العام الذي تحقق منه فقط، ثم يتحقق من remote peer IP بعد الاتصال أنه هو IP الموافق عليه. يستخدم اسم المضيف الأصلي في `Host` وTLS SNI ولا يعيد DNS resolution غير مراقب أثناء الاتصال؛ يمنع ذلك DNS rebinding من تحويل الاتصال إلى عنوان داخلي.
- يعالج كل redirect يدويًا كـ URL جديد: يعيد فحص scheme/host/port وA/AAAA وIP والـ peer، ويحده إلى ثلاث تحويلات. يفرض connect timeout وread timeout وحد حجم استجابة أثناء streaming، ويغلق الجسم عند تجاوزه أو عند Content-Type غير آمن. لا يرسل response body إلى LLM بلا scrub. القيم الأولية المقترحة في سياسة الصور/الجلب أدناه تحتاج benchmark وموافقة تشغيلية.
- لا يسمح baseline باستخدام proxy عام أو متغير proxy بيئي لتجاوز هذا المسار؛ أي proxy صريح في المستقبل يحتاج توثيق عنوانه وسياسة allowlist وأن يبقى التحقق من target النهائي قائمًا. تطبق البنية في Compose/VPS سياسة outbound لا تمنح حاوية `rasid-ai` وصولًا إلى شبكات الخدمات الداخلية أو metadata؛ هذه طبقة دفاع إضافية وليست بديلًا من التحقق البرمجي. لا يجلب Data Engineer أو العميل الرابط نيابة عن الخدمة.

#### مشاركة البيانات مع التكاملات الخارجية

| التكامل | البيانات المرسلة | التقليل والخصوصية | الفشل والاحتفاظ |
|---|---|---|---|
| LLM Provider | النص المنقح والادعاءات المنقحة ومقتطفات الأدلة المسترجعة اللازمة فقط؛ لا UserId أو بريد أو token أو raw OCR أو mapping. | H-01 إلزامي؛ لا يرسل URL المستخدم الكامل افتراضيًا، وتقتصر الروابط على صفحة مصدر عامة عند الحاجة للاستشهاد. | `ai_timeout` أو `ai_unavailable` يؤديان إلى Failed؛ لا يعتمد provider قبل مراجعة retention/training/disclosure. |
| Embeddings Provider خارجي، إن اختير | query أو chunk منقح من محتوى المستخدم أو المعرفة، مع بلا معرفات أو mapping. | النموذج المحلي هو baseline في القرار 43؛ الخارجي يتطلب scrub وإفصاحًا ومراجعة retention قبل تفعيله. | فشل الاسترجاع قد ينتج `Unsure` إذا لم تكف أدلة أخرى؛ لا تحفظ الخدمة مفتاحًا أو محتوى في logs. |
| OCR Provider خارجي | لا يوجد في baseline v1.0. | يتطلب استثناءً معتمدًا منفصلًا: موافقة صريحة، نقل صورة، سياسة احتفاظ، وتهديدات metadata؛ لا تكفي redaction النصية. | لا يفعّل قبل القرار؛ فشله لا يبرر إرسال الصورة إلى مزود بديل تلقائيًا. |
| Threat Feeds | النطاق المسجل وURL مطبّع بلا userinfo أو query أو fragment، أو indicator أقل يكفي للمزود. | لا UserId أو محتوى رسالة أو نص OCR؛ لا يعرض للعميل سوى صفحة المصدر العامة. | فشل الوكيل يظهر في agents؛ قد يكتمل الفحص بـ `Unsure` عند ضعف الأدلة. |
| Fact Check APIs | claim مستخرج ومنقح وأقل سياق لازم للبحث، مع بلا بيانات حساب أو identifiers. | يراجع provider retention والخصوصية قبل التفعيل؛ لا يرسل نص الرسالة الكامل إن كفى claim. | فشل الوكيل لا يفشل Scan تلقائيًا؛ يخضع القرار لقواعد الأدلة و`Unsure`. |

يحدد Data Scientist وBackend 2 لكل مزود مختار شروط الاحتفاظ واستخدام الطلبات للتدريب ومكان المعالجة قبل التفعيل، ويسلم UX/UI نص الإفصاح الموافق. لا تتساوى التكاملات في البيانات المرسلة، ولا يعني الحد الأدنى للمشاركة أن المزود لا يحتفظ بطلبه؛ تمنع شروط غير مقبولة تفعيل المزود.

### 8. نظرة عامة على نموذج البيانات

| الجدول أو السجل | المحتوى والعلاقات الأساسية |
|---|---|
| Users | الحساب والدور والحالة وأوقات الإنشاء والتحديث. |
| RefreshTokens | تجزئة الرمز والمستخدم والجهاز/الجلسة والانتهاء والإبطال. |
| Scans | المستخدم وinputType وstatus ومحتوى نص/رابط/OCR الداخلي؛ يحذف المحتوى مع الفحص أو فور الفشل والإلغاء. لا تحفظ صورة دائمة. |
| ScanResults | verdict وcategory وconfidence وsummary وreasons وsources وextracted وagents؛ ويحفظ ocrText داخليًا ولا يعاد للعميل. |
| ScanJobs — H-02 موصى به | `scanId` فريد، state وattemptCount وnextAttemptAt وleaseUntil وworkerId وlastErrorCode ومرجع ملف الصورة المؤقت؛ سجل تشغيل دائم لا يعيد محتوى الفحص إلى worker بعد الحذف. |
| Evidence | المصادر المرتبطة بالنتيجة: النوع والعنوان والرابط وفق قواعد المصدر. |
| Reports | يملك Backend 1 دورة حياتها. تتضمن نسخة نص منظفة مستقلة ولقطة AI بقائمة سماح أثناء PendingReview، والموافقة والحالة والتواريخ وارتباطًا داخليًا اختياريًا بالفحص. لا تعتمد النسخة على Scan حي. بعد القرار يحذف snapshot؛ يبقى للمقبول النص والفئة حتى ingestion وللمرفوض status فقط. علامة ingestion الداخلية Pending أو Ingested؛ `reportId` مفتاح idempotency في H-04 المقترح. |
| ReviewDecisions | البلاغ والمشرف والقرار والتصنيف والملاحظة والتوقيت. |
| Devices | رمز Android Push المرتبط بالمستخدم؛ يحذف عند الخروج أو حذف الحساب. |
| AuditLogs | الفاعل والفعل والمورد والتوقيت للعمليات الحساسة. |
| ModelQualityReports | release identifier ومكونات التحليل ونسخ البيانات والاختبار وJSON المقاييس والمعايرة. |
| TrendIngestionLedger — H-03 موصى به | metadata تقنية في SQL Server: `keyVersion` و`dedupKey` HMAC-SHA-256 ووقت الالتزام وحالة الإدخال؛ قيد فريد على `(keyVersion, dedupKey)`، منفصل عن التحليلات ولا يحتوي UserId أو raw scanId أو نصًا أو fact. |
| ScanTrendFacts | صف مجهول لكل فحص مكتمل: day تاريخ UTC، category nullable فقط مع Unsure، verdict، domain nullable؛ بلا UserId أو ScanId، ولا تعدل facts بعد كتابتها. |
| TrendDailyCategoryCounts | تجميع يومي حسب category nullable لكل Completed؛ صف null يمثل unclassified ولا يضيف enum جديدًا. ينشئه Backend 1 ويكتبه Data Engineer ويقرأه Backend. |
| TrendDailyDomainCounts | تجميع يومي حسب domain لنتائج Suspicious وDangerous؛ ينشئه Backend 1 ويكتبه Data Engineer ويقرأه Backend. |
| rasid-pipelines-db | PostgreSQL لبيانات المنسق الوصفية فقط؛ لا يحوي بيانات التطبيق. |
| Qdrant payload | sourceType وtitle وurl وtext وcategory وsourceName وlicense وdatasetVersion وingestedAt؛ يملك Data Engineer تعريف الحمولة، وتكتب `rasid-pipelines` البيانات وتقرأها `rasid-ai`. |

يملك User فحوصاته والبلاغات غير المستوعبة والأجهزة والجلسات. ينشئ Report نسخة مستقلة عند الإرسال؛ لا يحتاج للمراجعة إلى نتيجة Scan حية. عند Ingested يمسح Backend UserId وScanId ويبقي النص والفئة؛ وعند Reject يحتفظ بسجل الحالة فقط. لا يعتمد مخزن المعرفة على رابط دائم إلى Users.

عند اكتمال الفحص، ينفذ Backend 2 وفق H-03 معاملة SQL واحدة: يقفل Scan الجاري، ويشتق مفاتيح HMAC لكل key version محتفظ به، ويتحقق من Ledger، ثم يكتب ledger وScanTrendFact المجهول وCompleted معًا. إذا حدث تعارض القيد الفريد، يعيد قراءة Ledger ويعامل الحدث كتكرار لا ينشئ fact جديدًا. إذا فشلت المعاملة فلا تثبت Completed أو ledger أو fact؛ يسترد BackgroundService Job وفق H-02. لا يحمل fact نفسه `scanId` أو `userId` أو نصًا. يقرأ خط `rasid-pipelines` الحقائق ويعيد بناء جداول اليوم وفق القرارين 23 و30. لا تزيل عملية حذف المستخدم مساهمته من الأعداد المجهولة. ينشئ Backend 1 الجداول الثلاثة للاتجاهات والـ ledger الموصى به في migrations؛ ولا يكتب Data Engineer في جداول التطبيق غير جدولي التجميع. تتصل بـ `Qdrant` خدمتا `rasid-ai` للقراءة والبحث و`rasid-pipelines` للكتابة فقط.

لا يحتوي `ScanJobs` أو `TrendIngestionLedger` على النص أو OCR أو UserId. يحذف Job المكتمل بعد فترة تشغيلية قصيرة يحددها الفريق، وتبقى صورة Job المؤقتة إلى TTL أو الحالة النهائية فقط. يحتفظ Ledger حتى انتهاء احتفاظ facts المقابلة أو حتى يستحيل replay لأي completion لها، أيهما أبعد؛ لا تنتهي metadata قبل facts. تحفظ مفاتيح HMAC في مخزن الأسرار/متغيرات البيئة المملوكة لـ Backend 2 خارج Git والسجلات. عند الدوران، يكتب الصفوف الجديدة بالمفتاح الحالي ويحتفظ بالمفاتيح السابقة للمدة نفسها؛ يفحص Backend جميع key versions المحتفظ بها قبل إدخال Ledger كي لا يسمح replay قديم بعد الدوران بتكرار fact. لا يفتح هذا السجل لـ Data Engineer أو العملاء.

### 9. الأمن والخصوصية

- **الموافقة:** يشترط consentGiven قبل إرسال البلاغ. تشرح الشاشة مراجعة المشرف واستخدام النص المنظف في datasets وعدم حفظ الصورة الأصلية وبقاء البلاغ المقبول المستوعب بعد إخفاء الهوية.
- **إفصاح المزود الخارجي:** يظهر عند التسجيل وقبل أول فحص أن محتوى الرسالة المنقح قد يحلله مزود LLM خارجي. يرسل rasid-ai النص المنقح والادعاءات والأدلة اللازمة فقط؛ ولا يرسل معرفات المستخدم أو البريد أو الرموز أو بيانات الحساب. يذكر النص أي embeddings خارجي بعد scrub. OCR الخارجي لا يعتمد في v1.0 إلا باستثناء منفصل وموافقة صريحة وسياسة احتفاظ موثقة.
- **تقليل البيانات:** scrub إلزامي داخل `rasid-ai` قبل أي LLM أو embeddings خارجي وفق H-01؛ لا ترسل هوية أو بيانات حساب أو mapping للمزود. لا ترسل الصور للمزود بعد استخراج النص؛ لا تخزن rasid-ai صورة.
- **نصوص الفحص:** يبقى نص الرسالة والرابط أو OCR في سجل الفحص حتى يحذفه المستخدم أو يحذف بيانات حسابه. تحذف المحتويات فورًا عند Failed أو Cancelled. احتمال انتهاء تلقائي للاحتفاظ سؤال مفتوح.
- **PII في البلاغ:** ينظف Backend 1 النص قبل حفظه ولا يحفظ نسخة خام. لا يرى Reviewer أو Admin إلا النص المنظف ولقطة AI. يراجع Data Engineer النص ثانية قبل ingestion؛ وإلى أن تحسم أرقام المحتالين والضحايا تزال كل أرقام الهواتف.
- **PII في السجلات والذاكرة:** لا يسجل Backend أو AI أو المنسق محتوى الفحص الخام أو النص قبل scrub أو mappings أو أسرار. تكون mappings، إن لزمت للـ placeholders، داخل ذاكرة طلب AI فقط ثم تحذف؛ لا يوجد mapping قابل للاسترجاع بعد انتهاء الطلب.
- **ملكية القواعد:** يسلم Data Engineer ملف الأنماط وحالات الاختبار المشتركة بين .NET وPython ويراجع التنظيف.
- **حذف الفحص:** يحذف DELETE /api/scans/{id} الفحص ومحتواه فورًا؛ لا يمس بلاغ PendingReview المستقل. بعد القرار يحذف نص ولقطة Rejected، ويحفظ Accepted النص والفئة إلى ingestion ويحذف اللقطة.
- **حذف كل البيانات:** يحذف Backend بيانات الحساب والفحوصات ورموز الأجهزة والجلسات والبلاغات غير المستوعبة. يبقى Accepted المستوعب بعد إزالة UserId وScanId؛ لا تحذف مساهمة المستخدم من العدادات المجمعة المجهولة.
- **المصادقة والصلاحيات:** JWT access مع refresh قابل للإبطال والتدوير. كل مورد مستخدم محصور بمالكه؛ Reviewer للمراجعة والاتجاهات والتنبيهات؛ Admin لإدارة الأدوار والجودة والتدقيق. يتحقق Backend من الدور.
- **الأسرار:** تحفظ مفاتيح API والإعدادات في متغيرات البيئة/مخزن أسرار. لا تضاف إلى Git أو العملاء أو السجلات. لا يسجل مفتاح LLM أو محتوى الطلب.
- **Rate limiting وCache:** يطبق Backend 2 حدودًا لكل مستخدم وكاشًا للمحتوى المتطابق مع عزل بيانات المستخدم. لا تكشف مفاتيح الكاش نصوصًا أو PII.
- **الاتجاهات:** الحقائق والتجميعات لا تحتوي معرف مستخدم أو فحص أو نص. حذف الحساب لا يزيل مساهمة مجهولة من العدادات؛ تخفي الواجهة النطاقات التي تقل عن k.
- **السجلات والتدقيق:** تسجل العمليات الحساسة والقرارات الإدارية دون محتوى الرسالة أو الصورة أو token؛ يسجل الفشل عبر traceId.
- **التكاملات الخارجية:** تحفظ مفاتيح Fact Check وThreat Feeds في الخادم ويرسل الحد الأدنى اللازم لكل مصدر.
- **لا حجب تلقائي:** تعرض الواجهة النتيجة كمعلومة ولا تحظر أو تحذف أو ترسل شيئًا نيابة عن المستخدم.

#### سياسة تحميل ومعالجة الصور — مقترح H-06

| الضابط | القاعدة المطلوبة | قيمة ابتدائية مقترحة بانتظار benchmark |
|---|---|---|
| الحجم والأنواع | يتحقق Backend من `Content-Length` عند توفره، وحد حجم فعلي أثناء stream، ويسمح JPEG وPNG وWebP فقط ما لم يوافق الفريق على صيغة أخرى. | 10 MiB كحد upload. |
| صحة المحتوى | يتحقق من magic bytes ثم يفك الصورة بمكتبة آمنة؛ لا يثق في MIME أو الامتداد وحدهما، ويرفض animated/متعدد الإطارات غير المدعوم. | أقصى ضلع 4096 وأقصى 16 مليون decoded pixels. |
| مقاومة الاستنزاف | يفحص الأبعاد قبل تخصيص صورة كاملة، ويضع حد الذاكرة/الزمن، ويرفض decompression bombs أو صورة لا يمكن فكها بـ `image_unsupported`. | مهلة فك ومعالجة محلية تقاس قبل التثبيت. |
| metadata | يزيل EXIF وmetadata قبل أي OCR خارجي أو حفظ مشتق؛ لا تستخدم الموقع أو الجهاز في التحليل. | لا يحتفظ metadata بعد المعالجة. |
| التخزين المؤقت | تحفظ الصورة في مسار خاص غير قابل للتقديم العام وباسم غير قابل للتخمين، ويملك `ScanJobs` مرجعها التشغيلي فقط. | TTL 15 دقيقة أو إلى الحالة النهائية، أيهما أسبق. |
| التنظيف والاسترداد | تحذف الصورة بعد النجاح والفشل والإلغاء؛ وعند restart يمسح scavenger الملفات بلا Job صالح ويعيد Job القابل للاسترداد أو يفشله بعد TTL. | فترة scavenger تضبط بعد benchmark. |

هذه قيم بدء مقترحة وليست حدود إنتاج معتمدة؛ يثبت Backend 1/2 وFlutter توافقها مع الأجهزة والـ VPS قبل اعتمادها. لا تتغير قيم API أو أنواع المدخلات بسبب الجدول.

### 10. مستويات الحكم وقواعد UX المشتركة

| `verdict` | العرض | نص التوجيه |
|---|---|---|
| `Safe` | أخضر + أيقونة صح + نص «آمن» | تذكير أن الفحص تقدير مبني على الأدلة. |
| `Suspicious` | أصفر/برتقالي + أيقونة تنبيه + «مشبوه» | نصيحة واضحة مثل «متدوسش على الرابط، وتأكد من المصدر». |
| `Dangerous` | أحمر + أيقونة تحذير + «خطير» | توجيه جاد وغير مخيف، مع الأسباب والمصادر. |
| `Unsure` | رمادي + أيقونة سؤال + «مش متأكد» | شرح أن الأدلة غير كافية؛ يمكن للمستخدم التحقق أو الإبلاغ. |

لا يعتمد الحكم على اللون وحده. تعرض الواجهة `summary` و`reasons` ومصادر قابلة للضغط عندما يكون لها `URL`؛ `ModelAnalysis` نص بلا رابط. تعرض `confidence` بوضوح ومن دون ادعاء اليقين. رسائل التطبيق بالعربية المصرية البسيطة، قصيرة وغير مخيفة، والخط قابل للتكبير.

#### الفصل بين verdict وcategory والتقييم — baseline موصى به H-07 بانتظار موافقة الفريق

- `verdict` هو **تقييم مخاطر** للطلب الحالي: `Safe` أو `Suspicious` أو `Dangerous` أو `Unsure`. لا يستنتج من اسم category وحده، ولا يعني `Safe` أن المحتوى صحيح قطعًا.
- `category` هو **تصنيف محتوى**: `Scam` أو `Misinformation` أو `Normal`. يحمل Dataset ونتيجة AI هذا المعنى فقط، ولا يساوي درجة الخطر. يكون `category=null` مسموحًا مع `verdict=Unsure` عندما لا تكفي الأدلة لتصنيف المحتوى؛ لا تضيف الوثيقة enum جديدًا.
- `Unsure` هو امتناع من الحكم عند نقص الأدلة أو فشلها، وليس فئة حقيقة افتراضية في Dataset. يقيَّم كـ coverage/abstention rate، وتعرض معه المقاييس الانتقائية للأحكام غير الممتنعة. إذا احتاج الفريق ground-truth للخطر، يوثق `riskLabel` منفصلًا في data contract المقترح ولا يخلط مع `category`.
- تحتوي datasets المعلَّمة على `category` من القيم الثلاث عند توفر تصنيف المحتوى. يبقى `riskLabel` اختياريًا ومنفصلًا عند وجود حقيقة خطر موثقة؛ لا تستخدم `Unsure` كـ label تدريب أو تقييم حقيقي. لا تدخل أمثلة لا يمكن تصنيفها إلا في قياس الامتناع أو عينة مراجعة، مع الحفاظ على عزل Test Set.
- يظل baseline النصي/link-risk مرجع مقارنة وإشارة بحث فقط. لا يدخل verdict الإنتاجي قبل قرار صريح يحدد نطاقه وحاجز الجودة؛ هذا السؤال مفتوح في H-07 وقسم Data Scientist.
- يقسم `ModelQualityReport` الموصى به `metrics.category` و`metrics.verdict` و`metrics.unsure` وفق العقد أعلاه. لا تنفذ Backend 2 أو React 2 هذا الامتداد قبل موافقة H-07 وتوثيق نسخة العقد في OpenAPI وSwagger.

### 11. البيئات وتوزيع الخدمات

الخدمات المنطقية وأسماء Compose:

| الخدمة | التقنية/الغرض | المالك |
|---|---|---|
| rasid-api | ASP.NET Core، REST، صلاحيات، SQL Server وتكامل AI ومنفذ ScanJobs الدائم المقترح | Backend 1 للنواة وBackend 2 للتكامل |
| rasid-ai | FastAPI/Python، OCR والوكلاء وRAG وLLM API | Data Scientist؛ هو المستدعي الوحيد للمزود |
| rasid-qdrant | Qdrant standalone | Data Engineer |
| rasid-db | SQL Server لبيانات التطبيق والاتجاهات | Backend 1 |
| rasid-pipelines | `Prefect` (قرار 40) | Data Engineer يملك Dockerfile والإعداد؛ Backend 2 يضيفه إلى root Compose |
| rasid-pipelines-db | PostgreSQL لبيانات orchestrator الوصفية فقط | Data Engineer يملك Dockerfile والإعداد؛ Backend 2 يضيفه إلى root Compose |

يملك Backend 2 root Compose و.env.example وCI. يملك Backend 1 Dockerfile وmigrations للـ API والجداول، بما فيها H-02/H-03 إن اعتمدت. يملك Data Scientist Dockerfile rasid-ai؛ ويملك Data Engineer Dockerfiles وإعدادات pipelines وقاعدة metadata وQdrant. SQL Server قاعدة بيانات التطبيق وسجل Jobs/Ledger الموصى بهما؛ PostgreSQL هو الاستثناء ويخزن metadata للمنسق فقط، ولا يضيف قاعدة بيانات تطبيق أخرى. لا تكتب خطوط البيانات في trends قبل تطبيق migrations.

**متغيرات البيئة والأسرار:** يملك Backend 2 قوالب .env.example. تشمل إعدادات rasid-ai RASID_LLM_PROVIDER وRASID_LLM_MODEL وRASID_LLM_API_KEY وRASID_LLM_TOKEN_BUDGET وRASID_LLM_MAX_RETRIES، وإعدادات URL/image limits المقترحة في H-05/H-06. قيمة المفتاح في أسرار البيئة لا Git. يستخدم RASID_INTERNAL_SERVICE_KEY للمسارات الداخلية. تضبط اتصالات SQL Server وQdrant وPostgreSQL من البيئة، ولا يطبع CI أو التطبيق هذه القيم أو المحتوى المنقح/الخام في السجلات.

يعمل React وFlutter خارج Compose ويقرآن API base URL من متغير بيئة. لكل مطور Compose محلي؛ يشارك الفريق VPS للعرض والاختبار. لا تحدد الوثيقة بيئة الإنتاج أو مزود الاستضافة النهائي.

اقتُرح ملف الإعداد `config/embeddings.json` ومتغير مسار البيانات `RASID_DATA_DIR`، وينتظران تأكيد `Backend 2` ضمن الاتفاقين 4 و9؛ أما بقية layout المستودع فيحددها `Backend 2`. تبقى تفاصيل التنفيذ المشار إليها في قسم الاتفاقات مفتوحة إلى حين التأكيد.

**بوابات CI والتحقق للتحصين:** إلى جانب regex parity وmanifest/Test Set checks المعتمدة، يضيف الفريق عند اعتماد H-02–H-07 اختبارات غير متصلة بالشبكات الحقيقية: restart وlease وlate result للفحص؛ completion مكرر لـ ledger؛ upsert ناجح ثم outcome فاشل؛ fixtures لعناوين SSRF وredirects وDNS؛ صور malformed/decompression-bomb آمنة؛ scrub fail-closed ومنع المحتوى من logs؛ ومقاييس verdict/category بإصدارات contract معلنة. لا تعد هذه الفحوص موجودة قبل تنفيذها؛ هي acceptance criteria للتراكات المذكورة.

### 12. إدارة التغيير

أي تغيير في `endpoint` أو `JSON` `field` أو enum أو صلاحية أو حالة أو polling أو `AI` `response` يعلن لجميع التراكات قبل الدمج. `Backend 1`/2 يحدثان `Swagger`، وعالم البيانات يحدث `OpenAPI` لخدمة `FastAPI` عند الحاجة، وتحدث أمثلة الردود واختبارات التكامل وخرائط الشاشات. لا يبدأ العميل تنفيذ عقد غير منشور. يسجل التغيير في سجل قرار/تغيير يوضح السبب والتأثير والمالكين.

## B. أقسام التراكات

### `Backend 1` — النواة الأساسية لـ `.NET`

**المسؤوليات**
- تنفيذ Clean Architecture وAuth والأدوار وتصميم SQL Server والعلاقات والترحيلات.
- ملكية دورة Reports كاملة: نسخة النص المنظف ولقطة AI المستقلة والمراجعة والاحتفاظ والحذف.
- تنفيذ المسارات الداخلية للبلاغات المقبولة، وتأمينها بمفتاح خدمة وشبكة Compose.
- تخزين نص/رابط/OCR مع Scan وعدم إعادة ocrText للعميل؛ حذف المحتوى مع الفحص أو فور Failed/Cancelled.
- إنشاء ScanTrendFacts وجداول التجميع في migrations، وتنفيذ PII scrub وregex parity على .NET.
- عند اعتماد H-02/H-03: إنشاء migrations لـ `ScanJobs` و`TrendIngestionLedger` داخل SQL Server التطبيق، مع القيود الفريدة والمعاملات التي لا تضيف `scanId` إلى facts المجهولة.

**المدخلات**
- عقد API وAI من Backend 2 وData Scientist.
- أنماط PII وحالات الاختبار وإعداد الاتجاهات من Data Engineer.
- متطلبات الموافقة والحذف والإفصاح من UX/UI.

**المخرجات**
- API وSwagger للعقود العامة، مع توثيق المسارات الداخلية منفصلًا.
- SQL schema وmigrations لScans وReports وScanTrendFacts وجداول الاتجاهات وتعليمات التشغيل.
- Dockerfile خدمة API وتدفقات حذف البيانات ولقطة البلاغ.
- عقد AdminReportDetail وAdminReportSummary بلا scanId، وModelQualityReport بحقول release components.

**القرارات ذات الصلة**
1–5، 15–17، 19–25، 27–30، 32.

**العقود والواجهات**
- يطبق القسم 6 ولا يتصل بـ Qdrant أو LLM مباشرة. يمرر حقول التحليل العامة ويحفظ ocrText داخليًا.
- يرى Reviewer وAdmin snapshot مستقلًا أثناء PendingReview؛ لا تعرض الإدارة scanId ولا نتيجة Scan حية.
- DELETE scan يحذف محتواه فورًا؛ يبقى البلاغ PendingReview بنسخته. بعد القرار يحذف النص واللقطة من Rejected، ويحذف اللقطة من Accepted.
- ينظف النص عند الاستقبال ويطبق patterns/test-cases؛ يحذف البلاغات غير المستوعبة ويمسح UserId وScanId عند Ingested.
- لا يكتب Data Engineer في جداول التطبيق غير جدولي التجميع.
- إحالة الاتفاق 3: يعتمد baseline H-04 أن outcome idempotent وأن `datasetVersion` مطلوب عند Ingested واختياري عند Discarded، مع تحديد حد أو pagination لـ GET /internal/reports/accepted وتأكيد بقاء reportId بعد Ingested؛ بانتظار اتفاق Backend 1 وData Engineer.

**تعريف الإنجاز**
- لكل endpoint مستهلك وصلاحية وschema؛ ومسارا البلاغ الداخليان مستهلكهما rasid-pipelines.
- تعمل دورة البلاغ حتى Ingested أو Discarded، مع حذف محتوى scan فورًا.
- تنشئ migrations الجداول الثلاثة للاتجاهات، ولا يوجد حقل هوية في ScanTrendFacts.
- تتطابق regex results في .NET وPython عبر CI.

**أسئلة ومخاطر مفتوحة**
- مدة refresh token وحد الصورة وpageSize وتفاصيل SQL migrations.
- هل يضاف انتهاء تلقائي لمحتوى الفحص؟ مع UX/UI والفريق.
- كيف تميز أرقام المحتالين من الضحايا؟ تزال كل الهواتف مؤقتًا.
- تفاصيل مسارات المستودع مع Backend 2.

### `Backend 2` — بوابة `AI` والمهام والتشغيل

**المسؤوليات**
- REST gateway بين .NET وFastAPI والمهل وإعادة المحاولة المحدودة وتحويل فشل AI وتجاهل الملغى ومنفذ Jobs الموحد للنص والرابط والصورة عند اعتماد H-02.
- إضافة ScanTrendFacts عند Completed؛ ينشئ Backend 1 الجدول في migrations. وفق القرار 23، يكون `domain` هو النطاق المسجل للرابط الأساسي (الرابط المدخل عند `inputType=Link`، وإلا أول عنصر في `extracted.links`، وإلا `null`) دون استبعاد shorteners وقت الكتابة.
- عند اعتماد H-02: تشغيل المنفذ الدائم للنص والرابط والصورة وclaim/lease/retry/recovery؛ وعند اعتماد H-03: استدعاء معاملة الإكمال التي تسجل ledger وfact مرة واحدة فقط.
- ملكية root Compose و.env.example وCI، بما فيها rasid-pipelines وrasid-pipelines-db.
- تركيب embeddings config read-only في الحاويات المطلوبة؛ امتلاك CI لفحوص regex وTest Set manifests.
- تخزين ModelQualityReport JSON من Data Scientist وخدمته دون استدعاء AI وقت الطلب.
- امتلاك Admin APIs والكاش المعزول وrate limiting لكل مستخدم والأسرار والتنبيهات وAndroid Push.

**المدخلات**
- API وSQL migrations من Backend 1؛ OpenAPI وhealth وإعداد AI وتقرير التقييم من Data Scientist.
- facts schema وpatterns/tests وconfig وDockerfiles من Data Engineer.
- متطلبات UI والخصوصية من UX/UI.

**المخرجات**
- rasid-api متكامل مع AI والمهام وDB وAdmin APIs.
- root Compose و.env.example وCI مع منسق البيانات وقاعدة metadata.
- CI لتشغيل regex parity وفحوص manifests وعزل Test Set.
- Swagger وأمثلة API لكل العملاء؛ ModelQualityReport مخزن ومعروض.
- Trends API من aggregate tables فقط، دون تعديل ScanTrendFacts.

**القرارات ذات الصلة**
3، 4، 10، 22، 26، 30، 32، 33، 36، 38، 40، 43.

**العقود والواجهات**
- يرسل التحليل إلى rasid-ai فقط؛ لا يتصل بـ Qdrant أو LLM provider.
- يكتب facts عند Completed بعد migrations ومع ledger H-03 المقترح، ويقرأ المجاميع ويحجب topDomains دون k للفترة المطلوبة.
- يضيف خدمتي pipelines إلى Compose و.env.example؛ تبقى Dockerfiles والإعداد لدى Data Engineer.
- يمرر components وtestSetVersion وdatasetVersion كما في تقرير المصدر.
- يدير مفتاح LLM في أسرار البيئة ويحقنه دون logging؛ يعزل cache لكل مستخدم.
- تفصيل إضافة `rasid-pipelines-db` بصورة `postgres:16` و`named volume` وسكريبت `pg_trgm` وتركيب `config/embeddings.json` ينتظر حسم الاتفاقين 4 و9؛ التقنية الأساسية وفق القرار 40.

**تعريف الإنجاز**
- تعمل مسارات النص والرابط والصورة مع polling والإلغاء والأخطاء.
- لا تكتب facts للفحوصات Failed/Cancelled أو قبل migrations.
- Compose يشغل PostgreSQL لبيانات المنسق فقط وSQL Server للتطبيق.
- CI يكشف اختلاف regex أو تغير/تداخل hashes للاختبار.
- يعرض endpoint الجودة تقرير release في React 2.

**أسئلة ومخاطر مفتوحة**
- اعتماد baseline `BackgroundService` الدائم في H-02 مع persistence/lease/recovery؛ أي بديل محتمل موثق حصريًا في سجل قرارات الفريق ويتطلب إدارة تغيير ومصدر حقيقة واحدًا للتنفيذ.
- قيم rate limit وcache وtimeouts بعد القياس.
- k الأولية بالتنسيق مع Data Engineer.
- latency والتكلفة وحدود مزود LLM مع Data Scientist.

### مهندس البيانات — `Data Engineer`

**المسؤوليات**
- تطبيق بوابة قبول المصادر (قرار 41) وتوثيق الترخيص والجودة وإدارة البلاغات المقبولة بموافقة؛ وحفظ سجل ملفات لكل مصدر يضم source/license/attribution/version/provenance/quality/status، مع كون كل مصدر غير متحقق منه مستبعدًا من أي build.
- إعداد knowledge base وbaseline data وprompt examples وTest Sets مع manifests وSHA-256.
- إنشاء `test_open` و`test_egy` وتثبيتهما؛ فحص overlap والتكرارات القريبة في كل build ومعايرة عتبة التشابه.
- إعداد بروتوكول جمع وتصنيف `test_egy` بعد حسم الاتفاق 5.
- امتلاك ملفات PII patterns وحالات الاختبار ومراجعة scrub الثانية.
- يملك تعريف حمولة `Qdrant` وملف embeddings config؛ ويجهز `rasid-pipelines` للإدخال وإنشاء المجموعات وإدارة alias، بينما تقرأ `rasid-ai` من alias وفق القرارات 6 و33 و40.
- تشغيل اتجاهات البيانات بقراءة ScanTrendFacts وكتابة جدولَي التجميع فقط.
- في H-04 المقترح: يستخدم `reportId` كمفتاح idempotency وUUIDv5 كنقطة Qdrant، ويعيد upsert نفسه بعد فشل outcome؛ لا يقرأ أو يكتب ScanJobs أو TrendIngestionLedger.
- تطبيق القرار 40: `Prefect` 3.x مع تثبيت الإصدار المحدد عند البناء بعد التحقق منه؛ وامتلاك Dockerfile والإعداد للخدمات.
- بدء القياس بالمرشح المحلي الأولي وفق القرار 43؛ والاعتماد النهائي بعد القياس والاتفاق 1.
- معايرة near-duplicate وإدارة ملف قائمة shorteners.

#### قرارات تنفيذية داخل المسار
- **ملف الإعداد (اقتراح بانتظار تأكيد الاتفاقين 4 و9):** الملف المقترح `config/embeddings.json` بصيغة JSON، يركبه Backend 2 للقراءة فقط. إن اختير E5 تضاف حقول اختيارية لبادئتي query وpassage.
- **مسار البيانات:** يقترح تخزين البيانات خارج Git في `$RASID_DATA_DIR/<name>/<version>/`، بقيمة `./data` محليًا و`/srv/rasid-data` على VPS، ويمرر كمتغير بيئة؛ يؤكد Backend 2 مسار الربط النهائي.
- **manifests وTest Sets:** تحفظ manifests وSHA-256 في Git وفق القرار 34. تركب Test Sets للقراءة فقط (`:ro`) ويفحص CI ثبات hash؛ لا يعتمد على chmod لأن بيئة الفريق Windows.
- **النسخ والتخزين:** نسخة احتياطية ثانية مشفرة خارج الجهاز الأساسي عند إصدار كل نسخة بيانات؛ `restic` اقتراح يتحقق منه قبل اعتماده، بما في ذلك ملاءمته وطريقة حفظ مفاتيحه. لا يقترح نسخ Qdrant احتياطيًا لأنه يعاد بناؤه من البيانات والإعداد بأمر واحد موثق. لا يستخدم DVC في النسخة الأولى.
- **near-duplicate:** تطابق تام بعد التطبيع، ثم تشابه نصي على n-grams و`cosine` بالنموذج المعتمد. تسحب أزواج حقيقية قريبة من الحد وتعنون يدويًا (نفس الادعاء أم لا)، ثم تختار عتبة تحقق recall لا يقل عن 95% للتكرارات الحقيقية في العينة، دون أزواج مولدة. إلى حين المعايرة، `cosine ≥ 0.90` تخمين مؤقت يستبدله القياس؛ ويفشل البناء إذا تجاوز أي زوج هذه القيمة المؤقتة.
- **shorteners (الاستبعاد وقت التجميع):** ملف `data-platform/contracts/trends/shorteners.txt`؛ مصدر القائمة المقترح قائمة SpamAssassin للخدمات النشطة (مصدر النسخة والتغطية يتحقق منهما). يستبعد Data Engineer النطاق المطابق للقائمة عند تجميع domain counts. يعمل المجمّع بأمان سواء كان `domain` فارغًا أو مملوءًا: يتجاهل null ويفحص القيمة غير الفارغة قبل ضمها للتجميع. تضم القائمة الأولية المقترحة: `bit.ly`, `bitly.com`, `tinyurl.com`, `is.gd`, `ow.ly`, `buff.ly`, `rebrandly.com`, `cutt.ly`, `shorturl.at`, `t.ly`, `bl.ink`, `bit.do`, `clck.ru`. لا تستبعد المختصرات التابعة لشركة بعينها مثل `amzn.to` في النسخة الأولى، وتراجع بعد بيانات حقيقية.
- **قيمة k (اقتراح بانتظار تأكيد Backend 2 في الاتفاق 6):** القيمة الأولية المقترحة 5 من config ولا تنزل عن 3؛ تراجع بعد قياس نسبة الصفوف المخفية في بيانات حقيقية.
- **استيعاب البلاغات (baseline H-04 بانتظار الاتفاق 3):** `upsert` في Qdrant بمعرف نقطة ثابت محسوب بـ UUIDv5 من `reportId`، ثم POST outcome؛ يحمل Ingested `datasetVersion` إلزاميًا وDiscarded قد يحمله اختياريًا؛ يعاد التشغيل بأمان دون نقاط مكررة.

**المصادر المرشحة (كلها خارج builds حتى التحقق والتسجيل):** الأوصاف والأعداد أدناه معلومات مرشحين وليست اعتمادًا.

| المصدر | الاستخدام المحتمل | ما يتحقق منه |
|---|---|---|
| AraFacts | يذكر وصف المرشح 6,121 claim من 5 مواقع تحقق عربية؛ مناسب لتقسيم claim/fact-check. | عدد الادعاءات، المواقع والأصل، الترخيص والإسناد. |
| Matsda2sh على HuggingFace | يوصف بأنه مصري وملف JSON نحو 8 MB؛ مادة مصرية محتملة بعد اجتياز بوابة القرار 41. | الوصف والحجم، الترخيص Apache-2.0 المعروض، وحقوق محتوى الموقع الأصلي. |
| AFND | تذكر بيانات المرشح 606,912 مقالًا من 134 موقعًا وترخيص CC BY 4.0؛ يوصف تصنيفه بأنه ضعيف على مستوى الموقع وغير متوازن؛ للـ baselines فقط بتقسيم بالمصدر، ولا يدخل Test Sets. | الأعداد والأصل والترخيص وجودة التصنيف واختلال الفئات. |
| VERA-ARAB | مصدر معلق ولا يدخل أي build قبل التحقق. | شروط X لإعادة التوزيع، والترخيص، وأصل النص. |
| ASLC-448 | مصدر معلق ولا يدخل أي build قبل التحقق. | أصل النص (الصوت متولّد)، والترخيص، وحجم العينة وملاءمتها للرسائل. |
| مجموعات SMS العربية | مصدر معلق ولا يدخل أي build قبل التحقق. | الإتاحة والترخيص وأصل الرسائل. |

- **حجم العينة:** ملاحظة إحصائية تقريبية: عند 100 و150 و200 مثال لكل فئة، يكون نصف عرض فاصل الثقة 95% لنسبة 0.8 نحو 7.8 و6.4 و5.5 نقطة على الترتيب.

**المدخلات**
- GET /internal/reports/accepted بعد scrub الأولي.
- احتياجات البحث من Data Scientist وBackend 2، ومخطط الجداول من Backend 1.
- Compose وCI من Backend 2.

**المخرجات**
- datasets بإصدارات وmanifest لكل ملف وlicense وlabel guide.
- Test Set manifest وpatterns/tests وقيود عدم التداخل.
- Qdrant payload: sourceType, title, url nullable, text, category, sourceName, license, datasetVersion, ingestedAt.
- embeddings config read-only بحقول modelId/modelSlug/version/vectorSize وalias نشط.
- outcome للبلاغ إلى Backend 1 بعد المراجعة الثانية: Ingested مع datasetVersion إلزامي، أو Discarded مع datasetVersion اختياري؛ دون كتابة Reports مباشرة.
- daily aggregates وDockerfile/config لخدمات pipelines وقاعدة metadata.

**القرارات ذات الصلة**
6–8، 12، 14، 17، 19، 21، 23، 24، 26–35، 40–43.

**العقود والواجهات**
- يستخدم المسارين الداخليين بمفتاح خدمة وشبكة Compose؛ GET لا يعيد UserId أو ScanId أو timestamps.
- لا يكتب بقاعدة التطبيق غير جدولي التجميع؛ يقرأ facts بعد migrations.
- يعيد تجميع اليوم بمعاملة DELETE ثم INSERT؛ لا يعدل facts ولا يعيد حساب مساهمات المحذوفين.
- يمنع CI Test Set وتكراراته من knowledge base وbaselines وprompts.
- يركب embeddings config للقراءة فقط ويبدل alias بعد القياس.
- patterns والتطبيع وحالات الاختبار هي مرجع .NET وPython.

**تعريف الإنجاز**
- مجموعتا الاختبار مجمدتان وذات hashes؛ كل رقم تقييم مرتبط بإصدار Test Set.
- يفشل البناء عند overlap في أي dataset أو prompts.
- يكتمل handoff للبلاغ بعد المرور الثاني وoutcome دون كتابة Reports مباشرة.
- المجاميع مجهولة ومتوافقة مع الحقائق؛ Qdrant payload والalias وvectorSize متوافقة.
- يوثق سجل المصادر لكل مصدر مع حالته والترخيص والإسناد والإصدار والأصل والجودة؛ وتظل المصادر غير المتحقق منها خارج أي build.
- يوثق معايرة near-duplicate؛ وإعادة تشغيل خط الاستيعاب لا تنشئ نقاط Qdrant مكررة.
- يوثق موقع التخزين والنسخ الاحتياطية بعد تأكيد المقترح ذي الصلة.

**أسئلة ومخاطر مفتوحة**
- يتبع اختيار المنسق القرار 40؛ يتحقق من توثيق PostgreSQL metadata وإصدار Prefect المحدد عند البناء.
- التحقق من تراخيص المصادر وأصلها، وأثر استبعاد النصوص المترجمة على حجم فئة Scam؛ تنظر بروتوكولات الجمع والتصنيف ضمن الاتفاق 5، وتظل المصادر المعلقة خارج البناء وفق القرارين 41 و42.
- القياس الفعلي لعتبة near-duplicate؛ ومراجعة قائمة shorteners بعد بيانات حقيقية، مع تطبيق الاستبعاد وقت التجميع وفق القرار 23.
- الاعتماد النهائي لنموذج embeddings بعد القياس وفق القرارين 8 و43 وميزانية VPS المقترحة في الاتفاق 1.
- تأكيد مسار البيانات وملف الإعداد وشجرة المستودع والنسخ الاحتياطية من Backend 2 وData Engineer عبر الاتفاقين 4 و9؛ ينظر في مقترح restic بعد التحقق.
- التمييز بين أرقام المحتال والضحية؛ تزال كل الهواتف مؤقتًا.
- راجع الاتفاقات المفتوحة قبل التنفيذ، ولا سيما 1 و2 و3 و4 و5 و6 و9.

### عالم البيانات — `Data Scientist`

**المسؤوليات**
- بناء rasid-ai عبر FastAPI وعقودها ووكلائها: تحليل الرسائل، فحص الروابط، بحث الحقائق، كتابة الحكم وOCR.
- بناء RAG داخل `rasid-ai` بالقراءة من `Qdrant` وربط Threat Feeds وFact Check؛ إعداد prompts وإصداراتها وقصر الاستشهاد على الأدلة المسترجعة.
- استدعاء LLM API الخارجي من rasid-ai وحدها عبر config وأسرار البيئة.
- تطبيق H-01 scrub في الذاكرة قبل كل LLM أو embeddings خارجي، وتطبيق H-05 عند Link fetching؛ لا يسجل المحتوى أو mappings ولا يمنح LLM وصولًا إلى URL غير متحقق منه.
- إعداد baseline نصي TF-IDF/logistic regression وbaseline مخاطر روابط بخصائص URL/domain، وقياسهما مقابل النظام.
- تقييم embeddings بالتوازي مع مرشح Data Engineer؛ تنفيذ ablation ومقاييس الفئات والمعايرة وتقييم الشرح.
- إصدار evaluation JSON بعد كل تقييم بمعرف release يغطي LLM وprompt وbaseline وembedding وdataset وTest Set versions.
- إبلاغ Data Engineer بمشكلات البيانات التي تظهر في التقييم وإعداد baselines.

**المدخلات**
- datasets وtest_open/test_egy وmanifests وlabel guide من Data Engineer.
- البلاغات بعد Backend scrub ومراجعة Data Engineer؛ لا نص تقارير خام.
- Qdrant payload وembeddings config read-only وalias claims_current.
- عقود Backend والمهل والأخطاء والبيئة من Backend 1/2، ونصوص الخصوصية من UX/UI.

**المخرجات**
- rasid-ai OpenAPI وDockerfile و/v1/health مع activeModel وschema يتضمن ocrText.
- prompts بإصداراتها وbaseline classifier files وإصداراتها إلى Backend 2.
- evaluation JSON: modelVersion release identifier وdatasetVersion وtestSetVersion وcomponents { llm, promptVersion, baselineVersion, embeddingModel } وmetrics وconfusionMatrix وcalibration.
- أمثلة النتائج وUnsure والفشل الجزئي وprovider error إلى Backend 2 وUX/UI.
- retrieval measurements ومشكلات البيانات إلى Data Engineer.

**القرارات ذات الصلة**
3، 5–8، 12، 14، 15، 28، 29، 31، 33، 35–43.

**العقود والواجهات**
- تعيد FastAPI حقول التحليل وagents؛ تعيد ocrText للصورة وتحفظه Backend دون عرضه.
- تبني sources[] من الأدلة المسترجعة وQdrant payload وفق القرار 29.
- تقرأ rasid-ai alias claims_current وتتحقق vectorSize؛ health يعرض activeModel.
- provider/model/token budget/retry bound من config؛ المفتاح من أسرار البيئة. لا ترسل الخدمة هوية أو بيانات حساب.
- provider failures تظهر ai_timeout/ai_unavailable؛ الضعف Unsure وفشل وكيل واحد ظاهر ولا يفشل Scan.
- تستبعد المعرفة وbaseline وprompt builds أمثلة Test Set وتكراراتها القريبة؛ كل تقييم يذكر نسخة الاختبار والأرقام الرئيسية من test_egy.

**تعريف الإنجاز**
- endpoints والردود والأخطاء وhealth موثقة في OpenAPI.
- يتحقق rasid-ai من embeddings عند البدء ويقرأ alias فقط.
- يحتوي كل report إصدارات المكونات والبيانات والاختبار.
- يشمل التقييم per-class precision/recall/F1 وconfusion matrix وcalibration وablation ومقارنة baselines على المجموعتين وتقييم الشرح.
- يثبت CI عدم دخول Test Set، وتظهر حالات كل الوكلاء؛ لا تخزن rasid-ai صورًا.

**أسئلة ومخاطر مفتوحة**
- اختيار مزود LLM واسم النموذج بعد مراجعة شروط الاحتفاظ بالبيانات واستخدامها لتحسين الخدمة وH-01.
- اختيار OCR محلي أو عبر مزود وأثر الخصوصية.
- قياس false negatives لـ PII patterns ومراجعة حدود scrub مع Backend 1؛ لا يرسل محتوى غير منقح إلى LLM أو embeddings خارجي وفق H-01.
- latency مقابل polling وحد الرموز والتكلفة مع Backend 2.
- هل تدخل baseline classifiers في الحكم الإنتاجي أم للمقارنة فقط؟
- confidence threshold وكفاية الأدلة لـ Unsure وأثر فشل كل وكيل.

### `Frontend React 1` — الموقع العام

**المسؤوليات**
- واجهة عربية RTL لفحص النص/الرابط/الصورة وعرض النتيجة والسجل والإبلاغ.
- عرض التنبيهات داخل الموقع وحالات التحميل والفشل وUnsure.
- إعدادات الخصوصية وحذف الفحص والحساب وإفصاح المزود قبل أول فحص.

**المدخلات**
- Swagger وحالات Backend ورسائل UX/UI وفشل المزود من Data Scientist.
- قواعد حذف النص والبلاغ والإفصاح من Backend.

**المخرجات**
- صفحات الموقع وAPI base URL من environment variable؛ خريطة الصفحات والحالات إلى UX/UI.

**القرارات ذات الصلة**
1–5، 9، 11–13، 15–18، 22، 24، 25، 28، 37، 38.

**العقود والواجهات**
- يستهلك auth وscans وreports وalerts وحذف بيانات المستخدم.
- يوضح أن سجل الفحوصات يحتفظ بنص الرسالة حتى حذفه، وأن حذف Scan يمحو المحتوى مع بقاء نسخة PendingReview للمراجع.
- يعرض إفصاح المزود عند التسجيل وقبل أول فحص ورسائل ai_timeout وai_unavailable و`pii_scrub_failed` بصياغة لا تكشف PII؛ لا يعرض ocrText ولا ينفذ Web Push.
- يوقف polling عند الحالات النهائية ولا يعيد تشغيل Scan من العميل عند timeout؛ يعرض حالة انتظار منتهية ويتيح الإلغاء/التحديث وفق العقد.

**تعريف الإنجاز**
- لكل endpoint مستهلك؛ لكل شاشة loading/empty/error/success.
- يشرح حذف الفحص والحساب الأثر الفعلي ولا يعرض المحتوى المحذوف.
- يظهر إفصاح الخصوصية قبل أول فحص ولا يعتمد الحكم على اللون.

**أسئلة ومخاطر مفتوحة**
- اعتماد صفحة تفاصيل التنبيه و«بلاغاتي» مع UX/UI.
- هل يضاف انتهاء تلقائي لنصوص الفحوصات؟ مع Backend 1 والفريق.

### `Frontend React 2` — لوحة الإدارة والتحليلات

**المسؤوليات**
- لوحة مراجعة البلاغات ولقطات AI والاتجاهات وتقرير الإصدار والمستخدمين والتنبيهات والتدقيق.
- تطبيق الصلاحيات والفلاتر والترقيم وتأكيد العمليات الحساسة.

**المدخلات**
- Admin APIs من Backend 2، لقطة البلاغ من Backend 1، التقرير من Data Scientist، الاتجاهات من Backend 2، التصميم من UX/UI.

**المخرجات**
- لوحة API تعرض release identifier وdatasetVersion وtestSetVersion وcomponents.
- مواصفات الحقول والصفحات النهائية إلى UX/UI.

**القرارات ذات الصلة**
3، 5، 15، 17، 19، 22–24، 27–30، 39.

**العقود والواجهات**
- تعرض النص المنظف ولقطة البلاغ فقط؛ لا scanId ولا ScanResult حي.
- تعرض byCategory و`unclassifiedCount` وtopDomains وbyDay؛ توضح أن غير المصنف ليس فئة محتوى، وتحجب topDomains دون k.
- تعرض ModelQualityReport المخزن مع إصدارات البيانات والاختبار والمكونات.
- تخفي صفحات Reviewer أو Admin وفق مصفوفة الصلاحيات؛ لا تفترض أن Admin يرث Reviewer قبل حسم H-08.

**تعريف الإنجاز**
- لكل endpoint صفحة وحالات empty/loading/error/success.
- لا تظهر PII أو نص خام أو scanId؛ ولا تعرض الاتجاهات محتوى مستخدم.
- يظهر مصدر وإصدار تقرير الجودة.

**أسئلة ومخاطر مفتوحة**
- Backend 2 يثبت صلاحيات endpoints.
- تراجع UX/UI عرض Accepted حتى اختفائه بعد ingestion.

### `Flutter` — `Android`

**المسؤوليات**
- تطبيق Android وWhatsApp Share Target ورفع النص والرابط والصورة.
- عرض نتيجة الفحص والسجل والإعدادات والإبلاغ ومشاركة التحذير.
- استقبال Android Push وتسجيل الجهاز وحذف token عند الخروج.

**المدخلات**
- Swagger وحالات Backend، شاشات UX/UI، ضوابط الحذف والموافقة والإفصاح.

**المخرجات**
- تطبيق Android وتجربة Share Target وقائمة الصفحات والحالات للفريق وUX/UI.

**القرارات ذات الصلة**
1، 2، 4، 9–13، 15–18، 22، 24، 25، 28، 37، 38.

**العقود والواجهات**
- يستهلك scans وreports وalerts وdevices ومسارات المستخدم.
- يوضح أن النص يبقى في سجل الفحوصات حتى حذفه ويعرض إفصاح المزود عند التسجيل وقبل أول فحص.
- يشرح أن حذف الفحص يمحو المحتوى فورًا وتبقى نسخة PendingReview المستقلة؛ لا يعرض ocrText.
- Share Target طبقة Android معزولة عن بقية Flutter.
- يتحقق العميل مبكرًا من الحجم والصيغة لتحسين التجربة فقط؛ يبقى تحقق Backend وAI في H-06 هو الحاجز الأمني. لا يعيد polling تشغيل Job ولا يعرض تفاصيل scrub الداخلية.

**تعريف الإنجاز**
- تصل مشاركة WhatsApp للتأكيد والفحص؛ لا ترفع الصورة قبل طلب المستخدم.
- تغطية انقطاع الشبكة والملف الكبير والفشل وUnsure والإلغاء وفشل المزود.
- نصوص الخصوصية والحذف واضحة ولا تخزن صورة بعد تسليمها؛ لا يقال إن iOS جاهز.

**أسئلة ومخاطر مفتوحة**
- اختبار اختلاف Intent لمشاركة الصور على أجهزة Android.
- هل تعتمد مهلة احتفاظ تلقائية لنص الفحص؟ مع Backend 1 وUX/UI.
- iOS هدف مستقبلي غير مضمون.

### `UI/UX`

**المسؤوليات**
- مقابلات وبحث المستخدم وuser journeys وخرائط الشاشات.
- نظام تصميم RTL وأيقونات وخطوط قابلة للتكبير وaccessibility.
- نصوص الأحكام والفشل والإبلاغ والموافقة والإلغاء والخصوصية، وجولتا اختبار استخدام.

**المدخلات**
- حقول API والحالات من Backend؛ الأدلة والوكلاء وفشل المزود من Data Scientist.
- قيود Android Share Target من Flutter وحقول الاتجاهات واللقطات من React 2.

**المخرجات**
- Figma وtokens وأيقونات ونصوص معتمدة إلى Flutter وReact 1/2.
- خريطة شاشة ومستهلِك لكل endpoint.
- نص إعدادات وخصوصية يقول إن سجل الفحوصات يحتفظ بنص الرسالة حتى حذفه، وإنه يحلل عبر مزود AI خارجي عند التسجيل وقبل أول فحص.
- نص حذف الفحص يوضح حذف المحتوى فورًا وبقاء نسخة PendingReview؛ ونص الموافقة يشرح scrub والاستيعاب وبقاء Accepted المجهول.

**القرارات ذات الصلة**
1–5، 11–19، 22، 24، 25، 27، 28، 30، 37، 38.

**العقود والواجهات**
- يستند التصميم إلى ScanResult وReportSummary وAdminReportDetail snapshot وTrendsReport.
- لا يظهر ocrText أو scanId في الإدارة؛ ModelAnalysis نص بلا رابط.
- يعرض فشل المزود وUnsure وإفصاحه عند التسجيل وقبل أول فحص.

**تعريف الإنجاز**
- لكل شاشة endpoint أو توضيح أنها ثابتة؛ لكل endpoint مستهلك أو توصية إزالة.
- تعتمد شاشات الحكم والفشل والإلغاء والبلاغ والموافقة والحذف والإفصاح.
- يتضمن التسليم Figma والمكونات والنصوص والأيقونات ونتائج الاستخدام.

**أسئلة ومخاطر مفتوحة**
- اعتماد «بلاغاتي» وتفاصيل صفحة التنبيه.
- مراجعة الموافقة والخصوصية أخلاقيًا قبل جمع بيانات حقيقية.
- تحديد انتهاء تلقائي للنصوص مع Backend 1 والفريق.

## C. الملاحق

### الملحق A — مصفوفة التبعيات والتسليم

| المالك | يسلم | المستلم | الترتيب/بوابة التسليم |
|---|---|---|---|
| Backend 1 | OpenAPI/Swagger وSQL migrations لـ Scans وReports وScanTrendFacts وجدولي الاتجاهات والمسارات الداخلية | Backend 2 والعملاء وData Engineer | migrations قبل Compose وخط الاتجاهات؛ الداخلي خارج Swagger العام |
| Data Engineer | datasets/manifests/SHA-256/Test Sets/label guide/PII patterns/tests/Qdrant payload/embeddings config | Data Scientist وBackend 1/2 | Test Set قبل أي build؛ CI يمنع overlap؛ config read-only |
| Backend 1 | GET /internal/reports/accepted وPOST /internal/reports/{id}/outcome | rasid-pipelines | بعد قبول المراجع والمرور الثاني؛ outcome يعدل lifecycle عبر API |
| Backend 2 | ScanTrendFacts عند Completed وواجهات trend aggregates وk filter | Data Engineer ثم React 2 | بعد migrations؛ الحقائق بلا هوية ولا تعدل |
| Data Engineer | aggregates بصلاحية SELECT facts وSELECT/INSERT/UPDATE/DELETE على جدولي التجميع فقط | Backend 2 وReact 2 | شبكة Compose داخلية؛ DELETE + INSERT لليوم داخل معاملة |
| Data Engineer | Dockerfiles وإعداد rasid-pipelines وrasid-pipelines-db PostgreSQL | Backend 2 | Backend 2 يضيفهما إلى root Compose و.env.example |
| Data Scientist | rasid-ai OpenAPI وDockerfile وhealth وocrText وprompts/baselines وevaluation report JSON | Backend 2 وUX/UI | تقرير لكل تقييم مع release وdataset وTest Set versions |
| Backend 2 | Compose و.env.example وCI وgateway وrate limiting/cache وModelQualityReport storage | كل التراكات | LLM secrets لا تدخل Git أو logs |
| UI/UX | Figma وtokens ونصوص الموافقة والإفصاح والحذف | Flutter وReact 1/2 | بعد أمثلة API وقواعد الخصوصية |
| React 1/2 وFlutter | الصفحات والحالات النهائية | UI/UX | قبل إغلاق التصميم |
| Flutter | Android Share Target وdevice token flow | Backend 2 وUX/UI | التكامل الرأسي الأول |
| Backend 2 والفريق | مواصفات VPS (ذاكرة/CPU/قرص) قبل اعتماد النموذج المحلي | Data Engineer ومالكو العرض | الاتفاق 1 مفتوح؛ فحص القبول قبل اعتماد النموذج المحلي |
| Backend 2 والفريق | بيئة التطوير على Windows قبل أول Compose محلي | كل التراكات | الاتفاق 9 مفتوح؛ تأكيد مسارات التخزين والتشغيل |
| Data Engineer | بروتوكول test_egy بعد الاتفاق 5 | Data Scientist والفريق | بوابة قبل التقييم النهائي وجمع البيانات |
| Backend 2 | Docker build/run instructions | كل التراكات | مع أول Compose بمساعدة Data Engineer |

#### مصفوفة تكامل التحصين v1.0

| Producer Track | Consumer Track | Contract / Artifact | Responsibility | Dependency |
|---|---|---|---|---|
| Backend 1 | Backend 2 | migrations لـ `ScanJobs` و`TrendIngestionLedger` عند اعتماد H-02/H-03 | قيود uniqueness والمعاملات وملكية SQL Server | موافقة H-02/H-03 قبل التنفيذ |
| Backend 2 | Data Scientist | Job claim، request lifecycle، وإلغاء خادمي بلا `cancellationToken` في v1.0 | ينفذ Job واحدًا لكل `scanId`؛ وقد يستمر AI عن بُعد لكن نتيجة terminal المتأخرة لا تكتب شيئًا | عقد FastAPI الحالي وقرار المنفذ الدائم |
| Data Scientist | Backend 2 وUX/UI | `pii_scrub_failed` وسلوك fail-closed وحدود URL/image | لا يكشف نوع أو قيمة PII؛ Backend يحولها إلى Failed والعميل يعرض رسالة آمنة | H-01 وH-05 معتمدان؛ قيم H-06 مقترحة |
| Backend 2 | React 1/Flutter | `202` ثم polling وحالات terminal | العميل لا ينفذ AI ولا يعيد Job؛ Backend وحده يحدد state | H-02 قبل التكامل الكامل للنص والرابط |
| Backend 2 | Data Engineer وReact 2 | Trend fact بعد ledger ومعاملات aggregate | Backend يكتب fact مرة؛ pipelines تقرأ facts وتكتب aggregates فقط | H-03 قبل إدخال trends الإنتاجي |
| Data Engineer | Backend 1 | outcome idempotent و`datasetVersion` | لا كتابة مباشرة في Reports؛ يعاد upsert نفسه عند retry | H-04 قبل استيعاب Reports |
| Data Engineer | Data Scientist | config read-only، alias، dataset/Test Set manifests | لا يغير DS collection/alias؛ لا تدخل Test Set build | القرارات 31 و33 وH-04 |
| UI/UX | React 1/2 وFlutter | نصوص الإفصاح والحذف و`Unsure` وPII failure | لا ادعاء كشف كامل ولا عرض بيانات داخلية | H-01 وH-07 |

ترتيب التنفيذ المقترح:

1. اعتماد العقد ومخططات migrations وملفات الأنماط والإعداد.
2. إنشاء Test Set manifests قبل بناء المعرفة أو baselines أو prompt examples.
3. تشغيل Compose وخدمات AI/Qdrant والمنسق وقاعدة metadata؛ تفعيل regex parity وفحص عدم التداخل في CI.
4. تشغيل WhatsApp → scan → poll → result → report → review → outcome، ومسار facts → aggregates → dashboard.
5. التحقق من الخصوصية والحذف والإلغاء وفشل المزود وجودة التقييم واختبار الاستخدام.
6. إعداد العرض والتقرير؛ النشر النهائي مؤجل.

### الملحق B — قائمة سيناريو التكامل

#### المسار الأساسي: WhatsApp إلى الحكم

- يشارك المستخدم رسالة أو رابطًا أو صورة إلى Flutter على Android، ويعرض التطبيق المحتوى قبل طلب الفحص.
- يرسل النص/الرابط إلى POST /api/scans أو الصورة إلى POST /api/scans/image. تحفظ المعاملة Scan وJob أولًا ثم يعاد `202` ويبدأ polling؛ لا يستدعي العميل AI.
- يختبر Safe وSuspicious وDangerous وUnsure؛ تبقى Unsure بحالة Completed.
- يعرض العميل reasons وsources؛ ModelAnalysis وUserReports بلا روابط ولا يعرض ocrText.
- للصورة يعيد rasid-ai ocrText داخليًا؛ يخزنه Backend مع الفحص ويحذف الصورة بعد التحليل.
- يتحقق أن فشل وكيل ظاهر في agents ولا يوقف المسار، وأن فشل المزود يصير ai_timeout أو ai_unavailable.
- يلغي فحصًا Pending وآخر بدأ في Python؛ لا تحفظ نتيجة متأخرة ويحذف المحتوى فورًا، ويمنع claim أو completion من تغيير الحالة النهائية.
- تختبر حالة restart للمنفذ: يسترد Job غير منتهٍ من lease أو يفشله بعد حد المحاولات/المهلة، ولا ينشئ نتيجة ثانية.
- يرى المستخدم إفصاح مزود LLM عند التسجيل وقبل أول فحص، وإفصاح embeddings خارجي إن اختير؛ أما OCR الخارجي فلا يفعل إلا باستثناء مستقل وموافقة صريحة.

#### البلاغ واللقطة وتسليم البيانات

- يرسل المستخدم بلاغًا بـ scanId أو نص مباشر وconsentGiven=true. ينظف Backend النص ويحفظ نسخة مستقلة ولقطة AI من allow-list.
- يرى Reviewer النص واللقطة لا Scan حيًا؛ لا يظهر scanId في AdminReportDetail أو AdminReportSummary.
- عند Reject يبقى status فقط وتحذف النصوص واللقطة. عند Accept تحذف اللقطة ويبقى النص والفئة حتى ingestion.
- يعيد GET /internal/reports/accepted reportId وcleanedText وcategory فقط، بلا UserId أو ScanId أو timestamps؛ لا يستدعيه عميل.
- ينفذ Data Engineer scrub ثانيًا ومراجعة جودة ثم upsert UUIDv5 ثابتًا لـ `reportId`، ثم POST /internal/reports/{id}/outcome بقيمة Ingested مع datasetVersion إلزامي أو Discarded مع datasetVersion اختياري. يعاد upsert نفسه عند فشل outcome؛ يمسح Backend UserId وScanId عند Ingested؛ ويحذف البلاغ عند Discarded.
- حذف المستخدم قبل ingestion يحذف البلاغ؛ وبعده يبقى المحتوى المجهول المستوعب.
- DELETE /api/scans/{id} يمسح الفحص ومحتواه فورًا، بما فيه النص والرابط وOCR. يبقى بلاغ PendingReview بنسخته حتى القرار. تعرض شاشة الحذف هذا السلوك.
- تختبر الواجهة حذف كل البيانات، بما فيه بلاغ PendingReview، وعدم بقاء الهوية بعد ingestion.

#### الاتجاهات والاختبار والتشغيل

- عند Completed يكتب Backend 2 ledger dedup ثم صفًا واحدًا مجهولًا في ScanTrendFacts داخل معاملة واحدة؛ لا صف عند Failed أو Cancelled ولا تكرار عند retry.
- بعد migrations يقرأ Data Engineer facts ويعيد بناء اليوم بمعاملة DELETE + INSERT.
- تعرض React 2 `byCategory` للفئات الثلاث و`unclassifiedCount` منفصلًا لـ Completed ذات `Unsure`/category=null، وتتحقق أن مجموعهما يطابق `byDay`؛ وتعرض Suspicious/Dangerous ضمن domain وتحجب count الأقل من k.
- يشغل CI regex نفسها على .NET وPython، ويفشل عند اختلاف النتيجة أو تداخل `Test Set` مع المعرفة أو تغير manifest.
- يثبت أن إعادة تشغيل خط الاستيعاب لا تنشئ نقاط Qdrant مكررة.
- يثبت Compose أن PostgreSQL لmetadata فقط وأن SQL Server للتطبيق والاتجاهات.

### الملحق C — سجل التغييرات
C1. استبدال الاسم السابق **Shield Trust / درع الثقة** بالاسم الرسمي **Rasid | راصد** في جميع مواضع هذه الوثيقة.
C2. تصحيح وعود `Android` + iPhone: `Android` هدف `Flutter` الملزم؛ `iOS` مستقبل غير مضمون، و`React` بديل iPhone.
C3. تحديث عبارة البيانات إلى «بيانات حقيقية بالكامل، مفتوحة المصدر أو جُمعت بموافقة؛ بلا بيانات اصطناعية».
C4. فصل ملكية `Backend 1` عن `Backend 2` وتحديد مسؤوليات كل منهما.
C5. فصل `React` 1 للموقع العام عن `React` 2 للوحة الإدارة والتحليلات.
C6. تثبيت `OCR` داخل `Python` ومسار الصورة المؤقت والحذف بعد التحليل.
C7. توثيق شكل الإبلاغ: `scanId` اختياري، نص مباشر عند غيابه، وShare warning على العميل دون `endpoint`.
C8. تثبيت مصدر `model-quality` كملف `JSON` يصدره عالم البيانات لكل `model` `version` ويخزنه `Backend`.
C9. تحديد `Qdrant` `standalone` وملكية `Data Engineer`/`Python` ومنع اتصال `.NET` المباشر.
C10. إضافة ملكية اختيار `embedding model`، مشاركة الإعداد، وآلية تغييره بعد قياس الاسترجاع العربي.
C11. تثبيت بيئات `Compose` المحلية و`VPS` العرض/الاختبار وتأجيل النشر النهائي.
C12. تحديد مالك `Compose` و`.env.example` و`CI`، وملكية `Dockerfile` لكل خدمة وإخراج `React`/`Flutter` من `Compose`.
C13. إضافة هدف `Android` المعزول في share-intake وقاعدة عدم الاعتماد على `Android` `APIs` خارج طبقته.
C14. إضافة مصادر التدريب المرخصة والبلاغات بموافقة ومجموعة `Test Set` ثابتة وفئات أولية وتوازنها.
C15. تثبيت ملكية `Data Engineer` لكل مشكلات بيانات التدريب، مع واجب الإبلاغ من عالم البيانات.
C16. توحيد `id` في `ScanResult` وطلبات الإنشاء؛ جعل `Python` يعيد حقول التحليل و`Backend` يضيف `lifecycle` `fields`؛ إضافة `agents` إلى عقد العميل.
C17. إضافة `POST` `/api/scans/{id}/cancel` وحالة `Cancelled` وقواعد الطابور والنتائج المتأخرة وحذف المحتوى وعدم ظهور الملغى في السجل.
C18. إضافة قرار 17 للموافقة: مراجعة واستخدام النص المنظف، عدم حفظ الصورة الأصلية مع البلاغ، قواعد حذف المستخدم، وشرحها قبل الإرسال.
C19. حصر `Push` في `Android` وإزالة إذن الإشعارات من خريطة الويب، وتحديد حذف `token` عند الخروج أو حذف الحساب.
C20. استكمال request/`response` schemas لكل `endpoint`، بما فيها `pagination` وواجهات الإدارة، وتحديد شاشة/flow مستهلك لكل `endpoint`.
C21. توحيد `ErrorResponse` ورموز الخطأ، وتعريف جسم `Failed` وحقوله في كل `status`، والفصل بين فشل المهمة وفشل `HTTP`.
C22. تثبيت `Unsure` كحكم `Completed`، لا كحالة فشل.
C23. إضافة أن agent failure لا يوقف التحليل، وأن `agents` يعكس النتيجة، مع جعل عتبة `confidence` ومعيار `Unsure` سؤالًا مفتوحًا.
C24. اقتراح شاشة «بلاغاتي» لـ `GET` `/api/reports/mine` وصفحة تفاصيل تنبيه لـ `GET` `/api/alerts/{id}`، وترك اعتمادهما ضمن أسئلة `UX/UI` المفتوحة.
C25. إبقاء `Hangfire` مقابل `BackgroundService` قرارًا ل`Backend 2`، و`Airflow` مقابل `Prefect` قرارًا لمهندس البيانات.
C26. إضافة ضوابط الأمان والخصوصية: موافقات، `PII`، حذف الصور، الملكية والصلاحيات، الأسرار، `Cache`، Rate limiting، السجلات وملكية البيانات.
C27. إضافة مخططي السياق والتسلسل ومصفوفة hand-offs وسيناريو `WhatsApp` → `verdict` → report → `review`.
C28. إضافة القرار 19: `scrub` أولي داخل `Backend` قبل تخزين نص البلاغ، عدم حفظ الخام، وعرض النص المنظف فقط للمراجعين وAdmins.
C29. إضافة القرار 20: مصدر نص البلاغ وقاعدة عدم تعديل النص المستخرج من `scanId`، وتنظيف النص المباشر عند الاستقبال.
C30. إضافة القرار 21: تحديد ملكية `Backend 1` لتنفيذ `scrub` و`Data Engineer` لتسليم الأنماط ومراجعة النتائج واستخدام القواعد نفسها في `pipeline`.
C31. إضافة القرار 22: تثبيت قائمة `error.code` وربط كل رمز بحالة `HTTP` وإدارة تغيير الرموز عبر `Swagger`.
C32. إضافة القرار 23: إنشاء جدولَي اتجاهات `SQL` مخصصين ببيانات مجمعة فقط وصلاحية كتابة محدودة لـ `Data Engineer`.
C33. إضافة تسليم `Backend 1` لملفات `DB` `migration` وتعليمات تشغيلها إلى `Backend 2` لاستخدامها داخل `root docker-compose`.
C34. إعادة ترقيم جميع مداخل سجل التغييرات إلى C1–C34 لتسهيل الإشارة إليها ومراجعتها.
C35. إضافة القرار 24: عند حذف بيانات المستخدم تحذف البلاغات `PendingReview` و`Rejected` وكل `Accepted` لم يدخل `dataset` مجهول الهوية؛ يبقى فقط المقبول المنظف والمراجع والمجهول.
C36. إضافة القرار 25: حذف scan مرتبط ببلاغ `PendingReview` يخفيه من التاريخ ويحتفظ بالنص المنظف ونتيجة `AI` للمراجعة حتى القرار؛ حذف كل البيانات يزيله فورًا.
C37. إضافة شرط لعالم البيانات بأن نصوص التدريب والمعرفة تصل بعد `scrub` `Backend` ومراجعة `Data Engineer`، دون نصوص تقارير خام.
C38. إضافة سؤال ملكية مسارات المستودع والتنظيم: كل تراك يقترح مساراته، `Backend 2` يحدد layout الكلي، و`Data Engineer` يحدد موقع `config` `embeddings`.
C39. توضيح أن `Backend 1` ينشئ جدولي الاتجاهات في `DB migrations`، بينما `Data Engineer` يكتب بيانات التجميع فقط.
C40. تحديث عقود `Backend 1` لربط حذف بيانات المستخدم والفحوصات المرتبطة بالقرارات 17 و18 و24 و25.
C41. تحديث سيناريو Appendix B لحذف البيانات ولفحص منفرد مرتبط ببلاغ `PendingReview`، بما يشمل الإشعار للمستخدم.

C42. إضافة القرار 26: فصل PostgreSQL metadata للمنسق عن SQL Server للتطبيق وإضافة خدمتي pipelines إلى Compose.
C43. إضافة القرار 27: تسليم البلاغات المقبولة بمسارين داخليين آمنين وتسجيل outcome الاستيعاب.
C44. إضافة القرار 28: حفظ محتوى الفحص وOCR وإنشاء لقطة مستقلة وضبط الحذف.
C45. إضافة القرار 29: تحديد أنواع المصادر وحمولة Qdrant.
C46. إضافة القرار 30: تحديد ScanTrendFacts وقواعد الاتجاهات والصلاحيات وإعادة التجميع.
C47. إضافة القرار 31: تجميد مجموعتي الاختبار وفحص التداخل مع المعرفة وbaselines وprompts.
C48. إضافة القرار 32: توحيد regex وحالات الاختبار بين .NET وPython في CI.
C49. إضافة القرار 33: تثبيت embeddings config والcollections والalias.
C50. إضافة القرار 34: تحديد إصدارات datasets وmanifests والنسخ الاحتياطي وفحوص Test Set.
C51. إضافة القرار 35: بدء rasid-ai بالتوازي مع تقييم embeddings.
C52. إضافة القرار 36: اعتماد LLM API خارجي عبر rasid-ai وأدلة مسترجعة.
C53. إضافة القرار 37: تحديد الحد الأدنى المرسل للمزود وإفصاح الخصوصية.
C54. إضافة القرار 38: تحديد أخطاء المزود وحدود الرموز والمحاولات والكاش ومعدل المستخدم.
C55. إضافة القرار 39: اعتماد baselines ونطاق تقييم النظام ومكوناته.
C56. إعادة صياغة القرار 3 لربط تقرير الجودة بمعرف إصدار ومكونات ومجموعة اختبار.
C57. إعادة صياغة القرار 12 لتحديد مجموعات البيانات المسموحة وأغراضها.
C58. إعادة صياغة القرار 14 لتشمل جودة جميع مجموعات بيانات المشروع.
C59. إعادة صياغة القرار 17 لتحديد مجموعات البيانات المستخدمة بموافقة.
C60. توثيق مستهلكي المسارات الداخلية للبلاغات.
C61. إضافة ocrText لعقد AI وحصره في التخزين الداخلي.
C62. توثيق قائمة سماح لقطة البلاغ وفصلها عن نتيجة الفحص الحية.
C63. إزالة scanId من AdminReportDetail وAdminReportSummary.
C64. توضيح صلاحيات SELECT وINSERT وUPDATE وDELETE على جداول التجميع.
C65. إحالة اسم collection إلى القرار 7 واعتماد claims_current.
C66. إضافة خدمتي pipelines وpipelines-db إلى جدول الخدمات وCompose.
C67. إضافة testSetVersion وcomponents إلى ModelQualityReport.
C68. إعادة كتابة قسم Data Scientist لخدمة API والتقييم والbaselines.

C69. إضافة القرار 40: اعتماد Prefect 3.x، PostgreSQL 16 لبيانات المنسق فقط، والتحقق من pg_trgm في CI وخطوات Python مستقلة. السبب: تقليل الخدمات والذاكرة وتسهيل التشغيل. التأثير: تنسيق خطوط البيانات وقاعدة metadata. المالكون: Data Engineer وBackend 2.
C70. إضافة القرار 41: بوابة قبول موحدة للمصادر من حيث أصل النص والترخيص والإسناد والتوثيق وscrub. السبب: تطبيق القرار 12 وتجنب إدخال مصادر غير متحقق منها. التأثير: لا تدخل المصادر المعلقة أي build. المالكون: Data Engineer ومالكو مجموعات البيانات.
C71. إضافة القرار 42: أحجام دنيا وأهداف لمجموعتي الاختبار وقواعد التوازن والعينات. السبب: جعل نتائج التقييم قابلة للتفسير دون ملء اصطناعي. التأثير: أحجام test_egy وtest_open وقرار قبول نتيجة فئة دون الحد الأدنى. المالكون: Data Engineer وData Scientist.
C72. إضافة القرار 43: اختيار BAAI/bge-m3 مرشحًا محليًا أوليًا مع مقارنة نماذج أخرى وتأجيل الاعتماد النهائي للقياس والميزانية. السبب: بدء rasid-ai قبل تثبيت النموذج النهائي. التأثير: إعداد embeddings والمجموعة والalias مع إبقاء الاعتماد مشروطًا. المالكون: Data Engineer وData Scientist وBackend 2.
C73. إضافة قسم الاتفاقات المطلوبة قبل بدء التنفيذ مع تسعة بنود بحالة مفتوح. السبب: تحديد الاعتمادات التي تعطل بعض خطوات العمل. التأثير: حصر الميزانية والبروتوكولات والبيئة والعقود المقترحة دون تحويلها إلى قرارات. المالكون: الأطراف المذكورة في كل بند.
C74. تحديث القسم 11 وأقسام Backend 1 وBackend 2 وData Engineer وData Scientist ومصفوفة التسليم وسيناريو التكامل والأسئلة المفتوحة لإحالة القرارات 40–43 والاتفاقات ذات الصلة، مع إبقاء المقترحات غير المحسومة معلقة. السبب: توحيد نقاط التنفيذ والتبعيات. التأثير: توضيح ملكية الأعمال وحواجزها دون تغيير عقد API أو AI. المالكون: Backend 1 وBackend 2 وData Engineer وData Scientist.
C75. تسجيل الاتفاق 2 بوصفه اقتراحًا بانتظار القبول لتوضيح موضع استبعاد shorteners بالنسبة للقرار 23 وسطر TrendsReport عبر إدارة التغيير؛ لم يطبق الاقتراح ولم تعدل نصوص القرار 23 أو 30 أو TrendsReport. السبب: إظهار الحاجة إلى حسم قبل تغيير موضع الاستبعاد. التأثير: لا تغيير نافذ حتى قبول الاتفاق وإدارة التغيير. المالكون: Backend 2 وData Engineer.
C76. توضيح القرار 6 ومسارات Qdrant: قراءة وبحث `rasid-ai` وكتابة وإدارة `rasid-pipelines`، وتحديث الإحالات في القسم 2 والقسمين 7 و8 وقسم Data Scientist. السبب: إزالة تعارض مالك الاتصال مع مالك الإدخال. التأثير: فصل القراءة عن الكتابة دون تغيير عقد الخدمة. المالكون: Data Engineer وData Scientist وBackend 2.
C77. تعديل القرارين 23 و30 والأسطر المرتبطة في القسمين 6 و8: تحديد النطاق المسجل للرابط الأساسي، وتوقيت استبعاد shorteners، وتجميع `k` على الإجمالي النهائي للفترة، وإيضاح قيد الرابط الأول عند تعدد الروابط؛ ويحل هذا المدخل محل اقتراح C75. السبب: حسم اختلاف موضع الاستبعاد ومصدر domain. التأثير: قاعدة موحدة للحقائق والتجميع والإخفاء دون تغيير الأعمدة. المالكون: Backend 1 وBackend 2 وData Engineer.
C78. توضيح افتتاح القرار 26 بأن `Prefect` وفق القرار 40 هو المنسق الذي تحفظ metadata الخاصة به في PostgreSQL مستقل. السبب: إزالة ازدواج الاختيار بعد القرار 40. التأثير: لا تغيير في قاعدة بيانات التطبيق أو بقية القرار. المالكون: Data Engineer وBackend 2.
C79. تحويل الاتفاق 8 إلى إشعار وإقرار غير معطل للقرارات 41–43 مع معالجة الاعتراض وفق القسم 12. السبب: إبقاء قرارات Data Engineer معتمدة دون جعل إقرار Data Scientist شرطًا للبدء. التأثير: لا يتوقف بناء المعرفة على الإقرار. المالكون: Data Scientist وData Engineer.
C80. تنظيف صياغة قسم Data Engineer وجدول المصادر وتفاصيل الاتفاقات، ونقل الاتفاقات والأسئلة إلى القسم D وتقليل التكرار. السبب: تجهيز الوثيقة للإرسال مع الحفاظ على المعلومات. التأثير: إعادة تنظيم العرض دون تغيير حكم أو مسؤولية. المالكون: كل التراكات.
C81. تسمية عقدة مهندس البيانات في مخطط Mermaid، وتدقيق حقول التحقق للمصادر الثلاثة الأخيرة، وإحالة بند Backend 2 إلى القرار 23، وتجميع أسئلة Data Engineer المفتوحة ضمن الاتفاقات. السبب: إظهار ملكية العقدة ومتطلبات التحقق وقاعدة domain ومكان متابعة الاعتمادات. التأثير: توضيح التنفيذ ومراجعة المصادر دون تغيير العقود أو القرارات. المالكون: Data Engineer وBackend 2.
C82. إضافة H-01: scrub إلزامي داخل rasid-ai قبل أي LLM أو embeddings خارجي، مع fail-closed ومنع logging للمحتوى أو mappings، وإبقاء OCR الخارجي استثناءً يتطلب قرارًا مستقلًا. السبب: حسم فجوة PII قبل LLM. التأثير: تحديث تدفق AI والأخطاء والخصوصية وواجهات العملاء. المالكون: Backend 1 وBackend 2 وData Scientist وUX/UI.
C83. إضافة H-02: نمط ScanJobs وScanOutbox الدائم المقترح داخل SQL Server ودورة حالة موحدة للنص والرابط والصورة، مع مفاضلة Hangfire وBackgroundService. السبب: مواءمة 202/Pending مع تنفيذ قابل للاسترداد. التأثير: migrations وgateway وCI والتكامل بانتظار موافقة الفريق. المالكون: Backend 1 وBackend 2 وData Scientist.
C84. إضافة H-03: TrendIngestionLedger المقترح ومعاملة إكمال تمنع تكرار ScanTrendFacts من دون إدخال scanId أو userId إلى facts المجهولة. السبب: سلامة التجميع عند retry والتزامن. التأثير: migration وعقد completion ومسار trends بانتظار موافقة الفريق. المالكون: Backend 1 وBackend 2 وData Engineer.
C85. إضافة H-04: عقد reportId/UUIDv5 وdatasetVersion وإعادة المحاولة وalias switching لاستيعاب البلاغات. السبب: منع النقاط المكررة أو فقد outcome. التأثير: تحديث عقد المسارات الداخلية وملكية pipelines بانتظار موافقة الفريق. المالكون: Backend 1 وData Engineer.
C86. إضافة H-05 وH-06: متطلبات SSRF لجلب الروابط وسياسة صور قابلة للضبط تشمل التحقق والتنظيف والاسترداد. السبب: تقليل مخاطر الشبكة والملفات. التأثير: متطلبات FastAPI وBackend وCompose والعملاء؛ القيم العددية مقترحة لا معتمدة. المالكون: Backend 1 وBackend 2 وData Scientist وFlutter.
C87. إضافة H-07 وH-08: فصل verdict/category في التقييم ومصفوفة صلاحيات موحدة مع إبقاء وراثة Admin سؤالًا مفتوحًا. السبب: منع خلط المقاييس أو الصلاحيات. التأثير: تقرير الجودة والعقود وواجهات React 2 بانتظار قرارات الفريق. المالكون: Data Scientist وBackend 1 وBackend 2 وUX/UI.
C88. تحصين وثيقة v1.0: تصحيح عدد القرارات إلى 43، وإضافة مصفوفة تكامل التحصين ودورة الحياة وتصنيف حالات القرار. السبب: إزالة الغموض بين المعتمد والمقترح والمفتوح. التأثير: لا يغير فكرة Rasid أو التراكات أو تقنية التخزين. المالكون: كل التراكات.
C89. توحيد H-02 وعقد الإلغاء: اعتماد baseline موصى به من `BackgroundService` و`ScanJobs` داخل SQL Server بلا Outbox أو broker، وتوثيق claim/lease/retry/recovery، والإلغاء الخادمي الذي يهمل نتيجة AI المتأخرة من دون ادعاء cancellation تعاوني. السبب: إزالة مصادر الحقيقة المتنافسة ووعد إيقاف AI غير الموثق. التأثير: يحدد migrations ودورة التنفيذ وعقد FastAPI الحالي؛ يظل Hangfire بديلًا في سجل القرارات فقط. المالكون: Backend 1 وBackend 2 وData Scientist.
C90. استكمال H-03 وH-07: تحديد HMAC-SHA-256 بإصدار مفتاح وقيد مركب ودوران واحتفاظ متصل بالـ facts، وفصل `unclassifiedCount` عن الفئات مع مصالحة `byDay`. السبب: منع تكرار facts وإخفاء Completed ذات category=null. التأثير: عقد trends وتقرير الجودة والتجميع وReact 2. المالكون: Backend 1 وBackend 2 وData Engineer وData Scientist وUX/UI.
C91. توحيد H-04 في العقود والتسليم: `datasetVersion` إلزامي لـ Ingested واختياري فقط لـ Discarded، مع تفسير الصياغة القديمة في القرار 27 من دون تعديل القرار المعتمد. السبب: منع outcome غير قابل للتتبع. التأثير: مسارات Reports الداخلية وpipelines وإعادة المحاولة. المالكون: Backend 1 وData Engineer.
C92. استكمال H-05 وحدود مشاركة البيانات: إضافة حماية نقل HTTP من DNS rebinding والـ redirects والـ proxies، وجدول منفصل لما يرسل إلى LLM وembeddings وOCR وThreat Feeds وFact Check. السبب: لا تكفي صحة URL أو قاعدة scrub وحدهما لحماية الشبكة والخصوصية. التأثير: Link Analyzer والإفصاح واختيار المزود؛ OCR الخارجي يبقى استثناءً مستقلًا. المالكون: Data Scientist وBackend 2 وUX/UI.
C93. تدقيق الصياغات والتكامل النهائي: قصر scrub الإلزامي على LLM/embeddings الخارجيين، وتحديث سيناريو dashboard والإفصاح ومصفوفة التكامل وفق العقود النهائية. السبب: إزالة التوسع الدلالي والتناقضات المتبقية بين الأقسام. التأثير: وثيقة v1.0 مرشحة مستقلة بانتظار الاتفاقات المعلنة. المالكون: Backend 1 وBackend 2 وData Engineer وData Scientist وReact 2 وFlutter وUX/UI.

## D. قرارات الفريق المطلوبة والاتفاقات والأسئلة المفتوحة

### الاتفاقات المطلوبة قبل بدء التنفيذ

كل البنود مقترحات مفتوحة وليست قرارات معتمدة، باستثناء ما نص على خلافه في عمود الحالة.

| رقم | الموضوع | الأطراف | الاقتراح | ما يعطله | الحالة |
|---|---|---|---|---|---|
| 1 | ميزانية VPS | Backend 2 والفريق | تطوير محلي عبر Compose ثم Hostinger KVM 2 للعرض والتكامل؛ تفاصيل المواصفات والفحوص والبدائل في تفاصيل الاتفاق 1. | اعتماد النموذج المحلي والعرض على VPS | مفتوح |
| 2 | استبعاد shorteners | Backend 2 وData Engineer | وفق القرار 23، يخزن Backend 2 نطاق الرابط الأساسي بلا استبعاد، ويستبعد Data Engineer shorteners وقت التجميع؛ وعند تعدد الروابط يؤخذ رابط Link المدخل أو أول `extracted.links` فقط. | تجميع النطاقات وفق قاعدة موحدة | حُسم نصًا بتعديل القرارين 23 و30 (C77)؛ بانتظار تأكيد Backend 2 وBackend 1 قبل الدمج |
| 3 | استيعاب البلاغات | Backend 1 وData Engineer | اعتماد H-04: `reportId` ثابت وUUIDv5 للنقطة وdatasetVersion إلزامي عند Ingested واختياري فقط عند Discarded، مع حد أو pagination لـ GET وتأكيد outcome idempotent. | استيعاب البلاغات وإعادة المحاولة الآمنة | مفتوح؛ لا ينفذ قبل موافقة Backend 1 وData Engineer |
| 4 | layout المستودع وCompose | Backend 2 وData Engineer | اقتراح `config/embeddings.json` بتركيب read-only؛ وشجرة `data-platform/` تشمل `contracts/pii` و`contracts/trends` و`datasets` و`testsets` و`pipelines` و`docker`؛ ومسار `RASID_DATA_DIR` وvolume لذاكرة cache النموذج؛ وخدمتي rasid-pipelines وrasid-pipelines-db (`postgres:16` مع سكريبت `pg_trgm`)؛ وفحوص CI لـ regex parity وmanifest hash والتداخل. | أول Compose | مفتوح |
| 5 | بروتوكول test_egy | Data Engineer وUX/UI والفريق | تحديد مصدر الرسائل الواقعية ونص الموافقة وآلية التصنيف (مصنّفان وحسم الخلاف مقترحان) وscrub بالقواعد المشتركة وحدود التخزين ومراجعة أخلاقية قبل الجمع، بما يشمل datasets وتراخيصها. | جمع test_egy ثم التقييم النهائي | مفتوح |
| 6 | قيمة k | Backend 2 وData Engineer | قيمة أولية مقترحة 5 من config ولا تقل عن 3، ثم تراجع بعد قياس نسبة الصفوف المخفية في بيانات حقيقية. | لا يعطل البدء؛ يلزم تأكيد قبل تثبيت الإعداد | مفتوح |
| 7 | إفصاح الاتجاهات المجمعة | UX/UI وBackend 1 وData Engineer | حسم ما إذا كان نص الخصوصية يذكر أن الفحوصات المكتملة تدخل في أعداد مجهولة ولا تحذف مساهمتها عند حذف الحساب. | مراجعة الخصوصية قبل الإصدار فقط | مفتوح |
| 8 | إشعار وإقرار Data Scientist | Data Scientist وData Engineer | القرارات 41–43 ضمن ملكية Data Engineer (7 و8 و12 و34 و35) وتؤثر في بيانات تقييم Data Scientist؛ يسجل إقراره أو اعتراضه، ويعالج أي اعتراض وفق القسم 12. | لا يعطل؛ يفضل تسجيل الإقرار قبل بناء قاعدة المعرفة الأولى لتفادي إعادة البناء | مفتوح |
| 9 | بيئة التطوير على Windows | Backend 2 وكل التراكات | تأكيد بيئة Windows مع Docker Desktop وWSL2 وخيارات volumes وCompose؛ التفاصيل في تفاصيل الاتفاق 9. | أول Compose محلي | مفتوح |

#### تفاصيل الاتفاقات

##### تفاصيل الاتفاق 1 — ميزانية VPS

- التطوير محليًا عبر Compose؛ وعند الحاجة للعرض والتكامل يقترح شراء Hostinger KVM 2 بمواصفات 2 vCPU و8 GB RAM. معمارية الخطة x86-64 يتحقق منها عند الطلب. يعتمد أقصر مدة تعاقد متاحة ويوقف التجديد التلقائي.
- يتطلب SQL Server على Linux معالجًا x64-compatible وذاكرة 2 GB وقرصًا 6 GB ونواتين كحد أدنى، ونظام ملفات XFS أو ext4؛ لا يعتمد VPS مجاني إلا بعد إثبات توافقه مع هذه الحدود.
- تنفذ خلال أول 25 يومًا من مهلة الاسترداد فحوص المعمارية x86_64 ونظام الملفات واستهلاك الذاكرة وزمن embeddings على CPU. إذا لم تنجح، يدرس الترقية إلى KVM 4 أو استبدال النموذج بآخر أصغر.
- مواصفات الخطة والسعر ومدة التعاقد وشرط الاسترداد يتحقق منها من موقع المزود عند الشراء.

##### تفاصيل الاتفاق 9 — بيئة التطوير على Windows

- الفريق يعمل على Windows مع Docker Desktop وWSL2، ولا يستخدم Mac أو Linux حاليًا.
- المقترح استخدام named volumes لـ `rasid-db` و`rasid-qdrant` و`rasid-pipelines-db` وتجنب bind mount لمجلد Windows لهذه الخدمات؛ توصية Qdrant واحتمال تعذر تغيير صلاحيات مجلد PostgreSQL على NTFS يتحقق منهما.
- يضاف Compose profiles باسم `core` و`ai` و`pipelines`، وإرشاد لضبط `.wslconfig` بحسب ذاكرة كل جهاز؛ ذاكرة WSL2 الافتراضية نحو 50% بحسب التوثيق الحالي، ويتحقق من الإعداد على أجهزة الفريق.
- يضاف `.gitattributes` بالسطر `* text=auto eol=lf`، ويستخدم `RASID_DATA_DIR` لمسار البيانات.
- لا يكون Makefile أو bash واجهة التشغيل الأساسية؛ تنفذ الأوامر عبر `docker compose` أو Python CLI.
- يقترح مالك واحد لتشغيل VPS هو Backend 2، مع runbook من نحو 10 أوامر جاهزة للنسخ.
- تحصر ذاكرة ومعمارية كل جهاز؛ SQL Server يتطلب x86-64، ولا يعمل `rasid-db` بصورة مضمونة على Apple Silicon. دعم SQL Server على Arm يتحقق منه وفق المنصة المستخدمة.
- يتحقق من ترخيص Docker Desktop بحسب فئة المؤسسة والاستخدام.

#### مقترحات التحصين v1.0 قبل التنفيذ

| الحالة | الموضوع | الملاك | ما يلزم حسمه أو إثباته | الأثر |
|---|---|---|---|---|
| متطلب إلزامي | H-01 scrub قبل LLM/embeddings خارجي | Backend 1 وBackend 2 وData Scientist | patterns/test cases، fail-closed، نص إفصاح، وعدم logging | يمنع اتصال LLM/embeddings خارجي قبل توفره؛ OCR الخارجي استثناء مستقل. |
| موصى به بانتظار اتفاق | H-02 BackgroundService + ScanJobs | Backend 1 وBackend 2 | تأكيد baseline الموصى به ومخطط migrations/recovery؛ أي بديل موثق في سجل قرارات الفريق يحتاج إدارة تغيير؛ لا Outbox في baseline | يحجب تنفيذ `202` للنص والرابط والصورة. |
| موصى به بانتظار اتفاق | H-03 Trend ledger | Backend 1 وBackend 2 وData Engineer | uniqueness والمعاملة والاحتفاظ بـ HMAC dedup metadata | يحجب trends الإنتاجية. |
| موصى به بانتظار اتفاق | H-04 report idempotency | Backend 1 وData Engineer | UUID namespace وdatasetVersion الإلزامي لـ Ingested والاختياري لـ Discarded وoutcome conflict/rebuild | يحجب استيعاب Reports. |
| متطلب إلزامي | H-05 SSRF | Data Scientist وBackend 2 | URL/DNS/redirect tests وسياسة outbound | يحجب Link fetching. |
| مقترح | H-06 image limits | Backend 1 وBackend 2 وData Scientist وFlutter | benchmark لقيم الحجم/الأبعاد/الـ TTL | يحجب Image Analysis الإنتاجي. |
| موصى به بانتظار اتفاق | H-07 evaluation semantics | Data Scientist وBackend 2 وUX/UI | labels ومقاييس verdict وUnsure وunclassifiedCount وversioned report contract | يحجب تقرير جودة نهائي قابل للتفسير. |
| سؤال مفتوح | H-08 Admin inheritance | Backend 1 وBackend 2 وUX/UI | هل Admin يرث Reviewer أم تبقى صلاحيات منفصلة؟ | يحجب صفحات/اختبارات الصلاحيات المتأثرة فقط. |

### الأسئلة المفتوحة والمخاطر

- **Backend 2:** تأكيد baseline H-02 الموصى به (`BackgroundService` + `ScanJobs`)؛ أي بديل موثق في سجل قرارات الفريق يحتاج إدارة تغيير؛ قيم rate limit ومدة cache والحدود التشغيلية بعد القياس.
- **Backend 1 مع Backend 2:** قيم H-06 النهائية للصور وpageSize ومدد refresh token وترحيلات SQL Server وH-03.
- **Data Engineer:** يتبع اختيار المنسق القرار 40؛ يتحقق من دعم PostgreSQL metadata في الوثائق الرسمية ومن إصدار Prefect المحدد عند البناء.
- **Data Engineer:** يتحقق من تراخيص المصادر وأصلها؛ ويقيس أثر استبعاد النصوص المترجمة على حجم فئة Scam. أحجام الاختبار والعينات الأولية وفق القرار 42، وبروتوكول الجمع ضمن الاتفاق 5.
- **Data Engineer:** اعتماد النموذج النهائي وميزانية VPS وملف الإعداد ومسار البيانات وقيمة k وبيئة Windows تُتابع ضمن الاتفاقات 1 و4 و6 و9.
- **Data Engineer:** معايرة near-duplicate على أزواج حقيقية؛ مراجعة قائمة shorteners بعد بيانات حقيقية وفق القرار 23.

- **Data Scientist مع الفريق:** اختيار مزود LLM واسم النموذج بعد مراجعة شروط الاحتفاظ واستخدام البيانات لتحسين الخدمة.
- **Data Scientist:** اختيار OCR محلي أو عبر مزود وأثر الخصوصية.
- **Data Scientist مع Backend 1:** قياس حدود PII scrub وfalse negatives وتحديث patterns/test cases؛ لا يفتح استثناء لإرسال محتوى غير منقح إلى LLM أو embeddings خارجي.
- **Data Scientist مع Backend 2:** قياس latency مقابل polling وtoken budget لكل طلب وحدود التكلفة.
- **Data Scientist:** هل تدخل baseline classifiers في الحكم الإنتاجي أم تبقى للمقارنة؟

- **Data Engineer مع Backend 1:** التمييز بين أرقام المحتالين والضحايا؛ تزال كل الهواتف مؤقتًا.
- **Backend 1 مع UX/UI والفريق:** هل يضاف انتهاء تلقائي لمحتوى الفحص بدل بقائه حتى حذفه؟
- **Data Scientist مع Backend 2:** confidence threshold وكفاية الأدلة لـ Unsure وأثر فشل كل وكيل.
- **UX/UI والفريق:** اعتماد «بلاغاتي» وشرح اختفاء البلاغ بعد ingestion، واعتماد تفاصيل التنبيه.

- **الفريق:** تفاصيل النشر النهائي والاستضافة والإتاحة العامة، وفق القرار 9.

## E. ملحق التنفيذ (آخر تحديث 2026-12-25)

يوثّق ما تم تنفيذه وما تغيّر عن التصميم وما هو مطلوب. لا يغيّر القرارات 1–43 ولا يعتبر أي توصية معلّقة معتمدة.

### E.1 تغيير في النطاق: لغتين

الواجهة **عربي وإنجليزي** (بدل العربي فقط). الـ Backend بيحدد اللغة من `Accept-Language`، والمطلوب من `rasid-ai` يرجّع الملخص والأسباب باللغتين (CHG-10). عقد الـ AI الشغال حاليًا بلغة واحدة، والعقد ثنائي اللغة لسه draft غير مفعّل، وله وضع تجريبي في الـ offline runtime.

### E.2 Backend (ASP.NET Core 8)

| المجموعة | المحتوى | الحالة |
|---|---|---|
| G0 الأساس | Clean Architecture، اختبارات المعمارية، الأخطاء الموحدة، الـ Host، CI | منفذ |
| G1 الهوية | تسجيل، دخول، refresh مع كشف إعادة الاستخدام، خروج، الأدوار، `AuditLogs` | منفذ |
| G2 قلب الفحص | دعم اللغتين، جداول الفحص، إنشاء وعرض وسجل وحذف وإلغاء | منفذ |
| G3 المحرك | Worker فوق `ScanJobs`، بوابة `rasid-ai`، `tools/Rasid.AiStub` | منفذ (على الـ stub) |
| G4 الصور | فحص header الصورة بـ parser داخلي من غير مكتبة خارجية، ملفات مؤقتة، `POST /api/scans/image` | منفذ |
| G5 الخصوصية | Scrubber بنفس `patterns.json` بتاع DE، دمج المطابقات المتداخلة (BD-90)، parity مع Python في CI | منفذ |
| G6 البلاغات | P1: domain والجداول · P2: العقود ولقطة البلاغ · P3: إنشاء البلاغ و«بلاغاتي» · P4: مراجعة الإدارة · P5: المسارات الداخلية · P6: حذف حساب المستخدم وبياناته · P7: الإقفال | منفذ |
| بعد G6 | الاتجاهات، التنبيهات والـ Push، باقي الإدارة، النشر | لسه |

`backend/tools/smoke.ps1 -Reports` سكربت بيغطي دورة البلاغات كاملة: التسجيل، الفحص، إنشاء البلاغ، المراجعة، `accepted`، و`outcome` بنوعيه `Ingested` و`Discarded`.

ملاحظة: جداول الاتجاهات (Ledger) متأجلة لما بعد الاتجاهات، فإكمال الفحص حاليًا من غيرها.

### E.3 Data Engineering

**منفذ:**

- عقد الـ PII: `patternsVersion=1.1.0`، ‏13 pattern و56 case، وتنفيذ Python المرجعي والـ CLI (`pii-cases --json`) والـ HANDOFF (DE-T-050، ‏PR #96). الـ Backend parity ‏56/56، واختبارات الـ PII ‏179/179.
- CI خاص بالـ DE (`de-ci.yml`، ‏DE-T-072).
- Source Registry وFail-Closed Acceptance Gate (DE-T-020، ‏PR #133): ‏13 حقل من Design §5، ‏schema version ‏1.0.0، ‏51 اختبار جديد، و280 اختبار ناجحين على Python 3.9.6 و3.11.18.

**حدود المنفذ:** الـ Registry شريحة محلية ومؤقتة، مش اعتماد لمسار مشترك. مفيش مصدر حقيقي اتقبل أو اتعمد ترخيصه، و`ACCEPTED` معناها إن شكل الأدلة المقدمة مكتمل بس. ده كله مش اكتمال H-01 للإنتاج.

**لسه:** التحقق من المصادر والتراخيص (DE-T-021)، `rasid-pipelines`، الـ Dockerfiles وخدمات PostgreSQL/Qdrant (DE-T-071)، الـ datasets والـ test sets، استيعاب البلاغات، وحساب الاتجاهات. TD-AI-02 مفتوح، وقيم B1 مستنية اعتماد X-12.

### E.4 Data Science

**اتسلم على `main`:**

- Baseline عقد OpenAPI v1.0.0 مع الـ Backend (DS-T-001 ‏Complete، ‏PR #138).
- Offline Docker HTTP runtime للتكامل والاختبار (PR #132): ‏`health` و`analyze/text` و`analyze/link` و`analyze/image`، وOCR محلي عربي وإنجليزي، ووضع تجريبي للغتين.
- Draft لـ Model Quality Report JSON Schema (DS-T-017، ‏PR #127).
- تهيئة الـ PII المشتركة من DE مع التحقق من `patternsVersion=1.1.0`، وrequest-level observability في أوضاع الـ offline (PR #139).
- تسجيل اتفاق OQ-33 لمراقبة Backend v1 (PR #140). التحقق من المراقبة في الإنتاج وdependency logging متأجلين لـ DS-T-019.
- الأربع agents والـ orchestrator وRetriever وVerdict Writer: تنفيذ offline جزئي ومختبر.

**حدود المنفذ:** الـ runtime ‏offline ومش جاهز للإنتاج ولا بيعمل تحليل حقيقي (بيرجع `Unsure`). تكامل الـ PII هنا مش اكتمال H-01 ولا DS-T-004، ومفيش تفعيل لمزود خارجي. DS-T-003 لسه In progress لحد ما DS-T-002 يكتمل أو يصدر استثناء مكتوب معتمد.

**العقد:** النشط v1.0.0 بلغة واحدة. عقد اللغتين v1.1.0 ‏draft غير مفعّل، ومحتاج تنسيق واعتماد.

**الناقص:**

- [ ] تكامل C# الفعلي end-to-end (DS-T-019)
- [ ] Runtime ومراقبة الإنتاج
- [ ] ربط مزود LLM (X-01) ومزودي Threat Feeds وFact Check (X-02)
- [ ] تكامل مصادر المعرفة والـ Embeddings
- [ ] اعتماد H-01 واستكمال تكامل الخصوصية
- [ ] اعتماد H-07، والتحقق الدلالي من تقرير الجودة، والتقييم الحقيقي (DS-T-015..018)
- [ ] تفعيل عقد اللغتين
- [ ] مراجعة الأمان والتسليم وحلقة مشاكل الداتا (DS-T-021، 022، 024)

### E.5 مطلوب من DE

**اتسلم:** ملفات PII (المسار النهائي مربوط بـ TD-AI-02، واعتماد B1 لسه) وCI الخاص بالـ DE.

**لسه:**

- [ ] الـ Dockerfiles وخدمات `rasid-pipelines` وPostgreSQL وQdrant (DE-T-071، مستنية اعتماد الـ layout)
- [ ] CI الخاص بتشغيل الـ pipelines (غير CI اختبارات الـ DE)
- [ ] استهلاك `GET /internal/reports/accepted` و`POST /internal/reports/{id}/outcome` (الـ endpoints منفذة في الـ Backend)
- [ ] عند `404` على `Ingested`: حذف نقطة Qdrant ونسخة staging بشكل idempotent وقابل لإعادة المحاولة، بمعرّف ثابت مربوط بـ `reportId`، ومتتحسبش خلصت قبل التأكد من الاتنين. السياسة دي محتاجة اعتماد جماعي قبل الإنتاج.

### E.6 الواجهات

- UI/UX: F-05 وF-10 بالإنجليزي. المطلوب: نسخة عربي RTL، تصنيفات السجل حسب العقد، أيقونة مع كل حكم، الحالات الناقصة، وباقي الشاشات.
- React وFlutter: لسه مفيش كود.

### E.7 هيكل المستودع الفعلي

`backend/` · `ai/` · `data-engineering/` (بدل `data-platform/`) · `frontend/` (بدل `web/`) · `flutter/` (بدل `mobile/`) · `ui-ux/` · `docs/`. الهيكل المشترك النهائي لسه مفتوح (TD-AI-02)، ومفيش Docker Compose لسه.
