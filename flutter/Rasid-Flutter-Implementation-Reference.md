# مرجع تطبيق Flutter — منصة راصد (Rasid)

> **Flutter (أندرويد فقط) + Riverpod + go_router + Dio + FCM** — واجهة عربية RTL
> هذا الملف مرجع التنفيذ لتطبيق الموبايل، ومطابق لـ `Rasid-UIUX-Plan.md` (شاشات `F-01..F-19`) و`Rasid-Backend-Master-Spec.md` (v1.2.1) و`Rasid-Backend-Implementation-Reference.md`. لو فيه تعارض، الـ Spec هو المرجع للعقد، وخطة الـ UI/UX هي المرجع للمحتوى.

## طريقة الاستخدام

- كل عنصر عليه مربع أبيض ⬜ = **لم يكتمل بعد**. عند الانتهاء استبدله بمربع أخضر 🟩.
- للعد السريع: ابحث عن `⬜` (المتبقي) أو `🟩` (المنجز).
- شجرة الملفات (القسم 1) تتبع **إنشاء الملفات**، وباقي الأقسام تتبع **السلوك**: الشبكة والحالة والشاشات وطبقة أندرويد والقواعد والاختبارات والبناء.
- الرموز: **`FD-n`** قرار خاص بتطبيق Flutter (قسم 3)، **`F-xx`** رقم الشاشة في خطة الـ UI/UX، **`BD-n` / `CHG-n` / `X-n`** من الـ Spec.
- القيم الرقمية (مهل، حدود) **ابتدائية** نفس قيم الـ Spec، وبتتأكد بالقياس.
- الكود الموجود في الملحق **مسودات** لازم تتجرب وتتراجع، مش كود نهائي.

---

## 1) هيكل المشروع (Structure)

```text
mobile/rasid_app/
├── ⬜ pubspec.yaml
├── ⬜ analysis_options.yaml
├── ⬜ README.md
├── ⬜ .gitignore   # google-services.json, key.properties, *.jks, build/
├── env/
│   ├── ⬜ dev.json   # API_BASE_URL (محاكي أندرويد: http://10.0.2.2:8080)
│   └── ⬜ prod.json
├── assets/
│   ├── fonts/   # ⬜ الخط العربي المعتمد (الترخيص يتأكد)
│   ├── images/
│   │   ├── ⬜ logo.png
│   │   └── ⬜ onboarding_1.png / onboarding_2.png / onboarding_3.png
│   └── icons/   # ⬜ أيقونات الأحكام (SVG) من الـ UX
├── android/
│   ├── app/
│   │   ├── ⬜ build.gradle
│   │   ├── ⬜ google-services.json   # لا يُرفع على Git
│   │   └── src/
│   │       ├── main/
│   │       │   ├── ⬜ AndroidManifest.xml   # SEND intent-filters + POST_NOTIFICATIONS
│   │       │   ├── kotlin/com/rasid/app/
│   │       │   │   ├── ⬜ MainActivity.kt   # قناة rasid/share
│   │       │   │   ├── ⬜ ShareParser.kt
│   │       │   │   └── ⬜ ShareFiles.kt   # نسخ الصورة المشاركة لـ cache وحذفها
│   │       │   └── res/xml/
│   │       │       ├── ⬜ backup_rules.xml   # منع نسخ التوكنات احتياطيًا
│   │       │       └── ⬜ data_extraction_rules.xml
│   │       └── debug/
│   │           ├── ⬜ AndroidManifest.xml
│   │           └── res/xml/⬜ network_security_config.xml   # cleartext للتطوير فقط
│   └── ⬜ key.properties   # توقيع الإصدار، لا يُرفع على Git
├── lib/
│   ├── ⬜ main.dart
│   ├── ⬜ app.dart   # MaterialApp.router + RTL + font scale
│   ├── core/
│   │   ├── config/
│   │   │   └── ⬜ env.dart   # API_BASE_URL من --dart-define
│   │   ├── network/
│   │   │   ├── ⬜ api_client.dart   # Dio + multipart
│   │   │   ├── ⬜ auth_interceptor.dart   # توكن + refresh مرة واحدة (single-flight)
│   │   │   ├── ⬜ api_error.dart   # { code, message, details?, traceId? }
│   │   │   └── ⬜ error_messages.dart   # code → رسالة عربي
│   │   ├── storage/
│   │   │   ├── ⬜ secure_store.dart   # accessToken / refreshToken / deviceId
│   │   │   └── ⬜ prefs_store.dart   # إفصاح، تعريف، حجم الخط، الإشعارات
│   │   ├── router/
│   │   │   ├── ⬜ route_names.dart
│   │   │   └── ⬜ app_router.dart   # go_router + redirect
│   │   ├── theme/
│   │   │   ├── ⬜ tokens.dart   # ألوان/مسافات/أحجام من الـ UX
│   │   │   ├── ⬜ app_theme.dart
│   │   │   └── ⬜ verdict_style.dart   # لون + أيقونة + كلمة لكل حكم
│   │   ├── platform/
│   │   │   ├── ⬜ shared_content.dart
│   │   │   ├── ⬜ share_channel.dart   # MethodChannel لـ Share Target
│   │   │   └── ⬜ push_service.dart   # FCM + تسجيل الجهاز + deep link
│   │   ├── utils/
│   │   │   ├── ⬜ input_detector.dart   # نص أو رابط
│   │   │   ├── ⬜ file_checks.dart   # الحجم + magic bytes
│   │   │   ├── ⬜ validators.dart
│   │   │   ├── ⬜ formatters.dart   # تواريخ وأرقام
│   │   │   └── ⬜ warning_text_builder.dart   # نص «شارك التحذير»
│   │   └── l10n/
│   │       └── ⬜ strings.dart   # نصوص الواجهة (مسودات الـ UX)
│   ├── shared/
│   │   ├── models/
│   │   │   ├── ⬜ enums.dart
│   │   │   ├── ⬜ user.dart
│   │   │   ├── ⬜ auth_response.dart
│   │   │   ├── ⬜ scan_accepted.dart
│   │   │   ├── ⬜ scan_result.dart
│   │   │   ├── ⬜ scan_summary.dart
│   │   │   ├── ⬜ source.dart
│   │   │   ├── ⬜ extracted.dart
│   │   │   ├── ⬜ agents.dart
│   │   │   ├── ⬜ scan_error.dart
│   │   │   ├── ⬜ report_created.dart
│   │   │   ├── ⬜ report_summary.dart
│   │   │   ├── ⬜ alert.dart
│   │   │   ├── ⬜ delete_my_data_response.dart
│   │   │   ├── ⬜ device_created.dart
│   │   │   └── ⬜ paged.dart
│   │   └── widgets/
│   │       ├── ⬜ verdict_badge.dart   # C-01
│   │       ├── ⬜ verdict_card.dart   # C-02
│   │       ├── ⬜ reasons_list.dart   # C-03
│   │       ├── ⬜ sources_list.dart   # C-04
│   │       ├── ⬜ extracted_box.dart   # C-05
│   │       ├── ⬜ scan_status_chip.dart   # C-06
│   │       ├── ⬜ report_status_chip.dart   # C-07
│   │       ├── ⬜ input_type_icon.dart   # C-08
│   │       ├── ⬜ disclosure_gate.dart   # C-09
│   │       ├── ⬜ consent_checkbox.dart   # C-10
│   │       ├── ⬜ confirm_dialog.dart   # C-11
│   │       ├── ⬜ state_views.dart   # C-12 Empty / Error / Loading
│   │       ├── ⬜ char_counter.dart   # C-13
│   │       ├── ⬜ file_limit_hint.dart   # C-13
│   │       ├── ⬜ share_warning_button.dart   # C-14
│   │       ├── ⬜ alert_card.dart   # C-15
│   │       ├── ⬜ paged_list_view.dart   # C-16
│   │       └── ⬜ offline_banner.dart
│   └── features/
│       ├── splash/
│       │   └── ⬜ splash_screen.dart   # F-01
│       ├── onboarding/
│       │   └── ⬜ onboarding_screen.dart   # F-02
│       ├── auth/
│       │   ├── data/
│       │   │   ├── ⬜ auth_api.dart
│       │   │   └── ⬜ auth_repository.dart
│       │   └── presentation/
│       │       ├── ⬜ auth_controller.dart   # حالة الجلسة
│       │       ├── ⬜ register_screen.dart   # F-03
│       │       └── ⬜ login_screen.dart   # F-04
│       ├── scan/
│       │   ├── data/
│       │   │   ├── ⬜ scan_api.dart
│       │   │   └── ⬜ scan_repository.dart
│       │   └── presentation/
│       │       ├── ⬜ home_scan_screen.dart   # F-05
│       │       ├── ⬜ share_confirm_screen.dart   # F-06
│       │       ├── ⬜ scan_screen.dart   # F-07 + F-08 + F-09 بحسب الحالة
│       │       ├── ⬜ scan_submit_controller.dart
│       │       ├── ⬜ scan_poller.dart
│       │       ├── ⬜ shared_content_controller.dart
│       │       └── widgets/
│       │           ├── ⬜ waiting_view.dart   # F-07
│       │           ├── ⬜ result_view.dart   # F-08
│       │           └── ⬜ failed_view.dart   # Failed / Cancelled
│       ├── history/
│       │   ├── ⬜ history_screen.dart   # F-10
│       │   └── ⬜ history_controller.dart
│       ├── report/
│       │   ├── data/
│       │   │   ├── ⬜ report_api.dart
│       │   │   └── ⬜ report_repository.dart
│       │   └── presentation/
│       │       ├── ⬜ report_screen.dart   # F-11
│       │       ├── ⬜ my_reports_screen.dart   # F-12
│       │       └── ⬜ report_controller.dart
│       ├── alerts/
│       │   ├── data/
│       │   │   ├── ⬜ alerts_api.dart
│       │   │   └── ⬜ alerts_repository.dart
│       │   └── presentation/
│       │       ├── ⬜ alerts_screen.dart   # F-13
│       │       ├── ⬜ alert_details_screen.dart   # F-14
│       │       └── ⬜ alerts_controller.dart
│       └── settings/
│           ├── ⬜ account_screen.dart   # F-15
│           ├── ⬜ delete_account_screen.dart   # F-16
│           ├── ⬜ privacy_screen.dart   # F-17
│           ├── ⬜ notifications_permission_screen.dart   # F-19
│           └── ⬜ settings_controller.dart   # حجم الخط + الإشعارات
├── test/
│   ├── ⬜ input_detector_test.dart
│   ├── ⬜ file_checks_test.dart
│   ├── ⬜ validators_test.dart
│   ├── ⬜ error_messages_test.dart
│   ├── ⬜ scan_poller_test.dart
│   ├── ⬜ auth_interceptor_test.dart
│   ├── ⬜ enums_parsing_test.dart
│   ├── ⬜ warning_text_builder_test.dart
│   └── widgets/
│       ├── ⬜ verdict_card_test.dart
│       └── ⬜ result_view_test.dart
└── integration_test/
    ├── ⬜ scan_flow_test.dart
    └── ⬜ auth_flow_test.dart
```

> **F-18** (الحالات العامة) مش ملف مستقل: هي `state_views.dart` و`offline_banner.dart` وخريطة `error_messages.dart`.

---

## 2) مراحل تنفيذ التطبيق

القاعدة: **شريحة رأسية بدري.** التطبيق يشتغل من أول يوم على **الـ AI stub** اللي بيبنيه Backend 2 (`BE-T-004`) وأمثلة الردود (الملحق أ في الـ Spec)، ويتحوّل للخدمة الحقيقية بتغيير `API_BASE_URL` بس.

- ⬜ **0. الأساس** — مشروع Flutter والبيئات (`env/*.json`)، الثيم والـ tokens، RTL، `enums` والنماذج، `ApiClient` + `ApiError`، `SecureStore` و`PrefsStore`، `go_router` بالـ redirect
- ⬜ **1. الحساب** — `register`، `login`، `refresh` (single-flight)، `logout`، Splash والتعريف (F-01 .. F-04)
- ⬜ **2. الفحص** (**نقطة تسليم M1**) — F-05 إدخال نص/رابط/صورة، `ScanPoller`، F-07 الانتظار، F-08 النتيجة بالأربع أحكام، Failed/Cancelled، الإلغاء والحذف، بوابة الإفصاح
- ⬜ **3. المشاركة من واتساب** — طبقة أندرويد (manifest + `MainActivity` + القناة)، F-06 شاشة التأكيد، الحالات بعد الدخول، اختبار الأجهزة
- ⬜ **4. السجل والبلاغات والتنبيهات** — F-10، F-11، F-12، F-13، F-14، شارك التحذير (F-09)
- ⬜ **5. الإشعارات والإعدادات** — FCM وتسجيل الجهاز و deep link، F-15، F-16، F-17، F-19، حجم الخط
- ⬜ **6. تحصين وإصدار** — الحالات العامة (F-18)، الاختبارات ومصفوفة الأجهزة، `--obfuscate`، توقيع الإصدار، CI

> ما فيش تواريخ (X-09). الأولوية للمراحل **0 و1 و2**، لأنها بتفتح الاختبار مع الـ UX.

---

## 3) قرارات معمارية وقواعد عامة (FD)

- ⬜ **FD-01 المنصة:** أندرويد فقط. **iOS غير جاهز** ولا يُقال إنه جاهز (الموقع العام هو البديل للآيفون).
- ⬜ **FD-02 إدارة الحالة:** `flutter_riverpod`. (القرار في المعمارية «Bloc أو Riverpod» مفتوح، وده المقترح: أخف في الكود وأنسب لـ polling وlist pagination. يتأكد مع الفريق.)
- ⬜ **FD-03 التنقل:** `go_router` مع `StatefulShellRoute` للتبويبات الأربعة، و`redirect` مركزي حسب الجلسة والتعريف.
- ⬜ **FD-04 الشبكة:** `dio` + `AuthInterceptor`. **ما فيش retry تلقائي على `POST`** (مفيش `Idempotency-Key`، فالإعادة = فحص مكرر). الـ retry الصامت للـ `GET` في الـ polling بس.
- ⬜ **FD-05 هيكل الـ features:** `data` (api + repository + models) و`presentation` (controllers + screens + widgets). **مفيش طبقة domain منفصلة** في v1 لتخفيف الكود على فريق صغير، والـ models هي نفسها الـ DTOs.
- ⬜ **FD-06 النماذج:** `json_serializable` لقراءة الردود، والـ Enums بـ `@JsonValue` بأسماء العقد (`Safe`, `Scan`...) مع قيمة افتراضية آمنة عند القيمة المجهولة.
- ⬜ **FD-07 قيمة الحكم المجهولة = `Unsure`** (**ممنوع** تتحول لـ `Safe` أبدًا). وحالة الفحص المجهولة = `Processing` (والـ polling له حد).
- ⬜ **FD-08 التخزين:** التوكنات و`deviceId` في `flutter_secure_storage`. الإعدادات البسيطة (إفصاح، تعريف، حجم الخط، تفعيل الإشعارات) في `shared_preferences`. **مفيش نص رسالة ولا صورة بتتحفظ على القرص أبدًا** (ولا حتى كاش).
- ⬜ **FD-09 المحتوى المشارَك:** بيتحفظ في الذاكرة فقط. الصورة المشاركة بتتنسخ لملف مؤقت في `cacheDir` وبتتحذف بعد الإرسال أو الإلغاء أو إغلاق الشاشة.
- ⬜ **FD-10 الـ Share Target** طبقة أندرويد معزولة (Kotlin + `MethodChannel` اسمها `rasid/share`)، وبقية Flutter ما بتعرفش حاجة عن `Intent`. بدون plugin خارجي.
- ⬜ **FD-11 الـ intent-filter للصور `image/*`** (مش 3 أنواع بس)، والتحقق من النوع الحقيقي بالـ magic bytes داخل التطبيق، عشان التطبيق ما يتخفاش من قائمة المشاركة لو المصدر بعت `image/*`.
- ⬜ **FD-12 الصورة من المعرض فقط في v1** (`image_picker` بالـ Photo Picker من النظام، بدون صلاحيات تخزين). الكاميرا P2 (قرار مفتوح في خطة الـ UX).
- ⬜ **FD-13 التحقق من الحجم والنوع على العميل لتحسين التجربة فقط.** المرجع هو الـ Backend (`413` / `415` / `422`) و`rasid-ai`.
- ⬜ **FD-14 الـ polling:** نص/رابط كل **2s** لحد **30s**، وصورة كل **3s** لحد **90s**، ويوقف عند `Completed` أو `Failed` أو `Cancelled`. **العميل ما يعيدش تشغيل الفحص** عند الـ timeout: يعرض حالة انتظار منتهية و«حدّث» و«إلغاء» (الـ Backend بيحوّل العالق لـ `Failed` بنفسه).
- ⬜ **FD-15 الإلغاء والحذف:** الإلغاء **خادمي** بس (مش بنقول «اتوقف»)، وحذف الفحص بيمسح المحتوى فورًا ويفضل البلاغ المرسل قبل كده.
- ⬜ **FD-16 بوابة الإفصاح** قبل أول فحص (مرة واحدة محليًا) وعند التسجيل، ومرتبطة بنسخة النص (`disclosureVersion`) فلو النص اتغير تظهر تاني.
- ⬜ **FD-17 الأخطاء** كلها بتتحول لـ `ApiError(code, message, details, traceId, statusCode, retryAfter)`، والرسائل المعروضة من `error_messages.dart` حسب `code` والسياق (مش من `message` الخام).
- ⬜ **FD-18 ما بيظهرش أبدًا:** `ocrText`، ومحتوى الرسالة الأصلي (الـ API ما بيرجّعوش)، وتفاصيل الـ scrub الداخلية، وأي توكن في اللوج. **روابط `extracted.links` نص غير قابل للضغط.**
- ⬜ **FD-19 الـ logs:** `debugPrint` في الـ debug فقط، **بدون** محتوى فحص ولا توكنات ولا أجسام الطلبات. في الإصدار: لا logs للمحتوى.
- ⬜ **FD-20 البيئات:** `--dart-define-from-file=env/<env>.json`. مفيش flavors في v1 (Firebase project واحد).
- ⬜ **FD-21 الحد الأدنى للأندرويد:** `minSdk 24` (Android 7.0) مقترح، و`targetSdk` الأحدث المطلوب من متجر التوزيع وقت الإصدار.
- ⬜ **FD-22 اللغة:** عربية RTL فقط (`Locale('ar', 'EG')`). مفيش إنجليزي في v1.
- ⬜ **FD-23 حجم الخط:** ثلاث درجات (1.0 / 1.25 / 1.5) تتضرب في تكبير النظام عبر `TextScaler`، ومحلية.
- ⬜ **FD-24 ما فيش offline cache** للنتايج في v1: القوائم بتتحمل من الـ API، والحالة بدون إنترنت بتظهر `OfflineBanner` + إعادة محاولة.
- ⬜ **FD-25 اسم الحزمة** (`applicationId`) مقترح `com.rasid.app`، وبيتثبّت قبل إنشاء مشروع Firebase (تغييره بعدين بيكسر `google-services.json`).

---

## 4) الحزم (pubspec) و`main.dart`

|  | الحزمة | الاستخدام |
|---|---|---|
| ⬜ | `flutter_riverpod` | إدارة الحالة |
| ⬜ | `go_router` | التنقل والـ deep links |
| ⬜ | `dio` | الشبكة (+ `http_parser` لـ `MediaType` في الـ multipart) |
| ⬜ | `json_annotation` + `json_serializable` + `build_runner` | نماذج الـ API |
| ⬜ | `flutter_secure_storage` | التوكنات و`deviceId` |
| ⬜ | `shared_preferences` | الإعدادات المحلية |
| ⬜ | `image_picker` | اختيار صورة من المعرض (Photo Picker) |
| ⬜ | `share_plus` | شارك التحذير |
| ⬜ | `url_launcher` | فتح روابط المصادر (مع تأكيد) |
| ⬜ | `connectivity_plus` | `OfflineBanner` |
| ⬜ | `firebase_core` + `firebase_messaging` | Push (FCM) |
| ⬜ | `flutter_local_notifications` | عرض إشعار والتطبيق مفتوح (اختياري P2) |
| ⬜ | `flutter_localizations` + `intl` | RTL والتواريخ |
| ⬜ | `flutter_svg` | أيقونات الأحكام من الـ UX |
| ⬜ | `package_info_plus` | رقم الإصدار في F-15 |
| ⬜ | `flutter_lints` | قواعد التحليل |
| ⬜ | `mocktail` + `flutter_test` + `integration_test` | الاختبارات |

```dart
// lib/main.dart (مختصر)
Future<void> main() async {
  WidgetsFlutterBinding.ensureInitialized();
  try { await Firebase.initializeApp(); } catch (_) { /* التطوير بدون google-services.json: الـ Push معطّل والتطبيق يكمل */ }
  FirebaseMessaging.onBackgroundMessage(firebaseBackgroundHandler); // top-level + @pragma('vm:entry-point')
  runApp(const ProviderScope(child: RasidApp()));
}

// lib/app.dart (مختصر)
class RasidApp extends ConsumerWidget {
  const RasidApp({super.key});
  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final router = ref.watch(routerProvider);
    final fontScale = ref.watch(settingsControllerProvider.select((s) => s.fontScale));
    return MaterialApp.router(
      routerConfig: router,
      locale: const Locale('ar', 'EG'),
      supportedLocales: const [Locale('ar', 'EG')],
      localizationsDelegates: GlobalMaterialLocalizations.delegates,
      theme: buildAppTheme(),
      builder: (context, child) {
        final mq = MediaQuery.of(context);
        return MediaQuery(
          data: mq.copyWith(textScaler: TextScaler.linear(mq.textScaler.scale(1) * fontScale)),
          child: Directionality(textDirection: TextDirection.rtl, child: child!),
        );
      },
    );
  }
}
```

- ⬜ ضبط `pubspec.yaml` (الحزم، الخطوط، الـ assets، `flutter_localizations`) و`analysis_options.yaml` (`flutter_lints` + منع `print`).
- ⬜ ضبط `Firebase.initializeApp` و`firebase_messaging` (محتاج `google-services.json`، **X-04**).

---

## 5) الـ Models والـ Enums

> أسماء الحقول مطابقة لعقد الـ API بالظبط (`camelCase`). الـ Enums تتبعت وتتقرا بأسماء العقد (`PascalCase`) عبر `@JsonValue`.

### 5.1 الـ Enums (`lib/shared/models/enums.dart`)

- ⬜ `AppRole` — User، Reviewer، Admin (التطبيق بيستخدم `User` فقط، والباقي بيتقرا ويتتجاهل)
- ⬜ `InputType` — Text، Link، Image
- ⬜ `ScanStatus` — Pending، Processing، Completed، Failed، Cancelled (**المجهول ← `Processing`**) + `isFinal` (Completed/Failed/Cancelled)
- ⬜ `Verdict` — Safe، Suspicious، Dangerous، Unsure (**المجهول ← `Unsure`، ممنوع `Safe`**)
- ⬜ `Category` — Scam، Misinformation، Normal (و`null` مسموح)
- ⬜ `AgentStatus` — Pending، Running، Succeeded، Failed، Skipped (المجهول ← `Skipped`)
- ⬜ `SourceType` — ThreatFeed، FactCheck، KnowledgeBase، UserReports، ModelAnalysis (المجهول ← `ModelAnalysis`، يعني نص بلا رابط)
- ⬜ `ReportStatus` — PendingReview، Accepted، Rejected (المجهول ← `PendingReview`)

### 5.2 النماذج (`lib/shared/models/`)

|  | الملف | الحقول | ملاحظات |
|---|---|---|---|
| ⬜ | `user.dart` | `id, email, role, createdAt` | نفس `GET /api/auth/me` (مفيش اسم عرض) |
| ⬜ | `auth_response.dart` | `user, accessToken, refreshToken, expiresInSeconds` | رد `register` و`login`. رد `refresh` بدون `user` |
| ⬜ | `scan_accepted.dart` | `id, status, inputType, createdAt` | رد `202` |
| ⬜ | `scan_result.dart` | `id, status, inputType, createdAt, verdict?, category?, confidence?, summary?, reasons[], sources[], extracted?, agents, error?` | الحقول `null` أثناء `Pending/Processing/Failed/Cancelled`. **مفيش `ocrText` ولا المحتوى الأصلي** |
| ⬜ | `scan_summary.dart` | `id, status, inputType, verdict?, category?, createdAt` | عنصر السجل |
| ⬜ | `source.dart` | `type, title, url?` | الرابط يتفتح بس لو `url != null` |
| ⬜ | `extracted.dart` | `claims[], links[], phones[], entities[]` | كلهم `List<String>` |
| ⬜ | `agents.dart` | `messageAnalyzer, linkChecker, factResearcher, verdictWriter` | `AgentStatus`. للعرض الثانوي بس |
| ⬜ | `scan_error.dart` | `code, message` | `code` من: `ai_timeout` / `ai_unavailable` / `pii_scrub_failed` / `image_unsupported` / `internal_error` |
| ⬜ | `report_created.dart` | `id, status, createdAt` | رد `201` |
| ⬜ | `report_summary.dart` | `id, status, createdAt, reviewedAt?` | بلاغاتي |
| ⬜ | `alert.dart` | `id, title, description, startsAt, endsAt?, createdAt` | `AlertSummary` و`AlertDetail` نفس الحقول |
| ⬜ | `delete_my_data_response.dart` | `deleted, deletedCounts{scans, reports, devices, sessions}` |  |
| ⬜ | `device_created.dart` | `id, registeredAt` | رد `POST /api/devices` (يتخزن `id` كـ `deviceId`) |
| ⬜ | `paged.dart` | `Paged<T>{ items, page, pageSize, total }` | عام لكل القوائم |

- ⬜ التواريخ بتتقرا `DateTime.parse` (UTC) وبتتعرض بتوقيت الجهاز.
- ⬜ `confidence` رقم من 0 إلى 1: الشاشة بتعرضه كنسبة، والقيمة تتحصر داخل `[0,1]`.
- ⬜ `reasons` ≤ 5 و`sources` ≤ 8: لو الـ API رجّع أكتر، العرض بيعرض الكل بدون كسر الواجهة (ما نفترضش حد ثابت).
- ⬜ توليد الكود: `dart run build_runner build --delete-conflicting-outputs`.

---

## 6) طبقة الشبكة

### 6.1 `ApiClient` (`core/network/api_client.dart`)

- ⬜ `Dio` بـ `baseUrl` من `Env.apiBaseUrl`، `connectTimeout` 10s، `receiveTimeout` 30s، `sendTimeout` 60s (للصور).
- ⬜ الهيدرات: `Accept: application/json`، و`Content-Type: application/json` للـ JSON.
- ⬜ **الصورة:** `multipart/form-data` حقل `file` واحد، واسم الملف **عام** (`image.jpg` / `image.png` / `image.webp`) **مش** الاسم الأصلي (خصوصية)، والـ `contentType` من الـ magic bytes.
- ⬜ الأخطاء كلها بتتحول لـ `ApiError` (6.3). ما فيش `try/catch` على `DioException` برا الـ ApiClient.
- ⬜ مفيش logging للـ request/response bodies في أي بيئة.

### 6.2 `AuthInterceptor` (`core/network/auth_interceptor.dart`)

- ⬜ `onRequest`: يضيف `Authorization: Bearer <accessToken>` لكل المسارات ما عدا `register` و`login` و`refresh` وقراءة التنبيهات العامة.
- ⬜ `onError` عند `401` (وليس مسار auth، وما اتعادش قبل كده): يعمل `refresh` **مرة واحدة فقط لكل الطلبات المتوازية** (single-flight عبر `Completer`)، ثم يعيد الطلب الأصلي مرة واحدة.
- ⬜ لو الـ `refresh` فشل (`401`): يمسح الجلسة ويبلّغ `AuthController.onSessionExpired()` ← الرجوع لشاشة الدخول.
- ⬜ فشل الـ `refresh` بسبب الشبكة **لا** يمسح الجلسة (بيرجع الخطأ للطلب الأصلي).
- ⬜ تخزين الرمزين الجدد بعد كل `refresh` (التدوير: الرمز القديم بيتبطل).
- ⬜ الـ `refresh` بيتنادى بـ `Dio` منفصل (من غير الـ interceptor) لتفادي الحلقة.

### 6.3 `ApiError` وخريطة الرسائل

- ⬜ الحقول: `statusCode?` · `code` · `message` · `details[]` (`{field, message}`) · `traceId?` · `retryAfterSeconds?` (من `Retry-After`) · `kind` (`http` / `network` / `timeout` / `unknown`).
- ⬜ لو الرد مش بصيغة العقد: `code` من الـ status (`400 validation_error`، `401 unauthorized`، `403 forbidden`، `404 not_found`، `409 conflict`، `413 file_too_large`، `415 unsupported_media_type`، `422 image_unsupported`، `429 rate_limited`، `5xx internal_error`).
- ⬜ `error_messages.dart`: `messageFor(ApiError, {ErrorContext context})` ← رسالة عربي حسب `code` والسياق (جدول 12 في الملف ده). **مش** من `message` الخام.

### 6.4 الـ Endpoints اللي التطبيق بيستهلكها (17)

|  | Method | Route | الشاشة | ملاحظات |
|---|---|---|---|---|
| ⬜ | `POST` | `/api/auth/register` | F-03 | `{ email, password, displayName }` ← `201 AuthResponse` |
| ⬜ | `POST` | `/api/auth/login` | F-04 | `{ email, password }` ← `AuthResponse` |
| ⬜ | `POST` | `/api/auth/refresh` | تلقائي | `{ refreshToken }` ← توكنات جديدة |
| ⬜ | `POST` | `/api/auth/logout` | F-15 | `{ refreshToken, deviceId? }` ← `204` |
| ⬜ | `GET` | `/api/auth/me` | F-01 · F-15 | `User` (لتحديد الدور بعد الـ refresh) |
| ⬜ | `POST` | `/api/scans` | F-05 · F-06 | `{ inputType: Text\|Link, content }` ← `202 ScanAccepted` |
| ⬜ | `POST` | `/api/scans/image` | F-05 · F-06 | multipart `file` ← `202` |
| ⬜ | `GET` | `/api/scans/{id}` | F-07 · F-08 | polling |
| ⬜ | `GET` | `/api/scans` | F-10 | `page, pageSize` |
| ⬜ | `DELETE` | `/api/scans/{id}` | F-08 · F-10 | `204` |
| ⬜ | `POST` | `/api/scans/{id}/cancel` | F-07 | `ScanResult` بحالة `Cancelled` |
| ⬜ | `DELETE` | `/api/users/me/data` | F-16 | `{ confirmation: true }` |
| ⬜ | `POST` | `/api/devices` | F-19 · F-15 | `{ platform: "Android", token }` ← `201 DeviceCreated` |
| ⬜ | `POST` | `/api/reports` | F-11 | `{ scanId? \| text?, consentGiven: true }` |
| ⬜ | `GET` | `/api/reports/mine` | F-12 | `page, pageSize` |
| ⬜ | `GET` | `/api/alerts` | F-13 | عام |
| ⬜ | `GET` | `/api/alerts/{id}` | F-14 | عام |

> مفيش `DELETE /api/devices`: الجهاز بيتشال بـ `logout` (مع `deviceId`) أو لما الـ Backend يلاقي الـ token غير صالح. إيقاف الإشعارات من الإعدادات = `FirebaseMessaging.deleteToken()` محليًا (قسم 9.4).

---

## 7) إدارة الحالة (Providers)

- ⬜ **البنية الأساسية:** `envProvider` · `secureStoreProvider` · `prefsStoreProvider` · `apiClientProvider` · `connectivityProvider` (`Stream<bool>`).
- ⬜ **`authControllerProvider`** (`AsyncNotifier<AuthState>`): الحالات `unknown` (Splash) / `unauthenticated` / `authenticated(user)`. الدوال: `bootstrap()` · `register()` · `login()` · `logout()` · `onSessionExpired()`.
- ⬜ **`settingsControllerProvider`** (`Notifier<SettingsState>`): `fontScale` · `notificationsEnabled` · `onboardingSeen` · `disclosureAcceptedVersion`.
- ⬜ **`sharedContentControllerProvider`** (`Notifier<SharedContent?>`): بيتغذى من `ShareChannel`، وبيتمسح (مع حذف الملف المؤقت) عند الاستهلاك أو الإلغاء.
- ⬜ **`scanSubmitControllerProvider`** (`AsyncNotifier<ScanAccepted?>`): `submitText(content)` · `submitImage(path, mime)`، مع قفل ضد الضغط المزدوج.
- ⬜ **`scanPollerProvider.family<String>`** (`StreamProvider.autoDispose`): يطلّع `PollEvent` (`update` / `offline` / `timedOut` / `gone`) حسب قسم 10.4.
- ⬜ **`scanActionsProvider`**: `cancel(id)` · `delete(id)`.
- ⬜ **`historyControllerProvider`** (`AsyncNotifier<PagedState<ScanSummary>>`): `loadMore()` · `refresh()` · `remove(id)`.
- ⬜ **`reportControllerProvider`**: `submit({scanId?, text?, consent})`.
- ⬜ **`myReportsControllerProvider`** (paged) · **`alertsControllerProvider`** (paged) · **`alertDetailsProvider.family<String>`**.
- ⬜ **`pushServiceProvider`**: `init()` · `registerDevice()` · `unregisterLocal()` · `onAlertOpened` (stream للـ deep link).
- ⬜ كل الـ providers اللي بتشيل بيانات فحص بتكون `autoDispose` عشان ما يفضلش محتوى في الذاكرة بعد الخروج.

---

## 8) الشاشات (التنفيذ)

> **المحتوى بالظبط لكل شاشة** (العناصر والحالات والنصوص) في `Rasid-UIUX-Plan.md`. هنا بس: الـ route والملف والـ provider وملاحظات التنفيذ.

### 8.1 الخريطة

|  | الشاشة | Route | الملف | الـ provider / API |
|---|---|---|---|---|
| ⬜ | F-01 Splash | `/splash` | `splash_screen.dart` | `authController.bootstrap` (`refresh` ثم `me`) |
| ⬜ | F-02 التعريف | `/onboarding` | `onboarding_screen.dart` | `settingsController.onboardingSeen` |
| ⬜ | F-03 التسجيل | `/register` | `register_screen.dart` | `register` |
| ⬜ | F-04 الدخول | `/login` | `login_screen.dart` | `login` |
| ⬜ | F-05 الرئيسية (افحص) | `/scan` (تبويب) | `home_scan_screen.dart` | `scanSubmitController` |
| ⬜ | F-06 استقبال المشاركة | `/share` | `share_confirm_screen.dart` | `sharedContentController` + `scanSubmitController` |
| ⬜ | F-07 / F-08 / F-09 الانتظار والنتيجة | `/scans/:id` | `scan_screen.dart` | `scanPollerProvider(id)` + `scanActionsProvider` |
| ⬜ | F-10 السجل | `/history` (تبويب) | `history_screen.dart` | `historyController` |
| ⬜ | F-11 الإبلاغ | `/report?scanId=` | `report_screen.dart` | `reportController` |
| ⬜ | F-12 بلاغاتي | `/account/reports` | `my_reports_screen.dart` | `myReportsController` |
| ⬜ | F-13 التنبيهات | `/alerts` (تبويب) | `alerts_screen.dart` | `alertsController` |
| ⬜ | F-14 تفاصيل التنبيه | `/alerts/:id` (**عام**) | `alert_details_screen.dart` | `alertDetailsProvider(id)` |
| ⬜ | F-15 حسابي | `/account` (تبويب) | `account_screen.dart` | `settingsController` + `authController` + `pushService` |
| ⬜ | F-16 مسح بياناتي | `/account/delete` | `delete_account_screen.dart` | `DELETE /api/users/me/data` |
| ⬜ | F-17 الخصوصية | `/privacy` (**عام**) | `privacy_screen.dart` | ثابتة |
| ⬜ | F-18 الحالات العامة | — | `state_views.dart` + `offline_banner.dart` | `connectivityProvider` + `error_messages` |
| ⬜ | F-19 إذن الإشعارات | `/notifications-permission` | `notifications_permission_screen.dart` | `pushService` |

### 8.2 قواعد الـ Router (`app_router.dart`)

- ⬜ `redirect` المركزي بالترتيب: (1) الجلسة `unknown` ← `/splash` · (2) غير مسجّل ولسه ما شافش التعريف ← `/onboarding` · (3) غير مسجّل ← مسموح بس `/login` و`/register` و`/onboarding` و`/privacy` و`/alerts/:id`، وغير كده `/login` (مع حفظ الوجهة) · (4) مسجّل على `/login|/register|/splash|/onboarding` ← `/scan` · (5) مسجّل وفيه **محتوى مشارَك معلّق** ← `/share`.
- ⬜ التبويبات الأربعة (`/scan` · `/history` · `/alerts` · `/account`) بـ `StatefulShellRoute.indexedStack` (Bottom Navigation بتحافظ على حالة كل تبويب).
- ⬜ `/alerts/:id` و`/privacy` متاحين من غير دخول (الـ deep link من الـ Push لازم يشتغل حتى لو الجلسة انتهت).
- ⬜ زر الرجوع في `/scans/:id` بعد الفحص يرجع للتبويب اللي جاي منه، ومش للشاشة اللي كانت قبل الإدخال.

### 8.3 ملاحظات تنفيذ للشاشات الأساسية

#### ⬜ F-01 Splash

- ⬜ `bootstrap()`: لو فيه `refreshToken` ← `POST /api/auth/refresh` ← `GET /api/auth/me` ← `authenticated`. فشل `401` ← `unauthenticated`.
- ⬜ فشل **شبكة** مع وجود توكنات: **ما نطلّعش المستخدم**؛ نعرض حالة «مفيش إنترنت» مع «حاول تاني».
- ⬜ بعد الدخول: لو أول مرة وفيه إذن إشعارات مش اتسأل عنه ← F-19.

#### ⬜ F-03 / F-04 التسجيل والدخول

- ⬜ التحقق على العميل (بريد، كلمة سر 8+ فيها حرف ورقم، اسم 2–60) قبل الإرسال، وأخطاء `details` بتتعرض تحت كل حقل.
- ⬜ `409` في التسجيل ← خطأ على حقل البريد. `401` في الدخول ← رسالة موحدة. زر الإرسال بيتعطّل أثناء الطلب.
- ⬜ بعد النجاح: تخزين التوكنات، ثم F-19 لو لسه، ثم `/scan`.

#### ⬜ F-05 الرئيسية (افحص)

- ⬜ حقل واحد للنص/الرابط، والكشف بـ `InputDetector` (قسم 10.1)، والعدّاد (4000 / 2048).
- ⬜ **إدخال واحد في كل مرة:** اختيار صورة بيعطّل حقل النص (والعكس)، مع زر «شيل الصورة».
- ⬜ زر «افحص»: بوابة الإفصاح ← التحقق ← الإرسال ← `context.push('/scans/{id}')` وتصفير الإدخال.
- ⬜ **انقطاع/timeout على `POST`:** رسالة «مش متأكدين الفحص اتبعت ولا لأ. شوف السجل قبل ما تعيد» (تفادي فحص مكرر).
- ⬜ بطاقة إرشاد «شارك من واتساب» + آخر تنبيه نشط (P2).

#### ⬜ F-06 استقبال المشاركة

- ⬜ بتقرا `sharedContentController`: نص (حقل قابل للتعديل) / رابط (نص) / صورة (`Image.file`).
- ⬜ **ما فيش أي إرسال قبل الضغط على «افحص».** الصورة بتتفحص محليًا (الحجم، magic bytes) وتظهر أخطاءها فورًا.
- ⬜ الحذف: الملف المؤقت للصورة بيتحذف بعد نجاح الإرسال أو عند «إلغاء» أو عند الخروج من الشاشة. أثناء الأخطاء (مثلًا `429`) بيفضل لحد ما المستخدم يخرج، عشان يقدر يعيد.
- ⬜ مشاركة بصيغة غير مدعومة أو ملف مش مقروء ← حالة خطأ بنص واضح (قادمة من الطبقة الأصلية كـ `kind = error`).
- ⬜ مستخدم غير مسجّل: المحتوى يفضل في الذاكرة ويتحول لـ `/login` ثم `/share` (قاعدة 5 في الـ router).

#### ⬜ F-07 / F-08 / F-09 الانتظار والنتيجة (`scan_screen.dart`)

- ⬜ بتعرض حسب آخر `PollEvent`: `Pending`/`Processing` ← `WaitingView` · `timedOut` ← حالة انتظار منتهية (حدّث / إلغاء) · `Completed` ← `ResultView` · `Failed` ← `FailedView(error.code)` · `Cancelled` ← `FailedView` بصيغة الإلغاء · `gone` (`404`) ← «الفحص ده مش موجود أو اتمسح».
- ⬜ `WaitingView`: حالة واحدة «بنحلل رسالتك...» **من غير خطوات لكل وكيل**، وبعد 10 ثواني رسالة الطمأنة وزر «إلغاء الفحص».
- ⬜ الإلغاء: `POST .../cancel`. لو `409` ← إعادة جلب الحالة وعرض الواقع («الفحص خلص بالفعل»).
- ⬜ `ResultView`: الترتيب `VerdictCard` ← الملخص ← «ليه؟» ← المصادر ← «اللي طلعناه» (مطوي) ← ملاحظة تحليل ناقص (لو وكيل `Failed`/`Skipped`) ← التنبيه الثابت ← الأزرار.
- ⬜ زر «شارك التحذير» بيظهر مع `Suspicious` و`Dangerous` فقط.
- ⬜ المصادر: الضغط على مصدر له `url` بيفتح تأكيد قصير ثم المتصفح الخارجي. **مصادر بلا `url` نص فقط.**
- ⬜ قائمة (⋮): «احذف الفحص» ← `ConfirmDialog` ← `DELETE` ← رجوع وتحديث السجل.

#### ⬜ F-10 السجل

- ⬜ `PagedListView` بـ `pageSize` 20، تحميل عند الاقتراب من الآخر، وسحب للتحديث.
- ⬜ العنصر: `VerdictBadge` + `InputTypeIcon` + التصنيف + التاريخ، وحالة الفحص لو لسه شغال أو فشل. **مفيش معاينة نص** (مش في الـ API، قرار مفتوح في الـ UX).
- ⬜ حذف بالسحب أو قائمة ← تأكيد ← `DELETE` ← شيل العنصر محليًا.

#### ⬜ F-11 / F-12 الإبلاغ وبلاغاتي

- ⬜ `scanId` (من النتيجة) **أو** نص (10 إلى 4000)، مش الاتنين. الزر معطّل لحد ما `ConsentCheckbox` يتعلّم.
- ⬜ الأخطاء: `409` (مكرر/الفحص مش مكتمل) · `422 pii_scrub_failed` · `400` · `429`.
- ⬜ النجاح ← رسالة + رابط لـ F-12. بلاغاتي: حالة + تاريخ، والمقبول المستوعب بيختفي (من الـ API).

#### ⬜ F-13 / F-14 التنبيهات

- ⬜ القائمة عامة ونشطة فقط (من الـ API). F-14 بتتفتح من القائمة أو من الـ Push (`alertId`) وتتعامل مع `404` («التنبيه ده مش متاح»).
- ⬜ «شارك التنبيه» بنص بسيط (العنوان + الوصف).

#### ⬜ F-15 حسابي

- ⬜ البريد، حجم الخط (3 درجات مع معاينة)، مفتاح الإشعارات، روابط (بلاغاتي، الخصوصية، مسح بياناتي)، تسجيل الخروج، رقم الإصدار.
- ⬜ مفتاح الإشعارات: **تشغيل** ← إذن (لو لازم) ← `getToken` ← `POST /api/devices` ← تخزين `deviceId`. **إيقاف** ← `deleteToken()` + مسح `deviceId` محليًا (الـ Backend بينضّف التوكن لما يرجع `UNREGISTERED`).
- ⬜ تسجيل الخروج: `POST /api/auth/logout` بـ `refreshToken` و`deviceId`، ثم مسح التخزين الآمن و`deleteToken()` والرجوع لـ `/login`. حتى لو الطلب فشل بسبب الشبكة، الجلسة المحلية بتتمسح.

#### ⬜ F-16 مسح بياناتي

- ⬜ شرح الأثر (هيتمسح / هيفضل)، وكتابة كلمة تأكيد قبل تفعيل الزر الأحمر.
- ⬜ `DELETE /api/users/me/data` بـ `{ confirmation: true }` ← عرض `deletedCounts` ← مسح التخزين الآمن والـ prefs (ما عدا التعريف) و`deleteToken()` ← `/login`.
- ⬜ `409` (آخر Admin: مش بيحصل لمستخدم عادي، لكن الرسالة جاهزة) · خطأ شبكة (إعادة محاولة).

#### ⬜ F-17 / F-19

- ⬜ F-17 نص ثابت من `strings.dart` (بعد X-05). F-19: شرح قبل الإذن ثم الطلب ثم تسجيل الجهاز، والرفض مش بيمنع التطبيق.

---

## 9) طبقة أندرويد: المشاركة والإشعارات

### 9.1 `AndroidManifest.xml` (`android/app/src/main`)

- ⬜ الصلاحيات: `INTERNET` و`POST_NOTIFICATIONS` (أندرويد 13+). **مفيش** صلاحيات تخزين ولا كاميرا (الـ Photo Picker من النظام).
- ⬜ `allowBackup="false"` + `data_extraction_rules.xml` و`backup_rules.xml` بتستبعد كل شيء (منع نسخ التوكنات احتياطيًا أو نقلها).
- ⬜ `usesCleartextTraffic="false"` في الإصدار. التطوير على `http://10.0.2.2` بـ `network_security_config.xml` في `src/debug` فقط.
- ⬜ الـ `MainActivity`: `exported="true"` و`launchMode="singleTop"` (عشان مشاركة جديدة والتطبيق مفتوح تيجي `onNewIntent`).
- ⬜ `intent-filter`ين للمشاركة: **`text/plain`** و**`image/*`** (قرار FD-11)، بدون `SEND_MULTIPLE`.

```xml
<activity android:name=".MainActivity" android:exported="true" android:launchMode="singleTop" ...>
  <intent-filter>
    <action android:name="android.intent.action.MAIN"/>
    <category android:name="android.intent.category.LAUNCHER"/>
  </intent-filter>
  <!-- Share Target: نص ورابط -->
  <intent-filter>
    <action android:name="android.intent.action.SEND"/>
    <category android:name="android.intent.category.DEFAULT"/>
    <data android:mimeType="text/plain"/>
  </intent-filter>
  <!-- Share Target: صورة (النوع الحقيقي يتفحص داخل التطبيق) -->
  <intent-filter>
    <action android:name="android.intent.action.SEND"/>
    <category android:name="android.intent.category.DEFAULT"/>
    <data android:mimeType="image/*"/>
  </intent-filter>
</activity>
```

### 9.2 الطبقة الأصلية (Kotlin) — مسودات

#### ⬜ `MainActivity.kt`

```kotlin
class MainActivity : FlutterActivity() {
    private var channel: MethodChannel? = null
    private var pending: Map<String, Any?>? = null

    override fun configureFlutterEngine(flutterEngine: FlutterEngine) {
        super.configureFlutterEngine(flutterEngine)
        channel = MethodChannel(flutterEngine.dartExecutor.binaryMessenger, "rasid/share").also { ch ->
            ch.setMethodCallHandler { call, result ->
                when (call.method) {
                    "getInitialShare" -> { result.success(pending); pending = null }
                    "cleanup" -> { ShareFiles.cleanup(this); result.success(null) }
                    else -> result.notImplemented()
                }
            }
        }
        handleShare(intent, initial = true)
    }

    override fun onNewIntent(intent: Intent) {
        super.onNewIntent(intent)
        setIntent(intent)
        handleShare(intent, initial = false)
    }

    private fun handleShare(intent: Intent?, initial: Boolean) {
        val payload = ShareParser.parse(this, intent) ?: return
        setIntent(Intent())            // ما نعالجش نفس الـ Intent مرتين (تدوير الشاشة)
        if (initial) pending = payload else channel?.invokeMethod("onShare", payload)
    }
}
```

#### ⬜ `ShareParser.kt`

```kotlin
object ShareParser {
    fun parse(ctx: Context, intent: Intent?): Map<String, Any?>? {
        if (intent == null || intent.action != Intent.ACTION_SEND) return null
        val type = intent.type ?: return null
        val text = intent.getCharSequenceExtra(Intent.EXTRA_TEXT)?.toString()

        if (type.startsWith("image/")) {
            val uri: Uri? = if (Build.VERSION.SDK_INT >= 33)
                intent.getParcelableExtra(Intent.EXTRA_STREAM, Uri::class.java)
            else @Suppress("DEPRECATION") intent.getParcelableExtra(Intent.EXTRA_STREAM)
            if (uri != null) {
                return when (val r = ShareFiles.copyToCache(ctx, uri)) {
                    is CopyResult.Ok -> mapOf("kind" to "image", "path" to r.path,
                        "mime" to (ctx.contentResolver.getType(uri) ?: type))
                    CopyResult.TooLarge -> mapOf("kind" to "error", "reason" to "too_large")
                    CopyResult.Unreadable -> mapOf("kind" to "error", "reason" to "unreadable")
                }
            }
            if (text.isNullOrBlank()) return mapOf("kind" to "error", "reason" to "unreadable")
        }
        if (!text.isNullOrBlank()) return mapOf("kind" to "text", "text" to text)
        return mapOf("kind" to "error", "reason" to "unsupported")
    }
}
```

#### ⬜ `ShareFiles.kt`

```kotlin
sealed class CopyResult {
    data class Ok(val path: String) : CopyResult()
    object TooLarge : CopyResult()
    object Unreadable : CopyResult()
}

object ShareFiles {
    private const val DIR = "share"
    private const val MAX_BYTES = 10L * 1024 * 1024        // نفس حد الـ Backend (10 MiB)

    fun copyToCache(ctx: Context, uri: Uri): CopyResult {
        val dir = File(ctx.cacheDir, DIR).apply { mkdirs() }
        val out = File(dir, UUID.randomUUID().toString())  // اسم عشوائي، مش الاسم الأصلي
        return try {
            val input = ctx.contentResolver.openInputStream(uri) ?: return CopyResult.Unreadable
            input.use { src ->
                out.outputStream().use { dst ->
                    val buf = ByteArray(16 * 1024); var total = 0L
                    while (true) {
                        val n = src.read(buf); if (n < 0) break
                        total += n
                        if (total > MAX_BYTES) { out.delete(); return CopyResult.TooLarge }
                        dst.write(buf, 0, n)
                    }
                }
            }
            CopyResult.Ok(out.absolutePath)
        } catch (e: Exception) { out.delete(); CopyResult.Unreadable }
    }

    fun cleanup(ctx: Context) { File(ctx.cacheDir, DIR).deleteRecursively() }
}
```

- ⬜ نسخ الصورة بيتم على الـ main thread (حد 10 MiB). لو ظهر jank بينتقل لـ background.
- ⬜ الاسم الأصلي للملف ما بيتبعتش ولا بيتخزن.

### 9.3 جانب Dart (`core/platform/`)

```dart
// shared_content.dart
enum SharedKind { text, image, error }

class SharedContent {
  const SharedContent({required this.kind, this.text, this.imagePath, this.mime, this.reason});
  final SharedKind kind;
  final String? text;        // kind == text
  final String? imagePath;   // kind == image (ملف مؤقت في cacheDir)
  final String? mime;
  final String? reason;      // kind == error: unsupported | unreadable | too_large

  factory SharedContent.fromMap(Map<String, dynamic> m) => SharedContent(
        kind: switch (m['kind']) { 'text' => SharedKind.text, 'image' => SharedKind.image, _ => SharedKind.error },
        text: m['text'] as String?,
        imagePath: m['path'] as String?,
        mime: m['mime'] as String?,
        reason: m['reason'] as String?,
      );
}

// share_channel.dart
class ShareChannel {
  static const _ch = MethodChannel('rasid/share');
  final _controller = StreamController<SharedContent>.broadcast();
  Stream<SharedContent> get stream => _controller.stream;

  Future<SharedContent?> init() async {
    _ch.setMethodCallHandler((call) async {
      if (call.method == 'onShare') {
        _controller.add(SharedContent.fromMap(Map<String, dynamic>.from(call.arguments as Map)));
      }
    });
    final initial = await _ch.invokeMethod<Map>('getInitialShare');
    return initial == null ? null : SharedContent.fromMap(Map<String, dynamic>.from(initial));
  }

  Future<void> cleanup() => _ch.invokeMethod('cleanup');
}
```

- ⬜ `shareBootstrap`: بعد أول frame ينادي `ShareChannel.init()`، ولو رجّع محتوى يحطه في `sharedContentController`، ويشترك في `stream` للمشاركات اللاحقة.
- ⬜ كل محتوى جديد بيستبدل القديم (ويحذف ملفه المؤقت).
- ⬜ `cleanup()` بتتنادى عند استهلاك المحتوى أو إلغاءه أو عند الخروج من F-06.

### 9.4 الإشعارات (FCM) — `push_service.dart`

- ⬜ **متى:** بعد الدخول/التسجيل، من شاشة F-19 (شرح ثم الطلب) أو من مفتاح F-15.
- ⬜ **الإذن:** `FirebaseMessaging.instance.requestPermission()` (بيغطي `POST_NOTIFICATIONS` في أندرويد 13+). الرفض مش بيمنع التطبيق.
- ⬜ **التسجيل:** `getToken()` ← `POST /api/devices { platform: "Android", token }` ← تخزين `DeviceCreated.id` كـ `deviceId` في `SecureStore`.
- ⬜ **تجديد الـ token:** `onTokenRefresh` ← إعادة التسجيل (بيعمل جهاز جديد، والقديم الـ Backend بينضّفه لما يرجع `UNREGISTERED`).
- ⬜ **الـ payload:** العنوان + `data: { type: "alert", alertId }`. **ما فيش بيانات شخصية.**
- ⬜ **التطبيق في الـ background/مقفول:** النظام بيعرض الإشعار. الضغط عليه ← `getInitialMessage` / `onMessageOpenedApp` ← `/alerts/{alertId}` (عام، يشتغل حتى بجلسة منتهية).
- ⬜ **التطبيق مفتوح:** `onMessage` ← بانر داخلي (أو إشعار محلي P2) بضغطة تفتح التفاصيل.
- ⬜ **`firebaseBackgroundHandler`:** دالة top-level بـ `@pragma('vm:entry-point')`، ما بتعملش أي حاجة غير استقبال (النظام بيعرض الإشعار).
- ⬜ **الإيقاف** (F-15): `deleteToken()` + مسح `deviceId` محليًا.
- ⬜ **الخروج:** `logout` بـ `deviceId` (يتشال من السيرفر) + `deleteToken()`.
- ⬜ التبعية: Firebase project و`google-services.json` (**X-04**). بدونها الـ Push بس هو اللي بيتوقف.

---

## 10) قواعد العمل (Business Rules)

### 10.1 كشف نوع الإدخال (`input_detector.dart`)

- ⬜ المحتوى (بعد `trim`) **رابط واحد** لو: scheme هو `http` أو `https`، وله host، ومفيش مسافات فيه، ومفيش userinfo. ← `Link`. غير كده ← `Text`.
- ⬜ رابط أطول من 2048 ← خطأ «الرابط أطول من الحد» (مش بيتحول لنص). نص أطول من 4000 ← خطأ.
- ⬜ الصورة ← `Image` (من اختيار المعرض أو المشاركة).
- ⬜ رسالة فيها نص ورابط معًا ← `Text` (الـ Backend/AI بيستخرج الروابط).

```dart
InputType detectInputType(String raw) {
  final s = raw.trim();
  final u = Uri.tryParse(s);
  final isUrl = u != null &&
      (u.scheme == 'http' || u.scheme == 'https') &&
      u.host.isNotEmpty &&
      u.userInfo.isEmpty &&
      !RegExp(r'\s').hasMatch(s);
  return isUrl ? InputType.link : InputType.text;
}
```

### 10.2 الصور والملفات (`file_checks.dart`)

- ⬜ الحد: **10 MiB**. JPEG/PNG/WebP فقط، بالـ magic bytes (مش الامتداد):
  - JPEG: `FF D8 FF` · PNG: `89 50 4E 47 0D 0A 1A 0A` · WebP: `RIFF` في 0..3 و`WEBP` في 8..11.
- ⬜ الأبعاد (4096 / 16 مليون بكسل) والـ animated بيتفحصوا عند الـ Backend (`422 image_unsupported`)، ومش مطلوب نفحصهم على العميل.
- ⬜ الصورة بتتبعت **بعد** ضغطة «افحص» فقط، وما بتتخزنش بعد الإرسال.
- ⬜ اسم الملف المرسل عام (`image.<ext>`).

```dart
enum ImageKind { jpeg, png, webp }

ImageKind? sniffImage(Uint8List h) {
  bool at(int i, List<int> b) => h.length >= i + b.length && List.generate(b.length, (k) => h[i + k] == b[k]).every((x) => x);
  if (at(0, [0xFF, 0xD8, 0xFF])) return ImageKind.jpeg;
  if (at(0, [0x89, 0x50, 0x4E, 0x47, 0x0D, 0x0A, 0x1A, 0x0A])) return ImageKind.png;
  if (at(0, [0x52, 0x49, 0x46, 0x46]) && at(8, [0x57, 0x45, 0x42, 0x50])) return ImageKind.webp;
  return null;
}
```

### 10.3 بوابة الإفصاح (`disclosure_gate.dart`)

- ⬜ نص الإفصاح (X-05): المحلل مزود ذكاء اصطناعي خارجي، وسجل الفحوصات بيحتفظ بالنص لحد الحذف.
- ⬜ بتظهر **عند التسجيل** (كنص مع رابط F-17) و**قبل أول فحص** (نافذة لازم يوافق عليها).
- ⬜ القبول بيتخزن في `PrefsStore` كـ `disclosureAcceptedVersion` (رقم نسخة النص). لو النسخة الحالية أكبر ← تظهر تاني.
- ⬜ قبل ما يوافق: **مفيش أي إرسال** لنص أو رابط أو صورة.

### 10.4 الـ polling (`scan_poller.dart`)

- ⬜ نص/رابط: كل 2 ثانية لحد 30 ثانية. صورة: كل 3 ثواني لحد 90 ثانية. بيتحدد من `inputType` في أول رد.
- ⬜ بيوقف عند `Completed` أو `Failed` أو `Cancelled`.
- ⬜ `404` ← `PollGone`. شبكة/`timeout`/`5xx`/`429` ← `PollOffline` وبيكمل بصمت. أي خطأ تاني ← يتطلّع.
- ⬜ عند الوصول للحد ← `PollTimedOut` (الـ Backend بيحول العالق لـ `Failed` بنفسه، والمستخدم يقدر «يحدّث» بطلب واحد).
- ⬜ لما التطبيق يرجع من الخلفية: جلب فوري واحد.
- ⬜ بعد `PollTimedOut` **ما فيش إعادة تشغيل للفحص** من العميل (إعادة الفحص = فحص جديد بقرار المستخدم).

```dart
sealed class PollEvent { const PollEvent(); }
class PollUpdate extends PollEvent { const PollUpdate(this.result, this.elapsed); final ScanResult result; final Duration elapsed; }
class PollOffline extends PollEvent { const PollOffline(); }
class PollTimedOut extends PollEvent { const PollTimedOut(); }
class PollGone extends PollEvent { const PollGone(); }

class ScanPoller {
  ScanPoller(this._fetch);
  final Future<ScanResult> Function(String id) _fetch;

  Stream<PollEvent> watch(String id) async* {
    final sw = Stopwatch()..start();
    var interval = const Duration(seconds: 2);
    var limit = const Duration(seconds: 30);
    while (true) {
      try {
        final r = await _fetch(id);
        if (r.inputType == InputType.image) {
          interval = const Duration(seconds: 3);
          limit = const Duration(seconds: 90);
        }
        yield PollUpdate(r, sw.elapsed);
        if (r.status.isFinal) return;
      } on ApiError catch (e) {
        if (e.statusCode == 404) { yield const PollGone(); return; }
        final transient = e.kind == ApiErrorKind.network || e.kind == ApiErrorKind.timeout ||
            (e.statusCode ?? 0) >= 500 || e.statusCode == 429;
        if (!transient) rethrow;
        yield const PollOffline();
      }
      if (sw.elapsed >= limit) { yield const PollTimedOut(); return; }
      await Future<void>.delayed(interval);
    }
  }
}
```

### 10.5 شارك التحذير (`warning_text_builder.dart`)

- ⬜ بيظهر الزر مع `Suspicious` و`Dangerous` فقط.
- ⬜ النص: «⚠️ تحذير من راصد» + «الحكم: {آمن/مشبوه/خطير}» + `summary` + «افحص أي رسالة مشبوهة قبل ما تصدقها.»
- ⬜ **ممنوع** يتضمن نص الرسالة الأصلية أو الأرقام أو الروابط المستخرجة أو أي بيانات شخصية.
- ⬜ مفيش رابط تحميل التطبيق (لسه مفيش مكان توزيع، سؤال مفتوح في الـ UX).

### 10.6 الجلسة والتخزين

- ⬜ `accessToken` (15 دقيقة) و`refreshToken` (30 يوم) و`deviceId` في `flutter_secure_storage`.
- ⬜ مسح كامل عند: تسجيل الخروج، فشل الـ refresh بـ `401`، مسح البيانات (F-16).
- ⬜ `PrefsStore`: `onboardingSeen` · `disclosureAcceptedVersion` · `fontScale` · `notificationsEnabled`. مفيش بيانات فحص.

### 10.7 حجم الخط والأرقام

- ⬜ `fontScale` ∈ {1.0، 1.25، 1.5} بيتضرب في تكبير النظام (`TextScaler`)، والواجهة ما بتتكسرش (نص يلف، مفيش قص).
- ⬜ الأرقام والتواريخ من `formatters.dart` (قرار موحّد للأرقام: عربية-هندية أو غربية، مفتوح مع الـ UX).

---

## 11) قواعد التحقق (Validation) على العميل

> لتحسين التجربة فقط. الـ Backend هو المرجع، وأخطاءه بترجع كـ `validation_error` مع `details`.

|  | الحقل | القاعدة |
|---|---|---|
| ⬜ | `email` | مطلوب، صيغة صحيحة، حتى 256 |
| ⬜ | `password` | 8 أحرف على الأقل، فيها حرف ورقم، حتى 64 |
| ⬜ | `displayName` | مطلوب، من 2 إلى 60 |
| ⬜ | نص الفحص | مطلوب، حتى 4000 حرف (Unicode code points، وبيتحسب بـ `runes`) |
| ⬜ | رابط الفحص | مطلوب، حتى 2048، `http/https`، بدون userinfo، بدون مسافات داخلية |
| ⬜ | الصورة | حتى 10 MiB، JPEG/PNG/WebP بالـ magic bytes |
| ⬜ | نص البلاغ المباشر | من 10 إلى 4000 بعد التنظيف |
| ⬜ | موافقة البلاغ | لازم متعلّمة قبل تفعيل الزر |
| ⬜ | بلاغ | `scanId` **أو** `text` (مش الاتنين) |
| ⬜ | مسح البيانات | كتابة كلمة التأكيد قبل تفعيل الزر |

---

## 12) الأخطاء والحالات العامة (F-18)

### 12.1 رسائل الأخطاء حسب `code` والسياق (مسودات الـ UX)

|  | الحالة | المعروض | السياق |
|---|---|---|---|
| ⬜ | `validation_error` 400 | رسالة كل حقل من `details` تحت الحقل | أي نموذج |
| ⬜ | `unauthorized` 401 | «البريد أو كلمة السر غلط» | الدخول فقط |
| ⬜ | `unauthorized` 401 | «الجلسة انتهت، ادخل تاني» | غير كده (بعد فشل الـ refresh) |
| ⬜ | `not_found` 404 | «ده مش موجود أو اتمسح» | الفحص / التنبيه |
| ⬜ | `conflict` 409 | «البريد ده مستخدم» | التسجيل |
| ⬜ | `conflict` 409 | «الفحص خلص بالفعل» (وإعادة جلب الحالة) | الإلغاء |
| ⬜ | `conflict` 409 | «بلّغت عن الفحص ده قبل كده / الفحص لسه ما خلصش» | الإبلاغ |
| ⬜ | `file_too_large` 413 | «الصورة أكبر من 10 ميجا» | رفع الصورة |
| ⬜ | `unsupported_media_type` 415 | «النوع ده مش مدعوم. استخدم JPEG أو PNG أو WebP» | رفع الصورة |
| ⬜ | `image_unsupported` 422 | «الصورة مش واضحة أو مش مدعومة» | رفع الصورة |
| ⬜ | `pii_scrub_failed` 422 | «مقدرناش نحمي البيانات الحساسة، فما اتبعتش» | الإبلاغ |
| ⬜ | `rate_limited` 429 | «كتر عليك الطلبات، جرّب بعد شوية» + عدّاد `Retry-After` | كل الشاشات |
| ⬜ | `internal_error` 5xx | «حصلت مشكلة عندنا. جرّب تاني.» + `traceId` مختصر | كل الشاشات |
| ⬜ | شبكة / timeout | «مفيش إنترنت» + إعادة محاولة | كل الشاشات |

### 12.2 أخطاء الفحص داخل النتيجة (`ScanResult.error` مع `status = Failed`)

|  | `error.code` | المعروض |
|---|---|---|
| ⬜ | `ai_timeout` | الفحص أخد وقت أطول من المعتاد. جرّب تاني. |
| ⬜ | `ai_unavailable` | الخدمة مش متاحة دلوقتي. جرّب كمان شوية. |
| ⬜ | `pii_scrub_failed` | مقدرناش نحمي البيانات الحساسة في الرسالة، فما اتفحصتش. |
| ⬜ | `image_unsupported` | الصورة مش واضحة أو مش مدعومة. |
| ⬜ | `internal_error` | حصلت مشكلة عندنا. جرّب تاني. |
| ⬜ | كود مجهول | نفس رسالة `internal_error` |

- ⬜ الفشل بيعرض زر «افحص تاني» = **فحص جديد** بقرار المستخدم (مش إعادة تلقائية).

### 12.3 الحالات العامة

- ⬜ `OfflineBanner` ثابت لما `connectivityProvider` يقول مفيش اتصال، وبيختفي لوحده.
- ⬜ حالات (تحميل / فاضي / خطأ) من `state_views.dart` بشكل موحد في كل شاشة.
- ⬜ كل زر إرسال بيتعطّل أثناء الطلب.

---

## 13) الأمان والخصوصية

|  | المجال | الإجراء |
|---|---|---|
| ⬜ | التوكنات | `flutter_secure_storage` فقط، وما بتتسجلش ولا بتظهر في الـ UI |
| ⬜ | المحتوى | نص الرسالة والصورة **في الذاكرة فقط**، والصورة المشاركة ملف مؤقت بيتحذف (FD-09). مفيش كاش لنتايج الفحص على القرص |
| ⬜ | الـ logs | بدون محتوى ولا توكنات ولا أجسام طلبات، وفي الإصدار بدون logs للمحتوى |
| ⬜ | النقل | HTTPS فقط في الإصدار (`usesCleartextTraffic=false`)، والـ cleartext للتطوير في `src/debug` |
| ⬜ | النسخ الاحتياطي | `allowBackup=false` + استبعاد كل شيء في `data_extraction_rules` |
| ⬜ | الروابط | `extracted.links` نص غير قابل للضغط. روابط المصادر بتتفتح بعد تأكيد في المتصفح الخارجي |
| ⬜ | الحافظة | اللصق بضغطة المستخدم فقط (مفيش قراءة تلقائية للحافظة) |
| ⬜ | الصور | اسم الملف الأصلي ما بيتبعتش، والصورة بتتبعت بعد طلب المستخدم |
| ⬜ | الـ Push | بدون بيانات شخصية في الـ payload |
| ⬜ | التوزيع | `flutter build ... --obfuscate --split-debug-info=<مسار>` ومسار الرموز خارج Git |
| ⬜ | الأسرار | `google-services.json` وملف التوقيع (`key.properties` و`*.jks`) خارج Git |
| ⬜ | لقطات الشاشة | `FLAG_SECURE` مش مفعّل في v1 (مش مطلوب)، ويتراجع لو الفريق قرر إن نتيجة الفحص حساسة |

---

## 14) الإعدادات والبيئات

### 14.1 `env/dev.json` و`env/prod.json`

```json
{ "API_BASE_URL": "http://10.0.2.2:8080" }
```

```json
{ "API_BASE_URL": "https://<domain>" }
```

```dart
// core/config/env.dart
class Env {
  static const apiBaseUrl = String.fromEnvironment('API_BASE_URL');
  static void assertConfigured() {
    assert(apiBaseUrl.isNotEmpty, 'API_BASE_URL غير مضبوط: شغّل بـ --dart-define-from-file=env/dev.json');
  }
}
```

- ⬜ التشغيل: `flutter run --dart-define-from-file=env/dev.json`.
- ⬜ على جهاز حقيقي في التطوير: `adb reverse tcp:8080 tcp:8080` أو عنوان الجهاز على الشبكة، والدومين/TLS لجهاز حقيقي بره الشبكة (**X-06**).
- ⬜ مفيش أسرار في `env/*.json` (عنوان الـ API بس). مفاتيح Firebase في `google-services.json` (خارج Git).

### 14.2 تشغيل التطبيق محليًا

```bash
# الباك إند + الـ AI stub (من جذر المشروع)
docker compose --profile core up -d
# التطبيق
cd mobile/rasid_app
flutter pub get
dart run build_runner build --delete-conflicting-outputs
flutter run --dart-define-from-file=env/dev.json
```

- ⬜ الحد الأدنى: Flutter stable حديث، وJDK متوافق مع Gradle الخاص بالمشروع.
- ⬜ أول تشغيل بدون Firebase: الـ Push معطّل والتطبيق يكمل (`google-services.json` غير موجود ← تخطّي `Firebase.initializeApp` في التطوير).

---

## 15) الاختبارات ومعايير القبول

|  | الوحدة | السيناريو | النتيجة المتوقعة |
|---|---|---|---|
| ⬜ | الحساب | تسجيل ببريد مكرر | `409` ← خطأ على حقل البريد |
| ⬜ | الحساب | دخول ببيانات غلط | «البريد أو كلمة السر غلط» (موحدة) |
| ⬜ | الجلسة | 3 طلبات متوازية بـ `401` | `refresh` واحد فقط، وكل الطلبات بتتعاد مرة واحدة |
| ⬜ | الجلسة | `refresh` فشل بـ `401` | مسح الجلسة والرجوع للدخول |
| ⬜ | الجلسة | `refresh` فشل بسبب الشبكة | الجلسة محفوظة، والخطأ يرجع للطلب |
| ⬜ | Splash | توكنات موجودة وبدون إنترنت | «مفيش إنترنت» + إعادة محاولة (مش تسجيل خروج) |
| ⬜ | الكشف | رابط واحد / نص فيه رابط / رابط > 2048 / نص > 4000 | `Link` / `Text` / خطأ / خطأ |
| ⬜ | الصور | 10 MiB + 1 بايت | خطأ قبل الإرسال |
| ⬜ | الصور | ملف PDF اسمه `.jpg` | خطأ (magic bytes مش الامتداد) |
| ⬜ | الإفصاح | قبل الموافقة | **مفيش** `POST` للفحص |
| ⬜ | الإفصاح | بعد الموافقة / تغيّر نسخة النص | مرة واحدة / تظهر تاني |
| ⬜ | الـ polling | فحص نص | كل 2 ثانية لحد 30 |
| ⬜ | الـ polling | فحص صورة | كل 3 ثواني لحد 90 |
| ⬜ | الـ polling | `404` / شبكة / وصول للحد | `PollGone` / `PollOffline` ويكمل / `PollTimedOut` |
| ⬜ | الـ polling | وصل للحد | لا يعيد الفحص، ويعرض «حدّث» و«إلغاء» |
| ⬜ | النتيجة | الأربع أحكام | لون + أيقونة + كلمة، و`Unsure` نتيجة كاملة مش خطأ |
| ⬜ | النتيجة | `Safe` | التذكير «تقدير مش ضمان» ظاهر |
| ⬜ | النتيجة | `category = null` | بدون علامة تصنيف |
| ⬜ | النتيجة | مصدر بدون `url` | نص غير قابل للضغط |
| ⬜ | النتيجة | `extracted.links` | نص غير قابل للضغط |
| ⬜ | النتيجة | `verdict` قيمة مجهولة | يتعرض كـ `Unsure` (مش `Safe`) |
| ⬜ | النتيجة | زر «شارك التحذير» | بيظهر مع مشبوه/خطير فقط، والنص بدون بيانات شخصية |
| ⬜ | الفشل | كل `error.code` | الرسالة المناسبة + «افحص تاني» (فحص جديد) |
| ⬜ | الإلغاء | `200` / `409` | «اتلغى» / إعادة جلب وعرض الواقع |
| ⬜ | الإرسال | `POST` انقطع بدون رد | «مش متأكدين الفحص اتبعت، شوف السجل» (مفيش إعادة تلقائية) |
| ⬜ | الإرسال | ضغطتين سريعتين على «افحص» | طلب واحد |
| ⬜ | المشاركة | نص من واتساب، التطبيق مقفول (cold start) | F-06 بالنص، ومفيش إرسال |
| ⬜ | المشاركة | رابط من واتساب، التطبيق شغال (warm، `onNewIntent`) | F-06 بالرابط |
| ⬜ | المشاركة | صورة من واتساب / صورة بتعليق | F-06 بالمعاينة، والتعليق بيتتجاهل |
| ⬜ | المشاركة | بدون تسجيل دخول | الدخول ثم الرجوع لنفس المحتوى |
| ⬜ | المشاركة | صورة > 10 MiB / ملف غير مقروء / صيغة غير مدعومة | رسالة واضحة (`too_large` / `unreadable` / `unsupported`) |
| ⬜ | المشاركة | بعد الإرسال أو الإلغاء أو الخروج | الملف المؤقت اتحذف من `cacheDir` |
| ⬜ | المشاركة | الصورة قبل «افحص» | **ما اتبعتتش** |
| ⬜ | السجل | ترقيم + سحب للتحديث + حذف بتأكيد | يشتغل، و`Cancelled` ما بتظهرش |
| ⬜ | السجل | الضغط على فحص `Processing` | يفتح F-07 ويكمل الـ polling |
| ⬜ | الإبلاغ | بدون موافقة | الزر معطّل |
| ⬜ | الإبلاغ | `409` / `422` | الرسالة الخاصة بكل واحدة |
| ⬜ | التنبيهات | القائمة والتفاصيل بدون دخول | تشتغل (عامة) |
| ⬜ | الـ Push | الضغط على إشعار والجلسة منتهية | يفتح `/alerts/:id` بدون دخول |
| ⬜ | الـ Push | رفض الإذن | التطبيق يشتغل بدون Push، وممكن يفعّلها من F-15 |
| ⬜ | الـ Push | تجديد الـ token / إيقاف الإشعارات / تسجيل الخروج | إعادة تسجيل / `deleteToken` / `deviceId` في الـ logout |
| ⬜ | حذف البيانات | كلمة التأكيد ثم الحذف | عرض `deletedCounts`، مسح التخزين، الرجوع للدخول |
| ⬜ | الإعدادات | حجم الخط ×1.5 | كل الشاشات بدون overflow أو قص |
| ⬜ | الحالات العامة | فصل الإنترنت أثناء الاستخدام | `OfflineBanner` ويرجع لوحده |
| ⬜ | الوصول | TalkBack على الفحص والنتيجة | تسميات صحيحة وترتيب قراءة منطقي |
| ⬜ | الأمان | فحص الـ logs وإعدادات الإصدار | مفيش محتوى ولا توكنات، و`cleartext` مقفول، و`allowBackup=false` |

### الاختبارات الآلية

- ⬜ **Unit** (`test/`): الكشف، الـ magic bytes، الـ validators، خريطة الرسائل، `ScanPoller` (بـ fake async)، `AuthInterceptor`، قراءة الـ Enums المجهولة، `warning_text_builder`.
- ⬜ **Widget:** `VerdictCard` و`ResultView` للأربع أحكام + Failed/Cancelled + المصادر والروابط.
- ⬜ **Integration** (`integration_test/`): `scan_flow` و`auth_flow` ضد الـ AI stub/Backend المحلي.
- ⬜ **يدوي:** مصفوفة الأجهزة تحت (Share Target بيختلف بين الشركات).

### مصفوفة الأجهزة والمصادر (للمشاركة)

|  | المحور | القيم |
|---|---|---|
| ⬜ | الأجهزة | Pixel (نظام نقي) · Samsung (One UI) · Xiaomi/Redmi · Oppo/Realme · جهاز اقتصادي بـ RAM صغيرة |
| ⬜ | الإصدارات | أندرويد 8/9 (للحد الأدنى) · 12 · 13 (إذن الإشعارات) · 14 · 15 |
| ⬜ | المصادر | WhatsApp (نص، رابط، صورة، صورة بتعليق) · Chrome (رابط) · Telegram · Messenger · المعرض · مدير الملفات |
| ⬜ | الحالات | فتح بارد وساخن · نص طويل > 4000 · صورة كبيرة · مشاركة مرتين متتاليتين · الدوران أثناء المشاركة |

### بوابات الـ CI

- ⬜ `flutter analyze` بدون تحذيرات، و`flutter test`.
- ⬜ `dart run build_runner build` بدون diff (الملفات المولّدة محدّثة).
- ⬜ بناء `flutter build apk --debug` بـ `env/dev.json`.
- ⬜ فحص أسرار (مفيش `google-services.json` ولا `key.properties` ولا `*.jks` في Git).

---

## 16) البناء والتوزيع

### 16.1 الإصدار

```bash
flutter build appbundle --release \
  --dart-define-from-file=env/prod.json \
  --obfuscate --split-debug-info=symbols/

# أو APK مباشر
flutter build apk --release --split-per-abi \
  --dart-define-from-file=env/prod.json \
  --obfuscate --split-debug-info=symbols/
```

- ⬜ توقيع الإصدار من `android/key.properties` (خارج Git)، وحفظ الـ keystore في مكان آمن (ضياعه = مفيش تحديثات لنفس التطبيق).
- ⬜ مسار `symbols/` يتحفظ لكل إصدار (لقراءة الـ stack traces بعد `--obfuscate`) وخارج Git.
- ⬜ `version: x.y.z+build` في `pubspec.yaml` بيزيد مع كل إصدار.

### 16.2 Firebase

- ⬜ إنشاء Firebase project وتطبيق أندرويد بـ `applicationId` النهائي (FD-25)، وتحميل `google-services.json` (**X-04**).
- ⬜ تفعيل FCM، وربط الـ service account بالـ Backend (`RASID_FCM_*`، مسؤولية Backend 2).
- ⬜ بدون Firebase في التطوير: `Firebase.initializeApp` داخل `try/catch` والتطبيق يكمل بدون Push.

### 16.3 التوزيع

- ⬜ **قرار مفتوح:** متجر (Google Play) أو APK مباشر؟ (Play بيحتاج حساب مطوّر وسياسة خصوصية منشورة وفورم Data Safety. APK المباشر بيحتاج تحذير «مصادر غير معروفة».) ده بيأثر كمان على رابط التحميل في «شارك التحذير» وصفحة الموقع الرئيسية.
- ⬜ مهما كان القرار: صفحة الخصوصية (F-17) لازم تكون منشورة ومطابقة لنص التطبيق (X-05).

### 16.4 فحص الإصدار (Smoke Tests على الـ APK/AAB)

|  | الفحص | المتوقع |
|---|---|---|
| ⬜ | تسجيل ثم دخول | توكنات صالحة والانتقال لـ `/scan` |
| ⬜ | فحص نص / رابط / صورة | نتيجة أو `Failed` برمز واضح خلال الحد |
| ⬜ | المشاركة من واتساب | F-06 بالمحتوى، ولا إرسال قبل «افحص» |
| ⬜ | الأحكام الأربعة (من الـ stub) | اللون والأيقونة والكلمة صح |
| ⬜ | إلغاء فحص وحذفه | «اتلغى»، واختفاؤه من السجل |
| ⬜ | بلاغ | نجاح، ويظهر في بلاغاتي |
| ⬜ | تنبيه جديد من الإدارة | Push يوصل ويفتح التفاصيل |
| ⬜ | مسح بياناتي | رجوع للدخول، والحساب القديم مش بيدخل |
| ⬜ | فصل الإنترنت | `OfflineBanner` وإعادة المحاولة |
| ⬜ | إعدادات الإصدار | HTTPS فقط، بدون logs، `allowBackup=false` |

---

## 17) الربط مع الفرق والقرارات المعلّقة

### 17.1 الربط

|  | الفريق | التطبيق بيستلم | التطبيق بيسلّم / محتاج |
|---|---|---|---|
| ⬜ | Backend | OpenAPI (`/swagger/v1`) + AI stub (`BE-T-004`) + أمثلة الردود (الملحق أ في الـ Spec) | `API_BASE_URL` وجهاز/دومين للاختبار (X-06) |
| ⬜ | DS | ملفات `stub-responses` وصياغة `summary`/`reasons` | ملاحظات على طول النصوص وشكل `confidence` |
| ⬜ | UX/UI | Figma + Tokens + الأيقونات + النصوص المعتمدة + الخط | قيود الـ Share Target واختلاف الـ Intent وإذن الإشعارات (قسم 12.3 في خطة الـ UX) |
| ⬜ | React | لا اعتماد مباشر | نفس الـ tokens والنصوص |

### 17.2 قرارات معلّقة تخص التطبيق

|  | القرار | بيعطّل / بيأثر على |
|---|---|---|
| ⬜ | **X-04** Firebase project وservice account | الـ Push |
| ⬜ | **X-05** نصوص الإفصاح والخصوصية والموافقة | F-03 · F-05 · F-11 · F-17 |
| ⬜ | **X-06** دومين وTLS | الاختبار على جهاز حقيقي وإصدار الإنتاج |
| ⬜ | **X-09** موعد التسليم | كل التقديرات |
| ⬜ | توزيع التطبيق (متجر أم APK) | الإصدار ورابط «شارك التحذير» |
| ⬜ | السجل بدون معاينة نص (يحتاج `CHG` أو تخزين محلي) | F-10 |
| ⬜ | مفيش `DELETE /api/devices` (إيقاف الإشعارات محلي بس) | F-15 |
| ⬜ | الكاميرا كمصدر صورة (P2) | F-05 |
| ⬜ | `FD-02` Riverpod مقابل Bloc، و`FD-21` الحد الأدنى للأندرويد، و`FD-25` اسم الحزمة | هيكل المشروع |
| ⬜ | صيغة الأرقام (عربية-هندية أو غربية) والخط العربي النهائي | `formatters.dart` والثيم |

### 17.3 تعريف الإنجاز للتطبيق

- ⬜ الفحص من **قائمة المشاركة في واتساب** يوصل لشاشة تأكيد ويتفحص، والصورة **ما بتتبعتش قبل «افحص»**.
- ⬜ تغطية: ضعف الإنترنت، ملف كبير، فشل المزود، `Unsure`، الإلغاء، انتهاء الجلسة.
- ⬜ بطاقة الحكم بلون + أيقونة + كلمة، وحجم الخط للكبار شغال بدون تكسير.
- ⬜ نصوص الإفصاح والخصوصية معتمدة (X-05).
- ⬜ لا ادعاء إن iOS جاهز.
- ⬜ مفيش محتوى ولا توكنات في أي log أو تخزين.
- ⬜ كل endpoint في قسم 6.4 له شاشة بتستهلكه (مطابق لقسم 7 في خطة الـ UX).
- ⬜ الاختبارات الآلية بتعدّي، ومصفوفة الأجهزة اتجربت، وفحص الإصدار (16.4) نجح.

---

## ملحق أ) مسودات كود أساسية

### `enums.dart` و`scan_result.dart`

```dart
// lib/shared/models/enums.dart
import 'package:json_annotation/json_annotation.dart';

@JsonEnum(alwaysCreate: true)
enum Verdict {
  @JsonValue('Safe') safe,
  @JsonValue('Suspicious') suspicious,
  @JsonValue('Dangerous') dangerous,
  @JsonValue('Unsure') unsure,
}

@JsonEnum(alwaysCreate: true)
enum ScanStatus {
  @JsonValue('Pending') pending,
  @JsonValue('Processing') processing,
  @JsonValue('Completed') completed,
  @JsonValue('Failed') failed,
  @JsonValue('Cancelled') cancelled;

  bool get isFinal => this == completed || this == failed || this == cancelled;
}

@JsonEnum(alwaysCreate: true)
enum InputType {
  @JsonValue('Text') text,
  @JsonValue('Link') link,
  @JsonValue('Image') image,
}

@JsonEnum(alwaysCreate: true)
enum Category {
  @JsonValue('Scam') scam,
  @JsonValue('Misinformation') misinformation,
  @JsonValue('Normal') normal,
}

@JsonEnum(alwaysCreate: true)
enum AgentStatus {
  @JsonValue('Pending') pending,
  @JsonValue('Running') running,
  @JsonValue('Succeeded') succeeded,
  @JsonValue('Failed') failed,
  @JsonValue('Skipped') skipped,
}

@JsonEnum(alwaysCreate: true)
enum SourceType {
  @JsonValue('ThreatFeed') threatFeed,
  @JsonValue('FactCheck') factCheck,
  @JsonValue('KnowledgeBase') knowledgeBase,
  @JsonValue('UserReports') userReports,
  @JsonValue('ModelAnalysis') modelAnalysis,
}
```

```dart
// lib/shared/models/scan_result.dart
@JsonSerializable(createToJson: false)
class ScanResult {
  const ScanResult({
    required this.id, required this.status, required this.inputType, required this.createdAt,
    this.verdict, this.category, this.confidence, this.summary,
    this.reasons = const [], this.sources = const [], this.extracted,
    required this.agents, this.error,
  });

  final String id;
  @JsonKey(unknownEnumValue: ScanStatus.processing) final ScanStatus status;   // المجهول ← Processing
  @JsonKey(unknownEnumValue: InputType.text) final InputType inputType;
  final DateTime createdAt;
  @JsonKey(unknownEnumValue: Verdict.unsure) final Verdict? verdict;            // المجهول ← Unsure (مش Safe)
  @JsonKey(unknownEnumValue: JsonKey.nullForUndefinedEnumValue) final Category? category;
  final double? confidence;
  final String? summary;
  @JsonKey(defaultValue: <String>[]) final List<String> reasons;
  @JsonKey(defaultValue: <Source>[]) final List<Source> sources;
  final Extracted? extracted;
  final Agents agents;
  final ScanError? error;

  factory ScanResult.fromJson(Map<String, dynamic> json) => _$ScanResultFromJson(json);
}
```

### `AuthInterceptor` (single-flight refresh)

```dart
class AuthInterceptor extends Interceptor {
  AuthInterceptor(this._store, this._dio, this._refreshDio, this._onExpired);
  final SecureStore _store;
  final Dio _dio;          // الـ Dio الرئيسي (لإعادة الطلب)
  final Dio _refreshDio;   // Dio منفصل بدون interceptor (للـ refresh)
  final void Function() _onExpired;
  Completer<bool>? _refreshing;

  static const _noAuth = {'/api/auth/login', '/api/auth/register', '/api/auth/refresh'};
  bool _skip(RequestOptions o) =>
      _noAuth.contains(o.path) || (o.method == 'GET' && o.path.startsWith('/api/alerts'));

  @override
  Future<void> onRequest(RequestOptions o, RequestInterceptorHandler h) async {
    if (!_skip(o)) {
      final t = await _store.accessToken;
      if (t != null) o.headers['Authorization'] = 'Bearer $t';
    }
    h.next(o);
  }

  @override
  Future<void> onError(DioException e, ErrorInterceptorHandler h) async {
    final o = e.requestOptions;
    if (e.response?.statusCode != 401 || _skip(o) || o.extra['retried'] == true) return h.next(e);
    if (!await _refreshOnce()) return h.next(e);
    try {
      o.extra['retried'] = true;
      o.headers['Authorization'] = 'Bearer ${await _store.accessToken}';
      h.resolve(await _dio.fetch(o));
    } on DioException catch (err) {
      h.next(err);
    }
  }

  Future<bool> _refreshOnce() async {
    final running = _refreshing;
    if (running != null) return running.future;
    final c = _refreshing = Completer<bool>();
    try {
      final rt = await _store.refreshToken;
      if (rt == null) { _onExpired(); c.complete(false); return false; }
      final res = await _refreshDio.post('/api/auth/refresh', data: {'refreshToken': rt});
      await _store.saveTokens(access: res.data['accessToken'] as String, refresh: res.data['refreshToken'] as String);
      c.complete(true);
      return true;
    } on DioException catch (e) {
      if (e.response?.statusCode == 401) _onExpired();   // فشل الشبكة لا يمسح الجلسة
      c.complete(false);
      return false;
    } finally {
      _refreshing = null;
    }
  }
}
```

### `redirect` في الـ Router

```dart
String? _redirect(Ref ref, GoRouterState s) {
  final auth = ref.read(authControllerProvider).valueOrNull;       // Unknown | Unauthenticated | Authenticated
  final seen = ref.read(settingsControllerProvider).onboardingSeen;
  final loc = s.matchedLocation;
  bool isPublic(String p) => const {'/login', '/register', '/onboarding', '/privacy'}.contains(p) || p.startsWith('/alerts/');

  if (auth == null || auth is Unknown) return loc == '/splash' ? null : '/splash';
  if (auth is Unauthenticated) {
    if (!seen && !isPublic(loc)) return '/onboarding';
    return isPublic(loc) ? null : '/login?from=${Uri.encodeComponent(s.uri.toString())}';
  }
  // مسجّل دخول
  if (const {'/splash', '/login', '/register', '/onboarding'}.contains(loc)) {
    return ref.read(sharedContentControllerProvider) != null ? '/share' : '/scan';
  }
  return null;
}
// وصول محتوى مشارَك جديد (التطبيق مفتوح): ref.listen(sharedContentControllerProvider, (_, next) { if (next != null) router.go('/share'); });
```

### إنشاء المشروع وإضافة الحزم

```bash
flutter create --org com.rasid --project-name rasid_app --platforms android rasid_app
cd rasid_app
flutter pub add flutter_riverpod go_router dio http_parser flutter_secure_storage shared_preferences \
  image_picker share_plus url_launcher connectivity_plus firebase_core firebase_messaging \
  intl flutter_svg package_info_plus json_annotation
flutter pub add --dev build_runner json_serializable flutter_lints mocktail
flutter pub add flutter_localizations --sdk=flutter
```

> الإصدارات بتتثبّت وقت الإنشاء بـ `flutter pub add`، وبتتراجع قبل الإصدار.

---

*نهاية المرجع.*
