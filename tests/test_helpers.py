import json
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))
import app  # noqa: E402


def test_safe_filename_removes_windows_invalid_chars():
    assert app.safe_filename('A:B/C*D?') == 'A_B_C_D'


def test_split_caption_keeps_words_and_limits_length():
    lines = app.split_caption("Đây là một câu chuyện rất dài cần chia thành nhiều dòng phụ đề.", 18)
    assert len(lines) > 1
    assert all(len(line) <= 18 for line in lines)


def test_srt_time_format():
    assert app.srt_time(61.234) == "00:01:01,234"


def test_extract_json_from_text():
    assert app.extract_json('{"a": 1}') == {"a": 1}


def test_settings_remove_old_api_key_fields(tmp_path, monkeypatch):
    monkeypatch.setattr(app, "app_data_dir", lambda: tmp_path)
    (tmp_path / "settings.json").write_text(json.dumps({
        "text_api_key": "old-secret",
        "image_api_key": "old-image-secret",
        "text_api_base": "https://gen.pollinations.ai/v1",
        "output_dir": str(tmp_path / "out"),
        "voice": "vi-VN-HoaiMyNeural",
    }), encoding="utf-8")
    settings = app.load_settings()
    assert "text_api_key" not in settings
    assert "image_api_key" not in settings
    assert "text_api_base" not in settings
    saved = json.loads((tmp_path / "settings.json").read_text(encoding="utf-8"))
    assert "text_api_key" not in saved
    assert "image_api_key" not in saved


def test_default_settings_are_keyless(tmp_path, monkeypatch):
    monkeypatch.setattr(app, "app_data_dir", lambda: tmp_path)
    settings = app.load_settings()
    assert settings["voice"] == "vi-VN-HoaiMyNeural"
    assert "text_api_key" not in settings
    assert "image_api_key" not in settings


def test_local_model_path_is_in_appdata(tmp_path, monkeypatch):
    monkeypatch.setattr(app, "app_data_dir", lambda: tmp_path)
    assert app.local_model_path() == tmp_path / "models" / app.LOCAL_MODEL_FILENAME


def test_free_image_license_filter():
    assert app.is_free_image_license("Public domain")
    assert app.is_free_image_license("CC0 1.0")
    assert not app.is_free_image_license("CC BY-SA 4.0")
    assert not app.is_free_image_license("CC BY-NC 4.0")


def test_procedural_image_fallback_is_1280x720(tmp_path):
    target = tmp_path / "scene.png"
    info = app.make_procedural_illustration("sunset village", target)
    from PIL import Image
    with Image.open(target) as picture:
        assert picture.size == (1280, 720)
    assert info["source"] == "Original procedural illustration"


def test_generate_image_uses_procedural_fallback_when_commons_has_no_result(tmp_path, monkeypatch):
    monkeypatch.setattr(app, "commons_search_download", lambda prompt, target: None)
    target = tmp_path / "scene.png"
    info = app.generate_image({}, "quiet village at sunset", target)
    assert target.exists()
    assert info["source"] == "Original procedural illustration"


def test_project_manifest_is_saved_and_loaded(tmp_path):
    project = {
        "project_version": app.PROJECT_VERSION,
        "options": {"topic": "Chuyện thử", "minutes": 30},
        "scenes": [{"title": "Mở đầu", "text": "Đã lưu"}],
    }
    manifest = app.save_project_manifest(tmp_path, project)
    loaded = app.load_project_manifest(manifest)
    assert loaded["scenes"][0]["text"] == "Đã lưu"
    assert loaded["options"]["topic"] == "Chuyện thử"


def test_project_asset_rejects_path_escape(tmp_path):
    try:
        app.project_asset(tmp_path, "../outside.txt")
    except RuntimeError as exc:
        assert "không an toàn" in str(exc)
    else:
        raise AssertionError("Path traversal should be rejected")


def test_file_is_ready(tmp_path):
    small = tmp_path / "small.bin"
    small.write_bytes(b"abc")
    large = tmp_path / "large.bin"
    large.write_bytes(b"x" * 2048)
    assert not app.file_is_ready(small, 1000)
    assert app.file_is_ready(large, 1000)
