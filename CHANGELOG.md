# Changelog

Mọi thay đổi đáng chú ý của **VXNQR Smart Cleaner Pro** đều được ghi nhận tại đây.

## [1.2.0] - 2026-12-06

### Added
- Thêm mục menu **`[6] Ghim lối tắt Desktop + Icon`** và tệp thiết lập 1-click `Create-Desktop-Shortcut.bat` tự gắn logo `assets/icon.ico` + cờ chạy quyền Administrator.
- Thiết kế bộ nhận diện thương hiệu hoàn chỉnh: `assets/logo.png`, `assets/logo.svg`, `assets/icon.ico` (đa độ phân giải 16px–256px) và `assets/banner.png`.
- Bổ sung bộ tài liệu đầy đủ: `README.md`, `docs/SETUP-WINDOWS.md`, `docs/SAFETY-ARCHITECTURE.md` và quy trình kiểm thử tự động GitHub Actions (`.github/workflows/ci.yml`).
- Thêm hỗ trợ dọn an toàn `PHP Composer\cache` và `Windows\INetCache` (> 24h) ở Tầng 2.
- Thêm bảo vệ khóa cứng theo đuôi `.sqlite`, `.sqlite3`, `.db` ở Lớp 1 của Khiên bảo vệ.

### Changed
- Làm sạch hoàn toàn dữ liệu kiểm thử mẫu trong `--self-test` để sẵn sàng phát hành mã nguồn mở công khai.
- Thay `exit 0` bằng `return` cho các cờ CLI (`--self-test`, `--dry-run`, `--audit`, `--auto-safe`) đảm bảo khối `finally` luôn xóa sạch tệp tạm `.ps1` (`0` tệp sót lại).

## [1.1.0] - 2026-12-06

### Added
- Tích hợp Win32 Console Engine (`SetCurrentConsoleFontEx`, `SetConsoleOutputCP(65001)`, `ENABLE_VIRTUAL_TERMINAL_PROCESSING`) tự ép cửa sổ `conhost.exe` chuyển từ Raster Font sang TrueType `Cascadia Mono` / `Consolas` / `Lucida Console`, khắc phục triệt để 100% lỗi vỡ dấu tiếng Việt.
- Thiết kế lại toàn bộ giao diện **24-bit TrueColor ANSI**: thẻ bo góc tròn tự căn lề, thanh tiến trình dung lượng ổ đĩa đổi màu theo ngưỡng, huy hiệu trạng thái và chọn menu 1 phím không cần Enter.
- Tự căn giữa cửa sổ `100 × 28` và khử thanh cuộn ngang.

## [1.0.0] - 2026-12-06

### Added
- Phát hành bản đầu tiên dạng 1 tệp `.bat` độc lập không phụ thuộc ngoài.
- Pipeline dọn rác 5 tầng + Bộ quét Heuristic rác ngoài vùng (Tầng 4) + Khiên bảo vệ cứng 7 lớp.
- Gói tối ưu chuyên sâu Pro: gỡ `WindowsAppRuntime` cũ không phụ thuộc, khóa `FullLiveReportsMax = 0`, tắt NTFS Reserved Storage, dọn cache an toàn WSL2 Ubuntu, nén trong suốt WOF LZX.
- Bảng phân tích dung lượng ổ C (`--audit`) và công cụ tạo System Restore Point.
