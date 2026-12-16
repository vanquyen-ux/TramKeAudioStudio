from __future__ import annotations

import asyncio
import hashlib
import io
import base64
import json
import os
import queue
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import wave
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
APP_VERSION = "0.6.1"


def app_data_dir() -> Path:
    root = os.getenv("APPDATA") or str(Path.home() / ".config")
    path = Path(root) / "TramKeAudioStudio"
    path.mkdir(parents=True, exist_ok=True)
    return path


def app_root() -> Path:
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent



PIPER_VOICE_KEY = "vi_VN-vais1000-medium"
PIPER_ENGINE_ID = "piper_vi_VN_vais1000_medium_v1"
PIPER_VOICE_BASE_URL = (
    "https://huggingface.co/rhasspy/piper-voices/resolve/main/"
    "vi/vi_VN/vais1000/medium/"
)
PIPER_VOICE_MODEL = "vi_VN-vais1000-medium.onnx"
PIPER_VOICE_CONFIG = "vi_VN-vais1000-medium.onnx.json"
PIPER_VOICE_FILES = {
    PIPER_VOICE_MODEL: {
        "size": 63_201_294,
        "md5": "5e42428c4f6131f75557cf156c9c1526",
    },
    PIPER_VOICE_CONFIG: {
        "size": 6_979,
        "md5": "5fd6b9a5116abc0ceeccef1140a222b5",
    },
}
_PIPER_VOICE_INSTANCE: Any = None
_PIPER_VOICE_LOCK = threading.Lock()

LOCAL_MODEL_REPO = "Qwen/Qwen3-4B-GGUF"
LOCAL_MODEL_FILENAME = "Qwen3-4B-Q4_K_M.gguf"
LOCAL_MODEL_URL = "https://huggingface.co/Qwen/Qwen3-4B-GGUF/resolve/main/Qwen3-4B-Q4_K_M.gguf"
LOCAL_MODEL_SIZE_HINT = 2_497_280_256
LOCAL_MODEL_SHA256 = "7485fe6f11af29433bc51cab58009521f205840f5b4ae3a32fa7f92e8534fdf5"
LLAMA_CPP_RELEASE = "b13327"
_LOCAL_SERVER_PROCESS: subprocess.Popen | None = None
_LOCAL_SERVER_PORT: int | None = None
_LOCAL_SERVER_LOCK = threading.Lock()
_LOCAL_SERVER_LOG: Any = None


def local_model_path() -> Path:
    model_dir = app_data_dir() / "models"
    model_dir.mkdir(parents=True, exist_ok=True)
    return model_dir / LOCAL_MODEL_FILENAME


def load_settings() -> dict[str, Any]:
    defaults: dict[str, Any] = {
        "output_dir": str(Path.home() / "Videos" / "TramKeAudioStudio"),
        "voice": PIPER_VOICE_KEY,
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

    changed = False
    for old_key in (
        "text_api_base", "text_model", "text_api_key",
        "image_api_base", "image_model", "image_api_key",
    ):
        if old_key in defaults:
            defaults.pop(old_key, None)
            changed = True
    defaults["output_dir"] = str(defaults.get("output_dir") or Path.home() / "Videos" / "TramKeAudioStudio")
    current_voice = str(defaults.get("voice") or "")
    if current_voice in ("vi-VN-HoaiMyNeural", "vi-VN-NamMinhNeural", PIPER_VOICE_KEY, ""):
        defaults["voice"] = PIPER_VOICE_KEY
        if current_voice != PIPER_VOICE_KEY:
            changed = True
    else:
        defaults["voice"] = PIPER_VOICE_KEY
        changed = True
    defaults["speech_rate"] = str(defaults.get("speech_rate") or "-5%")
    if changed:
        try:
            save_settings(defaults)
        except Exception:
            pass
    Path(defaults["output_dir"]).mkdir(parents=True, exist_ok=True)
    return defaults


def save_settings(settings: dict[str, Any]) -> None:
    clean = dict(settings)
    for old_key in (
        "text_api_base", "text_model", "text_api_key",
        "image_api_base", "image_model", "image_api_key",
    ):
        clean.pop(old_key, None)
    path = app_data_dir() / "settings.json"
    path.write_text(json.dumps(clean, ensure_ascii=False, indent=2), encoding="utf-8")


def download_local_model(progress_callback: Any = None) -> Path:
    """Download the public Qwen GGUF once; resume partial downloads."""
    target = local_model_path()
    if target.exists():
        try:
            with target.open("rb") as stream:
                header = stream.read(4)
            if target.stat().st_size > 2_000_000_000 and header == b"GGUF":
                digest = hashlib.sha256()
                with target.open("rb") as model_stream:
                    for chunk in iter(lambda: model_stream.read(8 * 1024 * 1024), b""):
                        digest.update(chunk)
                if digest.hexdigest().lower() == LOCAL_MODEL_SHA256:
                    return target
        except OSError:
            pass
        target.unlink(missing_ok=True)

    if shutil.disk_usage(target.parent).free < 3_200_000_000:
        raise RuntimeError(
            "Ổ đĩa chứa AppData cần còn trống ít nhất khoảng 3,2 GB để tải mô hình AI cục bộ (tệp khoảng 2,5 GB). "
            "Hãy giải phóng dung lượng rồi thử lại."
        )

    partial = target.with_suffix(target.suffix + ".part")
    offset = partial.stat().st_size if partial.exists() else 0
    headers = {
        "User-Agent": "TramKeAudioStudio/0.6.0 (local model downloader)",
        "Accept": "application/octet-stream",
    }
    if offset:
        headers["Range"] = f"bytes={offset}-"
    request = urllib.request.Request(LOCAL_MODEL_URL, headers=headers)
    try:
        with urllib.request.urlopen(request, timeout=120) as response:
            status = getattr(response, "status", response.getcode())
            mode = "ab" if offset and status == 206 else "wb"
            downloaded = offset if mode == "ab" else 0
            content_length = response.headers.get("Content-Length")
            total = int(content_length) + downloaded if content_length and content_length.isdigit() else LOCAL_MODEL_SIZE_HINT
            last_reported = -1
            with partial.open(mode) as stream:
                while True:
                    chunk = response.read(1024 * 1024)
                    if not chunk:
                        break
                    stream.write(chunk)
                    downloaded += len(chunk)
                    if progress_callback and total > 0:
                        percent = min(99, int(downloaded * 100 / total))
                        if percent != last_reported:
                            progress_callback(percent, downloaded, total)
                            last_reported = percent
                stream.flush()
                os.fsync(stream.fileno())
    except Exception as exc:
        raise RuntimeError(
            "Không tải được mô hình AI Qwen3. Phần đã tải được giữ lại để lần sau tiếp tục. "
            f"Kiểm tra Internet rồi thử lại. Chi tiết: {exc}"
        ) from exc

    size = partial.stat().st_size if partial.exists() else 0
    try:
        with partial.open("rb") as stream:
            header = stream.read(4)
    except OSError:
        header = b""
    if size < 2_000_000_000 or header != b"GGUF":
        raise RuntimeError(
            "Tệp mô hình tải về chưa hoàn chỉnh hoặc không đúng định dạng GGUF. "
            "Ứng dụng giữ lại phần tải dở để có thể thử tiếp."
        )
    # Verify the exact official model file before it is loaded by the local runtime.
    digest = hashlib.sha256()
    with partial.open("rb") as model_stream:
        for chunk in iter(lambda: model_stream.read(8 * 1024 * 1024), b""):
            digest.update(chunk)
    if digest.hexdigest().lower() != LOCAL_MODEL_SHA256:
        partial.unlink(missing_ok=True)
        raise RuntimeError(
            "Mã kiểm tra SHA-256 của mô hình không khớp với tệp chính thức. "
            "Ứng dụng đã loại bỏ tệp lỗi; hãy thử tải lại khi mạng ổn định."
        )
    partial.replace(target)
    if progress_callback:
        progress_callback(100, size, size)
    return target


def find_llama_server() -> Path:
    root = app_root() / "llama"
    for candidate in (root / "llama-server.exe", app_root() / "llama-server.exe"):
        if candidate.is_file():
            return candidate
    if root.exists():
        for candidate in root.rglob("llama-server.exe"):
            if candidate.is_file():
                return candidate
    raise RuntimeError("Bản Portable thiếu llama-server.exe. Hãy tải lại bộ Portable 0.6 đầy đủ.")


def _free_local_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


def ensure_local_llm_server(model_path: Path, progress_callback: Any = None) -> int:
    """Start a private CPU-only llama.cpp server bound only to localhost."""
    global _LOCAL_SERVER_PROCESS, _LOCAL_SERVER_PORT, _LOCAL_SERVER_LOG
    with _LOCAL_SERVER_LOCK:
        if _LOCAL_SERVER_PROCESS is not None and _LOCAL_SERVER_PROCESS.poll() is None and _LOCAL_SERVER_PORT:
            try:
                with urllib.request.urlopen(
                    f"http://127.0.0.1:{_LOCAL_SERVER_PORT}/health", timeout=2
                ) as response:
                    if response.status == 200:
                        return _LOCAL_SERVER_PORT
            except Exception:
                pass

        executable = find_llama_server()
        port = _free_local_port()
        threads = max(2, min(8, os.cpu_count() or 4))
        log_path = app_data_dir() / "llama-server.log"
        if _LOCAL_SERVER_LOG:
            try:
                _LOCAL_SERVER_LOG.close()
            except Exception:
                pass
        _LOCAL_SERVER_LOG = log_path.open("a", encoding="utf-8", errors="replace")
        command = [
            str(executable), "--model", str(model_path),
            "--host", "127.0.0.1", "--port", str(port),
            "--ctx-size", "4096", "--threads", str(threads),
            "--n-gpu-layers", "0",
        ]
        try:
            _LOCAL_SERVER_PROCESS = subprocess.Popen(
                command,
                cwd=str(executable.parent),
                stdin=subprocess.DEVNULL,
                stdout=_LOCAL_SERVER_LOG,
                stderr=subprocess.STDOUT,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            )
        except Exception as exc:
            raise RuntimeError(f"Không khởi động được AI cục bộ: {exc}") from exc
        _LOCAL_SERVER_PORT = port

        deadline = time.time() + 240
        last_note = 0.0
        while time.time() < deadline:
            if _LOCAL_SERVER_PROCESS.poll() is not None:
                try:
                    tail = log_path.read_text(encoding="utf-8", errors="replace")[-1800:]
                except Exception:
                    tail = ""
                raise RuntimeError(
                    "AI cục bộ không khởi động được. Kiểm tra file llama-server.log trong AppData.\n" + tail
                )
            try:
                with urllib.request.urlopen(f"http://127.0.0.1:{port}/health", timeout=2) as response:
                    if response.status == 200:
                        if progress_callback:
                            progress_callback("AI cục bộ đã sẵn sàng.")
                        return port
            except Exception:
                pass
            if progress_callback and time.time() - last_note > 10:
                progress_callback("Đang nạp mô hình AI vào bộ nhớ máy tính...")
                last_note = time.time()
            time.sleep(1)
        raise RuntimeError(
            "Mô hình AI mất quá nhiều thời gian để khởi động. "
            "Bạn có thể thử lại; bản nháp câu chuyện vẫn được lưu."
        )


def stop_local_llm_server() -> None:
    global _LOCAL_SERVER_PROCESS, _LOCAL_SERVER_PORT, _LOCAL_SERVER_LOG
    with _LOCAL_SERVER_LOCK:
        process = _LOCAL_SERVER_PROCESS
        _LOCAL_SERVER_PROCESS = None
        _LOCAL_SERVER_PORT = None
        if process is not None and process.poll() is None:
            try:
                process.terminate()
                process.wait(timeout=5)
            except Exception:
                try:
                    process.kill()
                except Exception:
                    pass
        if _LOCAL_SERVER_LOG:
            try:
                _LOCAL_SERVER_LOG.close()
            except Exception:
                pass
            _LOCAL_SERVER_LOG = None


PROJECT_VERSION = 1


def save_project_manifest(project_dir: Path, project: dict[str, Any]) -> Path:
    """Persist project state atomically so interrupted jobs can be resumed."""
    project_dir.mkdir(parents=True, exist_ok=True)
    project["updated_at"] = time.strftime("%Y-%m-%d %H:%M:%S")
    manifest = project_dir / "project.json"
    temporary = project_dir / "project.json.tmp"
    temporary.write_text(json.dumps(project, ensure_ascii=False, indent=2), encoding="utf-8")
    temporary.replace(manifest)
    return manifest


def load_project_manifest(manifest_path: Path) -> dict[str, Any]:
    try:
        project = json.loads(manifest_path.read_text(encoding="utf-8"))
    except Exception as exc:
        raise RuntimeError(f"Không đọc được dự án {manifest_path}: {exc}") from exc
    if not isinstance(project, dict) or project.get("project_version") != PROJECT_VERSION:
        raise RuntimeError("File dự án không hợp lệ hoặc thuộc phiên bản không được hỗ trợ.")
    if not isinstance(project.get("options"), dict) or not isinstance(project.get("scenes", []), list):
        raise RuntimeError("File dự án bị thiếu thông tin cần thiết.")
    return project


def project_asset(project_dir: Path, relative_path: str) -> Path:
    """Resolve a project-relative asset path and prevent paths escaping the project."""
    root = project_dir.resolve()
    target = (root / relative_path).resolve()
    if target != root and root not in target.parents:
        raise RuntimeError("Đường dẫn tài nguyên trong dự án không an toàn.")
    target.parent.mkdir(parents=True, exist_ok=True)
    return target


def file_is_ready(path: Path, minimum_size: int = 1024) -> bool:
    return path.is_file() and path.stat().st_size >= minimum_size


def http_json(url: str, payload: dict[str, Any], api_key: str = "", timeout: int = 900) -> dict[str, Any]:
    data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    headers = {"Content-Type": "application/json", "Accept": "application/json"}
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"
    request = urllib.request.Request(url, data=data, headers=headers, method="POST")
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            raw = response.read()
    except urllib.error.HTTPError as exc:
        detail = exc.read(1600).decode("utf-8", errors="replace")
        raise RuntimeError(f"AI cục bộ trả lỗi HTTP {exc.code}: {detail}") from exc
    except urllib.error.URLError as exc:
        raise RuntimeError(f"Không kết nối được AI cục bộ: {exc.reason}") from exc
    try:
        return json.loads(raw.decode("utf-8"))
    except Exception as exc:
        raise RuntimeError("AI cục bộ trả về dữ liệu JSON không hợp lệ.") from exc


def chat_completion(settings: dict[str, Any], messages: list[dict[str, str]], max_tokens: int = 3500) -> str:
    model_path = local_model_path()
    if not model_path.is_file() or model_path.stat().st_size < 2_000_000_000:
        raise RuntimeError(
            "Chưa có mô hình AI cục bộ. Hãy nhấn TẠO VIDEO để ứng dụng tự tải mô hình Qwen3 (khoảng 2,5 GB)."
        )
    port = ensure_local_llm_server(model_path)
    payload = {
        "model": "Qwen3-4B",
        "messages": messages,
        "temperature": 0.7,
        "top_p": 0.8,
        "max_tokens": max_tokens,
        "stream": False,
        "chat_template_kwargs": {"enable_thinking": False},
    }
    result = http_json(f"http://127.0.0.1:{port}/v1/chat/completions", payload, "", timeout=900)
    try:
        content = result["choices"][0]["message"]["content"]
    except Exception as exc:
        raise RuntimeError("AI cục bộ không trả về nội dung choices[0].message.content.") from exc
    if isinstance(content, list):
        content = "\n".join(str(item.get("text", "")) for item in content if isinstance(item, dict))
    content = re.sub(r"<think>.*?</think>", "", str(content), flags=re.DOTALL).strip()
    if not content:
        raise RuntimeError("AI cục bộ trả về nội dung rỗng.")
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
{{"scenes":[{{"title":"...","summary":"Tóm tắt diễn biến 2-3 câu","image_prompt":"A short English search phrase for a relevant landscape, place, building, object or environment photo; avoid identifiable people"}}]}}
"title" và "summary" viết bằng tiếng Việt. "image_prompt" là cụm từ tìm ảnh ngắn bằng tiếng Anh, không phải prompt tạo ảnh AI. Không tạo nội dung cổ súy hành vi nguy hiểm."""
    result = extract_json(chat_completion(settings, [{"role": "user", "content": prompt}], 1800))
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
    return chat_completion(settings, [{"role": "user", "content": prompt}], 1500)


def is_free_image_license(license_name: str) -> bool:
    value = str(license_name or "").strip().lower()
    return "public domain" in value or "cc0" in value or value == "pd"


def commons_search_download(prompt: str, target: Path) -> dict[str, str] | None:
    """Find a public-domain or CC0 bitmap on Wikimedia Commons without an API key."""
    query = re.sub(r"[^A-Za-z0-9À-ỹ\s-]", " ", str(prompt or ""))
    query = re.sub(r"\s+", " ", query).strip()[:180]
    if not query:
        return None
    parameters = {
        "action": "query",
        "generator": "search",
        "gsrsearch": query,
        "gsrnamespace": "6",
        "gsrlimit": "20",
        "prop": "imageinfo",
        "iiprop": "url|extmetadata",
        "iiurlwidth": "1400",
        "format": "json",
        "formatversion": "2",
    }
    api = "https://commons.wikimedia.org/w/api.php?" + urllib.parse.urlencode(parameters)
    request = urllib.request.Request(
        api,
        headers={
            "User-Agent": "TramKeAudioStudio/0.6.0 (Wikimedia Commons public-domain image lookup)",
            "Accept": "application/json",
        },
    )
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            data = json.loads(response.read().decode("utf-8"))
    except Exception:
        return None

    pages = data.get("query", {}).get("pages", [])
    if isinstance(pages, dict):
        pages = list(pages.values())
    for page in pages:
        info_list = page.get("imageinfo") or []
        if not info_list:
            continue
        info = info_list[0]
        mime = str(info.get("thumbmime") or info.get("mime") or "").lower()
        if not mime.startswith("image/") or "svg" in mime or "gif" in mime:
            continue
        metadata = info.get("extmetadata") or {}
        license_name = str((metadata.get("LicenseShortName") or {}).get("value", ""))
        if not is_free_image_license(license_name):
            continue
        image_url = info.get("thumburl") or info.get("url")
        if not image_url:
            continue
        try:
            image_request = urllib.request.Request(
                image_url,
                headers={"User-Agent": "TramKeAudioStudio/0.6.0", "Accept": "image/*"},
            )
            with urllib.request.urlopen(image_request, timeout=45) as image_response:
                raw = image_response.read(20 * 1024 * 1024 + 1)
            if not raw or len(raw) > 20 * 1024 * 1024:
                continue
            from PIL import Image, ImageOps
            with Image.open(io.BytesIO(raw)) as source:
                picture = ImageOps.fit(
                    source.convert("RGB"),
                    (1280, 720),
                    method=Image.Resampling.LANCZOS,
                )
                picture.save(target, format="PNG", optimize=True)
            return {
                "source": "Wikimedia Commons",
                "title": str(page.get("title", "")),
                "license": license_name,
                "url": str(info.get("descriptionurl") or ""),
                "author": str((metadata.get("Artist") or {}).get("value", "")),
            }
        except Exception:
            continue
    return None


def make_procedural_illustration(prompt: str, target: Path) -> dict[str, str]:
    """Create an original scenic illustration if Commons has no suitable PD/CC0 result."""
    from PIL import Image, ImageDraw
    digest = hashlib.sha256(str(prompt).encode("utf-8", errors="ignore")).digest()
    palettes = [
        ((24, 42, 74), (236, 164, 107), (27, 45, 64), (53, 93, 91)),
        ((20, 53, 75), (157, 205, 207), (33, 73, 82), (89, 133, 112)),
        ((36, 38, 65), (216, 175, 132), (41, 49, 72), (98, 79, 91)),
        ((54, 72, 82), (214, 207, 164), (43, 64, 68), (106, 122, 92)),
    ]
    top, horizon, far_color, near_color = palettes[digest[0] % len(palettes)]
    width, height = 1280, 720
    image = Image.new("RGB", (width, height))
    draw = ImageDraw.Draw(image)
    for y in range(height):
        t = y / max(1, height - 1)
        color = tuple(int(top[i] * (1 - t) + horizon[i] * t) for i in range(3))
        draw.line((0, y, width, y), fill=color)
    sun_x = 880 + (digest[1] % 220)
    sun_y = 180 + (digest[2] % 150)
    sun_r = 50 + (digest[3] % 35)
    draw.ellipse((sun_x - sun_r, sun_y - sun_r, sun_x + sun_r, sun_y + sun_r), fill=(238, 214, 167))
    draw.polygon(
        [(0, 470), (180, 290 + digest[4] % 90), (390, 470), (620, 260 + digest[5] % 110),
         (880, 470), (1080, 310 + digest[6] % 80), (1280, 470), (1280, 720), (0, 720)],
        fill=far_color,
    )
    draw.polygon(
        [(0, 550), (210, 430), (420, 565), (650, 410), (920, 570), (1120, 440), (1280, 560),
         (1280, 720), (0, 720)],
        fill=near_color,
    )
    house_x = 120 + digest[7] % 780
    house_y = 500 + digest[8] % 70
    house_w = 110 + digest[9] % 55
    house_h = 80 + digest[10] % 35
    draw.rectangle((house_x, house_y, house_x + house_w, house_y + house_h), fill=(33, 40, 47))
    draw.polygon(
        [(house_x - 18, house_y + 8), (house_x + house_w // 2, house_y - 55),
         (house_x + house_w + 18, house_y + 8)],
        fill=(38, 42, 49),
    )
    for wx in (house_x + 22, house_x + house_w - 40):
        draw.rectangle((wx, house_y + 24, wx + 18, house_y + 48), fill=(238, 202, 142))
    target.parent.mkdir(parents=True, exist_ok=True)
    image.save(target, format="PNG", optimize=True)
    return {
        "source": "Original procedural illustration",
        "title": "Tranh phong cảnh do Trạm Kể Audio Studio tạo",
        "license": "Original artwork generated locally by the app",
        "url": "",
        "author": "Trạm Kể Audio Studio",
    }


def generate_image(settings: dict[str, Any], prompt: str, target: Path) -> dict[str, str]:
    target.parent.mkdir(parents=True, exist_ok=True)
    result = commons_search_download(prompt, target)
    if result:
        return result
    return make_procedural_illustration(prompt, target)




def piper_voice_dir() -> Path:
    path = app_data_dir() / "voices" / PIPER_VOICE_KEY
    path.mkdir(parents=True, exist_ok=True)
    return path


def _file_md5(path: Path) -> str:
    digest = hashlib.md5()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(4 * 1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _download_piper_voice_file(filename: str, metadata: dict[str, Any], target: Path) -> Path:
    expected_size = int(metadata["size"])
    expected_md5 = str(metadata["md5"]).lower()
    if target.is_file() and target.stat().st_size == expected_size:
        if _file_md5(target).lower() == expected_md5:
            return target
        target.unlink(missing_ok=True)

    partial = target.with_suffix(target.suffix + ".part")
    offset = partial.stat().st_size if partial.exists() else 0
    headers = {
        "User-Agent": "TramKeAudioStudio/0.6.1 (offline Piper voice setup)",
        "Accept": "application/octet-stream",
    }
    if offset:
        headers["Range"] = f"bytes={offset}-"
    request = urllib.request.Request(PIPER_VOICE_BASE_URL + filename, headers=headers)
    try:
        with urllib.request.urlopen(request, timeout=90) as response:
            status = getattr(response, "status", response.getcode())
            mode = "ab" if offset and status == 206 else "wb"
            with partial.open(mode) as stream:
                while True:
                    chunk = response.read(1024 * 1024)
                    if not chunk:
                        break
                    stream.write(chunk)
                stream.flush()
                os.fsync(stream.fileno())
    except Exception as exc:
        raise RuntimeError(
            f"Không tải được tệp giọng đọc ngoại tuyến {filename}. "
            "Phần đã tải được giữ lại; hãy kiểm tra Internet rồi thử tiếp. "
            f"Chi tiết: {exc}"
        ) from exc

    if not partial.exists() or partial.stat().st_size != expected_size:
        raise RuntimeError(
            f"Tệp giọng đọc {filename} chưa tải đủ dung lượng. "
            "Ứng dụng giữ lại dữ liệu tải dở để có thể tiếp tục."
        )
    if _file_md5(partial).lower() != expected_md5:
        partial.unlink(missing_ok=True)
        raise RuntimeError(
            f"Mã kiểm tra của tệp giọng đọc {filename} không khớp. "
            "Ứng dụng đã xóa tệp hỏng; hãy thử tải lại."
        )
    partial.replace(target)
    return target


def ensure_piper_voice(progress_callback: Any = None) -> Path:
    voice_dir = piper_voice_dir()
    model_path = voice_dir / PIPER_VOICE_MODEL
    config_path = voice_dir / PIPER_VOICE_CONFIG
    for filename, target in (
        (PIPER_VOICE_MODEL, model_path),
        (PIPER_VOICE_CONFIG, config_path),
    ):
        metadata = PIPER_VOICE_FILES[filename]
        if progress_callback:
            progress_callback(f"Kiểm tra giọng đọc ngoại tuyến: {filename}")
        _download_piper_voice_file(filename, metadata, target)
    return model_path


def piper_length_scale(rate: str) -> float:
    """Translate a familiar percentage rate to Piper's length_scale."""
    match = re.fullmatch(r"\s*([+-]?\d+(?:\.\d+)?)%\s*", str(rate or "0%"))
    percent = float(match.group(1)) if match else 0.0
    scale = 100.0 / max(50.0, min(150.0, 100.0 + percent))
    return max(0.67, min(1.5, scale))


def make_speech(text: str, voice: str, rate: str, path: Path) -> None:
    """Create Vietnamese speech offline with the local Piper neural voice."""
    global _PIPER_VOICE_INSTANCE
    if not str(text).strip():
        raise RuntimeError("Không có nội dung để tạo giọng đọc.")
    try:
        from piper_tts import PiperVoice, SynthesisConfig
    except Exception as exc:
        raise RuntimeError(
            "Thiếu thư viện Piper TTS trong bộ Portable. Hãy tải lại bản 0.6.1 đầy đủ."
        ) from exc

    with _PIPER_VOICE_LOCK:
        if _PIPER_VOICE_INSTANCE is None:
            model_path = ensure_piper_voice()
            try:
                _PIPER_VOICE_INSTANCE = PiperVoice.load(str(model_path))
            except Exception as exc:
                raise RuntimeError(f"Không nạp được mô hình giọng đọc Piper tiếng Việt: {exc}") from exc
        piper_voice = _PIPER_VOICE_INSTANCE

    path.parent.mkdir(parents=True, exist_ok=True)
    temporary_wav = path.with_name(path.stem + ".piper_tmp.wav")
    try:
        config = SynthesisConfig(
            length_scale=piper_length_scale(rate),
            sentence_silence=0.28,
        )
        with wave.open(str(temporary_wav), "wb") as wav_file:
            piper_voice.synthesize_wav(str(text), wav_file, syn_config=config)

        # Keep the established per-scene MP3 format so projects from 0.6 remain resumable.
        ffmpeg = ffmpeg_executable()
        run_ffmpeg(
            [
                ffmpeg, "-y", "-hide_banner", "-loglevel", "error",
                "-i", str(temporary_wav),
                "-vn", "-codec:a", "libmp3lame", "-b:a", "128k",
                str(path),
            ],
            f"Mã hóa giọng đọc {path.name}",
        )
        if not file_is_ready(path, 1_000):
            raise RuntimeError("Piper không tạo được file giọng đọc MP3 hợp lệ.")
    except Exception:
        path.unlink(missing_ok=True)
        raise
    finally:
        temporary_wav.unlink(missing_ok=True)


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
        self.title("Cài đặt Trạm Kể Audio Studio")
        self.geometry("650x500")
        self.minsize(600, 450)
        self.transient(parent)
        self.grab_set()
        self.settings = settings
        self.vars: dict[str, tk.StringVar] = {}

        body = ttk.Frame(self, padding=18)
        body.pack(fill="both", expand=True)
        ttk.Label(body, text="AI viết truyện chạy trực tiếp trên máy", font=("Segoe UI", 13, "bold")).pack(anchor="w")
        ttk.Label(
            body,
            text=(
                "Mô hình Qwen3-4B (GGUF Q4_K_M, khoảng 2,5 GB) được tải tự động trong lần tạo video đầu tiên. "
                "Sau khi tải xong, AI viết truyện chạy cục bộ bằng CPU, không gửi nội dung truyện lên dịch vụ AI và không cần API key."
            ),
            wraplength=600,
        ).pack(anchor="w", pady=(6, 12))
        ttk.Label(body, text="Ảnh minh họa không cần khóa API", font=("Segoe UI", 12, "bold")).pack(anchor="w")
        ttk.Label(
            body,
            text=(
                "Ứng dụng ưu tiên ảnh Public Domain/CC0 từ Wikimedia Commons. Nếu không tìm thấy ảnh phù hợp, "
                "ứng dụng tự tạo tranh phong cảnh đơn giản ngay trên máy. Không gọi dịch vụ tạo ảnh AI trực tuyến."
            ),
            wraplength=600,
        ).pack(anchor="w", pady=(6, 12))
        ttk.Label(body, text="Giọng đọc", font=("Segoe UI", 12, "bold")).pack(anchor="w", pady=(4, 4))
        voice_frame = ttk.Frame(body)
        voice_frame.pack(fill="x", pady=4)
        ttk.Label(voice_frame, text="Giọng đọc tiếng Việt").pack(side="left")
        self.vars["voice"] = tk.StringVar(value=settings.get("voice", PIPER_VOICE_KEY))
        ttk.Combobox(
            voice_frame,
            textvariable=self.vars["voice"],
            state="readonly",
            values=[PIPER_VOICE_KEY],
            width=28,
        ).pack(side="right")
        frame = ttk.Frame(body)
        frame.pack(fill="x", pady=4)
        ttk.Label(frame, text="Tốc độ đọc (ví dụ -5%, +0%, +5%)").pack(anchor="w")
        self.vars["speech_rate"] = tk.StringVar(value=str(settings.get("speech_rate", "-5%")))
        ttk.Entry(frame, textvariable=self.vars["speech_rate"]).pack(fill="x", pady=(3, 0))
        ttk.Label(
            body,
            text=(
                "Yêu cầu máy tính: khoảng 3,2 GB dung lượng trống ở ổ chứa AppData để tải mô hình lần đầu; "
                "RAM 20 GB phù hợp với bản 4B lượng tử hóa nhưng tốc độ phụ thuộc CPU. Internet cần cho lần tải mô hình, "
                "tìm ảnh Commons. Giọng đọc Piper sau khi tải xong chạy hoàn toàn ngoại tuyến. Không có API key hoặc phí API."
            ),
            wraplength=600,
            foreground="#6b5b35",
        ).pack(anchor="w", pady=(14, 8))
        buttons = ttk.Frame(body)
        buttons.pack(fill="x", pady=(10, 0))
        ttk.Button(buttons, text="Đóng", command=self.destroy).pack(side="right")
        ttk.Button(buttons, text="Lưu cài đặt", command=self.save).pack(side="right", padx=(0, 8))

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
        self.current_project: Path | None = None
        self._build_ui()
        self.protocol("WM_DELETE_WINDOW", self.on_close)
        self.after(150, self._poll_events)

    def on_close(self) -> None:
        if self.running:
            close_now = messagebox.askyesno(
                "Đang tạo video",
                "Ứng dụng đang làm việc. Dự án đã được lưu theo từng bước. Bạn có muốn đóng ứng dụng không?",
                parent=self,
            )
            if not close_now:
                return
        stop_local_llm_server()
        self.destroy()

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
        ttk.Label(header, text="AI Storytelling & Video Creator  •  Portable 0.6.1 – giọng đọc Piper ngoại tuyến", style="Sub.TLabel").pack(anchor="w", pady=(3, 0))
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
        self.start_button = ttk.Button(controls, text="▶  TẠO VIDEO MỚI", style="Go.TButton", command=self.start_job)
        self.start_button.pack(side="left")
        ttk.Button(controls, text="Mở dự án đã lưu", command=self.open_project).pack(side="left", padx=(8, 0))
        ttk.Button(controls, text="Dự án mới", command=self.new_project).pack(side="left", padx=(8, 0))
        self.progress = ttk.Progressbar(controls, mode="determinate", maximum=100)
        self.progress.pack(side="left", fill="x", expand=True, padx=14)
        self.percent = ttk.Label(controls, text="0%")
        self.percent.pack(side="right")
        self.project_status = tk.StringVar(value="Chưa mở dự án đã lưu.")
        ttk.Label(outer, textvariable=self.project_status, style="Sub.TLabel", wraplength=860).pack(anchor="w", pady=(3, 0))

        status_frame = ttk.LabelFrame(outer, text="3. Tiến trình", padding=12)
        status_frame.pack(fill="both", expand=True, pady=(8, 0))
        self.status = tk.Text(status_frame, height=9, state="disabled", wrap="word", font=("Consolas", 9))
        self.status.pack(fill="both", expand=True)
        ttk.Label(outer, text="Viết truyện và giọng đọc bằng AI cục bộ; ảnh Public Domain/CC0 hoặc tranh tự tạo; không cần API key. Internet cần cho tải mô hình lần đầu và tìm ảnh. Chưa có nhạc nền tự động hoặc upload YouTube.", style="Sub.TLabel", wraplength=860).pack(anchor="w", pady=(10, 0))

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

    def open_project(self) -> None:
        if self.running:
            return
        initial = app_data_dir() / "Projects"
        if not initial.exists():
            initial = app_data_dir()
        selected = filedialog.askopenfilename(
            parent=self,
            title="Chọn file project.json của dự án cần tiếp tục",
            initialdir=str(initial),
            filetypes=[("Trạm Kể project", "project.json"), ("JSON", "*.json"), ("Tất cả", "*.*")],
        )
        if not selected:
            return
        try:
            manifest_path = Path(selected)
            project = load_project_manifest(manifest_path)
            options = project["options"]
            self.topic.delete("1.0", "end")
            self.topic.insert("1.0", str(options.get("topic", "")))
            self.idea.delete("1.0", "end")
            self.idea.insert("1.0", str(options.get("idea", "")))
            self.mode.set(str(options.get("mode", "topic")))
            self.minutes.set(str(options.get("minutes", 30)))
            output_dir = str(options.get("output_dir") or self.output.get())
            if output_dir:
                self.output.set(output_dir)
            self.current_project = manifest_path.parent
            self.start_button.configure(text="▶  TIẾP TỤC DỰ ÁN")
            completed = sum(
                1 for scene in project.get("scenes", [])
                if file_is_ready(project_asset(self.current_project, scene.get("video_file", "")), 10000)
            )
            total = len(project.get("scenes", []))
            self.project_status.set(f"Đang mở: {self.current_project}  |  Đã dựng {completed}/{total} phân cảnh")
            self.log(f"Đã mở dự án: {self.current_project}")
            messagebox.showinfo("Đã mở dự án", f"Đã tải dự án. Nhấn 'TIẾP TỤC DỰ ÁN' để làm tiếp.\n\n{self.current_project}", parent=self)
        except Exception as exc:
            messagebox.showerror("Không mở được dự án", str(exc), parent=self)

    def new_project(self) -> None:
        if self.running:
            return
        self.current_project = None
        self.start_button.configure(text="▶  TẠO VIDEO MỚI")
        self.project_status.set("Chế độ tạo dự án mới. Dự án cũ vẫn được giữ nguyên.")
        self.log("Đã chuyển sang chế độ tạo dự án mới; các dự án cũ không bị xóa.")

    def start_job(self) -> None:
        if self.running:
            return

        resume_path = self.current_project
        if resume_path is not None:
            try:
                project = load_project_manifest(resume_path / "project.json")
                saved = project["options"]
                topic = str(saved.get("topic", ""))
                idea = str(saved.get("idea", ""))
                mode = str(saved.get("mode", "topic"))
                minutes = int(saved.get("minutes", 30))
                output_dir = Path(str(saved.get("output_dir") or self.output.get()))
                title = str(saved.get("title") or safe_filename(topic)[:70])
                opts = JobOptions(topic=topic, idea=idea, mode=mode, minutes=minutes, output_dir=output_dir, title=title)
            except Exception as exc:
                messagebox.showerror("Không tiếp tục được dự án", str(exc), parent=self)
                return
        else:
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
        action = "Tiếp tục dự án đã lưu" if resume_path else "Bắt đầu tạo dự án mới"
        self.log(action + ". Ứng dụng sẽ lưu nội dung và tiến độ sau từng bước.")
        self.worker = threading.Thread(target=self._run_pipeline, args=(opts, resume_path), daemon=True)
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
                elif kind == "project":
                    self.current_project = Path(str(payload))
                    self.start_button.configure(text="▶  TIẾP TỤC DỰ ÁN")
                    self.project_status.set(f"Dự án đang làm: {self.current_project}")
                elif kind == "done":
                    self.running = False
                    self.current_project = None
                    self.start_button.configure(state="normal", text="▶  TẠO VIDEO MỚI")
                    self.progress.configure(value=100)
                    self.percent.configure(text="100%")
                    self.project_status.set("Đã hoàn thành. Chỉ giữ lại video MP4 trong thư mục đầu ra.")
                    self.log(f"HOÀN THÀNH: {payload}")
                    messagebox.showinfo("Đã tạo video", f"Video đã được xuất thành công:\n{payload}\n\nChỉ giữ lại file MP4 cuối cùng trong thư mục đầu ra.", parent=self)
                elif kind == "error":
                    self.running = False
                    self.start_button.configure(state="normal", text="▶  TIẾP TỤC DỰ ÁN" if self.current_project else "▶  TẠO VIDEO MỚI")
                    self.log("LỖI: " + str(payload))
                    self.project_status.set(f"Dự án đã được giữ lại để tiếp tục: {self.current_project}")
                    messagebox.showerror("Tạm dừng tạo video", str(payload), parent=self)
        except queue.Empty:
            pass
        self.after(150, self._poll_events)

    def _run_pipeline(self, opts: JobOptions, resume_path: Path | None = None) -> None:
        project_dir: Path | None = None
        project: dict[str, Any] | None = None
        try:
            opts.output_dir.mkdir(parents=True, exist_ok=True)
            if resume_path is not None:
                project_dir = resume_path
                project = load_project_manifest(project_dir / "project.json")
                self.post("project", str(project_dir))
                self.post("log", "Đang khôi phục dữ liệu dự án đã lưu...")
            else:
                stamp = time.strftime("%Y%m%d_%H%M%S")
                project_dir = app_data_dir() / "Projects" / f"{opts.title}_{stamp}"
                (project_dir / "assets").mkdir(parents=True, exist_ok=True)
                output_file = opts.output_dir / f"{opts.title}_{stamp}_1080p.mp4"
                project = {
                    "project_version": PROJECT_VERSION,
                    "created_at": time.strftime("%Y-%m-%d %H:%M:%S"),
                    "status": "starting",
                    "options": {
                        "topic": opts.topic,
                        "idea": opts.idea,
                        "mode": opts.mode,
                        "minutes": opts.minutes,
                        "output_dir": str(opts.output_dir),
                        "title": opts.title,
                    },
                    "output_file": str(output_file),
                    "scenes": [],
                }
                save_project_manifest(project_dir, project)
                self.post("project", str(project_dir))
                self.post("log", f"Đã tạo thư mục dự án và bật lưu tự động: {project_dir}")

            assert project_dir is not None and project is not None
            project["status"] = "writing"
            project.pop("last_error", None)
            save_project_manifest(project_dir, project)

            scenes = project.get("scenes", [])
            needs_text = not scenes or any(not str(scene.get("text", "")).strip() for scene in scenes)
            if needs_text:
                model_path = local_model_path()
                if not model_path.exists():
                    self.post("progress", (1, "Lần đầu sử dụng: đang tải mô hình AI Qwen3 khoảng 2,5 GB..."))
                    last_percent = [-1]
                    def report_download(percent: int, downloaded: int, total: int) -> None:
                        if percent != last_percent[0]:
                            last_percent[0] = percent
                            self.post(
                                "progress",
                                (min(5, 1 + percent * 4 // 100), f"Đang tải mô hình AI cục bộ: {percent}%"),
                            )
                    model_path = download_local_model(report_download)
                else:
                    self.post("progress", (5, "Đã có mô hình AI cục bộ trên máy."))
                self.post("progress", (6, "Đang khởi động AI cục bộ bằng CPU..."))
                ensure_local_llm_server(
                    model_path,
                    lambda message: self.post("log", str(message)),
                )
                self.post("progress", (7, "AI cục bộ đã sẵn sàng. Không cần API key."))
            if not scenes:
                self.post("progress", (8, "[1/5] Đang lập dàn ý câu chuyện..."))
                outline = make_outline(self.settings, opts.topic, opts.idea, opts.minutes, opts.mode)
                scenes = []
                for idx, scene in enumerate(outline, start=1):
                    scenes.append({
                        "title": scene["title"],
                        "summary": scene["summary"],
                        "image_prompt": scene["image_prompt"],
                        "text": "",
                        "image_file": f"assets/scene_{idx:02}.png",
                        "audio_file": f"assets/scene_{idx:02}.mp3",
                        "video_file": f"assets/scene_{idx:02}.mp4",
                    })
                project["scenes"] = scenes
                save_project_manifest(project_dir, project)
                self.post("progress", (8, f"Đã lưu dàn ý gồm {len(scenes)} phân cảnh."))

            # Write and persist each story segment immediately. A failure later will not erase text.
            previous = ""
            total_scenes = len(scenes)
            for idx, scene in enumerate(scenes, start=1):
                story = str(scene.get("text", "")).strip()
                if not story:
                    self.post("log", f"Đang viết phân cảnh {idx}/{total_scenes}: {scene['title']}")
                    story = write_scene(
                        self.settings, opts.topic, scene, previous[-1800:], idx, total_scenes, opts.minutes
                    )
                    scene["text"] = story
                    save_project_manifest(project_dir, project)
                    self.post("log", f"Đã lưu nội dung phân cảnh {idx}/{total_scenes}.")
                previous = (previous + "\n" + story)[-3000:]
                pct = 8 + int(idx / max(1, total_scenes) * 27)
                self.post("progress", (pct, f"Đã kiểm tra/lưu nội dung phân cảnh {idx}/{total_scenes}."))

            ffmpeg = ffmpeg_executable()
            subtitle_lines: list[str] = []
            subtitle_index = 1
            total_duration = 0.0
            voice = str(self.settings.get("voice", PIPER_VOICE_KEY))
            rate = str(self.settings.get("speech_rate", "-5%")) or "-5%"
            project["status"] = "rendering"
            save_project_manifest(project_dir, project)

            # Each image, narration, and scene video is kept in the project folder.
            for idx, scene in enumerate(scenes, start=1):
                image_path = project_asset(project_dir, scene["image_file"])
                audio_path = project_asset(project_dir, scene["audio_file"])
                video_path = project_asset(project_dir, scene["video_file"])
                scene_text = str(scene.get("text", "")).strip()
                if not scene_text:
                    raise RuntimeError(f"Phân cảnh {idx} chưa có nội dung. Dự án vẫn được lưu để tiếp tục.")

                self.post("log", f"Kiểm tra phân cảnh {idx}/{total_scenes}: {scene['title']}")
                if not file_is_ready(image_path, 5_000):
                    self.post("log", f"Đang tạo ảnh phân cảnh {idx}/{total_scenes}...")
                    image_source = generate_image(
                        self.settings, scene["image_prompt"], image_path
                    )
                    scene["image_source"] = image_source
                    save_project_manifest(project_dir, project)
                    if not file_is_ready(image_path, 5_000):
                        raise RuntimeError(f"Ảnh phân cảnh {idx} chưa được lưu hợp lệ. Dự án đã được giữ lại.")
                    self.post("log", f"Đã lưu ảnh phân cảnh {idx}/{total_scenes} ({image_source.get('source', 'minh họa cục bộ')}).")

                # Invalidate narration/video from the older online Edge TTS engine so
                # a resumed project does not mix two different narrator voices.
                if scene.get("speech_engine") != PIPER_ENGINE_ID:
                    audio_path.unlink(missing_ok=True)
                    video_path.unlink(missing_ok=True)

                if not file_is_ready(audio_path, 5_000):
                    if not (piper_voice_dir() / PIPER_VOICE_MODEL).exists():
                        self.post("log", "Lần đầu dùng giọng đọc ngoại tuyến: đang tải mô hình Piper tiếng Việt khoảng 63 MB...")
                    self.post("log", f"Đang tạo giọng đọc ngoại tuyến phân cảnh {idx}/{total_scenes}...")
                    make_speech(scene_text, voice, rate, audio_path)
                    if not file_is_ready(audio_path, 5_000):
                        raise RuntimeError(f"Âm thanh phân cảnh {idx} chưa được lưu hợp lệ. Dự án đã được giữ lại.")
                    scene["speech_engine"] = PIPER_ENGINE_ID
                    save_project_manifest(project_dir, project)
                    self.post("log", f"Đã lưu giọng đọc Piper ngoại tuyến phân cảnh {idx}/{total_scenes}.")

                duration = audio_duration(audio_path)
                if not file_is_ready(video_path, 20_000):
                    self.post("log", f"Đang dựng video phân cảnh {idx}/{total_scenes}...")
                    render_scene(ffmpeg, image_path, audio_path, video_path, duration)
                    if not file_is_ready(video_path, 20_000):
                        raise RuntimeError(f"Video phân cảnh {idx} chưa được lưu hợp lệ. Dự án đã được giữ lại.")
                    self.post("log", f"Đã lưu video phân cảnh {idx}/{total_scenes}.")

                subtitle_index = append_scene_subtitles(
                    subtitle_lines, scene_text, total_duration, duration, subtitle_index
                )
                total_duration += duration
                pct = 35 + int(idx / max(1, total_scenes) * 55)
                self.post("progress", (pct, f"Đã xử lý xong phân cảnh {idx}/{total_scenes}."))

            output_file = Path(str(project.get("output_file") or (
                opts.output_dir / f"{opts.title}_{time.strftime('%Y%m%d_%H%M%S')}_1080p.mp4"
            )))
            output_file.parent.mkdir(parents=True, exist_ok=True)
            srt_path = project_dir / "subtitles_vi.srt"
            srt_path.write_text("\n".join(subtitle_lines), encoding="utf-8-sig")
            self.post("progress", (93, "Đang ghép video Full HD và phụ đề..."))
            video_parts = [project_asset(project_dir, scene["video_file"]) for scene in scenes]
            concat_scenes(ffmpeg, video_parts, srt_path, output_file, project_dir)
            self.post("progress", (98, "Đang kiểm tra file MP4 đầu ra..."))
            if not output_file.exists() or output_file.stat().st_size < 100_000:
                raise RuntimeError("File video đầu ra không tồn tại hoặc có dung lượng bất thường.")

            project["output_file"] = str(output_file)
            project["status"] = "completed"
            project["completed_at"] = time.strftime("%Y-%m-%d %H:%M:%S")
            save_project_manifest(project_dir, project)
            # Keep only the finished MP4 after a successful render, as requested.
            shutil.rmtree(project_dir, ignore_errors=True)
            self.post("done", str(output_file))
        except Exception as exc:
            if project_dir is not None and project is not None:
                try:
                    project["status"] = "paused"
                    project["last_error"] = str(exc)
                    save_project_manifest(project_dir, project)
                    self.post("project", str(project_dir))
                except Exception:
                    pass
            detail = str(exc)
            if project_dir is not None:
                detail += f"\n\nDự án đã được giữ lại tại:\n{project_dir}\nMở lại file project.json để tiếp tục."
            self.post("error", detail)


def safe_filename(text: str) -> str:
    text = re.sub(r"[<>:\"/\\|?*]+", "_", text)
    text = re.sub(r"\s+", "_", text.strip())
    text = text.strip("._")
    return text or "Truyen_Audio"


def main() -> None:
    MainWindow().mainloop()


if __name__ == "__main__":
    main()
