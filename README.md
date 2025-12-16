# 🏠 IoT Smart Home System For Studio Apartment

Dự án hệ thống nhà thông minh toàn diện bao gồm **Firmware** (ESP32), **Backend Server** (FastAPI + MySQL) và **Frontend Dashboard**.

## 📂 Cấu trúc dự án

* `Firmware/`: Mã nguồn cho vi điều khiển ESP32.
* `Backend/`: API Server sử dụng Python FastAPI & Docker.
* `Frontend/`: Giao diện web điều khiển và giám sát.

---

## 🚀 Hướng dẫn Cài đặt & Sử dụng

### 1️⃣ Thiết lập Firmware (ESP32)

Để bảo mật, mỗi thiết bị cần một **HashCode** riêng biệt. Bạn cần thực hiện theo quy trình sau:

#### Bước 1: Lấy HashCode của thiết bị
1.  Mở thư mục `Firmware/take_hashcode`.
2.  Nạp code này vào mạch ESP32 của bạn.
3.  Mở **Serial Monitor** (tốc độ `115200` baud).
4.  Copy chuỗi HashCode hiện ra trên màn hình.

#### Bước 2: Cấu hình kết nối
1.  Vào thư mục `Firmware/libraries/config`.
2.  Đổi tên file `config.example.h` thành `config.h`.
3.  Mở file `config.h` và cập nhật các thông số:
    * Dán **HashCode** vừa copy vào mục `HASHCODE`.
    * Điền tên WiFi và Mật khẩu (`WIFI_SSID`, `WIFI_PASSWORD`).
    * Cấu hình địa chỉ MQTT Broker và Server API.

#### Bước 3: Nạp chương trình chính
1.  Mở thư mục `Firmware/main`.
2.  Kiểm tra lại cấu hình và tiến hành nạp code (Upload) vào ESP32.
3.  Thiết bị sẽ tự động kết nối WiFi và gửi dữ liệu về Server.

---

### 2️⃣ Triển khai Backend (API Server)

Server được đóng gói hoàn toàn trong Docker, giúp việc cài đặt trở nên đơn giản trên mọi máy tính.

**Yêu cầu:** 
    Máy tính đã cài đặt [Docker Desktop](https://www.docker.com/).
    Cài WSL (Windows Subsystem for Linux) nếu sử dụng hệ điều hành Window.
    Build được project đơn giản bằng docker.

#### Bước 1: Cấu hình biến môi trường
Tại thư mục gốc của dự án:

1.  Copy file mẫu cấu hình:
    ```bash
    cp .env.example .env
    # Hoặc trên Windows CMD: copy .env.example .env
    ```
2.  Mở file `.env` vừa tạo và chỉnh sửa các thông số kết nối Database, MQTT, Email nếu cần thiết (hoặc giữ nguyên mặc định nếu chạy local).

#### Bước 2: Khởi chạy Server
Mở terminal tại thư mục gốc và chạy lệnh:

```bash
docker-compose up -d --build
#Lệnh này sẽ tự động tạo Database, cài đặt thư viện và khởi chạy API Server.
```
#### Bước 3: Kiểm tra hoạt động
    Truy cập Swagger UI để test API tại địa chỉ: 👉 http://localhost:8080/docs

---

### 3️⃣ Sử dụng Giao diện (Frontend)
Giao diện Web được thiết kế để kết nối trực tiếp với API Backend.
1.  Đảm bảo Backend đã chạy (đã thực hiện xong bước 2 ở trên).

2.  Vào thư mục Frontend.

3.  Mở file index.html bằng trình duyệt web bất kỳ (Chrome, Edge, Firefox...).

4.  Giao diện sẽ tự động tải dữ liệu từ API và hiển thị trạng thái các thiết bị.