<div align="center">

<img src="assets/banner.png" alt="VXNQR Smart Cleaner Pro Banner" width="100%" />

<br/>

<img src="assets/logo.png" alt="VXNQR Smart Cleaner Pro Logo" width="92" />

# VXNQR Smart Cleaner Pro

**Công cụ quét sâu & dọn rác ổ đĩa C thông minh cho Windows 10 / 11 — Đóng gói duy nhất 1 tệp `.bat` Portable, chuẩn Tiếng Việt có dấu 100%, tích hợp Khiên bảo vệ cứng 7 lớp.**

[![Windows 10/11](https://img.shields.io/badge/Windows-10%20%7C%2011-0078D6?style=for-the-badge&logo=windows&logoColor=white)](docs/SETUP-WINDOWS.md)
[![Version](https://img.shields.io/badge/Version-v1.2-00D9FF?style=for-the-badge)](CHANGELOG.md)
[![Zero Dependencies](https://img.shields.io/badge/Portable-1%20Single%20.BAT-4ADE80?style=for-the-badge)](#cài-đặt--chạy-nhanh-30-giây)
[![Safety CI](https://github.com/0xdatprofile/vxnqr-smart-cleaner-pro/actions/workflows/ci.yml/badge.svg)](https://github.com/0xdatprofile/vxnqr-smart-cleaner-pro/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-A855F7?style=for-the-badge)](LICENSE)

[![Featured on Chợ Dev](https://chodev.pro/api/badges/vxnqr-smart-cleaner-pro?theme=light)](https://chodev.pro/p/vxnqr-smart-cleaner-pro?utm_source=chodev_badge&utm_medium=readme&utm_campaign=featured_on_chodev&ref=badge-vxnqr-smart-cleaner-pro)

[Cài đặt nhanh](#-cài-đặt--chạy-nhanh-30-giây) · [Tính năng nổi bật](#-tính-năng-chuyên-sâu) · [Khiên bảo vệ 7 lớp](#-khiên-bảo-vệ-cứng-7-lớp) · [Hướng dẫn Windows chi tiết](docs/SETUP-WINDOWS.md) · [Kiến trúc an toàn](docs/SAFETY-ARCHITECTURE.md)

</div>

---

## Giao diện thực tế (TrueColor ANSI · Tiếng Việt chuẩn 100%)

<div align="center">
  <img src="assets/preview-menu.png" alt="VXNQR Smart Cleaner Pro UI Preview" width="840" />
</div>

> Tự động ép cửa sổ `conhost.exe` chuyển từ Raster Font cũ sang **TrueType `Cascadia Mono`** (tự dự phòng `Consolas` / `Lucida Console` trên Windows 10 cũ) qua Win32 API `SetCurrentConsoleFontEx`, giúp hiển thị **100% tiếng Việt có dấu sắc nét** và bo khung mượt mà trên mọi máy Windows.

---

## Tại sao nên dùng VXNQR Smart Cleaner Pro?

| Đặc điểm | Công cụ dọn rác thông thường | **VXNQR Smart Cleaner Pro** |
| :--- | :--- | :--- |
| **Cài đặt** | Cài bộ setup nặng, chạy nền quảng cáo | **1 tệp `.bat` duy nhất (~80 KB)**, không cài đặt, không chạy nền |
| **Minh bạch mã nguồn** | Đóng gói `.exe` đóng kín hoặc mã hóa Base64 | **100% mã nguồn mở dạng văn bản thuần**, không Base64 obfuscation |
| **An toàn cho Dev & AI** | Dễ xóa nhầm dữ liệu IDE, `.md`, WSL, Cookie | **Khiên 7 lớp khóa cứng** `*.md`, AI Coding Tools, Cookie, Dự án & Core OS |
| **Rác ngoài danh sách** | Chỉ xóa vài thư mục Temp cố định | **Bộ quét Heuristic Tầng 4** tự nhận diện cache/dump/log cũ theo chữ ký |
| **Tối ưu không xóa tệp** | Không có | **Nén trong suốt WOF LZX** (`compact /exe:lzx`) tiết kiệm **5–10 GB** mà 0% mất tệp |
| **Phòng tràn ổ do GPU** | Không có | **Khóa `FullLiveReportsMax = 0`** ngăn Windows tự đẻ dump GPU 15–20 GB |

---

## Cài đặt & Chạy nhanh (30 giây)

### Cách 1 — Tải duy nhất 1 tệp `.bat` (Nhanh nhất)

1. Tải trực tiếp tệp [`VXNQR-Smart-Cleaner-Pro.bat`](https://raw.githubusercontent.com/0xdatprofile/vxnqr-smart-cleaner-pro/main/VXNQR-Smart-Cleaner-Pro.bat) (hoặc tải từ mục **Releases**).
2. Lưu ra **Desktop** → **Nhấp đúp chuột** để chạy (tự động xin quyền Administrator qua UAC).
3. Bấm phím **`1`** để **Quét thử (Dry-Run — 0% xóa)** xem trước dung lượng dự kiến, sau đó bấm **`2`** để **Dọn thông minh an toàn**.

> **Lưu ý Windows SmartScreen:** Với mọi tệp `.bat` tải từ Internet, Windows có thể hiện cảnh báo xanh *"Windows protected your PC"*. Bạn chỉ cần bấm **More info** → **Run anyway** (hoặc chuột phải vào tệp → **Properties** → tích **Unblock** → **OK**). Xem hướng dẫn chi tiết có hình minh họa tại [docs/SETUP-WINDOWS.md](docs/SETUP-WINDOWS.md).

### Cách 2 — Cài đặt đầy đủ kèm Icon Logo đẹp trên Desktop (Khuyên dùng)

```powershell
git clone https://github.com/0xdatprofile/vxnqr-smart-cleaner-pro.git
cd vxnqr-smart-cleaner-pro
.\Create-Desktop-Shortcut.bat
```

*(Hoặc tải **Code → Download ZIP**, giải nén rồi nhấp đúp **`Create-Desktop-Shortcut.bat`** — lối tắt kèm **Icon Logo** và quyền **Administrator** sẽ xuất hiện ngay trên Desktop!)*

---

## Tính năng chuyên sâu

### 6 chức năng chính trong menu (bấm trực tiếp phím `0`–`6`, không cần Enter)

| Phím | Chế độ | Mô tả chi tiết |
| :---: | :--- | :--- |
| **`[1]`** | **Quét thử chuyên sâu (Dry-Run)** | Quét đủ 5 tầng + bộ lọc Heuristic và báo cáo chính xác dung lượng có thể thu hồi — **0% xóa tệp**. |
| **`[2]`** | **Dọn thông minh an toàn ★** | **Khuyên dùng hằng tuần.** Tự động dọn sạch 5 tầng rác kỹ thuật + nhận diện rác ngoài vùng, tự bỏ qua app/trình duyệt đang mở. |
| **`[3]`** | **Tối ưu chuyên sâu Pro** | Chạy mục `[2]` + gỡ các gói `Microsoft.WindowsAppRuntime` cũ không còn app phụ thuộc + hỏi xác nhận `[Y/N]` cho: Khiên chặn dump GPU 18 GB, tắt NTFS Reserved Storage (chỉ khi ổ C trống > 80 GB), dọn cache an toàn WSL2 Ubuntu, và **Nén WOF LZX không xóa tệp** cho các kho SDK tĩnh. |
| **`[4]`** | **Phân tích dung lượng ổ C** | Bảng chẩn đoán chỉ-đọc: Top 10 thư mục nặng nhất trong User Profile (đánh dấu rõ `[BẢO VỆ]`), Top 10 tệp đơn lẻ ≥ 300 MB, trạng thái VSS, `hiberfil.sys`, `Windows.old` và Thùng rác. |
| **`[5]`** | **Tạo điểm khôi phục hệ thống** | Tạo nhanh 1 **System Restore Point** sạch trước hoặc sau khi bảo trì Windows. |
| **`[6]`** | **Ghim lối tắt Desktop + Icon** | Tự động tạo lối tắt trên Desktop gắn sẵn Logo `assets\icon.ico` và cờ chạy quyền Administrator. |

### 5 tầng quét & dọn rác thông minh

1. **Tầng 1 — Crash Dumps, Kernel Reports & Temp hệ thống**: Dọn `LiveKernelReports\*.dmp` (thủ phạm từng chiếm 15–20 GB khi driver GPU treo), `Minidump`, `MEMORY.DMP`, `AppData\Local\CrashDumps`, `WER`, `Windows\Temp`, `SystemTemp`, `User Temp` (chỉ mục > 6 giờ và đã lọc vùng bảo vệ + `swap.vhdx` WSL2), `CBS\*.cab`, `LastGood.Tmp` (kiểm tra 0 module đang nạp), `DeliveryOptimization` (dùng cmdlet chính thức) và `SoftwareDistribution\Download` (> 50 MB).
2. **Tầng 2 — Bộ cài Driver giải nén & Cache công cụ lập trình**: Dọn thư mục giải nén cài đặt GPU (`C:\NVIDIA\DisplayDriver`, `C:\AMD`, `ProgramData\NVIDIA Corporation\Downloader` giữ nguyên `config`), RDP Bitmap Cache, `INetCache`, `go clean -cache`, `pip`, `uv`, `npm _cacache`, `Yarn`, `Composer`, `electron`, `node-gyp`, `NuGet HTTP cache`, `pnpm store prune` (chỉ gỡ gói không còn dự án nào tham chiếu) và `VMware InstallerCache` mồ côi. **Tuyệt đối không xóa `node_modules` hay gói đã cài đặt.**
3. **Tầng 3 — Cache thuần Trình duyệt & Ứng dụng (Process-Aware)**: Tự kiểm tra tiến trình và cờ `--user-data-dir` của Chrome, Edge, Brave, Cốc Cốc, Vivaldi, Chromium, Opera, Firefox, Discord, Spotify, TikTok LIVE Studio, WPS Office. **Tự động bỏ qua trình duyệt/app đang mở** và chỉ dọn bộ đệm thuần (`Cache_Data`, `Code Cache`, `GPUCache`, `DawnCache`, `GrShaderCache`, `cache2`, `gecko_cache`, log WPS) — **giữ nguyên 100% Cookie, mật khẩu, lịch sử, Extension**.
4. **Tầng 4 — Bộ quét Heuristic rác ngoài vùng**: Tự động rà sâu `AppData\Local` và `AppData\Roaming` của các ứng dụng bên thứ 3 chưa có trong danh sách cố định, nhưng **chỉ xử lý khi khớp đúng chữ ký kỹ thuật**: `Cache\Cache_Data` (phải có `index`/`data_0`), `Code Cache` (phải có `js`/`wasm`), `GPUCache`/`DawnCache`, `Crashpad\reports\*.dmp` (> 24h), tệp `.dmp` ≥ 5 MB (> 24h) hoặc log thuần `.log`/`.klog` ≥ 25 MB (> 7 ngày).
5. **Tầng 5 — Kho thành phần Windows (WinSxS / DISM)**: Phân tích trước bằng `DISM /AnalyzeComponentStore` và **chỉ chạy `/StartComponentCleanup` khi Windows khuyến nghị** (không dùng `/ResetBase` để giữ nguyên khả năng gỡ bản vá khi cần).

---

## Khiên bảo vệ cứng 7 lớp

Mọi thao tác xóa đều bắt buộc đi qua cổng kiểm duyệt duy nhất `Invoke-SafeCleanPath`:

```mermaid
flowchart LR
    A["Ứng viên cần dọn"] --> B{"Lớp 1: Vùng cấm AI / Skill .md / Cá nhân / Core OS?"}
    B -- Có --> X["CHẶN CỨNG & Ghi log"]
    B -- Không --> C{"Lớp 2-3: Cookie / DB / Mã nguồn / Đuôi cấm?"}
    C -- Có --> X
    C -- Không --> D{"Lớp 4-5: Symlink/Junction hoặc App đang mở?"}
    D -- Có --> X
    D -- Không --> E{"Lớp 6-7: Đủ tuổi >6h & Không bị khóa tiến trình?"}
    E -- Không --> S["Bỏ qua an toàn"]
    E -- Có --> OK["Dọn sạch & Kiểm đếm đối chiếu *.md trước/sau"]
```

- **Khóa cứng tuyệt đối cho lập trình viên & AI Agents**: Toàn bộ tệp `*.md` / `*.markdown`, `*.sqlite*`, `*.db`, `.gemini`, `.claude`, `.codex`, `.opencode`, `.config\opencode`, `.local\share\opencode`, `.local\share\claude`, `.antigravity`, `.antigravity-ide`, `.agents`, `.cursor`, `.windsurf`, `.vscode`, `.continue`, `.aider`, `.roo`, `.kilo`, `.cline`, `JetBrains`, `agentmemory`, `skills` — kể cả nằm trong `%TEMP%`.
- **Khóa cứng dữ liệu cá nhân & hệ thống**: `Desktop`, `Documents`, `Downloads`, `Pictures`, `Videos`, `Music`, `OneDrive`, `.ssh`, `.gnupg`, `.aws`, `.kube`, `Windows\Installer`, `DriverStore`, `Package Cache`, `VisualStudio\Packages`, WSL2 `ext4.vhdx` / `swap.vhdx`.
- **Tự kiểm chứng sau mỗi lần chạy**: Đếm chính xác số tệp `.md` trong vùng bảo vệ **trước và sau khi chạy** để khẳng định `100% NGUYÊN VẸN`, lưu nhật ký chi tiết tại `%LOCALAPPDATA%\VXNQR-Cleaner\logs\` và tự xóa sạch tệp engine tạm trong `%TEMP%` ngay khi thoát.

---

## Tham số dòng lệnh (CLI & Tự động hóa)

Bạn có thể gọi trực tiếp từ `cmd.exe` hoặc **Windows Task Scheduler**:

```cmd
:: Kiểm thử khiên bảo vệ 7 lớp (16 đường dẫn cấm + 4 đường dẫn rác)
VXNQR-Smart-Cleaner-Pro.bat --self-test

:: Quét thử toàn bộ 5 tầng + Heuristic (0% xóa)
VXNQR-Smart-Cleaner-Pro.bat --dry-run

:: Dọn thông minh tự động không cần tương tác (phù hợp đặt lịch hằng tuần)
VXNQR-Smart-Cleaner-Pro.bat --auto-safe

:: Xuất bảng phân tích dung lượng ổ C (chỉ đọc)
VXNQR-Smart-Cleaner-Pro.bat --audit

:: Tạo nhanh shortcut có Icon Logo trên Desktop
VXNQR-Smart-Cleaner-Pro.bat --install-shortcut
```

---

## Tài liệu chi tiết

- [**Hướng dẫn cài đặt & sử dụng đầy đủ cho Windows 10/11**](docs/SETUP-WINDOWS.md) — Tải về, vượt SmartScreen/Unblock, gắn Icon Desktop, cách hoàn tác tùy chọn Pro và đặt lịch tự động.
- [**Kiến trúc Khiên bảo vệ 7 lớp & Heuristic**](docs/SAFETY-ARCHITECTURE.md) — Minh bạch cách hoạt động, kiểm định mã nguồn và bảng kiểm thử CI.
- [**Nhật ký phiên bản (CHANGELOG)**](CHANGELOG.md)

---

## Đóng góp & Ủng hộ dự án

Nếu **VXNQR Smart Cleaner Pro** giúp ổ đĩa C của bạn nhẹ hơn hàng chục GB mà vẫn an toàn tuyệt đối, hãy bấm **Star** trên góc phải để ủng hộ dự án và chia sẻ cho anh em cùng dùng nhé!

<div align="center">
  <br/>
  Built with precision by <a href="https://0xdat.dev/"><strong>Nguyen Ngoc Dat (0xDAT)</strong></a> ·
  <a href="https://github.com/0xdatprofile">GitHub</a> ·
  <a href="https://t.me/mktsup9">Telegram</a> ·
  <a href="LICENSE">MIT License</a>
</div>
