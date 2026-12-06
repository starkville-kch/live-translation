"""
app/audio.py — USB Mixer Audio Capture Pipeline
================================================
Starkville Korean Church (PCA) — Live Translation System
---------------------------------------------------------
Captures mono 16 kHz PCM16 audio from the church USB mixer and puts it into
an asyncio queue for downstream consumption by ``GeminiSession``.

Pipeline
--------
  USB Mixer ──USB──▶ PyAudio stream ──▶ _capture_loop() thread
                                              │
                               ┌──────────────┴─────────────────┐
                               ▼                                 ▼
                         downmix to mono              resample to 16 kHz
                        (numpy average)         (scipy Butterworth LPF +
                               │                 phase-tracking interpolator)
                               ▼
                    asyncio.Queue[bytes]  ──▶  GeminiSession.send_audio()

Audio format contract
---------------------
The Gemini Live API expects ``audio/pcm;rate=16000``:
  • Sample rate : 16,000 Hz
  • Channels    : 1 (mono)
  • Bit depth   : 16-bit signed integer (PCM16 / ``paInt16``)
  • Chunk size  : ``chunk_ms`` ms (default 100 ms = 1,600 samples = 3,200 bytes)

If the device supports 16 kHz mono natively (e.g. MME devices on Windows),
the stream is opened directly at that format and no software resampling
occurs.  Otherwise, numpy handles stereo-to-mono downmixing and a
``Resampler`` class applies a 4th-order Butterworth anti-aliasing filter
before decimating to 16 kHz.

Resilience
----------
- **DirectSound rejection:** Devices under the Windows DirectSound host API
  are refused at startup (known non-blocking ``stream.read()`` driver bug).
- **USB hot-plug reconnection:** If the USB device disconnects mid-capture,
  the loop retries with exponential backoff (2 s → 30 s cap) until the
  device reappears or ``stop()`` is called.

CLI helpers
-----------
  python -m app.audio --list            # print all input device indices + names
  python -m app.audio --test <idx> <s>  # record <s> seconds → test_capture_<idx>.wav
"""
import asyncio
import json
import math
import struct
import threading
import time
from dataclasses import dataclass, field
from enum import Enum
from typing import AsyncIterator, Callable

import numpy as np
from scipy import signal
from app.startup_timing import timed

pyaudio = None
_pa = None
_pyaudio_error: str | None = None

try:
    import pyaudio
    with timed("portaudio_initialization"):
        _pa = pyaudio.PyAudio()
except Exception as exc:
    _pyaudio_error = f"{type(exc).__name__}: {exc}"

from app.config import audio_cfg, save_audio_device
from app.events import operator_events
from app.logger import audio_log, log_directory
from app.recording import WeeklyRecording

if _pyaudio_error:
    audio_log.error("PyAudio initialization failed: %s", _pyaudio_error)

TARGET_RATE = 16000
TARGET_CHANNELS = 1
TARGET_WIDTH = 2  # PCM16 = 2 bytes per sample
SILENCE_FLOOR_RMS = 50  # below this = silence (for disconnection detection)
SILENCE_TIMEOUT_S = 10  # seconds of near-silence before "no signal" state


class _DirectSoundError(Exception):
    """Raised when a DirectSound device is detected — non-retryable."""


class AudioStatus(str, Enum):
    CONNECTED = "connected"
    NO_SIGNAL = "no_signal"
    DISCONNECTED = "disconnected"
    STOPPED = "stopped"


@dataclass
class DeviceInfo:
    index: int
    name: str
    max_input_channels: int
    default_sample_rate: float


@dataclass
class AudioState:
    status: AudioStatus = AudioStatus.STOPPED
    level_rms: float = 0.0  # 0–100 normalised
    device_name: str = ""
    last_update: float = field(default_factory=time.monotonic)


import json
import subprocess
import sys


def reinit_pyaudio() -> None:
    """Terminate and re-create the global PyAudio instance to refresh device list."""
    global _pa, _pyaudio_error
    if pyaudio is None:
        return
    try:
        if _pa is not None:
            _pa.terminate()
    except Exception:
        pass
    try:
        _pa = pyaudio.PyAudio()
        _pyaudio_error = None
    except Exception as exc:
        _pa = None
        _pyaudio_error = f"{type(exc).__name__}: {exc}"
        audio_log.error("PyAudio initialization failed: %s", _pyaudio_error)
def _clean_device_name(raw_name: str) -> str:
    """Strip trailing host API annotations like [MME] or [Windows WASAPI]."""
    import re
    return re.sub(r"\s*\[[^\]]+\]\s*$", "", raw_name).strip()


def _is_virtual_mapper_device(name: str) -> bool:
    """Filter out Windows default virtual routing endpoints that mirror actual hardware."""
    n_lower = name.lower()
    return any(v in n_lower for v in [
        "sound mapper",
        "primary sound capture",
        "주 사운드 캡처 드라이버",
        "주 사운드 캡쳐 드라이버",
        "microsoft sound mapper",
    ])


def list_input_devices(rescan: bool = False) -> list[DeviceInfo]:
    if rescan:
        # WORKAROUND: On Windows, PortAudio aggressively caches audio devices per process.
        # Spawning a fresh subprocess queries the OS hardware stack cleanly and bypasses the cache.
        # A frozen executable is not a Python interpreter and cannot execute -c.
        command = ([sys.executable, "--audio-devices-json"] if getattr(sys, "frozen", False)
                   else [sys.executable, "-m", "app.audio_devices"])
        try:
            res = subprocess.run(
                command,
                capture_output=True,
                text=True,
                timeout=5,
            )
            result = json.loads(res.stdout)
            if res.returncode == 0 and result.get("ok"):
                raw_list = result["devices"]
                reinit_pyaudio()
                return _deduplicate_devices([
                    DeviceInfo(
                        index=d["index"],
                        name=d["name"],
                        max_input_channels=d.get("max_input_channels", 1),
                        default_sample_rate=float(d.get("default_sample_rate", 16000.0)),
                    )
                    for d in raw_list
                ])
            audio_log.warning("Subprocess hardware rescan failed: %s", result.get("error", res.stderr.strip()))
        except Exception as e:
            audio_log.warning("Subprocess hardware rescan failed, falling back to in-process query: %s", e)

    if _pa is None:
        return []
    devices = []
    for i in range(_pa.get_device_count()):
        try:
            info = _pa.get_device_info_by_index(i)
            if info["maxInputChannels"] > 0:
                try:
                    api_info = _pa.get_host_api_info_by_index(info["hostApi"])
                    api_name = api_info["name"]
                    name_with_api = f"{info['name']} [{api_name}]"
                except Exception:
                    name_with_api = info["name"]
                devices.append(DeviceInfo(
                    index=i,
                    name=name_with_api,
                    max_input_channels=info["maxInputChannels"],
                    default_sample_rate=info["defaultSampleRate"],
                ))
        except Exception:
            pass
    return _deduplicate_devices(devices)


def _is_unwanted_device(name: str) -> bool:
    """Filter out virtual routing mappers, raw kernel pins (WDM-KS), and DirectSound endpoints."""
    n_lower = name.lower()
    # 1. Virtual loopback / mapper endpoints
    if any(v in n_lower for v in [
        "sound mapper",
        "primary sound capture",
        "주 사운드 캡처 드라이버",
        "주 사운드 캡쳐 드라이버",
        "microsoft sound mapper",
    ]):
        return True
    # 2. Raw Kernel Streaming (WDM-KS) board-level pins & loopbacks
    if "wdm-ks" in n_lower or "wdm_ks" in n_lower or "kernel streaming" in n_lower:
        return True
    # 3. DirectSound endpoints (known non-blocking read bug on Windows)
    if "directsound" in n_lower:
        return True
    return False


def _deduplicate_devices(devices: list[DeviceInfo]) -> list[DeviceInfo]:
    """Filter unwanted devices (WDM-KS, DirectSound, mappers) and deduplicate across APIs (WASAPI > MME)."""
    filtered = [d for d in devices if not _is_unwanted_device(d.name)]
    
    # Priority order for host APIs: WASAPI (1), MME (2), others (3)
    def _api_priority(d: DeviceInfo) -> int:
        n = d.name.lower()
        if "wasapi" in n:
            return 1
        if "mme" in n:
            return 2
        return 3

    # Group by clean physical device name
    best_by_clean_name: dict[str, DeviceInfo] = {}
    for d in filtered:
        clean = _clean_device_name(d.name)
        if not clean:
            continue
        if clean not in best_by_clean_name:
            best_by_clean_name[clean] = d
        else:
            current_best = best_by_clean_name[clean]
            if _api_priority(d) < _api_priority(current_best):
                best_by_clean_name[clean] = d

    return list(best_by_clean_name.values())


class Resampler:
    def __init__(self, src_rate: int, target_rate: int = 16000):
        self.src_rate = src_rate
        self.target_rate = target_rate
        self.ratio = src_rate / target_rate
        self.input_samples_count = 0
        
        # Design lowpass filter to prevent aliasing (cutoff at 7.5 kHz or 0.45 * target_rate)
        cutoff = min(7500.0, target_rate * 0.45)
        nyq = src_rate / 2.0
        normalized_cutoff = cutoff / nyq
        self.b, self.a = signal.butter(4, normalized_cutoff, btype='low')
        self.zi = signal.lfilter_zi(self.b, self.a)
        
    def process(self, samples: np.ndarray) -> np.ndarray:
        # Apply anti-aliasing filter
        filtered, self.zi = signal.lfilter(self.b, self.a, samples, zi=self.zi)
        
        n_in = len(filtered)
        if n_in == 0:
            return np.array([], dtype=np.int16)
            
        # Determine output sample range using exact integer math
        m_start = (self.input_samples_count * self.target_rate + self.src_rate - 1) // self.src_rate
        m_end = ((self.input_samples_count + n_in) * self.target_rate + self.src_rate - 1) // self.src_rate
        
        self.input_samples_count += n_in
        
        if m_start >= m_end:
            return np.array([], dtype=np.int16)
            
        m_indices = np.arange(m_start, m_end)
        # Convert output indices back to fractional input indices relative to current chunk
        out_indices = m_indices * self.ratio - (self.input_samples_count - n_in)
        
        # Linear interpolation
        idx_floor = out_indices.astype(np.int32)
        idx_ceil = np.minimum(idx_floor + 1, n_in - 1)
        frac = out_indices - idx_floor
        
        resampled = (1.0 - frac) * filtered[idx_floor] + frac * filtered[idx_ceil]
        return resampled.astype(np.int16)


def compute_rms(samples: np.ndarray) -> float:
    if len(samples) == 0:
        return 0.0
    mean_square = np.mean(samples.astype(np.float64) ** 2)
    return np.sqrt(mean_square)


def channel_diagnostics(pcm: bytes, channels: int) -> tuple[list[float], float | None]:
    """Measure native channel levels and stereo phase correlation."""
    samples = np.frombuffer(pcm, dtype=np.int16).reshape(-1, channels).astype(np.float64)
    rms = np.sqrt(np.mean(samples ** 2, axis=0)) / 32768.0
    dbfs = [float(20 * np.log10(level)) if level > 0 else float("-inf") for level in rms]
    correlation = None
    if channels == 2 and np.all(np.std(samples, axis=0) > 0):
        correlation = float(np.corrcoef(samples, rowvar=False)[0, 1])
    return dbfs, correlation


def _rms_to_level(rms: float) -> float:
    """Map raw RMS (0–32768) to 0–100 log scale."""
    if rms < 1:
        return 0.0
    db = 20 * math.log10(rms / 32768.0)
    # -60 dB = 0, 0 dB = 100
    return max(0.0, min(100.0, (db + 60) / 60 * 100))


class RealtimePacer:
    """Pace non-blocking audio reads to real time without accumulating drift."""

    def __init__(self, chunk_seconds: float, max_catchup_seconds: float = 0.5):
        self._chunk_seconds = chunk_seconds
        self._max_catchup_seconds = max_catchup_seconds
        self._deadline: float | None = None

    def sleep_duration(self, read_started: float, read_ended: float) -> float:
        """Return how long to sleep so fast reads do not outpace real time."""
        if self._deadline is None:
            self._deadline = read_started + self._chunk_seconds
        else:
            self._deadline += self._chunk_seconds

        read_duration = read_ended - read_started
        if read_duration >= self._chunk_seconds * 0.5:
            # Normal blocking read: anchor to the hardware clock if ahead, and cap slow-clock lag.
            if read_ended < self._deadline or read_ended > self._deadline + self._max_catchup_seconds:
                self._deadline = read_ended
            return 0.0

        # Fast read while behind real time (e.g. draining buffered chunks after a brief stall):
        # skip sleeping so the buffer drains and normal blocking reads resume.
        if read_ended >= self._deadline:
            if read_ended > self._deadline + self._max_catchup_seconds:
                self._deadline = read_ended
            return 0.0

        # Ahead of real time (true non-blocking driver behavior): sleep only to the target deadline.
        return self._deadline - read_ended


@dataclass
class CaptureTiming:
    """Cumulative native-input measurements, logged once a minute and on close."""
    started_at: float
    sample_rate: int
    channels: int
    reads: int = 0
    frames: int = 0
    read_seconds: float = 0.0
    read_max_seconds: float = 0.0
    processing_seconds: float = 0.0
    processing_max_seconds: float = 0.0
    throttle_seconds: float = 0.0
    fast_reads: int = 0
    interval_max_seconds: float = 0.0
    native_peak: float = 0.0
    native_step_peak: float = 0.0
    boundary_step_peak: float = 0.0
    last_read_at: float | None = None
    last_sample: tuple[int, ...] | None = None
    last_logged_at: float | None = None

    def observe(self, pcm: bytes, read_started: float, read_ended: float,
                finished: float, throttle_seconds: float) -> None:
        samples = np.frombuffer(pcm, dtype=np.int16).reshape(-1, self.channels)
        if not len(samples):
            return
        self.reads += 1
        self.frames += len(samples)
        read_time = read_ended - read_started
        processing = max(0.0, finished - read_ended - throttle_seconds)
        self.read_seconds += read_time
        self.read_max_seconds = max(self.read_max_seconds, read_time)
        self.processing_seconds += processing
        self.processing_max_seconds = max(self.processing_max_seconds, processing)
        self.throttle_seconds += throttle_seconds
        self.fast_reads += int(read_time < len(samples) / self.sample_rate * 0.5)
        if self.last_read_at is not None:
            self.interval_max_seconds = max(self.interval_max_seconds, read_ended - self.last_read_at)
        self.last_read_at = read_ended
        self.native_peak = max(self.native_peak, abs(int(samples.min())) / 32768, abs(int(samples.max())) / 32768)
        if len(samples) > 1:
            self.native_step_peak = max(self.native_step_peak, float(np.max(np.abs(np.diff(samples.astype(np.int32), axis=0)))) / 32768)
        if self.last_sample is not None:
            self.boundary_step_peak = max(self.boundary_step_peak,
                                          max(abs(int(a) - b) for a, b in zip(samples[0], self.last_sample)) / 32768)
        self.last_sample = tuple(int(value) for value in samples[-1])

    def summary(self, now: float, routing_dropped_chunks: int = 0) -> dict[str, float | int]:
        wall = max(0.0, now - self.started_at)
        audio = self.frames / self.sample_rate
        return {
            "reads": self.reads, "sample_rate": self.sample_rate, "channels": self.channels,
            "wall_s": round(wall, 3), "native_audio_s": round(audio, 3),
            "wall_minus_audio_s": round(wall - audio, 3),
            "read_mean_ms": round(self.read_seconds / max(1, self.reads) * 1000, 3),
            "read_max_ms": round(self.read_max_seconds * 1000, 3),
            "processing_mean_ms": round(self.processing_seconds / max(1, self.reads) * 1000, 3),
            "processing_max_ms": round(self.processing_max_seconds * 1000, 3),
            "throttle_s": round(self.throttle_seconds, 3), "fast_reads": self.fast_reads,
            "read_interval_max_ms": round(self.interval_max_seconds * 1000, 3),
            "native_peak": round(self.native_peak, 5),
            "native_step_peak": round(self.native_step_peak, 5),
            "native_boundary_step_peak": round(self.boundary_step_peak, 5),
            "routing_dropped_chunks": routing_dropped_chunks,
        }

    def log_if_due(self, now: float, routing_dropped_chunks: int = 0, *, final: bool = False) -> None:
        if self.reads and (final or now - (self.last_logged_at if self.last_logged_at is not None else self.started_at) >= 60):
            audio_log.info("Capture diagnostics (%s): %s", "final" if final else "periodic",
                           json.dumps(self.summary(now, routing_dropped_chunks), sort_keys=True))
            self.last_logged_at = now


class AudioCapture:
    def __init__(self, on_state_change: Callable[[AudioState], None] | None = None):
        self._cfg = audio_cfg()
        self._on_state_change = on_state_change
        self._state = AudioState()
        self._stop_event = threading.Event()
        self._queue: asyncio.Queue[bytes] = asyncio.Queue(maxsize=200)
        self._thread: threading.Thread | None = None
        self._loop: asyncio.AbstractEventLoop | None = None
        self._paused: bool = False
        self._recording: WeeklyRecording | None = None
        self._dropped_capture_chunks = 0

    def _emit(self, **kwargs):
        for k, v in kwargs.items():
            setattr(self._state, k, v)
        self._state.last_update = time.monotonic()
        if self._on_state_change:
            self._on_state_change(AudioState(**vars(self._state)))

    def start(self, device_index: int | None = None) -> None:
        if self._thread and self._thread.is_alive():
            raise RuntimeError("Previous audio capture has not stopped yet")
        self._dropped_capture_chunks = 0
        if device_index is None:
            device_index = self._cfg.get("device_index")
        if device_index is not None:
            save_audio_device(device_index)
        self._device_index = device_index
        self._paused = False
        self._stop_event.clear()
        self._loop = asyncio.get_event_loop()
        self._recording = WeeklyRecording(log_directory() / "recordings" / "current_week")
        self._recording.start()
        self._thread = threading.Thread(target=self._capture_loop, daemon=True)
        self._thread.start()

    def pause(self) -> None:
        """Pause audio routing — reads continue for level metering but frames are dropped immediately."""
        self._paused = True

    def resume(self) -> None:
        """Resume audio routing."""
        self._paused = False

    def drain(self) -> None:
        """Purge all buffered audio chunks from the queue."""
        while not self._queue.empty():
            try:
                self._queue.get_nowait()
            except Exception:
                break

    def stop(self) -> None:
        self.finish_recording()
        self._paused = False
        self._emit(status=AudioStatus.STOPPED, level_rms=0.0)

    @property
    def recording_info(self) -> dict:
        return self._recording.info if self._recording else {"status": "disabled"}

    def finish_recording(self) -> None:
        """Stop capture and finalize its backup before the session export."""
        self._stop_event.set()
        if self._thread and self._thread is not threading.current_thread():
            self._thread.join(timeout=2)
        if self._recording:
            self._recording.stop()

    @property
    def is_paused(self) -> bool:
        return self._paused

    @property
    def state(self) -> AudioState:
        return AudioState(**vars(self._state))

    async def chunks(self) -> AsyncIterator[bytes]:
        while not self._stop_event.is_set():
            try:
                chunk = await asyncio.wait_for(self._queue.get(), timeout=1.0)
                yield chunk
            except asyncio.TimeoutError:
                continue

    def _capture_loop(self) -> None:
        chunk_ms = self._cfg.get("chunk_ms", 100)
        backoff = 2.0
        max_backoff = 30.0

        while not self._stop_event.is_set():
            stream = None
            try:
                self._open_and_read(chunk_ms)
                # If _open_and_read returns normally, the inner loop broke
                # due to a stream read error — fall through to retry.
                backoff = 2.0  # Reset on any successful connection period
            except _DirectSoundError:
                # Fatal — don't retry, DirectSound will never work correctly
                return
            except Exception as e:
                audio_log.warning("Audio capture error: %s — retrying in %.0fs", e, backoff)
                self._emit(status=AudioStatus.DISCONNECTED, level_rms=0.0)

            # Wait before retry (interruptible by stop_event)
            if self._stop_event.wait(timeout=backoff):
                break
            backoff = min(backoff * 2, max_backoff)

            # Re-initialize PyAudio so re-plugged USB devices are discoverable
            self._reinit_pyaudio()

        audio_log.info("Audio capture stopped")

    def _reinit_pyaudio(self) -> None:
        """Terminate and re-create the global PyAudio instance.

        After a USB device is unplugged and re-plugged, PortAudio's cached
        device list is stale. Terminating and re-creating forces a fresh
        enumeration so the device index becomes valid again.
        """
        reinit_pyaudio()

    def _open_and_read(self, chunk_ms: int) -> None:
        """Open the audio stream and run the read loop.

        Returns normally when the stream breaks (e.g. USB disconnect).
        Raises _DirectSoundError if the device uses DirectSound.
        Raises Exception for any other open/setup failure.
        """
        if _pa is None:
            detail = _pyaudio_error or "audio hardware is unavailable"
            audio_log.error("PyAudio is not initialized: %s", detail)
            self._emit(status=AudioStatus.DISCONNECTED, level_rms=0.0)
            raise RuntimeError(f"PyAudio is not initialized: {detail}")

        device_info = (_pa.get_device_info_by_index(self._device_index)
                       if self._device_index is not None
                       else _pa.get_default_input_device_info())

        # ── DirectSound rejection ───────────────────────────────────
        try:
            api_info = _pa.get_host_api_info_by_index(device_info["hostApi"])
            if "DirectSound" in api_info.get("name", ""):
                audio_log.error(
                    "Device '%s' uses the DirectSound host API, which has a "
                    "known non-blocking read bug. Please select the [MME] or "
                    "[Windows WASAPI] version of this device instead.",
                    device_info["name"]
                )
                self._emit(status=AudioStatus.DISCONNECTED, level_rms=0.0)
                raise _DirectSoundError()
        except _DirectSoundError:
            raise
        except Exception:
            pass  # Can't determine host API — proceed cautiously

        # ── Native 16kHz mono detection ─────────────────────────────
        native_16k = False
        try:
            native_16k = _pa.is_format_supported(
                rate=TARGET_RATE,
                input_device=self._device_index if self._device_index is not None
                    else device_info["index"],
                input_channels=1,
                input_format=pyaudio.paInt16,
            )
        except Exception:
            pass

        if native_16k:
            src_rate = TARGET_RATE
            src_channels = 1
            audio_log.info("Device supports native 16kHz mono — bypassing resampler")
        else:
            src_channels = min(int(device_info["maxInputChannels"]), 2)
            src_rate = int(device_info["defaultSampleRate"])

        frames_per_chunk = int(src_rate * chunk_ms / 1000)

        stream = _pa.open(
            format=pyaudio.paInt16,
            channels=src_channels,
            rate=src_rate,
            input=True,
            input_device_index=self._device_index,
            frames_per_buffer=frames_per_chunk,
        )

        timing = CaptureTiming(time.monotonic(), src_rate, src_channels)
        try:
            self._emit(
                status=AudioStatus.CONNECTED,
                device_name=device_info["name"],
            )
            operator_events.add("audio", f"Audio connected: {device_info['name']}")
            audio_log.info("Audio capture started: %s @ %dHz %dch",
                           device_info["name"], src_rate, src_channels)

            resampler = None
            if src_rate != TARGET_RATE:
                resampler = Resampler(src_rate, TARGET_RATE)

            needs_downmix = src_channels > 1
            last_nonsilent = time.monotonic()
            non_blocking_warned = False
            prev_audio_status = AudioStatus.CONNECTED
            next_channel_log = 0.0
            expected_duration = chunk_ms / 1000.0
            pacer = RealtimePacer(expected_duration)

            while not self._stop_event.is_set():
                t_start = time.monotonic()
                try:
                    raw = stream.read(frames_per_chunk, exception_on_overflow=False)
                except OSError as e:
                    audio_log.warning("Stream read error (device likely disconnected): %s", e)
                    self._emit(status=AudioStatus.DISCONNECTED, level_rms=0.0)
                    operator_events.add("error", "Audio device disconnected", {"error": str(e)})
                    return  # Return to outer retry loop

                t_end = time.monotonic()
                native_pcm = raw
                throttled_seconds = 0.0
                if self._recording:
                    self._recording.submit(raw, src_rate, src_channels, t_end)
                if t_end >= next_channel_log:
                    levels, correlation = channel_diagnostics(raw, src_channels)
                    audio_log.debug(
                        "Input channel diagnostics: rate=%d channels=%d rms_dbfs=%s lr_correlation=%s",
                        src_rate, src_channels, [round(level, 2) for level in levels],
                        round(correlation, 4) if correlation is not None else None,
                    )
                    next_channel_log = t_end + 60.0
                read_duration = t_end - t_start

                # Rate-limit safety net for non-blocking driver bugs (deadline-based to avoid drift)
                sleep_time = pacer.sleep_duration(t_start, t_end)
                if sleep_time > 0:
                    if not non_blocking_warned:
                        audio_log.warning(
                            "Audio device read returned instantly (took %.6fs for "
                            "expected %.3fs). Throttling to real-time.",
                            read_duration, expected_duration
                        )
                        non_blocking_warned = True
                    throttle_started = time.monotonic()
                    self._stop_event.wait(timeout=sleep_time)
                    throttled_seconds = time.monotonic() - throttle_started

                # Convert to numpy array
                samples = np.frombuffer(raw, dtype=np.int16)

                # Downmix to mono if needed
                if needs_downmix:
                    samples = samples.reshape(-1, src_channels)
                    samples = (samples.sum(axis=1) // src_channels).astype(np.int16)

                # Resample to 16kHz if needed
                if resampler is not None:
                    samples = resampler.process(samples)

                rms = compute_rms(samples)
                level = _rms_to_level(rms)

                # Convert back to bytes for queue/SSE/Gemini
                raw = samples.tobytes()

                now = time.monotonic()
                if rms > SILENCE_FLOOR_RMS:
                    last_nonsilent = now

                if now - last_nonsilent > SILENCE_TIMEOUT_S:
                    status = AudioStatus.NO_SIGNAL
                else:
                    status = AudioStatus.CONNECTED

                if status != prev_audio_status:
                    if status == AudioStatus.NO_SIGNAL:
                        operator_events.add("warning", "Audio: no signal detected")
                    elif status == AudioStatus.CONNECTED and prev_audio_status == AudioStatus.NO_SIGNAL:
                        operator_events.add("audio", "Audio signal restored")
                    prev_audio_status = status

                self._emit(status=status, level_rms=level)
                self._route_chunk(raw)
                finished = time.monotonic()
                timing.observe(native_pcm, t_start, t_end, finished, throttled_seconds)
                timing.log_if_due(finished, self._dropped_capture_chunks)
        finally:
            timing.log_if_due(time.monotonic(), self._dropped_capture_chunks, final=True)
            try:
                stream.stop_stream()
                stream.close()
            except Exception:
                pass

    def _route_chunk(self, data: bytes) -> None:
        """Forward processed mono PCM to the translation queue."""
        if self._loop and not self._loop.is_closed():
            asyncio.run_coroutine_threadsafe(self._enqueue(data), self._loop)

    async def _enqueue(self, data: bytes) -> None:
        if self._paused:
            return  # Discard frame immediately during pause
        try:
            self._queue.put_nowait(data)
        except asyncio.QueueFull:
            self._dropped_capture_chunks += 1
            try:
                self._queue.get_nowait()  # Drop oldest chunk to maintain recency
                self._queue.put_nowait(data)
            except Exception:
                pass


# CLI helper: python -m app.audio --list  or  --test <index> <seconds>
if __name__ == "__main__":
    import sys

    if "--list" in sys.argv:
        for d in list_input_devices():
            print(f"[{d.index:2d}] {d.name}  ({int(d.default_sample_rate)}Hz, {d.max_input_channels}ch)")

    elif "--test" in sys.argv:
        import wave
        idx = int(sys.argv[sys.argv.index("--test") + 1])
        duration = int(sys.argv[sys.argv.index("--test") + 2]) if len(sys.argv) > sys.argv.index("--test") + 2 else 10
        out_path = f"test_capture_{idx}.wav"
        print(f"Recording {duration}s from device {idx} → {out_path}")

        frames = []
        loop = asyncio.new_event_loop()

        def collect():
            async def _run():
                cap = AudioCapture()
                cap._loop = loop
                cap.start(device_index=idx)
                start = time.monotonic()
                async for chunk in cap.chunks():
                    frames.append(chunk)
                    if time.monotonic() - start >= duration:
                        cap.stop()
                        break
            loop.run_until_complete(_run())

        collect()
        with wave.open(out_path, "wb") as wf:
            wf.setnchannels(1)
            wf.setsampwidth(2)
            wf.setframerate(TARGET_RATE)
            wf.writeframes(b"".join(frames))
        print(f"Saved {out_path} ({len(frames)} chunks)")
