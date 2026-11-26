# مرجع تطبيقات React — منصة راصد (Rasid)

> **React + TypeScript + Vite + TanStack Query + Tailwind** — واجهتين عربيتين RTL: **الموقع العام** و**لوحة الإدارة**
> هذا الملف مرجع التنفيذ لتطبيقي الويب، ومطابق لـ `Rasid-UIUX-Plan.md` (شاشات `W-01..W-14` و`A-01..A-10`) و`Rasid-Backend-Master-Spec.md` (v1.2.1) و`Rasid-Backend-Implementation-Reference.md`. لو فيه تعارض، الـ Spec هو المرجع للعقد، وخطة الـ UI/UX هي المرجع للمحتوى.

## طريقة الاستخدام

- كل عنصر عليه مربع أبيض ⬜ = **لم يكتمل بعد**. عند الانتهاء استبدله بمربع أخضر 🟩.
- للعد السريع: ابحث عن `⬜` (المتبقي) أو `🟩` (المنجز).
- شجرة الملفات (القسم 1) تتبع **إنشاء الملفات**، وباقي الأقسام تتبع **السلوك**: الشبكة والـ hooks والصفحات والقواعد والتحقق والأمان والاختبارات والنشر.
- الرموز: **`RD-n`** قرار خاص بالويب (قسم 3)، **`W-xx`** صفحة في الموقع العام، **`A-xx`** صفحة في لوحة الإدارة، **`C-xx`** مكوّن مشترك، **`BD-n` / `CHG-n` / `X-n`** من الـ Spec.
- القيم الرقمية (مهل، حدود) **ابتدائية** نفس قيم الـ Spec وبتتأكد بالقياس.
- الكود في الملحق **مسودات** لازم تتجرب وتتراجع.

---

## 1) هيكل المشروع (Structure)

```text
rasid/web/
├── ⬜ package.json              # workspaces
├── ⬜ pnpm-workspace.yaml
├── ⬜ tsconfig.base.json
├── ⬜ eslint.config.js
├── ⬜ .prettierrc
├── ⬜ .gitignore
├── ⬜ README.md
├── ⬜ Dockerfile                # بناء التطبيقين + صورة Caddy (يسلّمها لـ Backend 2)
├── ⬜ Caddyfile                 # مسودة (قسم 16)
├── packages/
│   └── shared/
│       ├── ⬜ package.json
│       ├── ⬜ tsconfig.json
│       └── src/
│           ├── ⬜ index.ts
│           ├── api/
│           │   ├── ⬜ client.ts               # axios + baseURL
│           │   ├── ⬜ auth-interceptor.ts     # توكن + refresh مرة واحدة (single-flight)
│           │   ├── ⬜ api-error.ts            # ApiError { code, message, details, traceId }
│           │   ├── ⬜ error-messages.ts       # code → رسالة عربي حسب السياق
│           │   ├── ⬜ token-store.ts          # واجهة TokenStore (memory + localStorage/sessionStorage)
│           │   └── ⬜ endpoints.ts            # دوال الـ API المشتركة (auth, scans, reports, alerts)
│           ├── types/
│           │   ├── ⬜ enums.ts                # Verdict, ScanStatus... + normalizers
│           │   ├── ⬜ common.ts               # Paged<T>, ErrorBody
│           │   ├── ⬜ auth.ts
│           │   ├── ⬜ scans.ts
│           │   ├── ⬜ reports.ts
│           │   ├── ⬜ alerts.ts
│           │   └── ⬜ admin.ts
│           ├── lib/
│           │   ├── ⬜ input-detector.ts       # نص أو رابط
│           │   ├── ⬜ file-checks.ts          # الحجم + magic bytes
│           │   ├── ⬜ schemas.ts              # zod schemas
│           │   ├── ⬜ formatters.ts           # تواريخ وأرقام
│           │   ├── ⬜ warning-text.ts         # نص «شارك التحذير»
│           │   └── ⬜ cn.ts
│           ├── i18n/
│           │   └── ⬜ strings.ar.ts           # نصوص الواجهة (مسودات الـ UX)
│           ├── styles/
│           │   ├── ⬜ tailwind-preset.ts      # tokens من الـ UX (ألوان الأحكام، خطوط، مسافات)
│           │   └── ⬜ base.css                # RTL + الخط + focus ring
│           └── ui/
│               ├── ⬜ VerdictBadge.tsx          # C-01
│               ├── ⬜ VerdictCard.tsx           # C-02
│               ├── ⬜ ReasonsList.tsx           # C-03
│               ├── ⬜ SourcesList.tsx           # C-04
│               ├── ⬜ ExtractedBox.tsx          # C-05
│               ├── ⬜ ScanStatusChip.tsx        # C-06
│               ├── ⬜ ReportStatusChip.tsx      # C-07
│               ├── ⬜ InputTypeIcon.tsx         # C-08
│               ├── ⬜ DisclosureGate.tsx        # C-09
│               ├── ⬜ ConsentCheckbox.tsx       # C-10
│               ├── ⬜ ConfirmDialog.tsx         # C-11
│               ├── ⬜ StateViews.tsx            # C-12 Empty / Error / Loading
│               ├── ⬜ CharCounter.tsx           # C-13
│               ├── ⬜ FileLimitHint.tsx         # C-13
│               ├── ⬜ ShareWarningButton.tsx    # C-14
│               ├── ⬜ AlertCard.tsx             # C-15
│               ├── ⬜ Pagination.tsx            # C-16
│               ├── ⬜ DataTable.tsx             # C-16
│               ├── ⬜ OfflineBanner.tsx
│               └── ⬜ Toaster.tsx
├── react-public/                # الموقع العام
│   ├── ⬜ package.json
│   ├── ⬜ vite.config.ts        # proxy /api → الـ Backend
│   ├── ⬜ tailwind.config.ts
│   ├── ⬜ postcss.config.js
│   ├── ⬜ tsconfig.json
│   ├── ⬜ index.html            # lang="ar" dir="rtl"
│   ├── ⬜ .env.development
│   ├── public/
│   │   ├── fonts/               # ⬜ الخط العربي المعتمد (استضافة ذاتية، بدون CDN)
│   │   ├── ⬜ favicon.svg
│   │   └── ⬜ robots.txt
│   └── src/
│       ├── ⬜ main.tsx
│       ├── app/
│       │   ├── ⬜ providers.tsx          # QueryClient + Auth + Toaster
│       │   ├── ⬜ router.tsx             # createBrowserRouter (lazy routes)
│       │   ├── ⬜ query-client.ts
│       │   ├── ⬜ ErrorBoundary.tsx
│       │   └── layouts/
│       │       ├── ⬜ PublicLayout.tsx    # شريط علوي + تذييل
│       │       └── ⬜ RequireAuth.tsx
│       ├── auth/
│       │   ├── ⬜ AuthContext.tsx         # bootstrap + login + logout + onSessionExpired
│       │   └── ⬜ token-store.public.ts   # access في الذاكرة، refresh في localStorage
│       ├── features/
│       │   ├── home/
│       │   │   └── ⬜ HomePage.tsx                  # W-01
│       │   ├── auth/
│       │   │   ├── ⬜ RegisterPage.tsx              # W-02
│       │   │   ├── ⬜ LoginPage.tsx                 # W-03
│       │   │   └── ⬜ hooks.ts                      # useRegister / useLogin / useLogout
│       │   ├── scan/
│       │   │   ├── ⬜ ScanPage.tsx                  # W-04
│       │   │   ├── ⬜ ScanResultPage.tsx            # W-05
│       │   │   ├── ⬜ hooks.ts                      # useCreateScan / useScanPolling / useCancelScan / useDeleteScan
│       │   │   └── components/
│       │   │       ├── ⬜ ScanForm.tsx
│       │   │       ├── ⬜ ImageDropzone.tsx
│       │   │       ├── ⬜ WaitingView.tsx
│       │   │       ├── ⬜ ResultView.tsx
│       │   │       └── ⬜ FailedView.tsx
│       │   ├── history/
│       │   │   ├── ⬜ HistoryPage.tsx               # W-06
│       │   │   └── ⬜ hooks.ts
│       │   ├── report/
│       │   │   ├── ⬜ ReportPage.tsx                # W-07
│       │   │   ├── ⬜ MyReportsPage.tsx             # W-08
│       │   │   └── ⬜ hooks.ts
│       │   ├── alerts/
│       │   │   ├── ⬜ AlertsPage.tsx                # W-09
│       │   │   ├── ⬜ AlertDetailsPage.tsx          # W-10
│       │   │   └── ⬜ hooks.ts
│       │   ├── settings/
│       │   │   ├── ⬜ SettingsPage.tsx              # W-11
│       │   │   ├── ⬜ DeleteAccountPage.tsx         # W-12
│       │   │   └── ⬜ hooks.ts
│       │   └── static/
│       │       ├── ⬜ HowItWorksPage.tsx            # W-13
│       │       ├── ⬜ PrivacyPage.tsx               # W-13
│       │       └── ⬜ NotFoundPage.tsx              # W-14
│       └── test/
│           ├── ⬜ setup.ts
│           └── ⬜ msw-handlers.ts
├── react-admin/                 # لوحة الإدارة
│   ├── ⬜ package.json
│   ├── ⬜ vite.config.ts
│   ├── ⬜ tailwind.config.ts
│   ├── ⬜ postcss.config.js
│   ├── ⬜ tsconfig.json
│   ├── ⬜ index.html
│   ├── ⬜ .env.development
│   └── src/
│       ├── ⬜ main.tsx
│       ├── app/
│       │   ├── ⬜ providers.tsx
│       │   ├── ⬜ router.tsx
│       │   ├── ⬜ query-client.ts
│       │   ├── ⬜ ErrorBoundary.tsx
│       │   └── layouts/
│       │       ├── ⬜ AdminLayout.tsx        # A-02 (Sidebar حسب الدور + شريط علوي)
│       │       └── ⬜ RoleGuard.tsx          # C-17
│       ├── auth/
│       │   ├── ⬜ AuthContext.tsx
│       │   └── ⬜ token-store.admin.ts       # access في الذاكرة، refresh في sessionStorage
│       ├── components/
│       │   ├── ⬜ KpiCard.tsx                # C-18
│       │   ├── ⬜ BarChartCard.tsx           # C-18
│       │   ├── ⬜ LineChartCard.tsx          # C-18
│       │   ├── ⬜ ReportSnapshotView.tsx     # C-19
│       │   ├── ⬜ DateRangeField.tsx
│       │   └── ⬜ JsonViewer.tsx             # عرض تقرير الجودة (قابل للطي)
│       ├── features/
│       │   ├── auth/
│       │   │   ├── ⬜ AdminLoginPage.tsx            # A-01
│       │   │   └── ⬜ hooks.ts
│       │   ├── reports/
│       │   │   ├── ⬜ ReportsListPage.tsx           # A-03
│       │   │   ├── ⬜ ReportDetailPage.tsx          # A-04
│       │   │   └── ⬜ hooks.ts
│       │   ├── trends/
│       │   │   ├── ⬜ TrendsPage.tsx                # A-05
│       │   │   └── ⬜ hooks.ts
│       │   ├── alerts/
│       │   │   ├── ⬜ AdminAlertsPage.tsx           # A-06
│       │   │   └── ⬜ hooks.ts
│       │   ├── quality/
│       │   │   ├── ⬜ QualityPage.tsx               # A-07
│       │   │   └── ⬜ hooks.ts
│       │   ├── users/
│       │   │   ├── ⬜ UsersPage.tsx                 # A-08
│       │   │   └── ⬜ hooks.ts
│       │   ├── audit/
│       │   │   ├── ⬜ AuditPage.tsx                 # A-09
│       │   │   └── ⬜ hooks.ts
│       │   └── errors/
│       │       ├── ⬜ ForbiddenPage.tsx             # A-10
│       │       └── ⬜ NotFoundPage.tsx              # A-10
│       └── test/
│           ├── ⬜ setup.ts
│           └── ⬜ msw-handlers.ts
└── e2e/
    ├── ⬜ playwright.config.ts
    ├── ⬜ public-scan.spec.ts
    ├── ⬜ public-report.spec.ts
    └── ⬜ admin-review.spec.ts
```

> **W-14** (الحالات العامة) هي `NotFoundPage` و`ErrorBoundary` و`OfflineBanner` وخريطة `error-messages.ts`. **A-10** هي `ForbiddenPage` و`NotFoundPage` و`ErrorBoundary`.

---

## 2) مراحل تنفيذ الويب

القاعدة: **شريحة رأسية بدري.** التطبيقين بيشتغلوا من أول يوم على **الـ AI stub** (`BE-T-004`) وأمثلة الردود في الملحق أ في الـ Spec، ومعاهم MSW للاختبار بدون Backend.

- ⬜ **0. الأساس** — الـ workspace و`shared` (types، `ApiClient`، tokens الـ UX، RTL، الخط)، `AuthContext` وتخزين التوكنات، الـ Router والـ providers، proxy الـ dev
- ⬜ **1. الحساب (عام)** — W-02 التسجيل، W-03 الدخول، `refresh` (single-flight)، `RequireAuth`
- ⬜ **2. الفحص (عام)** (**نقطة تسليم M1**) — W-04 الإدخال (نص/رابط/صورة)، `useScanPolling`، W-05 الانتظار والنتيجة بالأربع أحكام، Failed/Cancelled، الإلغاء والحذف، بوابة الإفصاح
- ⬜ **3. السجل والبلاغات والتنبيهات (عام)** — W-06، W-07، W-08، W-09، W-10، شارك التحذير، W-01 الرئيسية
- ⬜ **4. الإعدادات والصفحات الثابتة** — W-11، W-12، W-13، W-14
- ⬜ **5. لوحة الإدارة** — A-01 و A-02 (الدخول والـ Layout والـ RoleGuard) ← A-03 و A-04 (البلاغات والمراجعة) ← A-05 (الاتجاهات) ← A-06 (التنبيهات) ← A-08 و A-09 (المستخدمون والتدقيق) ← A-07 (الجودة بعد H-07)
- ⬜ **6. تحصين ونشر** — الاختبارات (MSW + Playwright)، إمكانية الوصول، CSP والـ headers، Dockerfile وCaddyfile، CI

> ما فيش تواريخ (X-09). الأولوية للمراحل **0 و1 و2** (بتفتح الاختبار مع الـ UX)، وللإدارة بعد ما شكل `AdminReportDetail` يتأكد.

---

## 3) قرارات معمارية وقواعد عامة (RD)

- ⬜ **RD-01 الأدوات:** `Vite` + `React` + `TypeScript` (strict)، و**monorepo** بـ `pnpm workspaces`: تطبيقين (`react-public`, `react-admin`) وحزمة `packages/shared`.
- ⬜ **RD-02 التنقل:** `react-router-dom` بـ `createBrowserRouter` وصفحات `lazy` (تقسيم الكود).
- ⬜ **RD-03 بيانات السيرفر:** `@tanstack/react-query` لكل القراءات (cache، pagination، `refetchInterval` للـ polling، invalidation بعد التعديل). **مفيش Redux.** الحالة المحلية بـ `useState`/Context (الجلسة، الإعدادات).
- ⬜ **RD-04 النماذج:** `react-hook-form` + `zod` (المخططات المشتركة في `shared/lib/schemas.ts`).
- ⬜ **RD-05 الواجهة:** `Tailwind CSS` + `Radix UI` (primitives بلا ستايل: Dialog, Tabs, Select, Checkbox, Switch) + `lucide-react`. الـ RTL بـ **logical utilities** (`ms-`/`me-`/`ps-`/`pe-`/`text-start`) مش `ml-`/`mr-`. الـ tokens من الـ UX في `tailwind-preset.ts` المشترك.
- ⬜ **RD-06 الرسوم** (الإدارة فقط): `recharts`، وتتجرب في RTL (قد نعكس المحاور).
- ⬜ **RD-07 الشبكة:** `axios` بـ interceptors. **مفيش retry تلقائي على `POST`** (مفيش `Idempotency-Key`، فالإعادة = فحص مكرر). الـ retry للـ `GET` بحد (مرتين) وبـ backoff.
- ⬜ **RD-08 الأنواع:** `union types` حرفية بأسماء العقد (`'Safe'`...) + **normalizers** وقت التشغيل: الحكم المجهول ← `Unsure` (**ممنوع `Safe`**)، وحالة الفحص المجهولة ← `Processing`.
- ⬜ **RD-09 التوكنات:** `accessToken` **في الذاكرة فقط**، و`refreshToken` في `localStorage` (الموقع العام) أو `sessionStorage` (الإدارة، يتمسح بقفل التبويب). **ما يتسجلش ولا يظهر.** (بديل أأمن بـ httpOnly cookie محتاج `CHG` في الـ Backend، سؤال مفتوح.)
- ⬜ **RD-10 عرض نصوص الذكاء الاصطناعي كنص عادي فقط** (`summary`/`reasons`/`sources[].title`/`claims`...) بدون `dangerouslySetInnerHTML` ولا Markdown (BD-34). قاعدة ESLint `react/no-danger` = error.
- ⬜ **RD-11 الروابط:** `extracted.links` **نص غير قابل للضغط**. روابط المصادر (`sources[].url` غير `null` فقط) بـ `target="_blank" rel="noopener noreferrer"` وبعد تأكيد «هتخرج لموقع خارجي».
- ⬜ **RD-12 الاستضافة:** ملفات static خلف **Caddy** (profile `edge`)، و`/api/*` بيتعمل له reverse proxy لـ `rasid-api` من نفس الـ host (**same-origin، بدون CORS**). **مسارات `/internal/*` ما بتتعملش proxy أبدًا.** الموصى به: host منفصل للإدارة (`admin.<domain>`) عشان الـ origin يتفصل، والبديل المؤقت مسار `/admin` (يعتمد على X-06).
- ⬜ **RD-13 التطوير:** proxy في `vite.config.ts` لـ `/api` (مفيش CORS). `RASID_CORS_ORIGINS` في الـ Backend للحالات الاستثنائية فقط.
- ⬜ **RD-14 الـ polling:** `refetchInterval` من React Query: نص/رابط **2s** لحد **30s**، صورة **3s** لحد **90s**، ويوقف عند `Completed`/`Failed`/`Cancelled`. عند الوصول للحد ← حالة `timedOut` (حدّث / إلغاء) و**ما فيش إعادة تشغيل للفحص تلقائيًا**. بيوقف لما التبويب مش ظاهر (`refetchIntervalInBackground: false`) ويجلب فورًا عند الرجوع.
- ⬜ **RD-15 بوابة الإفصاح:** قبل أول فحص (مرة واحدة) وعند التسجيل، مرتبطة بنسخة النص `disclosureVersion` في `localStorage` (مفتاح مخصوص).
- ⬜ **RD-16 الصور:** `File` في الذاكرة فقط، ومعاينة بـ `URL.createObjectURL` مع `revokeObjectURL` عند الإزالة أو الإلغاء أو بعد الإرسال. **ما بتتخزنش** في أي storage. اسم الملف الأصلي **ما بيتبعتش** (`image.<ext>`).
- ⬜ **RD-17 الميزات المستبعدة في v1:** Web Push، Service Worker، PWA، Share Target (مستحيل على الويب).
- ⬜ **RD-18 اللغة:** عربية RTL فقط (`<html lang="ar" dir="rtl">`). كل النصوص في `shared/i18n/strings.ar.ts`. القيم الـ LTR (روابط، إيميلات، نطاقات، معرفات) بـ `dir="ltr"` أو `<bdi>` عشان ما تتلخبطش.
- ⬜ **RD-19 التواريخ:** `Intl.DateTimeFormat('ar-EG')` من `formatters.ts` بتوقيت المتصفح. الأرقام (عربية-هندية أو غربية) قرار موحّد مفتوح مع الـ UX.
- ⬜ **RD-20 صلاحيات الإدارة:** الواجهة بتخفي وتمنع حسب `role` (`RoleGuard`) لكن **الـ Backend هو الحَكَم**. الدخول المباشر بالرابط لصفحة غير مسموحة ← `403`. مفيش وراثة Admin ← Reviewer (X-10).
- ⬜ **RD-21 حالة القوائم الإدارية في الـ URL:** الفلاتر والترقيم في `searchParams` (قابلة للمشاركة والرجوع).
- ⬜ **RD-22 الأخطاء** كلها بتتحول لـ `ApiError(code, message, details, traceId, statusCode, retryAfter, kind)`، والرسائل المعروضة من `error-messages.ts` حسب `code` والسياق (مش من `message` الخام).
- ⬜ **RD-23 إمكانية الوصول:** WCAG AA، ترتيب Tab منطقي، focus ظاهر، `aria-live` لحالة الفحص، وإغلاق النوافذ بـ `Esc`، وتسميات للأيقونات.
- ⬜ **RD-24 الاختبارات:** `Vitest` + `Testing Library` + `MSW`، و`Playwright` للـ e2e.
- ⬜ **RD-25 البيئات:** `VITE_API_BASE_URL` (فاضي = same-origin) و`VITE_BASE` (الافتراضي `/`، و`/admin/` لو المسار البديل).
- ⬜ **RD-26 SEO:** الصفحات الثلاث (الرئيسية، كيف يعمل، الخصوصية) قابلة للفهرسة. صفحات التطبيق (`/scans/*`, `/history`, `/settings`...) بـ `noindex`.
- ⬜ **RD-27 بدون طرف ثالث:** مفيش analytics ولا خطوط/سكربتات من CDN خارجي (خصوصية + CSP). الخطوط مستضافة ذاتيًا.
- ⬜ **RD-28 الـ logs:** `console.*` ممنوع في الإنتاج لأي محتوى فحص أو توكنات أو أجسام طلبات (قاعدة ESLint `no-console` مع استثناء `warn/error` بدون بيانات).

---

## 4) الحزم و الإعداد

|  | الحزمة | الاستخدام |
|---|---|---|
| ⬜ | `react` + `react-dom` + `typescript` + `vite` + `@vitejs/plugin-react` | الأساس |
| ⬜ | `react-router-dom` | التنقل |
| ⬜ | `@tanstack/react-query` | بيانات السيرفر والـ polling |
| ⬜ | `axios` | الشبكة والـ interceptors |
| ⬜ | `react-hook-form` + `zod` + `@hookform/resolvers` | النماذج والتحقق |
| ⬜ | `tailwindcss` + `postcss` + `autoprefixer` | التصميم |
| ⬜ | `@radix-ui/react-dialog` / `-tabs` / `-select` / `-checkbox` / `-switch` / `-toast` | مكوّنات بلا ستايل (accessible) |
| ⬜ | `lucide-react` | الأيقونات |
| ⬜ | `clsx` + `tailwind-merge` | دمج الـ classes |
| ⬜ | `recharts` (الإدارة فقط) | الرسوم البيانية |
| ⬜ | `vitest` + `@testing-library/react` + `@testing-library/user-event` + `jsdom` | الاختبارات |
| ⬜ | `msw` | محاكاة الـ API في الاختبارات والتطوير |
| ⬜ | `@playwright/test` | e2e |
| ⬜ | `eslint` + `typescript-eslint` + `eslint-plugin-react-hooks` + `eslint-plugin-jsx-a11y` + `prettier` | الجودة |

```ts
// react-public/vite.config.ts
import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';

export default defineConfig({
  plugins: [react()],
  base: process.env.VITE_BASE ?? '/',          // الإدارة (المسار البديل): '/admin/'
  server: {
    port: 5173,                                 // الإدارة: 5174
    proxy: { '/api': { target: 'http://localhost:8080', changeOrigin: true } },
  },
});
```

```tsx
// src/app/providers.tsx (مختصر)
export function Providers({ children }: { children: React.ReactNode }) {
  return (
    <QueryClientProvider client={queryClient}>
      <AuthProvider>
        {children}
        <Toaster />
      </AuthProvider>
    </QueryClientProvider>
  );
}

// src/app/query-client.ts
export const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      staleTime: 30_000,
      retry: (count, err) => !(err instanceof ApiError && (err.statusCode ?? 0) >= 400 && err.statusCode !== 429 && (err.statusCode ?? 0) < 500) && count < 2,
      refetchOnWindowFocus: true,
    },
    mutations: { retry: false },                // مفيش retry على التعديلات (RD-07)
  },
});
```

- ⬜ ضبط الـ workspace (`pnpm-workspace.yaml`، `tsconfig.base.json`، path alias لـ `@rasid/shared`).
- ⬜ ضبط Tailwind بـ `tailwind-preset.ts` المشترك (ألوان الأحكام، الخط، مقاسات اللمس ≥ 44px للأزرار الأساسية).
- ⬜ `index.html`: `lang="ar" dir="rtl"`، `meta viewport`، `theme-color`، و`noindex` للتطبيقات (ما عدا الصفحات العامة الثلاث).
- ⬜ ESLint: `react/no-danger`, `jsx-a11y/*`, `no-console`، و`@typescript-eslint/no-explicit-any`.

---

## 5) الأنواع (Types) والـ Normalizers

> أسماء الحقول مطابقة لعقد الـ API بالظبط (`camelCase`). القيم بأسماء العقد (`PascalCase`). كل قراءة من الـ API بتعدّي على **normalizers** قبل ما توصل للـ UI.

### 5.1 الـ Enums (`shared/types/enums.ts`)

- ⬜ `Role` — `User` · `Reviewer` · `Admin`
- ⬜ `InputType` — `Text` · `Link` · `Image` (المجهول ← `Text`)
- ⬜ `ScanStatus` — `Pending` · `Processing` · `Completed` · `Failed` · `Cancelled` (**المجهول ← `Processing`**) + `isFinalStatus()`
- ⬜ `Verdict` — `Safe` · `Suspicious` · `Dangerous` · `Unsure` (**المجهول ← `Unsure`، ممنوع `Safe`**)
- ⬜ `Category` — `Scam` · `Misinformation` · `Normal` (والمجهول ← `null`)
- ⬜ `AgentStatus` — `Pending` · `Running` · `Succeeded` · `Failed` · `Skipped` (المجهول ← `Skipped`)
- ⬜ `SourceType` — `ThreatFeed` · `FactCheck` · `KnowledgeBase` · `UserReports` · `ModelAnalysis` (المجهول ← `ModelAnalysis` يعني نص بلا رابط)
- ⬜ `ReportStatus` — `PendingReview` · `Accepted` · `Rejected` (المجهول ← `PendingReview`)
- ⬜ `ReviewDecision` — `Accept` · `Reject`
- ⬜ `TestSetName` — `Open` · `Egy`
- ⬜ `AuditAction` — `role.change` · `report.review` · `alert.create` · `alert.delete` · `quality.publish` · `user.delete_data` · `auth.refresh_reuse` · `service.key_failed`

### 5.2 النماذج (`shared/types/`)

|  | الملف | النوع / الحقول | ملاحظات |
|---|---|---|---|
| ⬜ | `common.ts` | `Paged<T> { items, page, pageSize, total }` · `ErrorBody { code, message, details?, traceId? }` | عام لكل القوائم |
| ⬜ | `auth.ts` | `User { id, email, role, createdAt }` · `AuthResponse { user, accessToken, refreshToken, expiresInSeconds }` · `TokenPair { accessToken, refreshToken, expiresInSeconds }` | مفيش اسم عرض في الردود |
| ⬜ | `scans.ts` | `ScanAccepted { id, status, inputType, createdAt }` · `ScanResult { id, status, inputType, createdAt, verdict, category, confidence, summary, reasons[], sources[], extracted, agents, error }` · `ScanSummary { id, status, inputType, verdict, category, createdAt }` · `Source { type, title, url }` · `Extracted { claims[], links[], phones[], entities[] }` · `Agents { messageAnalyzer, linkChecker, factResearcher, verdictWriter }` · `ScanError { code, message }` | الحقول `null` أثناء `Pending/Processing/Failed/Cancelled`. **مفيش `ocrText` ولا المحتوى الأصلي** |
| ⬜ | `reports.ts` | `ReportCreated { id, status, createdAt }` · `ReportSummary { id, status, createdAt, reviewedAt }` · `AdminReportSummary { id, status, submittedAt }` · `AdminReportDetail { id, status, cleanedText, analysisSnapshot, category, consentGiven, decision, note, submittedAt, reviewedAt }` · `AnalysisSnapshot { verdict, category, confidence, summary, reasons, sources, agents, extracted }` | الإدارة بدون `scanId` |
| ⬜ | `alerts.ts` | `Alert { id, title, description, startsAt, endsAt, createdAt }` (للملخص والتفاصيل) · `CreateAlertRequest { title, description, startsAt?, endsAt? }` |  |
| ⬜ | `admin.ts` | `TrendsReport { from, to, byCategory[{category,count}], unclassifiedCount, topDomains[{domain,count}], byDay[{date,count}] }` · `ModelQualityReport` (حسب الـ Schema، وبيتعامل معاه كـ JSON مرن لحد H-07) · `UserAdminSummary { id, email, role, createdAt, status }` · `RoleChanged { id, role, updatedAt }` · `AuditLogItem { id, actorId, action, targetType, targetId, createdAt }` | `TrendsReport` من التجميعات فقط |

- ⬜ `parseScanResult(raw)` و`parseScanSummary(raw)` بيطبّقوا الـ normalizers على الـ enums ويضمنوا `reasons`/`sources` مصفوفات (حتى لو `null`).
- ⬜ `confidence` رقم من 0 إلى 1: بيتعرض كنسبة والقيمة بتتحصر في `[0,1]`.
- ⬜ `reasons` ≤ 5 و`sources` ≤ 8: العرض ما يفترضش حد ثابت (يعرض الكل بدون كسر الواجهة).
- ⬜ التواريخ ISO UTC: بتتحول لتوقيت المتصفح عند العرض فقط.

---

## 6) طبقة الشبكة (`packages/shared/src/api`)

### 6.1 `client.ts`

- ⬜ `axios.create({ baseURL: VITE_API_BASE_URL ?? '', timeout: 30_000, headers: { Accept: 'application/json' } })`.
- ⬜ `multipart` للصورة: حقل `file` واحد، والاسم **عام** (`image.jpg` / `image.png` / `image.webp`) بدل الاسم الأصلي، و`timeout` أطول (60s).
- ⬜ كل الأخطاء بتتحول لـ `ApiError` في interceptor واحد (`kind`: `http` / `network` / `timeout`).
- ⬜ مفيش logging لأجسام الطلبات والردود.

### 6.2 `auth-interceptor.ts`

- ⬜ `request`: يضيف `Authorization: Bearer <access>` لكل المسارات ما عدا `register` و`login` و`refresh` وقراءة التنبيهات العامة.
- ⬜ `response` عند `401` (مسار مش auth، وما اتعادش): `refresh` **مرة واحدة لكل الطلبات المتوازية** (single-flight عبر Promise مشتركة ينضّفها `.finally`)، وبعدها يعيد الطلب الأصلي مرة واحدة.
- ⬜ فشل الـ `refresh` بـ `401` ← يمسح الجلسة وينادي `onSessionExpired()` (الرجوع للدخول). فشله بسبب الشبكة **لا** يمسح الجلسة.
- ⬜ تخزين الرمزين الجدد بعد كل `refresh` (تدوير).
- ⬜ الـ `refresh` بـ `axios` منفصل بدون interceptors (تفادي الحلقة).
- ⬜ الواجهة `TokenStore { getAccess, getRefresh, setTokens, clear }` ← التنفيذ في كل تطبيق: `token-store.public.ts` (`localStorage`) و`token-store.admin.ts` (`sessionStorage`)، والـ access دايمًا في متغير داخل الذاكرة.

### 6.3 `ApiError` و`error-messages.ts`

- ⬜ الحقول: `statusCode?` · `code` · `message` · `details[]` (`{field, message}`) · `traceId?` · `retryAfterSeconds?` (من `Retry-After`) · `kind`.
- ⬜ لو الرد مش بصيغة العقد: `code` من الـ status (`400 validation_error`، `401 unauthorized`، `403 forbidden`، `404 not_found`، `409 conflict`، `413 file_too_large`، `415 unsupported_media_type`، `422 image_unsupported`، `429 rate_limited`، `5xx internal_error`).
- ⬜ `messageFor(error, context)` ← رسالة عربي حسب `code` والسياق (جدول 12). **مش** من `message` الخام.

### 6.4 الـ Endpoints لكل تطبيق

#### الموقع العام (17)

|  | Method | Route | الصفحة | ملاحظات |
|---|---|---|---|---|
| ⬜ | `POST` | `/api/auth/register` | W-02 | `{ email, password, displayName }` ← `201 AuthResponse` |
| ⬜ | `POST` | `/api/auth/login` | W-03 | `{ email, password }` |
| ⬜ | `POST` | `/api/auth/refresh` | تلقائي | `{ refreshToken }` |
| ⬜ | `POST` | `/api/auth/logout` | W-11 | `{ refreshToken }` ← `204` (من غير `deviceId` على الويب) |
| ⬜ | `GET` | `/api/auth/me` | bootstrap · W-11 | `User` |
| ⬜ | `POST` | `/api/scans` | W-04 | `{ inputType: Text\|Link, content }` ← `202` |
| ⬜ | `POST` | `/api/scans/image` | W-04 | multipart `file` ← `202` |
| ⬜ | `GET` | `/api/scans/{id}` | W-05 | polling |
| ⬜ | `GET` | `/api/scans` | W-06 | `page, pageSize` |
| ⬜ | `DELETE` | `/api/scans/{id}` | W-05 · W-06 | `204` |
| ⬜ | `POST` | `/api/scans/{id}/cancel` | W-05 | `ScanResult` بحالة `Cancelled` |
| ⬜ | `DELETE` | `/api/users/me/data` | W-12 | `{ confirmation: true }` |
| ⬜ | `POST` | `/api/reports` | W-07 | `{ scanId? \| text?, consentGiven: true }` |
| ⬜ | `GET` | `/api/reports/mine` | W-08 | `page, pageSize` |
| ⬜ | `GET` | `/api/alerts` | W-01 · W-09 | عام |
| ⬜ | `GET` | `/api/alerts/{id}` | W-10 | عام |

> `POST /api/devices` **مش بيستخدمه الويب** (الـ Push أندرويد فقط).

#### لوحة الإدارة (12)

|  | Method | Route | الصفحة | الدور |
|---|---|---|---|---|
| ⬜ | `POST` | `/api/auth/login` · `/refresh` · `/logout` · `GET /me` | A-01 · A-02 | الكل |
| ⬜ | `GET` | `/api/admin/reports` | A-03 | Reviewer |
| ⬜ | `GET` | `/api/admin/reports/{id}` | A-04 | Reviewer |
| ⬜ | `PUT` | `/api/admin/reports/{id}/review` | A-04 | Reviewer |
| ⬜ | `GET` | `/api/admin/stats/trends` | A-05 | Reviewer |
| ⬜ | `GET` | `/api/alerts` | A-06 (القائمة النشطة) | Reviewer |
| ⬜ | `POST` | `/api/admin/alerts` | A-06 | Reviewer |
| ⬜ | `DELETE` | `/api/admin/alerts/{id}` | A-06 | Reviewer |
| ⬜ | `GET` | `/api/admin/stats/model-quality` | A-07 | Admin |
| ⬜ | `POST` | `/api/admin/model-quality` | A-07 (P3 اختياري) | Admin |
| ⬜ | `GET` | `/api/admin/users` | A-08 | Admin |
| ⬜ | `PUT` | `/api/admin/users/{id}/role` | A-08 | Admin |
| ⬜ | `GET` | `/api/admin/audit-logs` | A-09 | Admin |

> `/internal/*` و`/health/*`: **مفيش واجهة** (`rasid-pipelines` والـ Compose فقط، وما بتتعملهمش proxy).

---

## 7) الحالة والـ hooks (React Query)

> كل feature فيها `hooks.ts` بيغلّف الـ endpoints. الـ query keys ثابتة عشان الـ invalidation.

### 7.1 مفاتيح الـ queries

|  | المفتاح | البيانات | بيتعمل له invalidate عند |
|---|---|---|---|
| ⬜ | `['me']` | المستخدم الحالي | الدخول/الخروج |
| ⬜ | `['scan', id]` | فحص واحد (polling) | الإلغاء، الحذف |
| ⬜ | `['scans', { page, pageSize }]` | السجل | إنشاء/حذف/إلغاء فحص |
| ⬜ | `['reports', 'mine', { page }]` | بلاغاتي | إنشاء بلاغ |
| ⬜ | `['alerts', { page }]` · `['alert', id]` | التنبيهات | (الإدارة) إنشاء/حذف تنبيه |
| ⬜ | `['admin', 'reports', params]` · `['admin', 'report', id]` | البلاغات الإدارية | القرار (`review`) |
| ⬜ | `['admin', 'trends', { from, to }]` | الاتجاهات | — |
| ⬜ | `['admin', 'quality', testSet]` | تقرير الجودة | نشر تقرير |
| ⬜ | `['admin', 'users', params]` | المستخدمون | تغيير دور |
| ⬜ | `['admin', 'audit', params]` | التدقيق | — |

### 7.2 الـ hooks

- ⬜ **الحساب:** `useRegister()` · `useLogin()` · `useLogout()` · `useMe()`. `AuthContext` بيحتفظ بحالة `unknown | unauthenticated | authenticated(user)` ويعمل `bootstrap()` (`refresh` ← `me`).
- ⬜ **الفحص:** `useCreateTextScan()` · `useCreateImageScan()` · `useScanPolling(id)` (الملحق أ) · `useCancelScan()` · `useDeleteScan()` · `useScans(page)`.
- ⬜ **البلاغات:** `useCreateReport()` · `useMyReports(page)`.
- ⬜ **التنبيهات:** `useAlerts(page)` · `useAlert(id)`.
- ⬜ **الإعدادات:** `useDeleteMyData()` (وبعدها مسح الجلسة والـ cache بالكامل: `queryClient.clear()`).
- ⬜ **الإدارة:** `useAdminReports(params)` · `useAdminReport(id)` · `useReviewReport()` · `useTrends(range)` · `useActiveAlerts()` · `useCreateAlert()` · `useDeleteAlert()` · `useModelQuality(testSet)` · `useUsers(params)` · `useChangeRole()` · `useAuditLogs(params)`.
- ⬜ كل `mutation` بتعطّل زرها أثناء الطلب (`isPending`) لمنع الضغط المزدوج، و`retry: false`.
- ⬜ بعد الخروج أو مسح البيانات أو `onSessionExpired`: `queryClient.clear()` (ما يفضلش أي محتوى فحص في الذاكرة).

---

## 8) صفحات الموقع العام (التنفيذ)

> **المحتوى بالظبط لكل صفحة** (العناصر والحالات والنصوص) في `Rasid-UIUX-Plan.md`. هنا بس: الـ route والملف والـ hooks وملاحظات التنفيذ.

### 8.1 الخريطة

|  | الصفحة | Route | الملف | الـ hooks / API | الحماية |
|---|---|---|---|---|---|
| ⬜ | W-01 الرئيسية | `/` | `home/HomePage.tsx` | `useAlerts(1)` (3 عناصر) | عام |
| ⬜ | W-02 التسجيل | `/register` | `auth/RegisterPage.tsx` | `useRegister` | عام |
| ⬜ | W-03 الدخول | `/login` | `auth/LoginPage.tsx` | `useLogin` | عام |
| ⬜ | W-04 الفحص | `/scan` | `scan/ScanPage.tsx` | `useCreateTextScan` · `useCreateImageScan` | `RequireAuth` |
| ⬜ | W-05 الانتظار والنتيجة | `/scans/:id` | `scan/ScanResultPage.tsx` | `useScanPolling` · `useCancelScan` · `useDeleteScan` | `RequireAuth` |
| ⬜ | W-06 السجل | `/history` | `history/HistoryPage.tsx` | `useScans` · `useDeleteScan` | `RequireAuth` |
| ⬜ | W-07 الإبلاغ | `/report` | `report/ReportPage.tsx` | `useCreateReport` | `RequireAuth` |
| ⬜ | W-08 بلاغاتي | `/my-reports` | `report/MyReportsPage.tsx` | `useMyReports` | `RequireAuth` |
| ⬜ | W-09 التنبيهات | `/alerts` | `alerts/AlertsPage.tsx` | `useAlerts` | **عام** |
| ⬜ | W-10 تفاصيل تنبيه | `/alerts/:id` | `alerts/AlertDetailsPage.tsx` | `useAlert` | **عام** |
| ⬜ | W-11 الإعدادات | `/settings` | `settings/SettingsPage.tsx` | `useMe` · `useLogout` | `RequireAuth` |
| ⬜ | W-12 مسح بياناتي | `/settings/delete` | `settings/DeleteAccountPage.tsx` | `useDeleteMyData` | `RequireAuth` |
| ⬜ | W-13 الصفحات الثابتة | `/how-it-works` · `/privacy` | `static/*` | — | **عام** |
| ⬜ | W-14 الحالات العامة | `*` | `NotFoundPage` + `ErrorBoundary` + `OfflineBanner` | — | — |

### 8.2 قواعد الـ Router والـ Layout

- ⬜ `RequireAuth`: غير مسجّل ← `/login?from=<المسار>`، وبعد الدخول الرجوع للمسار الأصلي. أثناء `bootstrap` (الجلسة `unknown`) ← شاشة تحميل (مفيش وميض لصفحة الدخول).
- ⬜ مسجّل يفتح `/login` أو `/register` ← `/scan`.
- ⬜ `PublicLayout`: شريط علوي (الرئيسية · افحص · السجل · التنبيهات · حسابي ▾ [بلاغاتي، الإعدادات، خروج])، وتذييل (كيف يعمل، الخصوصية). الغير مسجّل بيشوف «ادخل / سجّل» بدل «حسابي».
- ⬜ كل صفحات التطبيق بـ `noindex` عبر `<meta name="robots">` (RD-26)، وعنوان الصفحة (`document.title`) مخصوص لكل صفحة.
- ⬜ تغيير المسار ينقل الـ focus لعنوان الصفحة (`h1`) ويعلن عنه لقارئات الشاشة.

### 8.3 ملاحظات تنفيذ للصفحات الأساسية

#### ⬜ W-02 / W-03 التسجيل والدخول

- ⬜ `react-hook-form` + `zod` (بريد، كلمة سر 8+ فيها حرف ورقم، اسم 2–60)، وأخطاء `details` من الـ Backend بتتربط بالحقل (`setError`).
- ⬜ `409` في التسجيل ← خطأ على حقل البريد. `401` في الدخول ← رسالة موحدة. `429` ← عدّاد من `Retry-After`.
- ⬜ إفصاح المزود الخارجي في التسجيل (نص + رابط `/privacy`)، ومفيش «نسيت كلمة السر».
- ⬜ بعد النجاح: تخزين التوكنات، والانتقال لـ `from` أو `/scan`.

#### ⬜ W-04 الفحص (`/scan`)

- ⬜ تبويبان (`Radix Tabs`): «نص / رابط» و«صورة».
- ⬜ **نص / رابط:** `textarea` واحد + `detectInputType` + `CharCounter` (4000 / 2048). الرابط الأطول من 2048 والنص الأطول من 4000 ← خطأ (مش بيتحول لنوع تاني).
- ⬜ **صورة:** `ImageDropzone` (سحب وإفلات + اختيار ملف + لصق صورة من الحافظة P3). فحص محلي: الحجم ≤ 10 MiB وmagic bytes (JPEG/PNG/WebP). معاينة بـ Object URL.
- ⬜ زر «افحص»: بوابة الإفصاح ← التحقق ← الإرسال ← `navigate('/scans/{id}')`. الزر بيتعطّل أثناء الطلب.
- ⬜ **انقطاع/timeout على `POST`:** «مش متأكدين الفحص اتبعت ولا لأ. شوف السجل قبل ما تعيد» (تفادي فحص مكرر).
- ⬜ ما فيش حفظ لأي محتوى (ولا حتى مسودة) في `localStorage`.

#### ⬜ W-05 الانتظار والنتيجة (`/scans/:id`)

- ⬜ `useScanPolling(id)` بيرجّع `{ scan, phase }` حيث `phase` ∈ `waiting | timedOut | done | gone | offline`.
- ⬜ العرض: `waiting` ← `WaitingView` (جملة واحدة «بنحلل رسالتك...»، من غير خطوات لكل وكيل، وبعد 10 ثواني رسالة طمأنة وزر «إلغاء الفحص» داخل منطقة `aria-live="polite"`) · `timedOut` ← «الفحص أخد وقت» + «حدّث» + «إلغاء» · `done` + `Completed` ← `ResultView` · `Failed` ← `FailedView(error.code)` · `Cancelled` ← `FailedView` صيغة الإلغاء · `gone` (`404`) ← «الفحص ده مش موجود أو اتمسح» · `offline` ← شريط «مفيش إنترنت» والـ polling يكمل.
- ⬜ الإلغاء: `POST .../cancel`، ولو `409` ← إعادة جلب الحالة وعرض الواقع («الفحص خلص بالفعل»).
- ⬜ `ResultView`: `VerdictCard` ← الملخص ← «ليه؟» ← المصادر ← «اللي طلعناه من الرسالة» (قابل للطي، الروابط نص غير قابل للضغط) ← ملاحظة تحليل ناقص (لو وكيل `Failed`/`Skipped`) ← التنبيه الثابت ← الأزرار.
- ⬜ أزرار: «شارك التحذير» (مشبوه/خطير فقط: `navigator.share` لو متاح وإلا نسخ + Toast) · «بلّغ عن الرسالة» (`/report?scanId=`) · «افحص حاجة تانية» (`/scan`) · «احذف الفحص» (`ConfirmDialog`).
- ⬜ روابط المصادر بتتفتح بعد تأكيد في تبويب جديد (`noopener noreferrer`). المصادر بلا `url` نص فقط.
- ⬜ الرابط `/scans/:id` خاص بالمالك (غيره يشوف `404` من الـ Backend).

#### ⬜ W-06 السجل

- ⬜ ترقيم بأزرار (سابق/تالي)، `pageSize` 20 (أقصى 50)، والصفحة في `searchParams`.
- ⬜ العنصر: `VerdictBadge` + `InputTypeIcon` + التصنيف + التاريخ + حالة الفحص لو لسه شغال/فشل. **مفيش معاينة نص** (مش في الـ API، قرار مفتوح).
- ⬜ الحذف بتأكيد، والفحوصات الملغية ما بتظهرش (من الـ API).

#### ⬜ W-07 / W-08 الإبلاغ وبلاغاتي

- ⬜ `scanId` (من `?scanId=` أو اختيار من النتيجة) **أو** نص (10–4000)، مش الاتنين (مخطط `zod` بـ XOR).
- ⬜ `ConsentCheckbox` إلزامي قبل تفعيل الزر، وتحذير «متكتبش بيانات شخصية».
- ⬜ الأخطاء: `409` · `422 pii_scrub_failed` · `400` · `429`. النجاح ← رسالة + رابط `/my-reports`.
- ⬜ بلاغاتي: `ReportStatusChip` + التاريخ، والمقبول المستوعب بيختفي من الـ API.

#### ⬜ W-09 / W-10 التنبيهات

- ⬜ **عامة بدون دخول.** القائمة نشطة فقط (من الـ API)، والتفاصيل بتعامل `404` («التنبيه ده مش متاح»).
- ⬜ «شارك التنبيه» بنص بسيط (العنوان + الوصف).

#### ⬜ W-11 / W-12 الإعدادات ومسح البيانات

- ⬜ الإعدادات: البريد، تكبير النص (محلي: كلاس على `<html>` بدرجات 100% / 125% / 150%)، روابط (بلاغاتي، الخصوصية)، «امسح بياناتي»، تسجيل الخروج.
- ⬜ مسح البيانات: شرح الأثر (هيتمسح / هيفضل)، كلمة تأكيد قبل تفعيل الزر الأحمر، `DELETE /api/users/me/data` بـ `{ confirmation: true }`، عرض `deletedCounts`، ثم مسح الجلسة والـ cache والرجوع للدخول.
- ⬜ الخروج: `POST /api/auth/logout` بـ `refreshToken` (من غير `deviceId` على الويب)، والجلسة المحلية بتتمسح حتى لو الطلب فشل.

#### ⬜ W-01 / W-13 / W-14

- ⬜ الرئيسية: Hero + «إزاي بيشتغل» + أمثلة الأحكام + ملخص الخصوصية + آخر تنبيهات (يختفي القسم لو فشلت بدون كسر الصفحة).
- ⬜ `/how-it-works` و`/privacy`: نصوص ثابتة من `strings.ar.ts` (بعد X-05).
- ⬜ `404` و`ErrorBoundary` (مع `traceId` مختصر لو متاح) و`OfflineBanner`.

---

## 9) صفحات لوحة الإدارة (التنفيذ)

### 9.1 الخريطة

|  | الصفحة | Route | الملف | الـ hooks / API | الدور |
|---|---|---|---|---|---|
| ⬜ | A-01 الدخول | `/login` | `auth/AdminLoginPage.tsx` | `useLogin` | عام |
| ⬜ | A-02 الإطار | — | `layouts/AdminLayout.tsx` + `RoleGuard` | `useMe` | الكل |
| ⬜ | A-03 قائمة البلاغات | `/reports` | `reports/ReportsListPage.tsx` | `useAdminReports` | Reviewer |
| ⬜ | A-04 تفاصيل البلاغ | `/reports/:id` | `reports/ReportDetailPage.tsx` | `useAdminReport` · `useReviewReport` | Reviewer |
| ⬜ | A-05 الاتجاهات | `/trends` | `trends/TrendsPage.tsx` | `useTrends` | Reviewer |
| ⬜ | A-06 التنبيهات | `/alerts` | `alerts/AdminAlertsPage.tsx` | `useActiveAlerts` · `useCreateAlert` · `useDeleteAlert` | Reviewer |
| ⬜ | A-07 الجودة | `/quality` | `quality/QualityPage.tsx` | `useModelQuality` | Admin |
| ⬜ | A-08 المستخدمون | `/users` | `users/UsersPage.tsx` | `useUsers` · `useChangeRole` | Admin |
| ⬜ | A-09 التدقيق | `/audit` | `audit/AuditPage.tsx` | `useAuditLogs` | Admin |
| ⬜ | A-10 الأخطاء | `/403` · `*` | `errors/*` | — | — |

> **المسار البديل (لو admin على `/admin` في نفس الـ host):** `VITE_BASE=/admin/` و`createBrowserRouter(..., { basename: '/admin' })`.

### 9.2 قواعد الإطار والصلاحيات

- ⬜ بعد الدخول: `role = Reviewer` ← `/reports`، `role = Admin` ← `/quality`، `role = User` ← صفحة «الحساب ده مش إداري» (وتسجيل خروج).
- ⬜ `Sidebar` بيتبني من `role`: **Reviewer:** البلاغات · الاتجاهات · التنبيهات. **Admin:** جودة النموذج · المستخدمون · التدقيق. (مفيش وراثة، X-10.)
- ⬜ `RoleGuard` بيمنع الدخول بالرابط المباشر ← `/403`. الـ Backend هو الحَكَم (يرجّع `403` برضه).
- ⬜ الشريط العلوي: البريد + الدور + «خروج». التوكنات في `sessionStorage` (RD-09).
- ⬜ كل الجداول: الفلاتر والترقيم في `searchParams` (RD-21)، `pageSize` ≤ 50، وحالات (تحميل / فاضي / خطأ).
- ⬜ أي عملية حساسة (قرار بلاغ، حذف تنبيه، تغيير دور) بـ `ConfirmDialog` يوضح الأثر.

### 9.3 ملاحظات تنفيذ

#### ⬜ A-03 قائمة البلاغات

- ⬜ فلتر الحالة (`PendingReview` الافتراضي · `Accepted` · `Rejected`) ← `status` في الـ URL.
- ⬜ الجدول: رقم مختصر (`id` أول 8 حروف بـ `dir="ltr"`) · `ReportStatusChip` · `submittedAt` · زر «مراجعة». الأقدم أولًا في `PendingReview`.
- ⬜ فاضي: «مفيش بلاغات منتظرة». `Accepted` بيفضل ظاهر لحد ما يتستوعب (يتراجع مع الـ UX).

#### ⬜ A-04 تفاصيل البلاغ والمراجعة

- ⬜ الرأس: `id` · `ReportStatusChip` · `submittedAt` · `reviewedAt`. `cleanedText` قراءة فقط مع تمييز العلامات البديلة (`[PHONE]` `[LINK]` ...).
- ⬜ `ReportSnapshotView`: `verdict` · `category` · `confidence` · `summary` · `reasons` · `sources` · `agents` · `claims` · الروابط **كنطاقات**. لو `analysisSnapshot = null` ← «مفيش لقطة تحليل» (بلاغ نصي مباشر أو بعد القرار).
- ⬜ نموذج القرار (`react-hook-form` + `zod`): `decision` (Accept/Reject) · `category` (بتتعبى من اللقطة، **إلزامية** في `Accept` لو مفيش فئة في اللقطة) · `note` ≤ 500 مع تحذير «متكتبش بيانات شخصية».
- ⬜ `ConfirmDialog`: Accept ← «هيتحط في قاعدة التعلّم بدون ربط بالمستخدم» · Reject ← «هيتمسح النص».
- ⬜ بعد النجاح: عرض `decision` و`note` وإخفاء النموذج، وتحديث `['admin','report',id]` و`['admin','reports']`.
- ⬜ `409` ← «البلاغ اتراجع قبل كده، حدّث الصفحة» + إعادة جلب. `400` ← تنبيه الفئة. `404` ← «مش موجود».
- ⬜ **ما بيظهرش:** `scanId` ونتيجة الفحص الحية و`ocrText`.

#### ⬜ A-05 الاتجاهات

- ⬜ `DateRangeField` (تاريخان UTC شاملان، افتراضي آخر 30 يوم، أقصى 366 يوم، اختصارات 7/30/90) ← `from`/`to` في الـ URL.
- ⬜ بطاقات: إجمالي الفحوصات المكتملة (= مجموع `byDay`) · غير المصنف (`unclassifiedCount`).
- ⬜ `byCategory`: رسم أعمدة للفئات الثلاث. **غير المصنف** منفصل مع توضيح «مش فئة محتوى، الأدلة ماكفتش للتصنيف».
- ⬜ `byDay`: رسم زمني. `topDomains`: جدول أعلى 10 + ملاحظة «النطاقات القليلة متخفية حفاظًا على الخصوصية» (من غير رقم ثابت).
- ⬜ الحالات: أصفار/فاضي · تحميل · خطأ · `400` (فترة غير صالحة). **ما بيظهرش** أي نص أو هوية مستخدم.

#### ⬜ A-06 إدارة التنبيهات

- ⬜ النموذج: `title` (3–120) · `description` (1–2000) · `startsAt` اختياري · `endsAt` اختياري (≥ `startsAt`). مدخلات `datetime-local` بتتحول لـ ISO UTC (`new Date(v).toISOString()`).
- ⬜ معاينة: شكل التنبيه في التطبيق ونص الـ Push (العنوان بس) + تأكيد «هيوصل إشعار لأجهزة أندرويد».
- ⬜ قائمة النشطة (من `GET /api/alerts`) مع «حذف» بتأكيد. **سؤال مفتوح:** التنبيه المجدول لوقت مستقبلي مش بيظهر لحد ما يبدأ (يحتاج endpoint قائمة إدارية).

#### ⬜ A-07 جودة النموذج

- ⬜ تبويبات «Egy» (الافتراضي) و«Open» ← `testSet` في الـ URL. ولو `egy` لسه مش موجودة بيعرض `open` مع شارة واضحة بـ `testSetName`.
- ⬜ الرأس: `modelVersion` · `datasetVersion` · `testSetVersion` · `testSetName` · `evaluatedAt` · `components`. المقاييس (`category` و`verdict` و`unsure` و`calibration`) بتتعرض بـ `JsonViewer` وجداول عامة لحد اعتماد H-07 (شكل الـ Schema).
- ⬜ `404 model_quality_unavailable` ← «مفيش تقرير جودة منشور لسه». اختياري (P3): رفع JSON ← `POST /api/admin/model-quality`.

#### ⬜ A-08 المستخدمون

- ⬜ فلتر الدور (في الـ URL). الجدول: `email` (`dir="ltr"`) · الدور (شارة) · `status` · `createdAt` · «غيّر الدور».
- ⬜ الحوار: اختيار الدور مع توضيح الأثر. صف المستخدم الحالي بيعطّل الزر (لكن الـ Backend هو الحَكَم: `409`).
- ⬜ `409` ← «ما ينفعش تغيّر دورك» أو «ده آخر Admin». النجاح ← تحديث القائمة.

#### ⬜ A-09 سجل التدقيق

- ⬜ فلاتر: الإجراء (الثمانية بأسماء مفهومة بالعربي) + من/إلى. الجدول: `createdAt` · الإجراء · `actorId` (مختصر) · `targetType` · `targetId`.
- ⬜ **ما بيظهرش** أي محتوى أو مفاتيح.

---

## 10) قواعد العمل (Business Rules)

### 10.1 كشف نوع الإدخال (`input-detector.ts`)

- ⬜ المحتوى (بعد `trim`) **رابط واحد** لو: البروتوكول `http:` أو `https:`، وله hostname، ومفيش مسافات، ومفيش userinfo ← `Link`. غير كده ← `Text`.
- ⬜ رابط أطول من 2048 ← خطأ «الرابط أطول من الحد» (مش بيتحول لنص). نص أطول من 4000 ← خطأ. الحساب بـ **Unicode code points** (`[...s].length`) مش `s.length`.
- ⬜ الصورة ← `Image` (مسار منفصل `POST /api/scans/image`).
- ⬜ رسالة فيها نص ورابط معًا ← `Text` (الـ AI بيستخرج الروابط).

### 10.2 الصور والملفات (`file-checks.ts`)

- ⬜ الحد **10 MiB**، JPEG/PNG/WebP بالـ magic bytes (مش الامتداد ولا `file.type`):
  - JPEG: `FF D8 FF` · PNG: `89 50 4E 47 0D 0A 1A 0A` · WebP: `RIFF` في 0..3 و`WEBP` في 8..11.
- ⬜ الأبعاد (4096 / 16 مليون بكسل) والـ animated بيتفحصوا عند الـ Backend (`422`)، وما بنفحصهمش على العميل.
- ⬜ الإرسال بعد «افحص» فقط، وبعد الإرسال أو الإلغاء بيتعمل `revokeObjectURL` وبيتشال الملف من الـ state.
- ⬜ **ما بيتخزنش** أي ملف أو معاينة في `localStorage`/`sessionStorage`/`IndexedDB`.
- ⬜ اسم الملف المرسل عام (`image.jpg|png|webp`).

### 10.3 بوابة الإفصاح (`DisclosureGate`)

- ⬜ نص الإفصاح (X-05): التحليل بمزود ذكاء اصطناعي خارجي، وسجل الفحوصات بيحتفظ بالنص لحد الحذف.
- ⬜ عند **التسجيل** (نص + رابط `/privacy`) و**قبل أول فحص** (نافذة لازم يوافق عليها).
- ⬜ القبول في `localStorage` بمفتاح `rasid.disclosure.version`، ولو النسخة الحالية أكبر ← تظهر تاني.
- ⬜ قبل الموافقة: **مفيش أي إرسال** لنص أو رابط أو صورة.

### 10.4 الـ polling (`useScanPolling`)

- ⬜ نص/رابط: كل 2 ثانية لحد 30 ثانية. صورة: كل 3 ثواني لحد 90 ثانية. بيتحدد من `inputType` في أول رد.
- ⬜ بيوقف عند `Completed`/`Failed`/`Cancelled`، وعند `404` ← `gone`.
- ⬜ شبكة/`timeout`/`5xx`/`429` ← `offline` ويكمل (React Query بيعيد الجلب). أي خطأ تاني ← يتطلّع.
- ⬜ عند الحد ← `timedOut`، **من غير إعادة تشغيل للفحص**. «حدّث» = `refetch()` واحد.
- ⬜ التبويب مش ظاهر ← الـ polling يتوقف، والرجوع ← جلب فوري.
- ⬜ فتح فحص قديم لسه شغال (من السجل) ← العدّاد بيبدأ من لحظة فتح الصفحة (حد جديد 30/90).

### 10.5 شارك التحذير (`warning-text.ts`)

- ⬜ بيظهر مع `Suspicious` و`Dangerous` فقط.
- ⬜ النص: «⚠️ تحذير من راصد» + «الحكم: {آمن/مشبوه/خطير}» + `summary` + «افحص أي رسالة مشبوهة قبل ما تصدقها.»
- ⬜ **ممنوع** يتضمن نص الرسالة الأصلية أو الأرقام أو الروابط المستخرجة أو بيانات شخصية.
- ⬜ `navigator.share` لو متاح، وإلا نسخ للحافظة (`navigator.clipboard.writeText`) + Toast، وفي حالة الفشل نص قابل للتحديد يدويًا.
- ⬜ مفيش رابط تحميل التطبيق (سؤال مفتوح).

### 10.6 الجلسة والتخزين

- ⬜ `accessToken` (15 دقيقة) **في الذاكرة فقط**، و`refreshToken` (30 يوم): `localStorage` في الموقع العام، `sessionStorage` في الإدارة.
- ⬜ مسح كامل (الجلسة + `queryClient.clear()`) عند: الخروج، فشل الـ refresh بـ `401`، مسح البيانات (W-12).
- ⬜ **ما فيش** بيانات فحص ولا مسودات ولا معاينات في أي storage. المفاتيح المسموحة: `rasid.public.refresh` · `rasid.disclosure.version` · `rasid.ui.fontScale`.
- ⬜ مزامنة التبويبات (P3): حدث `storage` لتسجيل الخروج في كل التبويبات.

### 10.7 النص والـ RTL

- ⬜ تكبير النص (100% / 125% / 150%) بكلاس على `<html>` (`font-size`) ومقاسات `rem`، بدون تكسير الواجهة (نص يلف، مفيش قص).
- ⬜ القيم الـ LTR (روابط، إيميلات، نطاقات، معرفات) بـ `dir="ltr"` أو `<bdi>` مع `text-align: start` عشان ما تنقلبش في الجمل العربية.
- ⬜ الأيقونات اللي لها اتجاه (أسهم، رجوع) بتتعكس في RTL.

---

## 11) قواعد التحقق (Validation) على العميل

> لتحسين التجربة فقط. الـ Backend هو المرجع، وأخطاؤه بترجع `validation_error` مع `details` وبتتربط بالحقول عبر `setError`. المخططات في `shared/lib/schemas.ts`.

|  | الحقل / النموذج | القاعدة |
|---|---|---|
| ⬜ | `email` | مطلوب، صيغة صحيحة، حتى 256 |
| ⬜ | `password` | 8 أحرف على الأقل، فيها حرف (`\p{L}`) ورقم (`\p{N}`)، حتى 64 (تتأكد مطابقتها للـ Backend في `BE-T-011`) |
| ⬜ | `displayName` | مطلوب، من 2 إلى 60 |
| ⬜ | نص الفحص | مطلوب، حتى 4000 (code points) |
| ⬜ | رابط الفحص | مطلوب، حتى 2048، `http/https`، بدون userinfo، بدون مسافات داخلية |
| ⬜ | الصورة | حتى 10 MiB، JPEG/PNG/WebP بالـ magic bytes |
| ⬜ | البلاغ | `scanId` **أو** `text` (XOR)، و`consentGiven = true` |
| ⬜ | نص البلاغ | من 10 إلى 4000 بعد التنظيف |
| ⬜ | قرار المراجعة | `decision` ∈ {Accept, Reject}، والفئة إلزامية في Accept لو مفيش فئة في اللقطة، والملاحظة ≤ 500 |
| ⬜ | التنبيه | `title` 3–120، `description` 1–2000، `endsAt ≥ startsAt` (اختياريين) |
| ⬜ | تغيير الدور | `role` ∈ {User, Reviewer, Admin} |
| ⬜ | الاتجاهات | `from ≤ to`، أقصى 366 يوم، تواريخ UTC |
| ⬜ | مسح البيانات / حذف | كتابة كلمة التأكيد قبل تفعيل الزر |
| ⬜ | الترقيم | `page ≥ 1`، `pageSize` من 1 إلى 50 |

---

## 12) الأخطاء والحالات العامة

### 12.1 رسائل الأخطاء حسب `code` والسياق (مسودات الـ UX)

|  | الحالة | المعروض | السياق |
|---|---|---|---|
| ⬜ | `validation_error` 400 | رسالة كل حقل من `details` تحت الحقل | أي نموذج |
| ⬜ | `unauthorized` 401 | «البريد أو كلمة السر غلط» | الدخول فقط |
| ⬜ | `unauthorized` 401 | «الجلسة انتهت، ادخل تاني» | غير كده (بعد فشل الـ refresh) |
| ⬜ | `forbidden` 403 | «مالكش صلاحية الصفحة دي» | الإدارة |
| ⬜ | `not_found` 404 | «ده مش موجود أو اتمسح» | الفحص / التنبيه / البلاغ |
| ⬜ | `conflict` 409 | «البريد ده مستخدم» | التسجيل |
| ⬜ | `conflict` 409 | «الفحص خلص بالفعل» (وإعادة جلب الحالة) | الإلغاء |
| ⬜ | `conflict` 409 | «بلّغت عن الفحص ده قبل كده / الفحص لسه ما خلصش» | الإبلاغ |
| ⬜ | `conflict` 409 | «البلاغ اتراجع قبل كده» / «ده آخر Admin» / «ما ينفعش تغيّر دورك» | الإدارة |
| ⬜ | `file_too_large` 413 | «الصورة أكبر من 10 ميجا» | رفع الصورة |
| ⬜ | `unsupported_media_type` 415 | «النوع ده مش مدعوم. استخدم JPEG أو PNG أو WebP» | رفع الصورة |
| ⬜ | `image_unsupported` 422 | «الصورة مش واضحة أو مش مدعومة» | رفع الصورة |
| ⬜ | `pii_scrub_failed` 422 | «مقدرناش نحمي البيانات الحساسة، فما اتبعتش» | الإبلاغ |
| ⬜ | `rate_limited` 429 | «كتر عليك الطلبات، جرّب بعد شوية» + عدّاد `Retry-After` | كل الصفحات |
| ⬜ | `model_quality_unavailable` 404 | «مفيش تقرير جودة منشور لسه» | A-07 |
| ⬜ | `internal_error` 5xx | «حصلت مشكلة عندنا. جرّب تاني.» + `traceId` مختصر | كل الصفحات |
| ⬜ | شبكة / timeout | «مفيش إنترنت» + إعادة محاولة | كل الصفحات |

### 12.2 أخطاء الفحص داخل النتيجة (`ScanResult.error` مع `status = Failed`)

|  | `error.code` | المعروض |
|---|---|---|
| ⬜ | `ai_timeout` | الفحص أخد وقت أطول من المعتاد. جرّب تاني. |
| ⬜ | `ai_unavailable` | الخدمة مش متاحة دلوقتي. جرّب كمان شوية. |
| ⬜ | `pii_scrub_failed` | مقدرناش نحمي البيانات الحساسة في الرسالة، فما اتفحصتش. |
| ⬜ | `image_unsupported` | الصورة مش واضحة أو مش مدعومة. |
| ⬜ | `internal_error` / كود مجهول | حصلت مشكلة عندنا. جرّب تاني. |

- ⬜ «افحص تاني» بعد الفشل = **فحص جديد** بقرار المستخدم (مش إعادة تلقائية).

### 12.3 الحالات العامة

- ⬜ `OfflineBanner` من `navigator.onLine` وأحداث `online`/`offline` (ومتكامل مع `onlineManager` بتاع React Query)، وبيختفي لوحده.
- ⬜ حالات (تحميل / فاضي / خطأ) من `StateViews` بشكل موحد.
- ⬜ `ErrorBoundary` على مستوى الـ Router بيعرض رسالة بسيطة + «حدّث الصفحة»، ومن غير تفاصيل داخلية.
- ⬜ كل زر إرسال بيتعطّل أثناء الطلب.

---

## 13) الأمان والخصوصية

|  | المجال | الإجراء |
|---|---|---|
| ⬜ | التوكنات | access في الذاكرة، وrefresh في `localStorage` (عام) / `sessionStorage` (إدارة). ما بتتسجلش ولا بتظهر. بديل httpOnly cookie محتاج `CHG` |
| ⬜ | XSS | **نص عادي فقط** لمخرجات الـ AI (RD-10)، `react/no-danger` = error، بدون Markdown/HTML، وCSP صارمة |
| ⬜ | الروابط | `extracted.links` نص غير قابل للضغط. روابط المصادر `target="_blank" rel="noopener noreferrer"` بعد تأكيد |
| ⬜ | CSP (مسودة تتجرب) | `default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' blob: data:; font-src 'self'; connect-src 'self'; frame-ancestors 'none'; base-uri 'self'; form-action 'self'` (تتراجع مع Radix وRecharts) |
| ⬜ | Headers | HSTS، `X-Content-Type-Options: nosniff`، `Referrer-Policy: no-referrer`، `Permissions-Policy` (كاميرا/ميكروفون/موقع مقفولين)، من الـ Caddy |
| ⬜ | CSRF | مش مطلوب (بنستخدم `Authorization: Bearer` مش cookies) |
| ⬜ | المحتوى | نص الرسالة والصورة في الذاكرة فقط، مفيش storage ولا logs ولا analytics للمحتوى |
| ⬜ | طرف ثالث | مفيش CDN ولا خطوط ولا analytics خارجي (RD-27) |
| ⬜ | الإدارة | host منفصل (موصى به)، التوكنات في `sessionStorage`، وتقييد وصول إضافي (IP / basic auth) اختياري على الـ Caddy |
| ⬜ | `/internal/*` | **ما بيتعملش له proxy** نهائيًا |
| ⬜ | الاعتماديات | `pnpm audit` في الـ CI، وتثبيت الإصدارات (`pnpm-lock.yaml`) |
| ⬜ | الإنتاج | بدون source maps عامة (أو ترفع لمكان خاص)، و`console.*` للمحتوى ممنوع (RD-28) |
| ⬜ | الأسرار | مفيش أسرار في الواجهة. `.env.*` فيها `VITE_API_BASE_URL` و`VITE_BASE` فقط |

---

## 14) الإعدادات والبيئات

### 14.1 متغيرات البيئة

```bash
# react-public/.env.development  (وكذلك react-admin)
VITE_API_BASE_URL=          # فاضي = same-origin (proxy في dev، وCaddy في الإنتاج)
VITE_BASE=/                 # المسار البديل للإدارة: /admin/
```

- ⬜ مفيش أسرار في أي ملف `.env`.
- ⬜ `VITE_API_BASE_URL` غير الفاضي بيستخدم بس لو الـ API على origin تاني (حالة استثنائية، بتحتاج `RASID_CORS_ORIGINS` في الـ Backend).

### 14.2 التشغيل محليًا

```bash
# الباك إند + الـ AI stub (من جذر المشروع)
docker compose --profile core up -d
# الويب
cd web
pnpm install
pnpm --filter react-public dev        # http://localhost:5173
pnpm --filter react-admin dev         # http://localhost:5174
```

- ⬜ الـ proxy في `vite.config.ts` بيوجّه `/api` لـ `http://localhost:8080`.
- ⬜ بدون Backend: `MSW` بيشغّل handlers من أمثلة الـ Spec (الملحق أ) للتطوير والاختبار.
- ⬜ حسابات تجريبية (User/Reviewer/Admin) من الـ Seed في بيئة `Development` (قسم 15.2 في مرجع الـ Backend).

---

## 15) الاختبارات ومعايير القبول

### 15.1 الموقع العام

|  | الوحدة | السيناريو | النتيجة المتوقعة |
|---|---|---|---|
| ⬜ | الحساب | تسجيل ببريد مكرر | `409` ← خطأ على حقل البريد |
| ⬜ | الحساب | دخول ببيانات غلط | «البريد أو كلمة السر غلط» (موحدة) |
| ⬜ | الجلسة | 3 طلبات متوازية بـ `401` | `refresh` واحد فقط، وكل الطلبات بتتعاد مرة واحدة |
| ⬜ | الجلسة | `refresh` فشل بـ `401` / بالشبكة | مسح الجلسة والرجوع للدخول / الجلسة محفوظة |
| ⬜ | الحراسة | فتح `/history` من غير دخول | `/login?from=/history` ثم الرجوع بعد الدخول |
| ⬜ | الكشف | رابط واحد / نص فيه رابط / رابط > 2048 / نص > 4000 | `Link` / `Text` / خطأ / خطأ |
| ⬜ | الصور | 10 MiB + 1 بايت / PDF اسمه `.jpg` | خطأ قبل الإرسال |
| ⬜ | الإفصاح | قبل الموافقة | **مفيش** `POST` للفحص |
| ⬜ | الـ polling | نص / صورة | كل 2s لحد 30 / كل 3s لحد 90 |
| ⬜ | الـ polling | `404` / شبكة / وصول للحد | `gone` / `offline` ويكمل / `timedOut` بدون إعادة الفحص |
| ⬜ | الـ polling | التبويب مخفي ثم ظاهر | يوقف ثم يجلب فورًا |
| ⬜ | النتيجة | الأربع أحكام | لون + أيقونة + كلمة، و`Unsure` نتيجة كاملة |
| ⬜ | النتيجة | `verdict` قيمة مجهولة | يتعرض `Unsure` (مش `Safe`) |
| ⬜ | النتيجة | مصدر بدون `url` / `extracted.links` | نص غير قابل للضغط |
| ⬜ | النتيجة | نص AI فيه `<script>` أو HTML | يتعرض كنص حرفي (بدون تنفيذ) |
| ⬜ | النتيجة | «شارك التحذير» | مع مشبوه/خطير فقط، والنص بدون بيانات شخصية |
| ⬜ | الفشل | كل `error.code` | الرسالة المناسبة + «افحص تاني» (فحص جديد) |
| ⬜ | الإلغاء | `200` / `409` | «اتلغى» / إعادة جلب وعرض الواقع |
| ⬜ | الإرسال | ضغطتين سريعتين / انقطاع على `POST` | طلب واحد / رسالة «شوف السجل» |
| ⬜ | السجل | ترقيم + حذف بتأكيد | يشتغل، والملغي ما بيظهرش |
| ⬜ | الإبلاغ | بدون موافقة / `409` / `422` | الزر معطّل / الرسالة الخاصة |
| ⬜ | التنبيهات | القائمة والتفاصيل من غير دخول | تشتغل (عامة) |
| ⬜ | حذف البيانات | كلمة التأكيد ثم الحذف | `deletedCounts`، مسح الجلسة والـ cache، الرجوع للدخول |
| ⬜ | الوصول | لوحة المفاتيح فقط + قارئ شاشة | كل الأفعال الأساسية ممكنة، و`aria-live` لحالة الفحص |
| ⬜ | RTL | روابط وإيميلات داخل جمل عربية | بتتعرض سليمة (`dir="ltr"`) |
| ⬜ | الخصوصية | فحص الـ storage والـ logs | مفيش محتوى ولا مسودات ولا توكنات في الـ logs |
| ⬜ | تكبير النص | 150% على كل الصفحات | بدون overflow أو قص |

### 15.2 لوحة الإدارة

|  | الوحدة | السيناريو | النتيجة المتوقعة |
|---|---|---|---|
| ⬜ | الصلاحيات | `User` يدخل لوحة الإدارة | صفحة «الحساب ده مش إداري» |
| ⬜ | الصلاحيات | Reviewer يفتح `/users` أو `/quality` | `/403` |
| ⬜ | الصلاحيات | Admin يفتح `/reports` | `/403` (مفيش وراثة) |
| ⬜ | البلاغات | الفلتر والترقيم | محفوظين في الـ URL |
| ⬜ | المراجعة | `Accept` بدون فئة (من غير لقطة) | خطأ تحقق |
| ⬜ | المراجعة | `Accept` مع فئة ← تأكيد ← نجاح | القرار والملاحظة ظاهرين، واللقطة اختفت |
| ⬜ | المراجعة | `409` | «البلاغ اتراجع قبل كده» + إعادة جلب |
| ⬜ | المراجعة | `scanId` في الواجهة | **مش موجود** في أي مكان |
| ⬜ | الاتجاهات | فترة > 366 يوم / `from > to` | خطأ تحقق قبل الإرسال |
| ⬜ | الاتجاهات | بيانات اختبار | `Σ byCategory + unclassified = Σ byDay`، وغير المصنف منفصل |
| ⬜ | التنبيهات | إنشاء ثم حذف بتأكيد | يظهر ثم يختفي من القائمة |
| ⬜ | الجودة | `404 model_quality_unavailable` | رسالة «مفيش تقرير» |
| ⬜ | الجودة | `egy` غير موجود و`open` موجود | يعرض `open` مع شارة `testSetName` |
| ⬜ | المستخدمون | تغيير دور نفسك / آخر Admin | `409` برسالة واضحة |
| ⬜ | التدقيق | فلتر الإجراء والتاريخ | الجدول يتفلتر، بدون محتوى |
| ⬜ | الجلسة | قفل التبويب | الجلسة تنتهي (`sessionStorage`) |

### 15.3 الاختبارات الآلية وبوابات الـ CI

- ⬜ **Unit** (`Vitest`): الكشف، الـ magic bytes، المخططات، خريطة الرسائل، `useScanPolling` (بـ fake timers)، الـ interceptor (single-flight)، الـ normalizers.
- ⬜ **Component** (`Testing Library`): `VerdictCard` و`ResultView` (الأربع أحكام + Failed/Cancelled + المصادر والروابط + نص AI خبيث)، `ConfirmDialog`، `DisclosureGate`.
- ⬜ **Integration** (`MSW`): الصفحات الأساسية في التطبيقين على ردود الـ Spec.
- ⬜ **E2E** (`Playwright`): `public-scan` · `public-report` · `admin-review` ضد الـ Backend المحلي والـ AI stub.
- ⬜ **CI:** `pnpm lint` + `pnpm typecheck` + `pnpm test` + `pnpm build` للتطبيقين + `pnpm audit` + فحص أسرار.

---

## 16) البناء والنشر (Docker + Caddy)

### 16.1 ما بيسلّمه فريق الويب لـ Backend 2

- ⬜ `web/Dockerfile` (بناء التطبيقين ثم صورة Caddy) و`web/Caddyfile`.
- ⬜ تنسيق مع Backend 2: خدمة `rasid-web` في profile `edge` (مسودة قسم 4.2 في الـ Spec)، وشبكة `net-edge` بين Caddy و`rasid-api` (إضافة لشبكات BD-86)، وأن منفذ `8080` بتاع الـ API **ما يتنشرش** على الـ host لما Caddy يشتغل.
- ⬜ المتغيرات: `RASID_PUBLIC_HOST` و`RASID_ADMIN_HOST` (تتحدد بعد X-06).

```dockerfile
# web/Dockerfile (مسودة)
FROM node:22-alpine AS build            # إصدار Node يتأكد وقت الإنشاء
WORKDIR /app
RUN corepack enable
COPY . .
RUN pnpm install --frozen-lockfile
RUN pnpm --filter react-public build && pnpm --filter react-admin build

FROM caddy:2-alpine
COPY Caddyfile /etc/caddy/Caddyfile
COPY --from=build /app/react-public/dist /srv/public
COPY --from=build /app/react-admin/dist  /srv/admin
```

### 16.2 خطوات البناء والنشر

1. ⬜ `pnpm build` للتطبيقين (الإدارة بـ `VITE_BASE=/admin/` لو المسار البديل).
2. ⬜ بناء الصورة `rasid-web` وتشغيل profile `edge`.
3. ⬜ التأكد إن `/api/*` بيوصل لـ `rasid-api` وإن `/internal/*` و`/swagger/internal` **مش** متاحين من بره.
4. ⬜ تشغيل Smoke Tests (16.3).

### 16.3 قائمة الفحص بعد النشر (Smoke Tests)

|  | الفحص | كيف | المتوقع |
|---|---|---|---|
| ⬜ | الصفحة الرئيسية | فتح الدومين العام | تظهر بدون أخطاء Console |
| ⬜ | Deep link | فتح `/history` مباشرة ثم Refresh | بدون `404` (تحويل للدخول لو غير مسجّل) |
| ⬜ | التسجيل والدخول | تسجيل ثم دخول | توكنات صالحة وتحويل لـ `/scan` |
| ⬜ | فحص نص / رابط / صورة | من المتصفح | نتيجة أو `Failed` برمز واضح خلال الحد |
| ⬜ | الإلغاء والحذف | `cancel` ثم `DELETE` | المحتوى اتمسح |
| ⬜ | بلاغ ومراجعة | بلاغ من الموقع ← `Accept` من الإدارة | `IngestionState = Pending` |
| ⬜ | الاتجاهات | A-05 | الأرقام متطابقة (مصالحة) |
| ⬜ | الإدارة | دخول Reviewer وAdmin | القوائم والصلاحيات حسب الدور |
| ⬜ | الـ Headers | فحص الاستجابة | CSP وHSTS و`nosniff` موجودين |
| ⬜ | المسارات المحظورة | `GET /internal/reports/accepted` من بره | مش متاح |
| ⬜ | الـ storage والـ logs | DevTools | مفيش محتوى ولا توكنات في `localStorage` غير الـ refresh المسموح |

### 16.4 المراقبة

- ⬜ سجلات Caddy (الوصول والأخطاء) بدون أجسام ولا توكنات.
- ⬜ مراقبة أخطاء الواجهة (اختياري P3) بدون محتوى فحص ولا بيانات شخصية.

---

## 17) الربط مع الفرق والقرارات المعلّقة

### 17.1 الربط

|  | الفريق | الويب بيستلم | الويب بيسلّم / محتاج |
|---|---|---|---|
| ⬜ | Backend | OpenAPI (`/swagger/v1`) + AI stub (`BE-T-004`) + أمثلة الردود (الملحق أ) | `/api/*` عبر Caddy، وشبكة `net-edge`، ونطاقات (X-06) |
| ⬜ | DS | ملفات `stub-responses` وصياغة `summary`/`reasons` | ملاحظات على الطول وشكل `confidence` |
| ⬜ | UX/UI | Figma + Tokens + الأيقونات + النصوص المعتمدة + الخط | ملاحظات التنفيذ والصفحات الفعلية قبل قفل التصميم (قسم 12.3 في خطة الـ UX) |
| ⬜ | Flutter | نفس الـ tokens والنصوص | لا اعتماد مباشر |

### 17.2 قرارات معلّقة تخص الويب

|  | القرار | بيعطّل / بيأثر على |
|---|---|---|
| ⬜ | **X-05** نصوص الإفصاح والخصوصية والموافقة | W-02 · W-04 · W-07 · W-13 |
| ⬜ | **X-06** دومين وTLS، و**host منفصل للإدارة** (`admin.<domain>`) | النشر وRD-12 |
| ⬜ | **X-10** فصل Reviewer عن Admin | تنقل الإدارة واختبارات الصلاحية |
| ⬜ | **X-09** موعد التسليم | كل التقديرات |
| ⬜ | **H-07** شكل تقرير الجودة | A-07 (عرض المقاييس) |
| ⬜ | التوكنات في httpOnly cookie بدل `localStorage` (`CHG` في الـ Backend) | RD-09 وأمان الجلسة |
| ⬜ | endpoint قائمة تنبيهات إدارية (التنبيه المجدول مش بيظهر) | A-06 |
| ⬜ | السجل بدون معاينة نص (يحتاج `CHG` في الـ API) | W-06 |
| ⬜ | عرض البلاغ `Accepted` في قائمة المراجع لحد ما يتستوعب | A-03 |
| ⬜ | رابط تحميل تطبيق أندرويد (لقسم الرئيسية و«شارك التحذير») | W-01 · W-05 |
| ⬜ | صيغة الأرقام، والخط العربي النهائي وترخيصه، واتجاه الرسوم في RTL | `formatters.ts` والثيم وA-05 |
| ⬜ | رفع تقرير الجودة من الواجهة (P3) | A-07 |

### 17.3 تعريف الإنجاز للويب

- ⬜ الفحص (نص/رابط/صورة) من الموقع بيكمل للنتيجة بالأربع أحكام، والصورة **ما بتتبعتش قبل «افحص»**.
- ⬜ تغطية: ضعف الإنترنت، ملف كبير، فشل المزود، `Unsure`، الإلغاء، انتهاء الجلسة، `404`.
- ⬜ بطاقة الحكم بلون + أيقونة + كلمة، وتكبير النص شغال، والتنقل بلوحة المفاتيح كامل.
- ⬜ نص الذكاء الاصطناعي بيتعرض كنص عادي دايمًا (اختبار XSS بيعدّي).
- ⬜ مفيش محتوى ولا توكنات في أي log أو storage (ما عدا الـ refresh المسموح).
- ⬜ لوحة الإدارة بتحترم الأدوار، ولا تعرض `scanId` أو `ocrText` أو نص خام في الاتجاهات والتقارير.
- ⬜ كل endpoint في قسم 6.4 له صفحة بتستهلكه (مطابق لقسم 7 في خطة الـ UX).
- ⬜ الاختبارات الآلية بتعدّي، وفحص ما بعد النشر (16.3) نجح، ونصوص الإفصاح معتمدة (X-05).

---

## ملحق أ) مسودات كود أساسية

### `enums.ts` والـ normalizers

```ts
// packages/shared/src/types/enums.ts
export const VERDICTS = ['Safe', 'Suspicious', 'Dangerous', 'Unsure'] as const;
export type Verdict = (typeof VERDICTS)[number];

export const SCAN_STATUSES = ['Pending', 'Processing', 'Completed', 'Failed', 'Cancelled'] as const;
export type ScanStatus = (typeof SCAN_STATUSES)[number];

export const CATEGORIES = ['Scam', 'Misinformation', 'Normal'] as const;
export type Category = (typeof CATEGORIES)[number];

export const INPUT_TYPES = ['Text', 'Link', 'Image'] as const;
export type InputType = (typeof INPUT_TYPES)[number];

export const SOURCE_TYPES = ['ThreatFeed', 'FactCheck', 'KnowledgeBase', 'UserReports', 'ModelAnalysis'] as const;
export type SourceType = (typeof SOURCE_TYPES)[number];

export const AGENT_STATUSES = ['Pending', 'Running', 'Succeeded', 'Failed', 'Skipped'] as const;
export type AgentStatus = (typeof AGENT_STATUSES)[number];

const oneOf = <T extends string>(list: readonly T[], v: unknown): T | undefined =>
  typeof v === 'string' && (list as readonly string[]).includes(v) ? (v as T) : undefined;

// المجهول ← قيمة آمنة (الحكم المجهول = Unsure أبدًا مش Safe)
export const normalizeVerdict = (v: unknown): Verdict | null => (v == null ? null : oneOf(VERDICTS, v) ?? 'Unsure');
export const normalizeScanStatus = (v: unknown): ScanStatus => oneOf(SCAN_STATUSES, v) ?? 'Processing';
export const normalizeCategory = (v: unknown): Category | null => oneOf(CATEGORIES, v) ?? null;
export const normalizeInputType = (v: unknown): InputType => oneOf(INPUT_TYPES, v) ?? 'Text';
export const normalizeSourceType = (v: unknown): SourceType => oneOf(SOURCE_TYPES, v) ?? 'ModelAnalysis';
export const normalizeAgentStatus = (v: unknown): AgentStatus => oneOf(AGENT_STATUSES, v) ?? 'Skipped';

export const isFinalStatus = (s: ScanStatus) => s === 'Completed' || s === 'Failed' || s === 'Cancelled';
```

```ts
// packages/shared/src/types/scans.ts (مختصر)
export interface Source { type: SourceType; title: string; url: string | null }
export interface ScanResult {
  id: string; status: ScanStatus; inputType: InputType; createdAt: string;
  verdict: Verdict | null; category: Category | null; confidence: number | null;
  summary: string | null; reasons: string[]; sources: Source[];
  extracted: { claims: string[]; links: string[]; phones: string[]; entities: string[] };
  agents: Record<'messageAnalyzer' | 'linkChecker' | 'factResearcher' | 'verdictWriter', AgentStatus>;
  error: { code: string; message: string } | null;
}

export function parseScanResult(raw: RawScanResult): ScanResult {
  return {
    id: raw.id,
    status: normalizeScanStatus(raw.status),
    inputType: normalizeInputType(raw.inputType),
    createdAt: raw.createdAt,
    verdict: normalizeVerdict(raw.verdict),
    category: normalizeCategory(raw.category),
    confidence: raw.confidence == null ? null : Math.min(1, Math.max(0, raw.confidence)),
    summary: raw.summary ?? null,
    reasons: raw.reasons ?? [],
    sources: (raw.sources ?? []).map((s) => ({ type: normalizeSourceType(s.type), title: s.title, url: s.url ?? null })),
    extracted: raw.extracted ?? { claims: [], links: [], phones: [], entities: [] },
    agents: {
      messageAnalyzer: normalizeAgentStatus(raw.agents?.messageAnalyzer),
      linkChecker: normalizeAgentStatus(raw.agents?.linkChecker),
      factResearcher: normalizeAgentStatus(raw.agents?.factResearcher),
      verdictWriter: normalizeAgentStatus(raw.agents?.verdictWriter),
    },
    error: raw.error ?? null,
  };
}
```

### `auth-interceptor.ts` (single-flight refresh)

```ts
// packages/shared/src/api/auth-interceptor.ts
import axios, { AxiosError, AxiosInstance, InternalAxiosRequestConfig } from 'axios';

export interface TokenStore {
  getAccess(): string | null;
  getRefresh(): string | null;
  setTokens(access: string, refresh: string): void;
  clear(): void;
}

const NO_AUTH = new Set(['/api/auth/login', '/api/auth/register', '/api/auth/refresh']);
const skipAuth = (c: InternalAxiosRequestConfig) =>
  NO_AUTH.has(c.url ?? '') || (c.method?.toLowerCase() === 'get' && (c.url ?? '').startsWith('/api/alerts'));

let refreshing: Promise<boolean> | null = null;

export function attachAuth(api: AxiosInstance, store: TokenStore, onExpired: () => void) {
  const plain = axios.create({ baseURL: api.defaults.baseURL, timeout: 15_000 });   // بدون interceptors

  const doRefresh = async (): Promise<boolean> => {
    const rt = store.getRefresh();
    if (!rt) { onExpired(); return false; }
    try {
      const { data } = await plain.post('/api/auth/refresh', { refreshToken: rt });
      store.setTokens(data.accessToken, data.refreshToken);
      return true;
    } catch (e) {
      if (axios.isAxiosError(e) && e.response?.status === 401) onExpired();   // فشل الشبكة لا يمسح الجلسة
      return false;
    }
  };
  const refreshOnce = () => (refreshing ??= doRefresh().finally(() => { refreshing = null; }));

  api.interceptors.request.use((cfg) => {
    if (!skipAuth(cfg)) {
      const t = store.getAccess();
      if (t) cfg.headers.set('Authorization', `Bearer ${t}`);
    }
    return cfg;
  });

  api.interceptors.response.use(
    (r) => r,
    async (err: AxiosError) => {
      const cfg = err.config as (InternalAxiosRequestConfig & { _retried?: boolean }) | undefined;
      if (!cfg || err.response?.status !== 401 || skipAuth(cfg) || cfg._retried) throw err;
      if (!(await refreshOnce())) throw err;
      cfg._retried = true;
      cfg.headers.set('Authorization', `Bearer ${store.getAccess()}`);
      return api.request(cfg);
    },
  );
}
```
> التحويل لـ `ApiError` بيتم في interceptor تاني (أو في `catch` الـ endpoints) **بعد** ده.

### `useScanPolling.ts`

```ts
// react-public/src/features/scan/hooks.ts
export type PollPhase = 'waiting' | 'timedOut' | 'done' | 'gone' | 'offline';

export function useScanPolling(id: string) {
  const startedAt = useRef(Date.now());
  const [timedOut, setTimedOut] = useState(false);

  const q = useQuery({
    queryKey: ['scan', id],
    queryFn: () => getScan(id),                       // بيرجّع parseScanResult(...)
    retry: (count, err) => !(err instanceof ApiError && err.statusCode === 404) && count < 2,
    refetchInterval: (query) => {
      const d = query.state.data;
      if (d && isFinalStatus(d.status)) return false;
      if (timedOut) return false;
      return d?.inputType === 'Image' ? 3000 : 2000;
    },
    refetchIntervalInBackground: false,
  });

  const data = q.data;
  useEffect(() => {
    if (!data || isFinalStatus(data.status) || timedOut) return;
    const limit = data.inputType === 'Image' ? 90_000 : 30_000;
    const left = limit - (Date.now() - startedAt.current);
    if (left <= 0) { setTimedOut(true); return; }
    const t = setTimeout(() => setTimedOut(true), left);
    return () => clearTimeout(t);
  }, [data, timedOut]);

  const phase: PollPhase =
    q.error instanceof ApiError && q.error.statusCode === 404 ? 'gone'
    : data && isFinalStatus(data.status) ? 'done'
    : timedOut ? 'timedOut'
    : q.isError ? 'offline'
    : 'waiting';

  return { scan: data, phase, refetch: q.refetch, elapsedMs: Date.now() - startedAt.current };
}
```

### `input-detector.ts` و`file-checks.ts`

```ts
// packages/shared/src/lib/input-detector.ts
export const cpLength = (s: string) => [...s].length;   // Unicode code points

export function detectInputType(raw: string): 'Text' | 'Link' {
  const s = raw.trim();
  try {
    const u = new URL(s);
    if ((u.protocol === 'http:' || u.protocol === 'https:') && u.hostname && !u.username && !u.password && !/\s/.test(s)) {
      return 'Link';
    }
  } catch { /* مش URL */ }
  return 'Text';
}

// packages/shared/src/lib/file-checks.ts
export type ImageKind = 'jpeg' | 'png' | 'webp';
export const MAX_IMAGE_BYTES = 10 * 1024 * 1024;

export async function sniffImage(file: Blob): Promise<ImageKind | null> {
  const h = new Uint8Array(await file.slice(0, 12).arrayBuffer());
  const at = (i: number, b: number[]) => b.every((v, k) => h[i + k] === v);
  if (at(0, [0xff, 0xd8, 0xff])) return 'jpeg';
  if (at(0, [0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a])) return 'png';
  if (at(0, [0x52, 0x49, 0x46, 0x46]) && at(8, [0x57, 0x45, 0x42, 0x50])) return 'webp';
  return null;
}
```

### مخططات `zod` (`schemas.ts`)

```ts
import { z } from 'zod';
import { cpLength, detectInputType } from './input-detector';

export const emailSchema = z.string().trim().min(1, 'مطلوب').max(256).email('صيغة غير صحيحة');
export const passwordSchema = z.string().min(8, '8 أحرف على الأقل').max(64)
  .regex(/\p{L}/u, 'لازم يحتوي حرف').regex(/\p{N}/u, 'لازم يحتوي رقم');
export const registerSchema = z.object({
  email: emailSchema, password: passwordSchema,
  displayName: z.string().trim().min(2, 'حرفين على الأقل').max(60),
});

export const scanTextSchema = z.object({ content: z.string().trim().min(1, 'مطلوب') }).superRefine((v, ctx) => {
  const link = detectInputType(v.content) === 'Link';
  const max = link ? 2048 : 4000;
  if (cpLength(v.content) > max) ctx.addIssue({ code: 'custom', path: ['content'], message: link ? 'الرابط أطول من الحد' : 'النص أطول من الحد' });
});

export const reportSchema = z.object({
  scanId: z.string().uuid().optional(),
  text: z.string().optional(),
  consentGiven: z.literal(true, { errorMap: () => ({ message: 'لازم توافق' }) }),
}).superRefine((v, ctx) => {
  const hasScan = !!v.scanId, hasText = !!v.text?.trim();
  if (hasScan === hasText) ctx.addIssue({ code: 'custom', path: ['text'], message: 'اختار فحص أو اكتب نص (واحد بس)' });
  if (hasText) { const n = cpLength(v.text!.trim()); if (n < 10 || n > 4000) ctx.addIssue({ code: 'custom', path: ['text'], message: 'من 10 إلى 4000 حرف' }); }
});

export const reviewSchema = (snapshotHasCategory: boolean) => z.object({
  decision: z.enum(['Accept', 'Reject']),
  category: z.enum(['Scam', 'Misinformation', 'Normal']).optional(),
  note: z.string().max(500).optional(),
}).superRefine((v, ctx) => {
  if (v.decision === 'Accept' && !v.category && !snapshotHasCategory)
    ctx.addIssue({ code: 'custom', path: ['category'], message: 'اختار الفئة' });
});

export const alertSchema = z.object({
  title: z.string().trim().min(3).max(120),
  description: z.string().trim().min(1).max(2000),
  startsAt: z.string().optional(), endsAt: z.string().optional(),
}).refine((v) => !v.startsAt || !v.endsAt || new Date(v.endsAt) >= new Date(v.startsAt), { path: ['endsAt'], message: 'لازم بعد وقت البداية' });
```

### إنشاء المشروع

```bash
mkdir web && cd web
pnpm init
# pnpm-workspace.yaml: packages: ['packages/*', 'react-public', 'react-admin']
pnpm create vite react-public --template react-ts
pnpm create vite react-admin  --template react-ts
mkdir -p packages/shared/src
pnpm add -F react-public -F react-admin react-router-dom @tanstack/react-query axios react-hook-form zod @hookform/resolvers lucide-react clsx tailwind-merge
pnpm add -F react-admin recharts
pnpm add -Dw tailwindcss postcss autoprefixer vitest @testing-library/react @testing-library/user-event jsdom msw @playwright/test eslint typescript-eslint eslint-plugin-react-hooks eslint-plugin-jsx-a11y prettier
```

> الإصدارات بتتثبّت وقت الإنشاء وبتتراجع قبل الإصدار.

---

*نهاية المرجع.*
