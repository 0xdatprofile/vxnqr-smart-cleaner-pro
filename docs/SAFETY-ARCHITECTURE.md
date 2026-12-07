# Kiến trúc Khiên Bảo vệ 8 Lớp, Đa luồng Hybrid GUI & Kiểm định An toàn (v3.0)

**VXNQR Smart Cleaner Pro v3.0** được thiết kế với mục tiêu kết hợp **trải nghiệm đồ họa mượt mà của ứng dụng Desktop hiện đại** với **độ minh bạch 100% của mã nguồn mở dạng 1 tệp `.bat`** mà không đánh đổi bất kỳ nguyên tắc an toàn hệ thống nào.

---

## 1. Kiến trúc Hybrid Đa luồng Không Xung đột (Zero-Conflict Architecture)

1. **Một Lõi Duy Nhất (`Single Source of Truth`)**:
   - Giao diện đồ họa **WPF Dark-Glass (`Start-VxWpfDarkGlassGui`)** và giao diện **Terminal CMD (`Start-CmdInteractiveLoop`)** không viết lặp logic riêng lẻ.
   - Khi người dùng bấm nút trên cửa sổ WPF, giao diện khởi tạo một **Background PowerShell Runspace** nạp lại chính tệp engine hiện hành ở chế độ thư viện (`-EngineLibraryOnly`) và đẩy sự kiện qua hàng đợi bất đồng bộ `ConcurrentQueue` về `DispatcherTimer` (chu kỳ `45ms`).
   - Kết quả: Cửa sổ đồ họa luôn mượt mà **0% treo "Not Responding"**, đồng thời khóa nút thông minh (`$sharedState.IsBusy`) ngăn người dùng kích hoạt chồng chéo hai tác vụ cùng lúc.
2. **Tự Thu Hồi Tệp Tạm Kể Cả Khi Đóng Cửa Sổ Đột Ngột**:
   - Ngoài khối `finally {}` tự xóa tệp `%TEMP%\vxnqr_cleaner_engine_<PID>.ps1` khi thoát chuẩn, bản v3.0 bổ sung bộ thu hồi mồ côi kiểm tra `<PID>` đã kết thúc từ các phiên bị tắt đột ngột qua nút `[X]`, giữ `%TEMP%` sạch tuyệt đối.

---

## 2. Tám Lớp Khiên Bảo Vệ Dữ Liệu & Tuổi Thọ SSD/NVMe

1. **Lớp 1 — Khóa cứng đường dẫn AI, Lập trình, Cá nhân & Lõi OS**: Bảo vệ tuyệt đối `*.md`, `*.markdown`, `.sqlite*`, `.db`, `.db-wal`, `.db-shm`, `.db-journal`, `.ini`, `.gemini`, `.claude`, `.codex`, `.opencode`, `.antigravity`, `.agents`, `.cursor`, `.windsurf`, `.vscode`, `JetBrains`, `agentmemory`, `skills`, `puppeteer`, `ms-playwright`, `Cypress`, `Desktop`, `Documents`, `Downloads`, `Pictures`, `Videos`, `Music`, `OneDrive`, `CapCut Projects`, `ZaloData`, Registry Hives, `Windows\Installer`, `Windows\Prefetch`, WSL2 `.vhdx`.
2. **Lớp 2 — Bảo vệ phiên đăng nhập Web & App**: Khóa cứng `Cookies`, `Login Data`, `Web Data`, `History`, `Bookmarks`, `Extensions`, `IndexedDB`, `Local Storage`, `Session Storage`.
3. **Lớp 3 — Bảo vệ trên 65 đuôi tệp mã nguồn, tài liệu & mật mã** trong bộ quét Heuristic.
4. **Lớp 4 — Chống đi xuyên NTFS Reparse Point / Junction**:
   - Đặc biệt ở mô-đun **Dev Workspace Cleaner**, hàm `Remove-DevArtifactDirectorySafely` chủ động tháo con trỏ Junction nội bộ (như `node_modules\.pnpm`) bằng `Directory.Delete(path, false)` trước khi xóa tệp thường, đảm bảo **0% đi xuyên sang kho gói toàn cục**.
5. **Lớp 5 — Nhận diện tiến trình, Profile & Game/3D đang mở**: Tự bỏ qua trình duyệt/ứng dụng đang hoạt động và không xóa `D3DSCache` khi đang chạy phần mềm dựng hình/game.
6. **Lớp 6 — Ngưỡng tuổi tệp an toàn (`MinAgeHours`)** và xác thực tệp Manifest bắt buộc (`package.json`, `Cargo.toml`, `build.gradle`) trước khi nhận diện thư mục build dự án.
7. **Lớp 7 — Kiểm đếm `*.md` trước/sau & Kiểm thử tự động 37 kịch bản (`--self-test`)** trên GitHub Actions `windows-latest`.
8. **Lớp 8 — Global Mutex, Bảo vệ tuổi thọ NAND SSD & Cổng kiểm định OTA 3 tầng**:
   - Chống chạy trùng 2 cửa sổ qua `Global\VXNQRSmartCleanerProMutex`.
   - Tự bỏ qua thư mục SDK đã nén WOF từ trước để không ghi đè lặp lại lên ổ SSD.
   - Trình cập nhật **OTA GitHub** bắt buộc kiểm tra **TLS 1.2 + Mã băm SHA-256 + 0 lỗi cú pháp PowerShell 5.1 AST + Sao lưu bản cũ** trước khi nâng cấp tệp `.bat`.

---

## 3. An toàn trong Quản lý Startup & Bác sĩ Windows

- **Startup Protected Whitelist**: Không cho phép tắt nhầm `SecurityHealth` / `WindowsDefender`, Driver Âm thanh (`Realtek`...), Đồ họa (`NVIDIA`/`AMD`/`Intel`), Touchpad hay bộ gõ Tiếng Việt (`UniKey`, `EVKey`, `ctfmon`). Mọi mục người dùng tạm tắt đều được lưu nguyên trạng vào `startup-vault.json` thay vì xóa mất vĩnh viễn.
- **Smart Dead-Proxy Detection**: Bác sĩ Mạng chỉ tắt `ProxyEnable` khi phát hiện Proxy trỏ về cổng nội bộ `127.0.0.1:PORT` / `localhost:PORT` **đã chết hoàn toàn (không có tiến trình lắng nghe)** — nếu người dùng đang bật VPN/Proxy nội bộ hoạt động bình thường, công cụ giữ nguyên 100%.
