"""
AdminView – HTML rendering for the admin panel of the alumni platform.
Includes Dashboard, Users, Jobs, Announcements, Applications, and Mailtrap Mail Test.
All UI follows the existing IU dark theme and uses the Layout.render helper.
"""
import html
from typing import Any, Dict, Optional
from views.layout import Layout


class AdminView:
    @staticmethod
    def _admin_subnav(active_tab: str) -> str:
        tabs = [
            ("dashboard", "/admin", "📊 Genel Bakış"),
            ("users", "/admin/users", "👥 Kullanıcılar"),
            ("jobs", "/admin/jobs", "💼 İlanlar"),
            ("announcements", "/admin/announcements", "📢 Duyurular"),
            ("applications", "/admin/applications", "📝 Başvurular"),
            ("mail_test", "/admin/mail-test", "📧 Mail Test (Mailtrap)"),
            ("storage_test", "/admin/storage-test", "☁️ Medya Test (Cloudinary)"),
        ]
        links = []
        for key, href, label in tabs:
            is_active = key == active_tab
            style = (
                "background: linear-gradient(135deg, #881337, #9f1239); color: #fff; border: 1px solid #d4af37;"
                if is_active
                else "background: #0f172a; color: #cbd5e1; border: 1px solid #1e293b;"
            )
            links.append(
                f'<a href="{href}" style="display:inline-flex; align-items:center; gap:6px; '
                f'padding:9px 15px; border-radius:10px; text-decoration:none; font-size:0.9rem; '
                f'font-weight:600; transition:all 0.2s; {style}">{label}</a>'
            )
        return (
            '<div style="display:flex; flex-wrap:wrap; gap:10px; margin-bottom:24px; '
            'padding:14px; background:#090e1a; border:1px solid #1e293b; border-radius:14px;">'
            + "".join(links)
            + "</div>"
        )

    @staticmethod
    def render_dashboard(stats: dict) -> str:
        # Stat cards
        cards_html = ""
        cards = [
            ("Kullanıcı", stats.get("total_users", 0), "badge-burgundy", "/admin/users"),
            ("İlan", stats.get("total_jobs", 0), "badge-gold", "/admin/jobs"),
            ("Duyuru", stats.get("total_announcements", 0), "badge-blue", "/admin/announcements"),
            ("Başvuru", stats.get("total_applications", 0), "badge-purple", "/admin/applications"),
        ]
        for title, count, badge_cls, href in cards:
            cards_html += f'''
            <a href="{href}" class="item-card" style="flex:1; min-width:200px; text-decoration:none; color:inherit;">
                <h3 class="mono" style="font-size:1.1rem; margin-bottom:8px;">{title}</h3>
                <div class="badge {badge_cls}" style="font-size:1.6rem;">{count}</div>
            </a>
            '''
        # Role breakdown
        role_parts = []
        for role, cnt in stats.get("role_counts", {}).items():
            role_parts.append(f"<span class='badge badge-green'>{html.escape(str(role).title())}: {cnt}</span>")
        role_breakdown = " ".join(role_parts)

        def table(headers, rows):
            ths = "".join(f"<th>{h}</th>" for h in headers)
            trs = "".join(
                "<tr>" + "".join(f"<td>{html.escape(str(cell))}</td>" for cell in row) + "</tr>"
                for row in rows
            )
            return f"<div class='table-responsive'><table><thead><tr>{ths}</tr></thead><tbody>{trs}</tbody></table></div>"

        recent_users = [
            (u["id"], u["email"], u["role"], u["status"], u["created_at"], u.get("name", ""))
            for u in stats.get("recent_users", [])
        ]
        recent_jobs = [
            (j["id"], j["title"], j["company_name"], j["employment_type"], j["status"], j["created_at"])
            for j in stats.get("recent_jobs", [])
        ]
        recent_anns = [
            (a["id"], a["title"], a["category"], a["status"], a["created_at"])
            for a in stats.get("recent_announcements", [])
        ]
        recent_apps = [
            (app["id"], app["job_title"], app["applicant"], app["status"], app["created_at"])
            for app in stats.get("recent_applications", [])
        ]
        content = f"""
        {AdminView._admin_subnav("dashboard")}
        <section class='item-grid'>
            {cards_html}
        </section>
        <div class='alert alert-success' style="margin:18px 0;">Rol Dağılımı: {role_breakdown}</div>
        <h2 style="margin:22px 0 10px;">Son Kullanıcılar</h2>
        {table(['ID','E-posta','Rol','Durum','Oluşturulma','İsim'], recent_users)}
        <h2 style="margin:22px 0 10px;">Son İlanlar</h2>
        {table(['ID','Başlık','Şirket','Tip','Durum','Oluşturulma'], recent_jobs)}
        <h2 style="margin:22px 0 10px;">Son Duyurular</h2>
        {table(['ID','Başlık','Kategori','Durum','Oluşturulma'], recent_anns)}
        <h2 style="margin:22px 0 10px;">Son Başvurular</h2>
        {table(['ID','İlan','Aday','Durum','Oluşturulma'], recent_apps)}
        """
        return Layout.render(
            title="Admin Paneli",
            active_nav="admin",
            content=content,
            subtitle="Veri Yönetimi, İstatistikler ve Sistem Araçları",
            actions='<a href="/admin/mail-test" class="btn btn-burgundy">📧 Mailtrap Testi</a>',
        )

    @staticmethod
    def render_users(users: list) -> str:
        rows_html = ""
        for u in users:
            uid = u["id"]
            email = u["email"]
            name = u.get("name", "")
            role = u["role"]
            status = u["status"]
            role_options = "".join(
                f"<option value='{r}'{' selected' if r == role else ''}>{r.title()}</option>"
                for r in ["student", "alumni", "coordinator", "admin"]
            )
            status_options = "".join(
                f"<option value='{s}'{' selected' if s == status else ''}>{s.title()}</option>"
                for s in ["active", "pending", "suspended"]
            )
            rows_html += f"""
            <tr>
                <td>{uid}</td>
                <td>{html.escape(email)}</td>
                <td>{html.escape(name)}</td>
                <td>
                    <form method='post' action='/admin/users/{uid}/update' style='display:inline;'>
                        <select name='role' class='form-control' style='display:inline;width:auto;'>{role_options}</select>
                        <select name='status' class='form-control' style='display:inline;width:auto;'>{status_options}</select>
                        <button class='btn btn-burgundy btn-sm' type='submit'>Kaydet</button>
                    </form>
                </td>
                <td>
                    <form method='post' action='/admin/users/{uid}/delete' onsubmit="return confirm('Silinsin mi?');" style='display:inline;'>
                        <button class='btn btn-danger btn-sm' type='submit'>Sil</button>
                    </form>
                </td>
            </tr>
            """
        table_html = f"""
        {AdminView._admin_subnav("users")}
        <h2 style="margin-bottom:14px;">Kullanıcı Yönetimi</h2>
        <div class='table-responsive'>
            <table>
                <thead><tr><th>ID</th><th>E-posta</th><th>İsim</th><th>Rol &amp; Durum</th><th>Sil</th></tr></thead>
                <tbody>{rows_html}</tbody>
            </table>
        </div>
        """
        return Layout.render(title="Kullanıcılar — Admin", active_nav="admin", content=table_html)

    @staticmethod
    def render_jobs(jobs: list) -> str:
        rows = ""
        for j in jobs:
            jid = j["id"]
            title = j["title"]
            company = j["company_name"]
            etype = j["employment_type"]
            status = j["status"]
            author = j.get("author", "")
            rows += f"""
            <tr>
                <td>{jid}</td>
                <td>{html.escape(str(title))}</td>
                <td>{html.escape(str(company))}</td>
                <td>{html.escape(str(etype))}</td>
                <td>{html.escape(str(status))}</td>
                <td>{html.escape(str(author))}</td>
                <td>
                    <form method='post' action='/admin/jobs/{jid}/delete' onsubmit="return confirm('Sil?');" style='display:inline;'>
                        <button class='btn btn-danger btn-sm' type='submit'>Sil</button>
                    </form>
                </td>
            </tr>
            """
        table_html = f"""
        {AdminView._admin_subnav("jobs")}
        <h2 style="margin-bottom:14px;">İlan Yönetimi</h2>
        <div class='table-responsive'>
            <table>
                <thead><tr><th>ID</th><th>Başlık</th><th>Şirket</th><th>Tip</th><th>Durum</th><th>Yazar</th><th>Sil</th></tr></thead>
                <tbody>{rows}</tbody>
            </table>
        </div>
        """
        return Layout.render(title="İlanlar — Admin", active_nav="admin", content=table_html)

    @staticmethod
    def render_announcements(announcements: list) -> str:
        rows = ""
        for a in announcements:
            aid = a["id"]
            title = a["title"]
            cat = a["category"]
            status = a["status"]
            author = a.get("author_name", "")
            rows += f"""
            <tr>
                <td>{aid}</td>
                <td>{html.escape(str(title))}</td>
                <td>{html.escape(str(cat))}</td>
                <td>{html.escape(str(status))}</td>
                <td>{html.escape(str(author))}</td>
                <td>
                    <form method='post' action='/admin/announcements/{aid}/delete' onsubmit="return confirm('Sil?');" style='display:inline;'>
                        <button class='btn btn-danger btn-sm' type='submit'>Sil</button>
                    </form>
                </td>
            </tr>
            """
        table_html = f"""
        {AdminView._admin_subnav("announcements")}
        <h2 style="margin-bottom:14px;">Duyuru Yönetimi</h2>
        <div class='table-responsive'>
            <table>
                <thead><tr><th>ID</th><th>Başlık</th><th>Kategori</th><th>Durum</th><th>Yazar</th><th>Sil</th></tr></thead>
                <tbody>{rows}</tbody>
            </table>
        </div>
        """
        return Layout.render(title="Duyurular — Admin", active_nav="admin", content=table_html)

    @staticmethod
    def render_applications(apps: list) -> str:
        rows = ""
        for a in apps:
            aid = a["id"]
            job = a["job_title"]
            company = a.get("company_name", "")
            applicant = a["applicant"]
            status = a["status"]
            status_opts = "".join(
                f"<option value='{s}'{' selected' if s == status else ''}>{s.title()}</option>"
                for s in ["pending", "reviewed", "accepted", "rejected"]
            )
            rows += f"""
            <tr>
                <td>{aid}</td>
                <td>{html.escape(str(job))} ({html.escape(str(company))})</td>
                <td>{html.escape(str(applicant))}</td>
                <td>
                    <form method='post' action='/admin/applications/{aid}/status' style='display:inline;'>
                        <select name='status' class='form-control' style='display:inline;width:auto;'>{status_opts}</select>
                        <button class='btn btn-burgundy btn-sm' type='submit'>Kaydet</button>
                    </form>
                </td>
                <td>
                    <form method='post' action='/admin/applications/{aid}/delete' onsubmit="return confirm('Sil?');" style='display:inline;'>
                        <button class='btn btn-danger btn-sm' type='submit'>Sil</button>
                    </form>
                </td>
            </tr>
            """
        table_html = f"""
        {AdminView._admin_subnav("applications")}
        <h2 style="margin-bottom:14px;">Başvuru Yönetimi</h2>
        <div class='table-responsive'>
            <table>
                <thead><tr><th>ID</th><th>İlan</th><th>Aday</th><th>Durum</th><th>Sil</th></tr></thead>
                <tbody>{rows}</tbody>
            </table>
        </div>
        """
        return Layout.render(title="Başvurular — Admin", active_nav="admin", content=table_html)

    @staticmethod
    def render_mail_test(
        config: Dict[str, Any],
        result: Optional[Dict[str, Any]] = None,
        form_data: Optional[Dict[str, Any]] = None,
    ) -> str:
        fd = form_data or {}
        to_val = html.escape(str(fd.get("to_email") or ""))
        subject_val = html.escape(str(fd.get("subject") or ""))
        msg_val = html.escape(str(fd.get("message") or ""))

        is_configured = bool(config.get("configured"))
        status_badge = (
            '<span style="display:inline-block; padding:4px 10px; border-radius:999px; background:rgba(16,185,129,0.16); color:#34d399; border:1px solid rgba(16,185,129,0.4); font-size:0.82rem; font-weight:700;">● Bağlı (Mailtrap SMTP Hazır)</span>'
            if is_configured
            else '<span style="display:inline-block; padding:4px 10px; border-radius:999px; background:rgba(239,68,68,0.16); color:#f87171; border:1px solid rgba(239,68,68,0.4); font-size:0.82rem; font-weight:700;">● Yapılandırma Eksik (.env)</span>'
        )

        result_html = ""
        if result is not None:
            if result.get("success"):
                result_html = f"""
                <div style="margin-bottom:22px; padding:18px 20px; border-radius:14px; background:rgba(16,185,129,0.12); border:1px solid rgba(16,185,129,0.45); color:#d1fae5;">
                    <div style="font-size:1.05rem; font-weight:700; color:#34d399; margin-bottom:8px;">
                        ✅ Test E-postası Başarıyla Gönderildi!
                    </div>
                    <p style="margin:0 0 10px; color:#e2e8f0;">{html.escape(str(result.get("message", "")))}</p>
                    <div class="mono" style="font-size:0.85rem; background:#090e1a; padding:12px 14px; border-radius:10px; border:1px solid #1e293b; color:#cbd5e1;">
                        <div><strong>Alıcı:</strong> {html.escape(str(result.get("to", "")))}</div>
                        <div><strong>Konu:</strong> {html.escape(str(result.get("subject", "")))}</div>
                        <div><strong>Sağlayıcı:</strong> {html.escape(str(result.get("provider", "")))}</div>
                        <div><strong>Zaman:</strong> {html.escape(str(result.get("timestamp", "")))}</div>
                    </div>
                    <div style="margin-top:12px;">
                        <a href="https://mailtrap.io/sandboxes" target="_blank" rel="noopener" class="btn btn-ghost" style="border-color:#34d399; color:#34d399;">
                            📬 Mailtrap Sandbox Kutusunu Aç ↗
                        </a>
                    </div>
                </div>
                """
            else:
                result_html = f"""
                <div style="margin-bottom:22px; padding:18px 20px; border-radius:14px; background:rgba(239,68,68,0.12); border:1px solid rgba(239,68,68,0.45); color:#fecaca;">
                    <div style="font-size:1.05rem; font-weight:700; color:#f87171; margin-bottom:8px;">
                        ❌ E-posta Gönderimi Başarısız
                    </div>
                    <p style="margin:0 0 8px;">{html.escape(str(result.get("message", "")))}</p>
                    <div class="mono" style="font-size:0.83rem; background:#090e1a; padding:10px 14px; border-radius:10px; border:1px solid #1e293b;">
                        <div><strong>Sağlayıcı:</strong> {html.escape(str(result.get("provider", "")))}</div>
                        <div><strong>Hata Detayı:</strong> {html.escape(str(result.get("error", "")))}</div>
                    </div>
                </div>
                """

        content = f"""
        {AdminView._admin_subnav("mail_test")}
        {result_html}

        <div style="display:grid; grid-template-columns: repeat(auto-fit, minmax(320px, 1fr)); gap:22px; align-items:start;">
            <!-- Test Email Form -->
            <div class="card" style="background:#0f172a; border:1px solid #1e293b; border-radius:16px; padding:24px;">
                <h2 style="font-family:'Cinzel', serif; font-size:1.35rem; margin-bottom:6px; color:#fff;">
                    📧 Mailtrap Test E-postası Gönder
                </h2>
                <p style="color:#94a3b8; font-size:0.9rem; margin-bottom:20px;">
                    Outbound Mailing servisini (Mailtrap Sandbox SMTP) doğrudan Admin Paneli üzerinden test edin.
                </p>

                <form method="post" action="/admin/mail-test">
                    <div style="margin-bottom:16px;">
                        <label for="to_email" style="display:block; font-weight:600; margin-bottom:6px; color:#e2e8f0;">Alıcı E-posta (To)</label>
                        <input id="to_email" name="to_email" type="email" required value="{to_val}"
                               placeholder="ornek@istanbul.edu.tr"
                               style="width:100%; padding:11px 14px; border-radius:10px; border:1px solid #334155; background:#090e1a; color:#f8fafc; font-size:0.95rem;">
                    </div>

                    <div style="margin-bottom:16px;">
                        <label for="subject" style="display:block; font-weight:600; margin-bottom:6px; color:#e2e8f0;">Konu (Subject)</label>
                        <input id="subject" name="subject" type="text" required value="{subject_val}"
                               placeholder="Test e-postası konusu"
                               style="width:100%; padding:11px 14px; border-radius:10px; border:1px solid #334155; background:#090e1a; color:#f8fafc; font-size:0.95rem;">
                    </div>

                    <div style="margin-bottom:20px;">
                        <label for="message" style="display:block; font-weight:600; margin-bottom:6px; color:#e2e8f0;">Mesaj İçeriği (Message)</label>
                        <textarea id="message" name="message" rows="5" required
                                  style="width:100%; padding:11px 14px; border-radius:10px; border:1px solid #334155; background:#090e1a; color:#f8fafc; font-size:0.95rem; resize:vertical;">{msg_val}</textarea>
                    </div>

                    <button type="submit" class="btn btn-burgundy" style="width:100%; padding:12px 18px; font-size:1rem; font-weight:700;">
                        🚀 Test E-postasını Mailtrap'e Gönder
                    </button>
                </form>
            </div>

            <!-- Active SMTP Configuration Card -->
            <div class="card" style="background:#0f172a; border:1px solid #1e293b; border-radius:16px; padding:24px;">
                <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:8px; margin-bottom:16px;">
                    <h2 style="font-family:'Cinzel', serif; font-size:1.25rem; color:#fff; margin:0;">
                        ⚙️ Aktif SMTP Yapılandırması
                    </h2>
                    {status_badge}
                </div>
                <p style="color:#94a3b8; font-size:0.88rem; margin-bottom:16px;">
                    Bu ayarlar <code class="mono">.env</code> dosyasından okunur ve <code class="mono">services/mail_service.py</code> adaptörü tarafından kullanılır.
                </p>
                <div class="mono" style="background:#090e1a; border:1px solid #1e293b; border-radius:12px; padding:16px; font-size:0.88rem; line-height:1.9;">
                    <div><span style="color:#94a3b8;">MAIL_MAILER:</span> <span style="color:#fcd34d;">{html.escape(str(config.get("mailer", "")).upper())}</span></div>
                    <div><span style="color:#94a3b8;">MAIL_HOST:</span> <span style="color:#f8fafc;">{html.escape(str(config.get("host", "")))}</span></div>
                    <div><span style="color:#94a3b8;">MAIL_PORT:</span> <span style="color:#34d399;">{html.escape(str(config.get("port", "")))}</span></div>
                    <div><span style="color:#94a3b8;">MAIL_ENCRYPTION:</span> <span style="color:#38bdf8;">{html.escape(str(config.get("encryption", "")).upper())}</span></div>
                    <div><span style="color:#94a3b8;">MAIL_USERNAME:</span> <span style="color:#f8fafc;">{html.escape(str(config.get("username", "")))}</span></div>
                    <div><span style="color:#94a3b8;">MAIL_PASSWORD:</span> <span style="color:#94a3b8;">{html.escape(str(config.get("password", "")))}</span></div>
                    <div><span style="color:#94a3b8;">MAIL_FROM_ADDRESS:</span> <span style="color:#f8fafc;">{html.escape(str(config.get("from_address", "")))}</span></div>
                    <div><span style="color:#94a3b8;">MAIL_FROM_NAME:</span> <span style="color:#f8fafc;">{html.escape(str(config.get("from_name", "")))}</span></div>
                </div>
                <div style="margin-top:16px; padding:12px 14px; border-radius:10px; background:rgba(197,155,39,0.1); border:1px solid rgba(197,155,39,0.3); font-size:0.85rem; color:#fde68a;">
                    💡 <strong>Not:</strong> Mailtrap Sandbox gerçek alıcı kutularına mail göndermez; tüm test e-postaları güvenli şekilde Mailtrap Sandbox gelen kutunuzda yakalanır.
                </div>
            </div>
        </div>
        """
        return Layout.render(
            title="Mail Test (Mailtrap) — Admin Paneli",
            active_nav="admin",
            content=content,
            subtitle="Outbound Mailing Servisi & Mailtrap Sandbox SMTP Doğrulama Aracı",
        )

    @staticmethod
    def render_storage_test(
        config: Dict[str, Any],
        result: Optional[Dict[str, Any]] = None,
    ) -> str:
        is_configured = bool(config.get("configured"))
        status_badge = (
            '<span style="display:inline-block; padding:4px 10px; border-radius:999px; background:rgba(16,185,129,0.16); color:#34d399; border:1px solid rgba(16,185,129,0.4); font-size:0.82rem; font-weight:700;">● Bağlı (Cloudinary CDN Hazır)</span>'
            if is_configured
            else '<span style="display:inline-block; padding:4px 10px; border-radius:999px; background:rgba(239,68,68,0.16); color:#f87171; border:1px solid rgba(239,68,68,0.4); font-size:0.82rem; font-weight:700;">● Yapılandırma Eksik (.env)</span>'
        )

        result_html = ""
        if result is not None:
            if result.get("success"):
                s_url = html.escape(str(result.get("secure_url", "")))
                a_url = html.escape(str(result.get("avatar_url", s_url)))
                result_html = f"""
                <div style="margin-bottom:22px; padding:20px; border-radius:14px; background:rgba(16,185,129,0.12); border:1px solid rgba(16,185,129,0.45); color:#d1fae5;">
                    <div style="font-size:1.08rem; font-weight:700; color:#34d399; margin-bottom:10px;">
                        ✅ Görsel Başarıyla Cloudinary CDN'e Yüklendi!
                    </div>
                    <div style="display:flex; gap:18px; flex-wrap:wrap; align-items:center;">
                        <img src="{a_url}" alt="Cloudinary Upload" style="width:128px; height:128px; border-radius:14px; object-fit:cover; border:2px solid #d4af37;">
                        <div class="mono" style="flex:1; min-width:240px; font-size:0.84rem; background:#090e1a; padding:12px 14px; border-radius:10px; border:1px solid #1e293b; color:#cbd5e1; line-height:1.7;">
                            <div><strong>Public ID:</strong> {html.escape(str(result.get("public_id", "")))}</div>
                            <div><strong>Boyut:</strong> {result.get("width", 0)}×{result.get("height", 0)} ({html.escape(str(result.get("format", "")).upper())}, {result.get("bytes", 0)} byte)</div>
                            <div><strong>CDN URL:</strong> <a href="{s_url}" target="_blank" rel="noopener" style="color:#fcd34d; word-break:break-all;">{s_url}</a></div>
                            <div><strong>Zaman:</strong> {html.escape(str(result.get("timestamp", "")))}</div>
                        </div>
                    </div>
                </div>
                """
            else:
                result_html = f"""
                <div style="margin-bottom:22px; padding:18px 20px; border-radius:14px; background:rgba(239,68,68,0.12); border:1px solid rgba(239,68,68,0.45); color:#fecaca;">
                    <div style="font-size:1.05rem; font-weight:700; color:#f87171; margin-bottom:8px;">
                        ❌ Cloudinary Yükleme Başarısız
                    </div>
                    <p style="margin:0;">{html.escape(str(result.get("message", "")))}</p>
                </div>
                """

        content = f"""
        {AdminView._admin_subnav("storage_test")}
        {result_html}

        <div style="display:grid; grid-template-columns: repeat(auto-fit, minmax(320px, 1fr)); gap:22px; align-items:start;">
            <div class="card" style="background:#0f172a; border:1px solid #1e293b; border-radius:16px; padding:24px;">
                <h2 style="font-family:'Cinzel', serif; font-size:1.35rem; margin-bottom:6px; color:#fff;">
                    ☁️ Cloudinary Yükleme Testi
                </h2>
                <p style="color:#94a3b8; font-size:0.9rem; margin-bottom:18px;">
                    İkinci dış servisimiz olan <strong>Cloudinary Object Storage &amp; CDN</strong> entegrasyonunu tek tıkla veya kendi görselinizle test edin.
                </p>

                <!-- Tek Tık Hızlı Test -->
                <form method="post" action="/admin/storage-test" style="margin-bottom:22px; padding-bottom:18px; border-bottom:1px solid #1e293b;">
                    <input type="hidden" name="mode" value="sample">
                    <button type="submit" class="btn btn-gold" style="width:100%; padding:12px 16px; font-weight:700;">
                        🏛️ İÜ Beyazıt Örnek Görselini Cloudinary'ye Yükle (Hızlı Test)
                    </button>
                </form>

                <!-- Özel Görsel Yükleme -->
                <form method="post" action="/admin/storage-test">
                    <input type="hidden" name="mode" value="custom">
                    <input type="hidden" id="admin_image_data" name="image_data" value="">

                    <div style="margin-bottom:14px;">
                        <label for="admin_image_file" style="display:block; font-weight:600; margin-bottom:6px; color:#e2e8f0;">
                            Bilgisayardan Görsel Seç (PNG / JPG / WEBP)
                        </label>
                        <input id="admin_image_file" type="file" accept="image/*"
                               style="width:100%; padding:10px; border-radius:10px; border:1px dashed #475569; background:#090e1a; color:#e2e8f0;">
                    </div>

                    <div style="margin-bottom:16px;">
                        <label for="admin_image_url" style="display:block; font-weight:600; margin-bottom:6px; color:#e2e8f0;">
                            veya Uzak Görsel URL'si
                        </label>
                        <input id="admin_image_url" name="image_url" type="url" placeholder="https://..."
                               style="width:100%; padding:10px 14px; border-radius:10px; border:1px solid #334155; background:#090e1a; color:#f8fafc;">
                    </div>

                    <button id="admin-upload-btn" type="submit" class="btn btn-burgundy" style="width:100%; padding:12px; font-weight:700;">
                        🚀 Seçilen Görseli Cloudinary'ye Yükle
                    </button>
                </form>
            </div>

            <!-- Aktif Cloudinary Yapılandırma Kartı -->
            <div class="card" style="background:#0f172a; border:1px solid #1e293b; border-radius:16px; padding:24px;">
                <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:8px; margin-bottom:16px;">
                    <h2 style="font-family:'Cinzel', serif; font-size:1.25rem; color:#fff; margin:0;">
                        ⚙️ Aktif Cloudinary Yapılandırması
                    </h2>
                    {status_badge}
                </div>
                <p style="color:#94a3b8; font-size:0.88rem; margin-bottom:16px;">
                    Bu ayarlar <code class="mono">.env</code> dosyasından okunur ve <code class="mono">services/cloudinary_service.py</code> (Signed SHA-1 Upload API) tarafından kullanılır.
                </p>
                <div class="mono" style="background:#090e1a; border:1px solid #1e293b; border-radius:12px; padding:16px; font-size:0.88rem; line-height:1.9;">
                    <div><span style="color:#94a3b8;">CLOUD_NAME:</span> <span style="color:#fcd34d;">{html.escape(str(config.get("cloud_name", "")))}</span></div>
                    <div><span style="color:#94a3b8;">API_KEY:</span> <span style="color:#f8fafc;">{html.escape(str(config.get("api_key", "")))}</span></div>
                    <div><span style="color:#94a3b8;">API_SECRET:</span> <span style="color:#94a3b8;">{html.escape(str(config.get("api_secret", "")))}</span></div>
                    <div><span style="color:#94a3b8;">FOLDER:</span> <span style="color:#34d399;">{html.escape(str(config.get("folder", "")))}</span></div>
                    <div><span style="color:#94a3b8;">ENDPOINT:</span> <span style="color:#38bdf8; word-break:break-all;">{html.escape(str(config.get("endpoint", "")))}</span></div>
                </div>
                <div style="margin-top:16px;">
                    <a href="https://console.cloudinary.com/console/media_library" target="_blank" rel="noopener" class="btn btn-ghost" style="width:100%; justify-content:center;">
                        🖼️ Cloudinary Media Library'yi Aç ↗
                    </a>
                </div>
            </div>
        </div>

        <script>
        (function() {{
            const fi = document.getElementById('admin_image_file');
            const hi = document.getElementById('admin_image_data');
            const btn = document.getElementById('admin-upload-btn');
            if (fi) {{
                fi.addEventListener('change', function() {{
                    const f = fi.files && fi.files[0];
                    if (!f) return;
                    btn.disabled = true;
                    btn.textContent = 'Görsel okunuyor...';
                    const r = new FileReader();
                    r.onload = function(e) {{
                        hi.value = e.target.result || '';
                        btn.disabled = false;
                        btn.textContent = "🚀 Seçilen Görseli Cloudinary'ye Yükle";
                    }};
                    r.readAsDataURL(f);
                }});
            }}
        }})();
        </script>
        """
        return Layout.render(
            title="Medya Test (Cloudinary) — Admin Paneli",
            active_nav="admin",
            content=content,
            subtitle="Outbound Cloud Object Storage & CDN Doğrulama Aracı (Cloudinary)",
        )
