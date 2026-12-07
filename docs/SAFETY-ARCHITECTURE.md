# Kiến trúc Khiên Bảo vệ 8 Lớp, Bảo vệ SSD & Kiểm định An toàn Fix Lag (v2.0)

**VXNQR Smart Cleaner Pro v2.0** được xây dựng theo tiêu chuẩn **Safety-First Windows Systems Engineering**: *mọi thao tác đều phải minh bạch trên màn hình, không gây xung đột tiến trình, không bào mòn tuổi thọ ổ cứng SSD/NVMe và có khả năng hoàn tác 100%*.

---

## 1. Minh bạch mã nguồn 100% & Live Request Telemetry

- **Không mã hóa ẩn (`Zero Base64 Obfuscation`)**: Toàn bộ tệp `VXNQR-Smart-Cleaner-Pro.bat` là văn bản thuần UTF-8 (wrapper Batch ASCII + động cơ PowerShell rõ ràng sau nhãn `###__VXNQR_POWERSHELL_ENGINE__###`).
- **Live Request Stream (`REQ#001` → `REQ#NNN`)**: Mọi mục tiêu quét/dọn đều cấp mã định danh yêu cầu riêng kèm thời gian phản hồi (`ms`), luồng tệp tiêu biểu ngay trên `cmd.exe` và nhật ký đầy đủ 100% tại `%LOCALAPPDATA%\VXNQR-Cleaner\logs\`.
- **Không đơ giao diện**: Các công cụ hệ thống chạy lâu (`dism.exe`, `compact.exe`, `go`, `pnpm`) đều chạy qua đường ống bất đồng bộ `ReadToEndAsync()` kèm bộ đếm thời gian trực tiếp, loại bỏ hoàn toàn nguy cơ treo pipe (deadlock) hoặc đơ màn hình đen.

---

## 2. Chi tiết Khiên bảo vệ cứng 8 lớp

Mọi thao tác xóa đều bắt buộc đi qua hàm cổng kiểm duyệt duy nhất **`Invoke-SafeCleanPath`**:

1. **Lớp 1 — Khóa cứng đường dẫn AI, Lập trình, Cá nhân & Lõi OS (`ProtectedPathRegex`)**:
   - **Hệ sinh thái AI & IDE**: `.gemini`, `.claude`, `.codex`, `.opencode`, `.config\opencode`, `.local\share\opencode`, `.local\share\claude`, `.antigravity`, `.antigravity-ide`, `.agents`, `.cursor`, `.windsurf`, `.vscode`, `.continue`, `.aider`, `.roo`, `.kilo`, `.cline`, `JetBrains`, `agentmemory`, `skills`, `puppeteer`, `ms-playwright`, `Cypress`.
   - **Tài liệu Skill & Cơ sở dữ liệu**: `*.md`, `*.markdown`, `*.sqlite`, `*.sqlite3`, `*.db`.
   - **Dữ liệu người dùng & Dự án sáng tạo**: `Desktop`, `Documents`, `Downloads`, `Pictures`, `Videos`, `Music`, `OneDrive`, `CapCut\User Data\Projects`, `ZaloData` / `zalo-data`, `.ssh`, `.gnupg`, `.aws`, `.kube`.
   - **Thành phần hệ thống tối quan trọng**: `Windows\Installer`, `Windows\Prefetch`, `System32\config` hives, `drivers`, `DriverStore`, `ProgramData\Package Cache`, `VisualStudio\Packages`, `Windows Defender\Quarantine`, `Unattend.xml`, WSL2 `ext4.vhdx` và `swap.vhdx`.
2. **Lớp 2 — Bảo vệ phiên đăng nhập trình duyệt & WebApp (`BrowserUserDataRegex`)**:
   - Khóa cứng `Cookies`, `Login Data`, `Web Data`, `History`, `Bookmarks`, `Preferences`, `Secure Preferences`, `Local State`, `Extensions`, `IndexedDB`, `Local Storage`, `Session Storage`, `places.sqlite`, `key4.db`, `logins.json`.
3. **Lớp 3 — Danh sách trắng bảo vệ trên 65 đuôi tệp (`ProtectedExtSet`)**:
   - Khóa mọi tệp mã nguồn, cấu hình, khóa mật mã, tài liệu văn phòng, ảnh, video, âm thanh và file nén trong bộ quét Heuristic.
4. **Lớp 4 — Chống đi xuyên NTFS Reparse Point (`Test-IsReparsePoint`)**:
   - Chặn đệ quy xuyên qua Junction, Symbolic Link và Volume Mount Point.
5. **Lớp 5 — Nhận diện tiến trình, Profile & DLL đang nạp (`Get-RunningContext`)**:
   - Tự động đối chiếu `Get-Process`, tham số `--user-data-dir`, đường dẫn thực thi và bảng `Process.Modules` (DLL đang nạp) + nhận diện phiên chạy Game/3D (`obs64`, `UnrealEditor`, `Unity`, `Blender`, game phổ biến) để không xóa `D3DSCache` khi đang render.
6. **Lớp 6 — Ngưỡng tuổi tệp an toàn (`MinAgeHours`)**:
   - `Temp` hệ thống/người dùng `> 6h`; `SYSTEM Profile Temp` `> 12h`; `INetCache` & `.NET UsageLogs` `> 24h`; `CBS *.cab` `> 48h`; log hệ thống/cập nhật/ứng dụng `> 7–14 ngày`.
7. **Lớp 7 — Kiểm đếm toàn vẹn `*.md` trước/sau & Kiểm thử tự động CI (`--self-test`)**:
   - Đối chiếu chính xác số tệp `.md` trước và sau khi chạy; kiểm thử tự động **31 kịch bản (`25 chặn cứng + 6 cho phép`)** trên GitHub Actions `windows-latest`.
8. **Lớp 8 — Chống xung đột thời gian thực & Bảo vệ tuổi thọ SSD/NVMe (Mới ở v2.0)**:
   - **Global Mutex (`Global\VXNQRSmartCleanerProMutex`)**: Chặn mở trùng 2 tiến trình dọn rác cùng lúc.
   - **Active Update/Installer Guard**: Tự động phát hiện `SetupHost.exe`, `TiWorker.exe` (CPU cao) hoặc `msiexec.exe` đang cài đặt để tạm nhường quyền `Temp`, `SoftwareDistribution` và `DISM`.
   - **SSD NAND Wear Guard**: Không xóa `Prefetch` (tránh ép SSD ghi lại trace khởi động), không bao giờ chạy Defrag trên SSD, kiểm tra `TRIM (DisableDeleteNotify = 0)` và **tự kiểm tra tỷ lệ nén WOF trước khi nén LZX** để không ghi đè lại các cụm NAND đã nén.

---

## 3. Bảy chữ ký của Bộ quét Heuristic v2.0 (Tầng 4)

| Mã | Mục tiêu ngoài vùng | Điều kiện xác thực bắt buộc |
| :---: | :--- | :--- |
| **H1** | `Cache\Cache_Data` của app Chromium / Electron / CEF | Phải có tệp chữ ký `index` hoặc `data_0` (≥ 3 MB), app không mở |
| **H1b** | `Code Cache` biên dịch JS / WebAssembly | Phải có thư mục con `js` hoặc `wasm` (≥ 3 MB), app không mở |
| **H1c** | Bộ đệm shader WebView/Electron (`GPUCache`, `DawnCache`, `GrShaderCache`...) | Khớp tên chuẩn đồ họa Chromium (≥ 3 MB), app không mở |
| **H1d** | **WebView2 nhúng (`EBWebView`)** bên trong phần mềm Windows bên thứ 3 | Chỉ dọn đúng nhánh con `Default\Cache\Cache_Data`, `Code Cache`, `GPUCache` (≥ 3 MB) |
| **H1e** | **Service Worker `CacheStorage` / `ScriptCache`** | Thuộc nhánh `Service Worker` (≥ 10 MB), giữ nguyên 100% `IndexedDB` & `Cookies` |
| **H2** | Crash dumps ứng dụng ngoài vùng (`Crashpad\reports`, `CrashReports`, `*.dmp`) | Đuôi `.dmp`/`.hdmp`/`.mdmp` (≥ 5 MB hoặc trong thư mục crash) và cũ hơn 24 giờ |
| **H3** | Tệp nhật ký thuần bị phình to quên xoay vòng | Đuôi `.log`/`.klog`/`.etl`/`.old` ≥ 20 MB và cũ hơn 7 ngày, không bị khóa |

---

## 4. Kiểm định kỹ thuật: Vì sao v2.0 loại bỏ các tinh chỉnh `.reg` "Fix Lag" nguy hiểm?

Qua kiểm định thực tế hàng chục gói `.reg` "Fix Lag / Giảm Ping / Tối ưu RAM" phổ biến trên mạng, chúng tôi phát hiện và **loại bỏ hoàn toàn** các thiết lập phản khoa học sau đây khỏi mô-đun **`[4] Fix Lag An Toàn`**:

| Tinh chỉnh sai lầm phổ biến trên mạng | Hậu quả thực tế đối với Windows 10/11 | Cách làm chuẩn kỹ thuật của **VXNQR v2.0** |
| :--- | :--- | :--- |
| Đặt `"SvcHostSplitThresholdInKB"=dword:16777216` trong file `.reg` | `dword:` trong `.reg` là **hệ cơ số 16 (Hex)** → `0x16777216` tương đương **360 GB RAM** chứ không phải 16 GB, phá vỡ cơ chế cô lập dịch vụ bảo mật của Windows! | **Không can thiệp `SvcHostSplitThreshold`**. Dùng Win32 API `EmptyWorkingSet` thu hồi RAM rảnh thực tế an toàn 100%. |
| Đặt `"MTU"=dword:00001500` và cố định `"TcpWindowSize"=dword:0000ffff` | `0x1500` Hex = **5.376 bytes** (vượt xa chuẩn Ethernet 1500 bytes) gây phân mảnh/rớt gói; khóa cửa sổ TCP 64 KB làm tụt băng thông mạng cáp quang Gigabit! | **Giữ nguyên MTU động** và đảm bảo `netsh int tcp set global autotuninglevel=normal` + chỉ xóa cache DNS lỗi âm (`NegativeCacheTime=0`). |
| Chạy `bcdedit /set hypervisorlaunchtype off` | **Làm chết hoàn toàn WSL2, Docker Desktop, Hyper-V, Windows Sandbox** và các công cụ AI dev chạy trên nhân Linux ảo hóa! | **Tuyệt đối không đụng vào `bcdedit` hay Hypervisor.** |
| Tắt dịch vụ `Spooler`, `WdNisSvc`, `Sense` | Làm hỏng toàn bộ máy in vật lý, lỗi xuất **Print to PDF** và vô hiệu hóa lớp bảo vệ mạng của Windows Defender! | **Không tắt bất kỳ dịch vụ hệ thống nào.** |
| Bật `"AutoEndTasks"="1"` trong `Control Panel\Desktop` | Khi tắt máy, Windows tự bức tử ứng dụng ngay lập tức **làm mất sạch tài liệu Word/Excel/Code chưa kịp bấm Save**! | **Không bật `AutoEndTasks=1`**. Chỉ giảm `MenuShowDelay = 8ms` và tối ưu `MMCSS` đa phương tiện chuẩn tài liệu Microsoft, kèm **Sao lưu JSON & Hoàn tác 1 chạm**. |
