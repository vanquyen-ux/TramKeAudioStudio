from pathlib import Path

APP = Path("story_audio_app.py")
README = Path("README_STORY_AUDIO.txt")
TESTS = Path("tests-story-audio/test_simple_workflow.py")


def replace_once(text, old, new, label):
    count = text.count(old)
    if count != 1:
        raise RuntimeError(f"Cannot apply {label}: expected 1 match, found {count}.")
    return text.replace(old, new, 1)


def patch_app():
    source = APP.read_text(encoding="utf-8")
    source = replace_once(
        source,
        'APP_VERSION = "1.3.1"',
        'APP_VERSION = "1.3.2"',
        "version",
    )
    gui_stdio = '''# PyInstaller --windowed builds have no console streams on Windows.
# VieNeu uses Hugging Face Hub/tqdm while downloading models; tqdm writes to stderr.
# Give libraries a harmless sink and let the Tk interface display progress instead.
_GUI_NULL_STREAMS = []

def _ensure_gui_stdio() -> None:
    os.environ["HF_HUB_DISABLE_PROGRESS_BARS"] = "1"
    os.environ["TQDM_DISABLE"] = "1"
    for stream_name in ("stdout", "stderr"):
        if getattr(sys, stream_name, None) is None:
            stream = open(os.devnull, "w", encoding="utf-8", errors="replace")
            setattr(sys, stream_name, stream)
            _GUI_NULL_STREAMS.append(stream)

_ensure_gui_stdio()

'''
    source = replace_once(
        source,
        'APP_NAME = "Trạm Kể Story & Audio"',
        gui_stdio + 'APP_NAME = "Trạm Kể Story & Audio"',
        "windowed console streams",
    )
    APP.write_text(source, encoding="utf-8")


def patch_readme():
    if not README.exists():
        return
    text = README.read_text(encoding="utf-8")
    text = text.replace("PHIÊN BẢN 1.3.1", "PHIÊN BẢN 1.3.2", 1)
    heading = "KHẮC PHỤC SỰ CỐ\n----------------\n"
    note = ("- Bản 1.3.2 xử lý lỗi thiếu luồng console trong bản Windows dạng cửa sổ khi\n"
            "  VieNeu/Hugging Face hiển thị thanh tiến trình lúc tải mô hình.\n")
    if heading in text and note not in text:
        text = text.replace(heading, heading + note, 1)
    README.write_text(text, encoding="utf-8")


def patch_tests():
    if not TESTS.exists():
        return
    text = TESTS.read_text(encoding="utf-8")
    test_name = "test_windowed_build_has_safe_console_streams"
    if test_name not in text:
        text += '''

def test_windowed_build_has_safe_console_streams(monkeypatch):
    monkeypatch.setattr(app.sys, "stdout", None)
    monkeypatch.setattr(app.sys, "stderr", None)
    app._ensure_gui_stdio()
    assert app.sys.stdout is not None
    assert app.sys.stderr is not None
    assert app.os.environ["HF_HUB_DISABLE_PROGRESS_BARS"] == "1"
    assert app.os.environ["TQDM_DISABLE"] == "1"
'''
    TESTS.write_text(text, encoding="utf-8")


if __name__ == "__main__":
    patch_app()
    patch_readme()
    patch_tests()
    print("Applied Trạm Kể 1.3.2 Windows startup fix.")
