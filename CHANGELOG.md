# Changelog

Mọi thay đổi đáng chú ý của **VXNQR Smart Cleaner Pro** đều được ghi nhận tại đây.

## [2.0.0] - 2026-12-07

### Added
- **Live Request Stream Engine (`REQ#001` → `REQ#NNN`)**:
  - Hiển thị luồng xử lý thời gian thực mượt mà ngay trên `cmd.exe` với dấu thời gian mili-giây (`HH:mm:ss.ff`), luồng tệp tiêu biểu (`[QUÉT TỆP]`, `[XÓA TỆP]`, `[KHIÊN]`, `[SẠCH 0B]`) và thanh trạng thái động giới hạn nhịp `55ms` không giật lag.
  - Bổ sung bộ chạy tiến trình nền bất đồng bộ `Invoke-ExternalWithSpinner` cho `DISM`, `compact`, `go clean` và `pnpm store prune` — chống treo cửa sổ console tuyệt đối.
- **Mô-đun mới `[4] Fix Lag & Tối ưu RAM / Mạng / FPS An toàn (Có Hoàn tác 1 chạm)`**:
  - Tích hợp Win32 `psapi.dll!EmptyWorkingSet` + `GetForegroundWindow` giải phóng nhanh bộ nhớ Working-Set RAM nền mà không ảnh hưởng ứng dụng đang dùng.
  - Tối ưu mạng không ngắt kết nối: `ipconfig /flushdns`, chặn cache DNS lỗi âm (`NegativeCacheTime=0`), chuẩn hóa `TCP Receive Auto-Tuning = normal`, mở khóa băng thông dự phòng QoS và đo trực tiếp độ trễ kết nối Cloudflare (`1.1.1.1:443`).
  - Tối ưu độ trễ phản hồi UI & ưu tiên GPU/MMCSS chuẩn tài liệu Microsoft (`MenuShowDelay=8`, `SystemResponsiveness=10`, `MMCSS Tasks\Games`), tự động sao lưu bản gốc ra `registry-default-backup.json` và tích hợp phím **`[U]` Hoàn tác 100% về mặc định gốc**.
  - Bộ chọn chế độ nguồn điện thông minh nhận diện Máy bàn (Desktop) vs Laptop (có Pin) và chống nhân bản trùng lặp GUID `Ultimate Performance`.
- **Chẩn đoán sức khỏe phần cứng S.M.A.R.T NVMe/SSD & Bảo vệ tuổi thọ NAND (Lớp khiên thứ 8)**:
  - Đọc trực tiếp model ổ đĩa hệ thống, chuẩn giao tiếp (`NVMe`/`SATA`), trạng thái S.M.A.R.T, nhiệt độ `°C`, độ mòn `Wear %`, số giờ chạy và trạng thái lệnh `TRIM`.
  - Bổ sung **Global Single-Instance Mutex** chặn chạy chồng 2 cửa sổ và cơ chế tự nhường quyền khi `Windows Update` (`SetupHost`/`TiWorker`) hoặc `msiexec` đang cài đặt.
  - Chế độ nén `WOF LZX` tự kiểm tra tỷ lệ nén hiện tại và **bỏ qua các thư mục SDK đã nén** để tránh ghi thừa lên SSD.
- **Mở rộng độ sâu 5 Tầng quét & Bộ nhận diện Heuristic v2.0 (7 chữ ký)**:
  - Thêm quét `SYSTEM Profile Temp` (x64/x86), `MoSetup`, `WindowsUpdate ETL`, `USOShared`, `Panther`, `Defender Scan History` cũ, `.NET CLR UsageLogs` (x64/x86), `Intel Driver Cache`, `NV_Cache`, `D3DSCache` (tự bỏ qua khi đang mở game/3D), `Unreal CrashReportClient`, `vcpkg\archives`, `Gradle build-cache & daemon logs`.
  - Thêm hỗ trợ trình duyệt & ứng dụng: `Opera GX`, `Yandex`, `Arc`, `Zen Browser`, `Waterfox`, `MS Teams` (New & Classic), `Slack`, `Zoom`, `Steam`, `Epic Games Launcher`, `OBS Studio` và `CapCut Logs` (khóa cứng bảo vệ `CapCut Projects` và `ZaloData`).
  - Heuristic Tầng 4 quét thêm `AppData\LocalLow`, nhận diện **WebView2 nhúng (`EBWebView`)** và **Service Worker `CacheStorage`**.
- **Tham số CLI mới**: `--ram-clean`, `--fix-lag-safe`, `--undo-tweaks`; cho phép chạy `--self-test` không cần hộp thoại UAC (mở rộng kiểm thử lên `25/25` đường dẫn khóa cứng + `6/6` đường dẫn rác hợp lệ).

### Changed
- Nâng cấp giao diện Menu chính lên 8 chức năng trực quan (`[0–7]`, khung `104 × 32`) hiển thị trực tiếp S.M.A.R.T SSD và mức sử dụng RAM ngay ở thẻ tiêu đề.
- Mở rộng Khiên bảo vệ khóa cứng thêm `Windows\Prefetch`, `puppeteer`, `ms-playwright`, `Cypress\Cache`, `CapCut\User Data\Projects`, `ZaloData` và `Unattend.xml`.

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

## [1.0.0] - 2026-12-06

### Added
- Phát hành bản đầu tiên dạng 1 tệp `.bat` độc lập không phụ thuộc ngoài.
- Pipeline dọn rác 5 tầng + Bộ quét Heuristic rác ngoài vùng (Tầng 4) + Khiên bảo vệ cứng 7 lớp.
