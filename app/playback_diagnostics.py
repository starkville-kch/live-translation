"""Validate compact client timing reports before writing operations logs."""
import math


def parse_playback_report(data: dict) -> dict | None:
    """Accept finite bounded measurements and fixed labels, without speech content."""
    enums = {
        'page': {'operator', 'attendee'}, 'reason': {'start', 'periodic', 'stop'},
        'context_state': {'running', 'suspended', 'closed', 'interrupted', 'unavailable'},
        'visibility': {'visible', 'hidden'},
    }
    if any(not isinstance(data.get(key), str) or data[key] not in values
           for key, values in enums.items()):
        return None
    target = data.get('target', '')
    if not isinstance(target, str) or not (1 <= len(target) <= 12) or not target.replace('-', '').isalpha():
        return None
    result = {key: data[key] for key in enums}
    result['target'] = target
    for key, limit in (('queue_audio_s', 86400), ('queue_peak_s', 86400),
                       ('main_thread_lag_ms', 86400000), ('received_audio_s', 86400),
                       ('sources', 1000000)):
        value = data.get(key)
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            return None
        if not 0 <= value <= limit or not math.isfinite(value):
            return None
        result[key] = round(value, 3)
    return result
