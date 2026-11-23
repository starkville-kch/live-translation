"""Readable paragraph grouping without changing canonical transcript records."""
from dataclasses import dataclass
import re
from collections.abc import Iterable

MAX_PARAGRAPH_CHARS = 660
MAX_CONTINUATION_GAP_S = 30.0
_SENTENCE_END = re.compile(r"[.!?。！？][\"'”’」』）)]*$")
_CJK_EDGE = re.compile(r"[\u3040-\u30ff\u3400-\u9fff]")


def sentence_finished(text: str) -> bool:
    text = text.rstrip()
    return bool(_SENTENCE_END.search(text)) and not re.search(r"\.{2,}[\"'”’)]*$", text)


def join_fragment(previous: str, incoming: str) -> str:
    """Join independent committed fragments, preserving CJK and punctuation spacing."""
    left, right = previous.rstrip(), incoming.lstrip()
    if not left or not right:
        return left or right
    separator = " "
    if right[0] in ",.;:!?，。！？、；：" or (_CJK_EDGE.fullmatch(left[-1]) and _CJK_EDGE.fullmatch(right[0])):
        separator = ""
    return left + separator + right


@dataclass
class TranscriptParagraph:
    timestamp: str
    offset_seconds: float
    source_lang: str
    source: str
    targets: dict[str, str]


def readable_paragraphs(entries: Iterable[TranscriptParagraph]) -> list[TranscriptParagraph]:
    """Group short continuations; keep the first timestamp and input records intact."""
    result: list[TranscriptParagraph] = []
    last_offset = 0.0
    for entry in entries:
        previous = result[-1] if result else None
        can_join = (
            previous is not None and previous.source_lang == entry.source_lang
            and previous.targets.keys() == entry.targets.keys()
            and 0 <= entry.offset_seconds - last_offset <= MAX_CONTINUATION_GAP_S
            and any(text.strip() and not sentence_finished(text) for text in previous.targets.values())
            and all(len(join_fragment(previous.targets[target], text)) <= MAX_PARAGRAPH_CHARS
                    for target, text in entry.targets.items())
        )
        if previous is not None and can_join:
            previous.source = join_fragment(previous.source, entry.source)
            previous.targets = {target: join_fragment(previous.targets[target], text)
                                for target, text in entry.targets.items()}
        else:
            result.append(TranscriptParagraph(entry.timestamp, entry.offset_seconds, entry.source_lang,
                                              entry.source, dict(entry.targets)))
        last_offset = entry.offset_seconds
    return result
