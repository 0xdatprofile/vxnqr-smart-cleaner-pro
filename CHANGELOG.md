# Changelog

Mọi thay đổi đáng chú ý của **VXNQR Smart Cleaner Pro** đều được ghi nhận tại đây.

## [5.0.0] - 2026-12-10

### Added
- **Ra mắt Kiến trúc Song Song 2 Phiên Bản trong cùng Repo**:
  - **Bản Desktop App Hiện Đại (`VXNQR-Smart-Cleaner-Pro.exe` · ~19.3 MB Portable + Inno Setup `Setup.exe`)**: Xây dựng bằng **React 19 + TypeScript + Tailwind CSS v4 + `@phosphor-icons/react` + Font Tiếng Việt ngoại tuyến `Google Sans Flex` + PyWebView (Edge WebView2)** kèm thanh tiêu đề Windows DWM Sáng/Tối tự đồng bộ màu nền.
  - **Giao diện Độc quyền `Obsidian & Aurora Cyan/Emerald`**: Chuyển mượt **2 chế độ Tối (`Obsidian`) / Sáng (`Porcelain`)**, bộ đếm `BigNum` mượt 60fps, thanh phân bổ rác phân đoạn đa màu, thẻ Accordion mở rộng, thanh tác vụ nổi kính mờ và ngăn kéo **Live Request Stream (`REQ#001`...)** đóng/mở gọn gàng ở cạnh dưới.
- **Động cơ Quét Toàn Ổ Siêu Tốc Đọc Thẳng Bảng NTFS `$MFT` (`app/core/mft.py` & `deep_disk.py`)**:
  - Quét toàn bộ ổ đĩa (`C:\`, `D:\`, `E:\`...) trong vài giây để vận hành đồng thời **Tab `Dọn chuyên sâu`** (8 nhóm: `Build code`, `Cache lập trình`, `AI & model`, `Docker / máy ảo`, `Tải về & bộ cài`, `Video`, `Game`, `Hệ thống`) và **Tab `Cây thư mục` + Top 400 File lớn nhất**.
  - Hỗ trợ **chuyển vào Thùng rác Windows** (bằng Win32 `SHFileOperationW` không cần thư viện ngoài, tự kiểm tra tràn `MaxCapacity`) hoặc **Xóa vĩnh viễn** kèm hộp thoại cảnh báo rủi ro (`assess_delete_batch_risks`) yêu cầu nhập `ok` với thao tác nhạy cảm.
- **Nâng cấp Dọn Nhanh 16 Danh Mục Siêu Tốc (`~1.6s`) & Khắc phục triệt để các lỗi thường gặp**:
  - Chuẩn hóa đường dẫn dài Win32 (`GetLongPathNameW`) chống lỗi đếm trùng 2× `%TEMP%` (`ADMINI~1` vs `Administrator`).
  - Bổ sung: **File trùng 3 tầng SHA-256** (`Downloads`/`Desktop`, so từng byte trước khi xóa), **Phiên bản phần mềm cũ** (có kiểm tra tiến trình đang chạy thật để không xóa bản Chrome/Edge đang mở), **Bộ cài cập nhật bỏ quên** (`GoogleUpdater crx_cache`, `EdgeUpdate`, Squirrel `.nupkg` — khóa cứng AI updaters), **Browser CRX/Dawn Cache**, **Zalo PC** (tách Cache an toàn & Media), **Docker Prune + Thu nhỏ `docker_data.vhdx`** và **HuggingFace Hub AI Models** (đọc tên `org/model` từ `.refs`).
- **Nâng cấp Đột phá cho Gỡ Phần Mềm Tận Gốc 9 Tầng**:
  - Tích hợp giải mã **ROT13 `UserAssist`** hiển thị chính xác *"Mở lần cuối XX ngày trước"* + bộ lọc `Tất cả / Mồ côi / >60 ngày / Portable` + **Trích xuất Icon `.exe` thật bằng Win32 GDI**.
- **Bảng Sức Khỏe Phần Cứng S.M.A.R.T Đa Ổ Cứng (`app/core/hardware.py`)**: Hiển thị toàn bộ ổ vật lý (`NVMe`, `SATA SSD`, `USB SSD`, `HDD`), `% Sức khỏe NAND`, `Nhiệt độ & Đỉnh`, `Giờ hoạt động`, `Lỗi đọc/ghi`, `TRIM` và dung lượng mọi phân vùng.
- **Nâng cấp đồng bộ Bản 1 Tệp Portable (`VXNQR-Smart-Cleaner-Pro.bat` v5.0)**: Bổ sung quét `GoogleUpdater crx_cache`, `EdgeUpdate`, `component_crx_cache`, `extensions_crx_cache`, `GraphiteDawnCache`, bảo vệ `ms-playwright-go` & `@opencodedesktop-updater` (**46/46 kịch bản `--self-test`**).
- **Mở rộng CI & Tự động hóa Build**: Thêm `.github/workflows/build.yml` tự động build `.exe` + `Setup.exe` (Inno Setup 6) và mở rộng `.github/workflows/ci.yml` kiểm định đồng thời cả `.bat` (`46/46`), Python Core (`45/45`) và React/TypeScript build.

## [4.0.0] - 2026-12-08

### Added
- Ra mắt động cơ **Gỡ Phần Mềm & Tool Portable Tận Gốc 9 Tầng (`Smart Path Hunter`)**, bắt phần mềm mồ côi, trỏ trực tiếp `.EXE`/`.LNK`/Thư mục bất kỳ, chống xóa nhầm 5 lớp và tự sao lưu `.REG`.

## [3.0.0] - 2026-12-07

### Added
- Giao diện Dark-Glass WPF nhúng trong 1 tệp `.bat`, Dev & Creator Workspace Cleaner, Startup Impact Manager (JSON Vault), Windows Self-Healing Doctor và 1-Click GitHub OTA Update.

## [2.0.0] - 2026-12-07

### Added
- Live Request Stream (`REQ#001`...), Fix Lag & tối ưu RAM/Mạng/FPS an toàn kèm Hoàn tác 1 chạm, chẩn đoán S.M.A.R.T SSD & Khiên bảo vệ thứ 8.

## [1.0.0 - 1.2.0] - 2026-12-06

### Added
- Phát hành bản 1 tệp `.bat` Portable với Win32 TrueType `Cascadia Mono` chuẩn Tiếng Việt 100%, 5 tầng dọn rác & Khiên 7 lớp.
