# Triển khai LA Fashion lên Railway

Cấu hình này chạy Web và FastAPI trên cùng một domain HTTPS, đồng thời giữ SQLite và ảnh sản phẩm trong persistent volume. Dùng gói trả phí luôn hoạt động; gói miễn phí có thể ngủ khi không có lưu lượng.

## Tạo dịch vụ

1. Đưa thư mục dự án này lên một Git repository riêng. Chọn thư mục có `Dockerfile` làm Root Directory khi tạo Railway service.
2. Railway sẽ build image từ `Dockerfile`. Ứng dụng đọc cổng từ biến `PORT` của Railway.
3. Trong service, tạo và gắn Volume tại đường dẫn chính xác `/app/persist`. SQLite được ghi vào `/app/persist/products.db`; ảnh người bán được ghi vào `/app/persist/uploads/products`.
4. Chọn một replica vì SQLite và volume cục bộ của dịch vụ này dùng chung trong một instance.
5. Dùng gói trả phí không sleep và bật public networking để lấy domain HTTPS.

## Biến môi trường cần đặt

```text
AUTH_SECRET=<chuỗi ngẫu nhiên dài, riêng cho ứng dụng>
ADMIN_EMAIL=<email quản trị>
ADMIN_PASSWORD=<mật khẩu quản trị mạnh>
SEPAY_ENV=sandbox
SEPAY_MERCHANT_ID=<merchant ID sandbox>
SEPAY_SECRET_KEY=<secret key sandbox>
SEPAY_IPN_SECRET=<secret tự đặt giống cấu hình IPN SePay>
STORE_PUBLIC_URL=https://<domain-cua-ban>
```

`STORE_DB` và `STORE_UPLOAD_DIR` đã có giá trị mặc định trong Dockerfile. Chỉ thay chúng nếu mount volume ở đường dẫn khác. Railway tạo tài khoản quản trị lần đầu khi khởi động, vì vậy hãy đặt `ADMIN_EMAIL` và `ADMIN_PASSWORD` trước lần chạy đầu.

Đặt health check path là `/api/health`. Mở domain HTTPS để dùng Web; Desktop trên máy khác cấu hình API theo dạng `https://<domain>/api`. Trong SePay cấu hình IPN URL `https://<domain>/api/payments/sepay/ipn` và cùng secret với `SEPAY_IPN_SECRET`. Chỉ chuyển `SEPAY_ENV` sang `production` sau khi kiểm thử sandbox và đã thay đúng cặp key live.

## Lưu ý dữ liệu

Persistent volume giữ dữ liệu qua lần deploy/khởi động lại, nhưng vẫn cần sao lưu định kỳ. Cấu hình SQLite một replica phù hợp cho demo và lưu lượng nhỏ. Nếu sau này cần nhiều replica hoặc tải đồng thời cao, cần nâng cấp code sang PostgreSQL được quản lý và chuyển ảnh sang object storage; chỉ thêm database trên trang host chưa đủ để ứng dụng tự chuyển đổi.
