"""
tests/test_operator_ui.py — Tests for Operator Console UI & Status Lifecycle
"""
import asyncio
import time
from pathlib import Path
import pytest
from fastapi.testclient import TestClient

from app.server import app, _state, ServiceState
import app.server as server_mod


def test_operator_html_structure_and_accessibility():
    client = TestClient(app)
    resp = client.get("/admin")
    assert resp.status_code == 200
    html = resp.text

    css_resp = client.get("/static/css/operator.css")
    assert css_resp.status_code == 200
    css = css_resp.text

    js_resp = client.get("/static/js/operator.js")
    assert js_resp.status_code == 200
    js = js_resp.text

    # 1. Check fixed 3-element control bar IDs
    assert 'id="service-status-pill"' in html
    assert 'id="btn-primary-action"' in html
    assert 'id="btn-stop"' in html

    # 2. Check accessibility: aria-live, role=status, and prefers-reduced-motion CSS
    assert 'role="status"' in html
    assert 'aria-live="polite"' in html
    assert "@media (prefers-reduced-motion: reduce)" in css
    assert ".service-status-pill.status-paused" in css
    assert "animation: none" in css

    # 3. Check neutral disabled stop button styling
    assert ".btn-action.btn-stop:disabled" in css
    assert "var(--color-warm-100)" in css

    # 4. Check pause subtitle string
    assert "Resume 필요" in js

    # 5. Check calm static running state (no pulse animation on green dot)
    assert ".service-status-pill.status-running .status-dot" in css
    assert "pulse-dot" not in css

    # 6. Check Top Navigation Bar: ss-internet and ss-gemini are removed, other status pills present
    assert 'id="ss-internet"' not in html
    assert 'id="ss-gemini"' not in html
    assert 'id="ss-audio"' in html
    assert 'id="ss-translation"' in html

    # 7. Check Status Monitor Card: Gemini session row is removed, audio input is single-line with ellipsis
    assert 'id="stat-session"' not in html
    assert '<span class="sg-label sg-wide tooltip">Gemini 세션' not in html
    assert 'id="stat-audio"' in html
    assert "#stat-audio" in css
    assert "text-overflow: ellipsis" in css

    # 8. The model selector offers only the two translation models.
    assert 'id="btn-refresh-devices"' in html
    assert '<select id="stat-model-name"' in html
    assert 'value="gemini-4-live-translate"' in html
    assert 'value="gemini-3.5-live-translate-preview"' in html
    assert client.post("/api/config/model", json={"model": "gemini-4-live"}).status_code == 400
    assert client.post("/api/models/test", json={"model": "stale"}).status_code == 409
    assert 'id="stat-model-status"' in html
    assert 'id="btn-test-selected-model"' in html

    # Drift recovery controls remain removed; network details are available on demand.
    assert 'id="drift-manual"' not in html
    assert 'id="drift-auto"' not in html
    assert 'id="output-hidden-indicator"' in html
    assert 'id="stat-audio-class"' not in html
    assert 'id="card-youtube-chapters"' not in html
    assert 'id="btn-open-glossary"' not in html
    assert 'id="modal-glossary"' not in html
    assert 'id="telemetry-panel"' in html
    assert 'id="telemetry-toggle" aria-expanded="false" aria-controls="telemetry-body"' in html
    assert 'id="stat-gemini-lat"' in html
    assert 'id="stat-local-rtt"' in html
    assert 'id="stat-public-rtt"' in html
    assert 'id="stat-overall-delay"' in html
    assert 'id="stat-attendees"' in html
    assert 'id="stat-cost"' in html

    # 9. Check bilingual interface controls & styles
    assert 'id="btn-ui-en"' in html
    assert 'id="btn-ui-ko"' in html
    assert '[data-lang]' in css
    assert 'html[lang="ko"] [data-lang="ko"]' in css
    assert 'html[lang="en"] [data-lang="en"]' in css
    assert 'setOperatorUiLanguage' in js
    assert 'skc_ui_lang' in js

    # 10. Check Attendee QR Access (Public HTTPS & Local Wi-Fi dual QR support)
    assert 'id="qr-access-tabs"' in html
    assert 'id="qr-tab-public"' in html
    assert 'id="qr-tab-local"' in html
    assert 'id="qr-img"' in html
    assert 'id="qr-public-url"' in html
    assert 'id="stat-level-bar"' in html
    assert 'id="dual-qr-modal"' in html
    assert 'id="modal-qr-public-img"' in html
    assert 'id="modal-qr-local-img"' in html
    assert 'switchQrMode' in js
    assert 'openDualQrModal' in js
    assert '#qr-access-tabs input[type="radio"]:checked + .seg-label' in css

    # 11. Event log lives in the right sidebar (.col-side) below Attendee Access
    side_pos = html.index('<div class="col-side">')
    qr_pos = html.index('id="qr-toggle"')
    events_pos = html.index('id="card-events"')
    assert side_pos < qr_pos < events_pos



def test_api_devices_and_rescan():
    client = TestClient(app)
    # Default listing
    resp = client.get("/api/devices")
    assert resp.status_code == 200
    devices = resp.json()
    assert isinstance(devices, list)

    # Rescan listing
    resp_rescan = client.get("/api/devices?rescan=true")
    assert resp_rescan.status_code == 200
    devices_rescan = resp_rescan.json()
    assert isinstance(devices_rescan, list)


def test_api_status_includes_pause_duration():
    client = TestClient(app)
    resp = client.get("/api/status")
    assert resp.status_code == 200
    data = resp.json()

    assert "service_running" in data
    assert "state" in data
    assert "paused" in data
    assert "pause_duration_s" in data
    assert isinstance(data["pause_duration_s"], (int, float))


def test_pause_resume_status_lifecycle():
    client = TestClient(app)

    # Simulate running service state on server and manager
    server_mod._state = ServiceState.RUNNING
    server_mod.manager._is_running = True
    server_mod.manager._is_paused = False
    server_mod.manager._pause_start = None

    # Status while active
    st_run = client.get("/api/status").json()
    assert st_run["service_running"] is True
    assert st_run["paused"] is False
    assert st_run["pause_duration_s"] == 0.0
    assert client.post("/api/config/model", json={"model": "invalid"}).status_code == 409

    # Pause
    resp_pause = client.post("/api/pause")
    assert resp_pause.status_code == 200
    assert resp_pause.json()["paused"] is True

    # Status while paused
    st_paused = client.get("/api/status").json()
    assert st_paused["paused"] is True
    assert client.post("/api/config/model", json={"model": "invalid"}).status_code == 409
    assert st_paused["pause_duration_s"] >= 0.0

    # Resume
    resp_resume = client.post("/api/resume")
    assert resp_resume.status_code == 200
    assert resp_resume.json()["paused"] is False

    # Status after resume
    st_resumed = client.get("/api/status").json()
    assert st_resumed["paused"] is False
    assert st_resumed["pause_duration_s"] == 0.0

    # Reset state
    server_mod._state = ServiceState.STOPPED
    server_mod.manager._is_running = False
    server_mod.manager._is_paused = False
    server_mod.manager._pause_start = None


def test_operator_default_ui_language_config():
    client = TestClient(app)

    # 1. Verify status contains default_ui_language in church info
    st = client.get("/api/status").json()
    assert "church" in st
    assert "default_ui_language" in st["church"]
    assert st["church"]["default_ui_language"] in ("ko", "en")

    # 2. Verify admin HTML body has data-default-ui-lang attribute
    resp = client.get("/admin")
    assert resp.status_code == 200
    assert 'data-default-ui-lang=' in resp.text

    # 3. Update via endpoint
    from unittest.mock import patch
    with patch("app.server.is_authenticated", return_value=True):
        res_post = client.post("/api/config/ui-language", json={"default_ui_language": "en"})
        assert res_post.status_code == 200
        assert res_post.json()["default_ui_language"] == "en"

        st_after = client.get("/api/status").json()
        assert st_after["church"]["default_ui_language"] == "en"

        # Revert back to ko
        client.post("/api/config/ui-language", json={"default_ui_language": "ko"})


def test_operator_js_syntax():
    import subprocess
    import shutil
    node_bin = shutil.which("node")
    if node_bin:
        js_file = Path(__file__).resolve().parent.parent / "app" / "static" / "js" / "operator.js"
        res = subprocess.run([node_bin, "-c", str(js_file)], capture_output=True, text=True)
        assert res.returncode == 0, f"Syntax error in operator.js: {res.stderr}"

        npx = shutil.which("npx")
        if npx:
            lint_res = subprocess.run([npx, "--no-install", "eslint", str(js_file)], capture_output=True, text=True, shell=True)
            assert lint_res.returncode == 0, f"ESLint no-undef error in operator.js:\n{lint_res.stdout}\n{lint_res.stderr}"

