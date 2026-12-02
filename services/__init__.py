"""
Outbound Services Layer
Contains external service adapters:
- MailService (Mailtrap / SMTP transactional emails)
- CloudinaryService (Cloudinary cloud media storage & CDN)
"""
from services.mail_service import MailService
from services.cloudinary_service import CloudinaryService

__all__ = ["MailService", "CloudinaryService"]
