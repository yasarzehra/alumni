"""
CloudinaryService - Outbound Media & Object Storage Service Adapter
Uses Cloudinary's Signed Upload REST API (zero external Python dependencies)
for profile avatar uploads, media CDN delivery, and Admin storage diagnostics.
"""
import base64
import hashlib
import json
import mimetypes
import os
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from typing import Any, Dict, Optional

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ENV_FILE = os.path.join(BASE_DIR, ".env")
ERROR_LOG_FILE = os.path.join(BASE_DIR, "logs", "error.log")


class CloudinaryService:
    """Provider-agnostic cloud media storage adapter backed by Cloudinary REST API."""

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
        """Returns active Cloudinary configuration from environment + .env."""
        file_env = cls._parse_env_file()

        def _get(key: str, default: str = "") -> str:
            return os.environ.get(key) or file_env.get(key, default)

        cloud_name = _get("CLOUDINARY_CLOUD_NAME", "")
        api_key = _get("CLOUDINARY_API_KEY", "")
        api_secret = _get("CLOUDINARY_API_SECRET", "")
        folder = _get("CLOUDINARY_FOLDER", "iu_alumni")

        configured = bool(
            cloud_name and api_key and api_secret
            and not cloud_name.startswith("your_")
            and not api_key.startswith("your_")
        )
        masked_secret = ("*" * max(6, len(api_secret) - 4) + api_secret[-4:]) if api_secret else "(tanımlı değil)"

        return {
            "cloud_name": cloud_name,
            "api_key": api_key,
            "api_secret": masked_secret if masked else api_secret,
            "folder": folder,
            "endpoint": f"https://api.cloudinary.com/v1_1/{cloud_name}/image/upload" if cloud_name else "",
            "configured": configured,
        }

    @staticmethod
    def _log_error(context: str, error_msg: str) -> None:
        try:
            os.makedirs(os.path.dirname(ERROR_LOG_FILE), exist_ok=True)
            ts = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
            with open(ERROR_LOG_FILE, "a", encoding="utf-8") as f:
                f.write(f"[{ts}] [CLOUDINARY_SERVICE] {context}: {error_msg}\n")
        except Exception:
            pass

    @staticmethod
    def build_avatar_transform_url(secure_url: str, size: int = 256) -> str:
        """Applies Cloudinary CDN auto-crop, face-focus, auto-format & quality optimization."""
        if not secure_url or "/upload/" not in secure_url:
            return secure_url
        return secure_url.replace(
            "/upload/",
            f"/upload/c_fill,g_auto,w_{size},h_{size},q_auto,f_auto/",
            1,
        )

    @classmethod
    def upload_image(
        cls,
        file_payload: str,
        subfolder: str = "avatars",
        public_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Uploads a Data-URI image ('data:image/...;base64,...') or remote HTTP(S) image URL
        to Cloudinary using Signed Upload (SHA-1).
        """
        cfg = cls.get_config(masked=False)
        timestamp_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        provider_label = f"Cloudinary CDN ({cfg['cloud_name']})" if cfg["cloud_name"] else "Cloudinary"

        if not cfg["configured"]:
            err = "Cloudinary yapılandırması eksik (.env içinde CLOUDINARY_CLOUD_NAME, API_KEY ve API_SECRET tanımlanmalı)."
            cls._log_error("CONFIG_ERROR", err)
            return {
                "success": False,
                "message": err,
                "provider": provider_label,
                "timestamp": timestamp_str,
                "error": err,
            }

        payload = (file_payload or "").strip()
        if not payload or not (payload.startswith("data:image/") or payload.startswith("http://") or payload.startswith("https://")):
            return {
                "success": False,
                "message": "Geçerli bir görsel dosyası (PNG, JPG, WEBP, GIF) veya görsel URL'si seçiniz.",
                "provider": provider_label,
                "timestamp": timestamp_str,
                "error": "Invalid image payload",
            }

        ts_unix = str(int(time.time()))
        full_folder = f"{cfg['folder'].strip('/')}/{subfolder.strip('/')}".strip("/")

        sign_params: Dict[str, str] = {
            "folder": full_folder,
            "timestamp": ts_unix,
        }
        if public_id:
            sign_params["public_id"] = public_id
            sign_params["overwrite"] = "true"

        # Cloudinary SHA-1 signature: alphabetically sorted key=value joined by '&' + api_secret
        param_str = "&".join(f"{k}={sign_params[k]}" for k in sorted(sign_params.keys()))
        signature = hashlib.sha1((param_str + cfg["api_secret"]).encode("utf-8")).hexdigest()

        form_fields = {
            "file": payload,
            "api_key": cfg["api_key"],
            "signature": signature,
            **sign_params,
        }
        encoded_body = urllib.parse.urlencode(form_fields).encode("utf-8")
        req = urllib.request.Request(
            cfg["endpoint"],
            data=encoded_body,
            method="POST",
            headers={"Content-Type": "application/x-www-form-urlencoded"},
        )

        try:
            with urllib.request.urlopen(req, timeout=25) as resp:
                raw = resp.read().decode("utf-8")
                data = json.loads(raw)
                secure_url = data.get("secure_url") or data.get("url", "")
                avatar_url = cls.build_avatar_transform_url(secure_url, size=256)
                try:
                    print(f"[CloudinaryService] Uploaded -> public_id={data.get('public_id')} | url={secure_url}")
                except OSError:
                    pass
                return {
                    "success": True,
                    "message": "Görsel başarıyla Cloudinary bulut depolama alanına yüklendi!",
                    "provider": provider_label,
                    "secure_url": secure_url,
                    "avatar_url": avatar_url,
                    "public_id": data.get("public_id", ""),
                    "format": data.get("format", ""),
                    "width": data.get("width", 0),
                    "height": data.get("height", 0),
                    "bytes": data.get("bytes", 0),
                    "folder": full_folder,
                    "timestamp": timestamp_str,
                    "error": None,
                }
        except urllib.error.HTTPError as e:
            err_body = ""
            try:
                err_body = e.read().decode("utf-8", errors="ignore")
                parsed = json.loads(err_body)
                err_msg = parsed.get("error", {}).get("message") or err_body
            except Exception:
                err_msg = err_body or str(e)
            cls._log_error(f"HTTP_{e.code}", err_msg)
            return {
                "success": False,
                "message": f"Cloudinary yükleme hatası (HTTP {e.code}): {err_msg}",
                "provider": provider_label,
                "timestamp": timestamp_str,
                "error": err_msg,
            }
        except Exception as e:
            err_msg = str(e)
            cls._log_error("UPLOAD_FAILED", err_msg)
            return {
                "success": False,
                "message": f"Cloudinary bağlantı hatası: {err_msg}",
                "provider": provider_label,
                "timestamp": timestamp_str,
                "error": err_msg,
            }

    @classmethod
    def upload_local_file(
        cls,
        file_path: str,
        subfolder: str = "tests",
        public_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Reads a local image file, converts to Data URI, and uploads to Cloudinary."""
        if not os.path.isfile(file_path):
            return {
                "success": False,
                "message": f"Yerel dosya bulunamadı: {file_path}",
                "provider": "Cloudinary",
                "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                "error": "FileNotFoundError",
            }
        mime_type, _ = mimetypes.guess_type(file_path)
        if not mime_type or not mime_type.startswith("image/"):
            mime_type = "image/jpeg"
        with open(file_path, "rb") as f:
            b64 = base64.b64encode(f.read()).decode("ascii")
        data_uri = f"data:{mime_type};base64,{b64}"
        return cls.upload_image(data_uri, subfolder=subfolder, public_id=public_id)

    @classmethod
    def upload_sample_campus_image(cls) -> Dict[str, Any]:
        """Uploads the institutional IU Beyazit campus image as a one-click Admin storage test."""
        sample_path = os.path.join(BASE_DIR, "static", "iu_beyazit.jpg")
        return cls.upload_local_file(
            sample_path,
            subfolder="tests",
            public_id=f"iu_beyazit_test_{int(time.time())}",
        )
