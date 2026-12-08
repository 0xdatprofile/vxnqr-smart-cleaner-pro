# Kiến trúc Khiên Bảo vệ 8 Lớp, Chống Xóa Nhầm Deep Uninstaller & Đa luồng Hybrid GUI (v4.0)

**VXNQR Smart Cleaner Pro v4.0** được thiết kế với mục tiêu kết hợp **trải nghiệm đồ họa mượt mà của ứng dụng Desktop hiện đại**, **khả năng gỡ phần mềm & truy vết tàn dư 9 tầng mạnh mẽ** với **độ minh bạch 100% của mã nguồn mở dạng 1 tệp `.bat`** mà không đánh đổi bất kỳ nguyên tắc an toàn hệ thống nào.

---

## 1. Kiến trúc Hybrid Đa luồng Không Xung đột (Zero-Conflict Architecture)

1. **Một Lõi Duy Nhất (`Single Source of Truth`)**:
   - Giao diện đồ họa **WPF Dark-Glass (`Start-VxWpfDarkGlassGui`)** và giao diện **Terminal CMD (`Start-CmdInteractiveLoop`)** dùng chung một lõi xử lý duy nhất.
   - Khi người dùng bấm nút trên cửa sổ WPF, giao diện khởi tạo một **Background PowerShell Runspace** nạp lại chính tệp engine hiện hành ở chế độ thư viện (`-EngineLibraryOnly`) và đẩy sự kiện qua hàng đợi bất đồng bộ `ConcurrentQueue` về `DispatcherTimer` (chu kỳ `45ms`).
   - Kết quả: Cửa sổ đồ họa luôn mượt mà **0% treo "Not Responding"**, đồng thời khóa nút thông minh (`$sharedState.IsBusy`) ngăn người dùng kích hoạt chồng chéo hai tác vụ cùng lúc.
2. **Tự Thu Hồi Tệp Tạm Kể Cả Khi Đóng Cửa Sổ Đột Ngột**:
   - Ngoài khối `finally {}` tự xóa tệp `%TEMP%\vxnqr_cleaner_engine_<PID>.ps1` khi thoát chuẩn, bộ thu hồi mồ côi tự kiểm tra `<PID>` đã kết thúc từ các phiên bị tắt đột ngột qua nút `[X]`, giữ `%TEMP%` sạch tuyệt đối.

---

## 2. Tám Lớp Khiên Bảo Vệ Dữ Liệu & Tuổi Thọ SSD/NVMe

1. **Lớp 1 — Khóa cứng đường dẫn AI, Lập trình, Cá nhân & Lõi OS**: Bảo vệ tuyệt đối `*.md`, `*.markdown`, `.sqlite*`, `.db`, `.db-wal`, `.db-shm`, `.db-journal`, `.ini`, `.gemini`, `.claude`, `.codex`, `.opencode`, `.antigravity`, `.agents`, `.cursor`, `.windsurf`, `.vscode`, `JetBrains`, `agentmemory`, `skills`, `puppeteer`, `ms-playwright`, `Cypress`, `Desktop`, `Documents`, `Downloads`, `Pictures`, `Videos`, `Music`, `OneDrive`, `CapCut Projects`, `ZaloData`, Registry Hives, `Windows\Installer`, `Windows\Prefetch`, WSL2 `.vhdx`.
2. **Lớp 2 — Bảo vệ phiên đăng nhập Web & App**: Khóa cứng `Cookies`, `Login Data`, `Web Data`, `History`, `Bookmarks`, `Extensions`, `IndexedDB`, `Local Storage`, `Session Storage`.
3. **Lớp 3 — Bảo vệ trên 65 đuôi tệp mã nguồn, tài liệu & mật mã** trong bộ quét Heuristic.
4. **Lớp 4 — Chống đi xuyên NTFS Reparse Point / Junction**:
   - Cả **Dev Workspace Cleaner** và **9-Scope Deep Uninstaller** (`Remove-AppRemnantFolderTreeSafely`) đều chủ động tháo con trỏ Junction/Symlink bằng `Directory.Delete(path, false)` thay vì đệ quy xuyên qua, đảm bảo **0% ảnh hưởng tới thư mục đích bên ngoài**.
5. **Lớp 5 — Nhận diện tiến trình, Profile & Game/3D đang mở**: Tự bỏ qua trình duyệt/ứng dụng đang hoạt động và không xóa `D3DSCache` khi đang chạy phần mềm dựng hình/game.
6. **Lớp 6 — Ngưỡng tuổi tệp an toàn (`MinAgeHours`)** và xác thực tệp Manifest bắt buộc (`package.json`, `Cargo.toml`, `build.gradle`) trước khi nhận diện thư mục build dự án.
7. **Lớp 7 — Kiểm đếm `*.md` trước/sau & Kiểm thử tự động 45 kịch bản (`--self-test`)** trên GitHub Actions `windows-latest`.
8. **Lớp 8 — Global Mutex, Bảo vệ tuổi thọ NAND SSD & Cổng kiểm định OTA 3 tầng**:
   - Chống chạy trùng 2 cửa sổ qua `Global\VXNQRSmartCleanerProMutex`.
   - Tự bỏ qua thư mục SDK đã nén WOF từ trước để không ghi đè lặp lại lên ổ SSD.
   - Trình cập nhật **OTA GitHub** bắt buộc kiểm tra **TLS 1.2 + Mã băm SHA-256 + 0 lỗi cú pháp PowerShell 5.1 AST + Sao lưu bản cũ** trước khi nâng cấp tệp `.bat`.

---

## 3. Cơ chế Chống Xóa Nhầm 5 Chốt của Deep Uninstaller 9 Tầng (v4.0)

Các trình gỡ phần mềm thông thường rất dễ xóa nhầm thư mục chung hoặc ứng dụng cùng hãng nếu khớp chuỗi lỏng lẻo. **VXNQR Smart Cleaner Pro v4.0** áp dụng 5 chốt an toàn nghiêm ngặt:

1. **Chốt độ sâu thư mục & cấm thư mục chứa chung (`Test-IsSafeSpecificAppDir`)**:
   - Từ chối tuyệt đối mọi thư mục gốc hoặc thư mục chứa chung như `C:\`, `C:\Program Files`, `C:\Program Files (x86)`, `C:\Program Files (x86)\Steam`, `C:\Tools`, `AppData\Local`, `ProgramData`, `Users\<User>`...
   - Trên ổ hệ thống `C:`, bắt buộc độ sâu tối thiểu 3 cấp cụ thể (ví dụ `C:\Program Files\VendorApp`) và vượt qua toàn bộ kiểm tra `Test-IsProtectedPath`.
2. **Chốt loại trừ trình chạy nền tảng dùng chung (`Resolve-SmartInstallLocation`)**:
   - Khi tự mò đường dẫn qua `UninstallString` hoặc Shortcut `.lnk`, hệ thống tự bỏ qua các tệp thực thi nền tảng như `msiexec.exe`, `rundll32.exe`, `cmd.exe`, `powershell.exe`, `steam.exe`, `explorer.exe` — ngăn chặn 100% rủi ro nhận nhầm thư mục gốc của Steam hoặc System32 là thư mục của trò chơi/ứng dụng con.
3. **Chốt khóa cứng thành phần Hệ thống, Runtime & Công cụ AI (`Test-IsProtectedCoreSoftware`)**:
   - Tự động gắn nhãn `🔒 HỆ THỐNG` và khóa chức năng gỡ đối với Windows SDK/Driver, `.NET Runtime`, `Visual C++ Redistributable`, `Microsoft Edge WebView2`, Driver NVIDIA/AMD/Intel/Realtek, WSL và các công cụ AI/IDE (`Antigravity`, `Claude`, `OpenCode`, `Codex`, `Cursor`, `VS Code`).
4. **Chốt chống trùng từ khóa ngắn & tên hãng lớn (`Get-NormalizedAppTokens` & `$script:GenericSoftwareTokens`)**:
   - Cấm hoàn toàn việc dùng các từ khóa ngắn (`< 4` ký tự) hoặc tên tập đoàn đa sản phẩm (`Microsoft`, `Google`, `Adobe`, `Apple`, `Valve`, `Steam`, `Common`, `System`, `Python`, `Node`...) làm token xóa diện rộng. Đã được kiểm chứng tự động trong `--self-test`: truy vết gói `"Go 1.23"` (`Publisher: Google`) sinh ra `0` token chung, bảo đảm 100% không bao giờ chạm tới `Google\Chrome`.
5. **Chốt Sao lưu `.REG` tự động trước khi dọn (`Backup-RegistryRemnantsToRegFile`)**:
   - Trước khi xóa bất kỳ khóa hay giá trị Registry tàn dư nào, hệ thống tự động gọi `reg.exe export` xuất nguyên trạng toàn bộ nhánh đó ra tệp Unicode `.reg` chuẩn tại `%LOCALAPPDATA%\VXNQR-Cleaner\backups\uninstall-<slug>-<timestamp>.reg`.

---

## 4. An toàn trong Quản lý Startup & Bác sĩ Windows

- **Startup Protected Whitelist**: Không cho phép tắt nhầm `SecurityHealth` / `WindowsDefender`, Driver Âm thanh/Đồ họa, hay bộ gõ Tiếng Việt (`UniKey`, `EVKey`, `ctfmon`). Mọi mục tạm tắt đều được lưu nguyên trạng vào `startup-vault.json`.
- **Smart Dead-Proxy Detection**: Bác sĩ Mạng chỉ tắt `ProxyEnable` khi phát hiện Proxy trỏ về cổng nội bộ `127.0.0.1:PORT` / `localhost:PORT` **đã ngừng lắng nghe hoàn toàn** — giữ nguyên 100% nếu VPN/Proxy nội bộ của bạn đang chạy bình thường.
