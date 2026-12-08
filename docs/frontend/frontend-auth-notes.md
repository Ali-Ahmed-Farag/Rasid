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
