# Kiến trúc Khiên Bảo vệ 8 Lớp, True Physical Byte Engine, NTFS `$MFT` & Kiểm định An toàn (v5.2)

**VXNQR Smart Cleaner Pro v5.2** duy trì cùng một bộ tiêu chuẩn an toàn và độ chính xác byte vật lý nghiêm ngặt trên **cả 2 phiên bản** (**Desktop Studio `.exe`** `app/core/shield.py` + `common.py` + `mft.py` và **Portable 1 tệp `.bat`**).

---

## 1. Tám Lớp Khiên Bảo Vệ Dữ Liệu, AI/IDE & Tuổi Thọ SSD

1. **Lớp 1 — Khóa cứng tài sản AI/IDE, Mã nguồn & Lõi OS**: Bảo vệ tuyệt đối `*.md`, `*.markdown`, `.sqlite*`, `.db`, `.db-wal`, `.db-shm`, `.db-journal`, `.ini`, `.gemini`, `.claude`, `.codex`, `.opencode`, `.antigravity`, `.agents`, `.cursor`, `.windsurf`, `.vscode`, `.kiro`, `JetBrains`, `agentmemory`, `antigravity-updater`, `@opencodedesktop-updater`, `skills`, `puppeteer`, `ms-playwright`, `ms-playwright-go`, `Cypress`, `Desktop`, `Documents`, `Downloads`, `Pictures`, `Videos`, `Music`, `OneDrive`, `CapCut Projects`, `Windows\Installer`, `Windows\Prefetch`, `Windows\WinSxS`, Registry Hives (`SAM/SYSTEM/SECURITY/SOFTWARE/DEFAULT`), WSL2 `.vhdx`.
2. **Lớp 2 — Bảo vệ phiên đăng nhập Trình duyệt & Ứng dụng**: Khóa cứng `Cookies`, `Login Data`, `Web Data`, `History`, `Bookmarks`, `Extensions`, `IndexedDB`, `Local Storage`, `Session Storage`.
3. **Lớp 3 — Chống lỗi đếm trùng đường dẫn ngắn 8.3 & Ngưỡng tuổi tệp**:
   - Mọi thư mục mục tiêu đều đi qua `GetLongPathNameW` trước khi khử trùng lặp, loại bỏ 100% lỗi quét 2 lần `%TEMP%` (`ADMINI~1` vs `Administrator`).
   - Thư mục Temp bắt buộc giữ nguyên mọi tệp mới sinh trong vòng **6 giờ gần nhất**.
4. **Lớp 4 — Chống đi xuyên NTFS Reparse Point / Junction**: Cả bộ quét, bộ xóa chuyên sâu và Deep Uninstaller đều phát hiện và tháo riêng con trỏ Junction (`os.rmdir` / `Directory.Delete(path, false)`) mà không đệ quy sang thư mục gốc bên ngoài.
5. **Lớp 5 — Nhận diện tiến trình & Phiên bản trình duyệt đang mở**:
   - Tự bỏ qua cache trình duyệt đang mở và **tự kiểm tra tệp thực thi `.exe` đang chạy** trước khi gợi ý xóa phiên bản trình duyệt cũ (tránh xóa bản Chrome đang mở khi bản cập nhật mới chưa khởi động lại).
6. **Lớp 6 — Xác thực 4 tầng khi xóa File trùng lặp (`Duplicates`)**:
   - Chỉ quét `Downloads` / `Desktop`, bỏ qua mọi kho `.git`, `*.md`, `.db`; xác thực **Cùng kích thước → Mẫu băm Blake2b 3 điểm 64KB → Full SHA-256 → So lại từng byte (`filecmp.cmp(shallow=False)`) ngay trước lệnh xóa**, luôn giữ bản nằm trong thư mục ngăn nắp.
7. **Lớp 7 — Xóa vào Thùng rác kèm kiểm tra tràn `MaxCapacity` & Cảnh báo rủi ro (`disk_risk`)**:
   - Ở chế độ `Dọn chuyên sâu` & `Cây thư mục`, mặc định sử dụng Win32 `SHFileOperationW` (`FOF_ALLOWUNDO`) chuyển vào Thùng rác và tự đọc `BitBucket\Volume\{GUID}\MaxCapacity` để cảnh báo nếu dung lượng vượt ngưỡng Thùng rác. Mọi thao tác xóa vĩnh viễn hàng loạt hoặc mục có rủi ro đều bắt buộc người dùng gõ `ok`.
8. **Lớp 8 — Động cơ Đo Byte Vật Lý Thực (`0% GB ảo`), Kiểm định 91 kịch bản CI + Cổng OTA SHA-256**:
   - Mọi số liệu dung lượng đều đo byte thực sự cấp phát trên đĩa (`GetCompressedFileSizeW` + tổng NTFS Data-Run Clusters `no > 0`, hỗ trợ cả `WofCompressedData`), tự động lọc Cloud-Only Placeholders (`0x1000 | 0x400000`), khử trùng Inode `(st_dev, st_ino)` và loại trừ Hardlink ngoại vi (`cnt_inside < st_nlink`) để không bao giờ báo dung lượng rác ảo.
   - GitHub Actions `windows-latest` chạy song song **`46/46` kịch bản `--self-test` cho `.bat`** và **`45/45` kịch bản `--self-test` cho lõi Python Studio**.

---

## 2. Cơ chế 5 Chốt Chống Xóa Nhầm của Deep Uninstaller 9 Tầng

1. **Chốt độ sâu thư mục (`is_safe_specific_app_dir`)**: Cấm tuyệt đối mọi thư mục gốc/chứa chung (`C:\`, `Program Files`, `Program Files (x86)\Steam`, `C:\Tools`, `AppData\Local`, `Users\<User>`).
2. **Chốt loại trừ trình chạy nền tảng dùng chung**: Không bao giờ nhận diện `msiexec.exe`, `steam.exe`, `rundll32.exe`, `cmd.exe`, `powershell.exe` làm thư mục cài đặt ứng dụng.
3. **Chốt khóa cứng thành phần Lõi OS & AI (`is_protected_core_software`)**: Khóa cứng `.NET`, `Visual C++`, `Edge WebView2`, Driver phần cứng, WSL, `Antigravity`, `Claude`, `OpenCode`, `Codex`, `VS Code`.
4. **Chốt chống trùng tên ngắn / hãng lớn (`GENERIC_SOFTWARE_TOKENS`)**: Ngăn 100% va chạm chéo (ví dụ gỡ `"Go 1.23"` của `Google` sinh `0` token chung, không bao giờ chạm `Google Chrome`).
5. **Chốt Sao lưu `.REG` tự động**: Tự chạy `reg.exe export` xuất nguyên trạng toàn bộ khóa Registry ra tệp `.reg` tại `%LOCALAPPDATA%\VXNQR-Cleaner\backups\` trước khi xóa.
