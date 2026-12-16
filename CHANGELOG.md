# Changelog

Mọi thay đổi đáng chú ý của **VXNQR Smart Cleaner Pro** đều được ghi nhận tại đây.

## [5.2.0] - 2026-12-17

### Added & Fixed (True Physical On-Disk Byte Engine & Per-File Junk Inspector)
- **Động cơ Đo Byte Vật Lý Thực Trên Ổ Cứng (`True Physical On-Disk Allocation`) — Khử 100% lỗi "báo GB ảo"**:
  - Chuyển toàn bộ lõi đo dung lượng (`app/core/common.py`, `quick_clean.py`, `mft.py`, `deep_disk.py`, `uninstaller.py` và `VXNQR-Smart-Cleaner-Pro.bat`) từ kích thước danh nghĩa `EOF / st_size` sang **byte vật lý thực sự cấp phát trên đĩa** qua Win32 `GetCompressedFileSizeW` và tổng **Data-Run Clusters không rỗng (`no > 0`) × `cluster_size`** trong bảng NTFS `$MFT` (hỗ trợ đồng thời cả `$DATA` thường và luồng nén hệ thống Windows 10/11 `WofCompressedData`).
  - **Khử trọn bộ 7 nguyên nhân gây "GB ảo" phổ biến trên Windows 10/11**:
    1. **Tệp thưa (`Sparse Files`) & Tệp nén hệ thống (`NTFS / WOF Compression`)**: Loại bỏ hoàn toàn phần "lỗ rỗng ảo" của `DeliveryOptimization`, `ChodevSandbox`, VHDX/mmap thưa và 86.000+ tệp nén WOF — giúp kết quả quét `$MFT` toàn ổ khớp **`>99.3%`** với dung lượng `Used` thật của Windows Explorer (không còn hiện tượng tổng quét vượt quá dung lượng ổ đĩa).
    2. **Khử trùng lặp Hardlink NTFS nội bộ (`(st_dev, st_ino)`) & Loại trừ Hardlink ngoại vi (`cnt_inside < st_nlink`)**: Không báo ảo hàng GB tại `uv\cache`, `pnpm\store`, `huggingface` khi tệp vẫn đang được hardlink vào `.venv` hoặc `node_modules` đang dùng (vì xóa 1 đầu link thực tế giải phóng `0 B`).
    3. **Lọc tệp đám mây chưa tải về máy (`OneDrive / iCloud / TeraBox Cloud-Only Placeholders`)**: Tự động bỏ qua tệp chỉ tồn tại trên mây (`0 B` vật lý).
    4. **Khử chồng lấn thư mục cha-con & khử trùng Inode xuyên suốt 18 danh mục Dọn nhanh**.
    5. **Bổ sung kho rác thật Windows 11 Delivery Optimization (`ServiceProfiles\NetworkService\...\DeliveryOptimization\Cache`)**, **Cache ứng dụng Desktop (`Spotify / Slack / Notion / Teams / Figma / Steam / Epic`)** và **GPU Shader Cache (`NVIDIA / AMD / Intel D3DSCache`)** — nâng Dọn nhanh lên **18 danh mục chuẩn xác**.
    6. **Đối soát dung lượng giải phóng thật sau khi xóa**: Đo byte vật lý trước/sau từng đường dẫn kết hợp chênh lệch `shutil.disk_usage` thực tế của ổ đĩa thay vì cộng ước tính danh nghĩa.
    7. **Xóa sổ dung lượng ảo từ Registry `EstimatedSize` cũ trong Gỡ tận gốc 9 tầng**: Ứng dụng mồ côi đã mất thư mục gốc hiển thị trung thực `Chỉ tàn dư` (hoặc đúng số KB tàn dư thật sau khi quét 9 tầng), đo byte vật lý song song đa luồng cho toàn bộ App đã cài & Tool Portable, và gắn dấu `~` minh bạch cho mục MSI chỉ có ước tính Registry.
- **Trình Soi Rác Từng Tệp 2 Tầng (`2-Tab Per-File & Folder Reconciliation Inspector`) & Giữ Tệp Lẻ Ngay Trong Hộp Thoại**:
  - Mọi danh mục có rác trong **Dọn nhanh** (kể cả **Thùng rác Windows** — tự giải mã cặp tệp `$I*` / `$R*` trong `$Recycle.Bin` để hiện tên gốc, đường dẫn gốc, ngày xóa và byte vật lý thật của từng tệp!) đều có nút **`Soi tệp`**.
  - **2 Tab minh bạch 100%**: Tab **`Từng tệp lớn nhất (Top 500)`** (kèm thanh `%`, nhãn `Sparse/Nén (danh nghĩa X MB)`, tooltip số byte chính xác tới từng byte, ô tìm kiếm tức thì, nút mở thẳng vị trí tệp trong Explorer) và Tab **`Theo thư mục nguồn (khớp 100%)`** cộng khớp từng byte với tổng danh mục.
  - **Tích chọn giữ lại từng tệp lẻ (`excluded_paths`)**: Cho phép bỏ tích bất kỳ tệp nào muốn giữ ngay trong bảng `Soi tệp`, tổng dung lượng dọn tự động trừ tức thì theo thời gian thực.
- **Nâng cấp Dọn chuyên sâu & Cây thư mục `$MFT`**:
  - Hạ ngưỡng chi tiết thư mục con từ `40 MB` xuống `1 MB`, bổ sung nút **`Soi Top 200 tệp lớn nhất`** trong bất kỳ thư mục nào, hiển thị minh bạch vùng **`Hệ thống tệp NTFS ($MFT / $UsnJrnl / $LogFile)`**, nhãn `Đã khử X GB ảo Sparse/WOF` và nút **`Dọn Thùng rác ngay`** ngay sau khi chuyển tệp vào Thùng rác.

## [5.1.0] - 2026-12-10

### Added & Fixed
- **Tự động nhận diện màn hình & DPI Per-Monitor V2 (`app/core/window_fit.py`)**: Tự đo vùng `rcWork` (trừ Taskbar) và tỷ lệ scale Windows (`100%` – `250%`) để căn giữa và chọn kích thước cửa sổ tối ưu cho mọi màn hình từ Laptop HD `1366×768` đến `2K` / `4K`.
- **Giao diện thích ứng 3 chế độ (`Compact` / `Standard` / `Wide`)**: Tinh chỉnh 12 điểm UX mượt mà, đồng bộ bộ lọc thông minh và sửa giải mã Tiếng Việt OEM cho Power Plan.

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
