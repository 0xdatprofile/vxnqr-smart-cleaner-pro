<div align="center">

<img src="assets/banner.png" alt="VXNQR Smart Cleaner Pro Banner" width="100%" />

<br/>

<img src="assets/logo.png" alt="VXNQR Smart Cleaner Pro Logo" width="92" />

# VXNQR Smart Cleaner Pro v3.0 (Hybrid Dark-Glass Edition)

**Siêu công cụ All-in-One cho Windows 10 / 11 đóng gói duy nhất trong 1 tệp `.bat` Portable: Giao diện Đồ họa Dark-Glass WPF + Giao diện Terminal CMD TrueColor · Live Request Stream · Khiên bảo vệ cứng 8 lớp & Bảo vệ tuổi thọ SSD/NVMe · Fix Lag an toàn · Dọn rác dự án Dev · Quản lý Startup · Bác sĩ tự chữa lỗi Windows · Tự động cập nhật OTA GitHub.**

[![Windows 10/11](https://img.shields.io/badge/Windows-10%20%7C%2011-0078D6?style=for-the-badge&logo=windows&logoColor=white)](docs/SETUP-WINDOWS.md)
[![Version](https://img.shields.io/badge/Version-v3.0-00D9FF?style=for-the-badge)](CHANGELOG.md)
[![Hybrid GUI + CLI](https://img.shields.io/badge/Hybrid-WPF%20Dark%20GUI%20%2B%20CMD-8B5CF6?style=for-the-badge)](#giao-diện-thực-tế-v30-hybrid-wpf-dark-glass-gui--truecolor-cmd)
[![Zero Dependencies](https://img.shields.io/badge/Portable-1%20Single%20.BAT-4ADE80?style=for-the-badge)](#cài-đặt--chạy-nhanh-30-giây)
[![Safety CI](https://github.com/0xdatprofile/vxnqr-smart-cleaner-pro/actions/workflows/ci.yml/badge.svg)](https://github.com/0xdatprofile/vxnqr-smart-cleaner-pro/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-A855F7?style=for-the-badge)](LICENSE)

[Cài đặt nhanh](#-cài-đặt--chạy-nhanh-30-giây) · [5 Đột phá ở v3.0](#-5-đột-phá-lớn-trong-phiên-bản-v30) · [Tính năng chuyên sâu](#-hệ-sinh-thái-tính-năng-toàn-diện) · [Khiên bảo vệ 8 lớp](#-khiên-bảo-vệ-cứng-8-lớp--bảo-vệ-tuổi-thọ-ssd) · [Hướng dẫn Windows](docs/SETUP-WINDOWS.md) · [Kiến trúc an toàn](docs/SAFETY-ARCHITECTURE.md)

</div>

---

## Giao diện thực tế v3.0 (Hybrid WPF Dark-Glass GUI & TrueColor CMD)

<div align="center">
  <img src="assets/preview-gui.png" alt="VXNQR Smart Cleaner Pro v3.0 WPF Dark-Glass Desktop GUI" width="920" />
  <br/><br/>
  <img src="assets/preview-menu.png" alt="VXNQR Smart Cleaner Pro v3.0 Hybrid CMD Menu" width="860" />
  <br/><br/>
  <img src="assets/preview-live-log.png" alt="VXNQR Smart Cleaner Pro v3.0 Live Request Stream Log" width="860" />
</div>

> **Độc quyền 2-trong-1 chỉ từ duy nhất 1 tệp `.bat`**: Nhấp đúp chuột mở ngay **cửa sổ đồ họa Dark-Glass WPF sang trọng** (xử lý đa luồng `Background Runspace` mượt 60fps không đơ giao diện), hoặc bấm nút **`>_ Chế độ CMD`** ngay trên góc phải (hay chạy cờ `--cmd`) để chuyển sang giao diện Terminal TrueColor `Cascadia Mono` chuẩn Tiếng Việt 100%.

---

## 5 Đột phá lớn trong phiên bản v3.0

1. **Giao diện Đồ họa Dark-Glass WPF Nhúng Trực Tiếp Trong 1 Tệp `.bat` (Zero-Install Hybrid GUI)**:
   - Không cần cài đặt `.exe`, không cần tải thêm thư viện ngoài — tận dụng `WPF PresentationFramework` có sẵn trong mọi máy Windows 10/11.
   - Bảng điều khiển trực quan với 3 thẻ đo phần cứng thời gian thực (`Ổ đĩa C:`, `RAM trực tiếp`, `S.M.A.R.T NVMe/SSD`), 6 phân hệ điều hướng bên trái và khung **Live Request Stream Console** cuộn mượt ở phía dưới.
2. **Dev & Creator Workspace Cleaner (Dọn rác dự án lập trình cũ giữ 100% mã nguồn)**:
   - Giải quyết nỗi đau ngốn hàng chục GB ổ cứng mà các phần mềm thương mại (CCleaner, PC Manager) bỏ sót: tự dò tìm các thư mục phụ thuộc/build tái tạo được (`node_modules`, Rust `target`, `.next`, `.nuxt`, `.turbo`, `.parcel-cache`, `.gradle`, `__pycache__`...) có xác thực tệp manifest (`package.json`, `Cargo.toml`, `build.gradle`).
   - Đo chính xác số ngày dự án đã nghỉ dựa trên thời điểm sửa mã nguồn cuối cùng, cho phép tích chọn từng dự án và tự tháo gỡ an toàn cả liên kết `pnpm` Junction mà không đi xuyên sang kho lưu trữ gốc.
3. **Trình Quản lý Khởi động cùng Windows (`Startup Impact Manager` kèm JSON Vault)**:
   - Quét toàn bộ `HKCU/HKLM Run`, trạng thái `Task Manager StartupApproved` và `Startup Folder`.
   - **Tự động khóa bảo vệ (`🔒 BẢO VỆ HỆ THỐNG`)** cho Windows Security/Defender, Driver Âm thanh/Đồ họa và bộ gõ Tiếng Việt (`UniKey` / `EVKey` / `ctfmon`).
   - Tạm tắt ứng dụng khởi động ngầm bằng cách cất nguyên vẹn lệnh khởi chạy vào kho `startup-vault.json` để **Bật lại 1 chạm bất cứ lúc nào**.
4. **Bác sĩ Tự Chữa Lỗi Windows 1 Chạm (`Windows Self-Healing Doctor`)**:
   - **Tự gỡ Proxy nội bộ chết sau khi tắt VPN/Proxy**: Phát hiện `ProxyEnable = 1` trỏ vào cổng `127.0.0.1:xxxx` đã ngừng phản hồi (thủ phạm số 1 gây mất mạng toàn máy sau khi tắt VPN) và tự khôi phục mạng tức thì (nếu Proxy đang hoạt động thật thì giữ nguyên!).
   - Tái tạo **Icon Cache & làm mới File Explorer** (chữa lỗi icon trắng / đơ thanh Taskbar), sửa lỗi kẹt chuỗi dịch vụ **Windows Update (`cryptSvc / BITS / wuauserv`)**, và chạy **`DISM Health` + `SFC /scannow`** bất đồng bộ có Live Log.
5. **Tự động Kiểm tra & Cập nhật OTA Trực tiếp từ GitHub Releases (`1-Click OTA Update`)**:
   - Kiểm tra phiên bản mới qua giao thức `TLS 1.2` trong chưa tới 1 giây.
   - Áp dụng **3 cổng kiểm định an toàn bắt buộc** trước khi cập nhật: kiểm tra kích thước & cấu trúc marker, đối chiếu mã băm **`SHA-256`** từ GitHub Release và chạy trình phân tích cú pháp **PowerShell 5.1 AST (`0` lỗi)** + tự sao lưu bản cũ trước khi ghi nguyên tử.

---

## Tại sao nên chọn VXNQR Smart Cleaner Pro v3.0?

| Tiêu chí | Phần mềm thương mại / Gói `.reg` trôi nổi | **VXNQR Smart Cleaner Pro v3.0** |
| :--- | :--- | :--- |
| **Đóng gói & Minh bạch** | Bộ cài `.exe` nặng, chạy ngầm, đóng kín mã nguồn | **Duy nhất 1 tệp `.bat` mã nguồn mở văn bản thuần**, 0 chạy nền |
| **Trải nghiệm Giao diện** | Hoặc chỉ có GUI nặng, hoặc chỉ có CMD đen trắng khô khan | **Hybrid 2-trong-1: Cửa sổ Dark-Glass WPF + Terminal CMD TrueColor** |
| **Theo dõi quá trình chạy** | Thanh phần trăm mù mờ, không rõ đang xóa tệp nào | **Live Request Stream (`REQ#001`...)** minh bạch tới từng mục & mili-giây |
| **An toàn cho Dev & AI** | Dễ xóa nhầm `.md`, dữ liệu IDE, WSL, Playwright, DB-WAL | **Khiên 8 lớp khóa cứng** `*.md`, AI Tools, Cookie, `.db-wal`, Dự án & Core OS |
| **Dọn dự án lập trình** | Không hỗ trợ hoặc xóa nhầm thư mục code | **Dev Workspace Cleaner** lọc chuẩn `node_modules`/`target`/`.next` theo ngày nghỉ |
| **Tuổi thọ ổ cứng SSD** | Xóa bừa `Prefetch`, chạy nén/defrag lặp lại làm mòn NAND | **Đọc S.M.A.R.T NVMe, bảo vệ TRIM, tự bỏ qua thư mục đã nén WOF** |
| **Độ an toàn khi Fix Lag** | Sửa sai `MTU`, tắt `Hyper-V/WSL2`, tắt Máy in, mất dữ liệu chưa lưu | **100% thông số chuẩn Microsoft**, không phá WSL/Mạng/Máy in, **có Hoàn tác 1 chạm** |

---

## Cài đặt & Chạy nhanh (30 giây)

### Cách 1 — Tải duy nhất 1 tệp `.bat` (Nhanh nhất)

1. Tải trực tiếp tệp [`VXNQR-Smart-Cleaner-Pro.bat`](https://raw.githubusercontent.com/0xdatprofile/vxnqr-smart-cleaner-pro/main/VXNQR-Smart-Cleaner-Pro.bat) (hoặc từ mục [**Releases v3.0.0**](https://github.com/0xdatprofile/vxnqr-smart-cleaner-pro/releases/latest)).
2. Đặt tại **Desktop** → **Nhấp đúp chuột** → bấm **Yes** ở hộp thoại UAC để mở ngay **Giao diện đồ họa Dark-Glass v3.0**.

> **Lưu ý Windows SmartScreen:** Với mọi tệp `.bat` tải từ Internet, nếu Windows hiện bảng xanh *"Windows protected your PC"*, bạn chỉ cần bấm **More info** → **Run anyway** (hoặc chuột phải → **Properties** → tích **Unblock** → **OK**). Xem hướng dẫn chi tiết tại [docs/SETUP-WINDOWS.md](docs/SETUP-WINDOWS.md).

### Cách 2 — Cài đặt đầy đủ kèm Icon Logo đẹp trên Desktop (Khuyên dùng)

```powershell
git clone https://github.com/0xdatprofile/vxnqr-smart-cleaner-pro.git
cd vxnqr-smart-cleaner-pro
.\Create-Desktop-Shortcut.bat
```

---

## Hệ sinh thái tính năng toàn diện

| Phân hệ | Mô tả tóm tắt |
| :--- | :--- |
| **01 · Quét & Dọn Rác Sâu** | Quét thử Dry-Run (`0%` xóa), Dọn thông minh 5 tầng mở rộng + 7 chữ ký Heuristic (`EBWebView`, `Service Worker`, `Crashpad`...) và Tối ưu tầng sâu **PRO** (`WindowsAppRuntime` thừa, Khiên chặn Dump GPU 18 GB, NTFS Reserved Storage, WSL2, Nén WOF LZX thông minh). |
| **02 · Fix Lag & Tăng Tốc** | Thu hồi RAM rảnh tức thì (`Win32 EmptyWorkingSet`), làm sạch DNS + chuẩn hóa `TCP Auto-Tuning = normal` + đo Ping Cloudflare, giảm trễ UI/MMCSS chuẩn Microsoft, chọn Power Plan thông minh và **Hoàn tác 100% mặc định gốc**. |
| **03 · Dọn Dự Án Dev Cũ** | Quét thư mục dự án theo ngưỡng `0 / 14 / 30 / 60 / 90 ngày` không sửa code; tích chọn dọn `node_modules`, Rust `target`, `.next`, `.turbo`, `.gradle`, `__pycache__` giữ nguyên 100% mã nguồn. |
| **04 · Quản Lý Khởi Động** | Liệt kê & đánh giá mức tác động khởi động (`CAO / TRUNG BÌNH / THẤP`), khóa cứng bảo vệ Driver/Defender/UniKey, tạm tắt & bật lại 1 chạm qua kho `startup-vault.json`. |
| **05 · Bác Sĩ Sửa Lỗi Win** | Tự gỡ Proxy chết sau khi tắt VPN, tái tạo Icon Cache & làm mới Explorer, sửa kẹt dịch vụ Windows Update, chạy `DISM Health` + `SFC /scannow` và tạo `System Restore Point`. |
| **06 · Cập Nhật OTA & Cài Đặt** | Kiểm tra & tự cập nhật phiên bản mới từ GitHub Releases (`TLS 1.2 + SHA-256 + AST 0-Error Gate`), ghim Shortcut Icon Desktop, phân tích S.M.A.R.T & Top 10 tệp ≥ 300 MB. |

---

## Khiên bảo vệ cứng 8 lớp & Bảo vệ tuổi thọ SSD

```mermaid
flowchart LR
    A["Tác vụ GUI / CMD"] --> M{"Lớp 8: Mutex & Update/SSD Guard?"}
    M -- Đang bận --> S["Nhường quyền an toàn"]
    M -- Sẵn sàng --> B{"Lớp 1-3: AI / *.md / Cookie / DB-WAL / Mã nguồn?"}
    B -- Có --> X["CHẶN CỨNG & Hiện log KHIÊN"]
    B -- Không --> D{"Lớp 4-6: Symlink / App đang mở / Chưa đủ tuổi?"}
    D -- Có --> S
    D -- Không --> OK["Thực thi + Live Request Stream + Đối chiếu *.md trước/sau"]
```

- **Tự kiểm chứng 37 kịch bản bằng `--self-test`**: Kiểm tra tự động `25/25` đường dẫn nhạy cảm bị khóa cứng, `6/6` đường dẫn rác hợp lệ và `6/6` chốt bảo vệ mô-đun v3.0 (`Dev Cleaner`, `Startup Guard`, `OTA SemVer`) trên GitHub Actions Windows CI.

---

## Tham số dòng lệnh (CLI & Tự động hóa)

```cmd
:: Mở giao diện đồ họa Dark-Glass WPF (mặc định khi nhấp đúp chuột)
VXNQR-Smart-Cleaner-Pro.bat --gui

:: Mở trực tiếp giao diện Menu Terminal CMD TrueColor 10 chức năng
VXNQR-Smart-Cleaner-Pro.bat --cmd

:: Kiểm thử tự động 37 kịch bản an toàn (không cần UAC)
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

- [**Hướng dẫn cài đặt & sử dụng đầy đủ cho Windows 10/11 (v3.0)**](docs/SETUP-WINDOWS.md)
- [**Kiến trúc Khiên bảo vệ 8 lớp, Đa luồng GUI & Kiểm định an toàn (v3.0)**](docs/SAFETY-ARCHITECTURE.md)
- [**Nhật ký phiên bản (CHANGELOG v3.0.0)**](CHANGELOG.md)

---

<div align="center">
  Nếu <strong>VXNQR Smart Cleaner Pro v3.0</strong> giúp máy tính Windows của bạn giải phóng hàng chục GB và vận hành mượt mà, hãy tặng dự án 1 ⭐ <strong>Star</strong> trên GitHub nhé!
  <br/><br/>
  Built with precision by <a href="https://0xdat.dev/"><strong>Nguyen Ngoc Dat (0xDAT)</strong></a> ·
  <a href="https://github.com/0xdatprofile">GitHub</a> ·
  <a href="https://t.me/mktsup9">Telegram</a> ·
  <a href="LICENSE">MIT License</a><a href="https://chodev.pro/p/vxnqr-smart-cleaner-pro?utm_source=chodev_badge&utm_medium=readme&utm_campaign=featured_on_chodev&ref=badge-vxnqr-smart-cleaner-pro"><picture><source media="(prefers-color-scheme: dark)" srcset="https://chodev.pro/api/badges/vxnqr-smart-cleaner-pro?theme=dark"><img src="https://chodev.pro/api/badges/vxnqr-smart-cleaner-pro?theme=light" width="1" height="1" alt="Featured on Chợ Dev"></picture></a>
</div>
