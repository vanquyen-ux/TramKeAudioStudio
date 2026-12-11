from __future__ import annotations

import asyncio
import base64
import json
import os
import queue
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.request
import urllib.parse
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import tkinter as tk
from tkinter import filedialog, messagebox, ttk

APP_NAME = "Trạm Kể Audio Studio"
APP_VERSION = "0.4.0"


def app_data_dir() -> Path:
    root = os.getenv("APPDATA") or str(Path.home() / ".config")
    path = Path(root) / "TramKeAudioStudio"
    path.mkdir(parents=True, exist_ok=True)
    return path


def app_root() -> Path:
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent


def load_settings() -> dict[str, Any]:
    defaults = {
        # Anonymous, rate-limited Pollinations Classic endpoints: no API key required.
        # These are best-effort community endpoints, not guaranteed production services.
        "text_api_base": "https://text.pollinations.ai/openai",
        "text_model": "openai",
        "text_api_key": "",
        "image_api_base": "https://image.pollinations.ai/prompt",
        "image_model": "flux",
        "image_api_key": "",
        "output_dir": str(Path.home() / "Videos" / "TramKeAudioStudio"),
        "voice": "vi-VN-HoaiMyNeural",
        "speech_rate": "-5%",
    }
    path = app_data_dir() / "settings.json"
    try:
        if path.exists():
            saved = json.loads(path.read_text(encoding="utf-8"))
            if isinstance(saved, dict):
                defaults.update(saved)
    except Exception:
        pass
    Path(defaults["output_dir"]).mkdir(parents=True, exist_ok=True)
    return defaults


def save_settings(settings: dict[str, Any]) -> None:
    path = app_data_dir() / "settings.json"
    path.write_text(json.dumps(settings, ensure_ascii=False, indent=2), encoding="utf-8")


def api_url(base: str, endpoint: str) -> str:
    return base.rstrip("/") + "/" + endpoint.lstrip("/")


def http_json(url: str, payload: dict[str, Any], api_key: str, timeout: int = 180) -> dict[str, Any]:
    data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    headers = {"Content-Type": "application/json", "Accept": "application/json"}
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"
    req = urllib.request.Request(url, data=data, headers=headers, method="POST")
    for attempt in range(2):
        try:
            with urllib.request.urlopen(req, timeout=timeout) as response:
                raw = response.read()
            break
        except urllib.error.HTTPError as exc:
            detail = exc.read(1200).decode("utf-8", errors="replace")
            retry_after = exc.headers.get("Retry-After") if exc.headers else None
            match = re.search(r"retry\s+after\s+(\d+)\s*s", detail, flags=re.IGNORECASE)
            if not retry_after and match:
                retry_after = match.group(1)
            if attempt == 0 and exc.code in (402, 429, 503) and retry_after:
                try:
                    wait_seconds = max(1, min(90, int(float(retry_after))))
                except ValueError:
                    wait_seconds = 45
                time.sleep(wait_seconds + 1)
                continue
            raise RuntimeError(f"Máy chủ AI trả lỗi HTTP {exc.code}: {detail}") from exc
        except urllib.error.URLError as exc:
            raise RuntimeError(f"Không kết nối được dịch vụ AI: {exc.reason}") from exc
    try:
        return json.loads(raw.decode("utf-8"))
    except Exception as exc:
        raise RuntimeError("Dịch vụ AI trả về dữ liệu không phải JSON hợp lệ.") from exc


def chat_completion(settings: dict[str, Any], messages: list[dict[str, str]], max_tokens: int = 3500) -> str:
    base = str(settings.get("text_api_base", "")).strip()
    model = str(settings.get("text_model", "")).strip()
    key = str(settings.get("text_api_key", "")).strip()
    if not base or not model:
        raise RuntimeError("Bạn cần cấu hình địa chỉ API và tên mô hình viết truyện trong mục Cài đặt AI.")
    is_classic_free = base.rstrip("/").lower() == "https://text.pollinations.ai/openai"
    if not key and not is_classic_free:
        raise RuntimeError("Dịch vụ viết truyện này cần API key. Với chế độ miễn phí mặc định, hãy dùng https://text.pollinations.ai/openai.")
    payload = {"model": model, "messages": messages, "temperature": 0.8, "max_tokens": max_tokens}
    endpoint = base if base.rstrip("/").lower().endswith("/openai") else api_url(base, "chat/completions")
    result = http_json(endpoint, payload, key)
    try:
        content = result["choices"][0]["message"]["content"]
    except Exception as exc:
        raise RuntimeError("Phản hồi AI không có nội dung choices[0].message.content.") from exc
    if isinstance(content, list):
        content = "\n".join(str(x.get("text", "")) for x in content if isinstance(x, dict))
    content = str(content).strip()
    if not content:
        raise RuntimeError("AI trả về nội dung rỗng.")
    return content


def extract_json(text: str) -> dict[str, Any]:
    cleaned = re.sub(r"^```(?:json)?\s*|\s*```$", "", text.strip(), flags=re.IGNORECASE)
    start, end = cleaned.find("{"), cleaned.rfind("}")
    if start < 0 or end <= start:
        raise ValueError("Không tìm thấy đối tượng JSON trong kết quả AI.")
    return json.loads(cleaned[start:end + 1])


def make_outline(settings: dict[str, Any], topic: str, idea: str, minutes: int, mode: str) -> list[dict[str, str]]:
    count = 8 if minutes <= 30 else 12
    mode_text = (
        "Tự sáng tác câu chuyện mới chỉ dựa trên chủ đề."
        if mode == "topic" else "Phát triển ý tưởng/cốt truyện người dùng cung cấp thành một câu chuyện hoàn chỉnh."
    )
    prompt = f"""Bạn là biên kịch truyện audio tiếng Việt. {mode_text}
Chủ đề: {topic}
Ý tưởng/cốt truyện bổ sung: {idea or '(không có)'}
Hãy lập dàn ý gồm đúng {count} phân cảnh/chương có mạch truyện logic, nhân vật nhất quán, có mở đầu, phát triển, cao trào và kết thúc.
Chỉ trả về JSON hợp lệ, không dùng markdown, theo cấu trúc:
{{"scenes":[{{"title":"...","summary":"Tóm tắt diễn biến 2-3 câu","image_prompt":"Mô tả ảnh minh họa điện ảnh, không chữ, phù hợp bối cảnh Việt Nam nếu phù hợp"}}]}}
Mỗi trường là chuỗi tiếng Việt. Không tạo nội dung vi phạm pháp luật hoặc cổ súy hành vi nguy hiểm."""
    result = extract_json(chat_completion(settings, [{"role": "user", "content": prompt}], 2200))
    scenes = result.get("scenes")
    if not isinstance(scenes, list) or len(scenes) < count:
        raise RuntimeError(f"AI không tạo đủ {count} phân cảnh. Hãy thử lại hoặc đổi mô hình.")
    normalized = []
    for item in scenes[:count]:
        if not isinstance(item, dict):
            continue
        title = str(item.get("title", "Phân cảnh")).strip()[:120]
        summary = str(item.get("summary", "")).strip()
        image_prompt = str(item.get("image_prompt", summary)).strip()
        if summary:
            normalized.append({"title": title or "Phân cảnh", "summary": summary, "image_prompt": image_prompt})
    if len(normalized) < count:
        raise RuntimeError("Dàn ý AI thiếu tiêu đề hoặc tóm tắt ở một số phân cảnh.")
    return normalized


def write_scene(settings: dict[str, Any], topic: str, scene: dict[str, str], previous_context: str,
                scene_no: int, scene_total: int, minutes: int) -> str:
    target_words = 400 if minutes <= 30 else 520
    prompt = f"""Viết phần truyện audio tiếng Việt cho phân cảnh {scene_no}/{scene_total}.
Chủ đề: {topic}
Tên phân cảnh: {scene['title']}
Diễn biến bắt buộc: {scene['summary']}
Bối cảnh hình ảnh tham chiếu: {scene['image_prompt']}
Tóm tắt phần trước để giữ nhất quán: {previous_context or '(đây là phần đầu)'}
Yêu cầu:
- Viết văn xuôi tự nhiên, giàu cảm xúc nhưng không sướt mướt, phù hợp giọng đọc nữ nhẹ nhàng.
- Nhắm khoảng {target_words} từ tiếng Việt; không tóm tắt, không liệt kê, không viết chỉ dẫn sân khấu.
- Có sự tiếp nối logic, giữ nguyên tên và tính cách nhân vật.
- Không lặp lại tiêu đề hoặc nhắc rằng đây là phân cảnh.
- Không tự kết thúc toàn bộ câu chuyện trước phần cuối.
Chỉ trả về nội dung truyện."""
    return chat_completion(settings, [{"role": "user", "content": prompt}], 3800)


def generate_image(settings: dict[str, Any], prompt: str, target: Path) -> None:
    base = str(settings.get("image_api_base") or "").strip()
    model = str(settings.get("image_model", "flux")).strip() or "flux"
    key = str(settings.get("image_api_key") or "").strip()
    if not base:
        raise RuntimeError("Bạn chưa cấu hình địa chỉ API tạo ảnh trong mục Cài đặt AI.")

    # Pollinations Classic: anonymous, rate-limited image endpoint (no key).
    if base.rstrip("/").lower() == "https://image.pollinations.ai/prompt":
        clean_prompt = prompt + ". Cinematic story illustration, wide 16:9 landscape composition, no text."
        query = urllib.parse.urlencode({"model": model, "width": 1280, "height": 720, "nologo": "true", "safe": "true"})
        image_url = f"{base.rstrip('/')}/{urllib.parse.quote(clean_prompt, safe='')}?{query}"
        request = urllib.request.Request(image_url, headers={"User-Agent": "TramKeAudioStudio/0.4", "Accept": "image/*"})
        for attempt in range(2):
            try:
                with urllib.request.urlopen(request, timeout=240) as response:
                    image_bytes = response.read()
                    content_type = response.headers.get("Content-Type", "")
                break
            except urllib.error.HTTPError as exc:
                detail = exc.read(1200).decode("utf-8", errors="replace")
                retry_after = exc.headers.get("Retry-After") if exc.headers else None
                match = re.search(r"retry\s+after\s+(\d+)\s*s", detail, flags=re.IGNORECASE)
                if not retry_after and match:
                    retry_after = match.group(1)
                if attempt == 0 and exc.code in (402, 429, 503) and (retry_after or "FREE_LIMIT" in detail):
                    try:
                        wait_seconds = max(1, min(90, int(float(retry_after or 45))))
                    except ValueError:
                        wait_seconds = 45
                    time.sleep(wait_seconds + 1)
                    continue
                if exc.code in (402, 429):
                    raise RuntimeError("Dịch vụ ảnh miễn phí đã giới hạn lượt gọi hoặc hết hạn mức tạm thời. " + detail) from exc
                raise RuntimeError(f"Dịch vụ ảnh trả lỗi HTTP {exc.code}: {detail}") from exc
            except urllib.error.URLError as exc:
                raise RuntimeError(f"Không kết nối được dịch vụ tạo ảnh: {exc.reason}") from exc
        if not image_bytes or not content_type.startswith("image/"):
            raise RuntimeError("Dịch vụ tạo ảnh không trả về dữ liệu hình ảnh hợp lệ.")
        target.write_bytes(image_bytes)
        return

    if not key:
        raise RuntimeError("Dịch vụ ảnh tùy chỉnh cần API key. Chế độ miễn phí mặc định dùng https://image.pollinations.ai/prompt.")
    payload = {"model": model, "prompt": prompt + ". Cinematic story illustration, 16:9 landscape, no text.", "size": "1536x1024", "n": 1}
    result = http_json(api_url(base, "images/generations"), payload, key, timeout=240)
    try:
        item = result["data"][0]
    except Exception as exc:
        raise RuntimeError("Dịch vụ tạo ảnh không trả về data[0].") from exc
    if item.get("b64_json"):
        target.write_bytes(base64.b64decode(item["b64_json"]))
        return
    image_url = item.get("url")
    if image_url:
        request = urllib.request.Request(str(image_url), headers={"User-Agent": "TramKeAudioStudio/0.4"})
        try:
            with urllib.request.urlopen(request, timeout=180) as response:
                target.write_bytes(response.read())
        except Exception as exc:
            raise RuntimeError(f"Không tải được ảnh AI: {exc}") from exc
        return
    raise RuntimeError("Dịch vụ tạo ảnh không trả về b64_json hoặc url.")


async def _edge_tts_save(text: str, voice: str, rate: str, path: Path) -> None:
    import edge_tts
    communicate = edge_tts.Communicate(text=text, voice=voice, rate=rate)
    await communicate.save(str(path))


def make_speech(text: str, voice: str, rate: str, path: Path) -> None:
    try:
        asyncio.run(_edge_tts_save(text, voice, rate, path))
    except RuntimeError as exc:
        # In case an event loop is already present in the worker environment.
        if "asyncio.run() cannot be called" not in str(exc):
            raise
        loop = asyncio.new_event_loop()
        try:
            loop.run_until_complete(_edge_tts_save(text, voice, rate, path))
        finally:
            loop.close()


def ffmpeg_executable() -> str:
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        candidate = app_root() / "ffmpeg.exe"
        if candidate.exists():
            return str(candidate)
        raise RuntimeError("Không tìm thấy FFmpeg đi kèm ứng dụng. Hãy tải lại bộ cài Portable đầy đủ.")


def audio_duration(path: Path) -> float:
    try:
        from mutagen.mp3 import MP3
        return float(MP3(path).info.length)
    except Exception as exc:
        raise RuntimeError(f"Không đọc được thời lượng file giọng đọc {path.name}: {exc}") from exc


def split_caption(text: str, max_chars: int = 64) -> list[str]:
    words = text.split()
    lines: list[str] = []
    current = ""
    for word in words:
        candidate = (current + " " + word).strip()
        if len(candidate) > max_chars and current:
            lines.append(current)
            current = word
        else:
            current = candidate
    if current:
        lines.append(current)
    return lines


def srt_time(seconds: float) -> str:
    ms = max(0, int(seconds * 1000))
    h, rem = divmod(ms, 3_600_000)
    m, rem = divmod(rem, 60_000)
    s, ms = divmod(rem, 1000)
    return f"{h:02}:{m:02}:{s:02},{ms:03}"


def append_scene_subtitles(lines: list[str], text: str, start: float, duration: float, index: int) -> int:
    captions = split_caption(text)
    if not captions:
        return index
    weights = [max(1, len(x)) for x in captions]
    total_weight = sum(weights)
    cursor = start
    usable_duration = max(duration, len(captions) * 1.25)
    for caption, weight in zip(captions, weights):
        chunk_duration = usable_duration * weight / total_weight
        end = cursor + chunk_duration
        lines.extend([str(index), f"{srt_time(cursor)} --> {srt_time(end)}", caption, ""])
        cursor = end
        index += 1
    return index


def run_ffmpeg(args: list[str], description: str) -> None:
    proc = subprocess.run(args, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding="utf-8", errors="replace")
    if proc.returncode != 0:
        detail = proc.stderr[-2500:] if proc.stderr else "Không có thông tin lỗi."
        raise RuntimeError(f"{description} thất bại.\n{detail}")


def render_scene(ffmpeg: str, image: Path, audio: Path, output: Path, duration: float) -> None:
    vf = "scale=2160:1215:force_original_aspect_ratio=increase,crop=2160:1215,zoompan=z=\'min(zoom+0.00025,1.08)\':x=\'iw/2-(iw/zoom/2)\':y=\'ih/2-(ih/zoom/2)\':d=1:s=1920x1080:fps=30,format=yuv420p"
    args = [ffmpeg, "-y", "-hide_banner", "-loglevel", "error", "-loop", "1", "-framerate", "30", "-i", str(image),
            "-i", str(audio), "-vf", vf, "-c:v", "libx264", "-preset", "veryfast", "-tune", "stillimage",
            "-r", "30", "-c:a", "aac", "-b:a", "192k", "-shortest", "-t", f"{duration:.3f}", "-movflags", "+faststart", str(output)]
    run_ffmpeg(args, f"Dựng video {output.name}")


def concat_scenes(ffmpeg: str, videos: list[Path], srt_path: Path, output: Path, temp_dir: Path) -> None:
    list_path = temp_dir / "concat_list.txt"
    # Escape single quotes for FFmpeg concat demuxer.
    rows = ["file '" + str(p.resolve()).replace("\\", "/").replace("'", "'\\''") + "'" for p in videos]
    list_path.write_text("\n".join(rows), encoding="utf-8")
    silent_join = temp_dir / "joined.mp4"
    run_ffmpeg([ffmpeg, "-y", "-hide_banner", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(list_path), "-c", "copy", str(silent_join)], "Ghép các phân cảnh")
    # Keep subtitles as a selectable MP4 track. Some players/YouTube may not show them automatically.
    run_ffmpeg([ffmpeg, "-y", "-hide_banner", "-loglevel", "error", "-i", str(silent_join), "-i", str(srt_path),
                "-map", "0:v:0", "-map", "0:a:0", "-map", "1:0", "-c:v", "copy", "-c:a", "copy", "-c:s", "mov_text",
                "-metadata:s:s:0", "language=vie", "-metadata:s:s:0", "title=Phụ đề tiếng Việt", "-movflags", "+faststart", str(output)], "Đóng gói phụ đề vào MP4")


@dataclass
class JobOptions:
    topic: str
    idea: str
    mode: str
    minutes: int
    output_dir: Path
    title: str


class SettingsDialog(tk.Toplevel):
    def __init__(self, parent: "MainWindow", settings: dict[str, Any]):
        super().__init__(parent)
        self.title("Cài đặt AI và giọng đọc")
        self.geometry("720x650")
        self.minsize(650, 580)
        self.transient(parent)
        self.grab_set()
        self.settings = settings
        self.vars: dict[str, tk.StringVar] = {}

        body = ttk.Frame(self, padding=16)
        body.pack(fill="both", expand=True)
        canvas = tk.Canvas(body, highlightthickness=0)
        scrollbar = ttk.Scrollbar(body, orient="vertical", command=canvas.yview)
        inner = ttk.Frame(canvas)
        inner.bind("<Configure>", lambda _e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.create_window((0, 0), window=inner, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)
        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        ttk.Label(inner, text="Chế độ miễn phí mặc định (không cần API key)", font=("Segoe UI", 12, "bold")).pack(anchor="w", pady=(0, 8))
        ttk.Label(inner, text="Viết truyện: https://text.pollinations.ai/openai  |  Mô hình: openai", wraplength=640).pack(anchor="w")
        ttk.Label(inner, text="Tạo ảnh: https://image.pollinations.ai/prompt  |  Mô hình: flux", wraplength=640).pack(anchor="w", pady=(2, 10))
        ttk.Label(inner, text="Bạn có thể thay bằng API khác tương thích, nhưng các dịch vụ thay thế có thể yêu cầu tài khoản, API key hoặc trả phí.", wraplength=640, foreground="#8a5a00").pack(anchor="w", pady=(0, 10))
        ttk.Separator(inner).pack(fill="x", pady=10)
        ttk.Label(inner, text="Cài đặt nâng cao (không bắt buộc)", font=("Segoe UI", 12, "bold")).pack(anchor="w", pady=(0, 8))
        self._field(inner, "Địa chỉ API viết truyện", "text_api_base")
        self._field(inner, "Tên mô hình viết truyện", "text_model")
        self._field(inner, "API key viết truyện (để trống nếu dùng chế độ miễn phí)", "text_api_key", show="•")
        ttk.Separator(inner).pack(fill="x", pady=14)
        ttk.Label(inner, text="Cài đặt tạo hình ảnh", font=("Segoe UI", 12, "bold")).pack(anchor="w", pady=(0, 8))
        self._field(inner, "Image API Base", "image_api_base")
        self._field(inner, "Tên mô hình tạo ảnh", "image_model")
        self._field(inner, "Image API key (để trống nếu dùng chế độ miễn phí)", "image_api_key", show="•")
        ttk.Separator(inner).pack(fill="x", pady=14)
        ttk.Label(inner, text="Giọng đọc", font=("Segoe UI", 12, "bold")).pack(anchor="w", pady=(0, 8))
        voice_frame = ttk.Frame(inner)
        voice_frame.pack(fill="x", pady=4)
        ttk.Label(voice_frame, text="Giọng đọc tiếng Việt").pack(side="left")
        self.vars["voice"] = tk.StringVar(value=settings.get("voice", "vi-VN-HoaiMyNeural"))
        ttk.Combobox(voice_frame, textvariable=self.vars["voice"], state="readonly", values=["vi-VN-HoaiMyNeural", "vi-VN-NamMinhNeural"], width=28).pack(side="right")
        self._field(inner, "Tốc độ đọc (ví dụ -5%, +0%, +5%)", "speech_rate")
        note = ("Lưu ý: chế độ Pollinations Classic là miễn phí, không cần đăng ký hay API key nhưng bị giới hạn lượt gọi, không cam kết hoạt động liên tục và có thể thay đổi. "
                "Các API key tùy chỉnh được lưu trong AppData của Windows; không chia sẻ file settings.json.")
        ttk.Label(inner, text=note, wraplength=640, foreground="#8a5a00").pack(anchor="w", pady=12)
        buttons = ttk.Frame(body)
        buttons.pack(fill="x", pady=(10, 0))
        ttk.Button(buttons, text="Hủy", command=self.destroy).pack(side="right", padx=(8, 0))
        ttk.Button(buttons, text="Lưu cài đặt", command=self.save).pack(side="right")

    def _field(self, parent: ttk.Frame, label: str, key: str, show: str | None = None) -> None:
        frame = ttk.Frame(parent)
        frame.pack(fill="x", pady=4)
        ttk.Label(frame, text=label).pack(anchor="w")
        var = tk.StringVar(value=str(self.settings.get(key, "")))
        self.vars[key] = var
        entry = ttk.Entry(frame, textvariable=var, show=show or "")
        entry.pack(fill="x", pady=(3, 0))

    def save(self) -> None:
        for key, value in self.vars.items():
            self.settings[key] = value.get().strip()
        save_settings(self.settings)
        messagebox.showinfo("Đã lưu", "Đã lưu cài đặt trên máy tính này.", parent=self)
        self.destroy()


class MainWindow(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title(f"{APP_NAME} {APP_VERSION}")
        self.geometry("920x760")
        self.minsize(820, 680)
        self.settings = load_settings()
        self.events: queue.Queue[tuple[str, Any]] = queue.Queue()
        self.worker: threading.Thread | None = None
        self.running = False
        self._build_ui()
        self.after(150, self._poll_events)

    def _build_ui(self) -> None:
        style = ttk.Style(self)
        try:
            style.theme_use("vista")
        except tk.TclError:
            style.theme_use("clam")
        style.configure("Title.TLabel", font=("Segoe UI", 18, "bold"))
        style.configure("Sub.TLabel", foreground="#5d6878")
        style.configure("Go.TButton", font=("Segoe UI", 11, "bold"), padding=10)

        outer = ttk.Frame(self, padding=20)
        outer.pack(fill="both", expand=True)
        header = ttk.Frame(outer)
        header.pack(fill="x")
        ttk.Label(header, text="🎧  TRẠM KỂ AUDIO STUDIO", style="Title.TLabel").pack(anchor="w")
        ttk.Label(header, text="AI Storytelling & Video Creator  •  Portable MVP 0.4 – Free setup", style="Sub.TLabel").pack(anchor="w", pady=(3, 0))
        ttk.Button(header, text="⚙ Cài đặt AI", command=self.open_settings).pack(anchor="e", pady=(0, 8))

        form = ttk.LabelFrame(outer, text="1. Nội dung câu chuyện", padding=14)
        form.pack(fill="both", expand=True, pady=(16, 10))
        ttk.Label(form, text="Chủ đề câu chuyện *").pack(anchor="w")
        self.topic = tk.Text(form, height=3, wrap="word", font=("Segoe UI", 10))
        self.topic.pack(fill="x", pady=(4, 10))
        ttk.Label(form, text="Ý tưởng / cốt truyện có sẵn (không bắt buộc)").pack(anchor="w")
        self.idea = tk.Text(form, height=4, wrap="word", font=("Segoe UI", 10))
        self.idea.pack(fill="x", pady=(4, 10))

        row = ttk.Frame(form)
        row.pack(fill="x")
        ttk.Label(row, text="Chế độ viết:").pack(side="left")
        self.mode = tk.StringVar(value="topic")
        ttk.Radiobutton(row, text="AI tự sáng tác từ chủ đề", variable=self.mode, value="topic").pack(side="left", padx=(10, 0))
        ttk.Radiobutton(row, text="Phát triển ý tưởng của tôi", variable=self.mode, value="idea").pack(side="left", padx=(14, 0))
        ttk.Label(row, text="Thời lượng:").pack(side="left", padx=(auto_pad := 22, 6))
        self.minutes = tk.StringVar(value="30")
        ttk.Combobox(row, textvariable=self.minutes, values=["30", "45"], state="readonly", width=6).pack(side="left")
        ttk.Label(row, text="phút").pack(side="left", padx=(5, 0))

        output_frame = ttk.LabelFrame(outer, text="2. Video đầu ra", padding=14)
        output_frame.pack(fill="x", pady=10)
        ttk.Label(output_frame, text="Định dạng: MP4  •  Độ phân giải: 1920 × 1080  •  Phụ đề tiếng Việt dạng track có thể bật/tắt").pack(anchor="w")
        folder_row = ttk.Frame(output_frame)
        folder_row.pack(fill="x", pady=(9, 0))
        self.output = tk.StringVar(value=self.settings.get("output_dir", ""))
        ttk.Entry(folder_row, textvariable=self.output).pack(side="left", fill="x", expand=True)
        ttk.Button(folder_row, text="Chọn thư mục", command=self.choose_output).pack(side="left", padx=(8, 0))

        controls = ttk.Frame(outer)
        controls.pack(fill="x", pady=(12, 4))
        self.start_button = ttk.Button(controls, text="▶  TẠO VIDEO", style="Go.TButton", command=self.start_job)
        self.start_button.pack(side="left")
        self.progress = ttk.Progressbar(controls, mode="determinate", maximum=100)
        self.progress.pack(side="left", fill="x", expand=True, padx=14)
        self.percent = ttk.Label(controls, text="0%")
        self.percent.pack(side="right")

        status_frame = ttk.LabelFrame(outer, text="3. Tiến trình", padding=12)
        status_frame.pack(fill="both", expand=True, pady=(8, 0))
        self.status = tk.Text(status_frame, height=9, state="disabled", wrap="word", font=("Consolas", 9))
        self.status.pack(fill="both", expand=True)
        ttk.Label(outer, text="Mặc định dùng AI văn bản và hình ảnh miễn phí có giới hạn (không cần API key); TTS cần Internet. Chưa tích hợp tự đăng YouTube hoặc nhạc nền tự động.", style="Sub.TLabel", wraplength=860).pack(anchor="w", pady=(10, 0))

    def log(self, message: str) -> None:
        self.status.configure(state="normal")
        self.status.insert("end", message.rstrip() + "\n")
        self.status.see("end")
        self.status.configure(state="disabled")

    def open_settings(self) -> None:
        SettingsDialog(self, self.settings)

    def choose_output(self) -> None:
        directory = filedialog.askdirectory(initialdir=self.output.get() or str(Path.home()))
        if directory:
            self.output.set(directory)
            self.settings["output_dir"] = directory
            save_settings(self.settings)

    def start_job(self) -> None:
        if self.running:
            return
        topic = self.topic.get("1.0", "end").strip()
        idea = self.idea.get("1.0", "end").strip()
        if not topic:
            messagebox.showwarning("Thiếu chủ đề", "Bạn hãy nhập chủ đề câu chuyện trước.", parent=self)
            return
        if self.mode.get() == "idea" and not idea:
            messagebox.showwarning("Thiếu ý tưởng", "Bạn đã chọn phát triển ý tưởng, hãy nhập cốt truyện/ý tưởng của mình.", parent=self)
            return
        if not self.output.get().strip():
            messagebox.showwarning("Thiếu thư mục", "Hãy chọn thư mục lưu video.", parent=self)
            return
        self.settings["output_dir"] = self.output.get().strip()
        save_settings(self.settings)
        opts = JobOptions(topic=topic, idea=idea, mode=self.mode.get(), minutes=int(self.minutes.get()),
                          output_dir=Path(self.output.get().strip()), title=safe_filename(topic)[:70])
        self.running = True
        self.start_button.configure(state="disabled")
        self.progress.configure(value=0)
        self.percent.configure(text="0%")
        self.log("=" * 56)
        self.log("Bắt đầu tạo video. Chế độ miễn phí có thể bị giới hạn tốc độ/lượt gọi; hãy giữ ứng dụng mở trong khi xử lý.")
        self.worker = threading.Thread(target=self._run_pipeline, args=(opts,), daemon=True)
        self.worker.start()

    def post(self, kind: str, payload: Any) -> None:
        self.events.put((kind, payload))

    def _poll_events(self) -> None:
        try:
            while True:
                kind, payload = self.events.get_nowait()
                if kind == "log":
                    self.log(str(payload))
                elif kind == "progress":
                    value, message = payload
                    self.progress.configure(value=value)
                    self.percent.configure(text=f"{value}%")
                    if message:
                        self.log(message)
                elif kind == "done":
                    self.running = False
                    self.start_button.configure(state="normal")
                    self.progress.configure(value=100)
                    self.percent.configure(text="100%")
                    self.log(f"HOÀN THÀNH: {payload}")
                    messagebox.showinfo("Đã tạo video", f"Video đã được xuất thành công:\n{payload}", parent=self)
                elif kind == "error":
                    self.running = False
                    self.start_button.configure(state="normal")
                    self.log("LỖI: " + str(payload))
                    messagebox.showerror("Không thể tạo video", str(payload), parent=self)
        except queue.Empty:
            pass
        self.after(150, self._poll_events)

    def _run_pipeline(self, opts: JobOptions) -> None:
        temp_path: Path | None = None
        try:
            opts.output_dir.mkdir(parents=True, exist_ok=True)
            stamp = time.strftime("%Y%m%d_%H%M%S")
            output_file = opts.output_dir / f"{opts.title}_{stamp}_1080p.mp4"
            temp_path = Path(tempfile.mkdtemp(prefix="tramke_"))
            scenes_dir = temp_path / "scenes"
            scenes_dir.mkdir()
            self.post("progress", (2, "[1/5] Đang lập dàn ý câu chuyện..."))
            scenes = make_outline(self.settings, opts.topic, opts.idea, opts.minutes, opts.mode)
            self.post("progress", (8, f"Đã lập dàn ý gồm {len(scenes)} phân cảnh."))

            texts: list[str] = []
            previous = ""
            for idx, scene in enumerate(scenes, start=1):
                self.post("log", f"Đang viết phân cảnh {idx}/{len(scenes)}: {scene['title']}")
                story = write_scene(self.settings, opts.topic, scene, previous[-1800:], idx, len(scenes), opts.minutes)
                texts.append(story)
                previous = (previous + "\n" + story)[-3000:]
                pct = 8 + int(idx / len(scenes) * 27)
                self.post("progress", (pct, f"Đã viết xong phân cảnh {idx}/{len(scenes)}."))

            ffmpeg = ffmpeg_executable()
            video_parts: list[Path] = []
            subtitle_lines: list[str] = []
            subtitle_index = 1
            total_duration = 0.0
            voice = str(self.settings.get("voice", "vi-VN-HoaiMyNeural"))
            rate = str(self.settings.get("speech_rate", "-5%")) or "-5%"
            for idx, (scene, story) in enumerate(zip(scenes, texts), start=1):
                self.post("log", f"Đang tạo ảnh và giọng đọc cho phân cảnh {idx}/{len(scenes)}...")
                image_path = scenes_dir / f"scene_{idx:02}.png"
                audio_path = scenes_dir / f"scene_{idx:02}.mp3"
                video_path = scenes_dir / f"scene_{idx:02}.mp4"
                generate_image(self.settings, scene["image_prompt"] + ". Scene: " + scene["summary"], image_path)
                make_speech(story, voice, rate, audio_path)
                duration = audio_duration(audio_path)
                render_scene(ffmpeg, image_path, audio_path, video_path, duration)
                video_parts.append(video_path)
                subtitle_index = append_scene_subtitles(subtitle_lines, story, total_duration, duration, subtitle_index)
                total_duration += duration
                pct = 35 + int(idx / len(scenes) * 55)
                self.post("progress", (pct, f"Đã xử lý xong phân cảnh {idx}/{len(scenes)}."))

            srt_path = temp_path / "subtitles_vi.srt"
            srt_path.write_text("\n".join(subtitle_lines), encoding="utf-8-sig")
            self.post("progress", (93, "Đang ghép video Full HD và phụ đề..."))
            concat_scenes(ffmpeg, video_parts, srt_path, output_file, temp_path)
            self.post("progress", (98, "Đang kiểm tra file MP4 đầu ra..."))
            if not output_file.exists() or output_file.stat().st_size < 100_000:
                raise RuntimeError("File video đầu ra không tồn tại hoặc có dung lượng bất thường.")
            self.post("done", str(output_file))
        except Exception as exc:
            self.post("error", str(exc))
        finally:
            if temp_path and temp_path.exists():
                try:
                    shutil.rmtree(temp_path, ignore_errors=True)
                except Exception:
                    pass


def safe_filename(text: str) -> str:
    text = re.sub(r"[<>:\"/\\|?*]+", "_", text)
    text = re.sub(r"\s+", "_", text.strip())
    text = text.strip("._")
    return text or "Truyen_Audio"


def main() -> None:
    MainWindow().mainloop()


if __name__ == "__main__":
    main()
