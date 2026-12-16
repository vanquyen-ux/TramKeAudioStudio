from pathlib import Path
from tempfile import TemporaryDirectory

import app


def main() -> None:
    with TemporaryDirectory(prefix="tramke-piper-smoke-") as temp_dir:
        output = Path(temp_dir) / "piper_vietnamese_smoke.mp3"
        app.make_speech(
            "Xin chào. Đây là thử nghiệm giọng đọc ngoại tuyến tiếng Việt của Trạm Kể Audio Studio.",
            app.PIPER_VOICE_KEY,
            "-5%",
            output,
        )
        if not output.is_file() or output.stat().st_size < 5_000:
            raise RuntimeError("Piper smoke test did not produce a valid MP3 file.")
        print(f"Piper offline Vietnamese voice OK: {output.stat().st_size} bytes")


if __name__ == "__main__":
    main()
