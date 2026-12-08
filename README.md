<div align="center">

<img src="assets/banner.png" alt="VXNQR Smart Cleaner Pro Banner" width="100%" />

<br/>

<img src="assets/logo.png" alt="VXNQR Smart Cleaner Pro Logo" width="92" />

# VXNQR Smart Cleaner Pro v4.0 (Hybrid Dark-Glass & Deep Uninstaller Edition)

**Siêu công cụ All-in-One cho Windows 10 / 11 đóng gói duy nhất trong 1 tệp `.bat` Portable: Giao diện Đồ họa Dark-Glass WPF + Terminal CMD TrueColor · Gỡ Phần Mềm & Tool Portable Tận Gốc 9 Tầng (`Smart Path Hunter`) · Live Request Stream · Khiên bảo vệ cứng 8 lớp & Bảo vệ tuổi thọ SSD/NVMe · Fix Lag an toàn · Dọn rác dự án Dev · Quản lý Startup · Bác sĩ tự chữa lỗi Windows · Tự động cập nhật OTA GitHub.**

[![Windows 10/11](https://img.shields.io/badge/Windows-10%20%7C%2011-0078D6?style=for-the-badge&logo=windows&logoColor=white)](docs/SETUP-WINDOWS.md)
[![Version](https://img.shields.io/badge/Version-v4.0-00D9FF?style=for-the-badge)](CHANGELOG.md)
[![Hybrid GUI + CLI](https://img.shields.io/badge/Hybrid-WPF%20Dark%20GUI%20%2B%20CMD-8B5CF6?style=for-the-badge)](#giao-diện-thực-tế-v40-hybrid-wpf-dark-glass-gui--truecolor-cmd)
[![Deep Uninstaller](https://img.shields.io/badge/Deep%20Uninstaller-9%20Scopes%20%2B%20Smart%20Path-F43F5E?style=for-the-badge)](#đột-phá-mới-ở-v40--gỡ-phần-mềm--tool-portable-tận-gốc-9-tầng)
[![Zero Dependencies](https://img.shields.io/badge/Portable-1%20Single%20.BAT-4ADE80?style=for-the-badge)](#cài-đặt--chạy-nhanh-30-giây)
[![Safety CI](https://github.com/0xdatprofile/vxnqr-smart-cleaner-pro/actions/workflows/ci.yml/badge.svg)](https://github.com/0xdatprofile/vxnqr-smart-cleaner-pro/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-A855F7?style=for-the-badge)](LICENSE)

[Cài đặt nhanh](#-cài-đặt--chạy-nhanh-30-giây) · [Gỡ phần mềm tận gốc v4.0](#-đột-phá-mới-ở-v40--gỡ-phần-mềm--tool-portable-tận-gốc-9-tầng) · [6 Trụ cột công nghệ](#-6-trụ-cột-đột-phá-của-vxnqr-smart-cleaner-pro) · [Khiên bảo vệ 8 lớp](#-khiên-bảo-vệ-cứng-8-lớp--bảo-vệ-tuổi-thọ-ssd) · [Hướng dẫn Windows](docs/SETUP-WINDOWS.md) · [Kiến trúc an toàn](docs/SAFETY-ARCHITECTURE.md)

</div>

---

## Giao diện thực tế v4.0 (Hybrid WPF Dark-Glass GUI & TrueColor CMD)

<div align="center">
  <img src="assets/preview-uninstaller.png" alt="VXNQR Smart Cleaner Pro v4.0 9-Scope Deep Uninstaller & Smart Path Hunter" width="920" />
  <br/><br/>
  <img src="assets/preview-gui.png" alt="VXNQR Smart Cleaner Pro v4.0 WPF Dark-Glass Desktop GUI" width="920" />
  <br/><br/>
  <img src="assets/preview-menu.png" alt="VXNQR Smart Cleaner Pro v4.0 Hybrid CMD Menu" width="860" />
</div>

> **Độc quyền 2-trong-1 chỉ từ duy nhất 1 tệp `.bat`**: Nhấp đúp chuột mở ngay **cửa sổ đồ họa Dark-Glass WPF sang trọng** (xử lý đa luồng `Background Runspace` mượt 60fps không đơ giao diện), hoặc bấm nút **`>_ Chế độ CMD`** ngay trên góc phải (hay chạy cờ `--cmd`) để chuyển sang giao diện Terminal TrueColor `Cascadia Mono` chuẩn Tiếng Việt 100%.

---

## Đột phá mới ở v4.0 — Gỡ Phần Mềm & Tool Portable Tận Gốc 9 Tầng

Khác với `Control Panel` mặc định của Windows hay các công cụ gỡ cài đặt truyền thống thường bỏ sót hàng trăm MB tàn dư trong `AppData`, `ProgramData`, dịch vụ ngầm và không tìm được đường dẫn khi ứng dụng bỏ trống `InstallLocation`, **VXNQR Smart Cleaner Pro v4.0** tích hợp động cơ **Smart Path Hunter & 9-Scope Deep Uninstaller**:

1. **Smart Path Hunter (Tự mò đường dẫn gốc thông minh đa nguồn)**:
   - Tự động suy ngược thư mục cài đặt thật kể cả khi Registry bỏ trống `InstallLocation` bằng cách đối chiếu chéo **`DisplayIcon`**, **`UninstallString`**, **chỉ mục Shortcut `.LNK` toàn máy (Desktop & Start Menu)** và **PE Metadata (`ProductName` / `CompanyName`)** trên mọi ổ đĩa (`C:`, `D:`, `E:`...).
   - Tự động lọc bỏ thông minh các trình chạy dùng chung (`msiexec.exe`, `steam.exe`, `rundll32.exe`, `cmd.exe`, `powershell.exe`) để **không bao giờ nhận nhầm thư mục gốc `Steam` hay `System32`**.
2. **Bắt gọn cả Phần mềm Mồ Côi (`👻 TÀN DƯ MỒ CÔI`) & Trỏ trực tiếp Tool Portable bất kỳ**:
   - Tự phát hiện những phần mềm đã bị xóa tay mất `Uninstall.exe` nhưng vẫn còn kẹt khóa trong Windows, dịch vụ chạy ngầm và hàng trăm MB dữ liệu rác.
   - Nút **`🎯 Trỏ .EXE / .LNK`** và **`📂 Trỏ Thư Mục Tool`** cho phép chỉ thẳng vào bất kỳ tệp thực thi, lối tắt hay thư mục công cụ Portable nào trên máy: hệ thống tự đọc chữ ký PE, tự khớp ngược Registry (nếu có) và truy vết đủ 9 tầng dấu vết liên quan.
3. **Truy vết & Diệt sạch 9 Tầng Tàn Dư kèm Điểm Tin Cậy (`90%–99%`)**:
   - **Tầng 1**: Thư mục cài đặt gốc (tự đóng gọn các tiến trình con đang khóa tệp trước khi gỡ).
   - **Tầng 2**: `AppData\Local`, `AppData\Roaming`, `AppData\LocalLow`, `Local\Programs`, thư mục `*-updater` và `ProgramData`.
   - **Tầng 3**: Thư mục cấu hình ẩn `.dotfolder` trong thư mục người dùng (`UserHome`).
   - **Tầng 4**: Lối tắt `.LNK` mồ côi trên Desktop & Start Menu (đối chiếu `TargetPath` thực tế).
   - **Tầng 5**: Khóa tự khởi động cùng Windows (`HKCU / HKLM Run`).
   - **Tầng 6**: Tác vụ lập lịch ngầm (`Task Scheduler`) trỏ vào ứng dụng.
   - **Tầng 7**: Dịch vụ hệ thống (`Windows Services`) mồ côi còn sót lại.
   - **Tầng 8**: Tệp báo cáo lỗi `CrashDumps` riêng của các tệp `.exe` thuộc ứng dụng.
   - **Tầng 9**: Khóa Registry tàn dư (`Uninstall`, `App Paths`, `HKCU / HKLM Software`).
4. **Chống Xóa Nhầm 100% (`Collision-Proof Guard`) & Tự Sao Lưu `.REG` Trước Khi Xóa**:
   - **Khóa cứng bảo vệ (`🔒 HỆ THỐNG`)**: Từ chối gỡ nhầm thành phần cốt lõi của Windows, `.NET / Visual C++ Redistributable`, `Edge WebView2`, Driver phần cứng, WSL và các IDE / AI (`Antigravity`, `Claude`, `OpenCode`, `Codex`, `VS Code`...).
   - **Chống va chạm tên ngắn / trùng tên hãng**: Bộ lọc `GenericSoftwareTokens` ngăn chặn triệt để lỗi xóa nhầm chéo (ví dụ gỡ `"Go 1.23"` của hãng `Google` sẽ tạo `0` wildcard nguy hiểm, tuyệt đối không chạm vào `Google Chrome`).
   - **Tự động xuất tệp sao lưu `.reg`** vào `%LOCALAPPDATA%\VXNQR-Cleaner\backups\` trước mỗi lần dọn khóa Registry để khôi phục 1 chạm bất cứ lúc nào.

---

## 6 Trụ cột đột phá của VXNQR Smart Cleaner Pro

1. **Giao diện Đồ họa Dark-Glass WPF Nhúng Trực Tiếp Trong 1 Tệp `.bat` (Zero-Install Hybrid GUI)**:
   - Không cần cài đặt `.exe`, không cần tải thêm thư viện ngoài — tận dụng `WPF PresentationFramework` có sẵn trong mọi máy Windows 10/11, kèm 3 thẻ đo phần cứng thời gian thực (`Ổ đĩa C:`, `RAM trực tiếp`, `S.M.A.R.T NVMe/SSD`) và khung **Live Request Stream Console**.
2. **Gỡ Phần Mềm & Tool Portable Tận Gốc 9 Tầng (`Smart Path Hunter`)**:
   - Hợp nhất danh sách Win32 x64/x86/HKCU, Tool Portable qua Shortcut và Tàn dư mồ côi; hỗ trợ trỏ trực tiếp tệp `.exe`/`.lnk`/thư mục bất kỳ và tự sao lưu `.reg` an toàn.
3. **Dev & Creator Workspace Cleaner (Dọn rác dự án lập trình cũ giữ 100% mã nguồn)**:
   - Tự dò tìm `node_modules`, Rust `target`, `.next`, `.nuxt`, `.turbo`, `.parcel-cache`, `.gradle`, `__pycache__`... có xác thực tệp manifest (`package.json`, `Cargo.toml`, `build.gradle`), đo chính xác số ngày dự án nghỉ và tháo gỡ an toàn liên kết `pnpm` Junction.
4. **Trình Quản lý Khởi động cùng Windows (`Startup Impact Manager` kèm JSON Vault)**:
   - Tự động khóa bảo vệ (`🔒 BẢO VỆ HỆ THỐNG`) cho Windows Defender, Driver Âm thanh/Đồ họa và bộ gõ Tiếng Việt (`UniKey` / `EVKey` / `ctfmon`); cất lệnh khởi chạy vào `startup-vault.json` để bật lại 1 chạm.
5. **Bác sĩ Tự Chữa Lỗi Windows 1 Chạm (`Windows Self-Healing Doctor`)**:
   - Tự phát hiện & gỡ **Proxy nội bộ chết (`127.0.0.1:xxxx`)** gây mất mạng sau khi tắt VPN, tái tạo **Icon Cache & Explorer**, sửa kẹt dịch vụ **Windows Update**, và chạy **`DISM Health` + `SFC /scannow`**.
6. **Tự động Kiểm tra & Cập nhật OTA Trực tiếp từ GitHub Releases (`1-Click OTA Update`)**:
   - Áp dụng **3 cổng kiểm định an toàn bắt buộc**: kiểm tra cấu trúc marker, đối chiếu mã băm **`SHA-256`** từ GitHub Release và chạy trình phân tích cú pháp **PowerShell 5.1 AST (`0` lỗi)** + tự sao lưu bản cũ.

---

## Tại sao nên chọn VXNQR Smart Cleaner Pro v4.0?

| Tiêu chí | Phần mềm thương mại / Uninstaller thông thường | **VXNQR Smart Cleaner Pro v4.0** |
| :--- | :--- | :--- |
| **Đóng gói & Minh bạch** | Bộ cài `.exe` nặng, quảng cáo ngầm, đóng kín mã nguồn | **Duy nhất 1 tệp `.bat` mã nguồn mở văn bản thuần**, 0 chạy nền |
| **Trải nghiệm Giao diện** | Hoặc chỉ có GUI nặng, hoặc chỉ có CMD đen trắng khô khan | **Hybrid 2-trong-1: Cửa sổ Dark-Glass WPF + Terminal CMD TrueColor** |
| **Gỡ phần mềm & Tool Portable** | Bó tay khi mất `Uninstall.exe` hoặc bỏ trống đường dẫn cài đặt | **Smart Path Hunter tự mò đường dẫn + Diệt 9 tầng tàn dư + Sao lưu `.REG`** |
| **Theo dõi quá trình chạy** | Thanh phần trăm mù mờ, không rõ đang xóa tệp nào | **Live Request Stream (`REQ#001`...)** minh bạch tới từng mục & mili-giây |
| **An toàn cho Dev & AI** | Dễ xóa nhầm `.md`, dữ liệu IDE, WSL, Playwright, DB-WAL | **Khiên 8 lớp khóa cứng** `*.md`, AI Tools, Cookie, `.db-wal`, Dự án & Core OS |
| **Tuổi thọ ổ cứng SSD** | Xóa bừa `Prefetch`, chạy nén/defrag lặp lại làm mòn NAND | **Đọc S.M.A.R.T NVMe, bảo vệ TRIM, tự bỏ qua thư mục đã nén WOF** |
| **Độ an toàn khi Fix Lag** | Sửa sai `MTU`, tắt `Hyper-V/WSL2`, tắt Máy in, mất dữ liệu chưa lưu | **100% thông số chuẩn Microsoft**, không phá WSL/Mạng/Máy in, **có Hoàn tác 1 chạm** |

---

## Cài đặt & Chạy nhanh (30 giây)

### Cách 1 — Tải duy nhất 1 tệp `.bat` (Nhanh nhất)

1. Tải trực tiếp tệp [`VXNQR-Smart-Cleaner-Pro.bat`](https://raw.githubusercontent.com/0xdatprofile/vxnqr-smart-cleaner-pro/main/VXNQR-Smart-Cleaner-Pro.bat) (hoặc từ mục [**Releases v4.0.0**](https://github.com/0xdatprofile/vxnqr-smart-cleaner-pro/releases/latest)).
2. Đặt tại **Desktop** → **Nhấp đúp chuột** → bấm **Yes** ở hộp thoại UAC để mở ngay **Giao diện đồ họa Dark-Glass v4.0**.

> **Lưu ý Windows SmartScreen:** Với mọi tệp `.bat` tải từ Internet, nếu Windows hiện bảng xanh *"Windows protected your PC"*, bạn chỉ cần bấm **More info** → **Run anyway** (hoặc chuột phải → **Properties** → tích **Unblock** → **OK**). Xem hướng dẫn chi tiết tại [docs/SETUP-WINDOWS.md](docs/SETUP-WINDOWS.md).

### Cách 2 — Cài đặt đầy đủ kèm Icon Logo đẹp trên Desktop (Khuyên dùng)

```powershell
git clone https://github.com/0xdatprofile/vxnqr-smart-cleaner-pro.git
cd vxnqr-smart-cleaner-pro
.\Create-Desktop-Shortcut.bat
```

---

## Hệ sinh thái 7 phân hệ toàn diện

| Phân hệ | Mô tả tóm tắt |
| :--- | :--- |
| **01 · Quét & Dọn Rác Sâu** | Quét thử Dry-Run (`0%` xóa), Dọn thông minh 5 tầng mở rộng + 7 chữ ký Heuristic (`EBWebView`, `Service Worker`, `Crashpad`...) và Tối ưu tầng sâu **PRO** (`WindowsAppRuntime` thừa, Khiên chặn Dump GPU 18 GB, NTFS Reserved Storage, WSL2, Nén WOF LZX thông minh). |
| **02 · Fix Lag & Tăng Tốc** | Thu hồi RAM rảnh tức thì (`Win32 EmptyWorkingSet`), làm sạch DNS + chuẩn hóa `TCP Auto-Tuning = normal` + đo Ping Cloudflare, giảm trễ UI/MMCSS chuẩn Microsoft, chọn Power Plan thông minh và **Hoàn tác 100% mặc định gốc**. |
| **03 · Gỡ Phần Mềm Tận Gốc ★** | Tự mò đường dẫn gốc (`Smart Path Hunter`), bắt phần mềm `👻 TÀN DƯ MỒ CÔI`, trỏ trực tiếp `.EXE`/`.LNK`/Thư mục Tool bất kỳ, quét & diệt sạch 9 tầng tàn dư (`AppData`, `ProgramData`, `.dotfolder`, Shortcut, Startup, Task, Service, CrashDump, Registry) kèm sao lưu `.REG` tự động. |
| **04 · Dọn Dự Án Dev Cũ** | Quét thư mục dự án theo ngưỡng `0 / 14 / 30 / 60 / 90 ngày` không sửa code; tích chọn dọn `node_modules`, Rust `target`, `.next`, `.turbo`, `.gradle`, `__pycache__` giữ nguyên 100% mã nguồn. |
| **05 · Quản Lý Khởi Động** | Liệt kê & đánh giá mức tác động khởi động (`CAO / TRUNG BÌNH / THẤP`), khóa cứng bảo vệ Driver/Defender/UniKey, tạm tắt & bật lại 1 chạm qua kho `startup-vault.json`. |
| **06 · Bác Sĩ Sửa Lỗi Win** | Tự gỡ Proxy chết sau khi tắt VPN, tái tạo Icon Cache & làm mới Explorer, sửa kẹt dịch vụ Windows Update, chạy `DISM Health` + `SFC /scannow` và tạo `System Restore Point`. |
| **07 · Cập Nhật OTA & Cài Đặt** | Kiểm tra & tự cập nhật phiên bản mới từ GitHub Releases (`TLS 1.2 + SHA-256 + AST 0-Error Gate`), ghim Shortcut Icon Desktop, phân tích S.M.A.R.T & Top 10 tệp ≥ 300 MB. |

---

## Khiên bảo vệ cứng 8 lớp & Bảo vệ tuổi thọ SSD

```mermaid
flowchart LR
    A["Tác vụ GUI / CMD / Deep Uninstaller"] --> M{"Lớp 8: Mutex & Core/SSD Guard?"}
    M -- Đang bận / App lõi --> S["Khóa bảo vệ an toàn"]
    M -- Sẵn sàng --> B{"Lớp 1-3: AI / *.md / Cookie / DB-WAL / Mã nguồn?"}
    B -- Có --> X["CHẶN CỨNG & Hiện log KHIÊN"]
    B -- Không --> D{"Lớp 4-6: Symlink / Trùng tên ngắn / App đang mở?"}
    D -- Có --> S
    D -- Không --> OK["Sao lưu .REG/JSON + Live Request Stream + Đối chiếu *.md"]
```

- **Tự kiểm chứng 45 kịch bản bằng `--self-test`**: Kiểm tra tự động `25/25` đường dẫn nhạy cảm bị khóa cứng, `6/6` đường dẫn rác hợp lệ và `14/14` chốt bảo vệ mô-đun v4.0 (`Deep Uninstaller Collision Guard`, `Dev Cleaner`, `Startup Guard`, `OTA SemVer`) trên GitHub Actions Windows CI.

---

## Tham số dòng lệnh (CLI & Tự động hóa)

```cmd
:: Mở giao diện đồ họa Dark-Glass WPF (mặc định khi nhấp đúp chuột)
VXNQR-Smart-Cleaner-Pro.bat --gui

:: Mở trực tiếp giao diện Menu Terminal CMD TrueColor 11 chức năng (phím [X] = Gỡ phần mềm tận gốc)
VXNQR-Smart-Cleaner-Pro.bat --cmd

:: Quét thử 9 tầng dấu vết của bất kỳ phần mềm hoặc đường dẫn Tool nào (0% xóa)
VXNQR-Smart-Cleaner-Pro.bat --scan-uninstall="Tên phần mềm hoặc Đường dẫn"

:: Kiểm thử tự động 45 kịch bản an toàn (không cần UAC)
VXNQR-Smart-Cleaner-Pro.bat --self-test

:: Kiểm tra phiên bản mới trên GitHub Releases (không cần UAC)
VXNQR-Smart-Cleaner-Pro.bat --check-update

:: Quét thử toàn bộ 5 tầng + Heuristic kèm Live Request Log (0% xóa)
VXNQR-Smart-Cleaner-Pro.bat --dry-run

:: Dọn thông minh tự động không cần tương tác (đặt lịch Task Scheduler)
VXNQR-Smart-Cleaner-Pro.bat --auto-safe

:: Thu hồi nhanh bộ nhớ RAM rảnh / Tối ưu Fix Lag / Hoàn tác Registry
VXNQR-Smart-Cleaner-Pro.bat --ram-clean
VXNQR-Smart-Cleaner-Pro.bat --fix-lag-safe
VXNQR-Smart-Cleaner-Pro.bat --undo-tweaks

:: Tự động chẩn đoán & chữa lỗi Mạng / gỡ Proxy chết sau VPN
VXNQR-Smart-Cleaner-Pro.bat --doctor-net
```

---

## Tài liệu chi tiết

- [**Hướng dẫn cài đặt & sử dụng đầy đủ cho Windows 10/11 (v4.0)**](docs/SETUP-WINDOWS.md)
- [**Kiến trúc Khiên bảo vệ 8 lớp, Chống xóa nhầm Deep Uninstaller & Đa luồng GUI (v4.0)**](docs/SAFETY-ARCHITECTURE.md)
- [**Nhật ký phiên bản (CHANGELOG v4.0.0)**](CHANGELOG.md)

---

<div align="center">
  Nếu <strong>VXNQR Smart Cleaner Pro v4.0</strong> giúp máy tính Windows của bạn gỡ sạch phần mềm rác, giải phóng hàng chục GB và vận hành mượt mà, hãy tặng dự án 1 ⭐ <strong>Star</strong> trên GitHub nhé!
  <br/><br/>
  Built with precision by <a href="https://0xdat.dev/"><strong>Nguyen Ngoc Dat (0xDAT)</strong></a> ·
  <a href="https://github.com/0xdatprofile">GitHub</a> ·
  <a href="https://t.me/mktsup9">Telegram</a> ·
  <a href="LICENSE">MIT License</a><a href="https://chodev.pro/p/vxnqr-smart-cleaner-pro?utm_source=chodev_badge&utm_medium=readme&utm_campaign=featured_on_chodev&ref=badge-vxnqr-smart-cleaner-pro"><picture><source media="(prefers-color-scheme: dark)" srcset="https://chodev.pro/api/badges/vxnqr-smart-cleaner-pro?theme=dark"><img src="https://chodev.pro/api/badges/vxnqr-smart-cleaner-pro?theme=light" width="1" height="1" alt="Featured on Chợ Dev"></picture></a>
</div>
