from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import story_audio_app as app


def test_default_duration_is_twenty_minutes_and_plan_is_about_twenty():
    plan = app.calculate_story_plan(20)
    assert plan["duration_target_minutes"] == 20
    assert plan["target_units"] == 3600
    assert plan["chapter_count"] == 7


def test_short_duration_choices_scale_story_plan():
    short = app.calculate_story_plan(15)
    target = app.calculate_story_plan(20)
    longer = app.calculate_story_plan(25)
    assert short["target_units"] == 2700
    assert target["target_units"] == 3600
    assert longer["target_units"] == 4500
    assert short["chapter_count"] == 5
    assert target["chapter_count"] == 7
    assert longer["chapter_count"] == 8


def test_duration_plan_clamps_invalid_legacy_values():
    assert app.calculate_story_plan(10)["duration_target_minutes"] == 15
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


def test_default_settings_use_local_ai_and_vieneu_story_voice():
    settings = app.default_settings()
    assert settings["provider"] == "ollama"
    assert settings["ollama_model_auto"] is True
    assert settings["tts_engine"] == "vieneu"
    assert settings["tts_voice"] == "Thiện Minh"
    assert settings["api_key"] == ""


def test_vieneu_preset_voice_catalog_has_storytelling_voices():
    assert len(app.VIENEU_PRESET_VOICES) == 25
    assert app.VIENEU_DEFAULT_VOICE in app.VIENEU_PRESET_VOICES
    assert "Thiện Minh" in app.VIENEU_PRESET_VOICES
    assert "Thiền Tâm Đức" in app.VIENEU_PRESET_VOICES
    assert "Ngọc Linh" in app.VIENEU_PRESET_VOICES


def test_model_selection_matches_available_memory():
    assert app.choose_ollama_model(4) == "qwen3:0.6b"
    assert app.choose_ollama_model(7.9) == "qwen3:0.6b"
    assert app.choose_ollama_model(8) == "qwen3:1.7b"
    assert app.choose_ollama_model(15.9) == "qwen3:1.7b"
    assert app.choose_ollama_model(16) == "qwen3:4b"
    assert app.choose_ollama_model(32) == "qwen3:4b"


def test_old_settings_migrate_to_local_vieneu_pipeline(tmp_path, monkeypatch):
    settings_dir = tmp_path / "appdata"
    settings_dir.mkdir()
    (settings_dir / "settings.json").write_text(
        '{"app_version":"1.2.0","provider":"ollama","api_key":"kept-as-optional",'
        '"ollama_model":"qwen3:1.7b","tts_engine":"piper",'
        '"voice":"vi_VN-vais1000-medium"}',
        encoding="utf-8",
    )
    monkeypatch.setattr(app, "data_dir", lambda: settings_dir)
    migrated = app.load_settings()
    assert migrated["provider"] == "ollama"
    assert migrated["tts_engine"] == "vieneu"
    assert migrated["tts_voice"] == "Thiện Minh"
    assert migrated["voice"] == "Thiện Minh"
    assert migrated["api_key"] == "kept-as-optional"
