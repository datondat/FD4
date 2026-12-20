# Triển khai LA Fashion Store trên Railway

Phiên bản hiện tại dùng MySQL/MariaDB, nên Railway service phải trỏ tới một máy chủ MySQL/MariaDB có thể truy cập từ ứng dụng. XAMPP chạy trên máy cá nhân phù hợp để phát triển trong LAN; Railway thường không thể kết nối tới XAMPP qua `localhost` hoặc địa chỉ IP nội bộ. Không mở MySQL XAMPP trực tiếp ra Internet. Hãy dùng MySQL service được quản lý hoặc máy chủ riêng có firewall và TLS phù hợp.

## Cấu hình ứng dụng

1. Đẩy thư mục dự án lên Git và tạo Railway service, chọn thư mục có `Dockerfile` làm Root Directory.
2. Cấp cho ứng dụng các biến môi trường kết nối MySQL/MariaDB. Tạo trước database rỗng với charset `utf8mb4`; API tự tạo các bảng khi khởi động.
3. Trong **service API (FD4)**, mở **Settings → Volumes → Add Volume** và đặt Mount Path là `/app/persist`. Volume MySQL chỉ lưu dữ liệu MySQL; nó không lưu ảnh của API.
4. Trong **Variables** của service API, đặt `STORE_UPLOAD_DIR=/app/persist/uploads/products`, sau đó deploy lại. Đường dẫn này phải nằm bên trong mount path.
5. Đặt health check path là `/api/health`, bật public networking và dùng domain HTTPS.

## Biến môi trường

```text
DB_HOST=<hostname-mysql>
DB_PORT=3306
DB_NAME=<ten-database>
DB_USER=<tai-khoan-ung-dung>
DB_PASSWORD=<mat-khau>
AUTH_SECRET=<chuoi-ngau-nhien-dai-va-rieng>
ADMIN_EMAIL=<email-quan-tri>
ADMIN_PASSWORD=<mat-khau-quan-tri-manh>
SEPAY_ENV=sandbox
SEPAY_MERCHANT_ID=<merchant-id-sandbox>
SEPAY_SECRET_KEY=<secret-key-sandbox>
SEPAY_IPN_SECRET=<secret-tu-dat-giong-cau-hinh-ipn>
STORE_PUBLIC_URL=https://<domain-cua-ban>
STORE_UPLOAD_DIR=/app/persist/uploads/products
```

Không dùng `root` cho database production. Tạo tài khoản riêng chỉ có quyền trên database của ứng dụng. Đặt các biến trước lần chạy đầu để API tạo tài khoản quản trị. Ứng dụng không tự nạp file `.env`.

Trong SePay cấu hình IPN URL `https://<domain>/api/payments/sepay/ipn` và cùng secret với `SEPAY_IPN_SECRET`. Chỉ chuyển `SEPAY_ENV` sang `production` sau khi kiểm thử sandbox và thay đúng cặp key live.

### Khi tạo đơn hàng báo 503

Trong **service API FD4 → Variables**, cần có `SEPAY_MERCHANT_ID`, `SEPAY_SECRET_KEY` và `SEPAY_IPN_SECRET`. Hai biến đầu lấy từ thông tin tích hợp SePay và phải cùng môi trường với `SEPAY_ENV`; biến `SEPAY_IPN_SECRET` là secret để xác thực IPN, không phải URL. `STORE_PUBLIC_URL` phải là `https://shop.beossss.id.vn` khi dùng domain này. Sau khi lưu biến, deploy lại API rồi thử tạo đơn mới.

## Lưu ý dữ liệu

Railway Volume chỉ giữ ảnh tải lên; dữ liệu danh mục, tài khoản, đơn hàng, đánh giá, chat và thanh toán được lưu trên MySQL/MariaDB đã cấu hình. Volume mới không tự khôi phục ảnh cũ đã mất khỏi filesystem tạm. Sau khi gắn Volume, người bán/quản trị mở Kênh người bán → **Thay ảnh sản phẩm** để tải lại ảnh cho các sản phẩm cũ. Ảnh tải lên sau đó sẽ còn nguyên qua các lần deploy. Sao lưu database và thư mục ảnh riêng. Nếu muốn mọi dịch vụ chạy trong Railway, hãy dùng dịch vụ MySQL có private networking hoặc một máy chủ MySQL tương thích mà Railway có thể kết nối.
