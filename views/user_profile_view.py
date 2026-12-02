"""
UserProfileView – HTML rendering for a logged-in user's personal pages,
including Cloudinary Avatar upload & preview.
"""
import html
from typing import Optional
from views.layout import Layout


class UserProfileView:
    @staticmethod
    def render_profile(data: dict, success: Optional[str] = None, error: Optional[str] = None) -> str:
        u_name = html.escape(str(data.get("name") or "").strip() or "Üye")
        u_email = html.escape(str(data.get("email") or ""))
        u_role = html.escape(str(data.get("role") or "student").upper())
        u_phone = html.escape(str(data.get("phone") or "—"))
        u_bio = html.escape(str(data.get("bio") or "Henüz biyografi eklenmedi."))
        avatar_url = str(data.get("avatar_url") or "").strip()

        parts = u_name.split()
        initials = "".join(p[0].upper() for p in parts[:2] if p) or "İÜ"

        if avatar_url:
            avatar_block = (
                f'<img src="{html.escape(avatar_url)}" alt="{u_name}" '
                f'style="width:104px; height:104px; border-radius:22px; object-fit:cover; '
                f'border:2.5px solid #d4af37; box-shadow:0 8px 24px rgba(0,0,0,0.45);">'
            )
            cdn_badge = (
                f'<div class="mono" style="font-size:0.78rem; color:#34d399; margin-top:6px;">'
                f'☁️ Cloudinary CDN Aktif • <a href="{html.escape(avatar_url)}" target="_blank" rel="noopener" style="color:#fcd34d;">Görseli Aç ↗</a>'
                f'</div>'
            )
        else:
            avatar_block = (
                f'<div style="width:104px; height:104px; border-radius:22px; '
                f'background:linear-gradient(135deg,#881337,#4c0519); border:2.5px solid #d4af37; '
                f'display:flex; align-items:center; justify-content:center; font-family:\'Cinzel\',serif; '
                f'font-size:2rem; font-weight:800; color:#fff;">{initials}</div>'
            )
            cdn_badge = '<div style="font-size:0.82rem; color:#94a3b8; margin-top:6px;">Henüz profil fotoğrafı yüklenmedi.</div>'

        alert_html = ""
        if success:
            alert_html = (
                f'<div style="margin-bottom:20px; padding:14px 18px; border-radius:12px; '
                f'background:rgba(16,185,129,0.14); border:1px solid rgba(16,185,129,0.45); color:#d1fae5; font-weight:600;">'
                f'✅ {html.escape(success)}</div>'
            )
        elif error:
            alert_html = (
                f'<div style="margin-bottom:20px; padding:14px 18px; border-radius:12px; '
                f'background:rgba(239,68,68,0.14); border:1px solid rgba(239,68,68,0.45); color:#fecaca; font-weight:600;">'
                f'❌ {html.escape(error)}</div>'
            )

        content = f"""
        <div style="display:grid; grid-template-columns: repeat(auto-fit, minmax(320px, 1fr)); gap:22px; align-items:start;">
            <!-- Profil Kartı -->
            <div class="card" style="background:#0f172a; border:1px solid #1e293b; border-radius:16px; padding:24px;">
                <div style="display:flex; align-items:center; gap:20px; margin-bottom:22px; flex-wrap:wrap;">
                    {avatar_block}
                    <div>
                        <span class="badge badge-gold" style="margin-bottom:6px;">{u_role}</span>
                        <h2 style="font-family:'Cinzel',serif; font-size:1.55rem; color:#fff; margin:4px 0;">{u_name}</h2>
                        <div class="mono" style="color:#94a3b8; font-size:0.9rem;">{u_email}</div>
                        {cdn_badge}
                    </div>
                </div>
                <div class="table-responsive">
                    <table>
                        <tr><th>E-posta</th><td>{u_email}</td></tr>
                        <tr><th>Ad Soyad</th><td>{u_name}</td></tr>
                        <tr><th>Telefon</th><td>{u_phone}</td></tr>
                        <tr><th>Biyografi</th><td>{u_bio}</td></tr>
                    </table>
                </div>
            </div>

            <!-- Cloudinary Avatar Yükleme Kartı -->
            <div class="card" style="background:#0f172a; border:1px solid #1e293b; border-radius:16px; padding:24px;">
                <h2 style="font-family:'Cinzel',serif; font-size:1.3rem; color:#fff; margin-bottom:6px;">
                    ☁️ Profil Fotoğrafı Yükle (Cloudinary)
                </h2>
                <p style="color:#94a3b8; font-size:0.88rem; margin-bottom:18px;">
                    Bilgisayarınızdan bir fotoğraf seçin; görsel otomatik olarak <strong>Cloudinary CDN</strong> üzerine yüklenip 256×256 kare avatar olarak optimize edilir.
                </p>

                <form id="avatar-upload-form" method="post" action="/profile/avatar">
                    <input type="hidden" id="avatar_image_data" name="image_data" value="">

                    <div style="margin-bottom:16px;">
                        <label for="avatar_file" style="display:block; font-weight:600; margin-bottom:6px; color:#e2e8f0;">
                            Görsel Dosyası Seç (PNG, JPG, WEBP)
                        </label>
                        <input id="avatar_file" type="file" accept="image/*"
                               style="width:100%; padding:10px; border-radius:10px; border:1px dashed #475569; background:#090e1a; color:#e2e8f0;">
                    </div>

                    <div id="avatar-preview-wrap" style="display:none; margin-bottom:16px; text-align:center;">
                        <img id="avatar-preview-img" src="" alt="Önizleme"
                             style="max-width:140px; max-height:140px; border-radius:16px; border:2px solid #d4af37; object-fit:cover;">
                    </div>

                    <div style="margin-bottom:18px;">
                        <label for="image_url" style="display:block; font-weight:600; margin-bottom:6px; color:#e2e8f0;">
                            veya Görsel URL'si (Opsiyonel)
                        </label>
                        <input id="image_url" name="image_url" type="url" placeholder="https://..."
                               style="width:100%; padding:10px 14px; border-radius:10px; border:1px solid #334155; background:#090e1a; color:#f8fafc;">
                    </div>

                    <button id="avatar-submit-btn" type="submit" class="btn btn-burgundy" style="width:100%; padding:12px; font-weight:700;">
                        ☁️ Cloudinary'ye Yükle ve Kaydet
                    </button>
                </form>
            </div>
        </div>

        <script>
        (function() {{
            const fileInput = document.getElementById('avatar_file');
            const hiddenInput = document.getElementById('avatar_image_data');
            const previewWrap = document.getElementById('avatar-preview-wrap');
            const previewImg = document.getElementById('avatar-preview-img');
            const submitBtn = document.getElementById('avatar-submit-btn');
            if (fileInput) {{
                fileInput.addEventListener('change', function() {{
                    const file = fileInput.files && fileInput.files[0];
                    if (!file) return;
                    if (file.size > 4 * 1024 * 1024) {{
                        alert('Dosya boyutu en fazla 4 MB olabilir.');
                        fileInput.value = '';
                        return;
                    }}
                    submitBtn.disabled = true;
                    submitBtn.textContent = 'Görsel hazırlanıyor...';
                    const reader = new FileReader();
                    reader.onload = function(e) {{
                        hiddenInput.value = e.target.result || '';
                        previewImg.src = hiddenInput.value;
                        previewWrap.style.display = 'block';
                        submitBtn.disabled = false;
                        submitBtn.textContent = "☁️ Cloudinary'ye Yükle ve Kaydet";
                    }};
                    reader.readAsDataURL(file);
                }});
            }}
        }})();
        </script>
        """
        return Layout.render(
            title="Benim Profilim",
            active_nav="profile",
            content=content,
            subtitle="Kişisel bilgilerinizi ve Cloudinary bulut profil fotoğrafınızı yönetin.",
            alert_html=alert_html,
        )

    @staticmethod
    def render_jobs(jobs: list) -> str:
        rows = ""
        for j in jobs:
            rows += f"""
            <tr>
                <td>{j['id']}</td>
                <td>{html.escape(str(j['title']))}</td>
                <td>{html.escape(str(j['company_name']))}</td>
                <td>{html.escape(str(j['employment_type']))}</td>
                <td>{html.escape(str(j['status']))}</td>
                <td>{html.escape(str(j['created_at']))}</td>
            </tr>
            """
        table_html = f"""
        <h2>İlanlarım</h2>
        <div class='table-responsive'>
            <table>
                <thead><tr><th>ID</th><th>Başlık</th><th>Şirket</th><th>Tip</th><th>Durum</th><th>Oluşturulma</th></tr></thead>
                <tbody>{rows}</tbody>
            </table>
        </div>
        """
        return Layout.render(title="İlanlarım", active_nav="my_jobs", content=table_html)

    @staticmethod
    def render_applications(apps: list) -> str:
        rows = ""
        for a in apps:
            rows += f"""
            <tr>
                <td>{a['id']}</td>
                <td>{html.escape(str(a['job_title']))}</td>
                <td>{html.escape(str(a['status']))}</td>
                <td>{html.escape(str(a['created_at']))}</td>
            </tr>
            """
        table_html = f"""
        <h2>Başvurularım</h2>
        <div class='table-responsive'>
            <table>
                <thead><tr><th>ID</th><th>İlan</th><th>Durum</th><th>Oluşturulma</th></tr></thead>
                <tbody>{rows}</tbody>
            </table>
        </div>
        """
        return Layout.render(title="Başvurularım", active_nav="my_applications", content=table_html)
