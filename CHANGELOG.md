# Changelog

Mọi thay đổi đáng chú ý của **VXNQR Smart Cleaner Pro** đều được ghi nhận tại đây.

## [4.0.0] - 2026-12-08

### Added
- **Động cơ Gỡ Phần Mềm & Tool Portable Tận Gốc 9 Tầng (`9-Scope Deep Uninstaller & Smart Path Hunter`)**:
  - **Smart Path Hunter (`Resolve-SmartInstallLocation`)**: Tự động mò và khôi phục đường dẫn cài đặt thật kể cả khi ứng dụng bỏ trống `InstallLocation` trong Registry thông qua đối chiếu chéo `DisplayIcon`, `UninstallString`, bảng chỉ mục Shortcut `.LNK` toàn máy (Desktop & Start Menu) và chữ ký PE `FileVersionInfo` (`ProductName` / `CompanyName`), đồng thời lọc bỏ các trình chạy chung (`msiexec.exe`, `steam.exe`, `rundll32.exe`, `cmd.exe`, `powershell.exe`) để không bao giờ trỏ nhầm vào thư mục gốc `Steam` hay `System32`.
  - **Tự phát hiện Phần mềm Mồ Côi (`👻 TÀN DƯ MỒ CÔI`) & Công cụ Portable (`📦 PORTABLE`)**: Hợp nhất danh mục từ 3 nhánh Registry (`HKLM x64`, `HKLM WOW6432Node`, `HKCU`) cùng các công cụ Portable ngoài Registry; tự gắn cờ mồ côi khi tệp `Uninstall.exe` và thư mục gốc đã bị xóa thủ công để dọn sạch tàn dư còn kẹt trong 1 chạm.
  - **Truy vết trực tiếp mọi Tool bất kỳ (`🎯 Trỏ .EXE / .LNK` & `📂 Trỏ Thư Mục Tool`)**: Cho phép chọn trực tiếp bất kỳ tệp `.exe`, lối tắt `.lnk` hoặc thư mục công cụ nào trên bất kỳ ổ đĩa nào (`C:`, `D:`, `E:`...), tự khớp ngược khóa `Uninstall` nếu có và quét đủ 9 tầng dấu vết.
  - **Quét sâu & Diệt sạch 9 Tầng Tàn Dư kèm chấm điểm Độ Tin Cậy (`90%–99%`)**:
    1. Thư mục cài đặt gốc (tự đóng gọn các tiến trình đang khóa trong thư mục ứng dụng trước khi gỡ).
    2. `AppData` (`Local`, `Roaming`, `LocalLow`, `Local\Programs`, `*-updater`) & `ProgramData`.
    3. Thư mục cấu hình ẩn `.dotfolder` trong `UserHome`.
    4. Lối tắt `.LNK` mồ côi trên Desktop & Start Menu (đối chiếu `TargetPath` thực tế).
    5. Khóa tự khởi động cùng Windows (`HKCU / HKLM Run`).
    6. Tác vụ ngầm `Task Scheduler` trỏ vào ứng dụng.
    7. Dịch vụ `Windows Services` mồ côi trỏ vào thư mục ứng dụng.
    8. Tệp `CrashDumps` riêng của ứng dụng.
    9. Khóa Registry tàn dư (`Uninstall`, `App Paths`, `HKCU / HKLM Software`).
  - **Chốt Chống Xóa Nhầm Tuyệt Đối & Tự Sao Lưu `.REG`**:
    - Khóa cứng (`🔒 HỆ THỐNG`) các thành phần cốt lõi của Windows, `.NET / VC++ Redistributable`, `Edge WebView2`, Driver phần cứng, WSL và các IDE / công cụ AI (`Antigravity`, `Claude`, `OpenCode`, `Codex`, `VS Code`...).
    - Bộ lọc `GenericSoftwareTokens` chống trùng lặp từ khóa ngắn / tên hãng lớn (ngăn va chạm chéo như `"Go 1.23"` với `Google Chrome`) + kiểm tra độ sâu thư mục `Test-IsSafeSpecificAppDir`.
    - Tự động xuất tệp sao lưu Registry `.reg` vào `%LOCALAPPDATA%\VXNQR-Cleaner\backups\uninstall-<slug>-<timestamp>.reg` trước khi xóa bất kỳ khóa Registry tàn dư nào.
- **Tích hợp đồng bộ trên cả Giao diện Dark-Glass WPF GUI (`Tab 03 · Gỡ Phần Mềm Tận Gốc ★`), Menu CMD (`Phím [X]`) và CLI (`--scan-uninstall="..."`)**.
- **Mở rộng `--self-test` lên 45 kịch bản kiểm định an toàn (`25` đường dẫn khóa cứng + `6` đường dẫn rác + `14` chốt bảo vệ mô-đun v4.0)**.

## [3.0.0] - 2026-12-07

### Added
- **[Phần 1] Giao diện Đồ họa Cửa sổ Dark-Glass WPF nhúng trực tiếp trong 1 tệp `.bat` (`Hybrid WPF Dark-Glass GUI`)**:
  - Mở trực tiếp cửa sổ đồ họa Dark-Glass hiện đại khi nhấp đúp chuột (không cần cài `.exe`, không phụ thuộc thư viện ngoài), tích hợp nút chuyển tức thì **`>_ Chế độ CMD`** sang Menu Terminal TrueColor.
  - Kiến trúc đa luồng **Background PowerShell Runspace + `ConcurrentQueue` + `DispatcherTimer (45ms)`** giúp giao diện luôn mượt 60fps, hiển thị trực tiếp luồng **Live Request Stream Console** và tự khóa chống bấm chồng tác vụ.
  - Ba thẻ đo phần cứng thời gian thực trên đầu cửa sổ (`Ổ đĩa C:`, `RAM trực tiếp` tự làm mới + nút `⚡ Thu RAM`, và `Sức khỏe S.M.A.R.T SSD/NVMe`).
- **[Phần 2] Chế độ `Dev & Creator Workspace Cleaner` (Dọn rác dự án cũ giữ 100% mã nguồn)**.
- **[Phần 3] Trình Quản lý Khởi động cùng Windows (`Startup Impact Manager` kèm JSON Vault)**.
- **[Phần 4] Bác sĩ Tự Chữa Lỗi Windows 1 Chạm (`Windows Self-Healing Doctor`)**.
- **[Phần 5] Tự động Kiểm tra & Cập nhật Phiên bản Mới từ GitHub Releases (`1-Click OTA Update`)**.
- **Tự động thu hồi tệp `.ps1` mồ côi** trong `%TEMP%` từ các phiên cũ bị đóng đột ngột qua nút `[X]`.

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
