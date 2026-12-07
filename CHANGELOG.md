# Changelog

Mọi thay đổi đáng chú ý của **VXNQR Smart Cleaner Pro** đều được ghi nhận tại đây.

## [3.0.0] - 2026-12-07

### Added
- **[Phần 1] Giao diện Đồ họa Cửa sổ Dark-Glass WPF nhúng trực tiếp trong 1 tệp `.bat` (`Hybrid WPF Dark-Glass GUI`)**:
  - Mở trực tiếp cửa sổ đồ họa Dark-Glass hiện đại khi nhấp đúp chuột (không cần cài `.exe`, không phụ thuộc thư viện ngoài), tích hợp nút chuyển tức thì **`>_ Chế độ CMD`** sang Menu Terminal TrueColor.
  - Kiến trúc đa luồng **Background PowerShell Runspace + `ConcurrentQueue` + `DispatcherTimer (45ms)`** giúp giao diện luôn mượt 60fps, hiển thị trực tiếp luồng **Live Request Stream Console** và tự khóa chống bấm chồng tác vụ.
  - Ba thẻ đo phần cứng thời gian thực trên đầu cửa sổ (`Ổ đĩa C:`, `RAM trực tiếp` tự làm mới + nút `⚡ Thu RAM`, và `Sức khỏe S.M.A.R.T SSD/NVMe`).
- **[Phần 2] Chế độ `Dev & Creator Workspace Cleaner` (Dọn rác dự án cũ giữ 100% mã nguồn)**:
  - Dò tìm thông minh `node_modules`, Rust `target`, `.next`, `.nuxt`, `.svelte-kit`, `.turbo`, `.parcel-cache`, `.gradle`, `__pycache__`, `.pytest_cache`, `.mypy_cache`, `.ruff_cache` có xác thực tệp manifest (`package.json`, `Cargo.toml`, `build.gradle`).
  - Tính chính xác số ngày dự án không hoạt động theo thời điểm sửa mã nguồn cuối cùng, hỗ trợ bảng tích chọn từng dự án và tháo gỡ an toàn liên kết Junction (`pnpm`) mà không đi xuyên sang thư mục đích.
- **[Phần 3] Trình Quản lý Khởi động cùng Windows (`Startup Impact Manager` kèm JSON Vault)**:
  - Quét `HKCU/HKLM Run`, trạng thái `Task Manager StartupApproved` và `Startup Folder`, đánh giá mức tác động khởi động (`CAO / TRUNG BÌNH / THẤP`).
  - Tự động khóa cứng bảo vệ (`🔒 BẢO VỆ`) cho Windows Defender, Driver Âm thanh/Đồ họa và bộ gõ Tiếng Việt (`UniKey` / `EVKey` / `ctfmon`).
  - Lưu nguyên trạng mọi mục tạm tắt vào `startup-vault.json` & `startup-disabled-links` để bật lại 1 chạm bất kỳ lúc nào.
- **[Phần 4] Bác sĩ Tự Chữa Lỗi Windows 1 Chạm (`Windows Self-Healing Doctor`)**:
  - Tự phát hiện và gỡ **Proxy nội bộ chết (`127.0.0.1:PORT`)** gây mất mạng sau khi tắt VPN/Proxy (giữ nguyên nếu Proxy đang chạy thật), làm mới DNS/NetBIOS và kiểm tra kết nối HTTPS `1.1.1.1` / `8.8.8.8`.
  - Chữa lỗi Icon trắng / đơ thanh Taskbar (tái tạo Icon Cache & khởi động lại sạch `explorer.exe`), sửa kẹt dịch vụ Windows Update (`cryptSvc / BITS / wuauserv`), và quét/vá tệp hệ thống (`DISM Health` + `SFC /scannow`).
- **[Phần 5] Tự động Kiểm tra & Cập nhật Phiên bản Mới từ GitHub Releases (`1-Click OTA Update`)**:
  - Truy vấn API GitHub Releases qua `TLS 1.2`, kiểm định 3 tầng bắt buộc trước khi cập nhật (**cấu trúc marker + mã băm `SHA-256` + `0` lỗi cú pháp PowerShell 5.1 AST**) và tự động sao lưu bản cũ.
- **Tự động thu hồi tệp `.ps1` mồ côi** trong `%TEMP%` từ các phiên cũ bị đóng đột ngột qua nút `[X]`.
- **Tham số CLI mới**: `--gui`, `--cmd` / `--cli`, `--check-update`, `--doctor-net`; mở rộng `--self-test` lên **37 kịch bản kiểm định an toàn**.

## [2.0.0] - 2026-12-07

### Added
- **Live Request Stream Engine (`REQ#001` → `REQ#NNN`)** và bộ chạy tiến trình nền bất đồng bộ `Invoke-ExternalWithSpinner`.
- **Mô-đun Fix Lag & Tối ưu RAM / Mạng / FPS An toàn** kèm sao lưu JSON gốc và Hoàn tác 1 chạm.
- **Chẩn đoán S.M.A.R.T NVMe/SSD & Khiên bảo vệ thứ 8** (Global Mutex, Active Update Guard, tránh nén WOF LZX trùng lặp bảo vệ NAND SSD).
- Mở rộng 5 tầng quét sâu & Heuristic 7 chữ ký (`EBWebView`, `Service Worker`).

## [1.2.0] - 2026-12-06

### Added
- Thêm mục tạo lối tắt Desktop gắn Icon Logo, bộ nhận diện thương hiệu, tài liệu đầy đủ và GitHub Actions Windows CI.

## [1.1.0] - 2026-12-06

### Added
- Win32 Console Engine tự ép font TrueType Unicode `Cascadia Mono` / `Consolas` chuẩn Tiếng Việt 100% & giao diện TrueColor ANSI.

## [1.0.0] - 2026-12-06

### Added
- Phát hành bản đầu tiên dạng 1 tệp `.bat` độc lập với 5 tầng dọn rác & Khiên bảo vệ 7 lớp.
