import asyncio
import logging

import numpy as np
import pytest

from app.audio import AudioCapture, CaptureTiming


def test_capture_diagnostics_measure_drift_without_changing_pcm(caplog):
    pcm = np.tile(np.array([-3000, 0, 1000, 3000], dtype=np.int16), 1200).tobytes()
    original = bytes(pcm)
    timing = CaptureTiming(0, 48000, 1)
    timing.observe(pcm, 0, 0.05, 0.102, 0.05)
    timing.observe(pcm, 0.102, 0.152, 0.204, 0.05)
    summary = timing.summary(0.204, routing_dropped_chunks=2)
    assert summary["native_audio_s"] == 0.2
    assert summary["wall_minus_audio_s"] == 0.004
    assert summary["read_mean_ms"] == 50
    assert summary["processing_mean_ms"] == 2
    assert summary["throttle_s"] == 0.1
    assert summary["routing_dropped_chunks"] == 2
    assert summary["native_boundary_step_peak"] == pytest.approx(6000 / 32768, abs=1e-5)
    assert pcm == original
    with caplog.at_level(logging.INFO, logger="audio"):
        timing.log_if_due(59)
        timing.log_if_due(60)
        timing.log_if_due(61)
        timing.log_if_due(61, final=True)
    records = [record for record in caplog.records if "Capture diagnostics" in record.message]
    assert len(records) == 2
    assert "periodic" in records[0].message and "final" in records[1].message


def test_capture_queue_counts_drops_and_keeps_pause_behavior():
    async def run():
        capture = AudioCapture()
        capture._queue = asyncio.Queue(maxsize=2)
        for value in (b"a", b"b", b"c"):
            await capture._enqueue(value)
        assert capture._dropped_capture_chunks == 1
        assert capture._queue.get_nowait() == b"b"
        assert capture._queue.get_nowait() == b"c"
        capture._paused = True
        await capture._enqueue(b"paused")
        assert capture._queue.empty()
    asyncio.run(run())
