"""
UserProfileController – renders pages that are specific to the logged-in user,
including Cloudinary-backed Profile Avatar upload (/profile, /my-jobs, /my-applications).
"""
from typing import Any, Dict, Optional, Tuple
from middlewares.session_middleware import SessionManager
from database.connection import Database
from views.user_profile_view import UserProfileView
from services.cloudinary_service import CloudinaryService


class UserProfileController:
    @staticmethod
    def profile(success: Optional[str] = None, error: Optional[str] = None):
        user = SessionManager.get_current_user()
        if not user:
            return {"redirect": "/login"}
        uid = int(user["id"])
        profile = Database.fetch_one(
            "SELECT p.first_name, p.last_name, p.phone, p.bio, p.avatar_url, p.linkedin_url "
            "FROM profiles p WHERE p.user_id = ?",
            (uid,),
        ) or {}
        full_name = f"{profile.get('first_name') or ''} {profile.get('last_name') or ''}".strip()
        data = {
            "id": uid,
            "email": user.get("email", ""),
            "role": user.get("role", "student"),
            "name": full_name or user.get("name") or user.get("email", ""),
            "phone": profile.get("phone"),
            "bio": profile.get("bio"),
            "avatar_url": profile.get("avatar_url"),
            "linkedin_url": profile.get("linkedin_url"),
        }
        return UserProfileView.render_profile(data, success=success, error=error)

    @staticmethod
    def upload_avatar(data: Dict[str, Any]):
        """Uploads a profile photo to Cloudinary CDN and persists avatar_url in DB."""
        user = SessionManager.get_current_user()
        if not user:
            return {"redirect": "/login"}
        uid = int(user["id"])
        payload = str(data.get("image_data") or data.get("image_url") or "").strip()
        if not payload:
            return UserProfileController.profile(
                error="Lütfen bilgisayarınızdan bir görsel dosyası seçin veya geçerli bir görsel URL'si girin."
            )

        upload_res = CloudinaryService.upload_image(
            file_payload=payload,
            subfolder="avatars",
            public_id=f"user_{uid}",
        )
        if not upload_res.get("success"):
            return UserProfileController.profile(error=upload_res.get("message", "Görsel yüklenemedi."))

        avatar_url = upload_res.get("avatar_url") or upload_res.get("secure_url")
        existing_profile = Database.fetch_one("SELECT id FROM profiles WHERE user_id = ?", (uid,))
        if existing_profile:
            Database.execute("UPDATE profiles SET avatar_url = ? WHERE user_id = ?", (avatar_url, uid))
        else:
            Database.insert(
                "INSERT INTO profiles (user_id, first_name, last_name, avatar_url) VALUES (?, ?, ?, ?)",
                (uid, user.get("name") or "Üye", "", avatar_url),
            )

        return UserProfileController.profile(
            success=f"Profil fotoğrafınız başarıyla Cloudinary CDN'e yüklendi ve profilinize kaydedildi!"
        )

    @staticmethod
    def api_upload_avatar(data: Dict[str, Any]) -> Tuple[int, Dict[str, Any]]:
        """REST API endpoint to upload a user avatar to Cloudinary (POST /api/profile/avatar)."""
        user = SessionManager.get_current_user()
        if not user:
            return 401, {"error": "Unauthorized", "message": "Avatar yüklemek için oturum açmalısınız."}
        uid = int(user["id"])
        payload = str(data.get("image_data") or data.get("image_url") or "").strip()
        upload_res = CloudinaryService.upload_image(
            file_payload=payload,
            subfolder="avatars",
            public_id=f"user_{uid}",
        )
        if not upload_res.get("success"):
            return 400, {"error": "CloudinaryUploadError", "message": upload_res.get("message")}
        avatar_url = upload_res.get("avatar_url") or upload_res.get("secure_url")
        Database.execute("UPDATE profiles SET avatar_url = ? WHERE user_id = ?", (avatar_url, uid))
        return 200, {
            "message": "Profil fotoğrafı Cloudinary'ye yüklendi.",
            "avatar_url": avatar_url,
            "secure_url": upload_res.get("secure_url"),
            "public_id": upload_res.get("public_id"),
        }

    @staticmethod
    def my_jobs():
        user = SessionManager.get_current_user()
        if not user:
            return {"redirect": "/login"}
        uid = int(user["id"])
        jobs = Database.fetch_all(
            "SELECT jp.id, jp.title, jp.company_name, jp.employment_type, jp.status, jp.created_at "
            "FROM job_postings jp WHERE jp.alumni_id = ? ORDER BY jp.id DESC",
            (uid,),
        ) or []
        return UserProfileView.render_jobs(jobs)

    @staticmethod
    def my_applications():
        user = SessionManager.get_current_user()
        if not user:
            return {"redirect": "/login"}
        uid = int(user["id"])
        apps = Database.fetch_all(
            "SELECT ja.id, ja.job_id, jp.title AS job_title, ja.status, ja.created_at "
            "FROM job_applications ja "
            "LEFT JOIN job_postings jp ON jp.id = ja.job_id "
            "WHERE ja.applicant_id = ? ORDER BY ja.id DESC",
            (uid,),
        ) or []
        for a in apps:
            if not a.get("job_title"):
                a["job_title"] = f"İlan #{a.get('job_id')}"
        return UserProfileView.render_applications(apps)
