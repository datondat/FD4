# Hệ thống cửa hàng thời trang đa nền tảng tích hợp AI

Xem [hướng dẫn chạy thử với XAMPP và dữ liệu demo](HUONG_DAN_CHAY_DEMO.md).

Desktop Python/Tkinter và Web dùng chung một API trung tâm. Chạy API cùng MySQL/MariaDB của XAMPP trên **một máy chủ**; các máy khác trong cùng mạng LAN kết nối về API đó để cùng xem và cập nhật sản phẩm/đơn hàng. Không chạy API riêng trên từng máy khách.

## Cài đặt máy chủ

Yêu cầu Python 3.10+ và XAMPP có MySQL/MariaDB. Trên XAMPP Control Panel, bấm **Start** ở dòng **MySQL**. Mở `http://localhost/phpmyadmin`, tạo database `la_fashion_store` với collation `utf8mb4_unicode_ci`, hoặc import file `database/xampp_create_database.sql`. API sẽ tự tạo các bảng khi khởi chạy lần đầu. Apache chỉ cần bật nếu muốn dùng phpMyAdmin.

Giải nén gói dự án trên máy sẽ làm máy chủ, mở PowerShell tại thư mục dự án rồi cài:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
notepad .env
```

Ứng dụng tự đọc file `.env` ở thư mục gốc dự án. Mở file đó và kiểm tra `DB_HOST=127.0.0.1`, `DB_PORT=3307`, `DB_NAME=la_fashion_store`, `DB_USER=root`, `DB_PASSWORD=`. Theo ảnh XAMPP bạn gửi, port là `3307`; nếu bạn đổi port thì sửa `DB_PORT`. Nếu MySQL có mật khẩu, nhập mật khẩu đó sau `DB_PASSWORD=`.

Khởi chạy API lần đầu với tài khoản quản trị và khóa riêng (thay các giá trị mẫu):

```powershell
.\start_api.bat
```

Mở PowerShell thứ hai trên máy chủ, kích hoạt môi trường rồi chạy Web:

```powershell
.venv\Scripts\Activate.ps1
.\start_web.bat
```

Hai lệnh bind lên `0.0.0.0`, để máy khác trong LAN có thể kết nối. Dữ liệu dùng chung nằm trong database `la_fashion_store` trên XAMPP của máy chủ; ảnh tải lên vẫn nằm trong `data/uploads/products/`. Hãy giữ XAMPP MySQL và máy chủ API bật khi các máy khác đang dùng.

## Cấu trúc mã nguồn

Desktop có tab **CỬA HÀNG** cho người mua tìm/lọc sản phẩm, thêm vào giỏ, đặt hàng và đánh giá; tab quản lý sản phẩm chỉ dành cho chủ cửa hàng/quản trị. Người mua có thể tạo tài khoản trực tiếp từ nút **Đăng ký người mua**. Mã được chia theo vai trò và tính năng để dễ mở rộng:

```text
backend/app/       cấu hình, schema, database, services và routers FastAPI
backend/app/services/  AuthService, StoreService, ChatService, PaymentService, ImageSearchService
backend/app/routers/   API tài khoản, danh mục/đánh giá, chat, thanh toán/IPN, đơn hàng, tìm ảnh
desktop/          app.py khởi chạy; main_window.py ghép giao diện; ProductDialog, ApiClient, constants
desktop/controllers/  AccountController, BuyerController, ChatController, ProductController, OrderController
desktop/views/    StoreView (người mua), ProductsView, OrdersView, ImageSearchView
web/               ApiClient và các lớp AuthManager, ProductCatalog, ReviewManager, SellerPortal
```

`backend.app.main` là điểm khởi chạy và ghép router; lớp dịch vụ xử lý nghiệp vụ, lớp truy cập dữ liệu quản lý MySQL/MariaDB, còn router nhận/gửi HTTP. Desktop chạy dưới dạng module để dùng các lớp UI và API riêng. Trong tab **ĐƠN HÀNG**, người mua có thể chọn một đơn chưa trả rồi bấm **Thanh toán đơn đã chọn** để mở lại checkout. Trên Web, nhập `pay` trong hộp thoại tài khoản rồi nhập mã đơn; SePay IPN vẫn là nguồn xác nhận trạng thái thanh toán.

Muốn đưa Web/API lên Railway, cần cung cấp một máy chủ MySQL/MariaDB có kết nối TCP công khai hoặc private networking và đặt `DB_HOST`, `DB_PORT`, `DB_NAME`, `DB_USER`, `DB_PASSWORD` trong Railway. XAMPP trên máy tính cá nhân thường không truy cập được từ Railway qua Internet; Railway không thể kết nối tới `127.0.0.1` của máy bạn. Xem [hướng dẫn triển khai Railway](DEPLOY_RAILWAY.md).

## Mở trên các máy khác

1. Kết nối các máy vào cùng mạng Wi-Fi/LAN. Trên máy chủ, chạy `ipconfig` và ghi lại địa chỉ IPv4 của card mạng, ví dụ `192.168.1.25`. Nên đặt DHCP reservation trên router để IP máy chủ không đổi.
2. Nếu Windows Firewall chặn kết nối, mở PowerShell **Run as administrator** trên máy chủ và cho phép hai cổng trong mạng Private:

   ```powershell
   New-NetFirewallRule -DisplayName "LA Fashion LAN" -Direction Inbound -Protocol TCP -LocalPort 5173,8000 -Action Allow -Profile Private
   ```

3. Trên máy khách, mở cửa hàng bằng `http://IP-MAY-CHU:5173` — thay bằng địa chỉ IPv4 thật, ví dụ `http://192.168.1.25:5173`. Web tự gọi API trên cùng máy chủ.
4. Để dùng Desktop trên máy khách, giải nén gói dự án, cài Python 3.10+ và chạy:

   ```powershell
   python -m venv .venv
   .venv\Scripts\Activate.ps1
   python -m pip install -r requirements-desktop.txt
   .\start_desktop.bat
   ```

   Trong Desktop, bấm **Máy chủ**, nhập `http://IP-MAY-CHU:8000/api`, rồi đăng nhập. Desktop lưu địa chỉ máy chủ trên máy đó.

Nếu không cần huấn luyện lại, máy chủ đã có mô hình `ai/artifacts/fashion_cnn.pt`. Để huấn luyện lại với loss phân loại kết hợp supervised contrastive (học vector ảnh cùng danh mục gần nhau), cài `requirements.txt`, chạy `python prepare_data.py`, rồi `python ai\train.py --epochs 20 --batch-size 256 --metric-weight 0.15 --seed 42`. Quá trình ghi `retrieval_metrics.json` với Recall@1/5 trên tập dev để theo dõi khả năng tìm ảnh cùng lớp. Chỉ số này đo mức cùng danh mục, không phải độ giống chi tiết kiểu dáng.

## Tài khoản và quản lý cửa hàng

Người mua đăng ký tài khoản để đặt hàng, đánh giá sản phẩm và chat tư vấn. Chỉ tài khoản quản trị do `ADMIN_EMAIL`/`ADMIN_PASSWORD` tạo mới được quản lý cửa hàng, đăng sản phẩm và phản hồi đánh giá; khách hàng không thể tự đăng ký tài khoản người bán. Ảnh được lưu trong `data/uploads/products/` trên máy chủ và được chia sẻ tới các máy trong LAN; hãy sao lưu cùng cơ sở dữ liệu.

## Thanh toán ngân hàng qua SePay

Dự án tích hợp checkout SePay cho chuyển khoản VietQR. SePay gửi IPN về API; chỉ IPN có `X-Secret-Key` đúng, mã hóa đơn/số tiền khớp và trạng thái giao dịch hợp lệ mới chuyển `payment_status` sang `paid`. Trang redirect thành công của khách không tự xác nhận tiền. Đơn hàng và mã giao dịch được lưu trong MySQL/MariaDB.

Đơn chưa thanh toán sẽ bị xóa sau 30 phút tính từ lúc tạo; API tự quét định kỳ và hoàn lại tồn kho đã giữ. Đơn đã thanh toán không bị ảnh hưởng.

1. Tạo tài khoản SePay, bật Payment Gateway và lấy Merchant ID + Secret Key cho **Sandbox**.
2. Dùng `.env.example` làm mẫu, rồi đặt các giá trị vào Environment Variables của PyCharm/PowerShell hoặc host (dự án không tự nạp file `.env`). Không commit key thật lên Git hoặc gửi key vào chat.
3. Trong SePay cấu hình IPN URL là `https://TEN-MIEN-CUA-BAN/api/payments/sepay/ipn`, kiểu xác thực Secret Key, và dùng cùng giá trị với `SEPAY_IPN_SECRET`.
4. Đặt `STORE_PUBLIC_URL` thành địa chỉ Web có thể truy cập; production cần HTTPS công khai. Giữ `SEPAY_ENV=sandbox` đến khi đã kiểm tra luồng test; sau khi merchant/ngân hàng được kích hoạt production mới chuyển sang `production` và thay cặp key bằng key live.
5. Cài lại dependencies rồi khởi động API:

   ```powershell
   python -m pip install -r requirements.txt
   ```

SePay sandbox dùng dữ liệu giả lập, không chuyển tiền thật. IPN và callback phải gọi được từ Internet; khi chạy local, dùng URL HTTPS public/tunnel cho môi trường thử nghiệm; không dùng localhost cho webhook. Tài khoản SePay hỗ trợ nhiều ngân hàng, điều kiện kết nối/phí phụ thuộc ngân hàng và gói dịch vụ; kiểm tra trong dashboard trước khi dùng live. Xem [tài liệu checkout SePay](https://developer.sepay.vn/vi/cong-thanh-toan/API/don-hang/form-thanh-toan), [sandbox](https://developer.sepay.vn/vi/cong-thanh-toan/sandbox), [IPN](https://developer.sepay.vn/vi/cong-thanh-toan/IPN).

## Chat tư vấn người mua và chủ cửa hàng

Người mua đăng nhập, mở sản phẩm do chủ cửa hàng đăng, rồi chọn **Chat với người bán**. Chủ cửa hàng đăng nhập tài khoản quản trị Web hoặc Desktop và mở **Tin nhắn** / **Tin nhắn tư vấn** để trả lời. Mỗi cuộc trò chuyện gắn với một sản phẩm; lịch sử được lưu trong database MySQL/MariaDB, tin nhắn mới truyền trực tiếp qua WebSocket và hiện cho hai bên đang mở hội thoại.

Desktop cần cài thêm thư viện WebSocket client; cài bằng `python -m pip install -r requirements-desktop.txt` (hoặc `requirements.txt`). Để chat trực tiếp giữa các máy, API phải đang chạy trên máy chủ và các máy khách trỏ đến cùng API. Lệnh chạy API mặc định mở một worker, phù hợp với bộ quản lý kết nối chat hiện tại.

## Thêm sản phẩm và ảnh

Chỉ tài khoản quản trị chủ cửa hàng được đăng sản phẩm. Có ba cách thêm sản phẩm:

- **Web:** đăng nhập tài khoản quản trị, mở **Kênh người bán**, điền thông tin và chọn ảnh. Ảnh được tải lên máy chủ, lưu trong `data/uploads/products/` và dùng cho tìm kiếm ảnh AI.
- **Desktop:** đăng nhập tài khoản quản trị, vào tab **QUẢN LÝ SẢN PHẨM** → **Thêm sản phẩm**. Có thể chọn ảnh từ máy ngay trong hộp thoại. Nếu không chọn ảnh, có thể điền URL ảnh.
- **Nhập nhiều sản phẩm:** dùng `tools/import_products.py` cùng CSV và thư mục ảnh. Mỗi dòng có một sản phẩm; ảnh cần là file JPG, PNG hoặc WebP dưới 8 MB.

Ví dụ chuẩn bị thư mục `catalog-import`:

```text
catalog-import/
  products.csv
  images/
    ao-thun-basic.jpg
    vay-den.jpg
```

CSV cần các cột `name,category_id,price,stock,description,image`. `category_id` là số từ 0 đến 9 theo thứ tự danh mục trong ứng dụng; ảnh ghi đường dẫn tương đối tới CSV, ví dụ `images/ao-thun-basic.jpg`. Có thể sao chép mẫu từ `data/import_template.csv`, rồi thay nội dung và đặt CSV cạnh thư mục ảnh. Dự án hiện kèm `sample_data/products.csv` với 200 sản phẩm demo và ảnh được lấy từ tập train; có thể tạo lại CSV/ảnh bằng `python tools/build_training_catalog.py`. Ảnh train gốc là 28×28 xám, nên bản 512×512 chỉ giúp hiển thị mượt và đúng tỉ lệ, không tương đương ảnh chụp sản phẩm.

Khi API đang chạy, chạy trong Terminal tại thư mục gốc dự án:

```powershell
python tools/import_products.py catalog-import/products.csv --email admin@local.test
```

Nhập mật khẩu tài khoản quản trị khi được hỏi. Nếu API ở máy chủ khác:

```powershell
python tools/import_products.py catalog-import/products.csv --api http://192.168.1.25:8000/api --email admin@local.test
```

Công cụ tải từng ảnh lên API và tiếp tục các dòng còn lại nếu một dòng lỗi; cuối cùng sẽ báo số dòng thành công/thất bại. Ảnh sản phẩm được lưu trên máy chủ và tạo vector đặc trưng để dùng tìm kiếm bằng AI. Nên chuẩn hóa ảnh vuông, đủ sáng, nền gọn; chọn ảnh đúng sản phẩm và danh mục. Hãy sao lưu database MySQL/MariaDB cùng `data/uploads/products/`.

## Tìm sản phẩm bằng ảnh trực tiếp

Khi chọn ảnh, API chạy CNN ngay trong request, trả danh mục và 3 lớp có xác suất cao nhất. Từng ảnh sản phẩm của người bán được chuyển thành vector đặc trưng 128 chiều; hệ thống so sánh cosine với ảnh tìm kiếm, kết hợp điểm lớp, rồi xếp sản phẩm phù hợp lên trước. Quá trình train dùng chung bước tiền xử lý với inference và có supervised contrastive loss để tăng khả năng gom ảnh cùng danh mục. Thời gian xử lý tìm kiếm được trả về giao diện theo mili giây. Với ảnh sản phẩm cũ đã tải lên trước khi có vector, API tạo và lưu vector khi ảnh đó lần đầu xuất hiện trong truy vấn.

Checkpoint mới đã được train với tiền xử lý dùng chung và contrastive objective. Trên dev, Recall@1 đạt 89,33%, Recall@5 đạt 96,05%; so với checkpoint cũ được đánh giá cùng tiền xử lý, macro-F1 tăng từ 80,83% lên 89,28%. Mô hình vẫn được train trên dữ liệu trang phục 28×28 xám, nên ảnh nhiều nền hoặc ảnh chụp người mặc ngoài bối cảnh có thể ảnh hưởng độ chính xác; để nâng chất lượng ảnh thương mại, cần bổ sung ảnh sản phẩm thực tế có nhãn.

Người bán chỉ có thể sửa/xóa sản phẩm của cửa hàng mình và phản hồi đánh giá gắn với các sản phẩm đó. Tài khoản quản trị được tạo từ `ADMIN_EMAIL` và `ADMIN_PASSWORD` khi khởi động API lần đầu; quản trị viên có thể quản lý toàn bộ sản phẩm và phản hồi đánh giá. Các đơn, giá, đánh giá và tồn kho được xử lý trên API máy chủ.

## Dữ liệu và kết quả AI

Bộ dữ liệu gốc ở `data/source_dataset.zip`; ảnh 28×28 đã giải nén có thể được tạo bằng `python prepare_data.py`. Train có 9.750 nhãn, dev 1.950 nhãn, test 1.950 ảnh không nhãn; tập train mất cân bằng nên quá trình học dùng trọng số lớp.

Checkpoint mới (epoch 13, kết hợp phân loại và contrastive loss) đạt trên dev:

- Accuracy: **92,21%**
- Macro precision: **90,38%**
- Macro recall: **88,97%**
- Macro F1: **89,28%**
- Retrieval Recall@1 / Recall@5: **89,33% / 96,05%**

Lớp áo sơ mi vẫn yếu (F1 44,21%) do tập dev chỉ có 60 ảnh lớp này; tập test không có nhãn nên không tính được chỉ số test. So sánh checkpoint được lưu tại `ai/artifacts/retrieval_comparison.json`. Xem [báo cáo kỹ thuật](REPORT_DRAFT.md) và artifacts trong `ai/artifacts/`.

## Lưu ý triển khai

Cấu hình trên dành cho mạng LAN tin cậy, không mở cổng ra Internet. Hãy dùng mật khẩu và `AUTH_SECRET` riêng, chỉ mở Windows Firewall cho profile Private. Đơn hàng lưu trạng thái `pending`; chưa tích hợp thanh toán hay giao vận.
