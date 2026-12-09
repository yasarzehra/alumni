"""
JobController - Web Controller
Handles web browser requests for Job Postings, interacting with Model and View layers.
Supports Direct and Nested CRUD operations.
"""
from typing import Dict, Any, Optional
from models.job_posting import JobPosting
from models.user import User
from views.job_view import JobView
from middlewares.session_middleware import SessionManager
from middlewares.auth_middleware import AuthMiddleware


class JobController:
    """Web Controller for Job Posting resources with strict ownership checks."""

    @staticmethod
    def _can_manage(job: Dict[str, Any], user: Optional[Dict[str, Any]]) -> bool:
        """Only the job's owner (alumni_id == user.id) or an admin can edit/delete a job."""
        if not user or not job:
            return False
        if str(user.get("role") or "").lower() == "admin":
            return True
        try:
            return int(job.get("alumni_id") or -1) == int(user.get("id") or 0)
        except (TypeError, ValueError):
            return False

    @staticmethod
    def _forbidden_owner_response(user: Optional[Dict[str, Any]]) -> Dict[str, Any]:
        role = str((user or {}).get("role") or "misafir")
        return {
            "status": 403,
            "html": AuthMiddleware.render_forbidden_html(("admin", "ilan sahibi"), role),
        }

    @staticmethod
    def index(error: Optional[str] = None, success: Optional[str] = None, filter_user_id: Optional[int] = None) -> str:
        """
        [R]ead: Get all job postings for the web interface.
        Direct: GET /jobs
        Nested: GET /users/{user_id}/jobs
        """
        filters = {}
        filter_user = None
        if filter_user_id:
            filters["alumni_id"] = filter_user_id
            filter_user = User.find_by_id(filter_user_id)

        jobs = JobPosting.find_all(filters=filters if filters else None)
        return JobView.render_index(
            jobs=jobs,
            count=len(jobs),
            error=error,
            success=success,
            filter_user=filter_user
        )

    @staticmethod
    def show(job_id: int) -> str:
        """
        [R]ead: Display single job posting detail page.
        Direct: GET /jobs/{id}
        """
        job = JobPosting.find_by_id(job_id)
        if not job:
            return JobView.render_error_404(f"{job_id} ID'li iş ilanı bulunamadı.")
        return JobView.render_show(job)

    @staticmethod
    def create() -> str:
        """
        [C]reate: Render job posting creation form.
        Direct: GET /jobs/create
        """
        return JobView.render_create()

    @staticmethod
    def store(data: Dict[str, Any]) -> str:
        """
        [C]reate: Process web form submission to create a job posting.
        Always binds alumni_id to the logged-in user (prevents spoofing).
        Direct: POST /jobs
        """
        current_user = SessionManager.get_current_user()
        if current_user and current_user.get("id"):
            if str(current_user.get("role") or "").lower() != "admin" or not data.get("alumni_id"):
                data["alumni_id"] = int(current_user["id"])
        try:
            new_job = JobPosting.create(data)
            return JobController.index(success=f"'{new_job['title']}' ilanı başarıyla yayınlandı!")
        except Exception as e:
            return JobController.index(error=f"Hata: {str(e)}")

    @staticmethod
    def edit(job_id: int) -> Any:
        """
        [U]pdate Form: Only job owner or admin can open edit page.
        Direct: GET /jobs/{id}/edit
        """
        job = JobPosting.find_by_id(job_id)
        if not job:
            return JobView.render_error_404(f"{job_id} ID'li iş ilanı bulunamadı.")
        current_user = SessionManager.get_current_user()
        if not JobController._can_manage(job, current_user):
            return JobController._forbidden_owner_response(current_user)
        return JobView.render_edit(job)

    @staticmethod
    def update(job_id: int, data: Dict[str, Any], partial: bool = False) -> Any:
        """
        [U]pdate: Process update submission — ONLY job owner or admin allowed.
        Direct: POST /jobs/{id}
        """
        job = JobPosting.find_by_id(job_id)
        if not job:
            return JobView.render_error_404(f"{job_id} ID'li iş ilanı bulunamadı.")
        current_user = SessionManager.get_current_user()
        if not JobController._can_manage(job, current_user):
            return JobController._forbidden_owner_response(current_user)
        try:
            JobPosting.update(job_id, data, partial=partial)
            return JobController.index(success=f"İlan #{job_id} başarıyla güncellendi!")
        except Exception as e:
            return JobController.index(error=f"Güncelleme hatası: {str(e)}")

    @staticmethod
    def destroy(job_id: int) -> Any:
        """
        [D]elete: Process deletion — ONLY job owner or admin allowed.
        Direct: POST /jobs/{id}/delete
        """
        job = JobPosting.find_by_id(job_id)
        if not job:
            return JobController.index(error=f"İlan #{job_id} bulunamadı.")
        current_user = SessionManager.get_current_user()
        if not JobController._can_manage(job, current_user):
            return JobController._forbidden_owner_response(current_user)
        success = JobPosting.delete(job_id)
        if success:
            return JobController.index(success=f"İlan #{job_id} başarıyla silindi.")
        return JobController.index(error=f"İlan #{job_id} silinemedi.")
