"""Exercise the executable's early audio probe without server or API startup."""
import json
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def test_missing_native_dependency_is_json_and_does_not_launch_server(tmp_path):
    # -S deliberately hides site-packages, reproducing a missing PyAudio install.
    result = subprocess.run([sys.executable, '-S', str(ROOT / 'main.py'), '--audio-devices-json'],
                            cwd=tmp_path, capture_output=True, text=True, timeout=10)
    assert result.returncode == 1
    report = json.loads(result.stdout)
    assert report['ok'] is False
    assert report['devices'] == []
    assert 'ModuleNotFoundError' in report['error'] and 'pyaudio' in report['error']
    assert not list(tmp_path.iterdir())
