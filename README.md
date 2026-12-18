# Thiết kế hệ thống camera nhúng theo dõi đối tượng được lựa chọn và truyền tín hiệu theo thời gian thực

## 1. Giới thiệu

Đồ án xây dựng hệ thống camera nhúng có khả năng phát hiện và theo dõi đối tượng do người dùng lựa chọn. Hệ thống sử dụng Raspberry Pi 5 để xử lý hình ảnh, điều khiển cụm camera Pan-Tilt và truyền dữ liệu theo thời gian thực đến giao diện Unity trên máy tính.

## 2. Kiến trúc hệ thống

Hệ thống gồm hai thành phần chính:

- **Raspberry Pi 5:** Thu nhận hình ảnh từ camera, xử lý nhận diện đối tượng bằng YOLO, điều khiển hai servo Pan-Tilt thông qua PCA9685 và truyền dữ liệu.
- **Máy tính (Dell G15):** Chạy giao diện Unity, cho phép người dùng tương tác và lựa chọn đối tượng theo dõi.

Hai thiết bị giao tiếp thông qua kết nối Ethernet.

## 3. Phần cứng sử dụng

| Thành phần | Thiết bị |
|---|---|
| Máy tính nhúng | Raspberry Pi 5 |
| Camera | Raspberry Pi Camera Module V2.1 |
| Bộ điều khiển servo | PCA9685 |
| Servo quay ngang | GS90 |
| Servo quay dọc | MG90S |
| Máy tính điều khiển | Dell G15 |

## 4. Công nghệ sử dụng

- Python
- OpenCV
- Ultralytics YOLO11n
- Flask
- Unity và C#
- TCP/IP
- I2C

## 5. Cấu trúc thư mục

```text
Embedded-Camera-Tracking/
├── pi/
│   └── Source code Raspberry Pi 5
├── unity/
│   └── Assets/
│       └── Scripts/
│           ├── TCPReceiver.cs
│           ├── UAVDashboard.cs
│           └── VideoStreamReceiver.cs
├── docs/
├── README.md
└── LICENSE
```

## 6. Trạng thái mã nguồn

- [x] Mã nguồn giao diện Unity.
- [X] Mã nguồn Python chạy trên Raspberry Pi 5.
- [ ] Hướng dẫn cài đặt môi trường.
- [ ] Tài liệu triển khai và kết nối hệ thống.

Mã nguồn Raspberry Pi 5 sẽ được cập nhật từ thiết bị thực tế để bảo đảm tính chính xác.

## 7. Mục đích repository

Repository được xây dựng nhằm lưu trữ, quản lý và chia sẻ mã nguồn phục vụ quá trình nghiên cứu, phát triển và triển khai đồ án.
