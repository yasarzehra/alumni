"""
Web Routes - Presentation Layer
Maps browser HTTP requests to Web Controllers connected to the View Layer.
Organized into Direct (Top-level) and Nested (Hierarchical / Relational) Routes.

Includes:
1. Direct Routes:
   - Users: /users
   - Announcements: /announcements
   - Job Postings: /jobs & /job-postings
   - Applications: /applications
2. Nested Relational Routes:
   - User Jobs: /users/{user_id}/jobs
   - User Announcements: /users/{user_id}/announcements
   - User Applications: /users/{user_id}/applications
   - Job Applications: /jobs/{job_id}/applications
   - Job Apply Form: /jobs/{job_id}/apply
"""
from routes.router import Router
from controllers.user_controller import UserController
from controllers.announcement_controller import AnnouncementController
from controllers.job_controller import JobController
from controllers.application_controller import ApplicationController
from controllers.auth_controller import AuthController
from controllers.admin_controller import AdminController
from controllers.user_profile_controller import UserProfileController


def register_web_routes(router: Router) -> Router:
    """Register all Web browser CRUD routes with the View Layer."""

    # =========================================================================
    # 0. AUTHENTICATION, REGISTRATION & PASSWORD RESET
    # =========================================================================
    router.get('/register', lambda params, body=None: AuthController.register_form())
    router.post('/register', lambda params, body=None: AuthController.register_submit(body or {}))
    router.get('/login', lambda params, body=None: AuthController.login_form())
    router.post('/login', lambda params, body=None: AuthController.login_submit(body or {}))
    router.get('/logout', lambda params, body=None: AuthController.logout())
    router.post('/logout', lambda params, body=None: AuthController.logout())
    router.get('/forgot-password', lambda params, body=None: AuthController.forgot_password_form())
    router.post('/forgot-password', lambda params, body=None: AuthController.forgot_password_submit(body or {}))
    router.get('/reset-password', lambda params, body=None: AuthController.reset_password_form(params.get('token', '')))
    router.get('/reset-password/{token}', lambda params, body=None: AuthController.reset_password_form(params.get('token', '')))
    router.post('/reset-password', lambda params, body=None: AuthController.reset_password_submit(body or {}))

    # =========================================================================
    # 1. DIRECT ROUTES (Resource-Level CRUD)
    # =========================================================================

    # 1.1 User Web Routes (/users)
    router.get('/users/create', lambda params, body=None: UserController.create())
    router.post('/users', lambda params, body=None: UserController.store(body or {}))
    router.get('/users', lambda params, body=None: UserController.index())
    router.get('/users/{id}', lambda params, body=None: UserController.show(params['id']))
    router.get('/users/{id}/edit', lambda params, body=None: UserController.edit(params['id']))
    router.post('/users/{id}', lambda params, body=None: UserController.update(params['id'], body or {}, partial=False))
    router.put('/users/{id}', lambda params, body=None: UserController.update(params['id'], body or {}, partial=False))
    router.patch('/users/{id}', lambda params, body=None: UserController.update(params['id'], body or {}, partial=True))
    router.post('/users/{id}/delete', lambda params, body=None: UserController.destroy(params['id']))
    router.delete('/users/{id}', lambda params, body=None: UserController.destroy(params['id']))

    # 1.2 Announcement Web Routes (/announcements)
    router.get('/announcements/create', lambda params, body=None: AnnouncementController.create())
    router.post('/announcements', lambda params, body=None: AnnouncementController.store(body or {}))
    router.get('/announcements', lambda params, body=None: AnnouncementController.index())
    router.get('/announcements/{id}', lambda params, body=None: AnnouncementController.show(params['id']))
    router.get('/announcements/{id}/edit', lambda params, body=None: AnnouncementController.edit(params['id']))
    router.post('/announcements/{id}', lambda params, body=None: AnnouncementController.update(params['id'], body or {}, partial=False))
    router.put('/announcements/{id}', lambda params, body=None: AnnouncementController.update(params['id'], body or {}, partial=False))
    router.patch('/announcements/{id}', lambda params, body=None: AnnouncementController.update(params['id'], body or {}, partial=True))
    router.post('/announcements/{id}/delete', lambda params, body=None: AnnouncementController.destroy(params['id']))
    router.delete('/announcements/{id}', lambda params, body=None: AnnouncementController.destroy(params['id']))

    # 1.3 Job Postings Web Routes (/jobs & /job-postings)
    for prefix in ['/jobs', '/job-postings']:
        router.get(f'{prefix}/create', lambda params, body=None: JobController.create())
        router.post(f'{prefix}', lambda params, body=None: JobController.store(body or {}))
        router.get(f'{prefix}', lambda params, body=None: JobController.index())
        router.get(f'{prefix}/{{id}}', lambda params, body=None: JobController.show(params['id']))
        router.get(f'{prefix}/{{id}}/edit', lambda params, body=None: JobController.show(params['id']))
        router.post(f'{prefix}/{{id}}', lambda params, body=None: JobController.update(params['id'], body or {}, partial=False))
        router.put(f'{prefix}/{{id}}', lambda params, body=None: JobController.update(params['id'], body or {}, partial=False))
        router.patch(f'{prefix}/{{id}}', lambda params, body=None: JobController.update(params['id'], body or {}, partial=True))
        router.post(f'{prefix}/{{id}}/delete', lambda params, body=None: JobController.destroy(params['id']))
        router.delete(f'{prefix}/{{id}}', lambda params, body=None: JobController.destroy(params['id']))

    # 1.4 Applications Web Routes (/applications)
    router.get('/applications', lambda params, body=None: ApplicationController.index())
    router.post('/applications/{id}/delete', lambda params, body=None: ApplicationController.destroy(params['id']))
    router.delete('/applications/{id}', lambda params, body=None: ApplicationController.destroy(params['id']))

    # =========================================================================
    # 2. NESTED ROUTES (Hierarchical Parent-Child Relationships)
    # =========================================================================

    # 2.1 User's Job Postings: GET /users/{user_id}/jobs
    router.get('/users/{user_id}/jobs', lambda params, body=None: JobController.index(filter_user_id=params['user_id']))

    # 2.2 User's Announcements: GET /users/{user_id}/announcements
    router.get('/users/{user_id}/announcements', lambda params, body=None: AnnouncementController.index())

    # 2.3 User's Job Applications: GET /users/{user_id}/applications
    router.get('/users/{user_id}/applications', lambda params, body=None: ApplicationController.index(filter_user_id=params['user_id']))

    # 2.4 Job's Candidate Applications: GET /jobs/{job_id}/applications
    router.get('/jobs/{job_id}/applications', lambda params, body=None: ApplicationController.index(filter_job_id=params['job_id']))

    # 2.5 Job's Application Form & Submission: GET/POST /jobs/{job_id}/apply
    router.get('/jobs/{job_id}/apply', lambda params, body=None: ApplicationController.apply_form(params['job_id']))
    router.post('/jobs/{job_id}/apply', lambda params, body=None: ApplicationController.submit_application(params['job_id'], body or {}))

    # User-specific pages
    router.get('/profile',                 lambda params, body=None: UserProfileController.profile())
    router.post('/profile/avatar',         lambda params, body=None: UserProfileController.upload_avatar(body or {}))
    router.get('/my-jobs',                lambda params, body=None: UserProfileController.my_jobs())
    router.get('/my-applications',        lambda params, body=None: UserProfileController.my_applications())
    # =========================================================================
    router.get('/admin',                                    lambda params, body=None: AdminController.dashboard())
    router.get('/admin/users',                              lambda params, body=None: AdminController.users_index())
    router.post('/admin/users/{id}/update',                 lambda params, body=None: AdminController.update_user(params['id'], body or {}))
    router.post('/admin/users/{id}/role',                   lambda params, body=None: AdminController.update_user(params['id'], body or {}))
    router.post('/admin/users/{id}/delete',                 lambda params, body=None: AdminController.delete_user(params['id']))
    router.get('/admin/jobs',                               lambda params, body=None: AdminController.jobs_index())
    router.post('/admin/jobs/{id}/delete',                  lambda params, body=None: AdminController.delete_job(params['id']))
    router.get('/admin/announcements',                      lambda params, body=None: AdminController.announcements_index())
    router.post('/admin/announcements/{id}/delete',         lambda params, body=None: AdminController.delete_announcement(params['id']))
    router.get('/admin/applications',                       lambda params, body=None: AdminController.applications_index())
    router.post('/admin/applications/{id}/status',          lambda params, body=None: AdminController.update_application_status(params['id'], body or {}))
    router.post('/admin/applications/{id}/delete',          lambda params, body=None: AdminController.delete_application(params['id']))
    router.get('/admin/mail-test',                          lambda params, body=None: AdminController.mail_test_form())
    router.post('/admin/mail-test',                         lambda params, body=None: AdminController.mail_test_send(body or {}))
    router.get('/admin/storage-test',                       lambda params, body=None: AdminController.storage_test_form())
    router.post('/admin/storage-test',                      lambda params, body=None: AdminController.storage_test_upload(body or {}))

    return router
