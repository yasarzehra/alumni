"""
Cloud Database Bootstrapper (TiDB Cloud MySQL + Local SQLite)
Idempotently creates the database, all 13 tables, 31 Istanbul University departments,
initial announcements/jobs, and guarantees the Admin account exists.
Safe to run on every server startup (e.g. Render.com container boot).
"""
from datetime import datetime, timezone
from database.connection import Database


MYSQL_TABLES = [
    """
    CREATE TABLE IF NOT EXISTS departments (
        id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
        faculty_name VARCHAR(150) NOT NULL,
        department_name VARCHAR(150) NOT NULL,
        code VARCHAR(32) NOT NULL UNIQUE,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
    """,
    """
    CREATE TABLE IF NOT EXISTS users (
        id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
        email VARCHAR(255) NOT NULL UNIQUE,
        password_hash VARCHAR(255) NOT NULL,
        role VARCHAR(32) NOT NULL DEFAULT 'student',
        status VARCHAR(32) NOT NULL DEFAULT 'active',
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
        updated_at DATETIME NULL,
        INDEX idx_users_role_status (role, status)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
    """,
    """
    CREATE TABLE IF NOT EXISTS profiles (
        id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
        user_id BIGINT UNSIGNED NOT NULL UNIQUE,
        first_name VARCHAR(100) NOT NULL,
        last_name VARCHAR(100) NOT NULL,
        phone VARCHAR(32) NULL,
        avatar_url VARCHAR(512) NULL,
        bio TEXT NULL,
        linkedin_url VARCHAR(512) NULL,
        updated_at DATETIME NULL,
        CONSTRAINT fk_profiles_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
    """,
    """
    CREATE TABLE IF NOT EXISTS alumni_details (
        id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
        profile_id BIGINT UNSIGNED NOT NULL UNIQUE,
        department_id BIGINT UNSIGNED NOT NULL,
        graduation_year SMALLINT UNSIGNED NOT NULL,
        current_company VARCHAR(191) NULL,
        current_title VARCHAR(191) NULL,
        industry VARCHAR(100) NULL,
        is_mentor_available TINYINT(1) DEFAULT 0,
        CONSTRAINT fk_alumni_profile FOREIGN KEY (profile_id) REFERENCES profiles(id) ON DELETE CASCADE,
        CONSTRAINT fk_alumni_department FOREIGN KEY (department_id) REFERENCES departments(id) ON DELETE RESTRICT
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
    """,
    """
    CREATE TABLE IF NOT EXISTS student_details (
        id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
        profile_id BIGINT UNSIGNED NOT NULL UNIQUE,
        department_id BIGINT UNSIGNED NOT NULL,
        student_number VARCHAR(32) NOT NULL UNIQUE,
        current_semester TINYINT UNSIGNED DEFAULT 1,
        gpa DECIMAL(3, 2) NULL,
        CONSTRAINT fk_students_profile FOREIGN KEY (profile_id) REFERENCES profiles(id) ON DELETE CASCADE,
        CONSTRAINT fk_students_department FOREIGN KEY (department_id) REFERENCES departments(id) ON DELETE RESTRICT
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
    """,
    """
    CREATE TABLE IF NOT EXISTS announcements (
        id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
        author_id BIGINT UNSIGNED NULL,
        author_name VARCHAR(150) NOT NULL DEFAULT 'Alumni Koordinatörlüğü',
        title VARCHAR(255) NOT NULL,
        content LONGTEXT NOT NULL,
        category VARCHAR(64) NOT NULL DEFAULT 'Genel',
        status VARCHAR(32) NOT NULL DEFAULT 'Aktif',
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
        updated_at DATETIME NULL,
        CONSTRAINT fk_announcements_author FOREIGN KEY (author_id) REFERENCES users(id) ON DELETE SET NULL
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
    """,
    """
    CREATE TABLE IF NOT EXISTS events (
        id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
        created_by BIGINT UNSIGNED NULL,
        title VARCHAR(255) NOT NULL,
        description TEXT NULL,
        event_date DATETIME NOT NULL,
        location VARCHAR(255) NOT NULL,
        capacity INT UNSIGNED DEFAULT 100,
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
        CONSTRAINT fk_events_creator FOREIGN KEY (created_by) REFERENCES users(id) ON DELETE SET NULL
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
    """,
    """
    CREATE TABLE IF NOT EXISTS event_attendees (
        id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
        event_id BIGINT UNSIGNED NOT NULL,
        user_id BIGINT UNSIGNED NOT NULL,
        rsvp_status VARCHAR(32) NOT NULL DEFAULT 'attending',
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
        UNIQUE KEY uq_event_user (event_id, user_id),
        CONSTRAINT fk_attendees_event FOREIGN KEY (event_id) REFERENCES events(id) ON DELETE CASCADE,
        CONSTRAINT fk_attendees_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
    """,
    """
    CREATE TABLE IF NOT EXISTS job_posts (
        id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
        alumni_id BIGINT UNSIGNED NOT NULL,
        title VARCHAR(255) NOT NULL,
        company_name VARCHAR(191) NOT NULL,
        location VARCHAR(191) NULL,
        employment_type VARCHAR(64) NOT NULL DEFAULT 'full_time',
        description TEXT NOT NULL,
        application_url VARCHAR(512) NULL,
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
        CONSTRAINT fk_jobs_alumni FOREIGN KEY (alumni_id) REFERENCES users(id) ON DELETE CASCADE
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
    """,
    """
    CREATE TABLE IF NOT EXISTS job_postings (
        id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
        alumni_id BIGINT UNSIGNED NOT NULL,
        title VARCHAR(255) NOT NULL,
        company_name VARCHAR(191) NOT NULL,
        location VARCHAR(191) NULL,
        employment_type VARCHAR(64) NOT NULL DEFAULT 'full_time',
        experience_level VARCHAR(32) NOT NULL DEFAULT 'entry',
        description LONGTEXT NOT NULL,
        requirements TEXT NULL,
        salary_range VARCHAR(100) NULL,
        application_url VARCHAR(512) NULL,
        status VARCHAR(32) NOT NULL DEFAULT 'active',
        expires_at DATETIME NULL,
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
        updated_at DATETIME NULL,
        CONSTRAINT fk_job_postings_alumni FOREIGN KEY (alumni_id) REFERENCES users(id) ON DELETE CASCADE
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
    """,
    """
    CREATE TABLE IF NOT EXISTS job_applications (
        id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
        job_id BIGINT UNSIGNED NOT NULL,
        applicant_id BIGINT UNSIGNED NOT NULL,
        resume_url VARCHAR(512) NULL,
        cover_letter TEXT NULL,
        status VARCHAR(32) NOT NULL DEFAULT 'pending',
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
        updated_at DATETIME NULL,
        CONSTRAINT fk_app_job FOREIGN KEY (job_id) REFERENCES job_postings(id) ON DELETE CASCADE,
        CONSTRAINT fk_app_applicant FOREIGN KEY (applicant_id) REFERENCES users(id) ON DELETE CASCADE,
        UNIQUE KEY uq_job_applicant (job_id, applicant_id)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
    """,
    """
    CREATE TABLE IF NOT EXISTS mentorship_requests (
        id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
        student_id BIGINT UNSIGNED NOT NULL,
        alumni_id BIGINT UNSIGNED NOT NULL,
        message TEXT NOT NULL,
        status VARCHAR(32) NOT NULL DEFAULT 'pending',
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
        updated_at DATETIME NULL,
        CONSTRAINT fk_mentorship_student FOREIGN KEY (student_id) REFERENCES users(id) ON DELETE CASCADE,
        CONSTRAINT fk_mentorship_alumni FOREIGN KEY (alumni_id) REFERENCES users(id) ON DELETE CASCADE
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
    """,
    """
    CREATE TABLE IF NOT EXISTS password_resets (
        id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
        user_id BIGINT UNSIGNED NOT NULL,
        email VARCHAR(255) NOT NULL,
        token_hash VARCHAR(128) NOT NULL UNIQUE,
        expires_at VARCHAR(64) NOT NULL,
        used_at VARCHAR(64) NULL,
        created_at VARCHAR(64) NOT NULL,
        INDEX idx_password_resets_email (email),
        CONSTRAINT fk_password_resets_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
    """,
]

DEPARTMENTS_SEED = [
    ("Mühendislik Fakültesi", "Bilgisayar Mühendisliği", "CENG"),
    ("Mühendislik Fakültesi", "Elektrik-Elektronik Mühendisliği", "EEE"),
    ("Mühendislik Fakültesi", "Endüstri Mühendisliği", "IE"),
    ("İşletme Fakültesi", "Yönetim Bilişim Sistemleri", "MIS"),
    ("İşletme Fakültesi", "İşletme", "BUS"),
    ("Bilgisayar ve Bilişim Teknolojileri Fakültesi", "Bilgisayar Bilimleri", "CS"),
    ("Bilgisayar ve Bilişim Teknolojileri Fakültesi", "Yapay Zeka ve Veri Mühendisliği", "AIDE"),
    ("Bilgisayar ve Bilişim Teknolojileri Fakültesi", "Siber Güvenlik Mühendisliği", "CYBER"),
    ("Hukuk Fakültesi", "Hukuk", "LAW"),
    ("İstanbul Tıp Fakültesi", "Tıp", "MED"),
    ("Diş Hekimliği Fakültesi", "Diş Hekimliği", "DENT"),
    ("Eczacılık Fakültesi", "Eczacılık", "PHARM"),
    ("İktisat Fakültesi", "İktisat", "ECON"),
    ("İktisat Fakültesi", "Ekonometri", "ECM"),
    ("İktisat Fakültesi", "Maliye", "FIN"),
    ("İktisat Fakültesi", "Çalışma Ekonomisi ve Endüstri İlişkileri", "CEKO"),
    ("Siyasal Bilgiler Fakültesi", "Siyaset Bilimi ve Uluslararası İlişkiler", "PSIR"),
    ("Siyasal Bilgiler Fakültesi", "Siyaset Bilimi ve Kamu Yönetimi", "PUBA"),
    ("Siyasal Bilgiler Fakültesi", "İşletme (Siyasal)", "SBF-BUS"),
    ("Edebiyat Fakültesi", "Psikoloji", "PSY"),
    ("Edebiyat Fakültesi", "Türk Dili ve Edebiyatı", "TLL"),
    ("Edebiyat Fakültesi", "Tarih", "HIST"),
    ("Edebiyat Fakültesi", "İngiliz Dili ve Edebiyatı", "ELL"),
    ("Edebiyat Fakültesi", "Sosyoloji", "SOC"),
    ("Fen Fakültesi", "Matematik", "MATH"),
    ("Fen Fakültesi", "Fizik", "PHYS"),
    ("Fen Fakültesi", "Moleküler Biyoloji ve Genetik", "MBG"),
    ("İletişim Fakültesi", "Gazetecilik", "JOUR"),
    ("İletişim Fakültesi", "Halkla İlişkiler ve Tanıtım", "PR"),
    ("İletişim Fakültesi", "Radyo, Televizyon ve Sinema", "RTS"),
    ("Mimarlık Fakültesi", "Mimarlık", "ARCH"),
]

SAMPLE_ANNOUNCEMENTS = [
    ("2026 Geleneksel Mezunlar Buluşması & Gala", "Bu yıl 15. kez düzenlenecek olan İstanbul Üniversitesi Mezunlar Buluşması Beyazıt yerleşkesinde gerçekleşecektir.", "Etkinlik", "İÜ Mezunlar Ofisi", "Aktif"),
    ("Mezun - Öğrenci Mentorluk Başvuruları Başladı", "Deneyimli İÜ mezunları ile öğrencilerimizi bir araya getiren 2026 Bahar dönemi mentorluk programı başvuruları açıldı.", "Kariyer", "İÜ Kariyer Merkezi", "Aktif"),
    ("Teknoloji Girişimciliği & Yapay Zeka Paneli", "Sektör lideri mezunlarımızın katılacağı kariyer ve teknoloji paneli Rektörlük Mavi Salon'da gerçekleştirilecektir.", "Akademik", "Bilgisayar & Bilişim Kulübü", "Aktif"),
]

SAMPLE_JOBS = [
    ("Backend Yazılım Mühendisi (Python / Cloud)", "Bosphorus Tech Solutions", "İstanbul / Hibrit", "full_time", "mid", "Bulut tabanlı REST API ve mikroservis mimarilerinde deneyimli İÜ mezunu yazılım mühendisi arıyoruz.", "Python, SQL, Docker, Git", "65.000 - 95.000 TL"),
    ("Yaz Dönemi Veri Bilimi Stajyeri", "Beyazıt FinTech A.Ş.", "İstanbul / Uzaktan", "internship", "entry", "Finansal veri analizi ve makine öğrenmesi modellerinin geliştirilmesinde görev alacak 3. veya 4. sınıf öğrencileri arıyoruz.", "Python, SQL, temel istatistik", "Asgari Ücret + Yemek"),
    ("Kurumsal Hukuk Danışmanı", "Marmara Hukuk Bürosu", "İstanbul / Beyazıt", "full_time", "senior", "Bilişim hukuku, KVKK ve ticaret hukuku alanlarında deneyimli İÜ Hukuk Fakültesi mezunu avukat aranmaktadır.", "İstanbul Barosu kaydı, iyi düzeyde İngilizce", "80.000 - 115.000 TL"),
    ("Ürün Yönetimi & İş Analisti", "Anadolu Dijital Bankacılık", "İstanbul / Hibrit", "full_time", "entry", "Dijital bankacılık ürün geliştirme süreçlerinde yer alacak yeni mezun analistler arıyoruz.", "SQL, Agile/Scrum, analitik düşünme", "55.000 - 75.000 TL"),
]


def bootstrap_database() -> None:
    """Creates database (if MySQL/TiDB), ensures schema exists, and seeds initial records."""
    if not Database.is_mysql():
        # Local SQLite: ensure password_resets exists and return
        from models.user import User
        User.ensure_password_resets_table()
        return

    cfg = Database.get_db_config()
    db_name = cfg["database"] or "alumni_db"

    # 1. Create database if not exists (connect without default DB first)
    root_conn = Database._connect_mysql(include_database=False)
    try:
        with root_conn.cursor() as cur:
            cur.execute(f"CREATE DATABASE IF NOT EXISTS `{db_name}` CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci")
        root_conn.commit()
    finally:
        root_conn.close()

    # Reset thread-local connection so it binds to the created database
    Database.reset_connection()
    conn = Database.get_connection()

    # 2. Create all tables idempotently
    with conn.cursor() as cur:
        for ddl in MYSQL_TABLES:
            cur.execute(ddl)
    conn.commit()

    # 3. Seed 31 departments idempotently
    dept_count = (Database.fetch_one("SELECT COUNT(*) AS c FROM departments") or {}).get("c", 0)
    if dept_count < len(DEPARTMENTS_SEED):
        for fac, dept, code in DEPARTMENTS_SEED:
            Database.execute(
                "INSERT IGNORE INTO departments (faculty_name, department_name, code) VALUES (?, ?, ?)",
                (fac, dept, code),
            )

    # 4. Ensure primary Admin account + Coordinator + sample Alumni exist
    from models.user import User
    now_str = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")

    admin_row = Database.fetch_one("SELECT id FROM users WHERE email = ?", ("zehra@example.com",))
    if not admin_row:
        admin_id = Database.insert(
            "INSERT INTO users (email, password_hash, role, status, created_at) VALUES (?, ?, 'admin', 'active', ?)",
            ("zehra@example.com", User.hash_password("admin1453"), now_str),
        )
        Database.insert(
            "INSERT INTO profiles (user_id, first_name, last_name, bio) VALUES (?, 'Zehra', 'Yasar', 'İstanbul Üniversitesi Mezun Platformu Sistem Yöneticisi')",
            (admin_id,),
        )
    else:
        admin_id = admin_row["id"]

    # Seed sample alumni & student accounts if users table only has admin
    user_count = (Database.fetch_one("SELECT COUNT(*) AS c FROM users") or {}).get("c", 0)
    if user_count <= 1:
        samples = [
            ("ahmet.yilmaz@alumni.istanbul.edu.tr", "Ahmet", "Yılmaz", "alumni", "Bosphorus Tech Solutions", "Kıdemli Yazılım Mimarı", 2018),
            ("elif.kaya@alumni.istanbul.edu.tr", "Elif", "Kaya", "alumni", "Marmara Hukuk Bürosu", "Ortak Avukat", 2015),
            ("koordinator@istanbul.edu.tr", "Mehmet", "Demir", "coordinator", "İstanbul Üniversitesi", "Mezunlar Koordinatörü", 2012),
            ("ogrenci@ogr.iu.edu.tr", "Deniz", "Aydın", "student", None, None, None),
        ]
        default_hash = User.hash_password("alumni1453")
        dept_first = (Database.fetch_one("SELECT id FROM departments ORDER BY id ASC LIMIT 1") or {}).get("id", 1)
        for idx, (em, fn, ln, role, comp, title, grad) in enumerate(samples, start=1):
            if Database.fetch_one("SELECT id FROM users WHERE email = ?", (em,)):
                continue
            uid = Database.insert(
                "INSERT INTO users (email, password_hash, role, status, created_at) VALUES (?, ?, ?, 'active', ?)",
                (em, default_hash, role, now_str),
            )
            pid = Database.insert(
                "INSERT INTO profiles (user_id, first_name, last_name, bio) VALUES (?, ?, ?, ?)",
                (uid, fn, ln, f"İstanbul Üniversitesi {role} üyesi."),
            )
            if role == "student":
                Database.insert(
                    "INSERT INTO student_details (profile_id, department_id, student_number, current_semester) VALUES (?, ?, ?, ?)",
                    (pid, dept_first, f"2024000{idx}", 6),
                )
            else:
                Database.insert(
                    "INSERT INTO alumni_details (profile_id, department_id, graduation_year, current_company, current_title, is_mentor_available) VALUES (?, ?, ?, ?, ?, 1)",
                    (pid, dept_first, grad or 2020, comp, title),
                )

    # 5. Seed initial announcements if empty
    ann_count = (Database.fetch_one("SELECT COUNT(*) AS c FROM announcements") or {}).get("c", 0)
    if ann_count == 0:
        for title, content, cat, author, status in SAMPLE_ANNOUNCEMENTS:
            Database.insert(
                "INSERT INTO announcements (author_id, author_name, title, content, category, status, created_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
                (admin_id, author, title, content, cat, status, now_str),
            )

    # 6. Seed initial job postings if empty
    job_count = (Database.fetch_one("SELECT COUNT(*) AS c FROM job_postings") or {}).get("c", 0)
    if job_count == 0:
        for title, company, loc, etype, exp, desc, reqs, sal in SAMPLE_JOBS:
            Database.insert(
                "INSERT INTO job_postings (alumni_id, title, company_name, location, employment_type, experience_level, description, requirements, salary_range, status, created_at) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'active', ?)",
                (admin_id, title, company, loc, etype, exp, desc, reqs, sal, now_str),
            )


if __name__ == "__main__":
    bootstrap_database()
    info = Database.get_info()
    print(f"[BOOTSTRAP OK] Connected to {info}")
    for tbl in ("departments", "users", "announcements", "job_postings", "job_applications", "password_resets"):
        cnt = (Database.fetch_one(f"SELECT COUNT(*) AS c FROM {tbl}") or {}).get("c", 0)
        print(f"  - {tbl}: {cnt} row(s)")
