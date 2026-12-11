# G1 — الهوية (Identity) | راصد Backend

> ملف افتتاح سيشن. ارفعه مع `G0-Foundation.md` (القواعد العامة) و`Rasid-Backend-Master-Spec.md` و`Rasid-Backend-Implementation-Reference.md`.
> **شرط البدء:** G0 كله متدمج (P1..P4) والـ CI أخضر.

## 1) هدف المجموعة

التسجيل والدخول والجلسات والأدوار: `Users` و`RefreshTokens` و`AuditLogs` (لازم هنا لأن كشف إعادة استخدام الـ refresh بيكتب `auth.refresh_reuse`)، مع JWT ومصفوفة الصلاحيات. يغطي `BE-T-010` (جزء الهوية) و`BE-T-011`.

بعد المجموعة دي: Flutter وReact يقدروا يسجلوا ويدخلوا ويجددوا الجلسة.

## 2) الـ ERD (اللي بيتبني في المجموعة دي)

```mermaid
erDiagram
    Users ||--o{ RefreshTokens : "has (Cascade)"
    Users {
        uniqueidentifier Id PK
        nvarchar256 Email UK "lowercase"
        nvarchar60 DisplayName
        nvarchar500 PasswordHash
        nvarchar20 Role "User|Reviewer|Admin"
        nvarchar20 Status "Active|Disabled"
        datetime2 CreatedAt
        datetime2 UpdatedAt "nullable"
    }
    RefreshTokens {
        uniqueidentifier Id PK
        uniqueidentifier UserId FK
        uniqueidentifier SessionId "index مع UserId"
        char64 TokenHash UK "SHA-256 hex"
        uniqueidentifier DeviceId "nullable, بدون FK"
        datetime2 CreatedAt
        datetime2 ExpiresAt "30 يوم"
        datetime2 RevokedAt "nullable"
        uniqueidentifier ReplacedById "nullable"
    }
    AuditLogs {
        uniqueidentifier Id PK
        uniqueidentifier ActorId "بدون FK عمدًا"
        nvarchar50 Action "index مع CreatedAt"
        nvarchar50 TargetType "nullable"
        nvarchar100 TargetId "nullable"
        datetime2 CreatedAt
    }
```

- `AuditLogs.ActorId` **بدون FK** (حذف المستخدم ما يكسرش الـ audit). ما فيش علاقة مرسومة بقصد.
- `RefreshTokens.DeviceId` مرجع اختياري لجهاز الـ Push، بدون FK (جدول `Devices` بييجي في G8).
- Check constraints: `Users.Role` و`Users.Status`.
- فهارس: `Users(Email)` فريد، `RefreshTokens(TokenHash)` فريد، `RefreshTokens(UserId, SessionId)`، `AuditLogs(Action, CreatedAt DESC)`.
- الـ Enums بتتخزن نصوص (`HasConversion<string>()`): `UserRole` و`UserStatus`.

## 3) الـ Endpoints

| Method | Route | الصلاحية | الرد |
|---|---|---|---|
| POST | `/api/auth/register` | عام | `201 { user, accessToken, refreshToken, expiresInSeconds }` — `409` لو الإيميل مكرر |
| POST | `/api/auth/login` | عام | `200` نفس الشكل — بيانات غلط = `401` برسالة موحدة |
| POST | `/api/auth/refresh` | عام | `200 { accessToken, refreshToken, expiresInSeconds }` مع تدوير |
| POST | `/api/auth/logout` | User | `204` يبطل الجلسة (ويحذف `deviceId` لما G8 يجي) |
| GET | `/api/auth/me` | User | `200 { id, email, role, createdAt }` |

`user` = `{ id, email, role, createdAt }`. `displayName` بيتخزن ومبيرجعش في ردود v1.

## 4) قواعد العمل

- التسجيل ذاتي ودوره `User` فقط. Reviewer/Admin بيتعينوا من Admin (G8).
- الإيميل lowercase والمقارنة غير حساسة للحالة. كلمة السر 8–64، فيها حرف ورقم. `displayName` 2–60.
- JWT: HS256، مفتاح ≥ 32 بايت، access 15 دقيقة، claims: `sub` و`role` و`sid` و`jti`. refresh: 256 bit عشوائي، 30 يوم، **بيتخزن SHA-256 منه بس**.
- الـ refresh بيدور في كل استخدام. رمز ملغي أو مستخدم قبل كده = `401` + إبطال **كل** جلسات المستخدم + `AuditLogs: auth.refresh_reuse`.
- Reviewer وAdmin منفصلين **بدون وراثة** (BD-70). مسارات الإدارة بتتحقق من الدور والحالة من DB (BD-73).
- الصلاحيات في مكان واحد: `Permissions`. غير المالك يشوف `404` مش `403`.
- أول Admin من `RASID_SEED_ADMIN_EMAIL/PASSWORD` لو مفيش Admin (تطوير/عرض). حسابات تجريبية في `Development` فقط.
- **مفيش** في v1: نسيت كلمة السر، تغيير كلمة السر، تأكيد بريد، تعديل ملف شخصي.
- الأخطاء بجسم العقد `{ code, message, details?, traceId? }`. ممنوع تسجيل كلمات سر أو رموز في أي log.

## 5) الأجزاء (كل جزء برانش + PR)

### P1 — Domain والـ Persistence
**برانش:** `feat/backend-g1-p1-persistence`
- Domain: `UserRole` و`UserStatus` و`User` و`RefreshToken` و`AuditLog`.
- Infrastructure: `AppDbContext` و`UserConfiguration` و`RefreshTokenConfiguration` و`AuditLogConfiguration`، و`IAppDbContext` و`IClock` في Application.
- أول Migration (`Initial`) + `SystemClock`.
- `SqlServerFixture` (Testcontainers.MsSql) في Integration tests.
- **اختبارات:** Domain (قواعد `User`/`RefreshToken`: انتهاء، إبطال)، Integration (الـ migration تتطبق على SQL فاضي، القيود والفهارس، فرادة الإيميل والـ TokenHash، cascade).
- **القبول:** الـ migration تتطبق من صفر في CI والاختبارات خضرا.

### P2 — عقود Application
**برانش:** `feat/backend-g1-p2-contracts`
- `JwtOptions` و`SeedOptions` و`ErrorCodes` (لو ناقصة) و`Permissions`.
- Interfaces: `ITokenService` و`IPasswordService` و`IAuthService` و`ICurrentUser` و`IAuditLogger`.
- DTOs: `RegisterRequest` و`LoginRequest` و`RefreshRequest` و`LogoutRequest` و`AuthResponse` و`TokenResponse` و`UserDto`.
- Validators: Register وLogin وRefresh وLogout، و`PasswordPolicy`.
- **اختبارات:** Validators (كل قاعدة بحالة ناجحة وفاشلة)، `PasswordPolicy`، مصفوفة `Permissions`.
- **القبول:** القواعد مطابقة لقسم 12 في Implementation Reference.

### P3 — خدمات الأمان (Infrastructure)
**برانش:** `feat/backend-g1-p3-security-services`
- `JwtTokenService` و`PasswordService`.
- **اختبارات:** claims الصحيحة، انتهاء 15 دقيقة، رفض مفتاح أقصر من 32 بايت، `Hash(token)` ثابت، hash/verify لكلمة السر.
- **القبول:** لا رمز ولا كلمة سر في أي log (اختبار sink).

### P4 — `AuthService` و`AuditLogger`
**برانش:** `feat/backend-g1-p4-auth-service`
- `AuthService` (register/login/refresh/logout/me) و`AuditLogger`.
- منطق: تدوير الرمز، كشف إعادة الاستخدام، إبطال الجلسات، رسالة موحدة عند الدخول الغلط.
- **اختبارات:** Unit بـ NSubstitute + Integration على SQL حقيقي: إيميل مكرر `409`، دخول غلط `401` برسالة واحدة، refresh عادي يدوّر، refresh برمز مستخدم قبل كده = `401` وكل الجلسات اتبطلت و`auth.refresh_reuse` اتسجل، logout يبطل الجلسة.
- **القبول:** كل سيناريوهات Auth في قسم 16 من Reference خضرا.

### P5 — الـ API والصلاحيات
**برانش:** `feat/backend-g1-p5-auth-api`
- `AuthController` و`CurrentUser` و`JwtExtensions` و`AuthorizationExtensions` و`DbRoleAuthorizationHandler` و`DbSeeder` (Admin الأول + حسابات Development).
- ربط كل ده في `Program.cs`.
- **اختبارات:** Integration: مسار كامل (register ← login ← me ← refresh ← logout)، `401` بدون توكن، مصفوفة صلاحيات أولية (endpoints G1 × الأدوار)، الـ seed ما يشتغلش في Production.
- **القبول:** Swagger فيه الخمس endpoints بأمثلة، والـ CI أخضر.

## 6) معيار إقفال G1

- [ ] P1..P5 متدمجين و CI أخضر.
- [ ] Swagger بيعرض endpoints الـ Auth بأمثلة مطابقة للملحق أ.
- [ ] المربعات في Implementation Reference اتحدّثت (قسم 1 و6.1 و7 و9.1).
- [ ] ملف ملاحظات للواجهات: إدارة الـ 401 (حاول refresh مرة وبعدها ارجع للدخول).

## 7) نص الافتتاح

```text
أنا مكمل شغل مشروع راصد (Backend). المجموعة: G1 — الهوية.
الريبو: Ali-Ahmed-Farag/Rasid، الشغل في backend/، على Windows PowerShell و.NET 8.
الملفات المرفقة: G1-Identity.md وG0-Foundation.md (القواعد العامة) والـ Master Spec والـ Implementation Reference.
G0 اتقفل. احنا حاليًا في الجزء: <P?>. الحالة: <خلص / محتاج مراجعة / فيه خطأ في الـ build>.
اشتغل خطوة خطوة: ملفات كاملة drop-in، وأنا هبعتلك output الـ build بعد كل خطوة.
```
