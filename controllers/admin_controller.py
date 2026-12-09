"""
AdminController - Full admin panel for the İstanbul Üniversitesi Alumni Platform.
Requires admin role (enforced by AuthMiddleware).
Provides dashboard overview + CRUD management for users, jobs, announcements, applications.
"""
import html
from database.connection import Database
from middlewares.session_middleware import SessionManager
from services.mail_service import MailService
from services.cloudinary_service import CloudinaryService


class AdminController:
    """Admin panel controller — all methods require admin role (checked by AuthMiddleware)."""

    # =========================================================================
    # DASHBOARD — /admin
    # =========================================================================
    @staticmethod
    def dashboard():
        from views.admin_view import AdminView

        # Stat counts
        total_users       = (Database.fetch_one("SELECT COUNT(*) AS c FROM users") or {}).get("c", 0)
        total_jobs        = (Database.fetch_one("SELECT COUNT(*) AS c FROM job_postings") or {}).get("c", 0)
        total_ann         = (Database.fetch_one("SELECT COUNT(*) AS c FROM announcements") or {}).get("c", 0)
        total_apps        = (Database.fetch_one("SELECT COUNT(*) AS c FROM job_applications") or {}).get("c", 0)

        # Counts by role
        role_counts = {r["role"]: r["c"] for r in
                       (Database.fetch_all("SELECT role, COUNT(*) AS c FROM users GROUP BY role") or [])}

        # Recent items (dialect-neutral SQL for both TiDB/MySQL and SQLite)
        recent_users = Database.fetch_all(
            "SELECT u.id, u.email, u.role, u.status, u.created_at, p.first_name, p.last_name "
            "FROM users u LEFT JOIN profiles p ON p.user_id=u.id "
            "ORDER BY u.id DESC LIMIT 5"
        ) or []
        for u in recent_users:
            full = f"{u.get('first_name') or ''} {u.get('last_name') or ''}".strip()
            u["name"] = full or u.get("email", "")

        recent_jobs = Database.fetch_all(
            "SELECT id, title, company_name, employment_type, status, created_at FROM job_postings ORDER BY id DESC LIMIT 5"
        ) or []
        recent_announcements = Database.fetch_all(
            "SELECT id, title, category, status, created_at FROM announcements ORDER BY id DESC LIMIT 5"
        ) or []
        recent_applications = Database.fetch_all(
            "SELECT ja.id, ja.job_id, jp.title AS job_title, "
            "p.first_name, p.last_name, u.email AS applicant_email, "
            "ja.status, ja.created_at "
            "FROM job_applications ja "
            "LEFT JOIN job_postings jp ON jp.id=ja.job_id "
            "LEFT JOIN users u ON u.id=ja.applicant_id "
            "LEFT JOIN profiles p ON p.user_id=u.id "
            "ORDER BY ja.id DESC LIMIT 5"
        ) or []
        for app in recent_applications:
            if not app.get("job_title"):
                app["job_title"] = f"İlan #{app.get('job_id')}"
            full = f"{app.get('first_name') or ''} {app.get('last_name') or ''}".strip()
            app["applicant"] = full or app.get("applicant_email") or ""

        stats = {
            "total_users": total_users,
            "total_jobs": total_jobs,
            "total_announcements": total_ann,
            "total_applications": total_apps,
            "role_counts": role_counts,
            "recent_users": recent_users,
            "recent_jobs": recent_jobs,
            "recent_announcements": recent_announcements,
            "recent_applications": recent_applications,
        }
        return AdminView.render_dashboard(stats)

    # =========================================================================
    # USERS — /admin/users
    # =========================================================================
    @staticmethod
    def users_index():
        from views.admin_view import AdminView
        users = Database.fetch_all(
            "SELECT u.id, u.email, u.role, u.status, u.created_at, "
            "p.first_name, p.last_name, p.phone, d.department_name AS department "
            "FROM users u "
            "LEFT JOIN profiles p ON p.user_id=u.id "
            "LEFT JOIN alumni_details ad ON ad.profile_id=p.id "
            "LEFT JOIN departments d ON d.id=ad.department_id "
            "ORDER BY u.id DESC"
        ) or []
        for u in users:
            u["name"] = f"{u.get('first_name') or ''} {u.get('last_name') or ''}".strip()
        return AdminView.render_users(users)

    @staticmethod
    def update_user(user_id, data: dict):
        role   = data.get("role", "").strip()
        status = data.get("status", "").strip()
        valid_roles   = {"student", "alumni", "coordinator", "admin"}
        valid_statuses = {"active", "pending", "suspended"}
        if role not in valid_roles or status not in valid_statuses:
            return {"redirect": "/admin/users"}
        Database.execute(
            "UPDATE users SET role=?, status=? WHERE id=?",
            (role, status, int(user_id))
        )
        updated_user = Database.fetch_one(
            "SELECT u.email, p.first_name, p.last_name "
            "FROM users u LEFT JOIN profiles p ON p.user_id=u.id WHERE u.id=?",
            (int(user_id),)
        )
        if updated_user and updated_user.get("email"):
            full_name = f"{updated_user.get('first_name') or ''} {updated_user.get('last_name') or ''}".strip() or updated_user["email"]
            MailService.send_account_status_email(
                to_email=updated_user["email"],
                name=full_name,
                role=role,
                status=status,
            )
        return {"redirect": "/admin/users"}

    @staticmethod
    def delete_user(user_id: str):
        uid = int(user_id)
        # Protect against self-delete
        current = SessionManager.get_current_user()
        if current and int(current.get("id", 0)) == uid:
            return {"redirect": "/admin/users"}
        Database.execute("DELETE FROM job_applications WHERE applicant_id=?", (uid,))
        Database.execute("DELETE FROM job_postings WHERE alumni_id=?", (uid,))
        Database.execute("DELETE FROM job_posts WHERE alumni_id=?", (uid,))
        Database.execute("DELETE FROM announcements WHERE author_id=?", (uid,))
        Database.execute(
            "DELETE FROM alumni_details WHERE profile_id IN (SELECT id FROM profiles WHERE user_id=?)", (uid,)
        )
        Database.execute(
            "DELETE FROM student_details WHERE profile_id IN (SELECT id FROM profiles WHERE user_id=?)", (uid,)
        )
        Database.execute("DELETE FROM profiles WHERE user_id=?", (uid,))
        Database.execute("DELETE FROM users WHERE id=?", (uid,))
        return {"redirect": "/admin/users"}

    # =========================================================================
    # JOB POSTINGS — /admin/jobs
    # =========================================================================
    @staticmethod
    def jobs_index():
        from views.admin_view import AdminView
        jobs = Database.fetch_all(
            "SELECT jp.id, jp.title, jp.company_name, jp.employment_type, jp.location, jp.status, jp.created_at, "
            "p.first_name, p.last_name, u.email AS author_email "
            "FROM job_postings jp "
            "LEFT JOIN users u ON u.id=jp.alumni_id "
            "LEFT JOIN profiles p ON p.user_id=u.id "
            "ORDER BY jp.id DESC"
        ) or []
        for j in jobs:
            full = f"{j.get('first_name') or ''} {j.get('last_name') or ''}".strip()
            j["author"] = full or j.get("author_email") or ""
        return AdminView.render_jobs(jobs)

    @staticmethod
    def delete_job(job_id: str):
        jid = int(job_id)
        Database.execute("DELETE FROM job_applications WHERE job_id=?", (jid,))
        Database.execute("DELETE FROM job_postings WHERE id=?", (jid,))
        return {"redirect": "/admin/jobs"}

    # =========================================================================
    # ANNOUNCEMENTS — /admin/announcements
    # =========================================================================
    @staticmethod
    def announcements_index():
        from views.admin_view import AdminView
        anns = Database.fetch_all(
            "SELECT id, title, category, status, author_name, created_at FROM announcements ORDER BY id DESC"
        ) or []
        return AdminView.render_announcements(anns)

    @staticmethod
    def delete_announcement(ann_id: str):
        Database.execute("DELETE FROM announcements WHERE id=?", (int(ann_id),))
        return {"redirect": "/admin/announcements"}

    # =========================================================================
    # JOB APPLICATIONS — /admin/applications
    # =========================================================================
    @staticmethod
    def applications_index():
        from views.admin_view import AdminView
        apps = Database.fetch_all(
            "SELECT ja.id, ja.job_id, jp.title AS job_title, jp.company_name, "
            "p.first_name, p.last_name, u.email AS applicant_email, ja.status, ja.created_at "
            "FROM job_applications ja "
            "LEFT JOIN job_postings jp ON jp.id=ja.job_id "
            "LEFT JOIN users u ON u.id=ja.applicant_id "
            "LEFT JOIN profiles p ON p.user_id=u.id "
            "ORDER BY ja.id DESC"
        ) or []
        for a in apps:
            if not a.get("job_title"):
                a["job_title"] = f"İlan #{a.get('job_id')}"
            a["company_name"] = a.get("company_name") or ""
            full = f"{a.get('first_name') or ''} {a.get('last_name') or ''}".strip()
            a["applicant"] = full or a.get("applicant_email") or ""
        return AdminView.render_applications(apps)

    @staticmethod
    def update_application_status(app_id: str, data: dict):
        status = data.get("status", "").strip()
        valid = {"pending", "reviewed", "accepted", "rejected"}
        if status not in valid:
            return {"redirect": "/admin/applications"}
        Database.execute("UPDATE job_applications SET status=? WHERE id=?", (status, int(app_id)))
        return {"redirect": "/admin/applications"}

    @staticmethod
    def delete_application(app_id: str):
        Database.execute("DELETE FROM job_applications WHERE id=?", (int(app_id),))
        return {"redirect": "/admin/applications"}

    # =========================================================================
    # MAIL TEST (MAILTRAP SMTP) — /admin/mail-test
    # =========================================================================
    @staticmethod
    def mail_test_form(result: dict = None, form_data: dict = None):
        from views.admin_view import AdminView
        config = MailService.get_config(masked=True)
        current = SessionManager.get_current_user() or {}
        if form_data is None:
            form_data = {
                "to_email": current.get("email", "test@alumni.istanbul.edu.tr"),
                "subject": "İÜ Alumni — Mailtrap SMTP Test E-postası",
                "message": (
                    "Merhaba,\n\n"
                    "Bu e-posta İstanbul Üniversitesi Mezun Bilgi & Kariyer Ağı Platformu "
                    "Admin Paneli (Mail Test) üzerinden Mailtrap SMTP entegrasyonunu doğrulamak "
                    "amacıyla gönderilmiştir."
                ),
            }
        return AdminView.render_mail_test(config=config, result=result, form_data=form_data)

    @staticmethod
    def mail_test_send(data: dict):
        to_email = str(data.get("to_email") or "").strip()
        subject = str(data.get("subject") or "").strip()
        message = str(data.get("message") or "").strip()
        current = SessionManager.get_current_user() or {}
        triggered_by = f"{current.get('name') or 'Admin'} ({current.get('email') or 'admin'})"
        result = MailService.send_test_email(
            to_email=to_email,
            subject=subject,
            message=message,
            triggered_by=triggered_by,
        )
        return AdminController.mail_test_form(
            result=result,
            form_data={"to_email": to_email, "subject": subject, "message": message},
        )

    # =========================================================================
    # CLOUDINARY STORAGE TEST — /admin/storage-test
    # =========================================================================
    @staticmethod
    def storage_test_form(result: dict = None):
        from views.admin_view import AdminView
        config = CloudinaryService.get_config(masked=True)
        return AdminView.render_storage_test(config=config, result=result)

    @staticmethod
    def storage_test_upload(data: dict):
        mode = str(data.get("mode") or "custom").strip().lower()
        if mode == "sample":
            result = CloudinaryService.upload_sample_campus_image()
        else:
            payload = str(data.get("image_data") or data.get("image_url") or "").strip()
            result = CloudinaryService.upload_image(
                file_payload=payload,
                subfolder="tests",
            )
        return AdminController.storage_test_form(result=result)
