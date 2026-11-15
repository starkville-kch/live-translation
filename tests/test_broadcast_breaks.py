"""Tests for CaptionBroadcaster sentence-boundary line breaks and /api/open-folder."""
import asyncio
from fastapi.testclient import TestClient

from app.broadcast import CaptionBroadcaster
from app.server import app


def test_broadcaster_commits_at_sentence_boundary():
    async def _run():
        b = CaptionBroadcaster(target_lang="en")
        q = b.add_client()
        s1 = "Through Christ's atoning death, and the Holy Spirit applying it to us, we have become one. "
        s2 = "Today we will look at the background of that"
        for tok in (s1 + s2).split(" "):
            b.on_caption_delta(tok + " ")
        commits = []
        while not q.empty():
            ev = q.get_nowait()
            if ev.kind == "commit":
                commits.append(ev.target)
        return commits, b._current_line

    commits, remainder = asyncio.run(_run())
    assert commits == [
        "Through Christ's atoning death, and the Holy Spirit applying it to us, we have become one."
    ]
    assert remainder.startswith("Today we will look at")


def test_broadcaster_keeps_short_prefix_attached():
    async def _run():
        b = CaptionBroadcaster(target_lang="en")
        q = b.add_client()
        for tok in ["Yes. ", "Today ", "we ", "are ", "reading ", "Ephesians ", "chapter ", "four."]:
            b.on_caption_delta(tok)
        commits = []
        while not q.empty():
            ev = q.get_nowait()
            if ev.kind == "commit":
                commits.append(ev.target)
        return commits

    commits = asyncio.run(_run())
    assert commits == []


def test_open_folder_blocks_non_localhost_client():
    client = TestClient(app)
    resp = client.post("/api/open-folder", json={"target": "sessions"})
    assert resp.status_code == 403


def test_record_rtt_respects_route_override_and_ws_telemetry():
    b = CaptionBroadcaster(target_lang="en")
    b.record_rtt("192.168.1.10", 55.0, client_id="c1", route_override="public")
    stats = b.get_telemetry_stats()
    assert stats["public_rtt_ms"] == 55
    assert stats["public_listeners"] == 1
    assert stats["local_rtt_ms"] is None

    with TestClient(app) as client:
        with client.websocket_connect("/ws/telemetry") as ws:
            ws.send_json({"type": "latency_ping", "client_id": "c_ws", "client_sent_ms": 100.0, "hostname": "skc.local"})
            pong = ws.receive_json()
            assert pong["type"] == "latency_pong"
            ws.send_json({"type": "latency_report", "client_id": "c_ws", "hostname": "skc.local", "rtt_ms": 12.4, "target_lang": "en"})
        status = client.get("/api/status").json()
        assert status["telemetry"]["local_rtt_ms"] == 12
