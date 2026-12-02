"""
AuthController - Handles user registration, login, and logout workflows for Web and REST API.
"""
from typing import Dict, Any, Optional, Tuple
from models.user import User
from views.view import View
from middlewares.session_middleware import SessionManager
from services.mail_service import MailService


class AuthController:
    """Controller for authentication and registration endpoints."""

    @staticmethod
    def register_form(error: Optional[str] = None, form_data: Optional[Dict[str, Any]] = None) -> str:
        """
        Renders the registration form page.
        Route: GET /register
        """
        departments = User.get_departments()
        return View.render_register(departments=departments, error=error, form_data=form_data)

    @staticmethod
    def register_submit(data: Dict[str, Any]) -> Any:
        """
        Processes web registration form submission and signs the new user in.
        Route: POST /register
        """
        try:
            user = User.register(data)
            mail_res = MailService.send_welcome_email(user)
            token = SessionManager.create_token(user)
            SessionManager.set_current_user(user)
            mail_note = (
                f" ({user['email']} adresine hoş geldiniz e-postası gönderildi.)"
                if mail_res.get("success")
                else ""
            )
            html_body = View.render_users_show(
                user,
                success=f"Hoş geldiniz {user['name']}! Kaydınız başarıyla oluşturuldu ve oturumunuz açıldı.{mail_note}"
            )
            return {
                "html": html_body,
                "cookies": [SessionManager.make_set_cookie_header(token)]
            }
        except ValueError as e:
            departments = User.get_departments()
            return View.render_register(
                departments=departments,
                error=str(e),
                form_data=data
            )

    @staticmethod
    def login_form(error: Optional[str] = None, success: Optional[str] = None, email: str = "") -> str:
        """
        Renders the login form page.
        Route: GET /login
        """
        return View.render_login(error=error, success=success, email=email)

    @staticmethod
    def login_submit(data: Dict[str, Any]) -> Any:
        """
        Authenticates user credentials, sets signed session cookie, and redirects to profile.
        Route: POST /login
        """
        email = str(data.get("email") or "").strip()
        password = str(data.get("password") or "")
        try:
            user = User.authenticate(email, password)
            token = SessionManager.create_token(user)
            SessionManager.set_current_user(user)
            return {
                "redirect": f"/users/{user['id']}",
                "cookies": [SessionManager.make_set_cookie_header(token)]
            }
        except ValueError as e:
            return View.render_login(error=str(e), email=email)

    @staticmethod
    def logout() -> Dict[str, Any]:
        """
        Clears the signed session cookie and redirects to login page.
        Route: GET /logout, POST /logout
        """
        SessionManager.set_current_user(None)
        return {
            "redirect": "/login",
            "cookies": [SessionManager.make_clear_cookie_header()]
        }

    @staticmethod
    def api_register(data: Dict[str, Any]) -> Tuple[int, Dict[str, Any]]:
        """
        REST API endpoint for user registration.
        Route: POST /api/register
        """
        try:
            user = User.register(data)
            mail_res = MailService.send_welcome_email(user)
            return 201, {
                "message": "Kayıt başarıyla tamamlandı.",
                "email_sent": bool(mail_res.get("success")),
                "user": user
            }
        except ValueError as e:
            return 400, {
                "error": "ValidationError",
                "message": str(e)
            }

    @staticmethod
    def api_login(data: Dict[str, Any]) -> Dict[str, Any]:
        """
        REST API endpoint for login. Sets session cookie and returns user + token.
        Route: POST /api/login
        """
        try:
            user = User.authenticate(data.get("email", ""), data.get("password", ""))
            token = SessionManager.create_token(user)
            return {
                "status": 200,
                "json": {
                    "message": "Giriş başarılı.",
                    "user": user,
                    "token": token
                },
                "cookies": [SessionManager.make_set_cookie_header(token)]
            }
        except ValueError as e:
            return {
                "status": 401,
                "json": {
                    "error": "Unauthorized",
                    "message": str(e)
                }
            }

    @staticmethod
    def api_logout() -> Dict[str, Any]:
        """
        REST API endpoint for logout. Clears session cookie.
        Route: POST /api/logout
        """
        return {
            "status": 200,
            "json": {"message": "Çıkış yapıldı."},
            "cookies": [SessionManager.make_clear_cookie_header()]
        }

    @staticmethod
    def api_me() -> Tuple[int, Dict[str, Any]]:
        """
        Returns the currently authenticated session user.
        Route: GET /api/me
        """
        session_user = SessionManager.get_current_user()
        if not session_user:
            return 401, {"error": "Unauthorized", "message": "Aktif oturum bulunamadı."}
        full_user = User.find_by_id(session_user["id"])
        return 200, {"user": full_user or session_user}

    # =========================================================================
    # FORGOT PASSWORD & RESET PASSWORD (WEB & API)
    # =========================================================================

    @staticmethod
    def forgot_password_form(error: Optional[str] = None, success: Optional[str] = None, email: str = "") -> str:
        """
        Renders the 'Forgot Password' request form.
        Route: GET /forgot-password
        """
        return View.render_forgot_password(error=error, success=success, email=email)

    @staticmethod
    def forgot_password_submit(data: Dict[str, Any]) -> str:
        """
        Generates a password reset token and sends the reset link via Mailtrap/SMTP.
        Route: POST /forgot-password
        """
        email = str(data.get("email") or "").strip().lower()
        try:
            reset_info = User.create_password_reset_token(email, expires_minutes=30)
            if reset_info:
                mail_res = MailService.send_password_reset_email(
                    user=reset_info["user"],
                    reset_token=reset_info["token"],
                    expires_minutes=reset_info["expires_minutes"],
                )
                if not mail_res.get("success"):
                    return View.render_forgot_password(
                        error=f"Sıfırlama e-postası gönderilirken bir hata oluştu: {mail_res.get('message')}",
                        email=email,
                    )
            return View.render_forgot_password(
                success=(
                    f"Eğer '{email}' adresi sistemde kayıtlıysa şifre sıfırlama bağlantısı e-posta kutunuza "
                    f"(Mailtrap Sandbox) gönderildi. Bağlantı 30 dakika geçerlidir."
                ),
                email=email,
            )
        except ValueError as e:
            return View.render_forgot_password(error=str(e), email=email)

    @staticmethod
    def reset_password_form(token: str = "", error: Optional[str] = None) -> str:
        """
        Validates the reset token and renders the 'Set New Password' page.
        Routes: GET /reset-password?token=...  or  GET /reset-password/{token}
        """
        token_clean = str(token or "").strip()
        verified = User.verify_password_reset_token(token_clean) if token_clean else None
        if not verified:
            return View.render_reset_password(
                token="",
                error=error or "Şifre sıfırlama bağlantısı geçersiz veya süresi dolmuş. Lütfen yeni bir talep oluşturun.",
                token_valid=False,
            )
        return View.render_reset_password(
            token=token_clean,
            error=error,
            token_valid=True,
            email=verified["user"].get("email", ""),
        )

    @staticmethod
    def reset_password_submit(data: Dict[str, Any]) -> str:
        """
        Processes the new password submission, updates the user's password, and redirects/renders login.
        Route: POST /reset-password
        """
        token = str(data.get("token") or "").strip()
        new_password = str(data.get("password") or "")
        password_confirm = str(data.get("password_confirm") or "")
        try:
            user = User.reset_password_with_token(token, new_password, password_confirm)
            MailService.send_password_changed_email(user)
            return View.render_login(
                success="Şifreniz başarıyla güncellendi! Yeni şifrenizle giriş yapabilirsiniz.",
                email=user.get("email", ""),
            )
        except ValueError as e:
            verified = User.verify_password_reset_token(token) if token else None
            return View.render_reset_password(
                token=token if verified else "",
                error=str(e),
                token_valid=bool(verified),
                email=(verified["user"].get("email", "") if verified else ""),
            )

    @staticmethod
    def api_forgot_password(data: Dict[str, Any]) -> Tuple[int, Dict[str, Any]]:
        """
        REST API endpoint to initiate a password reset email.
        Route: POST /api/forgot-password
        """
        email = str(data.get("email") or "").strip().lower()
        try:
            reset_info = User.create_password_reset_token(email, expires_minutes=30)
            email_sent = False
            if reset_info:
                mail_res = MailService.send_password_reset_email(
                    user=reset_info["user"],
                    reset_token=reset_info["token"],
                    expires_minutes=reset_info["expires_minutes"],
                )
                email_sent = bool(mail_res.get("success"))
                if not email_sent:
                    return 500, {
                        "error": "MailDeliveryError",
                        "message": mail_res.get("message", "E-posta gönderilemedi."),
                    }
            return 200, {
                "message": "Eğer bu e-posta sistemde kayıtlıysa şifre sıfırlama bağlantısı gönderildi.",
                "email_sent": email_sent,
            }
        except ValueError as e:
            return 400, {"error": "ValidationError", "message": str(e)}

    @staticmethod
    def api_reset_password(data: Dict[str, Any]) -> Tuple[int, Dict[str, Any]]:
        """
        REST API endpoint to complete a password reset with token + new password.
        Route: POST /api/reset-password
        """
        token = str(data.get("token") or "").strip()
        new_password = str(data.get("password") or "")
        password_confirm = data.get("password_confirm")
        try:
            user = User.reset_password_with_token(token, new_password, password_confirm)
            MailService.send_password_changed_email(user)
            return 200, {
                "message": "Şifreniz başarıyla güncellendi.",
                "email": user.get("email"),
            }
        except ValueError as e:
            return 400, {"error": "ResetPasswordError", "message": str(e)}
