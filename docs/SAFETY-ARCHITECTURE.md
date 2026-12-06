# Kiến trúc An toàn 7 Lớp & Bộ Quét Heuristic

**VXNQR Smart Cleaner Pro** được thiết kế theo triết lý **Safety-First Systems Engineering**: *thà bỏ qua 100 MB nghi vấn còn hơn xóa nhầm 1 KB dữ liệu quan trọng*.

---

## 1. Minh bạch 100% — Không mã hóa ẩn (Zero Obfuscation)

Nhiều công cụ `.bat` trôi nổi dùng `powershell -EncodedCommand <Base64>` khiến người dùng không thể kiểm tra nội dung và dễ bị trình diệt virus gắn cờ cảnh báo.

**VXNQR Smart Cleaner Pro** sử dụng mô hình **Plain-Text Hybrid Batch/PowerShell**:
- 20 dòng đầu là wrapper thuần ASCII (`cmd.exe`) tự kiểm tra quyền Administrator (UAC) và trích xuất phần mã PowerShell phía sau dấu `###__VXNQR_POWERSHELL_ENGINE__###`.
- Toàn bộ 100% logic PowerShell nằm rõ ràng ở dạng văn bản UTF-8 thuần — bất kỳ ai cũng có thể mở bằng Notepad / VS Code để kiểm tra từng dòng trước khi chạy.
- Tệp thực thi tạm trong `%TEMP%\vxnqr_cleaner_engine_<PID>.ps1` luôn được xóa sạch trong khối `finally {}` ngay khi chương trình kết thúc (kể cả ở chế độ tương tác lẫn CLI).

---

## 2. Chi tiết Khiên bảo vệ cứng 7 lớp

Mọi thao tác xóa tệp/thư mục đều bắt buộc đi qua hàm cổng duy nhất **`Invoke-SafeCleanPath`**:

1. **Lớp 1 — Danh sách đường dẫn khóa cứng (`ProtectedPathRegex`)**:
   - Toàn bộ hệ sinh thái lập trình & AI Agents: `.gemini`, `.claude`, `.codex`, `.opencode`, `.config\opencode`, `.local\share\opencode`, `.local\share\claude`, `.antigravity`, `.antigravity-ide`, `.agents`, `.cursor`, `.windsurf`, `.vscode`, `.continue`, `.aider`, `.roo`, `.kilo`, `.cline`, `JetBrains`, `agentmemory`, `skills`.
   - Toàn bộ tệp tài liệu Markdown & Cơ sở dữ liệu: `*.md`, `*.markdown`, `*.sqlite`, `*.sqlite3`, `*.db`.
   - Toàn bộ thư mục cá nhân: `Desktop`, `Documents`, `Downloads`, `Pictures`, `Videos`, `Music`, `OneDrive`.
   - Khóa bí mật & cấu hình hạ tầng: `.ssh`, `.gnupg`, `.aws`, `.kube`.
   - Thành phần lõi Windows nhạy cảm: `Windows\Installer`, `Windows\System32\config`, `drivers`, `DriverStore`, `ProgramData\Package Cache`, `VisualStudio\Packages`, `NTUSER.DAT`, `UsrClass.dat`, WSL2 `ext4.vhdx` và `swap.vhdx`.
2. **Lớp 2 — Bảo vệ dữ liệu phiên trình duyệt (`BrowserUserDataRegex`)**:
   - Khóa cứng `Cookies`, `Login Data`, `Web Data`, `History`, `Bookmarks`, `Preferences`, `Secure Preferences`, `Local State`, `Extensions`, `IndexedDB`, `Local Storage`, `Session Storage`, `places.sqlite`, `key4.db`, `logins.json`.
3. **Lớp 3 — Bảo vệ đuôi tệp quan trọng (`ProtectedExtSet`)**:
   - Bộ quét Heuristic Tầng 4 bỏ qua vĩnh viễn trên 65 đuôi tệp tài liệu, ảnh, video, âm thanh, kho lưu trữ, chứng chỉ, khóa mật mã và mã nguồn (`.pdf`, `.docx`, `.xlsx`, `.png`, `.mp4`, `.zip`, `.env`, `.pem`, `.key`, `.json`, `.js`, `.ts`, `.py`, `.php`, `.go`, `.rs`...).
4. **Lớp 4 — Chống đi xuyên NTFS Reparse Point**:
   - Hàm `Test-IsReparsePoint` chặn tuyệt đối việc đệ quy đi qua NTFS Junction, Symbolic Link hoặc Mount Point (tránh lỗi xóa chéo sang thư mục thật ngoài ý muốn).
5. **Lớp 5 — Nhận diện tiến trình & profile đang chạy (`Get-RunningContext`)**:
   - Đọc `Get-Process` và cờ `--user-data-dir` từ `Win32_Process` để nhận biết chính xác ứng dụng và profile trình duyệt nào đang hoạt động, bỏ qua hoàn toàn thay vì đụng độ khóa tệp.
   - Với `LastGood.Tmp` hoặc thư mục cài đặt driver, kiểm tra thêm `Test-AnyLoadedModuleUnder` đảm bảo **0 tiến trình đang nạp DLL** từ thư mục đó.
6. **Lớp 6 — Bộ lọc độ tuổi tệp (`MinAgeHours`)**:
   - Mọi thư mục Temp hệ thống và Temp người dùng chỉ dọn các mục **cũ hơn 6 giờ**; log CBS lưu trữ cũ hơn 48 giờ; dump Heuristic cũ hơn 24 giờ; log Heuristic cũ hơn 7 ngày.
7. **Lớp 7 — Kiểm đếm toàn vẹn trước & sau + Tự kiểm thử CI**:
   - Đếm lại toàn bộ tệp `.md` trong các thư mục AI/Skill trước và sau mỗi lượt chạy.
   - Tích hợp sẵn lệnh `--self-test` và GitHub Actions CI chạy trên `windows-latest` để kiểm chứng 16/16 đường dẫn bảo vệ bị chặn cứng sau mỗi commit.

---

## 3. Chữ ký của Bộ quét Heuristic ngoài vùng (Tầng 4)

Thay vì xóa mù theo tên thư mục `"cache"` (dễ gây xóa nhầm dữ liệu ứng dụng), Tầng 4 chỉ chấp nhận các chữ ký đã được xác thực cấu trúc:

| Mã | Mục tiêu ngoài vùng | Điều kiện xác thực bắt buộc |
| :---: | :--- | :--- |
| **H1** | Bộ đệm Chromium / Electron / WebView2 của app bên thứ 3 | Tên thư mục `Cache\Cache_Data` **và** chứa tệp chữ ký `index` hoặc `data_0` (≥ 5 MB), app không chạy |
| **H1b** | `Code Cache` JS/WASM | Tên thư mục `Code Cache` **và** chứa thư mục con `js` hoặc `wasm` (≥ 5 MB), app không chạy |
| **H1c** | Bộ đệm đồ họa WebView/Electron | `GPUCache`, `DawnCache`, `GrShaderCache`, `DawnWebGPUCache`, `DawnGraphiteCache` (≥ 5 MB), app không chạy |
| **H2** | Crash dumps ứng dụng ngoài vùng | `Crashpad\reports\*.dmp` (> 24h) hoặc tệp `.dmp`/`.hdmp`/`.mdmp` ≥ 5 MB (> 24h) |
| **H3** | Log phình to bị quên xoay vòng | Tệp `.log` hoặc `.klog` thuần ≥ 25 MB và cũ hơn 7 ngày, không bị khóa |

---

## 4. Tại sao công cụ KHÔNG làm những việc sau?

- **Không xóa `C:\Windows\Prefetch`**: Chỉ tiết kiệm vài MB nhưng làm Windows khởi động ứng dụng chậm hơn.
- **Không xóa `C:\Windows\Installer` hay `ProgramData\Package Cache`**: Xóa tay sẽ làm hỏng khả năng sửa chữa/gỡ cài đặt phần mềm MSI và Visual Studio.
- **Không tự ý xóa `Downloads`, `Desktop`, `node_modules` hay thùng rác**: Chỉ báo cáo trong bảng `[4] Phân tích dung lượng ổ C` để người dùng tự quyết định.
- **Không dùng `DISM /ResetBase` mặc định**: Giữ lại quyền gỡ bản cập nhật Windows nếu máy gặp sự cố sau Windows Update.
