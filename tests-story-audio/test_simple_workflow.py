from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import story_audio_app as app


def test_duration_plan_scales_words_and_chapters():
    short = app.calculate_story_plan(30)
    long = app.calculate_story_plan(45)
    assert short["duration_target_minutes"] == 30
    assert long["duration_target_minutes"] == 45
    assert long["target_units"] > short["target_units"]
    assert 8 <= short["chapter_count"] <= 14
    assert 8 <= long["chapter_count"] <= 14


def test_duration_plan_clamps_requested_minutes():
    assert app.calculate_story_plan(10)["duration_target_minutes"] == 30
    assert app.calculate_story_plan(100)["duration_target_minutes"] == 45


def test_chapter_prompt_uses_individual_target_units():
    project = app.new_project("T", "Chủ đề", "auto", "cuốn hút", "ngôi 3", 2, 500)
    project["chapters"][0]["target_units"] = 777
    prompt = app.make_chapter_prompt(project, 0)
    assert "777 đơn vị tiếng Việt" in prompt


def test_continuation_prompt_requests_missing_length_without_repeating():
    project = app.new_project("T", "Chủ đề", "auto", "cuốn hút", "ngôi 3", 1, 500)
    project["chapters"][0]["title"] = "Đêm mưa"
    prompt = app.make_continuation_prompt(project, 0, "Một đoạn đã viết.", 250)
    assert "250 đơn vị" in prompt
    assert "tuyệt đối không chép lại" in prompt


def test_new_defaults_use_local_ai_and_offline_voice():
    settings = app.default_settings()
    assert settings["provider"] == "ollama"
    assert settings["ollama_model_auto"] is True
    assert settings["tts_engine"] == "piper"
    assert settings["api_key"] == ""


def test_model_selection_matches_available_memory():
    assert app.choose_ollama_model(8) == "qwen3:1.7b"
    assert app.choose_ollama_model(11.9) == "qwen3:1.7b"
    assert app.choose_ollama_model(12) == "qwen3:4b"
    assert app.choose_ollama_model(32) == "qwen3:4b"


def test_piper_rate_is_bounded_and_converts_to_length_scale():
    assert app._piper_length_scale("0%") == 1.0
    assert app._piper_length_scale("+10%") < 1.0
    assert app._piper_length_scale("-10%") > 1.0
    assert app._piper_length_scale("+100%") == app._piper_length_scale("+20%")


def test_old_settings_migrate_to_local_pipeline(tmp_path, monkeypatch):
    settings_dir = tmp_path / "appdata"
    settings_dir.mkdir()
    (settings_dir / "settings.json").write_text(
        '{"provider":"pollinations","api_key":"kept-as-optional","ollama_model":"qwen2.5:7b","voice":"vi-VN-HoaiMyNeural"}',
        encoding="utf-8",
    )
    monkeypatch.setattr(app, "data_dir", lambda: settings_dir)
    migrated = app.load_settings()
    assert migrated["provider"] == "ollama"
    assert migrated["ollama_model"] == "qwen3:1.7b"
    assert migrated["ollama_model_auto"] is True
    assert migrated["tts_engine"] == "piper"
    assert migrated["api_key"] == "kept-as-optional"
