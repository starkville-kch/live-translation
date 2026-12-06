import asyncio
import logging

import numpy as np
import pytest

from app.audio import AudioCapture, CaptureTiming, RealtimePacer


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


def test_realtime_pacer_eliminates_cumulative_drift_under_overshoot():
    """Simulates Dec 6 non-blocking fast reads with processing time and Windows sleep overshoot."""
    pacer = RealtimePacer(chunk_seconds=0.1)
    now = 0.0
    max_drift = 0.0
    for i in range(1, 1001):
        read_start = now
        read_end = now + 0.0002  # instant read (0.2ms)
        sleep_time = pacer.sleep_duration(read_start, read_end)
        assert 0.0 <= sleep_time <= 0.1
        # Simulate Windows timer overshoot (+1.7ms) + chunk processing (+1.1ms)
        actual_sleep = (sleep_time + 0.0017) if sleep_time > 0 else 0.0
        now = read_end + actual_sleep + 0.0011
        max_drift = max(max_drift, abs(now - i * 0.1))
    assert abs(now - 100.0) < 0.01
    assert max_drift < 0.02  # stays far below recording.py's 0.25s silence-gap threshold


def test_realtime_pacer_drains_buffered_fast_read_after_brief_stall():
    """After a brief OS stall, a buffered fast read should not sleep so blocking reads resume."""
    pacer = RealtimePacer(chunk_seconds=0.1)
    assert pacer.sleep_duration(0.0, 0.100) == 0.0
    assert pacer.sleep_duration(0.101, 0.201) == 0.0
    # Brief 120ms OS stall leaves chunk 3 already buffered when read() is called at t=0.320.
    assert pacer.sleep_duration(0.320, 0.3202) == 0.0
    # Next read blocks normally again until 0.420.
    assert pacer.sleep_duration(0.321, 0.420) == 0.0


def test_realtime_pacer_bounds_clock_skew_and_catchup_burst():
    """Hardware clock skew must neither over-sleep nor allow unbounded unthrottled bursts."""
    fast_hw = RealtimePacer(chunk_seconds=0.1)
    t = 0.0
    for _ in range(500):
        # Hardware delivers chunks slightly fast (99.9ms) via normal blocking reads.
        assert fast_hw.sleep_duration(t, t + 0.0999) == 0.0
        t += 0.0999
    # A subsequent fast read must never sleep more than one chunk duration.
    assert 0.0 <= fast_hw.sleep_duration(t, t + 0.001) <= 0.1

    slow_hw = RealtimePacer(chunk_seconds=0.1, max_catchup_seconds=0.5)
    assert slow_hw.sleep_duration(0.0, 0.100) == 0.0
    # After a 2.0s stall, deadline re-anchors to 2.1002 so a broken driver cannot burst for 2.0s unthrottled.
    assert slow_hw.sleep_duration(2.1, 2.1002) == 0.0
    slept = slow_hw.sleep_duration(2.101, 2.1012)
    assert slept == pytest.approx(0.0990, abs=1e-4)
