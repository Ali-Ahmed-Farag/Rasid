# المطلوب من React

> تطبيقين: **React 1** الموقع العام (دور `User`)، و**React 2** لوحة الإدارة (`Reviewer` و`Admin`). الباك إند خلص لحد G8، فتقدروا تبدأوا عليه مباشرة.
> الملف ده قايمة الشغل. التفاصيل في المرجع، وأشكال الردود والأخطاء في ملاحظات الواجهات.

## اقروا دول

1. [`frontend/Rasid-React-Implementation-Reference.md`](../../frontend/Rasid-React-Implementation-Reference.md): الهيكل والصفحات والقواعد.
2. [`docs/frontend/frontend-notes.md`](frontend-notes.md): الدخول والـ refresh، فحص الصور، البلاغات، الاتجاهات، الإدارة والتنبيهات.
3. `http://localhost:64495/swagger`: العقد الفعلي. **لو المرجع اختلف عن Swagger، Swagger هو الصح**، وبلّغونا.

## تشغيل الباك إند عندكم

اتبعوا [`backend/README.md`](../../backend/README.md) أقسام 2 لـ 4، والـ API هيبقى على `http://localhost:64495`.
المرجع حاطط الـ proxy على `8080`، فغيّروه في `vite.config.ts` لـ `64495`.

حسابات التجربة: `user@rasid.local` و`reviewer@rasid.local` بكلمة سر `RASID_SEED_DEV_PASSWORD`، وحساب الـ Admin من `RASID_SEED_ADMIN_EMAIL` و`RASID_SEED_ADMIN_PASSWORD`.

## الأساس المشترك (الأول)

- [ ] الـ workspace و`packages/shared`: الأنواع، `ApiClient`، الـ tokens، RTL، تخزين التوكنات، الـ router

---

## React 1: الموقع العام

- [ ] **الحساب:** التسجيل والدخول والـ refresh (طلب واحد في نفس الوقت، وبين التابات كمان) وW-02 وW-03
- [ ] **الفحص:** W-04 وW-05: نص أو رابط أو صورة، الـ polling، الأحكام الأربعة، الفشل، الإلغاء والحذف، بوابة الإفصاح
- [ ] **السجل والبلاغات والتنبيهات:** W-06 لـ W-10، وW-01 الرئيسية
- [ ] **الإعدادات والصفحات الثابتة:** W-11 لـ W-14

| Method | Route |
|---|---|
| POST | `/api/auth/register` و`login` و`refresh` و`logout` |
| GET | `/api/auth/me` |
| POST | `/api/scans` و`/api/scans/image` و`/api/scans/{id}/cancel` |
| GET | `/api/scans` و`/api/scans/{id}` |
| DELETE | `/api/scans/{id}` و`/api/users/me/data` |
| POST | `/api/reports` |
| GET | `/api/reports/mine` و`/api/alerts` و`/api/alerts/{id}` |

الموقع **مش بيستخدم** `/api/devices` (الإشعارات أندرويد بس).

---

## React 2: لوحة الإدارة

- [ ] **الدخول والـ layout والحماية حسب الدور:** A-01 وA-02
- [ ] **البلاغات ومراجعتها:** A-03 وA-04
- [ ] **الاتجاهات:** A-05
- [ ] **التنبيهات:** A-06
- [ ] **المستخدمين وسجل التدقيق:** A-08 وA-09
- [ ] **جودة الموديل:** A-07 (الـ schema لسه Draft: H-07)

| Method | Route | الدور |
|---|---|---|
| POST / GET | `/api/auth/login` و`refresh` و`logout` و`me` | الكل |
| GET | `/api/admin/reports` و`/api/admin/reports/{id}` | Reviewer |
| PUT | `/api/admin/reports/{id}/review` | Reviewer |
| GET | `/api/admin/stats/trends` | Reviewer |
| GET | `/api/alerts` (النشط) | الكل |
| POST / DELETE | `/api/admin/alerts` و`/api/admin/alerts/{id}` | Reviewer |
| GET | `/api/admin/users` | Admin |
| PUT | `/api/admin/users/{id}/role` | Admin |
| GET | `/api/admin/audit-logs` | Admin |
| GET | `/api/admin/stats/model-quality` | Admin |
| POST | `/api/admin/model-quality` (اختياري) | Admin |

---

## خدوا بالكم

- **اللغة:** المرجع مكتوب على إنه عربي بس (RD-18)، لكن المشروع قرر **عربي وإنجليزي**. اتفقوا على ده قبل البداية، وابعتوا `Accept-Language` مع كل طلب.
- `Reviewer` و`Admin` منفصلين: كل واحد بياخد `403` على صفحات التاني.
- **مفيش endpoint بيعرض التنبيهات المجدولة.** احتفظوا بالـ `id` من رد الإنشاء.
- التواريخ UTC وآخرها `Z`. أي تاريخ بتبعتوه لازم فيه `Z` أو offset.
- نصوص الـ AI تتعرض كنص عادي، والروابط المستخرجة من الرسالة والنطاقات مش قابلة للضغط.

## محتاج يتحسم

- [ ] نصوص الإفصاح والخصوصية (X-05)
- [ ] دومين وTLS وhost الإدارة (X-06)
- [ ] تأكيد فصل `Reviewer` عن `Admin` (X-10)
