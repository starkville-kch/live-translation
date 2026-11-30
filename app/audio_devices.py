"""Small device probe usable by both source Python and the frozen executable."""
import contextlib
import json
import sys


def query_input_devices() -> list[dict]:
    """Initialize PortAudio, enumerate inputs, and always release the instance."""
    import pyaudio

    audio = pyaudio.PyAudio()
    try:
        devices = []
        for index in range(audio.get_device_count()):
            info = audio.get_device_info_by_index(index)
            if info['maxInputChannels'] <= 0:
                continue
            api_name = audio.get_host_api_info_by_index(info['hostApi'])['name']
            devices.append({
                'index': index,
                'name': f"{info['name']} [{api_name}]",
                'max_input_channels': int(info['maxInputChannels']),
                'default_sample_rate': float(info['defaultSampleRate']),
            })
        return devices
    finally:
        audio.terminate()


def main() -> int:
    """Return machine-readable success or the original native initialization error."""
    try:
        # PyAudio writes an import-failure message to stdout. Keep JSON parseable.
        with contextlib.redirect_stdout(sys.stderr):
            devices = query_input_devices()
        result = {'ok': True, 'devices': devices}
        code = 0
    except Exception as exc:
        result = {'ok': False, 'devices': [], 'error': f'{type(exc).__name__}: {exc}'}
        code = 1
    print(json.dumps(result, ensure_ascii=True), flush=True)
    return code


if __name__ == '__main__':
    raise SystemExit(main())
