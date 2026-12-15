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


def test_extract_json_from_markdown_fence():
    assert app.extract_json('```json\n{"a": 1}\n```') == {"a": 1}


def test_default_settings_use_free_no_key_endpoints(tmp_path, monkeypatch):
    monkeypatch.setattr(app, "app_data_dir", lambda: tmp_path)
    settings = app.load_settings()
    assert settings["text_api_base"] == "https://gen.pollinations.ai/v1"
    assert settings["text_model"] == "openai/gpt-5.4-nano"
    assert settings["text_api_key"] == ""
    assert settings["image_api_base"] == "https://gen.pollinations.ai/v1"
    assert settings["image_api_key"] == ""
    assert settings["image_model"] == "black-forest-labs/flux.1-schnell"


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


def test_normalize_obsolete_classic_suffix():
    assert app.normalize_text_model_name("openai/gpt-6-luna:classic") == "openai/gpt-6-luna"
    assert app.normalize_text_model_name("openai") == "openai"


def test_load_settings_normalizes_and_persists_classic_suffix(tmp_path, monkeypatch):
    monkeypatch.setattr(app, "app_data_dir", lambda: tmp_path)
    (tmp_path / "settings.json").write_text(
        '{"text_model":"openai/gpt-6-luna:classic","output_dir":"' + str(tmp_path / "out").replace("\\", "\\\\") + '"}',
        encoding="utf-8",
    )
    settings = app.load_settings()
    assert settings["text_model"] == "openai/gpt-6-luna"
    saved = __import__("json").loads((tmp_path / "settings.json").read_text(encoding="utf-8"))
    assert saved["text_model"] == "openai/gpt-6-luna"


def test_classic_chat_completion_falls_back_to_openai_alias(monkeypatch):
    calls = []
    def fake_http_json(url, payload, api_key, timeout=180):
        calls.append(payload["model"])
        if payload["model"] == "openai/gpt-6-luna":
            raise RuntimeError('Máy chủ AI trả lỗi HTTP 400: {"error":"Invalid model or alias"}')
        return {"choices": [{"message": {"content": "Đoạn truyện tiếp theo."}}]}
    monkeypatch.setattr(app, "http_json", fake_http_json)
    settings = {
        "text_api_base": "https://text.pollinations.ai/openai",
        "text_model": "openai/gpt-6-luna",
        "text_api_key": "",
    }
    result = app.chat_completion(settings, [{"role": "user", "content": "Viết tiếp"}])
    assert result == "Đoạn truyện tiếp theo."
    assert calls == ["openai/gpt-6-luna", "openai"]

def test_load_settings_migrates_legacy_defaults(tmp_path, monkeypatch):
    import json
    monkeypatch.setattr(app, "app_data_dir", lambda: tmp_path)
    (tmp_path / "settings.json").write_text(json.dumps({
        "text_api_base": "https://text.pollinations.ai/openai",
        "text_model": "openai/gpt-6-luna:classic",
        "text_api_key": "",
        "image_api_base": "https://image.pollinations.ai/prompt",
        "image_model": "flux",
        "image_api_key": "",
        "output_dir": str(tmp_path / "out"),
    }), encoding="utf-8")
    settings = app.load_settings()
    assert settings["text_api_base"] == "https://gen.pollinations.ai/v1"
    assert settings["text_model"] == "openai/gpt-5.4-nano"
    assert settings["image_api_base"] == "https://gen.pollinations.ai/v1"
    assert settings["image_model"] == "black-forest-labs/flux.1-schnell"


def test_new_pollinations_text_api_requires_key():
    settings = {
        "text_api_base": "https://gen.pollinations.ai/v1",
        "text_model": "openai/gpt-5.4-nano",
        "text_api_key": "",
    }
    try:
        app.chat_completion(settings, [{"role": "user", "content": "Test"}])
    except RuntimeError as exc:
        assert "API key" in str(exc)
    else:
        raise AssertionError("New generation API must require a key")


def test_new_pollinations_image_api_requires_key(tmp_path):
    settings = {
        "image_api_base": "https://gen.pollinations.ai/v1",
        "image_model": "black-forest-labs/flux.1-schnell",
        "image_api_key": "",
    }
    try:
        app.generate_image(settings, "test image", tmp_path / "image.png")
    except RuntimeError as exc:
        assert "API key" in str(exc)
    else:
        raise AssertionError("New image API must require a key")

