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
