# Changelog

All notable changes to the Starkville Korean Church Live Translation System will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [3.5.0] - 2026-12-19

### Added
- Added a Translation Model menu to the operator console. Operators can select Gemini 4 Live Translate or Gemini 3.5 Live Translate before starting, test the selected connection, and keep the choice across restarts.

### Changed
- Made Gemini 4 Live Translate the default for new installations. Existing installations retain the model in `config.yaml`. Stop the service before switching models. Pause and Resume keep the same model for all target languages.
- Updated the built-in help and both setup guides. Marked Korean and English text separately on the printable local QR poster.

## [3.4.8] - 2026-12-06

### Fixed in the refreshed Windows download (2026-12-12)

- Counted each connected attendee page once across the total, network, and language breakdowns. Switching languages moves the page to its new language, closing it removes it from the count, and the operator preview is excluded.
- Kept language rows and the QR card in place when choosing a primary language. Enabled languages now have a visible primary-language action, and the console explains how the attendee default relates to the operator's monitor language. The QR toggle uses a secondary style and the header indicates the selected interface language.

### Changed
- Grouped microphone selection, capture status, and the input level meter at the top left of the operator console. The attendee QR code opens by default in the two-column layout. Operators can print the poster below the translation languages or open the attendee page from the caption preview.
- Made the caption preview vertically resizable with 36px more default height across desktop and stacked layouts, and moved the event log below the folder buttons. The folded network and event panels show measured round-trip times and the latest event, respectively.
- Moved attendee font-size controls from a separate slider row into compact `A-`/`A+` header buttons (placing the status badge on row 1 on narrow phones) and made the top caption tip banner dismissible via a cookie that works in both local-only HTTP and public HTTPS modes.

### Fixed
- Replaced fixed per-chunk throttle sleeps in `AudioCapture` with deadline-based `RealtimePacer` so buffered fast reads drain cleanly and Windows timer overshoot no longer accumulates into periodic MP3 silence gaps.
- Bundled PyAudio's paired PortAudio DLL and rejected incomplete build environments, fixing missing audio inputs on computers without the developer's Conda runtime.
- Used a dedicated frozen device-probe command for input refresh instead of launching the application with Python's `-c` argument. Preserved the original PyAudio initialization error in operations logs.
- Stopped already scheduled monitoring audio immediately when the operator turns listening off.

### Added
- Recorded dependency versions, bundled file/native hashes, build logs and offline frozen audio-device verification for every build attempt. Packaging now stops when the native audio check fails.
- Logged browser playback backlog, peak backlog, audio state, tab visibility and main-thread timing delays while listening. Kept queued playback intact rather than automatically skipping delayed audio.

## [3.4.7] - 2026-11-23

### Fixed
- Increased the operator's original-speech preview from 12px to 13px and darkened its text while retaining the compact spacing and panel size.

### Changed
- Updated the Korean and English setup guides and PDFs for v3.4.7, including attendee scroll hold, the translucent Latest button, and original-text viewing.

## [3.4.6] - 2026-11-23

### Fixed
- Joined unfinished caption fragments in attendee paragraphs and the readable Markdown transcript, so brief hesitations do not create separate paragraphs. Canonical JSONL records and timestamps remain unchanged.
- Preserved the attendee's reading position when scrolling up, including incoming captions, history trimming and font-size changes. Added a keyboard-accessible **Latest** button to resume following live captions.
- Used a compact floating Latest button with a translucent background and opaque text, without a separate row taking up caption space.

### Added
- Logged cumulative capture timing, sample-count drift, throttle time, native signal steps and routing queue drops once a minute and when capture closes. Measurements use the existing operations log and do not change audio processing or require a diagnostic mode.

## [3.4.5] - 2026-11-15

### Added
- Added localhost-only folder-open buttons (`Transcripts` and `Recordings`) to the operator console with bilingual (Korean/English) hover tooltips and a guarded `POST /api/open-folder` endpoint.
- Added an attendee page notice clarifying that live translation focuses on spoken sermons and prayers rather than sung lyrics.
- Added Korean/English language toggle, `A-`/`A+` font-size adjustment (with a larger default font), and a one-click **Generate QR Code** button in `SKC_setup.exe` that exports branded QR PNGs (`qr_live_<short>_local.png`, optional `_public.png`, `qr_local.png`, and `qr_local_print.html`) for PowerPoint slides and printing.

### Changed
- Shared the branded QR generator (`app/qr_utils.py`, rounded navy modules, gold finder eyes, church logo, and Wi-Fi/Public badge) between the web server and `SKC_setup.exe`.
- Updated `CaptionBroadcaster` sentence-boundary commit thresholds (`MIN_SENTENCE_COMMIT_CHARS = 85`, `MAX_LINE_CHARS = 220`, `_BOUNDARY_LOOKBACK = 80`) to avoid short choppy fragments while keeping complete sentences readable without scrolling.
- Improved Korean UI font rendering in the operator console (`Malgun Gothic`, `Apple SD Gothic Neo`, `Noto Sans KR`) and increased preview panel height to 312px.
- Added `수탁빌` variants to `config/name_corrections.yaml` for automatic Starkville church name correction.
- Updated `how_to_use.html` to embed the Setup Wizard screenshot directly, fold Troubleshooting & FAQ by default, and simplify the Transcripts & Recordings guide.

### Fixed
- Removed the empty layout gap below the translation model selector by collapsing `.output-hidden-indicator` when inactive.
- Fixed network RTT telemetry reliability by removing the 0.5s `ws.receive_json()` cancellation loop in `/ws/telemetry`, aligning `RTT_SAMPLE_MAX_AGE_S` (120s) and `route_override` routing in `CaptionBroadcaster`, guarding `sessionStorage` in restricted attendee webviews, and preventing `nullms` in the Dual QR modal.

## [3.4.4] - 2026-11-09

### Added
- Exported `qr_local.png` and a self-contained `qr_local_print.html` poster after setup saves the local address. Setup reports export failures separately from saved settings.
- Included Korean and English installation and usage PDFs in complete distribution ZIPs. Updated their Markdown sources and bilingual HTML help with QR saving and printing steps.

### Changed
- Displayed the release version on the HTML guide and linked the PDF to GitHub. Removed loose root README and CHANGELOG files from distribution ZIPs, while retaining repository documents and license notices. Startup no longer extracts a loose changelog.
- Standardized distributed startup instructions on `SKC_translation.exe` and excluded the developer batch launcher from ZIPs. Used Jackson Korean Church (JKC) for the beginner guide's setup examples.
- Kept the distributed guides independent of microphone brands and church-specific receiver settings.

### Fixed
- Opened Public HTTPS immediately while checking Windows service status in the background, with duplicate checks suppressed and readiness refreshed on completion.
- Kept expanded setup controls reachable by scrolling with fixed save controls. Replaced the clipped password hint with wrapping text explaining optional local-console authentication.
- Used plain text triangles for the Public HTTPS fold indicator instead of the play-button glyph.

## [3.4.3] - 2026-11-09

### Changed
- Collapsed Public HTTPS into an Advanced section by default. Its controls remain available on expansion without clearing existing settings.
- Hid the public-tunnel badge when no public hostname and tunnel credentials are configured. Readiness labels now distinguish saved settings, verified Gemini access, and a running tunnel.
- Made new installations local-only by default, with a blank public URL. Existing configurations retain their public-access settings.
- Kept `config/name_corrections.yaml`, which is used for local corrections in committed captions and transcripts.

## [3.4.2] - 2026-11-09

### Fixed
- Included `SKC_setup.exe` in the complete replacement package. ZIP creation now fails if either required executable is missing.
- Suppressed repeated DEBUG messages for unreadable optional Cloudflare token files during status checks. Other credential lookup and actual tunnel errors remain logged.
- Stopped repeated task timings from filling `startup.log` after startup completes. Measurements during startup and the first measurement of optional tasks remain available.

### Changed
- Excluded `cloudflared.exe` from distribution ZIPs, including stale copies in the distribution folder. The setup wizard downloads it when needed for public HTTPS.

## [3.4.1] - 2026-11-09

### Fixed
- Preserved Gemini context per output language across automatic reconnects and Pause/Resume. Stop/Start begins with fresh context. Resumption handles remain in memory only.
- Added one fresh connection attempt on the same model when a handle is missing or rejected. Existing quota retry limits remain unchanged; logs and session summaries report resumed and fresh reconnect counts.
- Validated eight resumptions and speech transcription in a full-service replay. The long opening praise section did not drift to another language, but Japanese misrecognition and incorrect English remained during the doxology. Results and limitations are recorded in `/docs/b1_full_service_validation.md`.

## [3.4.0] - 2026-11-08

### Removed
- Removed music/speech classification, classification badges and session tracks, and YouTube chapter views, exports, and APIs.
- Removed Live Translate language and vocabulary hints, weekly glossary suggestions, review and annotation controls, and source-language selection and automatic-detection controls.
- Removed automatic model discovery, selection, fallback, and language-drift resets. The application uses the configured model and reports an error if it is unavailable.

### Changed
- Arranged the operator page in two columns, with access QR codes and the event log below Translation Languages on the right. Narrow screens use one column.
- Fixed the model through `gemini.model` while retaining output-language selection. Source language is detected automatically.
- Changed recording to 128 kbps MP3 at the native capture format. New recordings prune only generated files older than 21 days. Recording continues during translation pauses, and cleanup failures do not stop new recordings.
- Allowed captions, audio, and transcripts for other source languages, including Chinese, and speech without language metadata. Removed hiding and muting outside Korean/English; legacy `expected_source_languages` settings are ignored. This does not correct model recognition errors.
- Applied fixed name replacements from `config/name_corrections.yaml` and collapsed five or more consecutive repetitions of a word or short phrase in committed captions and transcripts. Google input and synthesized audio remain unchanged.

### Added
- Added per-channel dBFS and stereo-correlation diagnostics, and delayed browser launch until the server is listening. Normal launches automatically append phase timings and a summary to the bounded, rotating `logs/startup.log`.
- Preserved the supplied transcript scorer, two reference transcripts, and fact list in `tools/eval/`, reproducing baseline CER values of 18.0% and 19.1%. Evaluation tools and data are excluded from the EXE.
- Documented further UI cleanup as an approval-only audit. Preserved the original glossary and criteria for restoring vocabulary and language hints in `/docs/archive/`.

### Fixed
- Stopped the build launcher from selecting a shared environment without the encoder. Builds require the project environment and actual MP3 byte generation. OpenSSL and decimal DLLs are collected from the matching Conda-based Python installation. Verified mono/stereo recording, forced-stop decoding, and normal startup in the rebuilt translation EXE.
- Reserved one line for output-status notices to prevent sections below from jumping. After source-language gating was removed, missing metadata and foreign-language detection alone no longer show the notice.
- Added bilingual explanations of possible spend-cap, quota, and rate-limit failures. Automatic restarts stop after bounded backoff retries; input recording continues.
- Loaded the MP3 encoder in the recording worker and preserved original load errors separately from storage errors in logs, status, and bilingual warnings. Logged the first successful MP3 write once per recording. Recording failures do not stop translation.

## [3.3.1] - 2026-11-08

### Added
- Recorded the captured 16 kHz mono audio throughout translation pauses in `logs/recordings/current_week/`. Same-week restarts retain separate WAV segments; a successful new week's recording removes older generated backups. Recording failures do not stop translation.
- Exported pause-aware session elapsed time, transcript offsets, and recording metadata for manual audio/video alignment. Transcript offsets describe translation arrival, so they require latency adjustment.

### Fixed
- Restored the expandable network details panel in both local-only and public modes, with keyboard controls and bilingual labels.
- Kept new audio recording running when weekly cleanup cannot delete a locked older backup; reported the retention failure separately.
- Made the language-drift threshold reachable for unexpected input languages. The previous two-turn window could never accumulate the required three source-language detections.
- Allowed sustained uncertain audio to replace stale music/speech labels, and made confidence reflect the displayed label's consensus.
- Replaced unsupported announcement/sermon inference with estimated acoustic chapter candidates and a visible review warning. Chapter preview and clipboard now follow the selected UI language.

### Changed
- Set the Google GenAI SDK minimum to the locally verified `2.33.0`; language-hint compatibility depends on SDK version. Hint efficacy for Live Translate remains unverified.

## [3.3.0] - 2026-11-03

### Added
- **Adaptive Sermon Vocabulary Biasing (`/app/glossary.py`, `/app/gemini_session.py`, `/config/glossary.yaml`)**:
  - Injected domain-specific church terminology and biblical proper nouns into Gemini Live session configuration for enhanced transcription accuracy.
  - Implemented automated post-sermon term harvesting (`harvest_sermon_terms`) extracting high-frequency theological terms, biblical names, and transliterated nouns from sermon transcripts.
  - Retained session transcripts in memory after translation stop to enable review before application shutdown.
- **Post-Sermon 2-Minute Review Modal (`/app/templates/operator/_glossary_modal.html`, `/app/server.py`, `/app/static/js/operator.js`)**:
  - Added dedicated review modal and REST endpoints (`GET /api/glossary`, `POST /api/glossary/review`) for operator inspection of harvested sermon terms.
  - Positioned full-width review button above the application exit panel with bilingual guidance tooltips advising completion before shutdown.
  - Maintained manual trigger control without intrusive automatic popups on session end.
- **Operator Control and Model Testing Tooltips (`/app/templates/operator.html`, `/app/templates/operator/_status_telemetry.html`)**:
  - Added bilingual hover tooltips to service status pills (`대기 중`), primary action buttons (`▶ 번역 시작`), and stop buttons (`■ 서비스 종료`).
  - Added bilingual test button tooltip explaining live Gemini model latency probe capabilities.

### Changed
- **Comment-Preserving Configuration Engine (`/app/config.py`, `/config.yaml`, `/config/config.template.yaml`)**:
  - Replaced destructive `yaml.dump` writes with an in-place regex replacement engine that preserves all configuration comments, section structure, and formatting.
  - Added exponential backoff retry loop on Windows atomic file replacement to resolve transient file-locking contention.
- **Adaptive Local Network Separation (`/config.yaml`, `/app/config.py`, `/app/server.py`, `/app/static/js/operator.js`)**:
  - Split network configuration into explicit `intranet` and `internet` blocks.
  - Automatically adapts attendee access panel to single-column Local Wi-Fi mode when Cloudflare tunnel is not configured.
  - Removed duplicate icon symbols from QR poster print links.
- **Operator Console Responsive Layout (`/app/templates/operator.html`, `/app/static/css/operator.css`, `/app/templates/operator/_language_targets.html`)**:
  - Implemented responsive 3-lane desktop layout distributing device controls, language targets, QR codes, chapters, and event logs.
  - Refined auto-detect mode button styling to clearly distinguish inactive availability from selected states, with Korean guidance text.

### Fixed
- **Operator Authentication Environment Parsing (`/app/operator_auth.py`, `/app/cloudflared_service.py`)**:
  - Added defensive parsing to handle unescaped or concatenated `.env` lines where password strings merge into tunnel tokens.

## [3.2.3] - 2026-10-26

### Added
- **Automated YouTube Chapter Extraction (`app/chapters.py`, `tests/test_chapters.py`)**:
  - Automatically identifies liturgy milestones (광고, 찬양, 설교시작, 결단찬양) from real-time audio classifier transitions.
  - Generates official YouTube player chapters format starting at 0:00 (for video description chapter markers and scrub bar).
  - Generates inline liturgy description timestamps for weekly bulletins and website announcements.
  - Automatically exports `youtube_chapters.txt` and `youtube_chapters.json` upon service completion.
  - Exposes REST API endpoint `GET /api/session/latest/chapters` returning live, cached, or archived session chapter metadata.
  - Added interactive YouTube Chapters preview card and one-click clipboard copy button to the Operator Dashboard (`app/templates/operator.html`, `app/static/js/operator.js`).

### Changed
- **Header Guide Link & Panel Vertical Balance (`app/templates/operator.html`, `app/templates/operator/_header_status.html`, `app/static/css/operator.css`)**:
  - Moved the volunteer guide link from a standalone card in the right column into the sticky header bar beside the language toggle (`en` / `한`), styled with an inline book vector SVG icon.
  - Removed the redundant guide card from the right column, allowing the new YouTube Chapters card to occupy the top right position without pushing the Attendee Access QR code or Event Log downward.
  - Rebalanced the vertical heights of the left panel (service control, telemetry, live preview) and right panel (chapters, languages, QR, events).
- **Multi-Target Cost Scaling Tooltips (`app/templates/operator/_session_metrics.html`, `app/templates/operator/_language_targets.html`)**:
  - Added bilingual tooltips to "추정 비용" (Est. Cost) and "통역 언어 (출력)" explaining that each target language executes an independent concurrent AI streaming session, scaling total API cost proportionally by the number of active output targets.
- **Audio Input Level Meter Deduplication (`app/templates/operator/_service_control.html`, `app/static/js/operator.js`)**:

  - Removed the duplicate input level meter (`#level-bar` and `#level-label`) positioned beneath the audio device selector.
  - Preserved the primary, responsive live audio input level meter located in the System Status monitor row (`_status_telemetry.html`).
  - Updated device selector tooltip text to direct operators to the status monitor level meter.

### Fixed
- **PyInstaller Binary Discovery in Spec File (`SKC_translation.spec`)**:
  - Replaced hard-coded `skc_build` conda path for `_portaudio` C-extension with dynamic environment discovery across `sys.prefix`.
- **Audio Classifier Worship Praise Music Detection (`app/audio_classifier.py`)**:
  - Calibrated acoustic classification features using real 82.7-minute church worship recording (`_새로운 생명_ - 김광일 목사, 10_18_2026.mp4`).
  - Added spectral flatness (`> 0.24`), high-frequency energy ratio above 2.5 kHz (`> 0.006`), and dynamic envelope variance (`>= 0.40`) to recognize church praise songs, acoustic piano, and hymns where beat autocorrelation over 1-second windows remains below 0.35.
  - Added stationary ambient noise suppression (`env_var < 0.10` and `beat < 0.35`) returning `uncertain` for constant noise.
  - Replaced strict uninterrupted streak hysteresis with rolling window consensus (60% agreement over 17 seconds), preventing brief singer pauses or breaths from resetting the classifier to `— 판별 중`.
  - Maintained full compatibility with synthetic test fixtures in `tests/test_audio_classifier.py`.
- **Operator Tooltip Styling & Language Parity (`app/static/css/operator.css`, `app/templates/operator.html`, `app/templates/operator/_status_telemetry.html`)**:
  - Removed `overflow: hidden` from `.preview-header-row h2` and `.telemetry-panel` so tooltips for "실시간 자막 미리보기" and "📊 네트워크 & 지연 세부 분석" display without edge clipping.
  - Added dotted underline indicator and `cursor: help` to preview header and telemetry panel labels.
  - Enforced `display: block !important` on `.tooltiptext` elements under both `html[lang="ko"]` and `html[lang="en"]` to preserve consistent tooltip popup dimensions.
- **Test Suite Offline Collection Resiliency (`app/audio.py`, `app/gemini_session.py`, `app/model_resolver.py`, `tests/test_gemini_multilingual.py`)**:
  - Made `pyaudio` and `google.genai` imports defensive with graceful fallbacks during test discovery in environments without audio hardware or live SDKs.

## [3.2.2] - 2026-09-21

### Changed
- **Operator Header Language Switcher & Layout**:
  - Reverted the operator interface language switcher to the clean 2-pill toggle `en` / `한`.
  - Removed the `🔒 잠금` button from the operator header to eliminate horizontal layout congestion and overlap.
  - Shortened status monitor labels: "통역 모델", "언어 오류 복구", "통역", "HTTPS" for compact space conservation.
  - Added responsive left panel width scaling (`@media (max-width: 1024px)`) reducing main column width by 1 inch (~96px to 556px max-width) for windowed and split-screen setups.
  - Deduplicated status icons and emojis on the audio listen button and service status pill.

### Fixed
- **Telemetry Invariants & Mobile Background Margins (`app/broadcast.py`)**:
  - Defined explicit timing constants `MOBILE_BACKGROUND_THROTTLE_INTERVAL_S = 60.0` and `CLIENT_INACTIVE_TTL_S = 120.0` (2:1 margin) to prevent mobile browser background timer throttling from dropping active listeners.
  - Enforced additive identity invariant `local + public + unknown == total` with bounded eventual consistency.
  - Added operational warning log when classified telemetry exceeds active SSE streams (`total_classified > total_sse`).
- **Cumulative Reconnection Tracking (`app/gemini_session.py`)**:
  - Added recursive exception unwrapping (`_is_goaway_exception`, `_matches_exception_text`) to detect GoAway and clean 1000 WebSocket closures within Python 3.11 `asyncio.TaskGroup` `ExceptionGroup` hierarchies.
  - Preserved cumulative `reconnect_count` across clean pause/resume cycles.
- **Frontend Localization Parity & Offline Dynamic Sync (`app/static/js/operator.js`, `app/server.py`)**:
  - Added bilingual spans for audio input level meter (`입력 레벨 — 신호 없음` / `Input Level — No Signal`).
  - Added focus guard and unchanged state check to model dropdown re-render (`renderModelDropdown()`), directly callable from `setOperatorUiLanguage()`.
  - Added `Cache-Control: no-cache, no-store, must-revalidate` to `/admin` and build-id cache-busting to `operator.css`.
- **Documentation & User Guide Updates (`how_to_use.html`, `README.md`)**:
  - Updated user guide (`how_to_use.html`) status badge table to match the 3 header badges (`오디오`, `통역`, `HTTPS`) and noted the `en` / `한` language switcher.
  - Corrected `zeroconf` dependency in conda installation commands and closed open markdown code fences in `README.md`.

### Added
- **Automated Distribution Packaging & Changelog Sync (`build_parallel.py`, `build_exe.bat`)**:
  - Automatically copies `CHANGELOG.md` and `how_to_use.html` to `.agent/dist/` upon build completion.
  - Automatically generates a clean, standalone distribution archive `SKC_translate_v{version}.zip` in `.agent/dist/` (strictly excluding `.env`, active secrets, runtime logs, and internal cache; providing only `.env.example`).
  - Added CLI options `--no-zip` and `--package-only` for fast asset packaging without full binary rebuild.
- **Automated Bilingual Parity & Harness Test Suites (`tests/`)**:
  - `tests/test_bilingual_parity.py`: Zero-dependency HTML parser scanning all templates to verify every Hangul character is enclosed within a `data-lang="ko"` element with a `data-lang="en"` sibling.
  - `tests/test_attendee_harness.py`: Automated invariant and throttle verification suite.

## [3.2.1] - 2026-09-20

### Fixed
- **Telemetry Listener Count & Initial Blind Spot (`app/templates/attendee.html`, `app/broadcast.py`, `app/server.py`)**:
  - Eliminated initial 10s blind spot: attendee telemetry WebSocket now sends immediate `latency_ping` on connection open before entering 10s periodic cadence.
  - Sub-millisecond local RTT support: accepted `rtt_ms >= 0` in `record_rtt`, preventing localhost or LAN pings that round to 0 ms from being discarded.
  - Improved local vs. public route classification: single-label LAN hostnames (`http://skc:8080`), local domains (`.lan`, `.home`), and `skc.live` are correctly categorized under Local Wi-Fi.
  - Mobile background timer throttle resilience: extended client inactivity timeout to prevent throttled mobile browser tabs from oscillating listener counts.
- **Operator Console System Status English Localization (`app/templates/operator/*.html`, `app/static/js/operator.js`)**:
  - Full bilingual English/Korean parity across the 6-card session metrics dashboard (`_session_metrics.html`): "총 접속자" / "Total Listeners", "재연결" / "Reconnects", "자막 수" / "Captions", "체감 지연" / "Est. Latency", "운영 시간" / "Runtime", and "추정 비용" / "Est. Cost" with accompanying English tooltips.
  - Fixed audio input tooltip markup (`class="tooltiptext"`) in `_status_telemetry.html` preventing tooltip text leak.
  - Added bilingual spans for language drift recovery status and model selector initial render.
  - Immediate dynamic UI re-rendering upon operator language switch.
- **Documentation Link Consistency (`README.md`)**:
  - Fixed broken links pointing to non-existent `BUILD_EXE.ko.md` and `BUILD_EXE.en.md` to reference canonical `docs/BUILD_EXE.md`.

## [3.2.0] - 2026-09-15

### Added
- **Embedded On-Demand Cloudflare Tunnel & Portable Non-Admin Operation**:
  - `cloudflared.exe` runs as a managed child subprocess without requiring Windows Service installation or Administrator UAC elevation.
  - Native `.env` configuration reading `CLOUDFLARE_TUNNEL_TOKEN` directly via `get_tunnel_token()`.
  - Windows Job Object (`JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE`) ensuring child tunnel processes are cleanly terminated on server exit without orphaned background tasks.
- **Observer-Only Audio Classifier (`app/audio_classifier.py`)**:
  - Passive heuristic audio classifier identifying `speech` / `music` / `uncertain` states in real time.
  - Read-only visual badge on the operator console without gating or interrupting active live translation.
- **Dual QR Code Access & Printable Flyer Modal**:
  - High-resolution modal with printable flyer layout (`@media print`) presenting both Public HTTPS and Local Wi-Fi QR codes side by side.
  - Segmented 1-click toggle on operator console for switching attendee access cards dynamically.
- **Multi-Source Spoken Language Auto-Detection**:
  - Interactive `✦ 자동 감지 모드` toggle with support for dynamic language switching and language drift recovery across all source languages.
- **Operator Password Field in Setup GUI (`setup_gui.py`, `app/config.py`)**:
  - Added dedicated masked `Operator Pass:` slot in Card 1 with Show/Hide toggle button.
  - Pre-populates existing `SKC_OPERATOR_PASSWORD` and saves atomically to `.env` via `update_operator_password()`.
  - Enables church administrators to configure or disable operator console protection without opening `.env` in text editors.
- **Parallel Multi-Process PyInstaller Builder (`build_parallel.py -j 4`)**:
  - 4-worker concurrent compilation of `SKC_translation.exe` and `SKC_setup.exe` cutting build times by ~40%.
  - Excluded test suites (`pytest`, `google.genai.tests`) to eliminate packaging warnings and reduce binary footprint.

### Changed
- **Decluttered Operator Console**: Cleaned redundant English glosses from Korean UI mode and streamlined 3-pill header status badges.
- **Local Share URL Normalization**: Standardized local URLs to root (`http://skc.local:8080`) matching church flyers and auto-redirecting to `/live`.

### Fixed
- **Headless Test Robustness**: `SetupApp` Tkinter tests in `tests/test_setup_config.py` made resilient against headless subshell `TclError` exceptions.

## [3.1.3] - 2026-09-06

### Added
- **Observer-Only Speech/Music Heuristic Classifier (`app/audio_classifier.py`)**:
  - Passive NumPy-only classifier labels the live audio stream `speech` / `music` / `uncertain` for operator awareness — never gates, pauses, or alters translation.
  - Isolated from `_audio_pipe`: a bounded `put_nowait`-only tee queue and dedicated `_classifier_pipe` task in `TranslationManager`; a classifier failure is caught and logged, never propagated into audio handling or billing.
  - Rule stack anchored on `beat_strength` (60–140 BPM autocorrelation of a short onset envelope, one FFT per window shared across all spectral features), corroborated by `spectral_flatness` / `rolloff` / `env_var`; ~15–20s sustained raw-label agreement (tracked in audio time) required before the published label flips.
  - Exposed read-only via `/api/status` (`audio_class`) and as a compact `audio_class_transitions` track in `session.json`; operator console shows a small read-only badge next to the audio input level meter.
- **QR Network-Type Badge (`app/server.py`)**: `_build_qr()` now draws a navy circular badge with a white glyph at the bottom-right of the center logo — a globe for Public HTTPS QR codes, ascending signal bars for Local Wi-Fi ones — so the two are visually distinguishable at a glance. Drawn entirely with PIL primitives (no new font/asset dependency) and kept fully inside the existing quiet-zone buffer so it never touches real QR modules.

### Fixed
- **Language Drift Auto-Recovery Restricted to Korean Sources**: `GeminiSession._evaluate_turn_drift` gated automatic clean-session recovery to `expected_source_language` containing `ko`/`any`, even though `evaluate_drift_score()` already scores drift from the output language vs. `target_language_code` regardless of source. Removed the gate — auto recovery (when enabled) now works for any source-language configuration.

### Changed
- **Decluttered Korean Operator Console (`app/templates/operator/*.html`, `app/static/js/operator.js`)**: Removed redundant English glosses from Korean-language labels/status text/button text (e.g. `입력 장치 설정 (Input Device)` → `입력 장치 설정`, `● 번역 중 (RUNNING)` → `● 번역 중`) — English-language UI (`data-lang="en"` / `isEn` branches) is unaffected. Also fixed one untagged bilingual span (`발화 언어 (Spoken Language)`) that was always shown regardless of the selected UI language.
- **More Prominent Auto-detect Button (`app/static/css/operator.css`, `app/templates/operator/_language_targets.html`)**: The `✦ 자동 감지 모드` (Auto-detect) toggle looked like flat text rather than a clickable control. Gave it a tinted background, thicker border, shadow, hover-lift, and a subtle pulsing sparkle icon (stops pulsing once toggled on) to signal interactivity.
- **Shortened Local Wi-Fi Share URL (`app/server.py`)**: `_get_live_urls()` now returns the local/fallback URL without the `/live` path suffix (e.g. `http://skc.local:8080` instead of `http://skc.local:8080/live`) — root `/` already redirects to `/live`, so this is functionally identical but matches the shorter church-internal-network standard everywhere it's shown: the attendee access card, the printable Dual QR modal, and `how_to_use.html`.
- **`how_to_use.html` Cloudflare Troubleshooting Rewrite**: Removed references to `check_skc_live.bat` / `install_cloudflare_tunnel.bat` / `fix_cloudflared_service.bat`, which were archived to `.agent/scratch/` when the embedded on-demand tunnel shipped and no longer exist in the distributed program folder. Replaced with the current workflow: watch the `[공용 HTTPS]` status badge on the operator console, `SKC_setup.exe`'s `[Tunnel Token]` field for a missing/expired token, and its `[⬇️ Download cloudflared.exe]` button for fresh installs. Also fixed the system-access URL table, which was still missing `:8080`.

## [3.1.2] - 2026-09-05

### Added
- **Embedded On-Demand Cloudflare Tunnel (`app/cloudflared_service.py`, `app/config.py`)**:
  - Non-admin laptop execution: when the system Windows service is not running, the application starts `cloudflared.exe tunnel run --token <TOKEN>` as an embedded, windowless child process (`CREATE_NO_WINDOW`).
  - Native `.env` configuration: `CLOUDFLARE_TUNNEL_TOKEN` is loaded directly from `.env` (via `get_tunnel_token()`), eliminating the requirement for a separate `token.txt` file.
  - Output redirection to `logs/cloudflared.log` to prevent Windows 4KB pipe buffer deadlocks.
  - Graceful termination on server shutdown and registration with Python `atexit` to ensure child processes never linger.
  - Public Host Guard allowance for dynamic `live-origin.*` host headers.
- **Setup GUI Direct `.env` Tunnel Token Provisioning (`setup_gui.py`, `app/config.py`)**:
  - Generalized `update_env_var()` and added `update_tunnel_token()` in `app/config.py` for atomic `.env` modifications.
  - Setup GUI saves tunnel token directly into `.env` and clarifies that the application operates portably without requiring Administrator UAC elevation.
- **Packaging & Build Resilience (`build_parallel.py`, `build_exe.bat`)**:
  - `_safe_copy()` helper prevents `[Errno 13] Permission denied` crashes when destination files are running or unchanged.
  - Automated packaging of `cloudflared.exe`, `.env`, and `.env.example` into `.agent/dist/`.
  - Pre-build `taskkill` in `build_exe.bat` ensuring destination binaries are unlocked before compilation.
  - Replaced Unicode emojis with ASCII progress indicators to prevent Windows console `charmap` encoding errors.

### Changed
- **Repository Decluttering**:
  - Archived legacy batch scripts (`install_cloudflare_tunnel.bat`, `fix_cloudflared_service.bat`, `check_skc_live.bat`) and `token.txt` into `.agent/scratch/`.
  - Simplified `find_tunnel_token_file()` in `app/cloudflared_service.py` to a single directory search comprehension.

## [3.1.1] - 2026-09-05

### Added
- **Operator Console Dual QR Code Access (`app/templates/operator/_attendee_access.html`, `app/templates/operator/_dual_qr_modal.html`, `app/static/js/operator.js`, `app/server.py`)**:
  - Added Local Wi-Fi QR code (`/api/qr.png?type=local`) alongside the Public HTTPS QR code on the operator console.
  - Interactive segmented pill switcher (`[ 🌐 공용 인터넷 | 🏛️ 현장 Wi-Fi ]`) enabling instant 1-click toggling between Public HTTPS and Local Wi-Fi modes.
  - Dynamic Attendee Access card updating the active QR code, status badge, direct URL link, and copy/open buttons according to the selected network mode.
  - Scannable secondary QR thumbnail with 1-click quick-switch action in the alternate network info box.
  - High-resolution Dual QR Code Modal (`_dual_qr_modal.html`) displaying both Public HTTPS and Local Wi-Fi QR codes side-by-side with church branding, attendee guidance notes, and print poster stylesheet (`@media print`).
  - Extended `/api/qr.png` endpoint to support `type="fallback"` and `type="ip"` query parameters for raw IP fallback access.
- **Universal Cloudflare Tunnel Installer & Auto-Downloader (`install_cloudflare_tunnel.bat`, `fix_cloudflared_service.bat`, `setup_gui.py`)**:
  - Direct binary download routine in `setup_gui.py` (`SKC_setup.exe`) to pull the official `cloudflared.exe` (~54MB) directly into the software directory.
  - Added `Tunnel Binary:` status indicator and `[⬇️ Download cloudflared.exe]` button in Card 3 of Setup GUI.
  - Automatic prompt to download `cloudflared.exe` when attempting to install/start service if binary is missing.
  - Seamless UAC elevation integration launching `fix_cloudflared_service.bat` with user's Tunnel Token when non-admin permissions block service registration.
  - Created `install_cloudflare_tunnel.bat` with auto-elevation, binary download, token provisioning via argument / file / prompt, service registration (`sc create`/`sc config`), and dynamic endpoint testing.
  - Enhanced `fix_cloudflared_service.bat` to support token argument passing (`fix_cloudflared_service.bat [TOKEN]`), auto-download missing binary, and repair Windows Service `binPath` portably.
  - Documented Cloudflare Zero Trust dashboard token retrieval steps and URLs in `how_to_use.html` and `docs/TECHNICAL.md`.

## [3.1.0] - 2026-09-02

### Added
- **Multilingual Multi-Target Live Translation (`app/translation_manager.py`, `app/languages.py`, `app/server.py`)**:
  - `TranslationManager` fan-out pipeline managing concurrent per-target `GeminiSession`s from a single shared microphone capture.
  - Standard catalog of 70+ supported languages (`app/languages.py`) with native naming and code validation.
  - Multi-target routing for attendee SSE caption streams (`/stream?lang=<target>`) and binary audio streams (`/audio-stream?lang=<target>`).
  - Active targets dynamic synchronization endpoint `GET /api/languages`.
  - Canonical 4-file post-service session export (`session.json`, `transcript.jsonl`, `transcript.md`, `summary.txt`) capturing multi-target turns and per-target billing metrics.
- **Server-Rendered Operator Authentication (`app/templates/operator/_auth_modal.html`, `app/operator_auth.py`, `app/server.py`)**:
  - Auth modal rendered directly into server HTML when unauthenticated, eliminating client-side JavaScript execution timing lag.
- **Directional Session Failure Isolation (`app/translation_manager.py`, `tests/test_translation_manager.py`)**:
  - Primary target session failure isolated so secondary translations and shared microphone continue uninterrupted.
  - Secondary target failure isolated so primary session and operator live preview continue uninterrupted.
- **Voluntary Streaming Shutdown Lifecycle (`app/server.py`, `main.py`)**:
  - Global `shutdown_event` and `signal_shutdown()` triggering early voluntary termination across active SSE, audio, and telemetry streams.
  - `SKCUvicornServer` subclass in `main.py` overriding `handle_exit` to initiate stream drainage on first OS signal.
  - Process-level `KeyboardInterrupt` handling in `main.py` eliminating ASGI `CancelledError` tracebacks.
- **Pinned Offline JavaScript Static Analysis (`eslint.config.mjs`, `package.json`)**:
  - Pinned local `eslint` (v10.9.1) enforcing `no-undef: error` across browser JavaScript files.
  - Automated offline test assertions using `npx --no-install eslint` inside `tests/test_operator_ui.py` and `tests/test_attendee_multilingual.py`.

### Changed
- **Attendee UI & Audio Controls Layout (`app/templates/attendee.html`)**:
  - Moved audio toggle into persistent header bar directly adjacent to the language selector and status pill.
  - Simplified control bar below header to contain font size slider only.
  - Language selector permanently visible: disabled when active targets $\le 1$, interactive dropdown when active targets $\ge 2$.
  - Enforced explicit CSS flex and z-index boundaries preventing select element from overlapping the audio button on 3+ target choices.
  - Synchronous `AudioContext.resume()` execution directly inside user click gesture stack for earphone modal confirmation.
  - Runtime reconciliation polling `/api/languages` with notification banner and fallback switching if operator removes attendee's active language.
- **Model Resolver Idempotence (`app/model_resolver.py`)**:
  - Guarded `unlock_session()` to ignore redundant unlock invocations during multi-target session teardown.
- **PyInstaller Packaging (`requirements.txt`, `SKC_translation.spec`, `build_exe.bat`)**:
  - Added `jinja2>=3.1.2` dependency to `requirements.txt` and PyInstaller build specifications.
  - Validated standalone execution of `SKC_translation.exe` without missing module errors.

## [3.0.0] - 2026-08-31

### Added
- **Named Cloudflare Tunnel Support (`app/tunnel.py`, `app/cloudflared_service.py`, `check_skc_live.bat`)**:
  - Non-destructive background health monitoring and readiness check for named Cloudflare tunnel `live.starkvillekoreanchurch.org`.
  - Sunday pre-flight script `check_skc_live.bat` verifying local port binding, Windows `cloudflared` service state, and public HTTPS endpoint reachability.
  - Safe reconnect endpoint `POST /api/reconnect-public`.
  - Windows elevation handling and status detection in setup wizard.
- **Public Host Guard Boundary (`app/server.py`, `PublicHostGuardMiddleware`)**:
  - Default-deny boundary for all requests arriving via the public Cloudflare tunnel hostname.
  - Strictly limits public access to attendee-facing routes (`/`, `/live`, `/stream`, `/audio-stream`, `/ws/telemetry`, `/logo*`, `/static/*`).
  - Rewrites public root `/` requests to `/live` so external attendees automatically receive the attendee client interface.
  - Blocks all administrative endpoints, mutating APIs, and operator pages with `404 Not Found` when accessed over the public domain.
- **Operator Authentication Boundary (`app/operator_auth.py`, `app/server.py`)**:
  - Cryptographic session token verification (HMAC-SHA256) with `HttpOnly` and `SameSite=Strict` cookie enforcement.
  - Environment-driven activation (`SKC_OPERATOR_PASSWORD` set = enabled; unset = disabled with startup/operator warning banner).
  - Auth endpoints `GET /api/auth/status`, `POST /api/auth/login`, and `POST /api/auth/logout`.
  - Operator password modal in `app/templates/operator.html`.
- **Network Telemetry & Real-Time RTT Monitoring (`app/broadcast.py`, `app/templates/attendee.html`, `app/templates/operator.html`)**:
  - Attendee client ping-pong telemetry over `/ws/telemetry` tracking real-time Round Trip Time (RTT).
  - Categorization and aggregation of local Wi-Fi vs. public cloud listeners and latency percentiles.
  - Live public HTTPS status badge and RTT diagnostics displayed in operator console header and QR access card.
- **Operator Console UI Consolidation & Latency Telemetry Accordion (`app/templates/operator.html`)**:
  - Folded detailed Gemini processing and network RTT telemetry into a collapsible accordion (`📊 네트워크 & 지연 세부 분석 (Telemetry Details) ▼`, collapsed by default).
  - Reorganized session metrics into a compact 3x2 grid featuring overall public latency (`공용 체감 지연 (Est. Delay)`) right before runtime.
  - Reduced status monitor card vertical footprint to ensure the live caption preview remains prominently visible on standard desktop screens.
- **Two-Column Desktop Setup GUI (`setup_gui.py`, `SKC_setup.exe`)**:
  - Redesigned setup wizard into an efficient 2-column layout (1060×670 px): Left Card: Church & Local Network; Right Card: Google Gemini API (with masked key row and compact validation); Bottom Card: Public HTTPS / Cloudflare Named Tunnel.
  - Added fixed bottom footer with dynamic readiness status pills (`🟢 Local Network`, `🟢 Gemini API`, `🟢 Public HTTPS`) and primary action buttons.
- **Parallel Multi-Process PyInstaller Builder (`build_parallel.py`, `build_exe.bat`)**:
  - Added multi-process parallel build runner with `-j/--workers` flags and automatic CPU core detection.
  - Streams real-time milestone logs (`[Translation]` and `[Setup]`) with elapsed timestamps.
  - Reports wall-clock time vs sequential compute time and parallel speedup factor.
- **Cloudflare WAF Bot Protection User-Agent (`app/tunnel.py`)**:
  - Configured standard browser User-Agent in probe requests (`_public_check()`) to prevent false-positive HTTP 403 blocks from Cloudflare WAF bot management.

### Changed
- **Port Standardization (`config.yaml`, `app/config.py`, `app/tunnel.py`, `check_skc_live.bat`)**:
  - Standardized local runtime on port `8080` to eliminate collisions with port 80 web servers (IIS, Apache, Docker, CAVS-MIP).
- **Attendee Access & QR Security Pipeline (`app/server.py`, `app/templates/operator.html`)**:
  - Primary QR code encodes stable public HTTPS attendee URL (`https://live.starkvillekoreanchurch.org/live`) without mutating on tunnel disconnects.
  - Added direct `Open Attendee Page` and `Copy Public Link` buttons.
  - Public `/api/qr.png` blocked (404) on public host while remaining accessible without authentication on local operator LAN.
- **PyInstaller Build Specs (`SKC_translation.spec`, `SKC_setup.spec`)**:
  - Added hidden imports for `app.tunnel`, `app.cloudflared_service`, `app.operator_auth`, and `app.config`.


## [2.5.0] - 2026-08-30

### Added
- **Vector SVG UI Icon Ecosystem (`app/templates/operator.html`)**:
  - Replaced legacy text emojis across the operator console with crisp, scalable vector SVG icons: Test Flask (`🧪` ➔ SVG Beaker), Playback Soundwave & Muted Speaker (`🔊`/`🔇` ➔ SVG Soundwave/Mute), Lightning Bolt (`⚡` ➔ SVG Bolt), Power Icon (`⏻` ➔ SVG Power), Stopwatch Timer (`⏱` ➔ SVG Timer), and Audio Refresh (`🔄` ➔ SVG Rescan).
- **Language Drift Recovery FAQ (`how_to_use.html`)**:
  - Added dedicated guidance in the Volunteer Help Guide detailing both manual (`Pause` ➔ `Resume`) and automated (`⚡ Auto`) drift recovery methods when AI encounters background noise or hallucinated languages.

### Changed
- **Operator Dashboard Header Status Strip (`app/templates/operator.html`)**:
  - Streamlined status pills to 3 core pipeline health badges: `🎙️ 오디오 (Audio)`, `🤖 제미나이 AI (Gemini)`, and `🔤 실시간 자막 (Translation)`.
  - Removed redundant `Web Server` and `Internet` badges.
  - Localized all status text and tooltips cleanly in Korean and English.
  - Adjusted Gemini AI status indicator during pause to reflect standby/paused state (`🟡 제미나이 AI`) instead of "Service not started".
- **Segmented Control for Auto Drift Correction (`app/templates/operator.html`)**:
  - Redesigned the auto drift toggle into an intuitive segmented pill (`[ Manual | ⚡ Auto ]`) with dynamic status captions explaining the active recovery behavior.
- **Auto-Stop Label & Tooltip (`app/templates/operator.html`)**:
  - Updated auto-stop timer label to `음성 미감지 시 자동종료` with explanatory tooltip: *"설정한 시간 동안 음성(설교/말씀)이 감지되지 않으면 서비스를 자동으로 안전하게 종료합니다."*
- **Model Row Label (`app/templates/operator.html`)**:
  - Renamed `모델 (Model)` row to `실시간 통역 모델`.
- **Help Guide Standalone Alignment (`how_to_use.html`)**:
  - Purged obsolete Conda/Python terminal commands and manual `config.yaml` edits.
  - Concealed network port numbers in all URL references (`http://skc.local/admin` for operator, `http://skc.local` for attendees).
  - Streamlined every-service workflow into 4 straightforward steps for executable distribution (`SKC_Live_Translation.exe`).

## [2.4.0] - 2026-08-30

### Changed
- **Admin Console Top Navigation Bar (`app/templates/operator.html`)**:
  - Removed `🔵 Internet` status pill from the header status strip to streamline horizontal spacing, retaining `Audio`, `Gemini`, `Translation`, and `Web Server`.
- **Status Monitor Card (`상태 모니터 (STATUS)`)**:
  - Removed the `Gemini 세션` row from the status grid.
  - Fixed audio input device string truncation (`#stat-audio`) with flexible wrapping (`white-space: normal; word-break: break-word;`) to show full device and host API strings without clipping.
  - Inlined the `모델` control row so that the model `<select>` dropdown, `🔒 Locked` status badge, and `[Test]` button sit neatly side-by-side in one compact row.
- **Dynamic Audio Input Device Selection (`app/templates/operator.html`, `app/audio.py`, `app/server.py`)**:
  - Added a compact refresh button (`🔄`) next to the input device selector.
  - Implemented `GET /api/devices?rescan=true` to dynamically re-enumerate PortAudio devices on demand, with active stream protection preventing PyAudio re-initialization while a service is capturing.
  - Added device name caching across refreshes to reliably restore device selection across hardware plug/unplug events even when PortAudio device indices shift.
  - Added `navigator.mediaDevices.ondevicechange` listener to automatically trigger device list refresh when audio hardware is plugged or unplugged.

## [2.3.0] - 2026-08-23

### Added
- **Anti-Contamination & Clean Session Reset Architecture (`app/gemini_session.py`, `app/audio.py`, `app/server.py`, `app/broadcast.py`)**:
  - **Developer API Live Translate Configuration**: Uses official Google Developer API schema with standard `AudioTranscriptionConfig()` (omitting Enterprise-only `language_codes` parameter).
  - **Non-Retryable Configuration Error Handling**: Distinguishes deterministic configuration errors (`ValueError`, schema errors) from transient network failures; halts gracefully without entering reconnect loops or triggering cascading auto-restarts.
  - **Immediate Audio Frame Dropping on Pause**: When service is paused during worship praise/music, the microphone device remains open for level metering but PCM frames are dropped immediately before entering downstream queues.
  - **Clean Pause/Resume Context Boundary & Audio Queue Purging**:
    - `Pause`: Closes active Gemini Live WebSocket connection, discards session resumption token, drains server and broadcaster client audio queues, and signals attendee clients to clear playback buffers. Attendee web/phone SSE connections remain active displaying `— Paused —`.
    - `Resume`: Increments session epoch, drains residual queues, and starts a fresh Gemini Live session with clean context on the same locked model without model re-resolution.
  - **Session Epoch Isolation**: Tagged all inbound server events and client states with session epoch to guarantee stale async responses from prior sessions are discarded immediately.
  - **Conservative Server-Side Activity Detection**: Configured `RealtimeInputConfig` with `START_SENSITIVITY_LOW`, `silence_duration_ms=700`, and `prefix_padding_ms=200` to prevent post-praise ambient sounds and mic handling from triggering false speech starts.
  - **Completed-Turn Asymmetric Language Drift Watchdog & Rolling Window**:
    - Evaluates Gemini's native `input_transcription.language_code` (`ko`/`en` expected $\to 0$; `ja`/`vi`/`zh`/`th` flagged $\to +1$) and `output_transcription.language_code` (non-`en` $\to +2$) strictly on completed utterances/turns.
    - Employs a bounded rolling deque (`maxlen=3`), where two consecutive clean turns reset the drift score to 0.
  - **Switchable Automatic Drift Correction (Default: OFF, Runtime-Only)**:
    - Default mode is safe manual recovery (`Pause` $\to$ `Resume`).
    - Operator can toggle `자동 언어 오류 복구` (Auto Drift Reset) ON or OFF dynamically from the Status card during a running service (`POST /api/config/auto-drift-correction`).
    - Toggling the setting clears drift history instantly without persisting to disk.
    - When OFF, drift detection remains active for diagnostic logging and operator warnings without automatic intervention.
    - When ON, triggers an automatic clean session reset, typically recovering within a few seconds (15s cooldown).
- **Gemini Live Translation Model Selection Engine (`app/model_resolver.py`)**:
  - Direct `preferred_model` configuration with automated two-tier fallback:
    $$\text{preferred\_model} \xrightarrow{\text{fail}} \text{Last Verified Model} \xrightarrow{\text{fail}} \text{fallback\_model}$$
  - Selecting another model from the operator dropdown immediately sets it as `preferred_model` for subsequent services.
- **Strict Live Translate Candidate Classification**: Excludes general Flash/Pro models (e.g. `gemini-2.5-flash`, `gemini-1.5-pro`) and conversational dialogue models (`gemini-3.1-flash-live-preview`); only models with dedicated Live Translation capabilities are eligible.
- **Separate Runtime State Isolation (`var/runtime/model_state.json`)**: `config.yaml` stores administrator intent only (`preferred_model`, `fallback_model`, `voice`), while runtime learned state (`last_known_good_model`, `last_verified_at`, `seen_models`, `dismissed_alerts`) is maintained separately without mutating configuration files.
- **Session Model Locking & Long-Running Resumption**:
  - Operational model is locked upon initial session connection; all in-session reconnects strictly reuse the locked model.
  - The application uses `SessionResumptionConfig` to survive Live connection rotation and `ContextWindowCompressionConfig` with `SlidingWindow` to manage context during long-running worship services.
- **Operator Console Control Bar Separation & Pause Reminder (`app/templates/operator.html`, `app/server.py`)**:
  - Separated non-clickable service status indicator from action buttons into a fixed 3-column layout (`Status Pill` | `Primary Action` | `Stop Button`):
    - **Stopped**: `○ 대기 중 (STOPPED)` + `[ ▶ 번역 시작 (Start) ]` (green) + `[ ■ 서비스 종료 (Stop) ]` (neutral disabled gray, never red when disabled).
    - **Starting / Resuming / Resetting**: `⟳ 번역 연결 중...` (spinner) + `[ ⏳ 연결 중… ]` + `[ ■ 서비스 종료 (Stop) ]`.
    - **Running**: `● 번역 중 (RUNNING)` (static calm green dot, no distracting pulse) + `[ ⏸ 번역 일시정지 (Pause) ]` (amber) + `[ ■ 서비스 종료 (Stop) ]` (active red).
    - **Paused**: `⏸ 일시정지 MM:SS` (gentle slow amber pulse glow + live pause duration timer) + `Resume 필요` (reminder subtitle, with `prefers-reduced-motion` accessibility support) + `[ ▶ 번역 다시 시작 (Resume) ]` (green) + `[ ■ 서비스 종료 (Stop) ]` (active red).
    - **Browser Tab Title Notification**: While paused, browser tab title displays `⏸ [MM:SS] 일시정지 — ...` for off-tab operator awareness.
    - **Failed**: `⚠ 번역 연결 오류 (Failed)` + `[ ▶ 다시 시도 (Retry) ]` + `[ ■ 서비스 종료 (Stop) ]`.
  - Fixed button positions eliminate operator confusion and allow reliable muscle-memory operation.
- **API Endpoints in `app/server.py`**: Added `/api/models`, `/api/models/select`, `/api/models/test`, `/api/models/dismiss-alert`, and `/api/config/auto-drift-correction`.
- **Comprehensive Unit & Integration Test Suite**: 44 automated tests passing across model resolution, configuration persistence, frame dropping on pause, rolling drift scoring on completed turns, session epoch isolation, non-retryable fatal error classification, runtime drift toggling, and operator UI accessibility (`tests/test_model_resolver.py`, `tests/test_setup_config.py`, `tests/test_anti_contamination.py`, `tests/test_operator_ui.py`).

---

## [2.2.0] - 2026-08-23

### Added
- **Two-Executable Distribution Architecture**: Introduced a clean separation between daily Sunday volunteer operation (`SKC_translation.exe`) and initial/occasional church configuration (`SKC_setup.exe`), eliminating any Python or batch script dependency for recipient churches.
- **Standalone Setup Wizard (`SKC_setup.exe`)**: Windowed desktop GUI built with Tkinter:
  - **Church Identity**: Configures Church Name, Short Name, Local URL (`http://<hostname>.local`), and copies/normalizes custom church logos to `branding/church-logo.*`.
  - **Google Gemini Onboarding**: Step-by-step guidance for Google AI Studio API key creation (Auth key migration notice) and billing setup ($10 minimum prepaid note).
  - **Decoupled Key & Model Validation**: Threaded non-blocking validation testing API key authentication and confirming configured model availability (`gemini-3.5-live-translate-preview`).
  - **Defensive & Atomic Persistence**: Atomic updates for `config.yaml` and `.env` using temporary files; preserves unrelated `.env` variables and comments; sanitizes all logs to never leak raw API keys.
  - **Existing Key Security**: Masks configured keys (`AIzaSy••••••••4xQ9`) with dedicated `[ Test Existing Key ]` and `[ Replace Key ]` workflows.
- **Main Application Fallback**: `main.py` / `SKC_translation.exe` detects missing API keys at startup and automatically offers to launch `SKC_setup.exe`.
- **Dynamic Church Identity in Web UI**: Operator console, attendee page, and QR code dynamically reflect the configured church name, short name, and custom branding logo.

---

## [2.1.3] - 2026-08-23

### Fixed
- **QR code camera recognition at close distance**: Reverted the outer decorative rounded navy bounding box frame from `_build_qr()` in `app/server.py` and restored `border=2`. The outer frame was disrupting quiet-zone edge detection on smartphone cameras when scanning at close range.

---

## [2.1.2] - 2026-08-17

### Fixed
- **Attendee voice playback on mobile browsers**: Added `AudioContext` constructor fallback for mobile browsers (iOS Safari in particular) that reject custom sample rates, added silent buffer unlocking for iOS audio sessions, and added automatic context resume on touch/click.
- **WebSocket audio stream keepalive**: Updated `/audio-stream` WebSocket handler in `server.py` to send empty keepalive frames during silence periods instead of terminating on 30s timeout.
- **Subscriber queue overflow handling**: Updated `broadcast.py` to drop oldest audio chunks instead of dropping client queues on network jitter.

### Changed
- **Operator and attendee URL display updated**: startup banner now shows the attendee URL and operator console URL using the configured hostname/port, with a fallback IP line that respects the active port.
- **Automatic browser launch adjusted**: the launcher now opens the operator console at the local localhost admin URL instead of the mDNS-based address.
- **QR card labels clarified**: the QR-code links under the operator page now display as “Operator (this page)” and “Attendee”.

---

## [2.1.0] - 2026-07-26

### Added
- **Korean source reveal on attendee page**: tap/click any committed English paragraph to toggle the original Korean text beneath it, displayed in a smaller muted font with a gold left border. Korean text is now sent as a `ko` field in the SSE `commit` payload from the backend (`broadcast.py` + `server.py`), replacing the previous unreliable client-side delta accumulation.
- **Operator console sticky header**: header (`<header>`) is now `position: sticky; top: 0` so the title bar and status strip scroll-lock together while reviewing long caption previews.
- **Responsive title**: header shows "Starkville Korean Church (PCA)" at normal widths; switches to "SKC (PCA)" below 760px when the status strip would start wrapping.
- **Tooltips on all operator console elements**: every card heading, stat label, control button (Start, Pause, Stop, Exit System), and right-panel card now has a bilingual Korean/English hover tooltip explaining its function.

### Changed
- **Status strip merged into header**: the 5 status pill indicators (Audio, Gemini, Internet, Translation, Web Server) moved from a separate row below the header into the header row itself, centered between logo and right edge. Saves one full row of vertical space.
- **Operator console header simplified**: removed "Live Translation Console" label and the `#hdr-badge` (Stopped/Live/Paused/Error) badge — the status strip indicators convey state sufficiently.
- **사용 가이드 link**: moved from header to a dedicated card in the right panel, styled consistently with other cards.
- **상태 모니터 grid compacted to 6 columns**: numeric stats (지연, 접속자, 재연결, 자막 수, 시간, 비용) now pack into 2 rows of 3 pairs instead of 3 rows of 2 pairs. Full-width rows (오디오 입력, Gemini 세션, 모델) span all 6 columns.
- **Operator preview duplicate text fix**: `commit` handler in operator preview now sets `enEl.textContent = msg.text` before finalizing, preventing repeated phrases after force-commits at the 150-char boundary.
- **Attendee page — timestamps removed**: committed caption lines no longer show `[MM:SS]` timestamps.
- **Attendee page — paragraph flow**: consecutive caption commits append to the same `<div>` until a sentence-ending punctuation (`.` `!` `?`) is reached, then start a new paragraph — reducing visual fragmentation.
- **Attendee page — font size range**: reduced from 20–56px to 20–40px; default changed from 28px to 20px. Live `Font XXpx` label added next to the slider.
- **Attendee page — "Tap sentence for Korean" hint**: added as a small label in the control bar between the font slider and the Audio button.
- **GoAway log level demoted**: `SESSION_FAILURE` log entry in `gemini_session.py` now logs at `INFO` (not `ERROR`) when the exception is a GoAway, eliminating misleading error noise in `ops.log`.

---

## [2.0.0] - 2026-07-19

### Changed
- **UI Architecture Refactoring to External Templates**:
  - Extracted `_ATTENDEE_HTML` from `app/server.py` into `app/templates/attendee.html`.
  - Extracted `_OPERATOR_HTML` from `app/server.py` into `app/templates/operator.html`.
  - Replaced inline route responses in `app/server.py` with a dynamic template reader (`_read_template`) that uses a file-reading mechanism.
  - Implemented dynamic hot-reloading for template files in development and caching in production (`sys.frozen`), optimizing AI token overhead and development efficiency.
- **PyInstaller Specification Update**:
  - Updated `SKC_translation.spec` to bundle the `app/templates` folder in PyInstaller's `datas` list, ensuring templates are correctly packaged inside the single-file executable.
- **UTF-8 Console Output Support**:
  - Configured `sys.stdout` and `sys.stderr` to enforce UTF-8 encoding in `main.py` when running on Windows to prevent `UnicodeEncodeError` when rendering unicode box-drawing console layouts.

## [1.9.0] - 2026-07-19

### Added
- **mDNS LAN Hostname Advertising via Zeroconf**:
  - Dynamically registers the `network.hostname` (defaults to `skc.live`) on service startup using `python-zeroconf` and unregisters on teardown.
  - Automatically maps to the host's current DHCP-assigned IP address on start, ensuring stable mDNS discovery across both home and church networks.
- **Dual-URL Display on Operator Console**:
  - Embedded dynamic URL information card under the QR code on the operator console displaying both the primary hostname URL (`http://skc.live:8080/live`) and the fallback raw IP URL.
  - Updated status poll endpoint `/api/status` to return both `live_url_primary` and `live_url_fallback` so the console updates in real time.
- **Dependencies**:
  - Added `zeroconf>=0.150.0` to `requirements.txt` to enable mDNS LAN service advertising.

## [1.8.0] - 2026-07-19

### Added
- **Auto-restart recovery loop for session failures:**
  - Bounded auto-restart sequence (3 attempts with backoffs 2s, 5s, 15s) in `server.py` replacing the terminal session teardown.
  - Front-end operator notifications: flashing status card red and playing a synthesized Web Audio beep chime on the console during auto-recovery attempts.
- **Detailed session failure diagnostics:**
  - Explicit logging of specific exception types, WebSocket close codes, and error messages (`type`, `close_code`, `message`) in `GeminiSession._run_session`.
  - Incremental reconnect attempt logging with resumption handle status (`resumption_handle_present` and its raw value).
- **Session resumption monitoring:**
  - Structured warnings on operator event log (`warning` event) when reconnection falls back to a cold-start (`resume=False`), signifying context loss.
  - Corrected `self._attempt` count to reset to `0` upon every successful connection, preventing GoAway disconnects from exhausting the retry budget and crashing the session after 3 GoAways (approx. 27-30 minutes).

### Changed
- **Immediate GoAway reconnect optimization (Lever 1)**: Special-cased `GoAway` exceptions in `GeminiSession._run_with_retry` to execute an immediate 0.2s reconnect without exponential backoff, reducing the reconnect window from ~2.4s to ~0.5s.
- **Unambiguous safety net logs:**
  - Distinct log messages distinguishing mic silence auto-stop (`Service automatically stopped: no audio signal for {N} min` / `AUTO_STOP_TIMER fired`) from API session failures (`Service automatically stopped: session failure ({close_code})`).

## [1.7.0] - 2026-07-15

### Added
- **Structured operator event log (`app/events.py`):**
  - New `OperatorEventLog` class — thread-safe ring buffer (50 events, `deque` + `threading.Lock`) with 7 categories: success, audio, gemini, network, user, warning, error.
  - `/api/events?since=N` endpoint for incremental polling; frontend polls every 1.5s and appends new entries with auto-scroll and manual-override scroll tracking.
  - Expandable event details panel (click any row to show key/value detail dict).
  - DOM trimmed to 50 entries; newest events scroll into view automatically.
- **Status strip on operator console:**
  - 5 colored pill badges beneath the title bar: Audio, Gemini, Internet, Translation, Web Server.
  - Three states: green (ok), amber (warn), red (error), each with bilingual hover tooltips.
  - Pills updated every second from the existing `/api/status` poll.
- **Event instrumentation across all modules:**
  - `app/audio.py`: fires events on device connect, signal-lost/restored transitions, and OSError disconnect.
  - `app/gemini_session.py`: fires events on connect, reconnect (with attempt count), GoAway, and max-retries failure.
  - `app/broadcast.py`: fires events on attendee join/leave with current count.
  - `app/server.py`: fires events on system start, service start/stop/pause/resume, and auto-stop changes.

### Changed
- Operator event log replaced the old `lastEvent` diff-based log entry with a proper structured event stream.
- Status strip pills are centered in the strip; control buttons layout unchanged.

---

## [1.6.0] - 2026-07-14

### Added
- **Single executable (.exe) support:**
  - Added `SKC_translation.spec` — PyInstaller build spec to package the server into a ~70 MB single Windows executable.
  - Added `build_exe.bat` — one-click build script with environment setup instructions.
  - Build artifacts (`build/`, `dist/`) output to `.agent/scratch/exe/` and gitignored automatically.
  - Full build attempt log documented in `docs/BUILD_EXE.md`.

### Changed
- **`main.py` — frozen exe compatibility:**
  - `uvicorn.run("main:app", ...)` → `uvicorn.run(app, ...)`. String-based import fails inside a frozen exe (no `main.py` on disk).
  - Added browser auto-open — opens `http://localhost:{port}/` in the default browser 2 seconds after server starts.
  - Added port-conflict detection — if port is already in use, prints a message, opens the browser to the running service, and exits cleanly.
- **`app/config.py` — frozen path fix:**
  - Added `getattr(sys, "frozen", False)` check. When frozen, looks for `config.yaml` and `.env` next to the exe instead of inside the temp extraction folder.
- **`app/logger.py` — frozen log directory fix:**
  - When frozen, logs are written to `logs/` relative to the exe location. Without this fix, logs would go to the temp folder and be lost on exit.
- **`SKC_start.bat` — removed duplicate browser open:**
  - Removed the `timeout /t 4` browser-open logic since `main.py` now handles it directly.

---

## [1.5.0] - 2026-07-13

### Added
- **Korean source text streaming on operator preview:**
  - Introduced `"source"` SSE event kind to stream Korean input transcription deltas in real-time.
  - Operator preview now renders Korean+English caption pairs using `getOrCreateLivePair()` / `commitLivePair()` DOM helpers. Attendee page ignores `source` events entirely.
- **Max-line-length overflow protection:**
  - Added `MAX_LINE_CHARS = 150` force-commit safety net in `CaptionBroadcaster` to prevent screen freeze during long continuous speech.
  - `_find_split()` searches the last 60 characters for a natural boundary (`. `, `! `, `? `, `; `, `, `) before falling back to the last word boundary.
- **Korean language hint for audio transcription:**
  - Added `language_hints=types.LanguageHints(language_codes=["ko", "en"])` to prevent the model from misidentifying Korean as Vietnamese. `"en"` included to handle English scripture quotations.

### Changed
- **Operator console layout reorganized:**
  - Left column order finalized: Input Device → Status → Preview → Control Buttons → Auto-Stop+Exit row.
  - Right column order finalized: Audio Monitor → Event Log → QR Code (bottom).
  - Auto-Stop timeout selector and Exit System button consolidated into a single row; Auto-Stop label replaced by tooltip icon.
  - Exit System button expanded to half the row width for easier access.
- **Status card compacted to 4-column grid:**
  - Long-value rows (오디오 입력, Gemini 세션, 모델) span full width; short numeric stats share rows in pairs. Height reduced from 9 rows to 6 rows (~33% shorter).
- **Uvicorn access logs suppressed:**
  - `access_log=False` to eliminate HTTP request noise from the operator event log.
- **Caption commit strategy reverted to silence-only:**
  - `turn_complete`-based commit tested and rejected — fires on filler utterances causing excessive fragmentation. 1.5s silence timer remains the sole primary commit trigger.

---

## [1.4.0] - 2026-07-13

### Added
- **Audio capture rate-limiting, resampling upgrade, and host API clarification:**
  - Diagnosed a critical driver bug where Windows DirectSound input devices fail to block on `stream.read()`, returning instantly and flooding the Gemini session with duplicate buffers (500,000ms latency, choppy audio).
  - **DirectSound rejection:** Devices under the Windows DirectSound host API are refused at startup with a clear error message.
  - **Native 16kHz mono capture:** When the device supports 16kHz mono natively, the stream opens directly at that format, bypassing all software resampling.
  - **USB hot-plug reconnection:** If the USB mic disconnects mid-capture, the capture thread retries with exponential backoff (2s → 30s cap).
  - Upgraded resampling pipeline to SciPy-based 4th-order Butterworth LPF (7.5 kHz cutoff) + phase-tracking linear interpolator for proper anti-aliasing.
  - Replaced deprecated `audioop` module with NumPy/SciPy (Python 3.13 ready).
  - Fixed queue overflow to evict the oldest chunk first on `QueueFull` (FIFO).
  - Added Host API name (`[MME]`, `[Windows DirectSound]`, `[Windows WASAPI]`) to device listing in the operator dropdown.
- **Auto-commit silence segmentation:**
  - Async auto-commit silence detection task in `GeminiSession` — splits long turns after 1.5s of silence.
- **UI caption and preview timestamping:**
  - Injected relative timestamps (`[MM:SS]`) into SSE commit payloads.
  - Visual timestamps in both attendee caption page and operator preview.
  - Gold CSS styling (`var(--color-gold-500)`) for timestamps on the attendee screen.
- **Concurrency hardening:**
  - `ServiceState` state machine (`STOPPED`, `STARTING`, `RUNNING`, `STOPPING`, `FAILED`) + global async lock `_state_lock` to prevent duplicate concurrent sessions.
  - Unified `_teardown()` for all cleanup.
  - `_auto_stop_on_failure` callback on `FAILED` state.
- **Button and badge synchronization:**
  - Real-time sync of operator dashboard controls and badges across multiple tabs.
- **Audio device selection auto-sync:**
  - Saved `device_index` exposed in `/api/status`.
  - `loadDevices()` JS auto-selects the saved device on page load.
  - Instant `change` listener on `device-select` to persist changes to `config.yaml` immediately.

### Changed
- **Retry loop safety:** Clean `asyncio.CancelledError` handling; reconnect counter reset on success; backoff capped at 60s.
- **Turn-onset latency tracking:** Replaced continuously growing calculation with per-turn onset measurement.
- **Diagnostic cleanups:** Removed temporary WAV dump logic from `app/audio.py`.

---

## [1.3.0] - 2026-07-12

### Added
- **Graceful web shutdown:**
  - Secure localhost-only `/api/shutdown` endpoint — stops sessions and terminates via `SIGINT`.
  - Red `🔴 프로그램 완전 종료 (Exit System)` button on operator console with bilingual confirmation dialog.
  - Replaces the console with a clean "System Successfully Terminated" guidance screen on shutdown.
- **Collapsible configuration guide:**
  - Comprehensive bilingual `config.yaml` guide added to `docs/HOW_TO_USE.md` and `/help` page, wrapped in a collapsible `<details>` panel.

### Changed
- **Operator guidance:** Updated Stop Service workflow to prioritize the Web Shutdown button over command-line key combos.
- **UI fixes:** Fixed collapsible details arrow marker vertical alignment; brightened help page hero text to pure white (`#ffffff`).

---

## [1.2.0] - 2026-07-11

### Added
- **Adjustable auto-stop timeout:**
  - Async background `_auto_stop_check()` thread monitors microphone signals.
  - Automatically stops the Gemini Live session when input is silent (`NO_SIGNAL`) or disconnected for a user-specified duration.
- **Console setting interface:**
  - Auto-Stop Timeout dropdown added to the Input Device Settings card.
  - Options: Disabled (0 min), 1 min (test), 5 min, 10 min (default), 15 min, 20 min, 30 min.
  - Synced via AJAX and persisted to `config.yaml`.
- **System logging:** Operational log notices when auto-shutdown triggers.

### Changed
- Added `.agent/` directory to `.gitignore`.

---

## [1.1.0] - 2026-07-10

### Added
- **Translated audio playback:** Binary WebSocket `/audio-stream` + Web Audio API. Voice pinned to `orus` (deep male) via `SpeechConfig`.
- **Transcript export:** Post-service session directories under `logs/sessions/YYYYMMDD_HHMMSS/` with `ko.txt`, `en.txt`, `aligned.txt`, `summary.txt`.
- **Service controls:** Pause and resume buttons on the operator console.

### Changed
- Refactored server logging to dual rotating files: `ops.log` (INFO+) and `session.log` (DEBUG+).

---

## [1.0.0] - 2026-07-09

### Added
- **Core translation pipeline:** Real-time PCM16 audio capture, mono downsampling, Google GenAI Live API integration with `gemini-3.5-live-translate-preview`.
- **Operator console:** Presbyterian bulletin-styled dashboard with device selection, audio level meters, session status badges, latency tracker, cost tracker, and live event log.
- **Attendee page:** Mobile-friendly live caption screen (`/live`) streaming over SSE.
- **Session recovery:** Automated session resumption for Google API GoAway terminations.
