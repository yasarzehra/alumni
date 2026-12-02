"""
MailService - Outbound Mailing Service Layer (Mailtrap / SMTP Adapter)
Loads SMTP configuration from .env / environment variables and sends
institutional HTML + plain-text emails via Mailtrap Sandbox or SMTP.
"""
import html
import os
import smtplib
import ssl
import threading
from datetime import datetime, timezone
from email.message import EmailMessage
from email.utils import formataddr
from typing import Any, Dict, Optional

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ENV_FILE = os.path.join(BASE_DIR, ".env")
ERROR_LOG_FILE = os.path.join(BASE_DIR, "logs", "error.log")


class MailService:
    """Provider-agnostic SMTP / Mailtrap mailing service."""

    @staticmethod
    def _parse_env_file() -> Dict[str, str]:
        values: Dict[str, str] = {}
        if not os.path.exists(ENV_FILE):
            return values
        try:
            with open(ENV_FILE, "r", encoding="utf-8") as f:
                for raw_line in f:
                    line = raw_line.strip()
                    if not line or line.startswith("#") or "=" not in line:
                        continue
                    key, val = line.split("=", 1)
                    key = key.strip()
                    val = val.strip()
                    if len(val) >= 2 and ((val[0] == '"' and val[-1] == '"') or (val[0] == "'" and val[-1] == "'")):
                        val = val[1:-1]
                    values[key] = val
        except Exception:
            pass
        return values

    @classmethod
    def get_config(cls, masked: bool = True) -> Dict[str, Any]:
        """Returns current mailing configuration from environment + .env."""
        file_env = cls._parse_env_file()

        def _get(key: str, default: str = "") -> str:
            return os.environ.get(key) or file_env.get(key, default)

        mailer = _get("MAIL_MAILER", "smtp").lower()
        host = _get("MAIL_HOST", "sandbox.smtp.mailtrap.io")
        port_raw = _get("MAIL_PORT", "587")
        try:
            port = int(port_raw)
        except ValueError:
            port = 587
        username = _get("MAIL_USERNAME", "")
        password = _get("MAIL_PASSWORD", "")
        encryption = _get("MAIL_ENCRYPTION", "tls").lower()
        from_address = _get("MAIL_FROM_ADDRESS", "noreply@alumni.istanbul.edu.tr")
        from_name = _get("MAIL_FROM_NAME", "İstanbul Üniversitesi Mezunlar Platformu")

        configured = bool(host and username and password and not username.startswith("your_"))
        masked_pw = ("*" * max(4, len(password) - 4) + password[-4:]) if password else "(tanımlı değil)"

        return {
            "mailer": mailer,
            "host": host,
            "port": port,
            "username": username,
            "password": masked_pw if masked else password,
            "encryption": encryption,
            "from_address": from_address,
            "from_name": from_name,
            "configured": configured,
        }

    @staticmethod
    def _log_error(context: str, error_msg: str) -> None:
        try:
            os.makedirs(os.path.dirname(ERROR_LOG_FILE), exist_ok=True)
            ts = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
            with open(ERROR_LOG_FILE, "a", encoding="utf-8") as f:
                f.write(f"[{ts}] [MAIL_SERVICE] {context}: {error_msg}\n")
        except Exception:
            pass

    @staticmethod
    def _build_institutional_html(title: str, body_html: str, badge_text: str = "İÜ Mezun Platformu") -> str:
        safe_title = html.escape(title)
        safe_badge = html.escape(badge_text)
        return f"""<!DOCTYPE html>
<html lang="tr">
<head>
  <meta charset="UTF-8">
  <title>{safe_title}</title>
</head>
<body style="margin:0; padding:24px; background-color:#0d1525; font-family:'Segoe UI', Arial, sans-serif; color:#f8fafc;">
  <table role="presentation" width="100%" cellspacing="0" cellpadding="0" style="max-width:600px; margin:0 auto; background-color:#0f172a; border:1px solid #1e293b; border-radius:14px; overflow:hidden;">
    <tr>
      <td style="background:linear-gradient(135deg,#881337,#4c0519); padding:24px 28px; border-bottom:3px solid #d4af37;">
        <div style="font-size:11px; letter-spacing:1.6px; text-transform:uppercase; color:#fcd34d; font-weight:700; margin-bottom:6px;">
          🏛️ {safe_badge}
        </div>
        <h1 style="margin:0; font-size:21px; color:#ffffff; font-weight:700;">{safe_title}</h1>
      </td>
    </tr>
    <tr>
      <td style="padding:26px 28px; font-size:15px; line-height:1.65; color:#e2e8f0;">
        {body_html}
      </td>
    </tr>
    <tr>
      <td style="padding:16px 28px; background-color:#090e1a; border-top:1px solid #1e293b; font-size:12px; color:#94a3b8;">
        İstanbul Üniversitesi Mezun Bilgi &amp; Kariyer Ağı Platformu (1453) • Bu e-posta sistem tarafından otomatik oluşturulmuştur.
      </td>
    </tr>
  </table>
</body>
</html>"""

    @classmethod
    def send_email(
        cls,
        to_email: str,
        subject: str,
        text_body: str,
        html_body: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Sends an email synchronously via configured Mailtrap / SMTP provider."""
        cfg = cls.get_config(masked=False)
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        provider_label = f"{cfg['host']}:{cfg['port']} ({cfg['mailer'].upper()})"

        to_email = (to_email or "").strip()
        if not to_email or "@" not in to_email:
            return {
                "success": False,
                "message": "Geçerli bir alıcı e-posta adresi girilmelidir.",
                "provider": provider_label,
                "to": to_email,
                "subject": subject,
                "timestamp": timestamp,
                "error": "Invalid recipient email",
            }

        if cfg["mailer"] == "log":
            print(f"[MailService:LOG] To={to_email} | Subject={subject}\n{text_body}")
            return {
                "success": True,
                "message": f"E-posta yerel log modunda kaydedildi (To: {to_email}).",
                "provider": "LOCAL_LOG",
                "to": to_email,
                "subject": subject,
                "timestamp": timestamp,
                "error": None,
            }

        if not cfg["configured"]:
            err = "SMTP yapılandırması eksik (.env içinde MAIL_USERNAME / MAIL_PASSWORD tanımlanmalı)."
            cls._log_error("CONFIG_ERROR", err)
            return {
                "success": False,
                "message": err,
                "provider": provider_label,
                "to": to_email,
                "subject": subject,
                "timestamp": timestamp,
                "error": err,
            }

        msg = EmailMessage()
        msg["Subject"] = subject
        msg["From"] = formataddr((cfg["from_name"], cfg["from_address"]))
        msg["To"] = to_email
        msg.set_content(text_body, subtype="plain", charset="utf-8")
        if html_body:
            msg.add_alternative(html_body, subtype="html", charset="utf-8")

        try:
            if cfg["encryption"] == "ssl" and cfg["port"] == 465:
                context = ssl.create_default_context()
                with smtplib.SMTP_SSL(cfg["host"], cfg["port"], timeout=15, context=context) as server:
                    server.ehlo()
                    server.login(cfg["username"], cfg["password"])
                    server.send_message(msg)
            else:
                with smtplib.SMTP(cfg["host"], cfg["port"], timeout=15) as server:
                    server.ehlo()
                    if cfg["encryption"] == "tls":
                        context = ssl.create_default_context()
                        server.starttls(context=context)
                        server.ehlo()
                    server.login(cfg["username"], cfg["password"])
                    server.send_message(msg)

            try:
                print(f"[MailService:SMTP] Sent -> To={to_email} | Subject='{subject}' via {cfg['host']}:{cfg['port']}")
            except OSError:
                pass
            return {
                "success": True,
                "message": f"E-posta başarıyla Mailtrap/SMTP sunucusuna iletildi ({to_email}).",
                "provider": provider_label,
                "to": to_email,
                "subject": subject,
                "timestamp": timestamp,
                "error": None,
            }
        except Exception as e:
            err_str = str(e)
            cls._log_error(f"SMTP_SEND_FAILED to={to_email}", err_str)
            try:
                print(f"[MailService:ERROR] Failed to send to {to_email}: {err_str}")
            except OSError:
                pass
            return {
                "success": False,
                "message": f"E-posta gönderilemedi: {err_str}",
                "provider": provider_label,
                "to": to_email,
                "subject": subject,
                "timestamp": timestamp,
                "error": err_str,
            }

    @classmethod
    def send_async(
        cls,
        to_email: str,
        subject: str,
        text_body: str,
        html_body: Optional[str] = None,
    ) -> None:
        """Non-blocking background dispatch for transactional app notifications."""
        t = threading.Thread(
            target=cls.send_email,
            args=(to_email, subject, text_body, html_body),
            daemon=True,
        )
        t.start()

    # =========================================================================
    # TRANSACTIONAL EMAIL HELPERS
    # =========================================================================

    @classmethod
    def get_app_url(cls) -> str:
        """Returns configured APP_URL from environment or .env (default: http://localhost)."""
        file_env = cls._parse_env_file()
        return (os.environ.get("APP_URL") or file_env.get("APP_URL") or "http://localhost").rstrip("/")

    @classmethod
    def send_welcome_email(cls, user: Dict[str, Any]) -> Dict[str, Any]:
        """Dispatches welcome email via Mailtrap/SMTP after user registration."""
        to_email = str(user.get("email") or "").strip()
        if not to_email:
            return {"success": False, "message": "Alıcı e-posta adresi bulunamadı.", "error": "Empty email"}
        name = str(user.get("name") or to_email)
        role = str(user.get("role") or "student")
        role_label = {"student": "Öğrenci", "alumni": "Mezun", "coordinator": "Koordinatör", "admin": "Yönetici"}.get(role, role)
        app_url = cls.get_app_url()
        profile_url = f"{app_url}/profile"
        login_url = f"{app_url}/login"

        subject = "İstanbul Üniversitesi Mezun Platformuna Hoş Geldiniz!"
        text_body = (
            f"Merhaba {name},\n\n"
            f"İstanbul Üniversitesi Mezun Bilgi & Kariyer Ağı Platformuna kaydınız başarıyla oluşturuldu.\n"
            f"E-posta: {to_email}\n"
            f"Rolünüz: {role_label} ({role})\n\n"
            f"Profilinizi görüntülemek için: {profile_url}\n"
            f"Giriş sayfası: {login_url}\n\n"
            f"Saygılarımızla,\nİstanbul Üniversitesi Mezunlar Platformu"
        )
        body_html = (
            f"<p>Merhaba <strong>{html.escape(name)}</strong>,</p>"
            f"<p>İstanbul Üniversitesi Mezun Bilgi &amp; Kariyer Ağı Platformuna kaydınız başarıyla oluşturuldu. "
            f"1453'ten günümüze uzanan köklü İÜ ağına hoş geldiniz!</p>"
            f"<div style='background:#090e1a; border:1px solid #1e293b; border-radius:10px; padding:14px 18px; margin:16px 0;'>"
            f"<strong>Üye Adı:</strong> {html.escape(name)}<br>"
            f"<strong>E-posta:</strong> {html.escape(to_email)}<br>"
            f"<strong>Hesap Rolü:</strong> <span style='color:#fcd34d;'>{html.escape(role_label)}</span>"
            f"</div>"
            f"<p>Kariyer ilanlarına başvurabilir, duyuruları takip edebilir ve profil bilgilerinizi güncelleyebilirsiniz.</p>"
            f"<div style='margin:22px 0 8px;'>"
            f"<a href='{html.escape(profile_url)}' style='display:inline-block; background:#881337; color:#ffffff; "
            f"text-decoration:none; font-weight:700; padding:12px 22px; border-radius:10px; border:1px solid #d4af37;'>"
            f"🏛️ Profilime Git &rarr;</a>"
            f"</div>"
        )
        html_body = cls._build_institutional_html(subject, body_html, badge_text="Kayıt Onayı & Hoş Geldiniz")
        return cls.send_email(to_email, subject, text_body, html_body)

    @classmethod
    def send_password_reset_email(
        cls,
        user: Dict[str, Any],
        reset_token: str,
        expires_minutes: int = 30,
    ) -> Dict[str, Any]:
        """Sends a secure password reset email containing a single-use reset link."""
        to_email = str(user.get("email") or "").strip()
        if not to_email:
            return {"success": False, "message": "Alıcı e-posta adresi bulunamadı.", "error": "Empty email"}
        name = str(user.get("name") or to_email)
        app_url = cls.get_app_url()
        reset_url = f"{app_url}/reset-password?token={reset_token}"

        subject = "Şifre Sıfırlama Talebi — İÜ Mezun Platformu"
        text_body = (
            f"Merhaba {name},\n\n"
            f"İstanbul Üniversitesi Mezun Platformu hesabınız için şifre sıfırlama talebi alındı.\n"
            f"Yeni şifrenizi belirlemek için aşağıdaki bağlantıya tıklayın (bağlantı {expires_minutes} dakika geçerlidir):\n\n"
            f"{reset_url}\n\n"
            f"Bu talebi siz oluşturmadıysanız bu e-postayı güvenle yok sayabilirsiniz.\n\n"
            f"Saygılarımızla,\nİstanbul Üniversitesi Mezunlar Platformu"
        )
        body_html = (
            f"<p>Merhaba <strong>{html.escape(name)}</strong>,</p>"
            f"<p>İstanbul Üniversitesi Mezun Bilgi &amp; Kariyer Ağı hesabınız için bir <strong>şifre sıfırlama talebi</strong> aldık.</p>"
            f"<div style='margin:22px 0; text-align:center;'>"
            f"<a href='{html.escape(reset_url)}' style='display:inline-block; background:linear-gradient(135deg,#881337,#9f1239); "
            f"color:#ffffff; text-decoration:none; font-weight:700; padding:13px 26px; border-radius:10px; border:1px solid #d4af37; font-size:15px;'>"
            f"🔐 Şifremi Sıfırla</a>"
            f"</div>"
            f"<div style='background:#090e1a; border:1px solid #1e293b; border-radius:10px; padding:14px 16px; margin:16px 0; font-size:13px;'>"
            f"<div style='color:#94a3b8; margin-bottom:6px;'>Buton çalışmıyorsa aşağıdaki bağlantıyı tarayıcınıza yapıştırın:</div>"
            f"<a href='{html.escape(reset_url)}' style='color:#fcd34d; word-break:break-all;'>{html.escape(reset_url)}</a>"
            f"</div>"
            f"<p style='font-size:13px; color:#94a3b8;'>⏱️ Bu tek kullanımlık güvenlik bağlantısı <strong>{expires_minutes} dakika</strong> süreyle geçerlidir. "
            f"Eğer şifre sıfırlama talebinde bulunmadıysanız bu e-postayı dikkate almayınız.</p>"
        )
        html_body = cls._build_institutional_html("Şifre Sıfırlama Talebi", body_html, badge_text="Hesap Güvenliği")
        return cls.send_email(to_email, subject, text_body, html_body)

    @classmethod
    def send_password_changed_email(cls, user: Dict[str, Any]) -> None:
        """Notifies user asynchronously that their password was successfully changed."""
        to_email = str(user.get("email") or "").strip()
        if not to_email:
            return
        name = str(user.get("name") or to_email)
        now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        subject = "Şifreniz Başarıyla Güncellendi — İÜ Mezun Platformu"
        text_body = (
            f"Merhaba {name},\n\n"
            f"İstanbul Üniversitesi Mezun Platformu hesabınızın şifresi {now_str} tarihinde başarıyla güncellendi.\n"
            f"Bu işlem bilginiz dışında gerçekleştiyse lütfen hemen sistem yöneticisi ile iletişime geçiniz.\n\n"
            f"İstanbul Üniversitesi Mezunlar Platformu"
        )
        body_html = (
            f"<p>Merhaba <strong>{html.escape(name)}</strong>,</p>"
            f"<p>Hesabınızın şifresi <strong>{html.escape(now_str)}</strong> tarihinde başarıyla değiştirildi.</p>"
            f"<p style='font-size:13px; color:#94a3b8;'>Bu işlem size ait değilse lütfen derhal sistem yöneticisi ile iletişime geçiniz.</p>"
        )
        html_body = cls._build_institutional_html("Şifreniz Güncellendi", body_html, badge_text="Güvenlik Bildirimi")
        cls.send_async(to_email, subject, text_body, html_body)

    @classmethod
    def send_account_status_email(cls, to_email: str, name: str, role: str, status: str) -> None:
        """Notifies user asynchronously when an admin updates their role or status."""
        if not to_email:
            return
        subject = "Hesap Rol / Durum Güncellemesi — İÜ Alumni"
        text_body = (
            f"Merhaba {name or to_email},\n\n"
            f"Hesap bilgileriniz sistem yöneticisi tarafından güncellendi.\n"
            f"Yeni Rol: {role}\n"
            f"Hesap Durumu: {status}\n\n"
            f"İstanbul Üniversitesi Mezunlar Platformu"
        )
        body_html = (
            f"<p>Merhaba <strong>{html.escape(name or to_email)}</strong>,</p>"
            f"<p>Platform hesabınız sistem yöneticisi tarafından güncellendi:</p>"
            f"<div style='background:#090e1a; border:1px solid #1e293b; border-radius:10px; padding:14px 18px; margin:16px 0;'>"
            f"<strong>Yeni Rol:</strong> <span style='color:#fcd34d;'>{html.escape(role)}</span><br>"
            f"<strong>Hesap Durumu:</strong> <span style='color:#34d399;'>{html.escape(status)}</span>"
            f"</div>"
        )
        html_body = cls._build_institutional_html(subject, body_html, badge_text="Hesap Bildirimi")
        cls.send_async(to_email, subject, text_body, html_body)

    @classmethod
    def send_job_application_email(
        cls,
        applicant_email: str,
        applicant_name: str,
        job_title: str,
        company_name: str,
        application_id: int,
    ) -> None:
        """Sends job application confirmation asynchronously."""
        if not applicant_email:
            return
        subject = f"Başvurunuz Alındı: {job_title} ({company_name})"
        text_body = (
            f"Merhaba {applicant_name or applicant_email},\n\n"
            f"'{job_title}' ({company_name}) ilanı için yaptığınız başvuru (#{application_id}) başarıyla kaydedildi.\n\n"
            f"Başvurunuzun durumunu 'Başvurularım' sayfasından takip edebilirsiniz.\n\n"
            f"Başarılar dileriz,\nİstanbul Üniversitesi Mezunlar Platformu"
        )
        body_html = (
            f"<p>Merhaba <strong>{html.escape(applicant_name or applicant_email)}</strong>,</p>"
            f"<p>Kariyer panosu üzerinden yaptığınız başvuru başarıyla kaydedildi:</p>"
            f"<div style='background:#090e1a; border:1px solid #1e293b; border-radius:10px; padding:14px 18px; margin:16px 0;'>"
            f"<strong>Başvuru No:</strong> #{application_id}<br>"
            f"<strong>İlan:</strong> {html.escape(job_title)}<br>"
            f"<strong>Kurum:</strong> {html.escape(company_name)}"
            f"</div>"
            f"<p>Başvurunuzun durumunu profilinizdeki <strong>Başvurularım</strong> sayfasından takip edebilirsiniz.</p>"
        )
        html_body = cls._build_institutional_html("İş Başvurunuz Alındı", body_html, badge_text="Kariyer Panosu")
        cls.send_async(applicant_email, subject, text_body, html_body)

    @classmethod
    def send_test_email(
        cls,
        to_email: str,
        subject: str,
        message: str,
        triggered_by: str = "Admin",
    ) -> Dict[str, Any]:
        """Synchronous test email triggered from the Admin Panel Mail Test tool."""
        clean_subject = (subject or "").strip() or "İÜ Alumni — Mailtrap SMTP Test E-postası"
        clean_message = (message or "").strip() or "Bu mesaj İstanbul Üniversitesi Mezun Platformu Admin Paneli üzerinden Mailtrap entegrasyonunu doğrulamak için gönderilmiştir."
        now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        text_body = (
            f"{clean_message}\n\n"
            f"---\n"
            f"Gönderen: {triggered_by}\n"
            f"Zaman: {now_str}\n"
            f"Platform: İstanbul Üniversitesi Mezun Platformu (Mailtrap Sandbox Test)"
        )
        safe_msg_html = html.escape(clean_message).replace("\n", "<br>")
        body_html = (
            f"<p>{safe_msg_html}</p>"
            f"<div style='background:#090e1a; border:1px solid #1e293b; border-radius:10px; padding:14px 18px; margin-top:18px; font-size:13px; color:#cbd5e1;'>"
            f"<strong>🧪 Test Kaynağı:</strong> Admin Paneli — Mail Test<br>"
            f"<strong>👤 Tetikleyen Yönetici:</strong> {html.escape(triggered_by)}<br>"
            f"<strong>🕒 Gönderim Zamanı:</strong> {now_str}"
            f"</div>"
        )
        html_body = cls._build_institutional_html(clean_subject, body_html, badge_text="Mailtrap SMTP Testi")
        return cls.send_email(to_email=to_email, subject=clean_subject, text_body=text_body, html_body=html_body)
