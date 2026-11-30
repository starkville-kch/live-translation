"""Timing reports must preserve measurements without accepting log text or invalid numbers."""
import json
import logging

import pytest

from app.playback_diagnostics import parse_playback_report


def report(**changes):
    return dict(page='operator', target='en', reason='periodic', visibility='visible',
                context_state='running', queue_audio_s=6, queue_peak_s=8,
                main_thread_lag_ms=350, received_audio_s=30, sources=12, **changes)


@pytest.mark.parametrize('field,value', [
    ('queue_audio_s', float('nan')), ('queue_peak_s', float('inf')),
    ('sources', -1), ('main_thread_lag_ms', True), ('received_audio_s', '30'),
    ('page', ['operator']), ('visibility', 'arbitrary text'), ('target', 'en\nlog injection'),
])
def test_invalid_report_is_ignored(field, value):
    data = report()
    data[field] = value
    assert parse_playback_report(data) is None


def test_telemetry_logs_playback_without_altering_ping(caplog):
    from fastapi.testclient import TestClient
    from app.server import app
    from app.logger import log_directory

    caplog.set_level(logging.INFO, logger='server')

    data = report()
    data['secret_or_speech'] = 'must not enter the operations log'
    operations = log_directory() / 'ops.log'
    start = operations.stat().st_size
    with TestClient(app).websocket_connect('/ws/telemetry') as socket:
        socket.send_json({'type': 'audio_playback', **data})
        socket.send_json({'type': 'audio_playback', **data})
        socket.send_json({'type': 'latency_ping', 'client_sent_ms': 123})
        assert socket.receive_json() == {'type': 'latency_pong', 'client_sent_ms': 123}
    with operations.open('rb') as source:
        source.seek(start)
        records = [line for line in source.read().decode('utf-8').splitlines() if 'Playback diagnostics' in line]
    assert len(records) == 1  # Rate-limited per connection.
    measured = json.loads(records[0][records[0].index('{'):])
    assert measured['queue_audio_s'] == 6
    assert measured['main_thread_lag_ms'] == 350
    assert 'secret_or_speech' not in measured
