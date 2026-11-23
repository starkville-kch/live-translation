import pytest

from app.transcript_paragraphs import TranscriptParagraph, join_fragment, readable_paragraphs, sentence_finished


def turn(offset, source, target, *, language="ko", target_language="en"):
    return TranscriptParagraph(f"11:38:{25 + offset:02}", offset, language, source, {target_language: target})


def test_readable_export_joins_the_actual_hesitation_without_changing_raw_entries():
    entries = [turn(0, "네. 그 시간이 지나고", "But yes. After that time"),
               turn(1, "나면 아 내가 아픔으로 인해서 나의 생명 하나도 내가", "passes, I realized that because of my illness my life itself is not something I can"),
               turn(7, "유지할 수 없구나", "maintain on my own.")]
    paragraphs = readable_paragraphs(entries)
    assert len(paragraphs) == 1
    assert paragraphs[0].timestamp == "11:38:25"
    assert paragraphs[0].targets["en"] == "But yes. After that time passes, I realized that because of my illness my life itself is not something I can maintain on my own."
    assert paragraphs[0].source.startswith("네. 그 시간이 지나고 나면")
    assert len(entries) == 3 and entries[0].targets["en"] == "But yes. After that time"


@pytest.mark.parametrize("later", [
    turn(31, "다음", "continues"),
    turn(2, "欢迎", "continues", language="zh"),
    turn(2, "다음", "continúa", target_language="es"),
    turn(2, "다음", "x" * 660),
])
def test_readable_export_respects_gaps_languages_targets_and_length(later):
    assert len(readable_paragraphs([turn(0, "계속", "The sentence"), later])) == 2


def test_completed_sentences_remain_separate_and_chinese_has_no_inserted_spaces():
    assert len(readable_paragraphs([turn(0, "끝.", "Finished."), turn(1, "다음", "Next")])) == 2
    assert join_fragment("欢迎", "来到教会") == "欢迎来到教会"
    assert join_fragment("Hello", ", everyone") == "Hello, everyone"
    assert sentence_finished('Finished.”')
    assert sentence_finished("结束。")
    assert not sentence_finished("Let me think...")
