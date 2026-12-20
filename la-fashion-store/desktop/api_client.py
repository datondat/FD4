"""HTTP client object for the Desktop application."""
import json
import os
import secrets
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


if os.name == "nt":
    SETTINGS_DIR = Path(os.getenv("APPDATA", str(Path.home()))) / "LAFashion"
else:
    SETTINGS_DIR = Path.home() / ".la-fashion"
SETTINGS_FILE = SETTINGS_DIR / "desktop-settings.json"
DEFAULT_API_URL = "https://shop.beossss.id.vn/api"


class ApiError(Exception):
    """Raised for API responses and connection failures."""


class ApiClient:
    def __init__(self):
        try:
            saved_settings = json.loads(SETTINGS_FILE.read_text(encoding="utf-8"))
        except (OSError, ValueError, AttributeError):
            saved_settings = {}
        saved_url = saved_settings.get("api_url", "")
        manually_selected = saved_settings.get("manual_server", False)
        # A stale localhost address must not override the Railway API by default.
        # Users can still select localhost:8000 explicitly from the Server button.
        if os.getenv("LA_FASHION_API"):
            self.base_url = os.getenv("LA_FASHION_API").rstrip("/")
        elif manually_selected and saved_url:
            self.base_url = saved_url
        elif saved_url and not saved_url.startswith(("http://127.0.0.1", "http://localhost")):
            self.base_url = saved_url
        else:
            self.base_url = DEFAULT_API_URL
        self.token = ""

    def request(self, path: str, method: str = "GET", data=None, file_path: str | None = None, file_field: str = "file"):
        headers, body = {}, None
        if self.token:
            headers["Authorization"] = f"Bearer {self.token}"
        if file_path:
            boundary = "----LaFashion" + secrets.token_hex(12)
            filename = Path(file_path).name.replace('"', "")
            with open(file_path, "rb") as image_file:
                image = image_file.read(8 * 1024 * 1024 + 1)
            if len(image) > 8 * 1024 * 1024:
                raise ApiError("Ảnh vượt quá giới hạn 8 MB.")
            chunks = []
            if data:
                for field, value in data.items():
                    chunks.append(f"--{boundary}\r\nContent-Disposition: form-data; name=\"{field}\"\r\n\r\n{value}\r\n".encode("utf-8"))
            chunks.append((f"--{boundary}\r\nContent-Disposition: form-data; name=\"{file_field}\"; filename=\"{filename}\"\r\nContent-Type: application/octet-stream\r\n\r\n").encode() + image + b"\r\n")
            chunks.append(f"--{boundary}--\r\n".encode())
            body = b"".join(chunks)
            headers["Content-Type"] = f"multipart/form-data; boundary={boundary}"
        elif data is not None:
            body = json.dumps(data, ensure_ascii=False).encode("utf-8")
            headers["Content-Type"] = "application/json; charset=utf-8"
        request = Request(self.base_url + path, data=body, headers=headers, method=method)
        try:
            with urlopen(request, timeout=30) as response:
                raw = response.read()
        except HTTPError as exc:
            try:
                payload = json.loads(exc.read().decode("utf-8"))
                detail = payload.get("detail", str(exc))
            except Exception:
                detail = str(exc)
            raise ApiError(str(detail)) from exc
        except (URLError, TimeoutError, OSError) as exc:
            raise ApiError(f"Không kết nối được API tại {self.base_url}.\n{exc}") from exc
        return json.loads(raw.decode("utf-8")) if raw else None

    def save_server(self, url: str):
        self.base_url = url
        SETTINGS_DIR.mkdir(parents=True, exist_ok=True)
        SETTINGS_FILE.write_text(json.dumps({"api_url": self.base_url, "manual_server": True}, indent=2), encoding="utf-8")
