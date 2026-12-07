<div align="center">

<img src="assets/banner.png" alt="VXNQR Smart Cleaner Pro Banner" width="100%" />

<br/>

<img src="assets/logo.png" alt="VXNQR Smart Cleaner Pro Logo" width="92" />

# VXNQR Smart Cleaner Pro v2.0

**Công cụ quét sâu, dọn rác ổ đĩa C & tối ưu Fix Lag / RAM / Mạng an toàn cho Windows 10 / 11 — Đóng gói duy nhất 1 tệp `.bat` Portable, Live Request Log mượt mà trên `cmd`, chuẩn Tiếng Việt có dấu 100%, tích hợp Khiên bảo vệ cứng 8 lớp & Bảo vệ tuổi thọ SSD/NVMe.**

[![Windows 10/11](https://img.shields.io/badge/Windows-10%20%7C%2011-0078D6?style=for-the-badge&logo=windows&logoColor=white)](docs/SETUP-WINDOWS.md)
[![Version](https://img.shields.io/badge/Version-v2.0-00D9FF?style=for-the-badge)](CHANGELOG.md)
[![Zero Dependencies](https://img.shields.io/badge/Portable-1%20Single%20.BAT-4ADE80?style=for-the-badge)](#cài-đặt--chạy-nhanh-30-giây)
[![Safety CI](https://github.com/0xdatprofile/vxnqr-smart-cleaner-pro/actions/workflows/ci.yml/badge.svg)](https://github.com/0xdatprofile/vxnqr-smart-cleaner-pro/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-A855F7?style=for-the-badge)](LICENSE)

[![Featured on Chợ Dev](https://chodev.pro/api/badges/vxnqr-smart-cleaner-pro?theme=light)](https://chodev.pro/p/vxnqr-smart-cleaner-pro?utm_source=chodev_badge&utm_medium=readme&utm_campaign=featured_on_chodev&ref=badge-vxnqr-smart-cleaner-pro)

[Cài đặt nhanh](#-cài-đặt--chạy-nhanh-30-giây) · [Điểm mới v2.0](#-điểm-mới-đột-phá-ở-bản-v20) · [Tính năng chuyên sâu](#-tính-năng-chuyên-sâu) · [Khiên bảo vệ 8 lớp](#-khiên-bảo-vệ-cứng-8-lớp--bảo-vệ-tuổi-thọ-ssd) · [Hướng dẫn Windows](docs/SETUP-WINDOWS.md) · [Kiến trúc an toàn](docs/SAFETY-ARCHITECTURE.md)

</div>

---

## Giao diện thực tế v2.0 (TrueColor ANSI · Live Request Stream · Tiếng Việt 100%)

<div align="center">
  <img src="assets/preview-menu.png" alt="VXNQR Smart Cleaner Pro v2.0 Main Menu" width="860" />
  <br/><br/>
  <img src="assets/preview-live-log.png" alt="VXNQR Smart Cleaner Pro v2.0 Live Request Stream Log" width="860" />
</div>

> Tự động ép cửa sổ `conhost.exe` chuyển từ Raster Font cũ sang **TrueType `Cascadia Mono`** (dự phòng `Consolas` / `Lucida Console` trên Windows 10 cũ) qua Win32 API `SetCurrentConsoleFontEx`, hiển thị **100% tiếng Việt có dấu sắc nét**, chỉ số S.M.A.R.T NVMe/SSD trực tiếp trên thanh tiêu đề và **Live Request Log (`REQ#001`...)** thời gian thực mượt mà không giật khung hình.

---

## Điểm mới đột phá ở bản v2.0

1. **Live Request Stream Engine (`REQ#001` → `REQ#NNN`)**:
   - Hiển thị trực tiếp từng yêu cầu quét/dọn theo thời gian thực trên `cmd.exe` kèm mã `REQ#`, dấu thời gian mili-giây (`HH:mm:ss.ff`), luồng tệp tiêu biểu (`[QUÉT TỆP]`, `[XÓA TỆP]`, `[KHIÊN]`, `[SẠCH 0B]`) và thanh trạng thái động mượt mà (giới hạn nhịp 55ms chống nghẽn I/O).
   - Chạy bất đồng bộ cho các tiến trình hệ thống (`DISM`, `compact`, `go clean`, `pnpm`) kèm đồng hồ đếm giây trực tiếp — cửa sổ `cmd` không bao giờ bị đơ đứng hình.
2. **Khiên bảo vệ nâng cấp lên 8 Lớp + Bảo vệ tuổi thọ SSD/NVMe & Chống xung đột**:
   - Đọc trực tiếp cảm biến **S.M.A.R.T ổ cứng** (`BusType NVMe/SATA`, `HealthStatus`, `Nhiệt độ °C`, `Độ mòn Wear %`, `Giờ hoạt động`, trạng thái `TRIM`).
   - **Global Single-Instance Mutex** chặn chạy chồng 2 cửa sổ gây xung đột + Tự phát hiện `Windows Update` / `msiexec` đang cài đặt để nhường quyền an toàn.
   - **Chống ghi thừa hại SSD**: Khóa cứng `Windows\Prefetch`, không bao giờ Defrag SSD, và tự kiểm tra tỷ lệ nén WOF trước khi chạy `LZX` để bỏ qua thư mục đã nén (`0` lượt ghi NAND dư thừa).
3. **Mở rộng độ sâu 5 Tầng quét + Heuristic v2.0 (7 chữ ký kỹ thuật xác thực)**:
   - Bổ sung quét `SYSTEM Profile Temp` (x64/x86), `MoSetup`, `USOShared`, `Panther`, `.NET CLR UsageLogs` (hàng chục nghìn tệp `.log` nhỏ gây nghẽn bảng MFT), `Intel Driver Cache`, `NV_Cache`, `D3DSCache` (chỉ khi không chạy game/3D), `Gradle`, `vcpkg`, cùng trình duyệt/ứng dụng mới (`Opera GX`, `Yandex`, `Arc`, `Zen`, `Waterfox`, `MS Teams`, `Slack`, `Zoom`, `Steam`, `Epic`, `OBS`, `CapCut Logs` giữ nguyên 100% Project/Draft).
   - Heuristic Tầng 4 bổ sung nhận diện **WebView2 nhúng (`EBWebView`)** và **Service Worker HTTP `CacheStorage`** của hàng trăm ứng dụng bên thứ 3 trên cả `Local`, `Roaming` và `LocalLow`.
4. **Mô-đun mới `[4]` — Trung tâm Fix Lag & Tối ưu RAM / Mạng / Độ trễ an toàn (Có Hoàn tác 1 chạm)**:
   - **Thu hồi RAM tức thì (`Win32 EmptyWorkingSet`)**: Giải phóng hàng GB bộ nhớ Working-Set nền rảnh rỗi trong 2 giây, tự bỏ qua cửa sổ đang dùng và tiến trình nhân Windows (`0%` văng ứng dụng).
   - **Giảm trễ Mạng & Đo Ping thực tế**: Làm sạch DNS (`flushdns`), tắt lưu cache DNS lỗi âm (`NegativeCacheTime = 0`), khôi phục chuẩn `TCP Auto-Tuning = normal` và mở khóa dự phòng băng thông QoS.
   - **Tối ưu phản hồi UI & Đa phương tiện/Game (`MMCSS` chuẩn Microsoft)** kèm **Tự động sao lưu JSON bản gốc (`registry-default-backup.json`)** và phím **`[U]` Hoàn tác 100% về mặc định gốc**.

---

## Tại sao nên dùng VXNQR Smart Cleaner Pro?

| Đặc điểm | Công cụ dọn rác / Gói `.reg` Fix Lag trôi nổi | **VXNQR Smart Cleaner Pro v2.0** |
| :--- | :--- | :--- |
| **Cài đặt & Minh bạch** | Cài `.exe` đóng kín, chạy nền hoặc mã hóa Base64 | **1 tệp `.bat` văn bản mở 100%**, không cài đặt, không chạy nền |
| **Hiển thị quá trình chạy** | Thanh loading mù mờ, không rõ đang xóa gì | **Live Request Stream (`REQ#001`...)** chi tiết tới từng mục & mili-giây |
| **An toàn cho Dev & AI** | Dễ xóa nhầm `.md`, dữ liệu IDE, WSL, Playwright, Cookie | **Khiên 8 lớp khóa cứng** `*.md`, AI Coding Tools, Cookie, DB, Dự án & Core OS |
| **Tuổi thọ ổ cứng SSD** | Xóa bừa `Prefetch`, chạy nén/defrag lặp lại làm mòn NAND | **Đọc S.M.A.R.T NVMe, giữ TRIM chuẩn, tự bỏ qua thư mục đã nén WOF** |
| **Độ an toàn khi Fix Lag** | Sửa sai `MTU`, tắt `Hyper-V/WSL2`, tắt Máy in/Defender, `AutoEndTasks=1` mất file chưa lưu | **100% thông số chuẩn Microsoft**, không phá WSL/Mạng/Máy in, **có Hoàn tác 1 chạm** |

---

## Cài đặt & Chạy nhanh (30 giây)

### Cách 1 — Tải duy nhất 1 tệp `.bat` (Nhanh nhất)

1. Tải trực tiếp tệp [`VXNQR-Smart-Cleaner-Pro.bat`](https://raw.githubusercontent.com/0xdatprofile/vxnqr-smart-cleaner-pro/main/VXNQR-Smart-Cleaner-Pro.bat) (hoặc tải từ mục [**Releases v2.0.0**](https://github.com/0xdatprofile/vxnqr-smart-cleaner-pro/releases/latest)).
2. Lưu ra **Desktop** → **Nhấp đúp chuột** để chạy (tự động xin quyền Administrator qua UAC).
3. Bấm phím **`1`** để **Quét thử (Dry-Run — 0% xóa)** xem trực tiếp luồng Live Request Log, bấm **`2`** để **Dọn thông minh an toàn**, hoặc bấm **`4`** để **Giải phóng RAM & Fix Lag an toàn**.

> **Lưu ý Windows SmartScreen:** Với mọi tệp `.bat` tải từ Internet, Windows có thể hiện cảnh báo xanh *"Windows protected your PC"*. Bạn chỉ cần bấm **More info** → **Run anyway** (hoặc chuột phải vào tệp → **Properties** → tích **Unblock** → **OK**). Xem hướng dẫn chi tiết tại [docs/SETUP-WINDOWS.md](docs/SETUP-WINDOWS.md).

### Cách 2 — Cài đặt đầy đủ kèm Icon Logo đẹp trên Desktop (Khuyên dùng)

```powershell
git clone https://github.com/0xdatprofile/vxnqr-smart-cleaner-pro.git
cd vxnqr-smart-cleaner-pro
.\Create-Desktop-Shortcut.bat
```

*(Hoặc tải **Code → Download ZIP**, giải nén rồi nhấp đúp **`Create-Desktop-Shortcut.bat`** — lối tắt kèm **Icon Logo** và quyền **Administrator** sẽ xuất hiện ngay trên Desktop!)*

---

## Tính năng chuyên sâu

### 8 chức năng chính trong menu (bấm trực tiếp phím `0`–`7`, không cần Enter)

| Phím | Chế độ | Mô tả chi tiết |
| :---: | :--- | :--- |
| **`[1]`** | **Quét thử chuyên sâu (Dry-Run)** | Quét đủ 5 tầng mở rộng + Heuristic v2.0 kèm **Live Request Log** chi tiết — **0% xóa tệp**. |
| **`[2]`** | **Dọn thông minh an toàn ★** | **Khuyên dùng hằng tuần.** Dọn sạch 5 tầng rác kỹ thuật + 7 chữ ký Heuristic ngoài vùng, tự bỏ qua app/trình duyệt đang mở. |
| **`[3]`** | **Tối ưu chuyên sâu Pro** | Chạy mục `[2]` + gỡ `Microsoft.WindowsAppRuntime` mồ côi + hỏi xác nhận `[Y/N]` cho: Khiên chặn dump GPU 18 GB, tắt NTFS Reserved Storage (khi ổ C trống > 80 GB), dọn cache WSL2 Ubuntu, và **Nén WOF LZX thông minh** (tự bỏ qua thư mục đã nén). |
| **`[4]`** | **Fix Lag & Tối ưu RAM / Mạng / FPS** | **MỚI v2.0:** Thu hồi Working-Set RAM tức thì (`EmptyWorkingSet`), làm sạch DNS & đo Ping `1.1.1.1`, tối ưu độ trễ UI/MMCSS chuẩn Microsoft, chọn Power Plan thông minh (Desktop vs Laptop) và **Hoàn tác 100% về mặc định gốc `[U]`**. |
| **`[5]`** | **Sức khỏe S.M.A.R.T & Phân tích C:** | Chẩn đoán chỉ-đọc: Nhiệt độ/Độ mòn NAND NVMe/SSD, trạng thái TRIM, VSS, `hiberfil.sys`, Top 10 thư mục, Top 10 tệp ≥ 300 MB và gợi ý thư mục AppData cũ > 120 ngày. |
| **`[6]`** | **Tạo điểm khôi phục hệ thống** | Tạo nhanh 1 **System Restore Point** sạch bảo vệ Windows. |
| **`[7]`** | **Ghim lối tắt Desktop + Icon** | Tự động tạo lối tắt trên Desktop gắn sẵn Logo `assets\icon.ico` và cờ chạy quyền Administrator. |
| **`[0]`** | **Thoát chương trình** | Tự động giải phóng khóa Mutex và dọn sạch 100% tệp engine tạm trong `%TEMP%`. |

---

## Khiên bảo vệ cứng 8 lớp & Bảo vệ tuổi thọ SSD

Mọi thao tác xóa đều bắt buộc đi qua cổng kiểm duyệt duy nhất `Invoke-SafeCleanPath`:

```mermaid
flowchart LR
    A["Ứng viên cần dọn"] --> M{"Lớp 8: Mutex & Update/SSD Guard?"}
    M -- Đang bận --> S["Nhường quyền an toàn"]
    M -- Sẵn sàng --> B{"Lớp 1-3: Vùng cấm AI / *.md / Cookie / DB / Mã nguồn?"}
    B -- Có --> X["CHẶN CỨNG & Hiện log KHIÊN"]
    B -- Không --> D{"Lớp 4-6: Symlink / App đang chạy / Chưa đủ tuổi?"}
    D -- Có --> S
    D -- Không --> OK["Thực thi + Live Request Log + Đối chiếu *.md trước/sau"]
```

- **Khóa cứng tuyệt đối cho lập trình viên & AI Agents**: Toàn bộ `*.md` / `*.markdown`, `*.sqlite*`, `*.db`, `.gemini`, `.claude`, `.codex`, `.opencode`, `.config\opencode`, `.local\share\opencode`, `.local\share\claude`, `.antigravity`, `.antigravity-ide`, `.agents`, `.cursor`, `.windsurf`, `.vscode`, `.continue`, `.aider`, `.roo`, `.kilo`, `.cline`, `JetBrains`, `agentmemory`, `skills`, `puppeteer`, `ms-playwright`, `Cypress`.
- **Khóa cứng dữ liệu cá nhân & dự án sáng tạo**: `Desktop`, `Documents`, `Downloads`, `Pictures`, `Videos`, `Music`, `OneDrive`, `CapCut Projects`, `ZaloData`, `.ssh`, `.gnupg`, `.aws`, `.kube`, `Windows\Installer`, `Windows\Prefetch`, `DriverStore`, `Package Cache`, `VisualStudio\Packages`, WSL2 `ext4.vhdx` / `swap.vhdx`.
- **Tự kiểm chứng 31 kịch bản bằng `--self-test`**: Kiểm tra tự động `25/25` đường dẫn nhạy cảm bị khóa cứng (bao gồm cả `.db-wal`/`.db-shm` và Registry Hives) cùng `6/6` đường dẫn rác hợp lệ được phép xử lý trên GitHub Actions Windows CI.

---

## Tham số dòng lệnh (CLI & Tự động hóa)

```cmd
:: Kiểm thử khiên bảo vệ 8 lớp (25 đường dẫn cấm + 6 đường dẫn rác — không cần UAC)
VXNQR-Smart-Cleaner-Pro.bat --self-test

:: Quét thử toàn bộ 5 tầng + Heuristic v2.0 kèm Live Request Log (0% xóa)
VXNQR-Smart-Cleaner-Pro.bat --dry-run

:: Dọn thông minh tự động không cần tương tác (phù hợp đặt lịch Task Scheduler)
VXNQR-Smart-Cleaner-Pro.bat --auto-safe

:: Giải phóng nhanh bộ nhớ RAM rảnh trong 2 giây từ dòng lệnh
VXNQR-Smart-Cleaner-Pro.bat --ram-clean

:: Áp dụng trọn gói Fix Lag an toàn (RAM + Mạng/DNS + UI/MMCSS + TRIM, tự sao lưu gốc)
VXNQR-Smart-Cleaner-Pro.bat --fix-lag-safe

:: Hoàn tác 100% thiết lập Registry & Nguồn điện về mặc định ban đầu
VXNQR-Smart-Cleaner-Pro.bat --undo-tweaks

:: Xuất bảng chẩn đoán S.M.A.R.T SSD & phân tích dung lượng ổ C (chỉ đọc)
VXNQR-Smart-Cleaner-Pro.bat --audit
```

---

## Tài liệu chi tiết

- [**Hướng dẫn cài đặt & sử dụng đầy đủ cho Windows 10/11 (v2.0)**](docs/SETUP-WINDOWS.md)
- [**Kiến trúc Khiên bảo vệ 8 lớp, Bảo vệ SSD & Kiểm định an toàn Fix Lag**](docs/SAFETY-ARCHITECTURE.md)
- [**Nhật ký phiên bản (CHANGELOG v2.0.0)**](CHANGELOG.md)

---

## Đóng góp & Ủng hộ dự án

Nếu **VXNQR Smart Cleaner Pro v2.0** giúp máy tính Windows của bạn nhẹ hơn hàng chục GB, mượt mà hơn mà vẫn an toàn tuyệt đối cho dữ liệu và ổ cứng SSD, hãy bấm **Star** ở góc trên bên phải để ủng hộ dự án nhé!

<div align="center">
  <br/>
  Built with precision by <a href="https://0xdat.dev/"><strong>Nguyen Ngoc Dat (0xDAT)</strong></a> ·
  <a href="https://github.com/0xdatprofile">GitHub</a> ·
  <a href="https://t.me/mktsup9">Telegram</a> ·
  <a href="LICENSE">MIT License</a>
</div>
