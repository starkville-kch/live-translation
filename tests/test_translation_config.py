import copy

import pytest
import yaml

from app import config


def test_new_installation_defaults_to_gemini_four(tmp_path):
    model = "gemini-4-live-translate"
    assert config.DEFAULT_CONFIG["gemini"]["model"] == model
    assert config._load(tmp_path / "config.yaml")["gemini"]["model"] == model
    assert list(config.LIVE_TRANSLATE_MODELS) == [model, "gemini-3.5-live-translate-preview"]


def test_model_selection_round_trip(tmp_path):
    path = tmp_path / "config.yaml"
    path.write_text("gemini:\n  voice: orus\n  model: old  # keep\n", encoding="utf-8")
    for model in ("gemini-4-live-translate", "gemini-3.5-live-translate-preview"):
        config.save_gemini_model(model, path)
        text = path.read_text(encoding="utf-8")
        assert "# keep" in text
        assert yaml.safe_load(text)["gemini"] == {"model": model, "voice": "orus"}
        with pytest.raises(ValueError):
            config.save_gemini_model("gemini-4-live", path)
        assert path.read_text(encoding="utf-8") == text


def test_source_languages_are_unrestricted_and_model_is_pinned():
    settings = config.translation_cfg()
    assert "expected_source_languages" not in settings
    assert "expected_source_language" not in settings
    assert "drift_window" not in settings
    assert config.gemini_model() == config.gemini_cfg()["model"]
    assert "fallback_model" not in config.gemini_cfg()
    assert "auto_drift_correction" not in config.gemini_cfg()


def test_output_selection_allows_expected_source_language():
    config.validate_translation_settings(["ko", "en", "uk"], ["ko", "en"])


@pytest.mark.parametrize("supported,active", [([], []), (["en"], []), (["invalid"], ["invalid"]), (["en", "en"], ["en"]), (["en"], ["uk"]), (["en"], ["en", "en"])])
def test_invalid_output_selection_is_rejected(supported, active):
    with pytest.raises(ValueError):
        config.validate_translation_settings(supported, active)


def test_output_save_preserves_guest_languages_and_live_config(tmp_path):
    path = tmp_path / "config.yaml"
    path.write_text("# keep\ntranslation:\n  expected_source_languages: [es, en] # guest\n  supported_targets:\n    - en\n  default_active_targets:\n    - en\n", encoding="utf-8")
    before = copy.deepcopy(config._cfg)
    config.save_translation_settings(["en", "ko", "zh"], ["en", "zh"], config_path=path)
    saved = yaml.safe_load(path.read_text(encoding="utf-8"))
    assert saved["translation"]["expected_source_languages"] == ["es", "en"]
    assert saved["translation"]["default_active_targets"] == ["en", "zh"]
    assert "# keep" in path.read_text(encoding="utf-8")
    assert "# guest" in path.read_text(encoding="utf-8")
    assert config._cfg == before
