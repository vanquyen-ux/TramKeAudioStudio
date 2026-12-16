from pathlib import Path

APP = Path("story_audio_app.py")
README = Path("README_STORY_AUDIO.txt")
TESTS = Path("tests-story-audio/test_simple_workflow.py")


def replace_once(text: str, old: str, new: str, label: str) -> str:
    count = text.count(old)
    if count != 1:
        raise RuntimeError(f"Cannot apply {label}: expected one match, found {count}.")
    return text.replace(old, new, 1)


def patch_app() -> None:
    source = APP.read_text(encoding="utf-8")
    source = replace_once(source, 'APP_VERSION = "1.3.3"', 'APP_VERSION = "1.3.4"', "version")

    if "def _ffmpeg_path(" not in source:
        helper = '''_FFMPEG_EXECUTABLE: str | None = None


def _ffmpeg_path() -> str:
    """Resolve the FFmpeg binary bundled by imageio-ffmpeg, with safe fallbacks."""
    global _FFMPEG_EXECUTABLE
    cached = _FFMPEG_EXECUTABLE
    if cached and Path(cached).is_file():
        return cached

    candidates: list[str] = []
    errors: list[str] = []

    # The portable build bundles imageio-ffmpeg and its binary under _internal.
    try:
        from imageio_ffmpeg import get_ffmpeg_exe
        candidate = get_ffmpeg_exe()
        if candidate:
            candidates.append(str(candidate))
    except Exception as exc:
        errors.append(f"imageio-ffmpeg: {exc}")

    # A system FFmpeg is an optional fallback, never a requirement.
    system_candidate = shutil.which("ffmpeg")
    if system_candidate:
        candidates.append(system_candidate)

    # Last-resort lookup for the PyInstaller onedir layout.
    bundle_roots = []
    meipass = getattr(sys, "_MEIPASS", None)
    if meipass:
        bundle_roots.append(Path(meipass))
    bundle_roots.append(Path(__file__).resolve().parent)
    for root in bundle_roots:
        binary_dir = root / "imageio_ffmpeg" / "binaries"
        if binary_dir.is_dir():
            candidates.extend(str(item) for item in sorted(binary_dir.glob("ffmpeg*.exe")))
            candidates.extend(str(item) for item in sorted(binary_dir.glob("ffmpeg")))

    for candidate in candidates:
        try:
            path = Path(candidate).expanduser().resolve()
            if path.is_file():
                _FFMPEG_EXECUTABLE = str(path)
                return _FFMPEG_EXECUTABLE
        except (OSError, TypeError, ValueError):
            continue

    detail = "; ".join(errors) if errors else "Không tìm thấy ffmpeg.exe trong gói ứng dụng hoặc PATH."
    raise RuntimeError(
        "Không tìm thấy FFmpeg để chuyển/ghép MP3. Hãy giải nén đầy đủ thư mục "
        "_internal cùng với TramKeStoryAudio.exe. Chi tiết: " + detail
    )


'''
        source = replace_once(source, "def _save_tts(", helper + "def _save_tts(", "FFmpeg resolver")

    APP.write_text(source, encoding="utf-8")


def patch_tests() -> None:
    text = TESTS.read_text(encoding="utf-8")
    if "test_ffmpeg_path_resolves_bundled_imageio_binary" not in text:
        text += '''


def test_ffmpeg_path_resolves_bundled_imageio_binary(tmp_path, monkeypatch):
    import types

    executable = tmp_path / "ffmpeg.exe"
    executable.write_bytes(b"test-binary")
    monkeypatch.setattr(app, "_FFMPEG_EXECUTABLE", None)
    monkeypatch.setitem(
        sys.modules,
        "imageio_ffmpeg",
        types.SimpleNamespace(get_ffmpeg_exe=lambda: str(executable)),
    )
    assert Path(app._ffmpeg_path()) == executable


def test_concatenate_mp3_uses_resolved_ffmpeg(tmp_path, monkeypatch):
    import types

    ffmpeg = tmp_path / "ffmpeg.exe"
    ffmpeg.write_bytes(b"test-binary")
    chapter = tmp_path / "chapter_01.mp3"
    chapter.write_bytes(b"chapter-mp3")
    output = tmp_path / "audio" / "full_story.mp3"
    monkeypatch.setattr(app, "_ffmpeg_path", lambda: str(ffmpeg))

    def fake_run(command, **kwargs):
        assert Path(command[0]) == ffmpeg
        assert "-f" in command and "concat" in command
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_bytes(b"m" * 2048)
        return types.SimpleNamespace(returncode=0, stderr="", stdout="")

    monkeypatch.setattr(app.subprocess, "run", fake_run)
    app.concatenate_mp3([chapter], output)
    assert output.exists()
    assert output.stat().st_size >= 1024
    assert not (output.parent / "_ffmpeg_concat_list.txt").exists()
'''
    TESTS.write_text(text, encoding="utf-8")


def patch_readme() -> None:
    if not README.exists():
        return
    text = README.read_text(encoding="utf-8")
    text = text.replace("PHIÊN BẢN 1.3.2", "PHIÊN BẢN 1.3.4", 1)
    heading = "KHẮC PHỤC SỰ CỐ\n----------------\n"
    note = (
        "- Bản 1.3.4 bổ sung bộ dò FFmpeg từ imageio-ffmpeg đi kèm ứng dụng; sửa lỗi\n"
        "  _ffmpeg_path chưa được định nghĩa khi chuyển/ghép các chương MP3.\n"
        "- Khi chạy tiếp truyện đã lưu, các MP3 chương hoàn tất được tái sử dụng và\n"
        "  ứng dụng thử ghép lại thành file MP3 cuối.\n"
    )
    if heading in text and "Bản 1.3.4 bổ sung bộ dò FFmpeg" not in text:
        text = replace_once(text, heading, heading + note, "README troubleshooting note")
    README.write_text(text, encoding="utf-8")


if __name__ == "__main__":
    patch_app()
    patch_tests()
    patch_readme()
    print("Applied Trạm Kể 1.3.4 FFmpeg resolver fix.")
