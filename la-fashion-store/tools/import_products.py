"""Import a CSV product catalog and upload each product photo to LA Fashion API."""
import argparse
import csv
import getpass
import json
import mimetypes
import secrets
import sys
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

MAX_IMAGE_BYTES = 8 * 1024 * 1024


def request_json(url, method="GET", data=None, token="", image_path=None):
    headers, body = {}, None
    if token:
        headers["Authorization"] = f"Bearer {token}"
    if image_path:
        boundary = "----LAFashionImport" + secrets.token_hex(12)
        fields = data or {}
        chunks = []
        for key, value in fields.items():
            chunks.append(f"--{boundary}\r\nContent-Disposition: form-data; name=\"{key}\"\r\n\r\n{value}\r\n".encode("utf-8"))
        image_path = Path(image_path)
        image_bytes = image_path.read_bytes()
        if len(image_bytes) > MAX_IMAGE_BYTES:
            raise ValueError(f"Ảnh vượt quá 8 MB: {image_path}")
        mime = mimetypes.guess_type(image_path.name)[0] or "application/octet-stream"
        chunks.append((f"--{boundary}\r\nContent-Disposition: form-data; name=\"image\"; filename=\"{image_path.name}\"\r\nContent-Type: {mime}\r\n\r\n").encode() + image_bytes + b"\r\n")
        chunks.append(f"--{boundary}--\r\n".encode())
        body = b"".join(chunks)
        headers["Content-Type"] = f"multipart/form-data; boundary={boundary}"
    elif data is not None:
        body = json.dumps(data, ensure_ascii=False).encode("utf-8")
        headers["Content-Type"] = "application/json; charset=utf-8"
    req = Request(url, data=body, headers=headers, method=method)
    try:
        with urlopen(req, timeout=60) as response:
            raw = response.read()
    except HTTPError as exc:
        try:
            detail = json.loads(exc.read().decode("utf-8")).get("detail", str(exc))
        except Exception:
            detail = str(exc)
        raise RuntimeError(str(detail)) from exc
    except (URLError, TimeoutError, OSError) as exc:
        raise RuntimeError(f"Không kết nối được API: {exc}") from exc
    return json.loads(raw.decode("utf-8")) if raw else None


def main():
    parser = argparse.ArgumentParser(description="Nhập sản phẩm từ CSV cùng ảnh vào LA Fashion")
    parser.add_argument("csv_file", type=Path, help="CSV có các cột name, category_id, price, stock, description, image")
    parser.add_argument("--api", default="http://127.0.0.1:8000/api", help="Địa chỉ API, mặc định localhost")
    parser.add_argument("--email", required=True, help="Email tài khoản người bán hoặc quản trị")
    args = parser.parse_args()
    password = getpass.getpass("Mật khẩu: ")
    root = args.csv_file.resolve().parent
    api = args.api.rstrip("/")
    try:
        auth = request_json(api + "/auth/login", "POST", {"email": args.email, "password": password})
        token = auth["access_token"]
        with args.csv_file.open("r", encoding="utf-8-sig", newline="") as stream:
            reader = csv.DictReader(stream)
            required = {"name", "category_id", "price", "stock", "description", "image"}
            missing = required - set(reader.fieldnames or [])
            if missing:
                raise ValueError("CSV thiếu cột: " + ", ".join(sorted(missing)))
            rows = list(reader)
        if not rows:
            print("CSV không có sản phẩm.")
            return 0
        succeeded = failed = 0
        for index, row in enumerate(rows, start=2):
            try:
                name = row["name"].strip()
                image = (root / row["image"].strip()).resolve()
                if not image.is_relative_to(root) or not image.is_file():
                    raise ValueError(f"Không tìm thấy ảnh hoặc đường dẫn ảnh ngoài thư mục CSV: {row['image']}")
                fields = {key: row[key].strip() for key in ("name", "category_id", "price", "stock", "description")}
                result = request_json(api + "/seller/products", "POST", fields, token=token, image_path=image)
                succeeded += 1
                print(f"[{index}/{len(rows)+1}] OK · #{result['id']} · {name}")
            except Exception as exc:
                failed += 1
                print(f"[{index}] LỖI · {row.get('name', '(không tên)')} · {exc}")
        print(f"Hoàn tất: {succeeded} thành công, {failed} lỗi trên {len(rows)} dòng.")
        return 1 if failed else 0
    except Exception as exc:
        print(f"Không thể nhập dữ liệu: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
