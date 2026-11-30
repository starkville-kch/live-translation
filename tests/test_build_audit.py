"""Keep evidence even when a build fails, and reject an invalid runtime probe."""
import json
import sys
from pathlib import Path

import pytest

from tools.build_audit import BuildAudit, clean_runtime_environment, verify_audio_runtime


def test_failed_attempt_retains_environment_and_error(tmp_path):
    audit = BuildAudit(tmp_path)
    with pytest.raises(RuntimeError, match='native dependency failed'):
        with audit:
            raise RuntimeError('native dependency failed')
    report = json.loads((audit.folder / 'manifest.json').read_text(encoding='utf-8'))
    assert report['status'] == 'failed'
    assert report['packages']
    assert report['python']
    assert report['error'] == 'RuntimeError: native dependency failed'
    assert report['finished_utc'] >= report['started_utc']


def test_runtime_gate_rejects_non_probe_executable(tmp_path):
    # Python rejects this frozen-only flag. A zero-output or failed launch must
    # never be treated as a successful device enumeration.
    report = verify_audio_runtime(Path(sys.executable), tmp_path)
    assert report['passed'] is False
    assert report['exit_code'] != 0


def test_clean_environment_does_not_supply_developer_dlls_or_keys():
    env = clean_runtime_environment()
    assert not any(key.upper().startswith(('CONDA', '_PYI')) for key in env)
    assert 'GEMINI_API_KEY' not in env and 'GOOGLE_API_KEY' not in env
    assert 'site-packages' not in env['PATH'].lower()
    assert 'miniconda' not in env['PATH'].lower()
