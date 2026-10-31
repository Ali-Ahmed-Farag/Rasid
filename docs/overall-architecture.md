# Rasid | راصد
## الوثيقة المعمارية المشتركة

هذه الوثيقة هي مرجع التنفيذ المشترك للمشروع، وتضم 25 قرارًا معماريًا نهائيًا. ترتيبها: عقد وقرارات مشتركة، ثم مسؤوليات ومسارات التسليم لكل تراك، ثم ملاحق التكامل والتغييرات. أسماء العقود والحقول في الكود تبقى بالإنجليزية كما هي هنا، والواجهات ورسائل المستخدم بالعربية المصرية الواضحة.

## A. القسم المشترك

### 1. نظرة عامة وحدود النطاق

Rasid منصة `Flutter` لأندرويد وموقع `React` لتحليل رسائل وروابط وصور مشبوهة. تستقبل المنصة المحتوى، وترسله إلى خدمة ذكاء اصطناعي متعددة الوكلاء، ثم تعرض حكمًا من أربعة مستويات مع الأسباب والمصادر:

- `Safe` — آمن
- `Suspicious` — مشبوه
- `Dangerous` — خطير
- `Unsure` — مش متأكد

المنصة تساعد المستخدم على التحقق واتخاذ قرار واعٍ؛ لا تحجب الرسائل أو الروابط تلقائيًا ولا تتخذ إجراءً نيابة عن المستخدم. الحكم تقدير مبني على الأدلة المتاحة. عند نقص الأدلة تكون النتيجة `Unsure` بدل التخمين.

النطاق الأساسي: تحليل `Text` و`Link` و`Image`، سجل الفحوصات، الإبلاغ بموافقة صريحة، مراجعة البلاغات، تنبيهات الحملات، ولوحة اتجاهات وجودة النماذج. `Android` هو هدف `Flutter` الملزم، بما في ذلك `WhatsApp` `Share Target`. `React` هو بديل استخدام iPhone؛ دعم `iOS` هدف مستقبلي غير مضمون. التنبيهات الفورية `Push` على `Android` فقط.

### 2. سياق النظام ومخطط المكونات

~~~mermaid
flowchart LR
    U[المستخدم] --> F[Flutter Android]
    U --> W[React Web]
    F -->|REST JSON / multipart| API[rasid-api .NET]
    W -->|REST JSON| API
    API --> DB[(SQL Server)]
    API --> Q[طابور مهام الصور]
    Q --> AI[rasid-ai FastAPI]
    API -->|Text / Link| AI
    AI --> V[(rasid-qdrant)]
    DE[مهندس البيانات وخطوط البيانات] --> V
    DE --> AGG[جداول اتجاهات مجمعة]
    AGG --> API
    AI --> EXT[Threat feeds و Fact Check]
    API --> PUSH[Android Push]
    PUSH --> F
    DS[عالم البيانات والتدريب والتقييم] --> AI
    DS --> MQ[ملف جودة النموذج JSON]
    MQ --> API
~~~

حدود الاتصال:

- العملاء يتصلون بـ `.NET` `API` فقط. لا يتصل `React` أو `Flutter` بخدمة `Python` أو `Qdrant` مباشرة.
- `Backend` يتصل بـ `FastAPI` عبر `REST`. خدمة `Python` هي المالكة لاتصال `Qdrant`.
- `Data Engineer` يدير تجهيز البيانات و`Qdrant`، ويتعاون مع عالم البيانات على مجموعة المعرفة.
- لا تُرسل مفاتيح الخدمات الخارجية إلى العملاء.

### 3. تدفق الطلب من البداية للنهاية

~~~mermaid
sequenceDiagram
    actor U as المستخدم
    participant C as Flutter أو React
    participant B as rasid-api
    participant D as SQL Server
    participant Q as طابور الصور
    participant A as rasid-ai
    participant V as Qdrant

    U->>C: نص أو رابط أو صورة
    C->>B: POST /api/scans أو /api/scans/image
    B->>D: إنشاء Scan بحالة Pending وإرجاع id
    alt نص أو رابط
        B->>A: POST /v1/analyze/text أو /v1/analyze/link
    else صورة
        B->>Q: إضافة مهمة الصورة
        Q->>A: POST /v1/analyze/image
    end
    A->>V: بحث دلالي عن ادعاءات وتدقيقات
    A-->>B: حقول التحليل وagents
    B->>D: حفظ ScanResult بحالة Completed
    loop Polling حسب نوع المدخل
        C->>B: GET /api/scans/{id}
        B-->>C: الحالة والنتيجة أو الخطأ
    end
    C-->>U: الحكم والأسباب والمصادر
    opt المستخدم يبلغ بموافقته
        U->>C: إرسال بلاغ
        C->>B: POST /api/reports
        B->>D: حفظ البلاغ للمراجعة
    end
~~~

إذا ألغى المستخدم الفحص، يحذف `Backend` المهمة إن كانت ما زالت في الطابور. إذا وصلت إلى `Python`، يتجاهل `Backend` نتيجتها عند عودتها. تُحذف بيانات الفحص الملغى، وبالأخص الصورة. إذا انتهى التحليل قبل طلب الإلغاء، يرفض `Backend` الإلغاء بحالة تعارض؛ يستطيع المستخدم حذف الفحص من السجل عبر `DELETE`.

### 4. القرارات المعتمدة

هذه القرارات نهائية وتُطبّق على جميع التراكات.

1. **`OCR` داخل خدمة `Python`:** `Backend` يرسل الصورة الخام إلى `/v1/analyze/image`. تعالجها الخدمة في الذاكرة أو ملف مؤقت يحذف فورًا، ويحذف `Backend` نسخته المؤقتة عند انتهاء الفحص أو عند انتهاء `TTL` احتياطي قصير. لا تحفظ الصورة دائمًا. — يقلل الاحتفاظ بمحتوى حساس.
2. **الإبلاغ ومشاركة التحذير:** `POST` `/api/reports` يقبل `scanId` اختياريًا؛ عند وجوده يرتبط البلاغ بالفحص ونتيجته، وعند غيابه يحمل النص مباشرة. مشاركة التحذير تنفذ على العميل عبر `native share sheet` باستخدام `summary`، بلا `endpoint`. — يفصل مشاركة المستخدم عن معالجة الخادم.
3. **جودة النموذج:** عالم البيانات يصدر ملف `JSON` بعد كل تدريب، مربوطًا بإصدار النموذج. `Backend` يخزنه ويقدمه من `GET` `/api/admin/stats/model-quality`؛ لا يستدعي `Python` وقت الطلب. — يجعل نتائج التقييم قابلة للتكرار والمراجعة.
4. **`Polling` وتعطل الفحوصات:** نص/رابط كل ثانيتين بحد أقصى 30 ثانية؛ صورة كل 3 ثوانٍ بحد أقصى 90 ثانية. `Backend` يحول الفحوصات العالقة إلى `Failed` برسالة واضحة. بعد 10 ثوانٍ يعرض العميل رسالة طمأنة وزر إلغاء. — يحدد توقعات الانتظار ويمنع حالات التعليق الصامتة.
5. **أنواع المصادر:** `sources`[].`type` قيم ثابتة: `ThreatFeed`، `FactCheck`، `KnowledgeBase`، `UserReports`، `ModelAnalysis`. مع `ModelAnalysis` تكون `url` بقيمة `null` ويعرض العميل النص بلا رابط. إضافة نوع جديد تغيير في العقد ويُعلن لكل التراكات. — يحافظ على عرض متسق للمصادر.
6. **Vector `DB`:** `Qdrant` خدمة `Docker` مستقلة، يملكها فريق `Python` ومهندس البيانات. `.NET` `Backend` لا يتصل بها مباشرة. — يحصر منطق البحث الدلالي في خدمة `AI`.
7. **ملكية `embedding model`:** مهندس البيانات يختار نموذج الـ `embeddings`. عالم البيانات يستخدم النموذج نفسه ولا يغيّره منفردًا. — يضمن تطابق الفهرسة والاستعلام.
8. **تغيير `embedding model`:** إذا أظهرت قياسات عالم البيانات ضعف الاسترجاع العربي، يشارك النتائج مع مهندس البيانات ويتفقان على التغيير قبل تطبيقه؛ القرار النهائي لمهندس البيانات. — يربط القرار بأدلة قياس ويحافظ على مالك واحد.
9. **بيئات التطوير:** `Docker Compose` لكل مطور و`VPS` مشترك للعرض والاختبار. تفاصيل النشر النهائي مؤجلة حتى نهاية المشروع. — لا يفرض بنية نشر قبل الحاجة.
10. **ملكية `Docker` و`CI`:** `Backend 2` يملك `root docker-compose` و`.env.example` و`CI` بسيطًا للبناء والاختبارات. كل تراك يملك `Dockerfile` خدمته؛ مهندس البيانات يساعد `Backend 2`. `React` و`Flutter` خارج `Compose` ويقرآن `API base URL` من متغير بيئة. — يمنع تداخل ملكية ملفات التشغيل.
11. **منصات `Flutter`:** لا يوجد Mac. `Android` هو الهدف الأساسي والملزم، بما في ذلك `WhatsApp` `Share Target`. تبقى واجهات `Android` محصورة في طبقة استقبال المشاركة كي لا تمنع إضافة `iOS` لاحقًا. `iOS` هدف مستقبلي غير مضمون؛ `React` بديل iPhone. — يطابق التنفيذ الأجهزة المتاحة.
12. **مصادر بيانات التدريب:** مزيج من مجموعات عربية مفتوحة المصدر في التدريب الأولي وبلاغات الفريق/المستخدمين بموافقة. يوثق كل مصدر. الصياغة المعتمدة: بيانات حقيقية بالكامل، مفتوحة المصدر أو جُمعت بموافقة؛ بلا بيانات اصطناعية. — يثبت مصدر البيانات وشروط استخدامها.
13. **المخرج المعماري:** ملف واحد باسم overall-architecture.md، بالعربية، يبدأ بالعقد والقرارات المشتركة، ثم قسم موحد لكل تراك، ثم الملاحق. — يوفر مرجعًا واحدًا للفريق.
14. **مسؤولية بيانات التدريب:** مهندس البيانات يكتشف ويعالج مشكلات بيانات التدريب، بما فيها الجودة والتصنيفات وعدم التوازن والتكرار واللغة والحجم. عالم البيانات يبلغ مهندس البيانات بأي مشكلة يكتشفها أثناء التدريب. — يمنع فجوات ملكية جودة البيانات.
15. **عقد `ScanResult`:** `FastAPI` يعيد حقول التحليل فقط: `verdict` و`category` و`confidence` و`summary` و`reasons` و`sources` و`extracted` و`agents`. `Backend` يضيف `id` و`status` و`inputType` و`createdAt` ويمرر حقول التحليل دون تعديل. `agents` موجود في عقد `Python` ورد العميل. المعرّف الموحد `id`؛ `POST` `/api/scans` لا يعيد `scanId`. يظل اسم حقل البلاغ الاختياري `scanId` ويشير إلى `id`. — يفصل حقول التحليل عن دورة حياة الفحص.
16. **إلغاء حقيقي:** `POST` `/api/scans/{id}/cancel` يضيف حالة `Cancelled`. `Backend` يزيل المهمة من الطابور أو يتجاهل نتيجة `Python` إذا بدأ الطلب. الفحص الملغى لا يظهر في السجل وتحذف محتوياته، خصوصًا الصورة. — يحقق معنى زر الإلغاء ويحذف المحتوى غير المكتمل.
17. **موافقة البلاغ:** `consentGiven` واحد يغطي مراجعة المشرف واستخدام النص بعد إزالة `PII` في بيانات التدريب وقاعدة المعرفة. لا تحفظ الصورة الأصلية مع البلاغ؛ يحتفظ فقط بالنص المستخرج والمنظف. عند حذف بيانات المستخدم، تحذف البلاغات التي لم تُراجع؛ أما المقبولة التي أصبحت مجهولة الهوية ضمن مجموعة بيانات فتبقى لأنها لم تعد قابلة للربط بالمستخدم. شاشة البلاغ تشرح ذلك قبل الإرسال. — يوضح استخدام البيانات وحدود حذفها.
18. **التنبيهات:** `Push` على `Android` عبر `Flutter` فقط. `React` يعرض صفحة تنبيهات حالية داخل الموقع بلا إشعارات خارجية، ولا يطلب إذن إشعارات على الويب. `POST` `/api/devices` يسجل رمز `Android`؛ يُحذف الرمز عند تسجيل الخروج وعند حذف بيانات الحساب. — يحصر `Push` في المنصة المتاحة ويمنع بقاء الرموز بعد الخروج.
19. **تنظيف `PII` عند استقبال البلاغ:** `Backend` ينفذ مسحًا أوليًا `best-effort` للأرقام والبريد والروابط الشخصية والأسماء المحتملة قبل تخزين نص البلاغ. لا تحفظ نسخة خام، ولا يرى `Reviewer` أو `Admin` إلا النص المنظف. ينفذ `Data Engineer` مراجعة إضافية قبل إدخاله إلى `dataset` أو `knowledge base`. — يقلل تخزين البيانات الحساسة مع إبقاء مراجعة جودة مستقلة.
20. **مصدر نص البلاغ:** عند وجود `scanId` يأخذ `Backend` النص من الفحص، وينظفه قبل تخزينه مع البلاغ، ولا يسمح للمستخدم بتعديله. عند غياب `scanId` ينظف النص الذي أدخله المستخدم عند الاستقبال. — يضمن تطابق النص المبلغ عنه مع مصدره ويمنع تجاوز التنظيف.
21. **ملكية قواعد `PII` `scrub`:** `Backend 1` ينفذ `scrub` داخل `API`، و`Data Engineer` يكتب ويسلم قواعد وأنماط التنظيف (`regexes` لصيغ أرقام مصرية ومتغيرات كتابتها بالعربية، البريد، الروابط الشخصية، وأنماط أسماء محتملة) ويراجع جودة الناتج. تستخدم خطوط البيانات القواعد نفسها. — يوحد التنظيف بين `API` وخطوط البيانات.
22. **رموز `error.code` ثابتة:** القيم المعتمدة موثقة في عقد `API`؛ أي رمز جديد تغيير عقد يعلن لكل التراكات مثل إضافة `sources`[].`type`. `Backend 2` يسلم القائمة النهائية في `Swagger`. — يمنع اختلاف معالجة الأخطاء بين العملاء والخدمات.
23. **تسليم جداول الاتجاهات:** `Data Engineer` يكتب التجميعات فقط في جدولين مخصصين داخل `SQL Server`، و`Backend` يقرأهما باستعلامات عادية. يملك `Data Engineer` صلاحية كتابة هذين الجدولين فقط؛ بياناتهما أرقام مجمعة بلا نص مستخدم أو `PII`. — يتيح اتجاهات قابلة للتدقيق مع مبدأ أقل صلاحية.
24. **حذف البلاغات عند حذف كل البيانات:** يحذف `Backend` كل البلاغات `PendingReview` و`Rejected` وكل البلاغات المقبولة التي لم تدخل `dataset` مجهول الهوية. يبقى فقط البلاغ `Accepted` الذي دخل `dataset` بعد `scrub` ومراجعة `Data Engineer` وإزالة قابلية الربط؛ لا يحتفظ بأي بلاغ مرفوض. — يحسم نطاق الاحتفاظ بعد حذف الحساب.
25. **حذف فحص مرتبط ببلاغ قيد المراجعة:** `DELETE` `/api/scans/{id}` يخفي الفحص من سجل المستخدم فقط، ويحتفظ بالنص المنظف ونتيجة `AI` اللازمين للمراجعة حتى يقرر `Reviewer`؛ بعد القرار تحذف بيانات الفحص المرتبطة. إذا طلب المستخدم حذف كل بياناته قبل القرار، تحذف كل البيانات فورًا وفق القرارين 17 و24. تعرض واجهة الحذف هذا الأثر. — يوازن حذف السجل مع اكتمال المراجعة ويضمن أولوية حذف الحساب الكامل.

### 5. القرارات المؤجلة

- تفاصيل النشر النهائي والاستضافة والإتاحة العامة مؤجلة حتى نهاية المشروع.
- لم يُحسم اختيار `Hangfire` أو `BackgroundService` لمعالجة المهام الخلفية؛ `Backend 2` يملكه.
- لم يُحسم اختيار `Airflow` أو `Prefect` للجدولة؛ مهندس البيانات يملكه.
- اختيار مجموعة `embedding model` وقيم الاسم والإصدار والأبعاد مسؤولية مهندس البيانات وفق القرار 7.
- حدود الملفات، سياسات `rate limiting`، `TTL` الاحتياطي الدقيق للصور، وعتبات `Unsure` تحتاج قيمًا تعتمد على القياس أو اختبار التشغيل؛ لا تُخمن في الواجهات أو العقد.

### 6. عقد `API` المشترك

#### قواعد عامة

- المسارات أدناه تحت /api. `JSON` بترميز `UTF-8`، ووقت `ISO 8601` `UTC`. الصور `multipart/form-data`.
- كل مسارات المستخدم تتطلب `Authorization`: `Bearer` `access token`، عدا `register/login/refresh` وقراءة التنبيهات العامة.
- المعرفات `opaque strings`؛ يستخدم الاسم `id` في موارد الفحص. لا يُستخدم `scanId` إلا في جسم البلاغ كمرجع اختياري.
- صفوف القوائم تعيد `pagination` موحدة: { `items`, `page`, `pageSize`, `total` }. تبدأ `page` من 1؛ `pageSize` يحدد عدد الصفوف المطلوبة ويطبق `Backend` حدًا أقصى موثقًا في `Swagger`.
- كل تعديل حساس يسجل في `AuditLogs`.
- `GET` `/api/scans/{id}` يعيد `200` عندما تُقرأ الحالة، حتى إن كانت الحالة `Failed` أو `Cancelled`؛ فشل مهمة التحليل ليس فشل `HTTP`.
- `Backend` يملك صلاحية المستخدم والـ `id` والحالة والتوقيت. `FastAPI` يملك حقول التحليل فقط.

#### Enums والأنواع

- `verdict`: `Safe` | `Suspicious` | `Dangerous` | `Unsure`
- `category`: `Scam` | `Misinformation` | `Normal`
- `status`: `Pending` | `Processing` | `Completed` | `Failed` | `Cancelled`
- `inputType`: `Text` | `Link` | `Image`
- `source` `type`: `ThreatFeed` | `FactCheck` | `KnowledgeBase` | `UserReports` | `ModelAnalysis`
- `role`: `User` | `Reviewer` | `Admin`
- report `status`: `PendingReview` | `Accepted` | `Rejected`
- قرار المراجعة: `Accept` | `Reject`
- قيم `agents` `status`: `Pending` | `Running` | `Succeeded` | `Failed` | `Skipped`

#### نتيجة الفحص وحالاتها

`ScanResult` هو جسم `GET` `/api/scans/{id}`. جميع الحقول التالية موجودة في كل حالة:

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

- `Pending` و`Processing`: حقول التحليل غير المتاحة `null`، والقوائم فارغة؛ `agents` تعرض حالة كل وكيل.
- `Completed`: `verdict` و`category` و`confidence` و`summary` و`reasons` و`sources` و`extracted` و`agents` مكتملة. `Unsure` قيمة `verdict` عادية وتبقى `status`=`Completed`.
- `Failed`: حقول التحليل `null` والقوائم فارغة، وerror يحتوي `code` ثابتًا ورسالة مفهومة للمستخدم. `agents` توضح ما اكتمل وما فشل.
- `Cancelled`: حقول التحليل `null`، وerror `null`، ويُحذف المحتوى. لا يظهر في قائمة التاريخ؛ يسمح `GET` للعميل الذي طلب الإلغاء بقراءة حالة الإلغاء مؤقتًا وفق صلاحية الفحص.
- `sources`[] عنصر بالشكل { "`type`": "...", "`title`": "...", "`url`": "https://..." }. مع `ModelAnalysis` تكون `url`=`null`.
- `extracted` arrays من النصوص: `claims` و`links` و`phones` و`entities`.
- `confidence` رقم من 0 إلى 1. لا تعرضه الواجهة كاحتمال مضمون؛ يعرض وفق تصميم UX المعتمد.

#### المسارات والطلبات والردود

| الطريقة والمسار | الصلاحية | الطلب | النجاح |
|---|---|---|---|
| `POST` `/api/auth/register` | عام | { `email`, `password`, `displayName` } | `201` { `user`, `accessToken`, `refreshToken`, `expiresInSeconds` } |
| `POST` `/api/auth/login` | عام | { `email`, `password` } | `200` { `user`, `accessToken`, `refreshToken`, `expiresInSeconds` } |
| `POST` `/api/auth/refresh` | عام | { `refreshToken` } | `200` { `accessToken`, `refreshToken`, `expiresInSeconds` } مع تدوير `refresh token` |
| `POST` `/api/auth/logout` | `User` | { `refreshToken`, `deviceId`? } | `204`؛ إبطال الجلسة وحذف رمز الجهاز المحدد إن وجد |
| `GET` `/api/auth/me` | `User` | لا يوجد | `200` { `id`, `email`, `role`, `createdAt` } |
| `POST` `/api/scans` | `User` | { `inputType`: `Text`\|`Link`, `content` } | `202` { `id`, `status`: `Pending`, `inputType`, `createdAt` } |
| `POST` `/api/scans/image` | `User` | `multipart`: `file` واحد | `202` { `id`, `status`: `Pending`, `inputType`: `Image`, `createdAt` } |
| `GET` `/api/scans/{id}` | مالك الفحص | لا يوجد | `200` `ScanResult` |
| `GET` `/api/scans?page={n}&pageSize={m}` | `User` | معاملات `pagination` | `200` { `items`: `ScanSummary`[], `page`, `pageSize`, `total` } |
| `DELETE` `/api/scans/{id}` | مالك الفحص | لا يوجد | `204`؛ يحذف من التاريخ. إذا ارتبط ببلاغ `PendingReview` يحتفظ بالنص المنظف ونتيجة `AI` للمراجعة حتى القرار، ثم تحذف بيانات الفحص المرتبطة؛ للفحص الجاري استخدم cancel أولًا |
| `POST` `/api/scans/{id}/cancel` | مالك الفحص | لا يوجد | `200` `ScanResult` بحالة `Cancelled` |
| `DELETE` `/api/users/me/data` | `User` | { `confirmation`: `true` } | `200` { `deleted`: `true`, `deletedCounts` }؛ يحذف `PendingReview` و`Rejected` والمقبول غير المنقول إلى `dataset` مجهول الهوية؛ يبقى فقط `Accepted` المجهول الذي دخل `dataset` بعد `scrub` ومراجعة `Data Engineer` |
| `POST` `/api/reports` | `User` | { `scanId`? , `text`? , `consentGiven`: `true` } | `201` { `id`, `status`: `PendingReview`, `createdAt` } |
| `GET` `/api/reports/mine?page={n}&pageSize={m}` | `User` | معاملات `pagination` | `200` { `items`: `ReportSummary`[], `page`, `pageSize`, `total` } |
| `GET` `/api/alerts?page={n}&pageSize={m}` | عام | معاملات اختيارية | `200` { `items`: `AlertSummary`[], `page`, `pageSize`, `total` } |
| `GET` `/api/alerts/{id}` | عام | لا يوجد | `200` `AlertDetail` |
| `POST` `/api/devices` | `User` على `Android` | { `platform`: `Android`, `token` } | `201` { `id`, `registeredAt` } |
| `GET` `/api/admin/reports?status={s}&page={n}&pageSize={m}` | `Reviewer` | فلاتر `pagination` اختيارية | `200` { `items`: `AdminReportSummary`[], `page`, `pageSize`, `total` } |
| `GET` `/api/admin/reports/{id}` | `Reviewer` | لا يوجد | `200` `AdminReportDetail` |
| `PUT` `/api/admin/reports/{id}/review` | `Reviewer` | { `decision`, `category`?, `note`? } | `200` `AdminReportDetail` بعد القرار |
| `GET` `/api/admin/stats/trends?from={d1}&to={d2}` | `Reviewer` | تاريخ بداية ونهاية `UTC` | `200` `TrendsReport` |
| `GET` `/api/admin/stats/model-quality` | `Admin` | لا يوجد | `200` `ModelQualityReport` الحالي |
| `GET` `/api/admin/users?page={n}&pageSize={m}` | `Admin` | معاملات `pagination` | `200` { `items`: `UserAdminSummary`[], `page`, `pageSize`, `total` } |
| `PUT` `/api/admin/users/{id}/role` | `Admin` | { `role`: `User`\|`Reviewer`\|`Admin` } | `200` { `id`, `role`, `updatedAt` } |
| `POST` `/api/admin/alerts` | `Reviewer` | { `title`, `description`, `startsAt`?, `endsAt`? } | `201` `AlertDetail` |
| `GET` `/api/admin/audit-logs?page={n}&pageSize={m}` | `Admin` | معاملات `pagination` | `200` { `items`: `AuditLogItem`[], `page`, `pageSize`, `total` } |

قيود خاصة:

- في `POST` `/api/scans` يكون `inputType` `Text` أو `Link` فقط. `content` مطلوب وغير فارغ. `Link` يقبل عنوان `URL` واحدًا؛ `Text` يقبل رسالة كاملة وقد يحتوي روابط مستخرجة.
- في `POST` `/api/reports` يجب توفير `scanId` أو `text`، وليس كليهما. إذا وُجد `scanId` يأخذ `Backend` النص من الفحص، وينفذ `scrub` قبل تخزينه مع البلاغ؛ النص غير قابل لتعديل المستخدم. إذا غاب `scanId` يلزم `text` من المستخدم ويُنظف عند الاستقبال. `consentGiven` يجب أن يكون `true` وإلا يرفض الطلب. لا يقبل `endpoint` صورة أصلية، ولا تحفظ نسخة خام من نص البلاغ.
- `Image` `field` اسمه `file`، ملف صورة واحد. التحقق من النوع والحجم إلزامي قبل الإرسال إلى `AI`؛ الحد الرقمي للحجم قرار تشغيلي مفتوح.
- `review`: `decision`=`Accept` أو `Reject`. `category` اختياري لتعديل `Scam`/`Misinformation`/`Normal`؛ `note` اختيارية. عند قبول البلاغ ينقل النص المنظف إلى بيانات المعرفة/التدريب وفق مسار `Data Engineer`.
- `TrendsReport`: { `from`, `to`, `byCategory`:[{`category`,`count`}], `topDomains`:[{`domain`,`count`}], `byDay`:[{`date`,`count`}] }. `from` و`to` نطاق `UTC` شامل؛ `byCategory` يجمع حسب `category`، و`topDomains` يجمع `domain` فقط بعد حذف `scheme`/`path`/`query`/`fragment`، و`byDay` يجمع إجمالي اليوم من أرقام الفئات.
- جداول `SQL Server` للاتجاهات: `TrendDailyCategoryCounts` { `bucketDate`: `DATE`, `category`: `Scam`|`Misinformation`|`Normal`, `count`: `BIGINT` } بمفتاح (`bucketDate`, `category`)، و`TrendDailyDomainCounts` { `bucketDate`: `DATE`, `domain`: `VARCHAR`, `count`: `BIGINT` } بمفتاح (`bucketDate`, `domain`). القيم `count` غير سالبة. `Data Engineer` يكتب في هذين الجدولين فقط؛ `Backend` يقرأهما باستعلامات `SQL` عادية لبناء `TrendsReport`. لا يحتويان `userId` أو نصًا أو `PII`؛ لا يخزن `domain` أي مسار أو `query` أو رابط شخصي.
- يملك `Data Engineer` صلاحية `INSERT`/`UPDATE` على جدولي الاتجاهات فقط دون صلاحية على بقية قاعدة `Backend`. إنشاء المخطط والترحيلات من مسؤولية `Backend 1`؛ لا تمنح صلاحيات كتابة أوسع لتسهيل التسليم.
- `ModelQualityReport`: { `modelVersion`, `datasetVersion`, `evaluatedAt`, metrics:{ `perClass`:[{`category`,`precision`,`recall`,`f1`,`support`}], `macroF1`, `weightedF1` }, `confusionMatrix`:{ `labels`, `rows` }, `calibration`?: [{ `metric`, `value` }] }. القيم تطابق ملف `JSON` المصدر؛ لا يستبدل `Backend` القياسات. قبل أول ملف جودة يعيد `endpoint` `404` مع `code`=`model_quality_unavailable`.
- `AlertSummary`: { `id`, `title`, `description`, `startsAt`, `endsAt`, `createdAt` }. `AlertDetail` يعيد هذه الحقول كاملة.
- `ReportSummary`: { `id`, `status`, `category`?, `createdAt`, `reviewedAt`? }. `AdminReportDetail` يتضمن `text` المنظف، `scanId`?، نتيجة `AI` المرتبطة إن وجدت، `category`، `consentGiven`، `status`، `review decision`/`note` والتواريخ.
- `ScanSummary`: { `id`, `status`, `inputType`, `verdict`, `category`, `createdAt` }. في `Pending` أو `Processing` أو `Failed` أو `Cancelled` تكون `verdict` و`category` `null`؛ `Cancelled` لا يظهر في القائمة.
- `AdminReportSummary`: { `id`, `status`, `category`?, `submittedAt`, `scanId`? }. لا يتضمن نص الرسالة أو بيانات هوية إضافية في صف القائمة.
- `UserAdminSummary`: { `id`, `email`, `role`, `createdAt`, `status` }. `AuditLogItem`: { `id`, `actorId`, `action`, `targetType`, `targetId`, `createdAt` }.

#### خريطة المستهلكين لكل `Endpoint`

| `Endpoint` أو مجموعة مسارات | الشاشة أو التدفق المستهلك |
|---|---|
| `/api/auth/register`، /login، /`refresh`، /`logout`، /me | التسجيل والدخول واستعادة الجلسة وعرض الحساب وحماية الصفحات. |
| `POST` `/api/scans`، `POST` `/api/scans/image`، `GET` `/api/scans/{id}` | نموذج الفحص، شاشة التحميل والنتيجة، و`Flutter` `Share Target`. |
| `GET` `/api/scans`، `DELETE` `/api/scans/{id}`، `POST` `/api/scans/{id}/cancel` | سجل الفحوصات وحذف عنصر وإلغاء الجاري؛ حذف عنصر مرتبط ببلاغ `PendingReview` يخفيه من التاريخ ويشرح بقاء النص المنظف ونتيجة `AI` للمراجعة حتى القرار. |
| `DELETE` `/api/users/me/data` | إعدادات الحساب وتأكيد الحذف؛ تزال `PendingReview` و`Rejected` والمقبولة غير المنقولة، وتبقى فقط `Accepted` مجهولة دخلت `dataset` بعد `scrub` ومراجعة `Data Engineer`. |
| `POST` `/api/reports` | زر الإبلاغ من شاشة النتيجة ونموذج الموافقة. |
| `GET` `/api/reports/mine` | شاشة «بلاغاتي» المقترحة تعرض الحالات المرتبطة بالحساب؛ يختفي `Accepted` بعد إدخاله مجهولًا في `dataset`، ويحذف حذف كل البيانات `PendingReview` و`Rejected` والمقبول غير المنقول. اعتماد الشاشة مفتوح لدى `UX/UI`. |
| `GET` `/api/alerts` و`GET` `/api/alerts/{id}` | صفحة التنبيهات الحالية وصفحة تفاصيل التنبيه المقترحة؛ اعتماد التفاصيل مفتوح لدى `UX/UI`. |
| `POST` `/api/devices` | إذن `Push` في `Android` ثم تسجيل الجهاز من `Flutter`؛ لا مستهلك ويب. |
| `GET` `/api/admin/reports`، `GET` `/api/admin/reports/{id}`، `PUT` .../`review` | قائمة البلاغات الإدارية وتفاصيل البلاغ وقرار المراجعة. |
| `GET` `/api/admin/stats/trends` | لوحة اتجاهات الحملات في `React` 2. |
| `GET` `/api/admin/stats/model-quality` | صفحة جودة النماذج في `React` 2. |
| `GET` `/api/admin/users`، `PUT` `/api/admin/users/{id}/role` | إدارة المستخدمين وتأكيد تغيير الدور. |
| `POST` `/api/admin/alerts` | نموذج إنشاء/نشر تنبيه ومعاينته. |
| `GET` `/api/admin/audit-logs` | سجل العمليات الحساسة في لوحة الإدارة. |

إذا لم تعتمد `UX/UI` شاشة بلاغاتي أو تفاصيل التنبيه، يحذف `endpoint` المقابل بدل إبقائه بلا مستهلك. البلاغ `Accepted` بعد إدخاله مجهول الهوية لا يعاد إلى `GET` `/api/reports/mine`. عند حذف كل البيانات تزال البلاغات `PendingReview` و`Rejected` والمقبولة التي لم تدخل `dataset` مجهول الهوية؛ لا يحتفظ بأي بلاغ مرفوض.

#### الأخطاء ورموز `HTTP`

جسم الخطأ موحد:

~~~json
{
  "code": "validation_error",
  "message": "راجع البيانات المدخلة وحاول مرة أخرى.",
  "details": { "content": "مطلوب" },
  "traceId": "opaque-id"
}
~~~

`details` و`traceId` اختياريان. لا تضع نص الرسالة المشبوهة أو الصورة أو الأسرار داخل رسائل الخطأ أو السجلات.

| `error.code` | `HTTP` | المعنى |
|---|---:|---|
| `validation_error` | `400` | جسم أو حقل أو معامل غير صالح. |
| `unauthorized` | `401` | المصادقة مفقودة أو غير صالحة. |
| `forbidden` | `403` | الدور لا يملك صلاحية العملية. |
| `not_found` | `404` | المورد غير موجود أو لا يملكه المستخدم. |
| `conflict` | `409` | تعارض في حالة المورد أو العملية. |
| `file_too_large` | `413` | الصورة تتجاوز الحد المسموح. |
| `unsupported_media_type` | `415` | نوع الملف غير مقبول. |
| `image_unsupported` | `422` | الملف صورة مقروءة النوع لكنها غير قابلة للمعالجة. |
| `rate_limited` | `429` | تجاوز حد الطلبات. |
| `ai_timeout` | `504` | انتهت مهلة استدعاء خدمة `AI`. |
| `ai_unavailable` | `503` | خدمة `AI` غير متاحة. |
| `internal_error` | `500` | عطل داخلي غير مصنف. |
| `model_quality_unavailable` | `404` | لا يوجد تقرير جودة منشور بعد. |

هذه قائمة ثابتة. أي `error.code` جديد تغيير في العقد ويعلن لجميع التراكات. `Backend 2` يسلم القائمة النهائية في `Swagger`؛ يلتزم `AI` والعميل بالرموز نفسها عند انطباقها.

- `400`: `JSON` أو معاملات غير صالحة؛ يعاد `code`/`message` و`details` للحقول.
- `401`: جلسة مفقودة أو غير صالحة.
- `403`: الدور لا يسمح بالعملية.
- `404`: مورد غير موجود أو لا يملكه المستخدم.
- `409`: تعارض حالة، مثل محاولة إلغاء فحص انتهى.
- `413`: ملف أكبر من الحد؛ `415`: نوع ملف غير مدعوم؛ `422`: `image_unsupported` عند تعذر معالجة الصورة.
- `429`: تجاوز `rate limit`، مع `Retry-After` إن توفر.
- `5xx`: عطل في `Backend` أو تبعية؛ لا تكشف تفاصيل داخلية.
- فشل تحليل الفحص يسجل في `ScanResult.status=Failed` مع `error.code` و`error.message`؛ لا يعاد على شكل `5xx` من `GET` الحالة.

#### قواعد `Polling` والإلغاء

- نص ورابط: `GET` كل ثانيتين، بحد أقصى 30 ثانية من بدء الانتظار. صورة: `GET` كل 3 ثوانٍ بحد أقصى 90 ثانية.
- يتوقف العميل عند `Completed` أو `Failed` أو `Cancelled`. بعد 10 ثوانٍ يعرض رسالة «لسه بنحلل، خليك مطمّن» مع زر إلغاء.
- عند انتهاء الحد، يعرض العميل رسالة انتهاء الانتظار ويوفر إعادة فتح حالة الفحص؛ `Backend` يحدد `Failed` للفحص العالق ويرجع error واضحًا. لا يستمر `Polling` بلا حد.
- إلغاء فحص `Pending` يزيله من الطابور. إذا بدأ `Python`، يتجاهل `Backend` الرد عند رجوعه ويحذف مدخلات الفحص المؤقتة. لا يعيد الفحص الملغى إلى سجل التاريخ.

### 7. عقد خدمة `AI` وكيف يطابق `Backend`

الخدمة `FastAPI`، وتملك تنفيذ `OCR` والوكلاء و`RAG` والاتصال بـ `Qdrant` ومصادر التحقق الخارجية. `Backend` يملك دورة حياة الفحص والهوية والتخزين والصلاحيات.

| طريقة ومسار `FastAPI` | الطلب | الرد |
|---|---|---|
| `POST` `/v1/analyze/text` | { `content` } | حقول التحليل فقط |
| `POST` `/v1/analyze/link` | { `url` } | حقول التحليل فقط |
| `POST` `/v1/analyze/image` | `multipart` `field` باسم `file` | حقول التحليل فقط |
| `GET` `/v1/health` | لا يوجد | { `status`: "`ok`"\|"`degraded`", `version` } |

شكل حقول التحليل:

~~~json
{
  "verdict": "Suspicious",
  "category": "Scam",
  "confidence": 0.71,
  "summary": "الرسالة فيها علامات تستدعي الحذر.",
  "reasons": ["الرابط لا يطابق الجهة المذكورة."],
  "sources": [
    { "type": "FactCheck", "title": "عنوان التحقق", "url": "https://example.org/check" },
    { "type": "ModelAnalysis", "title": "تحليل النموذج", "url": null }
  ],
  "extracted": { "claims": [], "links": [], "phones": [], "entities": [] },
  "agents": {
    "messageAnalyzer": "Succeeded",
    "linkChecker": "Succeeded",
    "factResearcher": "Failed",
    "verdictWriter": "Succeeded"
  }
}
~~~

- هذه الحقول تمر من `Backend` إلى العميل كما وردت؛ `Backend` لا يعيد صياغة `summary` أو الأسباب أو المصادر.
- `Backend` يضيف `id` و`status` و`inputType` و`createdAt` وerror. `FastAPI` لا يقرر حالة قاعدة البيانات.
- `FastAPI` لا يخزن الصورة دائمًا. يعيد نتيجة التحليل، وعلى `Backend` حفظها ثم حذف الصورة المؤقتة.
- فشل وكيل واحد لا يوقف بقية المسار. يسجل الوكيل `Failed` في `agents`. إذا بقيت أدلة كافية يعاد `Completed` مع `confidence` أقل وفق المعايرة؛ إذا لم تكف الأدلة يكون `verdict`=`Unsure` و`status`=`Completed`. لا يتحول فشل وكيل وحده إلى `Scan` `Failed`.
- عند فشل خدمة كاملة أو انتهاء مهلة `Backend`، يضع `Backend` الحالة `Failed` مع error `code` ورسالة للمستخدم. إعادة المحاولة محدودة ويحددها `Backend 2`؛ لا تكرر عملية قد تنتج بلاغًا أو تقريرًا غير متسق.
- لا يصدر الوكلاء ادعاءات بلا مصدر. الإخفاق في استرجاع الدليل لا يعالج بتوليد مصدر أو `URL` غير موثق.
- `OpenAPI` لخدمة `FastAPI` و`Swagger` لواجهة `Backend` هما المرجع التنفيذي؛ أي تغيير يمر بإجراء إدارة التغيير في القسم 12.

### 8. نظرة عامة على نموذج البيانات

| الجدول أو السجل | المحتوى والعلاقات الأساسية |
|---|---|
| Users | الحساب، الدور، حالة الحساب، أوقات الإنشاء والتحديث. |
| `RefreshTokens` | تجزئة `refresh token`، المستخدم، الجهاز/الجلسة، الانتهاء والإبطال. |
| `Scans` | المستخدم، `inputType`، `status`، `content` المؤقت أو مرجعه، أوقات الإنشاء والانتهاء. لا تحفظ صورة دائمة. |
| ScanResults | واحد إلى واحد مع `Scans`؛ `verdict` و`category` و`confidence` و`summary` و`reasons` و`agents`. |
| Evidence | مصادر الاستدلال المرتبطة بالنتيجة: `type` و`title` و`url`. |
| Reports | المستخدم أثناء المراجعة، `scanId` اختياري، النص بعد `scrub` الأولي في `Backend` فقط، `consentGiven`، `status` والتواريخ؛ لا نسخة خام. |
| `ReviewDecisions` | البلاغ، المشرف، القرار والتصنيف والملاحظة والتوقيت. |
| Alerts | عنوان ووصف وفترة النشر ومنشئ التنبيه. |
| `Devices` | رمز `Android` `Push` المرتبط بالمستخدم؛ يحذف عند `logout` أو حذف بيانات الحساب. |
| `AuditLogs` | الفاعل والفعل والمورد والتوقيت للعمليات الحساسة. |
| `ModelQualityReports` | إصدار النموذج والبيانات ووقت التقييم و`JSON` المقاييس الذي يقدمه `Backend`. |
| `TrendDailyCategoryCounts` | تجميع يومي حسب الفئة؛ يكتبه `Data Engineer` ويقرأه `Backend`. |
| `TrendDailyDomainCounts` | تجميع يومي حسب `domain`؛ يكتبه `Data Engineer` ويقرأه `Backend`. |

العلاقات: `User` يملك `Scans` وبلاغات قيد المراجعة و`Devices` و`RefreshTokens`. `Scan` له نتيجة واحدة ويمكن أن يرتبط به `Report` اختياريًا. `Report` له قرارات مراجعة. عند قبول النص المنظف ومراجعته مرة أخرى من `Data Engineer` وإخفاء رابط الحساب، يحفظ إصدار بيانات مجهول الهوية في مخزن بيانات التدريب/المعرفة؛ لا يعتمد على ربط دائم بـ Users. `Data Engineer` يكتب في جدولي `TrendDailyCategoryCounts` و`TrendDailyDomainCounts` فقط؛ `Backend` يقرأهما. يحتفظ `Qdrant` بفهرس الادعاءات والتدقيقات ولا يتلقى اتصالًا من `.NET`. تنشأ جدولَا الاتجاهات في `DB migrations` التي يملكها `Backend 1`؛ `Data Engineer` يكتب بيانات التجميع فيهما فقط ولا يملك إنشاء جداول `Backend`.

### 9. الأمن والخصوصية

- **الموافقة:** `consentGiven` شرط قبل إرسال البلاغ. شاشة الإبلاغ تشرح مراجعة المشرف واستخدام النص بعد إزالة `PII` في التدريب وقاعدة المعرفة، وأن `Backend` ينظف النص قبل تخزينه ولا يحتفظ بالخام، وأن الصور الأصلية لا تحفظ مع البلاغ، وأن البلاغ المقبول بعد جعله مجهول الهوية قد يبقى بعد حذف بيانات الحساب.
- **`PII` عند الاستقبال:** `Backend 1` يشغل `scrub` أوليًا `best-effort` داخل `API` قبل حفظ نص البلاغ؛ لا تحفظ نسخة خام في Reports. `Reviewer` و`Admin` لا يريان إلا النص المنظف.
- **ملكية القواعد والمراجعة:** `Data Engineer` يسلم `regexes` لأنماط أرقام الهاتف المصرية ومتغيرات كتابتها العربية والبريد والروابط الشخصية وأنماط الأسماء المحتملة، ويراجع جودة `scrub`. يستخدم `Backend` وخط البيانات الأنماط نفسها. قبل نقل أي نص إلى `dataset` أو `knowledge base`، ينفذ `Data Engineer` مرورًا ثانيًا ومراجعة جودة؛ `scrub` `best-effort` ولا يضمن كشف كل اسم.
- **الصور:** تحقق من `MIME` الفعلي والحجم، تخزين مؤقت محدود، نقل آمن لخدمة `AI`، حذف عند إتمام الفحص أو إلغائه، و`TTL` احتياطي. لا حفظ دائم للصورة؛ البلاغ يحفظ النص المستخرج والمنظف فقط.
- **حذف البيانات:** `DELETE` `/api/users/me/data` يحذف بيانات الحساب والفحوصات المرتبطة ورموز الأجهزة والجلسات وكل البلاغات `PendingReview` و`Rejected`، وكذلك `Accepted` الذي لم يدخل `dataset`. يبقى فقط البلاغ `Accepted` بعد `scrub` ومراجعة `Data Engineer` وإدخاله في `dataset` وإزالة رابط المستخدم؛ لا يحتفظ بأي بلاغ مرفوض أو نص خام أو `PII`. تحذف أيضًا فورًا بيانات فحص مرتبط ببلاغ `PendingReview` إذا سبق حذف كل بيانات الحساب.
- **المصادقة والصلاحيات:** `JWT` `access` مع `refresh token` قابل للإبطال والتدوير. كل مورد مستخدم محصور بمالكه؛ `Reviewer` للمراجعة والاتجاهات ونشر التنبيهات؛ `Admin` لإدارة الأدوار والجودة وسجل التدقيق. تحقق من الدور في `Backend`، لا في الواجهة فقط.
- **الأسرار:** تحفظ `API` keys وإعدادات البيئة في متغيرات/مخزن أسرار مناسب للبيئة؛ لا تضاف إلى Git أو تطبيقات العميل أو سجلات `CI`.
- **Rate limiting و`Cache`:** يطبق `Backend 2` تحديد المعدل. لا يسمح `Cache` بمشاركة بيانات مستخدم خاصة؛ مفاتيح الكاش لا تكشف نصوصًا أو `PII`، وتحدد مدة الصلاحية. حدود المعدل و`TTL` قيم تشغيلية مفتوحة.
- **السجلات والتدقيق:** سجل العمليات الحساسة والقرارات الإدارية دون نص الرسالة أو الصورة أو `token`. يسجل الفشل بـ `traceId`.
- **تكاملات خارجية:** تحفظ مفاتيح Fact Check وThreat Feeds في الخادم، ويرسل الحد الأدنى اللازم إلى كل مصدر. لا ترسل بيانات هوية المستخدم.
- **لا حجب تلقائي:** تعرض الواجهة النتيجة كتنبيه ومعلومة؛ لا تنفذ حظرًا أو حذفًا أو إرسالًا تلقائيًا نيابة عن المستخدم.

### 10. مستويات الحكم وقواعد UX المشتركة

| `verdict` | العرض | نص التوجيه |
|---|---|---|
| `Safe` | أخضر + أيقونة صح + نص «آمن» | تذكير أن الفحص تقدير مبني على الأدلة. |
| `Suspicious` | أصفر/برتقالي + أيقونة تنبيه + «مشبوه» | نصيحة واضحة مثل «متدوسش على الرابط، وتأكد من المصدر». |
| `Dangerous` | أحمر + أيقونة تحذير + «خطير» | توجيه جاد وغير مخيف، مع الأسباب والمصادر. |
| `Unsure` | رمادي + أيقونة سؤال + «مش متأكد» | شرح أن الأدلة غير كافية؛ يمكن للمستخدم التحقق أو الإبلاغ. |

لا يعتمد الحكم على اللون وحده. تعرض الواجهة `summary` و`reasons` ومصادر قابلة للضغط عندما يكون لها `URL`؛ `ModelAnalysis` نص بلا رابط. تعرض `confidence` بوضوح ومن دون ادعاء اليقين. رسائل التطبيق بالعربية المصرية البسيطة، قصيرة وغير مخيفة، والخط قابل للتكبير.

### 11. البيئات وتوزيع الخدمات

الخدمات المنطقية وأسماء `Compose`:

| الخدمة | التقنية/الغرض | المالك |
|---|---|---|
| `rasid-api` | ASP.NET Core، `REST`، صلاحيات، `SQL Server`، تكامل `AI` | `Backend 1` للنواة و`Backend 2` للتكامل والمهام المشتركة |
| `rasid-ai` | `FastAPI`/`Python`، `OCR` والوكلاء و`RAG` | `Data Scientist`؛ `Data Engineer` يملك خطوط البيانات و`Qdrant` |
| `rasid-qdrant` | `Qdrant` `standalone` | `Data Engineer` مع فريق `Python` |
| `rasid-db` | `SQL Server` لبيانات التطبيق | `Backend 1` |

`Backend 2` يملك ملف `Compose` الجذري و`.env.example` و`CI` البسيط. `Backend 1` يملك `Dockerfile` خدمة `API`، وعالم البيانات يملك `Dockerfile` خدمة `AI`، ومهندس البيانات يملك تعريف/تهيئة `Qdrant` وخطوط البيانات ويساعد `Backend 2`. تستخدم `SQL Server` صورة خدمة مناسبة بدل إضافة تقنية قاعدة بيانات أخرى. `React` و`Flutter` يعملان خارج `Compose` ويقرآن `API base URL` من `environment variable`.

لكل مطور `Compose` محلي؛ يشارك الفريق `VPS` للعرض والاختبار. لا تحدد هذه الوثيقة نهائيًا بيئة الإنتاج أو نطاقات أو مزود استضافة أو أسرار نشر. كل خدمة خارجية أو سر يضبط من البيئة ولا يثبت في الكود.

مسارات المستودع وتنظيمه الفعلي، وموقع ملف إعداد `embeddings`، لم تُحسم؛ راجع سؤال الملكية في قسم الأسئلة المفتوحة. الأسماء المنطقية أعلاه لا تفترض Monorepo.

### 12. إدارة التغيير

أي تغيير في `endpoint` أو `JSON` `field` أو enum أو صلاحية أو حالة أو polling أو `AI` `response` يعلن لجميع التراكات قبل الدمج. `Backend 1`/2 يحدثان `Swagger`، وعالم البيانات يحدث `OpenAPI` لخدمة `FastAPI` عند الحاجة، وتحدث أمثلة الردود واختبارات التكامل وخرائط الشاشات. لا يبدأ العميل تنفيذ عقد غير منشور. يسجل التغيير في سجل قرار/تغيير يوضح السبب والتأثير والمالكين.

## B. أقسام التراكات

### `Backend 1` — النواة الأساسية لـ `.NET`

**المسؤوليات**
- `Clean Architecture` بطبقات Domain وApplication وInfrastructure و`API`.
- `Auth`، `JWT`/`refresh`، أدوار `User`/`Reviewer`/`Admin`، تصميم `SQL Server` والقيود والعلاقات.
- تنفيذ الموارد الأساسية للفحص والسجل والإبلاغ وحذف بيانات المستخدم والتحقق من المدخلات ومعالجة الأخطاء الموحدة. ينفذ `Backend 1` الـ `PII` `scrub` داخل `API` عند استقبال البلاغ وقبل تخزين النص.
- حماية ملكية الموارد وتوثيق `Swagger`.

**المدخلات**
- قرارات العقد المشتركة وحقول `ScanResult` من الفريق.
- تعريف خدمة `AI` ومهلاتها من `Backend 2` وعالم البيانات.
- متطلبات الخصوصية والموافقة والنصوص من `UX/UI`.
- قواعد وأنماط `PII` `scrub` ومراجعة جودتها من `Data Engineer`.
- ملف جودة النموذج ومخطط الاتجاهات من `Data Engineer`/`Data Scientist`.

**المخرجات**
- `API` موثق مع أمثلة كاملة لكل `endpoint` إلى `Backend 2` و`React` و`Flutter` و`UX/UI`.
- مخطط `SQL` والعلاقات والترحيلات إلى `Backend 2` وعالم البيانات.
- ملفات `DB` `migration` وتعليمات تشغيلها إلى `Backend 2` لاستخدامها داخل `root docker-compose`.
- `Auth`، ملكية المورد، الحذف، وتحقق المدخلات إلى `Backend 2` لتكامل المهام.
- `Dockerfile` خدمة `API` إلى `Backend 2`.

**القرارات ذات الصلة**
1، 2، 4، 9، 10، 13، 15–25.

**العقود والواجهات**
- جميع مسارات المستخدم في القسم A.6، `ScanResult`، `ErrorResponse`، وأدوار الوصول.
- `Backend` لا يتصل بـ `Qdrant`. لا يعدل حقول `AI` عند تخزينها أو إعادتها.
- `Backend 1` ينفذ قواعد `scrub` التي يسلمها `Data Engineer` عند report intake، ويحفظ النص المنظف فقط؛ لا يرى `Reviewer` أو `Admin` نصًا خامًا.
- `DELETE` `/api/users/me/data` يطبق القرارات 17 و18 و24: يحذف بلاغات `PendingReview` و`Rejected` و`Accepted` غير المنقولة إلى `dataset` مجهول الهوية ورموز الأجهزة؛ وقاعدة الفحص المرتبط ببلاغ `PendingReview` عند حذف فحص واحد تطبق وفق القرار 25.

**تعريف الإنجاز**
- كل `Endpoint` مملوك له موثق ومغطى بحالات النجاح والتحقق والصلاحيات.
- يمكن تسجيل الدخول وإنشاء فحص وقراءة حالته وحذفه أو إلغاؤه والإبلاغ عنه وفق العقد.
- لا تتسرب بيانات مستخدم في قراءة مورد مستخدم آخر، ولا تبقى صور مؤقتة بعد انتهاء المعالجة.
- مخطط البيانات والترحيلات متوافقة مع `Backend 2`، وقد سلم `Backend 1` ملفات `migration` وتعليمات تشغيلها داخل `root docker-compose`.

**أسئلة ومخاطر مفتوحة**
- سياسة تدوير `refresh` `tokens` ومددها، وحدود حجم الطلبات ومعدلها تحتاج اعتمادًا تشغيليًا.
- تأكيد تفاصيل مسار المستودع وترحيلات قاعدة البيانات مع `Backend 2`.

### `Backend 2` — بوابة `AI` والمهام والتشغيل

**المسؤوليات**
- `REST` `gateway` بين `.NET` و`FastAPI`، المهلات، إعادة المحاولة المحدودة، تحويل الفشل إلى `Failed`، وتجاهل نتائج المهام الملغاة.
- طابور الصور والمهام المجدولة والكاش و`Rate Limiting` وإدارة الأسرار وإعدادات البيئات.
- `Admin` `APIs` والاتجاهات وجودة النموذج والتنبيهات و`Android` `Push` والتدقيق. يقرأ جداول الاتجاهات المجمعة في `SQL Server` باستعلامات عادية لبناء `endpoint trends`.
- ملكية `root docker-compose` و`.env.example` و`CI` البسيط. مساعدة `Data Engineer` في `Docker`.

**المدخلات**
- `API`/`schema` و`SQL` من `Backend 1`.
- `OpenAPI` وخدمة `AI` وحالات `agents` من `Data Scientist`.
- جداول الاتجاهات وملف الجودة من `Data Engineer`/`Data Scientist`.
- نصوص الشاشات وتدفق الإلغاء والإبلاغ والتنبيهات من `UX/UI` وفرق العملاء.

**المخرجات**
- خدمة `rasid-api` متكاملة مع `AI` والطابور و`DB`، وواجهات المشرف و`Admin`.
- `Compose` و`.env.example` و`CI` وأمثلة إعداد لكل المطورين.
- `Swagger` وأمثلة ردود نهائية إلى `React` و`Flutter` و`UX/UI`.
- `endpoint` `model-quality` يقرأ الملف المخزن الذي أصدره `Data Scientist` دون استدعاء حي لـ `Python`.

**القرارات ذات الصلة**
2–5، 9، 10، 15–18، 22–25.

**العقود والواجهات**
- `POST` `/v1/analyze/*`، `health`، `ScanResult`، `statuses`، `ErrorResponse`، cancellation، `Push`.
- `Backend` يسلم jobs للـ `AI` ويمتلك `lifecycle` `fields`. لا يتصل بـ `Qdrant`.
- يقرأ `Backend` اتجاهات `SQL` من `TrendDailyCategoryCounts` و`TrendDailyDomainCounts`؛ لا يمنح `Data Engineer` صلاحية على بقية `DB`.
- `Swagger` ينشر قائمة `error.code` الثابتة ويعامل إضافة رمز كتغيير عقد.
- `Push` `Android` فقط؛ حذف `device token` عند `logout` وحذف البيانات.

**تعريف الإنجاز**
- مسار نص/رابط وصورة يعمل حتى إرجاع `ScanResult`، مع مهلات وحالات خطأ وإلغاء واختبار تكامل.
- لا تعاد نتيجة job ملغى، ولا تخزن صورة بعد انتهاء التحليل.
- كل `Admin` `endpoint` له صلاحية و`response schema` واستخدام UI محدد.
- `Compose` و`.env.example` لا يحتويان أسرارًا؛ `CI` يبني الخدمات ويشغل الاختبارات المتفق عليها.
- `endpoint` الاتجاهات يقرأ الجدولين المخصصين باستعلامات `SQL` عادية ويعيد `TrendsReport` حسب `schema` المشترك.

**أسئلة ومخاطر مفتوحة**
- اختيار `Hangfire` أو `BackgroundService` مسؤولية `Backend 2`.
- تحديد معدل الطلبات و`TTL` للكاش والصورة وإعادة المحاولة بعد قياس زمن الخدمة.
- تثبيت شكل رسائل `Queue` و`health` degradation مع `Data Scientist`.

### مهندس البيانات — `Data Engineer`

**المسؤوليات**
- اختيار مجموعات بيانات عربية مفتوحة المصدر وتوثيق المصدر والترخيص والجودة.
- إعداد قواعد وأنماط `PII` `scrub` وتسليمها إلى `Backend 1`: `regexes` لصيغ أرقام مصرية وطرق كتابتها بالعربية، البريد، الروابط الشخصية، وأنماط أسماء محتملة. مراجعة جودة `scrub` الأولي، ثم إجراء مرور ثانٍ على النص قبل إدخاله إلى `dataset` أو `knowledge base`؛ تستخدم `pipeline` القواعد نفسها.
- تنظيم تدفق تقارير الفريق والمستخدمين بموافقة، وتنظيف النص العربي والتكرارات بعد استلام النسخة المنظفة من `Backend`.
- تعريف دليل التصنيف، initial `class distribution` لـ `Scam`/`Misinformation`/`Normal`، ومعالجة عدم التوازن.
- إنشاء `Test Set` ثابت من اليوم الأول لا يستخدم في التدريب أو ضبط النماذج.
- اختيار `embedding model` وإصداره وأبعاده، وتسجيلها في ملف `config` واحد يقرأه خط البيانات وخدمة عالم البيانات.
- ملكية `Qdrant` ومجموعة `claims_v1_<model>`؛ يتضمن placeholder اسم النموذج وإصداره، وتغيير النموذج ينشئ `collection` جديدة.
- جودة كل بيانات التدريب وملكية جداول اتجاهات مجمعة داخل `SQL Server`؛ مساعدة `Backend 2` في `Docker` عند الحاجة.

**المدخلات**
- قائمة المصادر المرخصة والمتطلبات من عالم البيانات.
- البلاغات المقبولة والنصوص المنظفة وحقول موافقتها من `Backend 2`؛ لا يستلم `raw report text`.
- احتياجات البحث ودقة الاسترجاع من عالم البيانات.
- `schema` الجداول المجمعة واحتياجات لوحة الاتجاهات من `Backend 2` و`React` 2.

**المخرجات**
- نسخ بيانات موثقة، دليل التصنيف، تقرير جودة وتوزيع الفئات، ومجموعة اختبار ثابتة إلى عالم البيانات.
- قواعد وأنماط `scrub` وملاحظات جودة النتائج إلى `Backend 1`؛ تستخدم `pipeline` الأنماط ذاتها.
- إعداد `embeddings` مشترك و`Qdrant` `collection` موثقة إلى عالم البيانات وخدمة `Python`.
- يكتب التجميعات اليومية فقط في `TrendDailyCategoryCounts` و`TrendDailyDomainCounts` داخل `SQL Server`، مع write `access` على هذين الجدولين فقط؛ `Backend 2` يقرأهما.
- مسار تسليم `Docker`/`Compose` ل`Backend 2`.

**القرارات ذات الصلة**
6–8، 10، 12، 14، 17، 19، 21، 23، 24.

**العقود والواجهات**
- كل سجل مستخدم في بيانات التدريب مرّ ب`scrub` `Backend` الأولي ومراجعة `Data Engineer` الثانية؛ الموافقة لازمة.
- قواعد `scrub` نفسها مشتركة بين `Backend` و`pipeline`؛ لا `raw report text` في مدخلات المراجعة أو `dataset`.
- لا synthetic data. كل مصدر له سجل `source`/`license`/`version`/`quality`.
- ملف `config` واحد يتضمن `model name` و`version` و`vector size`؛ لا hardcode.
- التنسيق مع عالم البيانات قبل تغيير `embedding model`؛ `collection` naming مطابق للقرار 7 في سجل مهام البيانات: `claims_v1_<model>`.

**تعريف الإنجاز**
- `dataset` versions قابلة لإعادة الإنتاج، `Test Set` مجمد ومفصول، تقارير جودة وتوازن وتكرار.
- `Qdrant` يعمل في `Compose`، ومجموعة المعرفة قابلة لإعادة البناء من الملفات المصدرية والإعداد المشترك.
- جدولَا الاتجاهات في `SQL Server` يحتويان أرقامًا مجمعة فقط ويغذيان `/api/admin/stats/trends`؛ صلاحية `Data Engineer` للكتابة عليهما فقط.
- مصدر كل مثال وشرط ترخيصه موثق.

**أسئلة ومخاطر مفتوحة**
- اختيار `Airflow` أو `Prefect` مسؤولية مهندس البيانات.
- يحدد المهندس الملف الفعلي المشترك للـ `embeddings` وصيغته وموقعه في المستودع.
- يجب التحقق من شروط كل `dataset` وقياس تمثيل اللهجة المصرية وحجم الفئات قبل اعتمادها.

### عالم البيانات — `Data Scientist`

**المسؤوليات**
- تنفيذ خدمة `FastAPI` ووكيل تحليل الرسائل والروابط والبحث عن الادعاءات وكاتب الحكم و`OCR`.
- بناء `RAG` باستخدام `Qdrant` ومصادر الأدلة، وإرجاع `JSON` منظم مطابق لقسم A.7.
- تدريب وتصنيف وتقييم النماذج وإصدار نموذج وملف جودة `JSON` بعد كل تدريب.
- قياس الدقة والاسترجاع وF1 والمعايرة لكل فئة، وتقييم جودة الشرح وتوثيق Ablation.
- الإبلاغ لمهندس البيانات عن كل مشكلة في البيانات تظهر أثناء التدريب.

**المدخلات**
- `datasets` ذات إصدارات ثابتة ودليل التصنيف و`Test Set` من `Data Engineer`.
- نصوص التدريب والمعرفة تصل بعد `scrub` من `Backend` ومراجعة `Data Engineer`؛ لا يستلم عالم البيانات نص تقرير خامًا.
- `embedding config` و`Qdrant` `collection` من `Data Engineer`.
- contract وtimeout وبيئة التطوير من `Backend 2`.
- نصوص واجهة النتيجة ورسائل `Unsure` من `UX/UI`.

**المخرجات**
- خدمة `rasid-ai` موثقة عبر `OpenAPI`، `Dockerfile`، `health` `endpoint`، وحقول التحليل إلى `Backend 2`.
- `model` artifacts وإصداراتها وتقرير `JSON` إلى `Backend 2`، مع بيان `modelVersion` و`datasetVersion`.
- نتائج القياس ومشكلات البيانات إلى `Data Engineer` والفريق.
- أمثلة نتيجة `Safe`/`Suspicious`/`Dangerous`/`Unsure` وفشل جزئي إلى `UX/UI`.

**القرارات ذات الصلة**
3، 5–8، 12، 14، 15، 17، 19.

**العقود والواجهات**
- يمرر حقول analysis فقط وفق `schema`، ويجعل `agents` موجودة دائمًا.
- يطبق `OCR` داخل الخدمة، ولا يحتفظ بالصورة؛ يستخدم `embedding config` المشترك بلا hardcode.
- لا يستند إلى استنتاج بلا `evidence`؛ ضعف الدليل ينتج `Unsure`.
- ملف الجودة يطابق `ModelQualityReport` المخزن عبر `Backend`.

**تعريف الإنجاز**
- كل `endpoint` له أمثلة نجاح وخطأ موثقة، ويمكن اختبار `health`.
- قياسات لكل فئة ومعايرة وconfusion matrix وAblation موثقة بإصدارات البيانات والنموذج.
- `Test Set` لا يدخل أي تدريب أو ضبط.
- الوكلاء يعيدون حالاتهم، وفشل وكيل لا يوقف المسار كله.

**أسئلة ومخاطر مفتوحة**
- تحديد عتبات `confidence` ومعيار كفاية الأدلة وقواعد التحول إلى `Unsure`؛ يقترحها عالم البيانات على validation ثم يراجعها الفريق قبل تثبيتها.
- تحديد متى يكون فشل وكيل بعينه غير مانع ومتى يجعل النتيجة `Unsure`؛ يجب ألا يترتب على فشل وكيل وحده `status`=`Failed`.
- الموديلات المذكورة في المصدر أمثلة مقارنة وليست اختيارًا نهائيًا؛ الاختيار من نتائج القياس.

### `Frontend React 1` — الموقع العام

**المسؤوليات**
- واجهة عربية RTL للموقع العام، فحص نص/رابط/صورة، عرض النتيجة والمصادر وسجل المستخدم والإبلاغ.
- عرض التنبيهات الحالية داخل الموقع بلا `Browser Push`.
- معالجة التحميل والفشل و`Unsure` والجلسة المنتهية وإتاحة الاستخدام.

**المدخلات**
- `Swagger` وأمثلة الحالات من `Backend 1`/2.
- الشاشات والـ `tokens` والنصوص من `UX/UI`.
- قواعد الحذف والموافقة من `Backend` و`UX/UI`.

**المخرجات**
- صفحات الموقع العام و`API base URL` من `environment variable`.
- قائمة الصفحات الفعلية والحالات إلى `UX/UI` قبل تثبيت التصميم.
- بلاغات تكامل وأمثلة واقعية من `Backend 2`.

**القرارات ذات الصلة**
1–5، 9، 11–13، 15–18، 22، 24، 25.

**العقود والواجهات**
- يستهلك `/api/scans`، `/api/scans/image`، `/api/scans/{id}`، `/api/scans`، `DELETE` `/api/scans/{id}`، `DELETE` `/api/users/me/data`، `/api/reports`، `/api/alerts` و`/api/alerts/{id}`، وauth routes.
- لا ينفذ `Share Target` أو Web `Push`؛ مشاركة التحذير فقط عبر واجهة مشاركة المتصفح عند توفرها.

**تعريف الإنجاز**
- كل صفحة مرتبطة بـ `endpoint` أو مصنفة صفحة ثابتة؛ لها حالات loading/empty/error/success.
- لا يعرض مصدر `ModelAnalysis` كوصلة، ولا يعتمد على اللون وحده.
- لا يوجد إذن إشعارات في خريطة الويب؛ التنبيهات في صفحة داخلية للموقع.

**أسئلة ومخاطر مفتوحة**
- يعرض تفاصيل التنبيه عبر صفحة detail مقترحة؛ `UX/UI` يؤكد محتواها.
- شاشة بلاغاتي المقترحة تحتاج اعتماد `UX/UI` مع توضيح أن البلاغ المقبول المجهول قد يختفي من الربط بالحساب.

### `Frontend React 2` — لوحة الإدارة والتحليلات

**المسؤوليات**
- لوحة مراجعة البلاغات والاتجاهات وجودة النماذج والمستخدمين والتنبيهات وسجل التدقيق.
- تطبيق صلاحيات العرض ودعم الفلاتر والترقيم والتأكيدات في العمليات الحساسة.

**المدخلات**
- `Admin` `APIs` وأدوار الصلاحيات وأمثلة `pagination` من `Backend 2`.
- مخططات الحقول ومؤشرات الجودة من `Data Engineer` وعالم البيانات.
- تصميم النظام وخرائط الشاشات من `UX/UI`.

**المخرجات**
- لوحة الإدارة مرتبطة بالـ `API` الحقيقي، مع ملاحظات عن البيانات/الحالات الناقصة.
- مواصفات الحقول والصفحات النهائية إلى `UX/UI`.
- ملاحظات عقدية إلى `Backend 2` قبل تغيير أي `endpoint`.

**القرارات ذات الصلة**
3–5، 9، 10، 12–15، 17، 19، 22، 23.

**العقود والواجهات**
- `GET` `/api/admin/reports`، `GET` `/api/admin/reports/{id}`، `PUT` .../`review`، `GET` trends، `GET` `model-quality`، `GET` users، `PUT` `role`، `POST` alerts، `GET` audit-logs.
- `Reviewer` للمراجعة والاتجاهات ونشر التنبيه؛ `Admin` للجودة وإدارة المستخدمين وسجل التدقيق.

**تعريف الإنجاز**
- لكل `endpoint` مستهلك واضح وشاشات empty/loading/error/success.
- تفاصيل البلاغ تعرض نتيجة `AI` وقرار المشرف منفصلين.
- لا تظهر `PII` بعد `scrub` التقرير؛ `Reviewer` و`Admin` لا يريان إلا النص المنظف، ولا تعرض الإحصائيات محتوى مستخدم.
- يعتمد عرض trends على `byCategory` و`topDomains` و`byDay` في `schema` المشترك.

**أسئلة ومخاطر مفتوحة**
- `Backend 2` يثبت صلاحيات كل `endpoint` قبل إتاحة عناصر القائمة.
- `React` 2 يقرأ اتجاهات الحملات عبر `GET` `/api/admin/stats/trends`؛ مصدر الأرقام جدولَا `SQL` المخصصان اللذان يكتبهما `Data Engineer`.

### `Flutter` — `Android`

**المسؤوليات**
- تطبيق `Android` وتكامل `WhatsApp` `Share Target` ورفع النص والرابط والصورة.
- عرض نتيجة الفحص وسجل المستخدم والإعدادات والإبلاغ ومشاركة التحذير.
- استقبال `Android` `Push` وتسجيل الجهاز وحذف `token` عند الخروج.

**المدخلات**
- `Swagger` ونماذج الردود من `Backend 1`/2.
- الشاشات والتصميم والنصوص من `UX/UI`.
- ضوابط مشاركة/احتفاظ الصور والموافقة من `Backend` و`Data Engineer`.

**المخرجات**
- تطبيق `Android` وتجربة `Share Target` إلى `UX/UI` والفريق للتكامل.
- أمثلة أجهزة/مشكلات share intake والصور إلى `Backend 2`.
- قائمة الصفحات والحالات النهائية إلى `UX/UI`.

**القرارات ذات الصلة**
1، 2، 4، 9–13، 15–18، 22، 24، 25.

**العقود والواجهات**
- `POST` `/api/scans`، `POST` `/api/scans/image`، `GET` `/api/scans/{id}`، سجل الفحوصات والحذف والإلغاء والبلاغات والتنبيهات و`POST` `/api/devices`.
- كل `API` يقرأ `base URL` من `environment variable`. `Share Target` هي طبقة `Android` المعزولة؛ بقية منطق `Flutter` لا يعتمد على `Android` `APIs`.
- إذن الإشعارات على `Android` فقط. يتم إرسال `deviceId` عند `logout` لحذف الرمز.

**تعريف الإنجاز**
- مشاركة نص/رابط/صورة من `WhatsApp` تصل إلى شاشة التأكيد ثم الفحص.
- تغطية انقطاع الإنترنت والملف الكبير والفشل و`Unsure` و`Failed` والإلغاء وانتهاء الجلسة.
- حذف الصورة المؤقتة ورسالة الإبلاغ والموافقة واضحة؛ لا تخزن الصورة في التطبيق بعد تسليمها.
- لا يقال إن `iOS` جاهز.

**أسئلة ومخاطر مفتوحة**
- تجربة مشاركة الصور تختلف حسب Intent؛ تختبر على أجهزة `Android` متاحة.
- دعم `iOS` يبقى هدفًا مستقبليًا ولا يعتمد عليه التسليم.

### `UI/UX`

**المسؤوليات**
- مقابلات وبحث مستخدمين، `user` journeys، خرائط شاشات الموبايل والويب واللوحة، و`Figma`.
- نظام تصميم موحد، RTL، ألوان وأيقونات وخطوط قابلة للتكبير، accessibility.
- صياغة النصوص المصرية للنتائج و`Unsure` والفشل والإبلاغ والموافقة والإلغاء.
- اختبار الاستخدام جولتين على الأقل وتحسين التصميم.

**المدخلات**
- حقول `API` والحالات الحقيقية وأمثلة الردود من `Backend`.
- حدود `evidence` والثقة والوكلاء من عالم البيانات.
- قيود `Android` و`Share Target` من `Flutter`.
- حقول الاتجاهات والمراجعة من `React` 2.

**المخرجات**
- `Figma` و`tokens` وأيقونات ونصوص معتمدة إلى `Flutter` و`React` 1/2.
- خريطة شاشة تربط كل `endpoint` بمستهلك، وصف لحالات التحميل والفشل والإلغاء.
- نص تأكيد حذف الفحص يوضح أن البلاغ المرتبط قيد المراجعة سيبقى بالنص المنظف ونتيجة `AI` حتى قرار `Reviewer`، وأن حذف كل البيانات يزيله فورًا.
- نص موافقة يشرح مراجعة المشرف واستخدام النص بعد إزالة `PII`، وأن البلاغات المقبولة المجهولة قد تبقى بعد حذف الحساب.
- تقرير جولتي اختبار قابل للتتبع.

**القرارات ذات الصلة**
1، 2، 4، 11–13، 15–19، 22، 24، 25.

**العقود والواجهات**
- يستند التصميم إلى الحقول في `ScanResult` وAlert و`ReportSummary` ولا يخترع حقول `API`.
- لا يستخدم اللون وحده، ويعرض مصادر `ModelAnalysis` نصًا بلا رابط.
- يشرح نص الموافقة أن `Backend` ينظف النص عند الاستقبال ولا يحفظ الخام، وأن `Data Engineer` يراجع التنظيف مرة أخرى قبل استخدامه.
- إشعار الإذن للموبايل فقط. `React` يعرض تنبيهات داخل الموقع.

**تعريف الإنجاز**
- كل شاشة في الخريطة لها `endpoint` أو توضح أنها ثابتة، وكل `endpoint` له شاشة/flow أو توصية إزالة.
- نماذج الحكم الأربعة والفشل والإلغاء والتأخير والبلاغ والموافقة معتمدة ومختبرة.
- التسليم يحتوي `Figma` ومكتبة المكونات والنصوص والأيقونات ونتائج الاستخدام.

**أسئلة ومخاطر مفتوحة**
- اعتماد شاشة «بلاغاتي» التي تستخدم `GET` `/api/reports/mine`، مع توضيح سلوك اختفاء البلاغ بعد قبوله وإخفاء هويته.
- اعتماد صفحة تفاصيل التنبيه التي تستخدم `GET` `/api/alerts/{id}`.
- مراجعة نص الموافقة أخلاقيًا ضمن إطار الجامعة قبل جمع بيانات حقيقية.

## C. الملاحق

### الملحق A — مصفوفة التبعيات والتسليم

| المالك | يسلم | المستلم | الترتيب/بوابة التسليم |
|---|---|---|---|
| `Backend 1` | `OpenAPI`/`Swagger`، schemas، auth، `SQL` `model`، `DB` `migration` scripts وتعليمات تشغيلها | `Backend 2`، `React` 1/2، `Flutter`، `UX/UI` | أولًا؛ يسلم ملفات `migrations` إلى `Backend 2` لاستخدامها داخل `root docker-compose` قبل ربط الخدمات |
| `Data Engineer` | `datasets` بإصدارات، licenses، label guide، `Test Set` ثابت، `embedding config`، `Qdrant` `collection` | `Data Scientist` | مبكرًا؛ لا يبدأ التقييم النهائي قبل تثبيت النسخ |
| `Data Engineer` | قواعد `PII` `scrub` إلى `Backend 1`؛ ثم `TrendDailyCategoryCounts` و`TrendDailyDomainCounts` بأرقام مجمعة | `Backend 1` و`Backend 2` ثم `React` 2 | `Backend 1` ينفذ `scrub`؛ `Data Engineer` يكتب في جدولي trends فقط؛ `Backend` يقرأ باستعلام `SQL` عادي؛ لا نصوص أو `PII` |
| `Data Scientist` | `rasid-ai` `OpenAPI`، `Dockerfile`، `AI` `schema`، أمثلة agent states | `Backend 2` | بعد اتفاق `schema` والمهلة |
| `Backend 2` | `Compose`، `.env.example`، `CI`، `gateway`، polling، cancellation، `Admin` `APIs` | كل التراكات | بالتوازي؛ يحتفظ `Backend 2` بملف التشغيل الجذري |
| `UI/UX` | `Figma`، `tokens`، رسائل عربية، موافقة، حالات الشاشات | `Flutter` و`React` 1/2 | بعد استلام أمثلة `API` الفعلية |
| `React` 1/2 و`Flutter` | قائمة صفحات وحالات تنفيذ نهائية | `UI/UX` | قبل قفل التصميم |
| عالم البيانات | `model-quality JSON` بإصدار النموذج والبيانات | `Backend 2` | بعد كل `training run` |
| `Flutter` | `Android` `Share Target` و`Android` `device token` flow | `Backend 2` و`UX/UI` | في التكامل الرأسي الأول |
| `Backend 2` | `Docker` build/run instructions | كل التراكات | مع أول نسخة `Compose`؛ يساعده `Data Engineer` |

ترتيب التنفيذ المقترح:

1. اعتماد العقد المشترك، `statuses`، أدوار الصلاحية، result `fields`، وشاشات MVP.
2. بناء `Backend` core و`AI`/Data و`Qdrant` وواجهات `Figma` بالتوازي على العقود المنشورة.
3. تشغيل السيناريو الرأسي: `WhatsApp` share → scan → poll → result → report → `review` → `dataset`.
4. التحقق من الخصوصية والحذف والإلغاء والحالات الجزئية وجودة النماذج واختبار الاستخدام.
5. إعداد العرض والتقرير؛ يبقى النشر النهائي مؤجلًا.

### الملحق B — قائمة سيناريو التكامل

#### المسار الأساسي: `WhatsApp` إلى الحكم

- يشارك المستخدم رسالة أو رابطًا أو صورة إلى تطبيق `Flutter` على `Android`.
- يعرض التطبيق المحتوى المستلم للتأكيد؛ لا يرفع الصورة قبل طلب الفحص.
- يرسل النص/الرابط إلى `POST` `/api/scans`، أو الصورة إلى `POST` `/api/scans/image`.
- يستقبل `id` موحدًا ويبدأ `Polling` وفق نوع المدخل. بعد 10 ثوانٍ يعرض رسالة الطمأنة وخيار الإلغاء.
- يختبر المسار نتائج `Safe` و`Suspicious` و`Dangerous` و`Unsure`؛ `Unsure` تظل `Completed`.
- يعرض `reasons` و`sources`؛ `ModelAnalysis` يظهر بلا رابط.
- يتحقق أن فشل وكيل ظاهر في `agents` ولا يوقف المسار كله.
- يلغي فحصًا في `Pending` وآخر بدأ في `Python`؛ يتأكد أن لا نتيجة متأخرة تُحفظ وأن الصورة/المحتوى يحذف.
- يختبر انتهاء المهلة، خطأ خدمة `AI`، صورة كبيرة/نوع غير مدعوم، وضعف الشبكة.

#### البلاغ والمراجعة

- يفتح المستخدم نموذج الإبلاغ من `ScanResult`.
- يشرح النموذج `consentGiven` وما يغطيه وما يبقى بعد حذف البيانات، ويطلب موافقة صريحة؛ ويبين أن `Backend` ينظف النص عند الاستقبال ولا يحفظ نسخة خام.
- يرسل بلاغًا مربوطًا بـ `scanId` أو نصًا مباشرًا بدونه؛ عند وجود `scanId` يأخذ `Backend` النص من الفحص ولا يسمح بتعديله، وعند غيابه ينظف نص المستخدم عند الاستقبال؛ لا يرفع الصورة الأصلية للبلاغ.
- ينفذ `Backend 1` `scrub` أوليًا `best-effort` قبل تخزين النص؛ لا تحفظ نسخة خام، و`Reviewer`/`Admin` لا يرى إلا النص المنظف. `Data Engineer` يسلم الأنماط ويراجع جودة `scrub`.
- يراجع `Reviewer` البلاغ ويقبله أو يرفضه أو يعدل التصنيف مع `note`.
- عند القبول، ينفذ `Data Engineer` مرورًا ثانيًا بالقواعد نفسها ويراجع الجودة قبل إدخال النص إلى نسخة بيانات/معرفة؛ لا يحدث `training` تلقائي غير مضبوط.
- يحذف المستخدم بياناته: تحذف بلاغات `PendingReview` و`Rejected` و`Accepted` التي لم تدخل `dataset` بعد `scrub` ومراجعة `Data Engineer` وإزالة الهوية، مع البيانات القابلة للربط وdevice `tokens`. يبقى فقط البلاغ `Accepted` الذي دخل `dataset` بعد `scrub` ومراجعة `Data Engineer` وأصبح مجهول الهوية.
- يختبر حذف فحص منفرد مرتبط ببلاغ `PendingReview`: يختفي من التاريخ فقط؛ يبقى النص المنظف ونتيجة `AI` حتى قرار `Reviewer` ثم تحذف بيانات الفحص المرتبطة؛ حذف كل البيانات قبل القرار يحذف كل شيء فورًا؛ وتظهر واجهة حذف الفحص هذا التنبيه.
- يختبر أن `React` لا يرسل `Push`، وأن `Android` يسجل `device token` ويحذفه عند `logout` وحذف الحساب.

### سجل التغييرات المنفذة على المصدر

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

### الأسئلة المفتوحة والمخاطر

- **`Backend 2`:** يختار `Hangfire` أو `BackgroundService` ويوثق القرار؛ ويحدد retries وtimeouts وrate limits بعد قياس التشغيل.
- **`Data Engineer`:** يختار `Airflow` أو `Prefect`، `dataset` المرخص، التوزيع الأولي للفئات، `embedding model`، وموقع/صيغة ملف الإعداد المشترك.
- **`Data Scientist` مع `Backend 2`:** يحدد عتبة `confidence` ومعيار كفاية الأدلة و`Unsure`، وما الوكلاء الذين يعد فشلهم غير مانع. يجب أن يعكس `agents` الفشل وألا يتحول فشل وكيل منفرد إلى `Failed`.
- **`UX/UI` والفريق:** اعتماد شاشة «بلاغاتي» لـ `GET` `/api/reports/mine`؛ المقبول قد يختفي من الحساب بعد إزالة رابط الهوية. إن لم تعتمد الشاشة يحذف `endpoint` من العقد.
- **`UX/UI` والفريق:** اعتماد صفحة تفاصيل التنبيه المرتبطة بـ `GET` `/api/alerts/{id}`. إن لم تعتمد يحذف `endpoint` أو يدمج مع صفحة القائمة.
- **`Backend 1`/2:** تثبيت الحد الأقصى للصورة، `TTL` الاحتياطي، `pageSize` الأقصى، ومدد `refresh token` وrate limits في إعدادات موثقة.
- **مالكو التراكات:** يقترح كل تراك مسارات مستودعه وتنظيمه؛ `Backend 2` يحدد layout الكلي وجذر `Compose`، و`Data Engineer` يحدد موقع ملف إعداد `embeddings` المشترك.

- **الفريق:** تفاصيل النشر النهائي تبقى مؤجلة حتى نهاية المشروع، وفق القرار 9.

