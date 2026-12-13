import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import story_audio_app as app


def test_safe_filename_removes_windows_invalid_chars():
    assert app.safe_filename('Chuyện: "mùa hè"?') == "Chuyện_mùa_hè"


def test_parse_outline_json():
    raw = '{"chapters":[{"title":"Mở đầu","summary":"Nhân vật gặp biến cố."},{"title":"Bước ngoặt","summary":"Họ tìm cách giải quyết."}]}'
    parsed = app.parse_outline(raw, 2)
    assert parsed[0]["title"] == "Mở đầu"
    assert parsed[1]["summary"] == "Họ tìm cách giải quyết."


def test_parse_outline_markdown_fallback():
    parsed = app.parse_outline("1. Chương 1: Bức thư\n2. Chương 2: Cánh cửa", 2)
    assert len(parsed) == 2
    assert "Bức thư" in parsed[0]["title"]


def test_project_save_load_keeps_draft(tmp_path):
    project = app.new_project("Test", "Một câu chuyện", "Đời thường", "Ấm áp", "Ngôi thứ ba", 2, 500)
    project["chapters"][0]["text"] = "Nội dung đã viết dở."
    manifest = app.save_project(tmp_path / "project", project)
    path, loaded = app.load_project(manifest)
    assert loaded["chapters"][0]["text"] == "Nội dung đã viết dở."
    assert (path / "story.txt").exists()
    assert (path / "outline.txt").exists()


def test_save_is_valid_json_after_multiple_saves(tmp_path):
    project = app.new_project("Test", "Ý tưởng", "Đời thường", "Ấm áp", "Ngôi thứ ba", 1, 400)
    p = tmp_path / "saved"
    app.save_project(p, project)
    project["chapters"][0]["text"] = "Lần lưu thứ hai"
    app.save_project(p, project)
    parsed = json.loads((p / "project.json").read_text(encoding="utf-8"))
    assert parsed["chapters"][0]["text"] == "Lần lưu thứ hai"


def test_full_story_text_contains_only_written_chapters(tmp_path):
    project = app.new_project("Test", "Ý tưởng", "Đời thường", "Ấm áp", "Ngôi thứ ba", 2, 400)
    project["chapters"][0]["text"] = "Chương đầu đã viết."
    output = app.export_story_text(tmp_path, project).read_text(encoding="utf-8-sig")
    assert "Chương đầu đã viết." in output
    assert "Chương 2" not in output
