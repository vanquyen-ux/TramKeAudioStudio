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
    assert settings["text_api_base"] == "https://text.pollinations.ai/openai"
    assert settings["text_model"] == "openai"
    assert settings["text_api_key"] == ""
    assert settings["image_api_base"] == "https://image.pollinations.ai/prompt"
    assert settings["image_api_key"] == ""
