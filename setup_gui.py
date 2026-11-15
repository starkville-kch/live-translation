"""
setup_gui.py — Live Translation Setup Wizard (GUI)
===================================================
Starkville Korean Church (PCA) — Live Translation System
---------------------------------------------------------
Standalone Tkinter configuration wizard for setting up church identity,
local network hostname, Google Gemini API validation, and Cloudflare public access.

Builds into `SKC_setup.exe` with PyInstaller.
"""
import os
import base64
from html import escape
from io import BytesIO
import shutil
from string import Template
import sys
import threading
import webbrowser
from pathlib import Path
from queue import Empty, SimpleQueue
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

# Import configuration helpers from app.config
from app.config import (
    church_cfg,
    gemini_api_key,
    gemini_model,
    get_app_root,
    mask_api_key,
    network_cfg,
    save_church_identity,
    save_public_url,
    update_gemini_api_key,
    update_operator_password,
    update_tunnel_token,
)
from app.cloudflared_service import CloudflaredService

# Colors matching church branding
COLOR_NAVY = "#1a2a42"
COLOR_NAVY_LIGHT = "#243a5e"
COLOR_GOLD = "#b89445"
COLOR_GOLD_HOVER = "#9e7d36"
COLOR_BG = "#f4f6f9"
COLOR_CARD_BG = "#ffffff"
COLOR_BORDER = "#d9e2ec"
COLOR_TEXT_MAIN = "#102a43"
COLOR_TEXT_MUTED = "#627d98"
COLOR_SUCCESS = "#2b8a3e"
COLOR_ERROR = "#c92a2a"

CLOUDFLARED_DOWNLOAD_URL = "https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-windows-amd64.exe"


def create_local_qr(
    app_root: Path,
    hostname: str,
    port: int,
    church_name: str,
    *,
    logo_rel_path: str = "branding/church-logo.png",
) -> tuple[str, Path, Path]:
    """Export the saved local attendee address as a branded PNG and an offline print page."""
    from app.qr_utils import build_branded_qr

    host = hostname.strip().rstrip(".")
    if not host:
        raise ValueError("Local hostname is required")
    if not host.lower().endswith(".local"):
        host += ".local"
    scheme = "https" if port == 443 else "http"
    suffix = "" if port in (80, 443) else f":{port}"
    local_url = f"{scheme}://{host}{suffix}"
    png = build_branded_qr(local_url, network="lan", app_root=app_root, logo_rel_path=logo_rel_path)
    template_path = Path(__file__).resolve().parent / "app/templates/setup_qr_poster.html"
    poster = Template(template_path.read_text(encoding="utf-8")).substitute(
        church=escape(church_name), local_url=escape(local_url),
        qr_data=base64.b64encode(png).decode("ascii"),
    )
    png_path, poster_path = app_root / "qr_local.png", app_root / "qr_local_print.html"
    png_path.write_bytes(png)
    poster_path.write_text(poster, encoding="utf-8")
    return local_url, png_path, poster_path


def _qr_slug(short_name: str, hostname: str) -> str:
    import re
    raw = (short_name or hostname or "church").strip().lower()
    slug = re.sub(r"[^a-z0-9]+", "_", raw).strip("_")
    return slug or "church"


def export_qr_assets(
    app_root: Path,
    hostname: str,
    port: int,
    church_name: str,
    short_name: str = "",
    public_url: str = "",
    logo_rel_path: str = "branding/church-logo.png",
) -> dict:
    """Export branded local and optional public QR PNGs (including PowerPoint-friendly named PNGs) and print poster."""
    from app.qr_utils import build_branded_qr

    local_url, png_path, poster_path = create_local_qr(
        app_root, hostname, port, church_name, logo_rel_path=logo_rel_path
    )
    slug = _qr_slug(short_name, hostname)
    local_named_png = app_root / f"qr_live_{slug}_local.png"
    local_named_png.write_bytes(png_path.read_bytes())

    clean_pub = public_url.strip()
    pub_named_png: Path | None = None
    if clean_pub:
        if "://" not in clean_pub:
            clean_pub = f"https://{clean_pub}"
        pub_png = build_branded_qr(clean_pub, network="public", app_root=app_root, logo_rel_path=logo_rel_path)
        pub_named_png = app_root / f"qr_live_{slug}_public.png"
        pub_named_png.write_bytes(pub_png)

    return {
        "local_url": local_url,
        "local_png": png_path,
        "local_named_png": local_named_png,
        "poster": poster_path,
        "public_url": clean_pub,
        "public_named_png": pub_named_png,
    }


SETUP_I18N: dict[str, dict[str, str]] = {
    "en": {
        "win_title": "Live Translation Setup",
        "hdr_title": "Live Translation Setup",
        "hdr_sub": "Configure church identity, Google Gemini API credentials, and local Wi-Fi access. Public HTTPS is optional.",
        "lang_btn": "🌐 한국어",
        "setup_lbl": "SETUP:",
        "btn_cancel": "Cancel / Exit",
        "btn_save": "💾 Save & Finish",
        "card1_title": "1. CHURCH & LOCAL NETWORK",
        "lbl_church_name": "Church Name:",
        "lbl_short_name": "Short Name:",
        "hint_short_name": "(compact mobile header)",
        "lbl_local_url": "Local URL:",
        "hint_local_url": "(e.g. http://skc{suffix})",
        "lbl_logo": "Church Logo:",
        "btn_logo": "Choose Logo...",
        "lbl_pass": "Operator Pass:",
        "btn_show": "Show",
        "btn_hide": "Hide",
        "hint_optional": "(optional)",
        "hint_pass": "Protects the local operator console. Leave empty to skip login. Public HTTPS blocks operator access.",
        "btn_gen_qr": "📷 Generate QR Code (PNG & Print Poster)",
        "hint_qr": "Creates qr_live_<short>_local.png (plus _public.png if Public URL is set) for PowerPoint slides, and qr_local_print.html for printing.",
        "card2_title": "2. GOOGLE GEMINI API",
        "btn_studio": "🌐 Open Google AI Studio",
        "btn_billing": "💳 Billing Setup Guide",
        "lbl_api_key": "API Key:",
        "btn_replace_key": "Replace Key...",
        "btn_paste": "Paste",
        "btn_cancel_small": "Cancel",
        "lbl_key_status": "API Key Status:",
        "key_configured": "● Configured",
        "key_required": "⚪ Key required",
        "lbl_model_target": "Model Target:",
        "btn_test": "⚡ Test Connection & Model Availability",
        "card3_collapsed": "▸ 3. PUBLIC HTTPS (Advanced)",
        "card3_expanded": "▾ 3. PUBLIC HTTPS (Advanced)",
        "card3_desc": "For a fixed public QR address: use your Cloudflare account, domain, and configured named tunnel.\nSkip this section for local Wi-Fi use.",
        "btn_cf_dash": "🌐 Open Cloudflare Zero Trust (Get Token)",
        "lbl_pub_url": "Public URL:",
        "lbl_bin": "Tunnel Binary:",
        "lbl_svc": "Windows Service:",
        "btn_refresh": "🔄 Refresh",
        "lbl_tok": "Tunnel Token:",
        "btn_install_svc": "⚙️ Start / Install Service",
        "tunnel_help": "• To get your Token: Open Cloudflare Zero Trust -> Networks -> Tunnels -> Configure -> Copy token string.\n• Token is saved locally to C:\\ProgramData\\cloudflared\\token. cloudflared.exe runs directly from this folder.",
        "checking": "Checking...",
        "bin_present": "🟢 Present in software folder{size}",
        "bin_found": "🟢 Found in {parent}{size}",
        "bin_missing": "⚪ Not Found (Required for Public HTTPS)",
        "btn_redownload": "🔄 Re-download Binary",
        "btn_download": "⬇️ Download cloudflared.exe",
        "btn_downloading": "⏳ Downloading (~54 MB)...",
        "svc_running": "🟢 RUNNING (Active)",
        "svc_stopped": "🟡 STOPPED (Installed, not running)",
        "svc_missing": "⚪ NOT INSTALLED",
        "pill_local_set": "🟢 Local URL set",
        "pill_local_req": "⚪ Local URL required",
        "pill_gem_ok": "🟢 Gemini verified",
        "pill_gem_set": "🟡 API key set",
        "pill_gem_req": "⚪ API key required",
        "pill_cf_run": "🟢 Tunnel running",
        "pill_cf_dl": "🟡 Tunnel download needed",
        "pill_cf_cfg": "🟡 HTTPS configured",
        "qr_title": "QR Code Generated",
        "qr_msg": "QR code files were created for printing or embedding in PowerPoint:\n\n• Local URL: {local_url}\n• PowerPoint PNG: {local_named}\n• Standard PNG: {local_png}\n• Print Poster: {poster}{pub_line}\n\nOpen the folder now?",
        "qr_err_title": "QR Generation Error",
        "qr_err_msg": "Could not generate QR code files:\n{err}",
    },
    "ko": {
        "win_title": "실시간 통역 초기 설정",
        "hdr_title": "실시간 통역 초기 설정",
        "hdr_sub": "교회 정보, Google Gemini API 키, 현장 Wi-Fi 접속 주소를 설정합니다. 공용 HTTPS는 선택 사항입니다.",
        "lang_btn": "🌐 English",
        "setup_lbl": "설정 상태:",
        "btn_cancel": "취소 / 닫기",
        "btn_save": "💾 저장 후 완료",
        "card1_title": "1. 교회 및 현장 네트워크",
        "lbl_church_name": "교회 이름:",
        "lbl_short_name": "약칭 (영문):",
        "hint_short_name": "(모바일 상단 표시용)",
        "lbl_local_url": "현장 접속 주소:",
        "hint_local_url": "(예: http://skc{suffix})",
        "lbl_logo": "교회 로고:",
        "btn_logo": "로고 선택...",
        "lbl_pass": "운영자 비밀번호:",
        "btn_show": "보기",
        "btn_hide": "숨기기",
        "hint_optional": "(선택 사항)",
        "hint_pass": "로컬 운영자 콘솔을 보호합니다. 비워 두면 로그인 없이 열립니다. 공용 HTTPS에서는 운영자 페이지가 차단됩니다.",
        "btn_gen_qr": "📷 QR 코드 생성 (PNG 및 인쇄용 안내문)",
        "hint_qr": "파워포인트 슬라이드용 qr_live_<약칭>_local.png(공용 URL 입력 시 _public.png 포함)와 인쇄용 qr_local_print.html 파일을 생성합니다.",
        "card2_title": "2. GOOGLE GEMINI API",
        "btn_studio": "🌐 Google AI Studio 열기",
        "btn_billing": "💳 결제 설정 안내",
        "lbl_api_key": "API 키:",
        "btn_replace_key": "키 변경...",
        "btn_paste": "붙여넣기",
        "btn_cancel_small": "취소",
        "lbl_key_status": "API 키 상태:",
        "key_configured": "● 설정됨",
        "key_required": "⚪ 키 필요",
        "lbl_model_target": "통역 모델:",
        "btn_test": "⚡ 연결 및 모델 사용 가능 여부 테스트",
        "card3_collapsed": "▸ 3. 공용 HTTPS (고급 설정)",
        "card3_expanded": "▾ 3. 공용 HTTPS (고급 설정)",
        "card3_desc": "고정 공용 QR 주소를 쓰려면 Cloudflare 계정, 도메인, Named Tunnel을 설정하세요.\n현장 Wi-Fi만 사용할 경우 이 섹션은 건너뛰세요.",
        "btn_cf_dash": "🌐 Cloudflare Zero Trust 열기 (토큰 발급)",
        "lbl_pub_url": "공용 URL:",
        "lbl_bin": "터널 실행 파일:",
        "lbl_svc": "Windows 서비스:",
        "btn_refresh": "🔄 새로고침",
        "lbl_tok": "터널 토큰:",
        "btn_install_svc": "⚙️ 서비스 시작 / 설치",
        "tunnel_help": "• 토큰 위치: Cloudflare Zero Trust -> Networks -> Tunnels -> Configure -> 토큰 문자열 복사.\n• 토큰은 C:\\ProgramData\\cloudflared\\token에 저장되며, cloudflared.exe는 이 폴더에서 실행됩니다.",
        "checking": "확인 중...",
        "bin_present": "🟢 프로그램 폴더에 있음{size}",
        "bin_found": "🟢 {parent} 폴더에서 찾음{size}",
        "bin_missing": "⚪ 없음 (공용 HTTPS 사용 시 필요)",
        "btn_redownload": "🔄 다시 다운로드",
        "btn_download": "⬇️ cloudflared.exe 다운로드",
        "btn_downloading": "⏳ 다운로드 중 (~54 MB)...",
        "svc_running": "🟢 실행 중 (활성)",
        "svc_stopped": "🟡 중지됨 (설치됨)",
        "svc_missing": "⚪ 설치되지 않음",
        "pill_local_set": "🟢 현장 주소 설정됨",
        "pill_local_req": "⚪ 현장 주소 필요",
        "pill_gem_ok": "🟢 Gemini 확인됨",
        "pill_gem_set": "🟡 API 키 입력됨",
        "pill_gem_req": "⚪ API 키 필요",
        "pill_cf_run": "🟢 터널 실행 중",
        "pill_cf_dl": "🟡 터널 다운로드 필요",
        "pill_cf_cfg": "🟡 HTTPS 설정됨",
        "qr_title": "QR 코드 생성 완료",
        "qr_msg": "인쇄 및 파워포인트 삽입용 QR 코드 파일을 생성했습니다:\n\n• 현장 주소: {local_url}\n• PPT용 PNG: {local_named}\n• 기본 PNG: {local_png}\n• 인쇄용 안내문: {poster}{pub_line}\n\n지금 폴더를 여시겠습니까?",
        "qr_err_title": "QR 생성 오류",
        "qr_err_msg": "QR 코드 파일을 생성하지 못했습니다:\n{err}",
    },
}


def sanitize_tunnel_token(raw_token: str) -> str:
    """Extract clean base64 token if user pasted the entire command or wrapped in quotes."""
    s = raw_token.strip().strip('"').strip("'").strip()
    if not s:
        return ""
    for chunk in s.split():
        clean_chunk = chunk.strip().strip('"').strip("'")
        if clean_chunk.startswith("eyJh"):
            return clean_chunk
    if "service install" in s:
        parts = s.split("service install", 1)
        if len(parts) > 1:
            candidate = parts[1].strip().split()[0].strip('"').strip("'")
            if candidate:
                return candidate
    if "--token" in s:
        parts = s.split("--token", 1)
        if len(parts) > 1:
            candidate = parts[1].strip().split()[0].strip('"').strip("'")
            if candidate:
                return candidate
    return s


class SetupApp:
    def __init__(self, root: tk.Tk, *, cloudflared_service: CloudflaredService | None = None):
        self.root = root
        self.root.title("Live Translation Setup")
        self.root.geometry("1060x700")
        self.root.minsize(980, 650)
        self.root.configure(bg=COLOR_BG)

        self.app_root = get_app_root()
        self.selected_logo_source: Path | None = None
        self.testing = False
        self.validation_passed = False
        self.is_downloading_cf = False
        self._public_https_expanded = False
        self._cloudflared_state = "unknown"
        self._service_check_pending = False
        self._service_results: SimpleQueue[str] = SimpleQueue()

        # Load existing configuration
        self.current_church = church_cfg()
        self.current_network = network_cfg()
        self.configured_model = gemini_model()
        self.cloudflared_service = cloudflared_service or CloudflaredService()
        self.ui_lang = "en"
        self.font_delta = 1

        # Check existing key and operator password in environment / .env
        self.existing_key = ""
        try:
            self.existing_key = gemini_api_key()
        except RuntimeError:
            self.existing_key = ""

        self.existing_password = os.environ.get("SKC_OPERATOR_PASSWORD", "").strip()
        self.active_key_to_save = self.existing_key

        self._setup_styles()
        self._build_ui()
        self._apply_ui_language()
        self._apply_font_size()
        self._refresh_binary_status()
        self._update_readiness_pills()

    def _t(self, key: str, **kwargs) -> str:
        table = SETUP_I18N.get(self.ui_lang, SETUP_I18N["en"])
        text = table.get(key, SETUP_I18N["en"].get(key, key))
        return text.format(**kwargs) if kwargs else text

    def _toggle_ui_language(self):
        self.ui_lang = "en" if self.ui_lang == "ko" else "ko"
        self._apply_ui_language()
        self._refresh_binary_status()
        self._update_readiness_pills()

    def _adjust_font_size(self, delta: int):
        new_delta = max(-1, min(4, self.font_delta + delta))
        if new_delta == self.font_delta:
            return
        self.font_delta = new_delta
        self._setup_styles()
        self._apply_font_size()

    def _apply_font_size(self):
        base = 9 + self.font_delta
        small = 8 + self.font_delta
        for w in (
            getattr(self, "lbl_setup_prefix", None),
            getattr(self, "lbl_val_key", None),
            getattr(self, "lbl_val_model", None),
            getattr(self, "lbl_bin_status", None),
            getattr(self, "lbl_svc_status", None),
        ):
            if w is not None and w.winfo_exists():
                bold = "bold" if w is not getattr(self, "lbl_val_model", None) else ""
                w.configure(font=("Segoe UI", base, bold) if bold else ("Segoe UI", base))
        for pill in (
            getattr(self, "lbl_pill_local", None),
            getattr(self, "lbl_pill_gemini", None),
            getattr(self, "lbl_pill_cloudflare", None),
        ):
            if pill is not None and pill.winfo_exists():
                pill.configure(font=("Segoe UI", small, "bold"))
        for entry in (
            getattr(self, "entry_church_name", None),
            getattr(self, "entry_short_name", None),
            getattr(self, "entry_hostname", None),
            getattr(self, "entry_public_url", None),
        ):
            if entry is not None and entry.winfo_exists():
                entry.configure(font=("Segoe UI", base))
        for mono_entry in (
            getattr(self, "entry_operator_password", None),
            getattr(self, "entry_tunnel_token", None),
            getattr(self, "entry_key", None),
        ):
            if mono_entry is not None and mono_entry.winfo_exists():
                mono_entry.configure(font=("Consolas", base))

    def _generate_qr_codes(self):
        church_name = self.entry_church_name.get().strip() or "Starkville Korean Church"
        short_name = self.entry_short_name.get().strip() or "SKC"
        hostname = self.entry_hostname.get().strip() or "skc"
        port_num = int(self.current_network.get("port", 8080))
        public_url = self.entry_public_url.get().strip() if hasattr(self, "entry_public_url") else ""
        logo_rel_path = str(self.current_church.get("logo", "branding/church-logo.png") or "")
        try:
            res = export_qr_assets(
                self.app_root,
                hostname,
                port_num,
                church_name,
                short_name=short_name,
                public_url=public_url,
                logo_rel_path=logo_rel_path,
            )
        except (OSError, ValueError, ImportError) as exc:
            messagebox.showerror(self._t("qr_err_title"), self._t("qr_err_msg", err=exc))
            return

        pub_line = (
            f"\n• Public PNG: {res['public_named_png'].name} ({res['public_url']})"
            if res.get("public_named_png")
            else ""
        )
        open_dir = messagebox.askyesno(
            self._t("qr_title"),
            self._t(
                "qr_msg",
                local_url=res["local_url"],
                local_named=res["local_named_png"].name,
                local_png=res["local_png"].name,
                poster=res["poster"].name,
                pub_line=pub_line,
            ),
        )
        if open_dir:
            try:
                os.startfile(str(self.app_root))
            except Exception:
                webbrowser.open(res["poster"].as_uri())

    def _setup_styles(self):
        d = getattr(self, "font_delta", 1)
        base = 9 + d
        small = 8 + d
        style = ttk.Style()
        style.theme_use("clam")

        style.configure("TFrame", background=COLOR_BG)
        style.configure("Card.TFrame", background=COLOR_CARD_BG, relief="solid", borderwidth=1)
        style.configure("TButton", font=("Segoe UI", base))
        style.configure(
            "Header.TLabel",
            background=COLOR_NAVY,
            foreground="#ffffff",
            font=("Segoe UI", 15 + d, "bold"),
            padding=(14, 10, 14, 2),
        )
        style.configure(
            "SubHeader.TLabel",
            background=COLOR_NAVY,
            foreground="#d9e2ec",
            font=("Segoe UI", base),
            padding=(14, 0, 14, 10),
        )
        style.configure(
            "SectionTitle.TLabel",
            background=COLOR_CARD_BG,
            foreground=COLOR_NAVY,
            font=("Segoe UI", 10 + d, "bold"),
        )
        style.configure(
            "FieldLabel.TLabel",
            background=COLOR_CARD_BG,
            foreground=COLOR_TEXT_MAIN,
            font=("Segoe UI", base, "bold"),
        )
        style.configure(
            "Muted.TLabel",
            background=COLOR_CARD_BG,
            foreground=COLOR_TEXT_MUTED,
            font=("Segoe UI", small),
        )
        style.configure(
            "Action.TButton",
            font=("Segoe UI", base, "bold"),
            padding=4,
        )
        style.configure(
            "Primary.TButton",
            background=COLOR_NAVY,
            foreground="#ffffff",
            font=("Segoe UI", 10 + d, "bold"),
            padding=(12, 6),
        )
        style.map(
            "Primary.TButton",
            background=[("active", COLOR_NAVY_LIGHT), ("disabled", "#bcccdc")],
        )

    def _build_ui(self):
        # ── 1. Top Header Banner ──────────────────────────────────────────────
        f_hdr = tk.Frame(self.root, bg=COLOR_NAVY)
        f_hdr.pack(fill="x")
        f_hdr_left = tk.Frame(f_hdr, bg=COLOR_NAVY)
        f_hdr_left.pack(side="left", fill="x", expand=True)
        self.lbl_hdr_title = ttk.Label(f_hdr_left, text="Live Translation Setup", style="Header.TLabel")
        self.lbl_hdr_title.pack(anchor="w")
        self.lbl_hdr_sub = ttk.Label(
            f_hdr_left,
            text="Configure church identity, Google Gemini API credentials, and local Wi-Fi access. Public HTTPS is optional.",
            style="SubHeader.TLabel",
        )
        self.lbl_hdr_sub.pack(anchor="w")
        f_hdr_right = tk.Frame(f_hdr, bg=COLOR_NAVY)
        f_hdr_right.pack(side="right", padx=14, pady=12)
        self.btn_font_dec = ttk.Button(
            f_hdr_right,
            text="A-",
            width=3,
            command=lambda: self._adjust_font_size(-1),
            style="Action.TButton",
        )
        self.btn_font_dec.pack(side="left", padx=(0, 3))
        self.btn_font_inc = ttk.Button(
            f_hdr_right,
            text="A+",
            width=3,
            command=lambda: self._adjust_font_size(1),
            style="Action.TButton",
        )
        self.btn_font_inc.pack(side="left", padx=(0, 8))
        self.btn_lang_toggle = ttk.Button(
            f_hdr_right,
            text="🌐 한국어",
            command=self._toggle_ui_language,
            style="Action.TButton",
        )
        self.btn_lang_toggle.pack(side="left")

        # ── 2. Fixed Bottom Action & Readiness Bar ────────────────────────────
        bottom_frame = tk.Frame(self.root, bg="#eaedf1", bd=1, relief="solid", highlightbackground=COLOR_BORDER)
        bottom_frame.pack(fill="x", side="bottom")

        p_bottom = tk.Frame(bottom_frame, bg="#eaedf1", padx=16, pady=10)
        p_bottom.pack(fill="x")

        # Setup Readiness (Left side of footer)
        f_readiness = tk.Frame(p_bottom, bg="#eaedf1")
        f_readiness.pack(side="left", fill="y")
        self.lbl_setup_prefix = tk.Label(f_readiness, text="SETUP:", font=("Segoe UI", 9, "bold"), bg="#eaedf1", fg=COLOR_NAVY)
        self.lbl_setup_prefix.pack(side="left", padx=(0, 8))

        self.lbl_pill_local = tk.Label(f_readiness, text="🟢 Local Network", font=("Segoe UI", 8, "bold"), bg="#dcfce7", fg=COLOR_SUCCESS, padx=6, pady=2, bd=1, relief="solid")
        self.lbl_pill_local.pack(side="left", padx=4)

        self.lbl_pill_gemini = tk.Label(f_readiness, text="⚪ Gemini API", font=("Segoe UI", 8, "bold"), bg="#f1f5f9", fg=COLOR_TEXT_MUTED, padx=6, pady=2, bd=1, relief="solid")
        self.lbl_pill_gemini.pack(side="left", padx=4)

        self.lbl_pill_cloudflare = tk.Label(f_readiness, text="⚪ Public HTTPS", font=("Segoe UI", 8, "bold"), bg="#f1f5f9", fg=COLOR_TEXT_MUTED, padx=6, pady=2, bd=1, relief="solid")

        # Action Buttons (Right side of footer)
        f_actions = tk.Frame(p_bottom, bg="#eaedf1")
        f_actions.pack(side="right")

        self.btn_cancel = ttk.Button(f_actions, text="Cancel / Exit", command=self.root.destroy)
        self.btn_cancel.pack(side="left", padx=6)

        self.btn_save = ttk.Button(
            f_actions,
            text="💾 Save & Finish",
            style="Primary.TButton",
            command=self._save_and_finish,
        )
        self.btn_save.pack(side="left", padx=4)

        # ── 3. Main 2-Column Content Area ─────────────────────────────────────
        scroll_frame = tk.Frame(self.root, bg=COLOR_BG)
        scroll_frame.pack(fill="both", expand=True)
        self.content_canvas = tk.Canvas(scroll_frame, bg=COLOR_BG, highlightthickness=0)
        scrollbar = ttk.Scrollbar(scroll_frame, orient="vertical", command=self.content_canvas.yview)
        scrollbar.pack(side="right", fill="y")
        self.content_canvas.pack(side="left", fill="both", expand=True)
        self.content_canvas.configure(yscrollcommand=scrollbar.set)
        content = tk.Frame(self.content_canvas, bg=COLOR_BG, padx=14, pady=10)
        content_window = self.content_canvas.create_window((0, 0), window=content, anchor="nw")
        content.bind("<Configure>", lambda event: self.content_canvas.configure(scrollregion=self.content_canvas.bbox("all")))
        self.content_canvas.bind("<Configure>", lambda event: self.content_canvas.itemconfigure(content_window, width=event.width))
        self.root.bind("<MouseWheel>", self._scroll_content)

        content.grid_columnconfigure(0, weight=1, uniform="upper_col")
        content.grid_columnconfigure(1, weight=1, uniform="upper_col")
        content.grid_rowconfigure(0, weight=3)
        content.grid_rowconfigure(1, weight=0)

        # ── CARD 1: Church & Local Network (Top Left) ─────────────────────────
        card_church = tk.Frame(content, bg=COLOR_CARD_BG, bd=1, relief="solid", highlightbackground=COLOR_BORDER)
        card_church.grid(row=0, column=0, padx=(0, 6), pady=(0, 8), sticky="nsew")

        p_church = tk.Frame(card_church, bg=COLOR_CARD_BG, padx=14, pady=12)
        p_church.pack(fill="both", expand=True)

        self.lbl_card1_title = ttk.Label(p_church, text="1. CHURCH & LOCAL NETWORK", style="SectionTitle.TLabel")
        self.lbl_card1_title.pack(anchor="w", pady=(0, 8))

        # Church Name
        f_name = tk.Frame(p_church, bg=COLOR_CARD_BG)
        f_name.pack(fill="x", pady=3)
        self.lbl_church_name = ttk.Label(f_name, text="Church Name:", width=14, anchor="w", style="FieldLabel.TLabel")
        self.lbl_church_name.pack(side="left")
        self.entry_church_name = ttk.Entry(f_name, font=("Segoe UI", 9))
        self.entry_church_name.insert(0, self.current_church.get("name", "Starkville Korean Church"))
        self.entry_church_name.pack(side="left", fill="x", expand=True)

        # Short Name
        f_sname = tk.Frame(p_church, bg=COLOR_CARD_BG)
        f_sname.pack(fill="x", pady=3)
        self.lbl_short_name = ttk.Label(f_sname, text="Short Name:", width=14, anchor="w", style="FieldLabel.TLabel")
        self.lbl_short_name.pack(side="left")
        self.entry_short_name = ttk.Entry(f_sname, font=("Segoe UI", 9), width=12)
        self.entry_short_name.insert(0, self.current_church.get("short_name", "SKC"))
        self.entry_short_name.pack(side="left")
        self.lbl_hint_short_name = ttk.Label(f_sname, text="(compact mobile header)", style="Muted.TLabel")
        self.lbl_hint_short_name.pack(side="left", padx=6)

        # Local Hostname & Port
        f_host = tk.Frame(p_church, bg=COLOR_CARD_BG)
        f_host.pack(fill="x", pady=3)
        self.lbl_local_url = ttk.Label(f_host, text="Local URL:", width=14, anchor="w", style="FieldLabel.TLabel")
        self.lbl_local_url.pack(side="left")
        ttk.Label(f_host, text="http://", style="Muted.TLabel").pack(side="left")
        self.entry_hostname = ttk.Entry(f_host, font=("Segoe UI", 9), width=12)
        self.entry_hostname.insert(0, self.current_network.get("hostname", "skc"))
        self.entry_hostname.bind("<KeyRelease>", lambda event: self._update_readiness_pills())
        self.entry_hostname.pack(side="left", padx=2)
        port_num = self.current_network.get("port", 8080)
        self._port_suffix = f".local:{port_num}" if port_num != 80 else ".local"
        ttk.Label(f_host, text=self._port_suffix, style="FieldLabel.TLabel").pack(side="left")
        self.lbl_hint_local_url = ttk.Label(f_host, text=f"(e.g. skc -> http://skc{self._port_suffix})", style="Muted.TLabel")
        self.lbl_hint_local_url.pack(side="left", padx=6)

        # Church Logo
        f_logo = tk.Frame(p_church, bg=COLOR_CARD_BG)
        f_logo.pack(fill="x", pady=3)
        self.lbl_logo = ttk.Label(f_logo, text="Church Logo:", width=14, anchor="w", style="FieldLabel.TLabel")
        self.lbl_logo.pack(side="left")
        self.lbl_logo_path = ttk.Label(
            f_logo,
            text=self.current_church.get("logo", "branding/church-logo.png"),
            style="Muted.TLabel",
        )
        self.lbl_logo_path.pack(side="left", fill="x", expand=True, padx=4)
        self.btn_logo = ttk.Button(f_logo, text="Choose Logo...", command=self._choose_logo)
        self.btn_logo.pack(side="right")

        # Operator Password
        f_pass = tk.Frame(p_church, bg=COLOR_CARD_BG)
        f_pass.pack(fill="x", pady=3)
        self.lbl_pass = ttk.Label(f_pass, text="Operator Pass:", width=14, anchor="w", style="FieldLabel.TLabel")
        self.lbl_pass.pack(side="left")
        self.entry_operator_password = ttk.Entry(f_pass, font=("Consolas", 9), show="•", width=14)
        self.entry_operator_password.insert(0, self.existing_password)
        self.entry_operator_password.pack(side="left", padx=(0, 4))

        self.is_pass_visible = False

        def _toggle_pass_visibility():
            self.is_pass_visible = not self.is_pass_visible
            self.entry_operator_password.configure(show="" if self.is_pass_visible else "•")
            self.btn_show_pass.configure(text=self._t("btn_hide" if self.is_pass_visible else "btn_show"))

        self.btn_show_pass = ttk.Button(f_pass, text="Show", width=6, command=_toggle_pass_visibility)
        self.btn_show_pass.pack(side="left", padx=2)
        self.lbl_hint_optional = ttk.Label(f_pass, text="(optional)", style="Muted.TLabel")
        self.lbl_hint_optional.pack(side="left", padx=4)
        self.lbl_password_help = ttk.Label(
            p_church, text="Protects the local operator console. Leave empty to skip login. Public HTTPS blocks operator access.",
            style="Muted.TLabel", wraplength=420, justify="left",
        )
        self.lbl_password_help.pack(fill="x", pady=(0, 6))

        self.btn_gen_qr = ttk.Button(
            p_church,
            text="📷 Generate QR Code (PNG & Print Poster)",
            command=self._generate_qr_codes,
        )
        self.btn_gen_qr.pack(fill="x", pady=(2, 2))
        self.lbl_qr_help = ttk.Label(
            p_church,
            text=self._t("hint_qr"),
            style="Muted.TLabel",
            wraplength=420,
            justify="left",
        )
        self.lbl_qr_help.pack(fill="x", pady=(0, 2))

        def _wrap_church_hints(event):
            width = max(100, event.width - 28)
            self.lbl_password_help.configure(wraplength=width)
            self.lbl_qr_help.configure(wraplength=width)

        p_church.bind("<Configure>", _wrap_church_hints)

        # ── CARD 2: Google Gemini API (Top Right) ─────────────────────────────
        card_gemini = tk.Frame(content, bg=COLOR_CARD_BG, bd=1, relief="solid", highlightbackground=COLOR_BORDER)
        card_gemini.grid(row=0, column=1, padx=(6, 0), pady=(0, 8), sticky="nsew")

        p_gemini = tk.Frame(card_gemini, bg=COLOR_CARD_BG, padx=14, pady=12)
        p_gemini.pack(fill="both", expand=True)

        self.lbl_card2_title = ttk.Label(p_gemini, text="2. GOOGLE GEMINI API", style="SectionTitle.TLabel")
        self.lbl_card2_title.pack(anchor="w", pady=(0, 6))

        # External Links Row (Compact)
        f_links = tk.Frame(p_gemini, bg=COLOR_CARD_BG)
        f_links.pack(fill="x", pady=(0, 6))
        self.btn_studio = ttk.Button(
            f_links,
            text="🌐 Open Google AI Studio",
            command=lambda: webbrowser.open("https://aistudio.google.com/app/apikey"),
        )
        self.btn_studio.pack(side="left", padx=(0, 6))
        self.btn_billing = ttk.Button(
            f_links,
            text="💳 Billing Setup Guide",
            command=lambda: webbrowser.open("https://ai.google.dev/gemini-api/docs/billing"),
        )
        self.btn_billing.pack(side="left")

        # API Key container (Single Row: LABEL | FIELD | ACTION)
        self.key_container = tk.Frame(p_gemini, bg=COLOR_CARD_BG)
        self.key_container.pack(fill="x", pady=2)

        if self.existing_key:
            self._render_existing_key_view()
        else:
            self._render_new_key_view()

        # Compact Validation Status Rows
        self.val_box = tk.Frame(p_gemini, bg="#f8fafc", bd=1, relief="solid", highlightbackground=COLOR_BORDER, padx=8, pady=6)
        self.val_box.pack(fill="x", pady=(6, 4))

        f_val_k = tk.Frame(self.val_box, bg="#f8fafc")
        f_val_k.pack(fill="x")
        self.lbl_key_status_title = ttk.Label(f_val_k, text="API Key Status:", width=14, anchor="w", style="FieldLabel.TLabel")
        self.lbl_key_status_title.pack(side="left")
        self.lbl_val_key = tk.Label(
            f_val_k,
            text="● Configured" if self.existing_key else "⚪ Key required",
            font=("Segoe UI", 9, "bold"),
            bg="#f8fafc",
            fg=COLOR_SUCCESS if self.existing_key else COLOR_TEXT_MUTED,
            anchor="w",
        )
        self.lbl_val_key.pack(side="left")

        f_val_m = tk.Frame(self.val_box, bg="#f8fafc")
        f_val_m.pack(fill="x", pady=(2, 0))
        self.lbl_model_target_title = ttk.Label(f_val_m, text="Model Target:", width=14, anchor="w", style="FieldLabel.TLabel")
        self.lbl_model_target_title.pack(side="left")
        self.lbl_val_model = tk.Label(
            f_val_m,
            text=f"● {self.configured_model}",
            font=("Segoe UI", 9),
            bg="#f8fafc",
            fg=COLOR_NAVY,
            anchor="w",
        )
        self.lbl_val_model.pack(side="left")

        # Test Connection button
        self.btn_test = ttk.Button(
            p_gemini,
            text="⚡ Test Connection & Model Availability",
            command=self._start_connection_test,
        )
        self.btn_test.pack(fill="x", pady=(4, 0))

        # ── CARD 3: Public HTTPS / Cloudflare Named Tunnel (Bottom Full-Width) 
        card_tunnel = tk.Frame(content, bg=COLOR_CARD_BG, bd=1, relief="solid", highlightbackground=COLOR_BORDER)
        card_tunnel.grid(row=1, column=0, columnspan=2, pady=(0, 0), sticky="ew")

        self.btn_public_https = ttk.Button(
            card_tunnel, text="▸ 3. PUBLIC HTTPS (Advanced)",
            command=self._toggle_public_https, style="Action.TButton",
        )
        self.btn_public_https.pack(fill="x", padx=12, pady=8)
        self.public_https_body = tk.Frame(card_tunnel, bg=COLOR_CARD_BG, padx=14, pady=10)
        p_tunnel = self.public_https_body
        self.lbl_card3_desc = ttk.Label(
            p_tunnel,
            text="For a fixed public QR address: use your Cloudflare account, domain, and configured named tunnel.\nSkip this section for local Wi-Fi use.",
            style="Muted.TLabel",
        )
        self.lbl_card3_desc.pack(anchor="w", pady=(0, 6))

        f_tunnel_hdr = tk.Frame(p_tunnel, bg=COLOR_CARD_BG)
        f_tunnel_hdr.pack(fill="x", pady=(0, 6))
        self.btn_cf_dash = ttk.Button(
            f_tunnel_hdr,
            text="🌐 Open Cloudflare Zero Trust (Get Token)",
            command=lambda: webbrowser.open("https://one.dash.cloudflare.com/"),
        )
        self.btn_cf_dash.pack(side="right")

        # Row 1: Public URL
        f_puburl = tk.Frame(p_tunnel, bg=COLOR_CARD_BG)
        f_puburl.pack(fill="x", pady=2)
        self.lbl_pub_url = ttk.Label(f_puburl, text="Public URL:", width=16, anchor="w", style="FieldLabel.TLabel")
        self.lbl_pub_url.pack(side="left")
        self.entry_public_url = ttk.Entry(f_puburl, font=("Segoe UI", 9))
        self.entry_public_url.insert(0, self.current_network.get("public_url", ""))
        self.entry_public_url.bind("<KeyRelease>", lambda event: self._update_readiness_pills())
        self.entry_public_url.pack(side="left", fill="x", expand=True)

        # Row 2: Tunnel Binary Status + Download
        f_bin = tk.Frame(p_tunnel, bg=COLOR_CARD_BG)
        f_bin.pack(fill="x", pady=3)
        self.lbl_bin_title = ttk.Label(f_bin, text="Tunnel Binary:", width=16, anchor="w", style="FieldLabel.TLabel")
        self.lbl_bin_title.pack(side="left")
        self.lbl_bin_status = tk.Label(f_bin, text="Checking...", font=("Segoe UI", 9, "bold"), bg=COLOR_CARD_BG, fg=COLOR_TEXT_MUTED)
        self.lbl_bin_status.pack(side="left", padx=4)
        self.btn_download_cf = ttk.Button(f_bin, text="⬇️ Download cloudflared.exe", command=self._start_download_cloudflared)
        self.btn_download_cf.pack(side="right")

        # Row 3: Service Status + Refresh
        f_svc = tk.Frame(p_tunnel, bg=COLOR_CARD_BG)
        f_svc.pack(fill="x", pady=3)
        self.lbl_svc_title = ttk.Label(f_svc, text="Windows Service:", width=16, anchor="w", style="FieldLabel.TLabel")
        self.lbl_svc_title.pack(side="left")
        self.lbl_svc_status = tk.Label(f_svc, text="Checking...", font=("Segoe UI", 9, "bold"), bg=COLOR_CARD_BG, fg=COLOR_TEXT_MUTED)
        self.lbl_svc_status.pack(side="left", padx=4)
        self.btn_refresh_svc = ttk.Button(f_svc, text="🔄 Refresh", width=10, command=self._refresh_service_status)
        self.btn_refresh_svc.pack(side="right")

        # Row 4: Tunnel Token + Start / Install
        f_tok = tk.Frame(p_tunnel, bg=COLOR_CARD_BG)
        f_tok.pack(fill="x", pady=3)
        self.lbl_tok_title = ttk.Label(f_tok, text="Tunnel Token:", width=16, anchor="w", style="FieldLabel.TLabel")
        self.lbl_tok_title.pack(side="left")
        self.entry_tunnel_token = ttk.Entry(f_tok, font=("Consolas", 9), show="•")
        self.entry_tunnel_token.bind("<KeyRelease>", lambda event: self._update_readiness_pills())
        self.entry_tunnel_token.pack(side="left", fill="x", expand=True, padx=(0, 8))
        self.btn_install_svc = ttk.Button(f_tok, text="⚙️ Start / Install Service", command=self._start_or_install_service)
        self.btn_install_svc.pack(side="right")

        self.lbl_tunnel_help = ttk.Label(
            p_tunnel,
            text="• To get your Token: Open Cloudflare Zero Trust -> Networks -> Tunnels -> Configure -> Copy token string.\n• Token is saved locally to C:\\ProgramData\\cloudflared\\token. cloudflared.exe runs directly from this folder.",
            style="Muted.TLabel",
        )
        self.lbl_tunnel_help.pack(anchor="w", pady=(2, 0))

    def _apply_ui_language(self):
        self.root.title(self._t("win_title"))
        self.lbl_hdr_title.configure(text=self._t("hdr_title"))
        self.lbl_hdr_sub.configure(text=self._t("hdr_sub"))
        self.btn_lang_toggle.configure(text=self._t("lang_btn"))
        self.lbl_setup_prefix.configure(text=self._t("setup_lbl"))
        self.btn_cancel.configure(text=self._t("btn_cancel"))
        self.btn_save.configure(text=self._t("btn_save"))

        self.lbl_card1_title.configure(text=self._t("card1_title"))
        self.lbl_church_name.configure(text=self._t("lbl_church_name"))
        self.lbl_short_name.configure(text=self._t("lbl_short_name"))
        self.lbl_hint_short_name.configure(text=self._t("hint_short_name"))
        self.lbl_local_url.configure(text=self._t("lbl_local_url"))
        self.lbl_hint_local_url.configure(text=self._t("hint_local_url", suffix=self._port_suffix))
        self.lbl_logo.configure(text=self._t("lbl_logo"))
        self.btn_logo.configure(text=self._t("btn_logo"))
        self.lbl_pass.configure(text=self._t("lbl_pass"))
        self.btn_show_pass.configure(text=self._t("btn_hide" if self.is_pass_visible else "btn_show"))
        self.lbl_hint_optional.configure(text=self._t("hint_optional"))
        self.lbl_password_help.configure(text=self._t("hint_pass"))
        self.btn_gen_qr.configure(text=self._t("btn_gen_qr"))
        self.lbl_qr_help.configure(text=self._t("hint_qr"))

        self.lbl_card2_title.configure(text=self._t("card2_title"))
        self.btn_studio.configure(text=self._t("btn_studio"))
        self.btn_billing.configure(text=self._t("btn_billing"))
        self.lbl_key_status_title.configure(text=self._t("lbl_key_status"))
        if not self.testing and not self.validation_passed:
            self.lbl_val_key.configure(text=self._t("key_configured" if self.existing_key else "key_required"))
        self.lbl_model_target_title.configure(text=self._t("lbl_model_target"))
        self.btn_test.configure(text=self._t("btn_test"))

        self.btn_public_https.configure(text=self._t("card3_expanded" if self._public_https_expanded else "card3_collapsed"))
        self.lbl_card3_desc.configure(text=self._t("card3_desc"))
        self.btn_cf_dash.configure(text=self._t("btn_cf_dash"))
        self.lbl_pub_url.configure(text=self._t("lbl_pub_url"))
        self.lbl_bin_title.configure(text=self._t("lbl_bin"))
        self.lbl_svc_title.configure(text=self._t("lbl_svc"))
        self.btn_refresh_svc.configure(text=self._t("btn_refresh"))
        self.lbl_tok_title.configure(text=self._t("lbl_tok"))
        self.btn_install_svc.configure(text=self._t("btn_install_svc"))
        self.lbl_tunnel_help.configure(text=self._t("tunnel_help"))
        if hasattr(self, "lbl_api_key_field") and self.lbl_api_key_field.winfo_exists():
            self.lbl_api_key_field.configure(text=self._t("lbl_api_key"))
        if hasattr(self, "btn_replace_key") and self.btn_replace_key.winfo_exists():
            self.btn_replace_key.configure(text=self._t("btn_replace_key"))
        if hasattr(self, "btn_show_key") and self.btn_show_key.winfo_exists():
            self.btn_show_key.configure(text=self._t("btn_hide" if getattr(self, "is_key_visible", False) else "btn_show"))
        if hasattr(self, "btn_paste_key") and self.btn_paste_key.winfo_exists():
            self.btn_paste_key.configure(text=self._t("btn_paste"))
        if hasattr(self, "btn_cancel_replace") and self.btn_cancel_replace.winfo_exists():
            self.btn_cancel_replace.configure(text=self._t("btn_cancel_small"))

    def _toggle_public_https(self):
        self._public_https_expanded = not self._public_https_expanded
        if self._public_https_expanded:
            self.public_https_body.pack(fill="both", expand=True)
            self.btn_public_https.configure(text=self._t("card3_expanded"))
            self._refresh_service_status()
        else:
            self.public_https_body.pack_forget()
            self.btn_public_https.configure(text=self._t("card3_collapsed"))

    def _scroll_content(self, event):
        if self.content_canvas.yview() != (0.0, 1.0):
            self.content_canvas.yview_scroll(-int(event.delta / 120), "units")

    def _render_existing_key_view(self):
        for w in self.key_container.winfo_children():
            w.destroy()

        f_row = tk.Frame(self.key_container, bg=COLOR_CARD_BG)
        f_row.pack(fill="x", pady=2)

        self.lbl_api_key_field = ttk.Label(f_row, text=self._t("lbl_api_key"), width=14, anchor="w", style="FieldLabel.TLabel")
        self.lbl_api_key_field.pack(side="left")
        masked = mask_api_key(self.existing_key)
        lbl_masked = tk.Label(
            f_row,
            text=masked,
            font=("Consolas", 9, "bold"),
            bg="#edf2f7",
            fg=COLOR_TEXT_MAIN,
            padx=8,
            pady=2,
            relief="solid",
            bd=1,
        )
        lbl_masked.pack(side="left", fill="x", expand=True, padx=(0, 6))

        self.btn_replace_key = ttk.Button(f_row, text=self._t("btn_replace_key"), command=self._render_new_key_view)
        self.btn_replace_key.pack(side="right")

    def _render_new_key_view(self):
        for w in self.key_container.winfo_children():
            w.destroy()

        f_entry = tk.Frame(self.key_container, bg=COLOR_CARD_BG)
        f_entry.pack(fill="x", pady=2)

        self.lbl_api_key_field = ttk.Label(f_entry, text=self._t("lbl_api_key"), width=14, anchor="w", style="FieldLabel.TLabel")
        self.lbl_api_key_field.pack(side="left")
        self.entry_key = ttk.Entry(f_entry, font=("Consolas", 9), show="•")
        self.entry_key.bind("<KeyRelease>", self._on_key_changed)
        self.entry_key.pack(side="left", fill="x", expand=True, padx=(0, 4))

        self.is_key_visible = False

        def _toggle_visibility():
            self.is_key_visible = not self.is_key_visible
            self.entry_key.configure(show="" if self.is_key_visible else "•")
            self.btn_show_key.configure(text=self._t("btn_hide" if self.is_key_visible else "btn_show"))

        self.btn_show_key = ttk.Button(f_entry, text=self._t("btn_show"), width=6, command=_toggle_visibility)
        self.btn_show_key.pack(side="left", padx=2)

        def _paste_clipboard():
            try:
                clip = self.root.clipboard_get().strip()
                if clip:
                    self.entry_key.delete(0, tk.END)
                    self.entry_key.insert(0, clip)
                    self._on_key_changed()
            except Exception:
                pass

        self.btn_paste_key = ttk.Button(f_entry, text=self._t("btn_paste"), width=6, command=_paste_clipboard)
        self.btn_paste_key.pack(side="left", padx=2)

        if self.existing_key:
            self.btn_cancel_replace = ttk.Button(
                f_entry,
                text=self._t("btn_cancel_small"),
                width=6,
                command=self._render_existing_key_view,
            )
            self.btn_cancel_replace.pack(side="left", padx=2)

    def _on_key_changed(self, event=None):
        self.validation_passed = False
        self._update_readiness_pills()

    def _get_active_key(self) -> str:
        if hasattr(self, "entry_key") and self.entry_key.winfo_exists():
            return self.entry_key.get().strip()
        return self.existing_key.strip()

    def _choose_logo(self):
        file_types = [
            ("Image Files", "*.png *.jpg *.jpeg *.webp"),
            ("PNG Images", "*.png"),
            ("JPEG Images", "*.jpg *.jpeg"),
            ("WebP Images", "*.webp"),
            ("All Files", "*.*"),
        ]
        chosen = filedialog.askopenfilename(title="Select Church Logo", filetypes=file_types)
        if chosen:
            self.selected_logo_source = Path(chosen)
            self.lbl_logo_path.configure(text=f"Selected: {self.selected_logo_source.name}")

    def _start_connection_test(self):
        if self.testing:
            return

        key = self._get_active_key()
        if not key:
            messagebox.showwarning("API Key Required", "Please enter or paste your Gemini API key before testing.")
            return

        self.testing = True
        self.validation_passed = False
        self.btn_test.configure(state="disabled")
        self.lbl_val_key.configure(text="● Testing authentication...", fg=COLOR_TEXT_MUTED)
        self.lbl_val_model.configure(text=f"● Querying {self.configured_model}...", fg=COLOR_TEXT_MUTED)

        thread = threading.Thread(target=self._run_connection_test, args=(key,), daemon=True)
        thread.start()

    def _run_connection_test(self, key: str):
        key_valid = False
        model_valid = False
        error_msg = ""
        model_note = ""

        try:
            from google import genai
            client = genai.Client(api_key=key)
            models_iter = client.models.list()
            available_models = [
                m.name.removeprefix("models/")
                for m in models_iter
                if hasattr(m, "name")
            ]
            key_valid = True

            # Separate model check
            cfg_model = self.configured_model.strip()
            if cfg_model in available_models:
                model_valid = True
                model_note = f"● {cfg_model} available"
            else:
                live_models = [m for m in available_models if "live" in m or "translate" in m]
                if live_models:
                    model_note = f"● Found alternative: {live_models[0]}"
                    model_valid = True
                else:
                    model_note = f"✗ Model '{cfg_model}' not found in project"
                    model_valid = False

        except Exception as e:
            err_str = str(e)
            if key in err_str:
                err_str = err_str.replace(key, "••••••••")
            error_msg = err_str

        self.root.after(0, self._on_test_complete, key_valid, model_valid, error_msg, model_note)

    def _on_test_complete(self, key_valid: bool, model_valid: bool, error_msg: str, model_note: str):
        self.testing = False
        self.btn_test.configure(state="normal")

        if key_valid:
            self.lbl_val_key.configure(text="● Authenticated", fg=COLOR_SUCCESS)
            if model_valid:
                self.lbl_val_model.configure(text=model_note, fg=COLOR_SUCCESS)
                self.validation_passed = True
            else:
                self.lbl_val_model.configure(text=model_note, fg=COLOR_ERROR)
        else:
            self.lbl_val_key.configure(text="✗ Auth Failed", fg=COLOR_ERROR)
            self.lbl_val_model.configure(text=f"✗ {error_msg[:30]}", fg=COLOR_ERROR)

        self._update_readiness_pills()

    def _get_local_cloudflared_path(self) -> Path:
        return self.app_root / "cloudflared.exe"

    def _find_cloudflared(self) -> Path | None:
        local_path = self._get_local_cloudflared_path()
        if local_path.exists():
            return local_path
        which_path = shutil.which("cloudflared.exe") or shutil.which("cloudflared")
        if which_path and Path(which_path).exists():
            return Path(which_path)
        legacy_path = self.app_root.parent / "cloudflare_tunnel" / "cloudflared.exe"
        if legacy_path.exists():
            return legacy_path
        return None

    def _refresh_binary_status(self):
        if not hasattr(self, "lbl_bin_status"):
            return
        found = self._find_cloudflared()
        local_path = self._get_local_cloudflared_path()
        if found and found.exists():
            try:
                size_mb = found.stat().st_size / (1024 * 1024)
                size_str = f" ({size_mb:.1f} MB)"
            except Exception:
                size_str = ""
            if found.resolve() == local_path.resolve():
                self.lbl_bin_status.configure(
                    text=self._t("bin_present", size=size_str),
                    fg=COLOR_SUCCESS,
                )
            else:
                self.lbl_bin_status.configure(
                    text=self._t("bin_found", parent=found.parent.name, size=size_str),
                    fg=COLOR_SUCCESS,
                )
            if hasattr(self, "btn_download_cf"):
                self.btn_download_cf.configure(text=self._t("btn_redownload"), state="normal")
        else:
            self.lbl_bin_status.configure(
                text=self._t("bin_missing"),
                fg=COLOR_ERROR,
            )
            if hasattr(self, "btn_download_cf"):
                self.btn_download_cf.configure(text=self._t("btn_download"), state="normal")

    def _start_download_cloudflared(self):
        if getattr(self, "is_downloading_cf", False):
            return
        self.is_downloading_cf = True
        if hasattr(self, "btn_download_cf"):
            self.btn_download_cf.configure(text="⏳ Downloading (~54 MB)...", state="disabled")
        if hasattr(self, "lbl_bin_status"):
            self.lbl_bin_status.configure(text="⏳ Downloading cloudflared.exe (~54 MB)...", fg=COLOR_GOLD)

        threading.Thread(target=self._run_download_cloudflared, daemon=True).start()

    def _run_download_cloudflared(self):
        dest = self._get_local_cloudflared_path()
        temp_dest = dest.with_suffix(".tmp")
        success = False
        err_msg = ""
        try:
            import urllib.request
            req = urllib.request.Request(
                CLOUDFLARED_DOWNLOAD_URL,
                headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"},
            )
            with urllib.request.urlopen(req, timeout=60) as resp, open(temp_dest, "wb") as out:
                shutil.copyfileobj(resp, out)
            if temp_dest.exists() and temp_dest.stat().st_size > 10_000_000:
                if dest.exists():
                    try:
                        dest.unlink()
                    except Exception:
                        pass
                os.replace(str(temp_dest), str(dest))
                success = True
            else:
                err_msg = "Downloaded file is incomplete or corrupted."
        except Exception as e:
            err_msg = str(e)
            # Fallback using curl.exe
            try:
                import subprocess
                subprocess.run(
                    ["curl.exe", "-L", "--silent", "--show-error", "-o", str(temp_dest), CLOUDFLARED_DOWNLOAD_URL],
                    capture_output=True,
                    text=True,
                    timeout=120,
                )
                if temp_dest.exists() and temp_dest.stat().st_size > 10_000_000:
                    if dest.exists():
                        try:
                            dest.unlink()
                        except Exception:
                            pass
                    os.replace(str(temp_dest), str(dest))
                    success = True
                    err_msg = ""
            except Exception as e2:
                err_msg = f"{err_msg}; curl fallback failed: {e2}"
        finally:
            if temp_dest.exists():
                try:
                    temp_dest.unlink()
                except OSError:
                    pass

        self.root.after(0, self._on_download_complete, success, err_msg)

    def _on_download_complete(self, success: bool, err_msg: str):
        self.is_downloading_cf = False
        self._refresh_binary_status()
        self._refresh_service_status()
        if success:
            messagebox.showinfo(
                "Download Succeeded",
                f"cloudflared.exe was successfully downloaded directly into:\n{self._get_local_cloudflared_path()}\n\n"
                "You can now paste your Tunnel Token and click 'Start / Install Service'.",
            )
        else:
            messagebox.showerror(
                "Download Failed",
                f"Could not download cloudflared.exe automatically:\n{err_msg}\n\n"
                "Tip: You can manually place 'cloudflared.exe' in this folder.",
            )

    def _refresh_service_status(self):
        if self._service_check_pending:
            return
        self._service_check_pending = True
        self.lbl_svc_status.configure(text="Checking...", fg=COLOR_TEXT_MUTED)
        self.btn_refresh_svc.configure(state="disabled")
        self._update_readiness_pills()
        threading.Thread(target=self._query_service_status, daemon=True).start()
        self.root.after(50, self._poll_service_status)

    def _query_service_status(self):
        self._service_results.put(self.cloudflared_service._query())

    def _poll_service_status(self):
        try:
            state = self._service_results.get_nowait()
        except Empty:
            self.root.after(50, self._poll_service_status)
            return
        self._service_check_pending = False
        self.btn_refresh_svc.configure(state="normal")
        self._refresh_binary_status()
        self._cloudflared_state = state
        if state == "running":
            self.lbl_svc_status.configure(text=self._t("svc_running"), fg=COLOR_SUCCESS)
        elif state == "stopped":
            self.lbl_svc_status.configure(text=self._t("svc_stopped"), fg=COLOR_GOLD)
        elif state == "missing":
            self.lbl_svc_status.configure(text=self._t("svc_missing"), fg=COLOR_TEXT_MUTED)
        else:
            self.lbl_svc_status.configure(text=f"• {state.upper()}", fg=COLOR_TEXT_MUTED)

        self._update_readiness_pills()

    def _update_readiness_pills(self):
        # 1. Local Network readiness
        if hasattr(self, "entry_hostname") and self.entry_hostname.get().strip():
            self.lbl_pill_local.configure(text=self._t("pill_local_set"), bg="#dcfce7", fg=COLOR_SUCCESS)
        else:
            self.lbl_pill_local.configure(text=self._t("pill_local_req"), bg="#f1f5f9", fg=COLOR_TEXT_MUTED)

        # 2. Gemini readiness
        active_key = self._get_active_key()
        if self.validation_passed:
            self.lbl_pill_gemini.configure(text=self._t("pill_gem_ok"), bg="#dcfce7", fg=COLOR_SUCCESS)
        elif active_key:
            self.lbl_pill_gemini.configure(text=self._t("pill_gem_set"), bg="#fef9c3", fg=COLOR_GOLD)
        else:
            self.lbl_pill_gemini.configure(text=self._t("pill_gem_req"), bg="#f1f5f9", fg=COLOR_TEXT_MUTED)

        # 3. Cloudflare readiness
        public_url = self.entry_public_url.get().strip() if hasattr(self, "entry_public_url") else ""
        typed_token = self.entry_tunnel_token.get().strip() if hasattr(self, "entry_tunnel_token") else ""
        has_token = bool(typed_token or self.cloudflared_service.get_tunnel_token())
        state = self._cloudflared_state
        if not public_url or not (has_token or state in {"running", "stopped"}):
            self.lbl_pill_cloudflare.pack_forget()
            return
        self.lbl_pill_cloudflare.pack(side="left", padx=4)
        if state == "running":
            self.lbl_pill_cloudflare.configure(text=self._t("pill_cf_run"), bg="#dcfce7", fg=COLOR_SUCCESS)
        elif not self._find_cloudflared():
            self.lbl_pill_cloudflare.configure(text=self._t("pill_cf_dl"), bg="#fef9c3", fg=COLOR_GOLD)
        else:
            self.lbl_pill_cloudflare.configure(text=self._t("pill_cf_cfg"), bg="#fef9c3", fg=COLOR_GOLD)

    def _start_or_install_service(self):
        # 1. Verify binary exists or offer download
        cf_bin = self._find_cloudflared()
        if not cf_bin:
            if messagebox.askyesno(
                "cloudflared.exe Missing",
                "cloudflared.exe is required for public HTTPS access, but was not found in this folder.\n\n"
                "Would you like to automatically download the official Cloudflare binary now (~54 MB)?",
            ):
                self._start_download_cloudflared()
            return

        state = self.cloudflared_service._query()
        self._cloudflared_state = state
        raw_token = self.entry_tunnel_token.get().strip() if hasattr(self, "entry_tunnel_token") else ""
        token = sanitize_tunnel_token(raw_token)
        if token and hasattr(self, "entry_tunnel_token") and token != raw_token:
            self.entry_tunnel_token.delete(0, tk.END)
            self.entry_tunnel_token.insert(0, token)

        if state == "running":
            messagebox.showinfo("Cloudflared Service", "Cloudflared service is already RUNNING and active.")
            return

        if state == "stopped":
            success = self.cloudflared_service._run("start")
            self._update_readiness_pills()
            if success:
                messagebox.showinfo("Cloudflared Service", "Cloudflared service started successfully!")
            else:
                messagebox.showinfo(
                    "Service Info",
                    "The system Windows service could not be started directly without Administrator rights.\n\n"
                    "No problem: Live Translation will automatically run the tunnel in portable on-demand mode whenever you start the application.",
                )
            return

        if state == "missing":
            if not token:
                messagebox.showwarning(
                    "Tunnel Token Required",
                    "To configure Cloudflare Tunnel, please paste your Tunnel Token into the field above.\n\n"
                    "Where to find your token:\n"
                    "1. Open Cloudflare Zero Trust (https://one.dash.cloudflare.com)\n"
                    "2. Navigate to Networks ➔ Tunnels ➔ select your tunnel ➔ Configure\n"
                    "3. Under 'Install connector (Windows)', copy the token string.",
                )
                return

            # Save token directly to .env (single source of truth)
            try:
                update_tunnel_token(token)
            except Exception as e:
                messagebox.showwarning(".env Warning", f"Could not save token to .env: {e}")

            # Provision to C:\ProgramData\cloudflared\token for system service compatibility if writable
            token_dir = Path("C:/ProgramData/cloudflared")
            try:
                token_dir.mkdir(parents=True, exist_ok=True)
                (token_dir / "token").write_text(token, encoding="utf-8")
            except Exception:
                pass

            # Best-effort attempt to register Windows service
            try:
                import subprocess
                cf_exe_str = str(cf_bin)
                res = subprocess.run([cf_exe_str, "service", "install", token], capture_output=True, text=True, timeout=15)
                self._update_readiness_pills()
                out_lower = (res.stdout + " " + res.stderr).lower()
                if res.returncode == 0 or "installed" in out_lower:
                    if hasattr(self, "entry_tunnel_token"):
                        self.entry_tunnel_token.delete(0, tk.END)
                    messagebox.showinfo("Installation Complete", "Cloudflared Windows service installed successfully!\n\nThe token has been provisioned into the Windows service.")
                else:
                    messagebox.showinfo(
                        "Token Configured (Portable Mode Ready)",
                        "Your Cloudflare Tunnel token has been saved to .env!\n\n"
                        "Live Translation will automatically run the tunnel on-demand whenever you launch the app—no Administrator rights required.",
                    )
            except Exception:
                messagebox.showinfo(
                    "Token Configured (Portable Mode Ready)",
                    "Your Cloudflare Tunnel token has been saved to .env!\n\n"
                    "Live Translation will automatically run the tunnel on-demand whenever you launch the app—no Administrator rights required.",
                )

    def _save_and_finish(self):
        church_name = self.entry_church_name.get().strip() or "Starkville Korean Church"
        short_name = self.entry_short_name.get().strip() or "SKC"
        hostname = self.entry_hostname.get().strip() or "skc"
        active_key = self._get_active_key()

        if not active_key:
            if not messagebox.askyesno(
                "No API Key",
                "No Gemini API key has been configured.\n\nThe live translation service will not function without an API key.\n\nSave settings anyway?",
            ):
                return

        # 1. Handle logo copy
        logo_rel_path = self.current_church.get("logo", "branding/church-logo.png")
        if self.selected_logo_source and self.selected_logo_source.exists():
            branding_dir = self.app_root / "branding"
            branding_dir.mkdir(parents=True, exist_ok=True)
            dest_ext = self.selected_logo_source.suffix.lower() or ".png"
            dest_logo = branding_dir / f"church-logo{dest_ext}"

            try:
                shutil.copy2(self.selected_logo_source, dest_logo)
                logo_rel_path = f"branding/church-logo{dest_ext}"
            except Exception as e:
                messagebox.showerror("Logo Error", f"Failed to copy logo file: {e}")
                return

        # 2. Save church identity and public URL to config.yaml atomically
        try:
            save_church_identity(
                name=church_name,
                short_name=short_name,
                hostname=hostname,
                logo_rel_path=logo_rel_path,
            )
            public_url = self.entry_public_url.get().strip() if hasattr(self, "entry_public_url") else ""
            if public_url and public_url != self.current_network.get("public_url", ""):
                save_public_url(public_url=public_url, enable_tunnel=True)
        except Exception as e:
            messagebox.showerror("Configuration Error", f"Failed to save config.yaml: {e}")
            return

        # 3. Save API key to .env atomically if provided
        if active_key:
            try:
                update_gemini_api_key(active_key)
            except Exception as e:
                messagebox.showerror(".env Error", f"Failed to save .env file: {e}")
                return

        # 4. Save Operator Password to .env atomically
        operator_password = ""
        if hasattr(self, "entry_operator_password"):
            operator_password = self.entry_operator_password.get().strip()
            try:
                update_operator_password(operator_password)
            except Exception as e:
                messagebox.showerror(".env Error", f"Failed to save SKC_OPERATOR_PASSWORD to .env: {e}")
                return

        # 5. Export the local QR after settings are saved, without requiring a server.
        port_num = int(self.current_network.get("port", 8080))
        public_url = self.entry_public_url.get().strip() if hasattr(self, "entry_public_url") else ""
        qr_note = ""
        try:
            qr_res = export_qr_assets(
                self.app_root,
                hostname,
                port_num,
                church_name,
                short_name=short_name,
                public_url=public_url,
            )
            qr_note = (
                f"• Local URL: {qr_res['local_url']}\n"
                f"• QR image: {qr_res['local_png'].name} / {qr_res['local_named_png'].name}\n"
                f"• Print poster: {qr_res['poster'].name}\n"
            )
            if qr_res.get("public_named_png"):
                qr_note += f"• Public QR image: {qr_res['public_named_png'].name}\n"
        except (OSError, ValueError, ImportError) as exc:
            messagebox.showwarning(
                "Local QR Export", f"Settings were saved, but the local QR files could not be created:\n{exc}\n\n"
                "You can still use the QR code and print action on the operator page.",
            )

        # 6. Confirmation and optional launch
        pass_status = "Protected (Password set)" if operator_password else "Disabled (No password required)"
        resp = messagebox.askyesno(
            "Setup Complete",
            "Configuration saved successfully!\n\n"
            f"• Church: {church_name} ({short_name})\n"
            f"{qr_note}"
            f"• API Key: {mask_api_key(active_key)}\n"
            f"• Operator Console: {pass_status}\n\n"
            "Would you like to launch Live Translation now?",
        )

        if resp:
            self._launch_main_app()

        self.root.destroy()

    def _launch_main_app(self):
        import subprocess

        # If frozen executable, launch SKC_translation.exe next to setup
        if getattr(sys, "frozen", False):
            exe_target = self.app_root / "SKC_translation.exe"
            if exe_target.exists():
                subprocess.Popen([str(exe_target)], cwd=str(self.app_root))
                return

        # Development fallback
        main_py = self.app_root / "main.py"
        if main_py.exists():
            subprocess.Popen([sys.executable, str(main_py)], cwd=str(self.app_root))


def main():
    root = tk.Tk()
    try:
        from ctypes import windll
        windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        pass

    app = SetupApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
