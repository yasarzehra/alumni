# 🏛️ İstanbul Üniversitesi Mezun Bilgi & Kariyer Ağı Platformu (İÜ Alumni)

1453'ten günümüze uzanan asırlık birikimiyle **İstanbul Üniversitesi** mezunlarını, öğrencilerini, akademisyenlerini ve iş dünyasını birbirine bağlayan kurumsal web ve API platformu.

> 📚 **Hızlı Dokümantasyon Bağlantıları (Quick Documentation Anchors):**  
> [🌐 **Canlı Site (Live)**](https://iu-alumni-platform.onrender.com) &nbsp;|&nbsp; [🚀 **Live Bilgileri (`#live`)**](#live) &nbsp;|&nbsp; [🎨 **Kurumsal Marka Rehberi (`brand.md`)**](brand.md) &nbsp;|&nbsp; [📐 **Tasarım Sistemi Spesifikasyonu (`DESIGN.md`)**](DESIGN.md) &nbsp;|&nbsp; [🗄️ **Veritabanı Mimarisi (`ddd.md`)**](ddd.md) &nbsp;|&nbsp; [⚡ **Swagger API Dokümantasyonu**](https://iu-alumni-platform.onrender.com/api/swagger)

---

## 📌 1. Proje Özeti & Misyon

**İstanbul Üniversitesi Mezunlar Platformu**, yarım milyonu aşkın mezun kitlesi ile geleceğin liderleri olan üniversite öğrencileri arasındaki profesyonel ve akademik bağı kurar.

Platform; Hukuk, Tıp (Çapa), İktisat, Siyasal Bilgiler, İletişim, Edebiyat, Fen ve Mühendislik gibi öncü fakültelerin mezunlarını merkezi bir rehberde toplar; staj ve iş imkanları sunar, mentorluk köprüleri kurar.

> 🏛️ **Kurumsal Kimlik & Tasarım Sistemi Standartları:**
> - 🎨 **[İÜ Marka Rehberi (brand.md)](brand.md):** Üniversitenin resmi renk paleti (İÜ Bordo `#881337` & Kurumsal Altın `#d97706`), Beyazıt yerleşkesi sembolleri, misyon ve logo kullanım kuralları.
> - 📐 **[Tasarım Sistemi Spesifikasyonu (DESIGN.md)](DESIGN.md):** Refero Styles (MasterClass, Syllabus, Genway) ve VoltAgent standartlarında Tri-Font tipografi mimarisi (`Cinzel`, `Plus Jakarta Sans`, `JetBrains Mono`), CSS değişkenleri ve arayüz bileşenleri.

### Temel Yetenekler & Özellikler:
- **Doğrulanmış İÜ Mezun Profilleri:** Fakülte, bölüm, mezuniyet yılı, sektör, unvan ve LinkedIn entegrasyonu.
- **Kariyer & Staj İlan Panosu:** İÜ mezunlarının çalıştığı ve yönettiği kurumlardan öğrencilere doğrudan iş ilanları.
- **Mezun - Öğrenci Mentorluk Ağı:** Deneyimli mezunlar ile kariyer yolculuğunun başındaki öğrenciler arasında doğrudan mentorluk.
- **Rektörlük & Fakülte Etkinlikleri:** Mezun buluşmaları, akademik seminerler ve kariyer zirveleri.
- **Rol Tabanlı Yetkilendirme (RBAC):** Öğrenci, Doğrulanmış Mezun, Koordinatör ve Sistem Yöneticisi erişim seviyeleri.

---

## 🔐 2. Authentication & Authorization
- **Kayıt (Register):** `POST /api/register` – JSON gövde `{ "email": "...", "password": "..." }`. Şifre PBKDF2 ile hashlenir, yeni kullanıcı `role` = `student`, `status` = `pending` olur.
- **Giriş (Login):** `POST /api/login` – aynı format. Başarılı oturumda `Set-Cookie: iu_session=...` ile imzalı oturum çerezi gönderilir.
- **Oturum Yönetimi:** `middlewares/session_middleware.SessionManager` çerezi doğrular, `request.current_user` nesnesi oluşturur.
- **Rol‑Bazlı Erişim (RBAC):** `middlewares.auth_middleware.AuthMiddleware` `PROTECTED_WEB_RULES` ve `API_RBAC_RULES` içinde tanımlıdır.
  - `admin` → `/admin/*` ve yönetim API’leri.
  - `coordinator` → `/coordinator/*` ve ilgili panel.
  - `alumni` / `student` → ilan oluşturma ve başvuru rotaları.
- **Çıkış (Logout):** `POST /api/logout` – çerez silinir.
- **Kod Referansları:**
  - `middlewares/auth_middleware.py` – erişim kontrol kuralları.
  - `controllers/auth_controller.py` – oturum oluşturma ve sonlandırma.
  - `views/layout.py` – navigation’da rol‑tabanlı menü öğeleri.

---

## 🛠️ 3. Architectural Choices & Technical Decisions

### Backend: PHP
- **Why Chosen:**
  - **Native Web Foundation:** PHP is engineered explicitly for the web request-response lifecycle, eliminating heavy runtime overhead for standard API and server-rendered workflows.
  - **Ecosystem & Speed to Delivery:** Robust package ecosystem (via Composer) provides production-ready libraries for authentication, ORM/DB abstraction, and routing without rebuilding boilerplate.
  - **Maintainability & Typing:** Modern PHP (8.x+) introduces strict typing, attributes, union types, and JIT compilation, drastically elevating type-safety and developer ergonomics.
- **Weakness / Architectural Trade-off:**
  - **Concurrency Limitations:** PHP operates on a shared-nothing, single-threaded execution model per request. Running long-polling, background workers, or real-time WebSockets requires external event loops (e.g., Swoole, RoadRunner) or task queues (Redis/Worker).
  - **Design Hygiene:** Its forgiving legacy syntax makes codebases vulnerable to spaghetti patterns if strict architectural patterns (such as MVC/clean architecture) are not rigorously enforced.

### Database: MySQL
- **Why Chosen:**
  - **Relational Integrity (ACID):** Alumni, departments, graduation cohorts, mentorship requests, and security logs are inherently relational. MySQL provides strict foreign key constraints and transactional integrity.
  - **Native Synergy with PHP:** PDO and MySQL drivers offer mature, zero-configuration connection pooling and query optimization.
  - **Reliable Indexing:** B-Tree and Composite indexing ensure microsecond lookup times for complex filters (e.g., filtering alumni by `faculty_id`, `graduation_year`, and `city`).
- **Weakness / Architectural Trade-off:**
  - **Analytical Query Overhead:** Lacks the rich out-of-the-box analytical indexing, window function flexibility, and specialized JSON operations available in PostgreSQL.
  - **Scaling Bottlenecks:** Horizontal scaling (sharding) is non-trivial compared to NoSQL alternatives and requires third-party orchestration tools at massive scale.

### AI Assistant: Antigravity
- **Role in Engineering:**
  - Generating boilerplates for MVC routing controllers and database migrations.
  - Assisting in automated unit/integration test generation.
  - Refactoring raw SQL into parameterized, injection-safe prepared statements.
  - Maintaining up-to-date API and deployment documentation.


---

## 🗄️ 4. Data Design & Database Schema

> 📖 **Full Specification:** For complete Entity-Relationship Diagrams (ERD), full data dictionary, column types, indexing heuristics, and 3NF normalization analysis, see the dedicated **[Data Design Documentation (ddd.md)](ddd.md)**.

### Core Relational Schema Overview

```text
users (id, email, password_hash, role, status, created_at)
  ├── profiles (id, user_id, first_name, last_name, bio, avatar_url)
  │     ├── alumni_details (id, profile_id, graduation_year, department_id, current_company, title)
  │     └── student_details (id, profile_id, student_number, current_semester)
  ├── announcements (id, author_id, title, content, category, status, created_at)
  ├── events (id, title, description, event_date, location, created_by)
  │     └── event_attendees (id, event_id, user_id, rsvp_status)
  ├── job_posts (id, alumni_id, title, company_name, description, application_url, created_at)
  └── mentorship_requests (id, student_id, alumni_id, message, status, updated_at)

departments (id, faculty_name, department_name, code)
```

The data layer is engineered to transition from in-memory prototypes to production-grade persistent MySQL/PostgreSQL storage backed by named Docker volumes (solving the transient data loss demonstrated in *The Forgetting Test*). For detailed table constraints and Mermaid ERD visualizer, refer to **[ddd.md](ddd.md)**.


---

## 🏛️ 5. MVC Architecture Overview

The Alumni platform follows the **Model-View-Controller (MVC)** architectural pattern to maintain strict separation of concerns, high maintainability, testability, and clean code organization.

```text
       HTTP Request
Client -------------> [Router / Front Controller] (public/index.php or server.py)
                              |
                              v
                       [ Controller ] <---- Input validation, routing & orchestration
                         /          \
                        /            \
                       v              v
                  [ Model ]        [ View ]
             (Data & DB Queries)  (HTML Templates / JSON Serializers)
                       \              /
                        \            /
                         v          v
                       HTTP Response (JSON / HTML)
Client <----------------------'
```

### Core Components & Responsibilities

| Component | Responsibility | Project Implementation |
| :--- | :--- | :--- |
| **Model** (`M`) | Encapsulates business logic, data rules, entity representations, and database access layers. Ensures data validation and transactional consistency. | `User.php`, `Profile.php`, `JobPost.php`, `Event.php` (In-memory: `users_db`) |
| **View** (`V`) | Manages the presentation layer. Formats and renders output for end users, serving either responsive HTML pages or standardized JSON API responses. | `index.html`, `about.html`, `JsonResponse.php`, Swagger UI template |
| **Controller** (`C`) | Acts as the orchestrator. Receives HTTP requests (`GET`, `POST`, `PUT`, `PATCH`, `DELETE`), validates input, calls Model methods, and returns Views. | `UserController.php`, `AuthController.php`, `SimpleHandler` in `server.py` |

---

## 🧱 6. Application Layers (Katmanlı Mimari)

Platform, sorumlulukların net biçimde ayrılması (*Separation of Concerns*), test edilebilirlik ve sürdürülebilirlik için **çok katmanlı mimari (Layered Architecture)** ile yapılandırılmıştır. Her katman yalnızca bir alt katmanla iletişim kurar ve kendi sorumluluk alanı dışına çıkmaz.

```text
┌──────────────────────────────────────────────────────────────────────────────┐
│  1. Presentation / View Layer        (views/, static/, index.html, JSON)    │
│     • Dinamik rol-tabanlı navigasyon (views/layout.py), HTML & JSON yanıtlar │
├──────────────────────────────────────────────────────────────────────────────┤
│  2. Entrypoint & Routing Layer       (server.py, routes/router.py, web/api)  │
│     • HTTP isteklerini doğrudan & iç içe (nested) rotalara yönlendirme       │
├──────────────────────────────────────────────────────────────────────────────┤
│  3. Middleware & Security Layer      (middlewares/)                          │
│     • Logger, SessionManager, AuthMiddleware (RBAC), 404 & 5xx Guardians     │
├──────────────────────────────────────────────────────────────────────────────┤
│  4. Controller / Application Layer   (controllers/)                          │
│     • Girdi doğrulama, iş akışı orkestrasyonu, Web & REST API yanıt üretimi │
├──────────────────────────────────────────────────────────────────────────────┤
│  5. Service & Outbound Layer         (services/ [Outbound: Mailing, etc.])   │
│     • Harici servis çağrıları (SMTP Mailing, bildirimler, harici API'ler)    │
├──────────────────────────────────────────────────────────────────────────────┤
│  6. Domain / Model Layer             (models/)                               │
│     • İş kuralları, şifre hashleme (PBKDF2), CRUD & ilişkisel veri erişimi   │
├──────────────────────────────────────────────────────────────────────────────┤
│  7. Persistence / Database Layer     (database/, migrations/, seeders/)      │
│     • SQLite (geliştirme) & MySQL (production), parametreli SQL sorguları    │
└──────────────────────────────────────────────────────────────────────────────┘
```

### Katman Sorumlulukları & Proje Eşleşmesi

| Katman (Layer) | Temel Sorumluluk | Proje Dosyaları | Bağımlılık Kuralı |
| :--- | :--- | :--- | :--- |
| **1. Presentation / View Layer** | Kullanıcı arayüzü (HTML şablonları, dinamik rol-tabanlı menü, form bileşenleri) ve standart JSON API çıktılarının oluşturulması. | `views/layout.py`, `views/admin_view.py`, `views/user_profile_view.py`, `views/job_view.py`, `views/application_view.py`, `views/announcement_view.py` | Doğrudan veritabanına erişmez; yalnızca Controller'dan aldığı veriyi render eder. |
| **2. Routing Layer** | Gelen HTTP metod (`GET`, `POST`, `PUT`, `PATCH`, `DELETE`) ve URL desenlerini (`/jobs/{id}/apply`, `/api/users/{id}/jobs`, `/admin/*`) ilgili Controller aksiyonlarına bağlar. | `server.py`, `routes/router.py`, `routes/web.py`, `routes/api.py` | İş mantığı içermez; yalnızca rota eşleştirmesi yapar. |
| **3. Middleware Layer** | İstek/yanıt yaşam döngüsündeki kesişen (*cross-cutting*) görevleri yönetir: oturum doğrulama, RBAC yetki kontrolü, loglama ve 404/5xx hata yakalama. | `middlewares/session_middleware.py`, `middlewares/auth_middleware.py`, `middlewares/logger_middleware.py`, `middlewares/not_found_guardian_middleware.py`, `middlewares/server_error_guardian_middleware.py` | Controller'dan önce çalışır; yetkisiz veya hatalı istekleri erken aşamada engeller. |
| **4. Controller Layer** | HTTP isteğinden parametre/gövde verisini alır, doğrulama yapar, gerekli Model ve Service katmanlarını çağırır ve View veya JSON yanıtı döndürür. | `controllers/auth_controller.py`, `controllers/admin_controller.py`, `controllers/user_profile_controller.py`, `controllers/job_controller.py`, `controllers/application_controller.py`, `controllers/api_*_controller.py` | SQL sorgusu yazmaz; veri işlemleri için Model, dış işlemler için Service katmanını kullanır. |
| **5. Service & Outbound Layer** | Birden fazla modeli ilgilendiren karmaşık iş süreçlerini ve harici (*outbound*) servis iletişimlerini (e-posta gönderimi, bulut medya depolama) soyutlar. | `services/mail_service.py`, `services/cloudinary_service.py` | Controller ve Model katmanlarını harici sağlayıcı detaylarından (SMTP / Cloudinary API) izole eder. |
| **6. Model / Data Access Layer** | Varlık (*entity*) temsilleri, alan doğrulamaları, ilişkisel sorgular ve güvenli parametreli CRUD işlemlerini kapsüller. | `models/user.py`, `models/job_posting.py`, `models/job_application.py`, `models/announcement.py` | HTTP isteği veya HTML görünümü hakkında bilgi sahibi değildir. |
| **7. Persistence / Database Layer** | Bağlantı havuzu/yönetimi, şema göçleri (*migrations*), fabrika verileri (*factories*) ve başlangıç tohumlaması (*seeders*). | `database/connection.py`, `database/migrations/`, `database/factories/`, `database/seeders/`, `migrate.py`, `seed.py` | En alt katmandır; üst katmanlara bağımlılığı yoktur. |

### Örnek İstek Akışı (End-to-End Request Lifecycle)
Örneğin bir öğrencinin `POST /jobs/42/apply` adresine iş başvurusu göndermesi:
1. **Routing Layer (`routes/web.py`)** → URL ve metodu eşleştirir.
2. **Middleware Layer (`AuthMiddleware` & `SessionManager`)** → `iu_session` çerezini doğrular, rolün `student` / `alumni` / `admin` olduğunu onaylar.
3. **Controller Layer (`ApplicationController.submit_application`)** → Başvuru form alanlarını doğrular.
4. **Model Layer (`JobApplication.create`)** → Parametreli SQL ile veritabanına kaydı yazar.
5. **Outbound Service Layer (`MailService`)** → Başvuru sahibine onay e-postası, ilan sahibine yeni başvuru bildirimi gönderir.
6. **Presentation Layer (`View` / Redirect)** → Kullanıcıya güncel başvuru durumunu gösterir ve **`LoggerMiddleware`** işlem süresini loglar.

---

## 📂 7. Directory, Folder & File Structure

```text
alumni/
├── docker/                             # Multi-container service definitions
│   ├── nginx/
│   │   └── default.conf                # Nginx reverse proxy & virtual host configuration
│   ├── php/
│   │   └── local.ini                   # PHP runtime configuration overrides
│   └── mysql/
│       └── init.sql                    # Database initialization scripts and seed schemas
├── public/                             # Public web root (directly exposed to web server)
│   ├── index.php                       # Front controller & single application entry point
│   ├── css/                            # Global stylesheets and design tokens
│   ├── js/                             # Client-side JavaScript interactions
│   └── assets/                         # Static media assets (logos, icons, illustrations)
├── src/                                # Core application source code (MVC structure)
│   ├── Config/                         # Configuration and environment loaders
│   │   ├── Database.php                # Database connection manager (PDO with connection pooling)
│   │   └── App.php                     # Application settings and environment variables
│   ├── Controllers/                    # HTTP Request Handlers (Controller Layer)
│   │   ├── BaseController.php          # Shared controller abstractions (JSON response, status codes)
│   │   ├── AuthController.php          # Login, registration, token issuance, logout
│   │   ├── UserController.php          # User profile management and CRUD operations
│   │   ├── JobController.php           # Job & internship postings
│   │   └── EventController.php         # Event creation, RSVPs, and attendee listing
│   ├── Models/                         # Business Logic & Database Layer (Model Layer)
│   │   ├── BaseModel.php               # Base model with shared query builders and CRUD helpers
│   │   ├── User.php                    # User identity, authentication, and role checking
│   │   ├── Profile.php                 # Extended profile, alumni details, student data
│   │   ├── JobPost.php                 # Job vacancies and application relationships
│   │   └── Event.php                   # Event scheduling and attendee mappings
│   ├── Views/                          # Presentation Layer (View Layer)
│   │   ├── layouts/                    # Shared layout templates (header, footer, navigation)
│   │   │   ├── main.php                # Main HTML layout wrapper
│   │   │   └── auth.php                # Authentication pages layout
│   │   ├── pages/                      # Specific view templates
│   │   │   ├── home.php                # Landing page view
│   │   │   ├── about.php               # About platform view
│   │   │   ├── users/                  # User directory and profile detail views
│   │   │   └── jobs/                   # Job board views
│   │   └── responses/                  # API response serializers (JSON payload formatters)
│   │       └── JsonResponse.php        # Standardized JSON response envelope
│   ├── Routes/                         # Routing definitions and dispatchers
│   │   ├── api.php                     # RESTful API route declarations (/api/*)
│   │   └── web.php                     # Web browser route declarations (/, /about, etc.)
│   └── Middleware/                     # Request lifecycle filters
│       ├── AuthMiddleware.php          # Authentication verification (session / JWT)
│       ├── RoleMiddleware.php          # Role-based access control (RBAC) guard
│       └── CorsMiddleware.php          # Cross-Origin Resource Sharing headers
├── index.html                          # Prototype landing page (Temporary Main Page)
├── about.html                          # Prototype about page (Temporary About Page)
├── 404.html                            # Generic responsive 404 Error page (404 Guardian)
├── server.py                           # Development HTTP server with full middleware stack
├── main.py                             # In-memory RESTful CRUD API & Swagger specification
├── migrate.py                          # Database migration runner (UP / DOWN)
├── seed.py                             # Database seeder runner with CLI arguments
├── postman_invalid_requests_collection.json # Automated test collection for Postman CLI
├── middlewares/                        # Server Middleware Pipeline
│   ├── __init__.py                     # Middleware bundle export
│   ├── logger_middleware.py            # Terminal lifecycle logger & 4xx/5xx file logger
│   ├── not_found_guardian_middleware.py# 404 Guardian with reason & route suggestions
│   └── server_error_guardian_middleware.py # 5xx Guardian with incident ID & error log
├── logs/                               # Runtime error logs (Git-ignored)
│   └── error.log                       # Persistent error log for 4xx and 5xx incidents
├── tests/                              # Automated integration tests
│   └── test_invalid_requests.py        # Python suite for negative and boundary testing
├── docker-compose.yml                  # Multi-container orchestration (PHP-FPM, Nginx, MySQL)
├── Dockerfile                          # Application runtime container recipe
├── .gitignore                          # Git file exclusion rules
├── brand.md                            # Brand Guidelines, Color System & Design Tokens
├── DESIGN.md                           # AI-Agent Design System Specification (Refero / VoltAgent standard)
├── ddd.md                              # Data Design Documentation (ERD, Schema, Indexing)
└── README.md                           # Project documentation & architectural blueprints
```

### Detailed Breakdown of Directories & Roles

1. **`public/` (Web Document Root)**
   - The only directory exposed to the public internet by the web server (Nginx/Apache).
   - Houses the **Front Controller** (`index.php`), which intercepts all incoming requests, bootstraps the environment, applies middleware, and routes to appropriate controllers.

2. **`src/Controllers/` (Controller Layer)**
   - Acts as the orchestrator of application workflows.
   - Extracts payload data from requests (`GET`, `POST`, `PUT`, `PATCH`, `DELETE`), validates input, calls Model methods, and formats outgoing responses.

3. **`src/Models/` (Model Layer)**
   - Encapsulates database tables, relationships, and business integrity rules.
   - Interacts with MySQL through PDO prepared statements to guard against SQL injection, managing operations across `users`, `profiles`, `events`, and `job_posts`.

4. **`src/Views/` (View Layer)**
   - Strictly reserved for rendering presentation logic.
   - Separates HTML templates for web visitors from standardized JSON API responses consumed by mobile clients, Postman, or third-party integrations.

5. **`src/Config/` & `src/Middleware/` (Infrastructure & Security)**
   - Houses database connection pools, environment configurations, and security filters (JWT verification, RBAC permissions, and CORS).

6. **`docker/` (Containerization Environment)**
   - Defines reproducible isolated runtimes for PHP-FPM, Nginx, and MySQL, ensuring zero configuration discrepancies between development and production.


---

## 🚀 8. Quick Start & Running the Project

### Option A: Local Python Prototype Server (Current Development Server)
```bash
# Run the threaded HTTP server (port 80 / 8000 fallback)
python server.py

# Available Endpoints:
# - GET    /                           -> Main landing page (index.html)
# - GET    /about                      -> About page (about.html)
# - GET    /404                        -> Generic 404 Error page (404.html)
# - GET    /users                      -> Web Alumni Directory (HTML)
# - GET    /jobs                       -> Web Career Board (HTML)
# - GET    /applications               -> Web Applications Portal (HTML)
# - GET    /announcements              -> Web Announcements Board (HTML)
# - GET    /api/health                 -> JSON health status
# - GET    /api/swagger                -> Interactive Swagger UI documentation
# - GET    /api/users                  -> List all users (JSON)
# - POST   /api/users                  -> Create new user (JSON)
# - GET    /api/jobs                   -> List all job postings (JSON)
# - POST   /api/jobs                   -> Publish new job opportunity (JSON)
# - GET    /api/applications           -> List job applications (JSON)
# - POST   /api/applications           -> Submit candidate application (JSON)
# - GET    /api/users/{id}/jobs        -> Nested: Jobs by user
# - GET    /api/jobs/{id}/applications -> Nested: Applications for job
```


---

## 🛡️ 9. Middleware Architecture & Error Guardians

The server incorporates an enterprise middleware pipeline ensuring observability, resilient error isolation, and developer-friendly debugging:

### 1. Logger Middleware (`LoggerMiddleware`)
Logs every incoming request and response in real-time to the terminal in standardized format:
```text
time 10:20:30  method POST    route /api/users      res. type 201    duration 18ms
```
- Tracks microsecond execution duration using `time.perf_counter()`.
- Captures status codes across all HTTP verbs (`GET`, `POST`, `PUT`, `PATCH`, `DELETE`, `OPTIONS`).
- Automatically logs all `4xx` and `5xx` errors to `logs/error.log`.

### 2. 404 Guardian Middleware (`NotFoundGuardianMiddleware`)
Provides structured diagnostics for unregistered routes and invalid endpoints:
- Returns formatted JSON explaining the **exact root cause (`reason`)** for API calls:
  ```json
  {
    "success": false,
    "status": 404,
    "error": "NotFound",
    "reason": "'/api/unknown' adresi sunucu rotalarında bulunamadı.",
    "path": "/api/unknown",
    "method": "GET",
    "details": {
      "suggestion": ["/api/swagger", "/api/users", "/api/jobs"]
    }
  }
  ```
- Renders the generic responsive [`404.html`](404.html) page for web browser requests with quick-navigation pills.

### 3. 5xx Guardian Middleware (`ServerErrorGuardianMiddleware`)
Isolates uncaught exceptions, preventing server downtime and masking infrastructure leaks:
- Generates a unique **Incident Correlation ID** (`ERR-XXXXXXXX`) for every 500 error.
- Full tracebacks and diagnostic information are recorded directly into **`logs/error.log`**.
- Clients receive a secure, structured error payload with their `incident_id` for administrative support.

### 4. Automated Postman Test Suite
All negative, boundary, and error handling behaviors are verified through an automated Postman collection:
```bash
# Run automated negative tests with Postman CLI
postman collection run postman_invalid_requests_collection.json
# Result: 11 Requests, 18 Assertions (100% Passed)
```

---

## 📤 10. Outbound & External Services (Dış Servisler & Mailing)

Platformun çekirdek uygulama sınırları dışında kalan iletişimleri **Outbound Services (Dış Servisler)** katmanı üzerinden soyutlanır. Böylece iş mantığı harici sağlayıcılara (SMTP sunucuları, API servisleri) doğrudan bağımlı olmaz ve geliştirme/test ortamlarında kolayca değiştirilebilir (*provider-agnostic*).

### 📧 Mailing Service (E-posta Gönderim Servisi)

Platformun birincil dış servisi olan **Mailing Servisi**, kullanıcı yaşam döngüsü ve kariyer etkileşimleri boyunca otomatik işlemsel (*transactional*) e-postalar gönderir.

#### Mimari Tasarım & Sağlayıcı Desteği
```text
Controller / Event Trigger
        │
        ▼
[ MailService (Interface / Adapter) ]
   ├── Development / Test  ──► Mailtrap SMTP / Local Console & File Logger
   └── Production          ──► Kurumsal SMTP (@istanbul.edu.tr) veya Transactional API
                               (Resend / SendGrid / Brevo / Mailgun)
```

#### Desteklenen / Planlanan E-posta Akışları (Email Workflows)

| Tetikleyici Olay (Trigger) | İlgili Rota / Aksiyon | Alıcı (Recipient) | E-posta İçeriği |
| :--- | :--- | :--- | :--- |
| **Yeni Kayıt (Welcome & Verification)** | `POST /register`, `POST /api/register` | Yeni Kullanıcı (`student` / `alumni`) | Hoş geldin mesajı ve hesap/e-posta doğrulama bağlantısı (`status: pending`). |
| **Admin Hesap Onayı & Rol Ataması** | `POST /admin/users/{id}/update` | Onaylanan Kullanıcı | Hesabın aktifleştirildiği (`status: active`) ve atanan rol (`alumni`, `coordinator`) bilgisi. |
| **İş / Staj Başvurusu** | `POST /jobs/{job_id}/apply` | Başvuran + İlan Sahibi Mezun | Adaya başvuru alındı teyidi; ilan sahibine yeni aday bildirimi. |
| **Mentorluk Talebi & Yanıtı** | Mentorluk Modülü | Mezun / Öğrenci | Yeni mentorluk talebi bildirimi ve kabul/red durum güncellemesi. |
| **Duyuru & Etkinlik Bildirimi** | `POST /announcements` | İlgili Fakülte / Tüm Mezunlar | Rektörlük/Fakülte duyuruları ve yaklaşan mezun buluşması hatırlatmaları. |
| **Şifre Sıfırlama (Password Reset)** | Auth Akışı | İlgili Kullanıcı | Süre kısıtlı, tek kullanımlık güvenli şifre sıfırlama linki. |

#### Ortam Değişkenleri (`.env` Mailing Konfigürasyonu)
```env
# Outbound Mailing Service Configuration
MAIL_MAILER=smtp                 # smtp | log | resend | sendgrid
MAIL_HOST=sandbox.smtp.mailtrap.io
MAIL_PORT=587
MAIL_USERNAME=your_smtp_username
MAIL_PASSWORD=your_smtp_password
MAIL_ENCRYPTION=tls              # tls | ssl | none
MAIL_FROM_ADDRESS=noreply@alumni.istanbul.edu.tr
MAIL_FROM_NAME="İstanbul Üniversitesi Mezunlar Platformu"
```

#### Güvenilirlik & Güvenlik İlkeleri
- **Asenkron / Bloklamayan Gönderim:** E-posta teslimatı HTTP yanıt süresini uzatmayacak şekilde kuyruk/arka plan işçisi (*background worker / thread*) uyumlu tasarlanır.
- **Hata İzolasyonu & Loglama:** SMTP bağlantı hataları veya teslimat başarısızlıkları kullanıcı akışını çökertmeden yakalanır ve `logs/error.log` dosyasına kaydedilir.
- **Ortam Güvenliği:** Yerel geliştirmede (`APP_ENV=local`) gerçek kullanıcılara yanlışlıkla e-posta gitmemesi için `MAIL_MAILER=log` veya **Mailtrap** sandbox kullanılır.
- **Şablon Standardı:** Tüm e-postalar İÜ kurumsal kimliğine (`brand.md` — Bordo `#881337` & Altın `#d97706`) uygun HTML + düz metin (*plain-text fallback*) olarak hazırlanır ve üretimde **SPF / DKIM / DMARC** kayıtlarıyla doğrulanır.

### ☁️ Cloudinary Media & Object Storage Service (Aktif 2. Dış Servis)

Platform, kullanıcı profil fotoğrafları (avatar) ve kurumsal görsellerin bulutta saklanması ve CDN üzerinden hızlı sunulması için **Cloudinary Signed Upload REST API** entegrasyonunu (`services/cloudinary_service.py`) kullanır.

- **Profil Fotoğrafı Yükleme (`/profile` & `POST /profile/avatar` & `POST /api/profile/avatar`):** Kullanıcılar bilgisayarlarından görsel yükleyebilir; dosya SHA-1 imzalı istekle Cloudinary'ye gönderilir, otomatik **256×256 (`c_fill,g_auto,q_auto,f_auto`)** CDN URL'sine dönüştürülüp `profiles.avatar_url` sütununa kaydedilir.
- **Admin Paneli Medya Testi (`/admin/storage-test`):** Yöneticiler aktif Cloudinary yapılandırmasını görüntüleyebilir, tek tıkla örnek kampüs görseli veya özel görsel yükleyip canlı CDN bağlantısını doğrulayabilir.
- **Ortam Değişkenleri (`.env`):**
  ```env
  CLOUDINARY_CLOUD_NAME=your_cloud_name
  CLOUDINARY_API_KEY=your_api_key
  CLOUDINARY_API_SECRET=your_api_secret
  CLOUDINARY_FOLDER=iu_alumni
  ```

### 🌐 Diğer Dış Servisler (Other Outbound Integrations)

| Dış Servis | Kullanım Amacı | Durum / Yaklaşım |
| :--- | :--- | :--- |
| **Mailtrap / SMTP Mailing** | Kayıt hoş geldin e-postası, şifre sıfırlama (`/forgot-password` → `/reset-password`), başvuru/rol bildirimleri, Admin Mail Test (`/admin/mail-test`). | **Aktif** (`services/mail_service.py`) |
| **Cloudinary Object Storage & CDN** | Profil fotoğrafı (avatar) yükleme (`/profile/avatar`), otomatik boyutlandırma/CDN sunumu, Admin Medya Test (`/admin/storage-test`). | **Aktif** (`services/cloudinary_service.py`) |
| **LinkedIn Profil Entegrasyonu** | Mezunların güncel şirket, unvan ve profesyonel profil bağlantılarının sergilenmesi. | Profil alanlarında aktif; OAuth profil senkronizasyonu için genişletilebilir. |
| **Gözlemlenebilirlik & Hata İzleme** | `4xx` / `5xx` olaylarının `ERR-XXXXXXXX` korelasyon kimliğiyle takibi. | Yerel `logs/error.log` aktif; üretimde Sentry / harici log toplayıcıya aktarılabilir. |

---

## 📦 11. Production Deployment & Containers

### Option A: Free Cloud Deployment (`Render.com` + `TiDB Cloud` + `render.yaml`)
`docker-compose.yml` içindeki çoklu servis mimarisi, ücretsiz bulut ortamına taşınmak üzere **`render.yaml` (Render Blueprint)** ve **TiDB Cloud Serverless MySQL** ikilisine dönüştürülmüştür:

```text
GitHub (yasarzehra/alumni)
   │  (render.yaml Blueprint + Dockerfile)
   ▼
Render.com Web Service (Free Plan, Frankfurt, Docker)
   ├──► TiDB Cloud Serverless MySQL (Free Starter, AWS Frankfurt, TLS :4000)
   ├──► Mailtrap Sandbox SMTP (TLS :587)
   └──► Cloudinary Media Storage & CDN (HTTPS)
```

1. **Veritabanı (`TiDB Cloud`):** Ücretsiz Starter cluster oluşturulur ve TLS bağlantısı (`DB_CONNECTION=mysql`, `DB_PORT=4000`, `DB_SSL=true`) Render ortam değişkenlerine tanımlanır.
2. **Otomatik Şema & Seed (`database/bootstrap_cloud_db.py`):** Konteyner ilk ayağa kalktığında `alumni_db` veritabanı, 13 tablo, 31 İÜ bölümü ve başlangıç kayıtları idempotent olarak kurulur.
3. **Render Blueprint (`render.yaml`):** Render Dashboard → **New + → Blueprint** üzerinden repo seçilir; sağlık kontrolü (`/api/health`) ve otomatik deploy aktif olur.

### Option B: Local Docker Compose
```bash
# 1. Clone repository
git clone https://github.com/yasarzehra/alumni.git
cd alumni

# 2. Spin up containers (Web + MySQL)
docker compose up --build
```


---

## 🔗 12. Key References & Documentation Anchors

<a id="brand-md"></a><a id="branch-md"></a>
* 🎨 **[Brand & Design Guide (brand.md)](brand.md):** Kurumsal kimlik, misyon ve renk kılavuzu.
<a id="design-md"></a>
* 📐 **[DESIGN.md Specification (DESIGN.md)](DESIGN.md):** Refero Styles & VoltAgent standardında AI-agent uyumlu tasarım sistemi ve token belgeleri.
<a id="ddd-md"></a>
* 🗄️ **[Data Design Documentation (ddd.md)](ddd.md):** Entity-Relationship Diagrams (ERD), full 3NF normalization analysis, and indexing strategy.
* 🚀 **[Server Entrypoint (server.py)](server.py):** Python threaded server with Logger and 404/5xx Guardians.
* 🛡️ **[404 Error Page (404.html)](404.html):** Responsive client-facing 404 Guardian error template.
* 📖 **[Swagger API Specification (main.py)](main.py):** OpenAPI JSON spec and Swagger UI dashboard generator.

---

<a id="live"></a>
## 🌐 Live (Canlı Ortam & Dağıtım Bilgileri)

Uygulama **tamamen ücretsiz (Free Tier)** bulut altyapısı kullanılarak canlıya alınmıştır ve GitHub `main` dalına yapılan her push ile otomatik olarak güncellenir (`autoDeploy: true`).

### 🔗 Canlı Bağlantılar
| Alan | Canlı Adres (URL) | Açıklama |
| :--- | :--- | :--- |
| **🏠 Ana Sayfa** | https://iu-alumni-platform.onrender.com | İÜ Alumni platformu ana giriş ekranı |
| **🔐 Giriş / Kayıt** | https://iu-alumni-platform.onrender.com/login · [/register](https://iu-alumni-platform.onrender.com/register) | Oturum açma, fakülte/bölüm seçimli kayıt & Mailtrap hoş geldin e-postası |
| **🔑 Şifre Sıfırlama** | https://iu-alumni-platform.onrender.com/forgot-password | E-posta ile 30 dk geçerli tek kullanımlık güvenli şifre sıfırlama akışı |
| **👤 Profil & Avatar** | https://iu-alumni-platform.onrender.com/profile | Kullanıcı profili & Cloudinary CDN profil fotoğrafı yükleme |
| **⚙️ Admin Paneli** | https://iu-alumni-platform.onrender.com/admin | Rol/kullanıcı/ilan/duyuru/başvuru yönetimi (`admin` rolüne özel) |
| **📧 Admin Mail Test** | https://iu-alumni-platform.onrender.com/admin/mail-test | Admin panelinden canlı Mailtrap SMTP test e-postası gönderimi |
| **☁️ Admin Medya Test** | https://iu-alumni-platform.onrender.com/admin/storage-test | Admin panelinden canlı Cloudinary görsel yükleme & CDN testi |
| **💚 Sağlık & DB Kontrolü** | https://iu-alumni-platform.onrender.com/api/health | Sunucu durumu ve canlı TiDB Cloud MySQL bağlantı doğrulaması |
| **⚡ Swagger API Docs** | https://iu-alumni-platform.onrender.com/api/swagger | Etkileşimli OpenAPI / REST API dokümantasyonu |

### 🏗️ Canlı Altyapı & Yapılan Entegrasyonlar (Free Plan Stack)
- **Web Hosting (`Render.com` — Free Plan, Frankfurt):**
  - Yerel `docker-compose.yml` yapısı **`render.yaml` (Render Blueprint)** ve üretim **`Dockerfile`** dosyasına dönüştürülerek Docker konteyneri olarak yayınlandı.
  - Render'ın atadığı dinamik `$PORT` ortam değişkeni ve `/api/health` sağlık kontrolü yapılandırıldı.
- **Bulut Veritabanı (`TiDB Cloud Serverless` — Free Starter, AWS Frankfurt):**
  - MySQL 8.5 uyumlu `iu-alumni-db` cluster'ına **PyMySQL + TLS (`:4000`, `certifi`)** üzerinden güvenli bağlantı (`database/connection.py`) kuruldu.
  - Konteyner açılışında **`database/bootstrap_cloud_db.py`** otomatik çalışarak `alumni_db` veritabanını, **13 tabloyu**, **31 İstanbul Üniversitesi fakülte/bölümünü**, örnek ilan/duyuruları ve yönetici hesabını idempotent olarak oluşturur.
- **E-posta Servisi (`Mailtrap Sandbox SMTP` — STARTTLS `:587`):**
  - `services/mail_service.py` adaptörü ile kayıt hoş geldin e-postası, şifre sıfırlama (`password_resets` tablosu + SHA-256 tek kullanımlık token), iş başvurusu onayı, admin rol/durum bildirimi ve Admin Paneli **Mail Test** aracı aktif edildi.
- **Medya Depolama & CDN (`Cloudinary` — Free Plan):**
  - `services/cloudinary_service.py` adaptörü (Signed SHA-1 Upload REST API) ile kullanıcı profil fotoğrafı yükleme (`/profile/avatar`, otomatik `256×256` CDN optimizasyonu) ve Admin Paneli **Medya Test** aracı entegre edildi.
- **Güvenlik & Yetkilendirme:**
  - `AuthMiddleware` ile rol tabanlı erişim kontrolü (`student`, `alumni`, `coordinator`, `admin`), dinamik rol-bazlı navigasyon, PBKDF2 şifre hashleme, HMAC-SHA256 imzalı oturum çerezi (`iu_session`).
  - Tüm gizli anahtarlar (TiDB Cloud, Mailtrap, Cloudinary) `.gitignore` ile korunan yerel `.env` ve Render ortam değişkenleri (`sync: false`) üzerinden yönetilir; GitHub deposunda hiçbir gizli bilgi tutulmaz.

> ⏱️ **Ücretsiz Plan Notu:** Render Free Tier servisi 15 dakika hareketsizlik sonrasında uyku moduna geçer. İlk ziyarette sunucunun uyanması yaklaşık 20–30 saniye sürebilir; ardından tüm sayfalar ve TiDB Cloud sorguları normal hızında çalışır.
