# ملاحظات الواجهات: المصادقة (G1)

> لـ React وFlutter وUX. كل المسارات تحت `/api/auth`. JSON بـ `camelCase`. التواريخ ISO 8601 UTC.

## الـ Endpoints

| Method | Route                | يحتاج Bearer | الرد                                                        |
| ------ | -------------------- | ------------ | ----------------------------------------------------------- |
| POST   | `/api/auth/register` | لأ           | `201 { user, accessToken, refreshToken, expiresInSeconds }` |
| POST   | `/api/auth/login`    | لأ           | `200` نفس الشكل                                             |
| POST   | `/api/auth/refresh`  | لأ           | `200 { accessToken, refreshToken, expiresInSeconds }`       |
| POST   | `/api/auth/logout`   | آه           | `204`                                                       |
| GET    | `/api/auth/me`       | آه           | `200 { id, email, role, createdAt }`                        |

- `user` = `{ id, email, role, createdAt }`. `role` واحد من `User` و`Reviewer` و`Admin`.
- الطلبات: `register` = `{ email, password, displayName }`، `login` = `{ email, password }`، `refresh` = `{ refreshToken }`، `logout` = `{ refreshToken, deviceId? }`.
- الهيدر: `Authorization: Bearer <accessToken>`.
- مدة `accessToken` 15 دقيقة (`expiresInSeconds = 900`)، و`refreshToken` 30 يوم.
- ردود `/api/auth` عليها `Cache-Control: no-store`.

## شكل الأخطاء

كل خطأ بالشكل ده، والـ `code` هو المعرّف الثابت (مش الرسالة):

```json
{
  "code": "validation_error",
  "message": "المدخلات غير صالحة.",
  "details": [{ "field": "email", "message": "الإيميل مطلوب." }],
  "traceId": "00-..."
}
```

| الحالة | `code`             | متى                                                                                                                                                 |
| ------ | ------------------ | --------------------------------------------------------------------------------------------------------------------------------------------------- |
| 400    | `validation_error` | مدخلات غلط. `details` فيه أسماء الحقول: `email` و`password` و`displayName` و`refreshToken` و`deviceId`. وكمان JSON تالف أو body فاضي (الحقل `body`) |
| 401    | `unauthorized`     | مفيش توكن أو تالف أو منتهي أو المستخدم اتحذف/اتعطّل، أو بيانات دخول غلط، أو refresh token مرفوض                                                     |
| 403    | `forbidden`        | مسجل دخول لكن الدور ما يسمحش                                                                                                                        |
| 409    | `conflict`         | `register` بإيميل مستخدم قبل كده                                                                                                                    |

- رسالة الدخول الغلط **واحدة** سواء الإيميل مش موجود أو كلمة السر غلط. اعرضها زي ما هي.
- `traceId` اعرضه في شاشة الخطأ أو سجّله عندك عشان نقدر نتتبع المشكلة.

## اللغة (`Accept-Language`)

- ابعت `Accept-Language: ar` أو `Accept-Language: en` مع **كل** طلب، حتى طلبات الدخول والتسجيل (قبل ما يبقى فيه توكن). مفيش إعداد على الحساب: اللغة بتتحدد لكل طلب لوحده.
- المدعوم `ar` و`en` بس. `en-US` وأي `en-*` = `en`. أي لغة تانية، أو لو الهيدر مش موجود = **`ar`** (الافتراضي).
- `?culture=` والـ cookie **مش بيشتغلوا**: الهيدر هو الوحيد.
- اللي بيتغير هو `message` وكل `details[].message`. الـ `code` وأسماء الحقول في `details[].field` وشكل الجسم **ثابتين دايمًا**، فابني منطق الواجهة على `code` مش على نص الرسالة.
- كل رد (نجاح أو خطأ) فيه `Content-Language: ar|en` و`Vary: Accept-Language`. الهيدر `Content-Language` معروض للـ CORS لو محتاج تقراه من الويب.
- ردود النجاح ما بتتأثرش باللغة (نفس الجسم بالظبط).
- مثال: `register` بإيميل مستخدم مع `Accept-Language: en` بيرجّع `409` و`code = conflict` و`message = This email is already registered.`

## قواعد الإدخال (افحصها على العميل، والـ Backend هو المرجع)

- الإيميل: مطلوب، صيغة صحيحة، حتى 256 حرف (بيتحول lowercase عندنا).
- كلمة السر: من 8 إلى 64 حرف، فيها حرف ورقم.
- الاسم `displayName`: من 2 إلى 60 حرف. بيتخزن ومبيرجعش في الردود.

## التعامل مع 401 (الأهم)

لما أي طلب محمي يرجع `401`:

1. لو فيه `refresh` شغّال دلوقتي، استنى نتيجته.
2. لو لأ، نادي `POST /api/auth/refresh` **مرة واحدة**.
3. لو نجح: **خزّن الـ `refreshToken` الجديد فورًا** (القديم بقى ملغي)، وأعد الطلب الأصلي مرة واحدة بالـ `accessToken` الجديد.
4. لو فشل (`401`): امسح التوكنات وارجع لشاشة الدخول. ما تعيدش المحاولة.

ما تعملش حلقة refresh ← 401 ← refresh.

## Single-flight للـ refresh (إلزامي)

الـ refresh بيدوّر الرمز في كل استخدام. لو **طلبين استخدموا نفس الـ `refreshToken` في نفس الوقت**، الـ Backend بيعتبر ده سرقة محتملة ويبطّل **كل جلسات المستخدم على كل الأجهزة**.

- لازم يبقى فيه طلب `refresh` واحد في نفس الوقت، وباقي الطلبات اللي جاها `401` تستنى نفس النتيجة (promise مشترك في React، و`Completer` أو mutex في Flutter).
- في الويب: لو التطبيق مفتوح في أكتر من تاب، نسّق بينهم (`navigator.locks` أو `BroadcastChannel`) عشان تابين ما يعملوش refresh مع بعض بنفس الرمز.
- لو عايز تجدد قبل الانتهاء (مثلًا قبل دقيقة)، برضه من نفس الـ single-flight.
- لو الجلسة اتبطلت بالإعادة دي، المستخدم هيلاقي نفسه خرج: اعرض رسالة "الجلسة انتهت، سجّل دخول تاني".

## الخروج

- `POST /api/auth/logout` بالـ Bearer والـ `refreshToken` الحالي: بيبطّل **الجلسة الحالية بس** (باقي الأجهزة بتفضل).
- امسح التوكنات من الجهاز **دايمًا**، حتى لو الطلب فشل (شبكة أو 401).
- بعد الخروج الـ `refreshToken` بقى ملغي، فاستخدامه تاني = إعادة استخدام (يبطّل كل الجلسات).

## الأدوار

- `Reviewer` و`Admin` منفصلين، **مفيش وراثة** (Admin مش بيدخل مسارات Reviewer والعكس). ابني الـ navigation على `role` بس.
- دور المستخدم بيتفحص من الـ DB في كل طلب، فلو Admin غيّر دورك، الـ API بيطبّقه فورًا حتى بنفس التوكن. حدّث الواجهة بـ `GET /api/auth/me` (مثلًا عند فتح التطبيق وعند `403`).
- التسجيل الذاتي دايمًا بيعمل `User`.

## تخزين التوكنات (توصية)

- الـ Backend مش بيستخدم cookies، فالتخزين مسؤولية العميل.
- ويب: `accessToken` في الذاكرة بس، و`refreshToken` في مكان واحد (مع مراعاة خطر XSS).
- Flutter: `flutter_secure_storage`.
- ممنوع تسجّل التوكنات أو كلمة السر في أي log أو analytics.

## CORS

الـ origins المسموحة بتتحدد من الـ Backend (`RASID_CORS_ORIGINS`). لو بتشتغل على `localhost` بمنفذ معيّن، قولنا نضيفه.

## مش موجود في v1

نسيت كلمة السر، تغيير كلمة السر، تأكيد البريد، وتعديل الملف الشخصي.

---

# ملاحظات الواجهات: فحص الصور (G4)

> لـ React وFlutter وUX. قواعد الأخطاء واللغة و`401` اللي فوق بتنطبق هنا كمان.

## الرفع

`POST /api/scans/image` — يحتاج Bearer، ودور `User` بس.

- الجسم `multipart/form-data` فيه حقل **واحد** اسمه `file` وفيه ملف واحد. أي حقل زيادة = `400`.
- لازم `Content-Type` للملف (`image/jpeg` أو `image/png` أو `image/webp`) وامتداد اسم الملف يطابقوا نوعه الحقيقي.
- ما تحطش هيدر `Content-Type` للطلب بإيدك: سيب المتصفح أو Dio يضيفه بالـ `boundary`.
- النجاح: `202`

```json
{ "id": "3b1c2f7e-5a0e-4a53-9a77-0f3a1f0b6c11", "status": "Pending", "inputType": "Image", "createdAt": "2026-11-04T10:00:00Z" }
```

## الحدود (افحصها على العميل، والـ Backend هو المرجع)

- الصيغ: JPEG وPNG وWebP بس. HEIC (صور iPhone) وGIF مرفوضين، فحوّل الصورة لـ JPEG قبل الرفع.
- الحجم: حتى 10 MiB.
- الأبعاد: أقصى ضلع 4096 بكسل، وأقصى 16 مليون بكسل. صغّر صور الكاميرا الكبيرة قبل الرفع.
- الصور المتحركة مرفوضة.

## أخطاء الرفع (مفيش فحص بيتعمل)

| الحالة | `code` | متى |
| ------ | ------ | --- |
| 400 | `validation_error` | مفيش `file`، أو أكتر من ملف، أو حقول زيادة (`details[].field = "file"`) |
| 401 | `unauthorized` | التوكن ناقص أو منتهي |
| 403 | `forbidden` | الدور مش `User` |
| 413 | `file_too_large` | الملف أكبر من 10 MiB |
| 415 | `unsupported_media_type` | الطلب مش multipart، أو النوع مش مدعوم، أو `Content-Type` والامتداد مش مطابقين |
| 422 | `image_unsupported` | الأبعاد أكبر من الحد، أو صورة متحركة، أو ملف تالف |

## المتابعة

- `GET /api/scans/{id}` كل **3 ثواني** لحد **90 ثانية**.
- بعد 10 ثواني اعرض رسالة طمأنة وزر إلغاء.
- وقف الـ polling لما `status` يبقى `Completed` أو `Failed` أو `Cancelled`.
- `Completed`: `verdict` واحد من `Safe` و`Suspicious` و`Dangerous` و`Unsure`.
- لو الصورة مفيهاش نص مقروء، الفحص بيخلص `Completed` بـ `Unsure`. ده مش خطأ.
- `Failed`: الرد `200`، والسبب في `error.code` و`error.message`. الأكواد: `ai_timeout` و`ai_unavailable` و`image_unsupported` و`pii_scrub_failed` و`internal_error`.
- إعادة المحاولة بعد `Failed` = رفع الصورة من الأول (الصورة بتتمسح من عندنا).

## الإلغاء والحذف

- `POST /api/scans/{id}/cancel`: للفحص اللي لسه `Pending` أو `Processing`. لو خلص بالفعل بيرجع `409 conflict`.
- `DELETE /api/scans/{id}`: بيحذف الفحص نهائيًا (`204`).

## الخصوصية

- الـ API ما بيخزنش الصورة بشكل دائم وما بيرجعهاش، والنص المستخرج منها ما بيتعرضش. لو محتاج تعرض الصورة للمستخدم، اعرضها من النسخة اللي على جهازه.

---

# ملاحظات الواجهات: البلاغات (G6)

> لـ React وFlutter وUX. قواعد الأخطاء واللغة و`401` اللي فوق بتنطبق هنا كمان.

## مسارات المستخدم (دور `User` بس)

| Method | Route | الجسم | الرد |
| ------ | ----- | ----- | ---- |
| POST | `/api/reports` | `{ scanId, consentGiven }` أو `{ text, consentGiven }` | `201 { id, status, createdAt }` |
| GET | `/api/reports/mine?page=&pageSize=` | — | `200 { items: [{ id, status, createdAt, reviewedAt }], page, pageSize, total }` |
| DELETE | `/api/users/me/data` | `{ confirmation: true }` | `200 { deleted, deletedCounts: { scans, reports, devices, sessions } }` |

- `status` واحد من `PendingReview` و`Accepted` و`Rejected`. `reviewedAt` بيبقى `null` قبل المراجعة.
- `pageSize` الافتراضي 20 والأقصى 50.

## الحدود (افحصها على العميل، والـ Backend هو المرجع)

- ابعت `scanId` **أو** `text`، واحد منهم بس.
- `consentGiven` لازم `true` (checkbox واضح قبل الإرسال).
- النص المباشر: من 10 إلى 4000 حرف.
- البلاغ من فحص: الفحص لازم يكون بتاعك وحالته `Completed`، وكل فحص يتبلّغ عنه مرة واحدة.
- البيانات الشخصية بتتشال من النص قبل الحفظ، والنص الطويل جدًا بيتقص من غير خطأ. التنظيف مش ضمان، فنبّه المستخدم ما يكتبش بيانات شخصية.

## أكواد الأخطاء

| الحالة | `code` | متى |
| ------ | ------ | --- |
| 400 | `validation_error` | مصدر ناقص أو الاتنين مع بعض، أو `consentGiven` مش `true`، أو طول النص برّه الحدود، أو `confirmation` مش `true` |
| 403 | `forbidden` | الدور مش `User` |
| 404 | `not_found` | الفحص مش موجود أو بتاع حد تاني |
| 409 | `conflict` | الفحص لسه ما خلصش بنجاح، أو اتبلّغ عنه قبل كده، أو صورة من غير نص |
| 422 | `pii_scrub_failed` | التنظيف فشل، ومفيش أي حاجة اتحفظت |

## «بلاغاتي»

- البلاغ المقبول بيفضل ظاهر `Accepted` لحد ما يدخل بيانات التدريب، وبعدها **بيختفي** من القايمة. ده مش خطأ.
- المقبول اللي بيتستبعد بيتحذف وبيختفي برضه.
- `Rejected` بيظهر بالحالة والتواريخ بس.
- الرد ما فيهوش نص البلاغ ولا `scanId`.

## حذف البيانات = حذف الحساب

- اعرضه للمستخدم على إنه **حذف الحساب نهائيًا** مع تأكيد صريح.
- بيمسح الفحوصات والبلاغات والجلسات. البلاغات اللي دخلت بيانات التدريب بتفضل من غير أي ربط بصاحبها.
- بعد النجاح امسح التوكنات من الجهاز وارجع لشاشة التسجيل. التوكن القديم بيرجّع `401`.
- `devices` = عدد الأجهزة المسجلة اللي اتمسحت.
- آخر حساب Admin ما يتحذفش، والمسار ده أصلًا لدور `User` بس.

## شاشات المراجع (دور `Reviewer` بس، و`Admin` بياخد `403`)

| Method | Route | الرد |
| ------ | ----- | ---- |
| GET | `/api/admin/reports?status=&page=&pageSize=` | `items: [{ id, status, submittedAt }]`. الافتراضي `PendingReview`، الأقدم أولًا |
| GET | `/api/admin/reports/{id}` | `{ id, status, cleanedText, analysisSnapshot, category, consentGiven, decision, note, submittedAt, reviewedAt }` |
| PUT | `/api/admin/reports/{id}/review` | الجسم `{ decision, category?, note? }` ← `200` بنفس شكل التفاصيل |

- `decision` = `Accept` أو `Reject`. `note` اختيارية لحد 500 حرف.
- `Accept` محتاج فئة: اللي المراجع يختارها، وإلا فئة التحليل. لو مفيش الاتنين = `400` على `category`.
- `Reject` بيمسح النص والفئة والتحليل والملاحظة، فاعرض تأكيد قبله.
- مراجعة بلاغ اتراجع قبل كده = `409`، فحدّث القايمة.
- `analysisSnapshot` بيبقى `null` في بلاغ النص المباشر وبعد المراجعة، و`links` فيه أسماء النطاقات بس.

---

# ملاحظات الواجهات: الاتجاهات (G7)

## `GET /api/admin/stats/trends` (دور `Reviewer` بس، و`Admin` و`User` بياخدوا `403`)

`from` و`to` اختياريين بصيغة `yyyy-MM-dd`، أيام **UTC** والاتنين داخلين في المدى. الافتراضي آخر 30 يوم، والأقصى 366 يوم.

```json
{
  "from": "2026-11-27",
  "to": "2026-12-26",
  "byCategory": [
    { "category": "Scam", "count": 0 },
    { "category": "Misinformation", "count": 0 },
    { "category": "Normal", "count": 0 }
  ],
  "unclassifiedCount": 0,
  "topDomains": [],
  "byDay": []
}
```

- `byCategory` دايمًا فيها الفئات الثلاثة. `unclassifiedCount` منفصل، فاعرضه كشريحة لوحده.
- مجموع `byCategory` + `unclassifiedCount` = مجموع `byDay`.
- `byDay` فيها الأيام اللي ليها بيانات بس، فاملأ الأيام الناقصة بصفر في الرسم.
- `topDomains` أعلى 10. النطاق اللي تكراره قليل (أقل من 5 افتراضيًا) ما بيظهرش.
- اعرض النطاقات **كنص عادي**، مش رابط.
- مدى مقلوب أو أطول من 366 يوم = `400 validation_error`.
- الأرقام من تجميع الـ DE، مش لحظية. قبل ما التجميع يشتغل هترجع أصفار وقوائم فاضية، فجهّز حالة «مفيش بيانات».

---

# ملاحظات الواجهات: الإدارة والتنبيهات والأجهزة (G8)

> لـ React وFlutter وUX. قواعد الأخطاء واللغة و`401` اللي فوق بتنطبق هنا كمان.

## التواريخ (مهم لكل الـ API)

- كل التواريخ في الردود UTC وآخرها `Z`. حوّلها للتوقيت المحلي وقت العرض بس.
- أي تاريخ بتبعته (`startsAt` و`endsAt`) لازم فيه `Z` أو offset زي `+02:00`، وإلا `400`.
- القوايم كلها: `page` و`pageSize` (الافتراضي 20 والأقصى 50)، وصفحة بعد الأخيرة بترجع `200` بقائمة فاضية.

## التنبيهات (من غير تسجيل دخول)

| Method | Route | الرد |
| ------ | ----- | ---- |
| GET | `/api/alerts?page=&pageSize=` | `{ items: [{ id, title, description, startsAt, endsAt, createdAt }], page, pageSize, total }` |
| GET | `/api/alerts/{id}` | `{ id, title, description, startsAt, endsAt, createdAt }` |

- القائمة فيها النشط بس، الأحدث بداية أولًا. `endsAt` ممكن `null`.
- `/{id}` بيفتح المنتهي كمان، والمجدول أو المحذوف `404`.

## التنبيهات (دور `Reviewer` بس)

| Method | Route | الجسم | الرد |
| ------ | ----- | ----- | ---- |
| POST | `/api/admin/alerts` | `{ title, description, startsAt?, endsAt? }` | `201` بنفس شكل التفاصيل |
| DELETE | `/api/admin/alerts/{id}` | — | `204` |

- `title` من 3 لـ 120 حرف، و`description` مطلوب لحد 2000.
- `startsAt` الافتراضي دلوقتي. `endsAt` لازم في المستقبل ومش قبل `startsAt`.
- **مفيش endpoint بيعرض المجدول.** احتفظ بالـ `id` من رد الـ `POST`، وإلا مش هتقدر تحذف تنبيه لسه ما بدأش.

## الإدارة (دور `Admin` بس، و`Reviewer` بياخد `403`)

| Method | Route | الجسم / query | الرد |
| ------ | ----- | ------------- | ---- |
| GET | `/api/admin/users` | `role?, page, pageSize` | `items: [{ id, email, role, status, createdAt }]`، الأحدث أولًا |
| PUT | `/api/admin/users/{id}/role` | `{ role }` | `200 { id, role, updatedAt }` |
| GET | `/api/admin/audit-logs` | `action?, from?, to?, page, pageSize` | `items: [{ id, actorId, action, targetType, targetId, createdAt }]` |
| GET | `/api/admin/stats/model-quality` | `testSet?=open\|egy` | `200` التقرير، أو `404 model_quality_unavailable` |
| POST | `/api/admin/model-quality` | تقرير JSON حسب `ai/contracts` | `201` نفس التقرير، `400` مخالف، `409` مكرر |

- تغيير دورك أنت، أو شيل آخر Admin = `409`. نفس الدور = `200` من غير تغيير.
- `from` و`to` أيام UTC بصيغة `yyyy-MM-dd` والاتنين داخلين. `action` واحد من: `role.change` و`report.review` و`alert.create` و`alert.delete` و`quality.publish` و`user.delete_data` و`auth.refresh_reuse` و`service.key_failed`، وغير كده `400`.
- `model-quality` من غير `testSet` بيرجّع أحدث `egy`، وإلا أحدث `open`. اعرض `testSetName` للمستخدم، وجهّز حالة «مفيش تقرير» على `404`.

## الأجهزة والإشعارات (Flutter، دور `User` بس)

- `POST /api/devices` بـ `{ "platform": "Android", "token": "<FCM registration token>" }` ← `201 { id, registeredAt }`.
- نادِه بعد الدخول، وكل ما FCM يغيّر الـ token. التكرار آمن وبيرجّع نفس الـ `id`، والـ token بينتقل لآخر مستخدم سجّله.
- **احفظ الـ `id` وابعته `deviceId` في `logout`**، وإلا الإشعارات هتفضل توصل بعد الخروج.
- الإشعار: `notification.title` = عنوان التنبيه، و`data` = `{ "type": "alert", "alertId": "<guid>" }`. افتح `GET /api/alerts/{alertId}`، واتعامل مع `404` (اتحذف).
- الإشعار لسه ما اتجربش على جهاز حقيقي: محتاج مشروع Firebase و`google-services.json` (X-04). ثبّتوا `applicationId` قبل ما تعملوه.
