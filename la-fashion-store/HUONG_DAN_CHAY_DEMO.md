# Hướng dẫn chạy thử LA Fashion Store với XAMPP

## 1. Tạo database trong XAMPP

1. Mở **XAMPP Control Panel** và bấm **Start** ở hàng **MySQL**. Ảnh cấu hình của bạn cho thấy MySQL dùng cổng `3307`.
2. Trong phpMyAdmin, chọn **Import**, chọn `database/xampp_create_database.sql` rồi bấm **Import/Go**. File này tạo database `la_fashion_store` và 9 bảng. Apache chỉ cần bật nếu bạn muốn dùng phpMyAdmin.
3. Nếu lần import trước dừng ở lỗi `CHECK`, hãy import lại file đã sửa. Các lệnh `IF NOT EXISTS` sẽ giữ lại bảng đã tạo và tiếp tục với bảng còn thiếu.

## 2. Cài môi trường Python

Mở đúng thư mục dự án `la-fashion-store` trong PyCharm. Mở Terminal tại thư mục này và chạy:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
Copy-Item .env.example .env
notepad .env
```

Chờ cài xong các thư viện, bao gồm PyTorch, PyMySQL và python-dotenv. File `.env` được tạo từ mẫu; ứng dụng tự đọc file này từ thư mục gốc dự án. Mở `.env` và xác nhận các dòng sau có đúng port, database và thông tin demo:

```text
DB_HOST=127.0.0.1
DB_PORT=3307
DB_NAME=la_fashion_store
DB_USER=root
DB_PASSWORD=
ADMIN_EMAIL=admin@local.test
ADMIN_PASSWORD=DemoAdmin2026!
AUTH_SECRET=DemoSecretChangeThisToALongRandomValue2026
```

Nếu XAMPP/MySQL có mật khẩu, ghi mật khẩu vào `DB_PASSWORD`. Nếu port trong XAMPP khác, sửa `DB_PORT`.

## 3. Chạy API từ PyCharm

Tạo cấu hình **Run → Edit Configurations… → + → Python**:

- **Module name:** `uvicorn`
- **Parameters:** `backend.app.main:app --host 0.0.0.0 --port 8000`
- **Working directory:** thư mục gốc `la-fashion-store`

Không cần điền biến vào ô **Environment variables** hoặc **Paths to .env files**; chương trình tự đọc `.env`. Lưu cấu hình rồi bấm **Run**. API sẽ tự tạo tài khoản quản trị ở lần khởi chạy đầu và tải mô hình AI. Có thể kiểm tra API tại `http://127.0.0.1:8000/api/health`.

Nếu PyCharm đang có Environment variables cũ, chúng sẽ được ưu tiên hơn file `.env`; hãy xóa các giá trị cũ ở đó để dùng nội dung `.env`.

## 4. Chạy Web

Mở Terminal thứ hai tại thư mục dự án, bật môi trường `.venv` nếu cần rồi chạy:

```powershell
.\start_web.bat
```

Mở `http://127.0.0.1:5173` trong trình duyệt. API và Web phải cùng đang chạy.

## 5. Nạp sản phẩm và ảnh demo

Trong Terminal thứ ba tại thư mục dự án, chạy:

```powershell
python tools/import_products.py sample_data/products.csv --email admin@local.test
```

Khi hỏi mật khẩu, nhập `DemoAdmin2026!` (mật khẩu quản trị khai báo ở cấu hình chạy API). Bộ demo hiện có 200 sản phẩm, chia đều 20 sản phẩm cho mỗi danh mục AI. Ảnh được lấy trực tiếp từ tập train trong `data/source_dataset.zip`, sau đó chuyển sang khung vuông 512×512 trên nền sáng để giao diện hiển thị đồng nhất. Ảnh gốc chỉ có 28×28 điểm ảnh xám nên vẫn là silhouette demo, không phải ảnh chụp thương mại và không có thêm chi tiết thật sau khi phóng.

Để tạo lại bộ CSV và ảnh từ archive huấn luyện, chạy từ thư mục gốc dự án:

```powershell
python tools/build_training_catalog.py
```

Script sẽ tạo lại `sample_data/products.csv` cùng 200 file trong `sample_data/images/catalog/`. CSV mẫu cũ 30 sản phẩm được giữ ở `sample_data/products_30.csv`.

Việc import gửi từng sản phẩm và ảnh qua API, lưu ảnh trong `data/uploads/products/`, ghi sản phẩm vào MySQL, và tạo embedding để thử tìm kiếm bằng ảnh. Không cần tự chạy câu lệnh INSERT cho từng sản phẩm.

## 6. Thử người mua và người bán

- **Người bán:** Web → **Tài khoản** → đăng nhập `admin@local.test` với mật khẩu đã khai báo. Có thể quản lý sản phẩm, ảnh, đơn hàng, chat và phản hồi đánh giá.
- **Người mua:** Web → **Tài khoản** → đăng ký tài khoản người mua mới. Dùng tài khoản đó để thêm giỏ, đặt hàng, đánh giá và chat.
- **Tìm bằng ảnh:** đăng nhập Web hoặc mở Desktop, vào chức năng tìm ảnh và tải một ảnh trong `sample_data/images/`.
- **Desktop:** mở Terminal khác và chạy `python -m desktop.app`. Cấu hình máy chủ là `http://127.0.0.1:8000/api`.

## Nếu bạn dùng máy khác cùng Wi-Fi

Trên máy chủ, API chạy với `--host 0.0.0.0`; Web chạy bằng `start_web.bat`. Lấy IPv4 máy chủ bằng `ipconfig`. Trên máy khách mở `http://IP-MAY-CHU:5173`; Desktop trỏ tới `http://IP-MAY-CHU:8000/api`. XAMPP và API phải tiếp tục chạy trên máy chủ. Không cần cài XAMPP trên các máy khách.

## Lỗi kết nối thường gặp

- `Can't connect to MySQL server`: kiểm tra MySQL đã **Start** trong XAMPP và `DB_PORT` đúng `3307`.
- `Unknown database la_fashion_store`: import file SQL trước khi chạy API.
- `Access denied for user`: kiểm tra `DB_USER` và `DB_PASSWORD`.
- Không kết nối được API khi import CSV: giữ API chạy trên cổng `8000`, rồi chạy lệnh import từ thư mục gốc dự án.
