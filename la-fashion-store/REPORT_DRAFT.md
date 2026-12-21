# Báo cáo đồ án cơ sở 4 (bản nháp kỹ thuật)

## Tên đề tài

**Xây dựng hệ thống cửa hàng thời trang đa nền tảng tích hợp AI nhận diện và phân loại sản phẩm**

## 1. Mục tiêu và phạm vi

Đề tài xây dựng một hệ thống cửa hàng thời trang có Web Client và Desktop Client dùng chung REST API. Mô hình CNN phân loại ảnh đầu vào thành một trong 10 danh mục, sau đó Backend truy vấn các sản phẩm thuộc danh mục dự đoán và trả về cho Client.

| Mã | Danh mục |
|---:|---|
| 0 | Áo thun/áo kiểu |
| 1 | Quần dài |
| 2 | Áo chui đầu |
| 3 | Váy |
| 4 | Áo khoác |
| 5 | Xăng-đan |
| 6 | Áo sơ mi |
| 7 | Giày thể thao |
| 8 | Túi |
| 9 | Bốt cổ ngắn |

## 2. Phân tích dữ liệu

Bộ dữ liệu kèm theo gồm ảnh PNG xám 28×28 và CSV ánh xạ ảnh với nhãn số. Các hàng trong CSV là nguồn chỉ mục chính; ảnh không có hàng tương ứng không tham gia huấn luyện.

| Tập | Số mẫu có nhãn | Ghi chú |
|---|---:|---|
| Train | 9.750 | Đủ 10 lớp, phân bố mất cân bằng |
| Dev | 1.950 | Có nhãn, dùng chọn mô hình và tính chỉ số |
| Test | 1.950 | Không có nhãn, chỉ sinh dự đoán |

| Mã lớp | Train | Dev |
|---:|---:|---:|
| 0 | 2.400 | 480 |
| 1 | 1.800 | 360 |
| 2 | 1.500 | 300 |
| 3 | 1.200 | 240 |
| 4 | 900 | 180 |
| 5 | 600 | 120 |
| 6 | 300 | 60 |
| 7 | 450 | 90 |
| 8 | 360 | 72 |
| 9 | 240 | 48 |

Do mất cân bằng, mô hình dùng trọng số lớp trong hàm mất mát. Kết quả cần báo cáo cả accuracy, macro precision/recall/F1 và confusion matrix; chỉ số macro giúp nhìn rõ chất lượng trên các lớp ít mẫu. Kết quả đo thực tế sẽ được chèn sau khi chạy huấn luyện; không suy diễn số liệu trước khi có lần chạy thành công.

## 3. Thiết kế hệ thống

```text
Web Client ─┐
            ├── REST API (FastAPI) ── CNN classifier
Desktop ở máy khác ─┘     │
                           └── MySQL/MariaDB product catalog (XAMPP)
```

Backend chia trách nhiệm giữa `Database`, `AuthService`, `StoreService` và `ImageSearchService`; router tách API theo tính năng, còn `main.py` ghép ứng dụng. Desktop có entry point `app.py`; `main_window.py` chỉ ghép giao diện và controller. `AccountController`, `ProductController`, `OrderController` xử lý nghiệp vụ theo từng chức năng; các view sản phẩm/đơn hàng/tìm kiếm ảnh nằm riêng. Web dùng `ApiClient`, `AuthManager`, `ProductCatalog`, `ReviewManager`, `SellerPortal`.

Luồng tìm kiếm ảnh trực tiếp: Client gửi ảnh multipart → API tiền xử lý ảnh và suy luận CNN → mô hình trả lớp dự đoán, xác suất và vector 128 chiều → API lấy ảnh sản phẩm thuộc 3 lớp ứng viên, so cosine giữa các vector, kết hợp xác suất lớp, xếp hạng và trả kết quả cùng thời gian xử lý. Vector ảnh sản phẩm được tạo lúc người bán đăng ảnh và lưu trong MySQL/MariaDB để truy vấn tiếp theo không phải tính lại. API bind lên giao diện mạng của máy chủ; Web/Desktop trên máy khách truy cập API bằng IP LAN. Database `la_fashion_store` trên XAMPP của máy chủ là nguồn dữ liệu dùng chung. API dùng truy vấn tham số hóa, mật khẩu băm PBKDF2-HMAC-SHA256, access token HMAC hết hạn sau 24 giờ, và giới hạn ảnh tải lên tối đa 8 MB. Tài khoản đăng ký có thể chọn người mua hoặc người bán; quản trị viên được tạo từ biến môi trường khi khởi chạy lần đầu.

Đăng ký công khai chỉ tạo tài khoản người mua; chủ cửa hàng/quản trị duy nhất được tạo hoặc nâng quyền theo `ADMIN_EMAIL`. Ảnh sản phẩm được chuẩn hóa và lưu trên máy chủ trong `data/uploads/products/`. CSV demo hiện cung cấp 200 mặt hàng, 20 mẫu cho mỗi lớp, lấy từ ảnh train và được tạo lại bằng `tools/build_training_catalog.py`.

## 4. Mô hình AI và cách huấn luyện

Mô hình CNN nhận ảnh một kênh 28×28 đã chuẩn hóa về [0,1] bằng cùng hàm tiền xử lý foreground khi train và inference. Huấn luyện dùng AdamW, Cross Entropy có trọng số lớp kết hợp supervised contrastive loss; vector 128 chiều được tối ưu để các ảnh cùng danh mục gần nhau. Tập dev đo accuracy/macro-F1 và Recall@1/5 retrieval; checkpoint chọn theo macro-F1, test chỉ được dự đoán cuối cùng, không dùng để chọn mô hình. Checkpoint hiện tại đã được huấn luyện lại theo objective này.

Artifacts gồm `fashion_cnn.pt`, `history.json`, `dev_metrics.json`, `retrieval_metrics.json`, `retrieval_comparison.json` và `test_predictions.csv` trong `ai/artifacts/`.

## 4.1. Kết quả huấn luyện và đánh giá trên dev

Chạy CNN tối đa 20 epoch, batch size 256, seed 42 trên CPU; early stopping dừng ở epoch 18, checkpoint tốt nhất theo macro-F1 được ghi nhận ở epoch 13.

| Chỉ số trên dev (1.950 ảnh) | Kết quả |
|---|---:|
| Accuracy | 92,21% |
| Macro precision | 90,38% |
| Macro recall | 88,97% |
| Macro F1 | 89,28% |
| Retrieval Recall@1 | 89,33% |
| Retrieval Recall@5 | 96,05% |

| Mã | Lớp | Precision | Recall | F1 | Số ảnh dev |
|---:|---|---:|---:|---:|---:|
| 0 | Áo thun/áo kiểu | 90,73% | 95,83% | 93,21% | 480 |
| 1 | Quần dài | 97,53% | 98,61% | 98,07% | 360 |
| 2 | Áo chui đầu | 92,36% | 84,67% | 88,35% | 300 |
| 3 | Váy | 93,67% | 92,50% | 93,08% | 240 |
| 4 | Áo khoác | 81,19% | 91,11% | 85,86% | 180 |
| 5 | Xăng-đan | 99,15% | 96,67% | 97,89% | 120 |
| 6 | Áo sơ mi | 60,00% | 35,00% | 44,21% | 60 |
| 7 | Giày thể thao | 97,75% | 96,67% | 97,21% | 90 |
| 8 | Túi | 97,26% | 98,61% | 97,93% | 72 |
| 9 | Bốt cổ ngắn | 94,12% | 100,00% | 96,97% | 48 |

Lớp 6 (áo sơ mi) yếu nhất; confusion matrix cho thấy 24/60 ảnh lớp này bị dự đoán thành lớp 0. Đây là giới hạn cần phân tích: lớp 6 có ít mẫu, còn ảnh 28×28 khó giữ chi tiết cổ áo và nẹp áo. Tập test không có nhãn nên không thể báo cáo accuracy test. Mô hình sinh dự đoán cho 1.950 ảnh test tại `ai/artifacts/test_predictions.csv`. So với checkpoint cũ chạy cùng tiền xử lý, accuracy tăng 6,97 điểm phần trăm, macro-F1 tăng 8,45 điểm, Recall@1 tăng 3,03 điểm và Recall@5 tăng 1,85 điểm; chi tiết tại `ai/artifacts/retrieval_comparison.json`.
## 5. Chức năng hiện thực

- Backend: đăng ký/đăng nhập, phân quyền người mua/người bán/quản trị viên, CRUD sản phẩm theo chủ sở hữu, tải ảnh sản phẩm, đánh giá và phản hồi, tạo đơn và tìm kiếm bằng ảnh.
- Web: người bán đăng sản phẩm kèm ảnh và phản hồi đánh giá; người mua đánh giá sản phẩm; danh sách/lọc/tìm sản phẩm, giỏ hàng, đặt hàng, checkout/IPN SePay và tìm kiếm bằng ảnh qua LAN.
- Desktop Python/Tkinter: đăng nhập/đăng ký/khôi phục mật khẩu bằng mã bảo mật; cửa hàng dạng lưới ảnh, hộp thoại chi tiết và sản phẩm tương tự; giỏ hàng, checkout, đơn hàng, chat, tìm bằng ảnh; chủ cửa hàng quản lý sản phẩm, ảnh và phản hồi đánh giá.
- Dữ liệu demo: 200 sản phẩm, chia đều cho 10 lớp, kèm ảnh được chọn từ tập train. Ảnh nguồn 28×28 được đặt lên nền vuông 512×512 để giao diện hiển thị ổn định; độ phân giải tăng không bổ sung chi tiết ảnh thật.
- Huấn luyện: đọc trực tiếp các CSV train/dev/test, lưu checkpoint và sinh báo cáo chỉ số.

## 6. Chạy hệ thống

Cài Python 3.10+, cài thư viện và huấn luyện trước:

```powershell
cd la-fashion-store
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python prepare_data.py
python ai\train.py --epochs 20 --batch-size 256 --seed 42
```


Trên máy chủ, bật MySQL trong XAMPP, tạo database `la_fashion_store`, rồi khởi động API và Web sau khi đặt `DB_HOST`, `DB_PORT`, `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `ADMIN_EMAIL`, `ADMIN_PASSWORD` và `AUTH_SECRET` như trong README. Dịch vụ bind lên `0.0.0.0`; MySQL/MariaDB của XAMPP là nguồn dữ liệu dùng chung. Nếu cần, cho phép TCP 8000 và 5173 trong Windows Firewall với profile Private.

Trên máy khách cùng LAN, mở Web tại `http://<IP-máy-chủ>:5173`; Web gọi API trên cùng IP. Để chạy Desktop trên máy khách, cài `requirements-desktop.txt`, mở `start_desktop.bat`, bấm **Máy chủ** và nhập `http://<IP-máy-chủ>:8000/api`. Địa chỉ được lưu riêng trên từng máy.
## 7. Giới hạn và công việc còn lại

Ảnh train 28×28 xám phù hợp bài toán benchmark nhưng không phản ánh ảnh chụp hàng hóa độ phân giải cao, ánh sáng và nền cửa hàng. Bộ 200 ảnh demo được phóng mượt lên khung vuông 512×512 để tránh biến dạng trong giao diện; phần phóng không thể phục hồi chi tiết đã thiếu ở ảnh gốc. Hệ thống đã có checkout SePay/IPN; cần chạy thử sandbox và toàn luồng trên máy đích. Nếu hướng tới tìm kiếm thương mại thực tế, cần thay ảnh demo bằng ảnh sản phẩm màu/độ phân giải cao có nhãn chính xác, đồng thời duy trì sao lưu database và thư mục ảnh.

## 8. Kết luận

Đề tài có mô hình CNN 10 lớp kết hợp contrastive learning, API trung tâm, Web client và Desktop client dùng chung danh mục sản phẩm. Trên dev, accuracy đạt 92,21%, macro-F1 89,28%, Recall@1 89,33% và Recall@5 96,05%. Kết quả giữa các lớp chưa đồng đều, rõ nhất là áo sơ mi (F1 44,21%). Tập test không có nhãn nên chỉ tạo dự đoán, không tính được chỉ số test. Cần bổ sung ảnh áo sơ mi và ảnh chụp sản phẩm thực tế để đánh giá gần môi trường sử dụng hơn.











