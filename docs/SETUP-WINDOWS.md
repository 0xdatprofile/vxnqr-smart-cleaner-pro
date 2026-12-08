# Hướng dẫn Cài đặt & Sử dụng trên Windows 10 / 11 (Phiên bản v4.0 Hybrid)

Tài liệu này hướng dẫn từng bước để bạn thiết lập và khai thác trọn vẹn cả **Giao diện Đồ họa Dark-Glass WPF** lẫn **Giao diện Terminal CMD** của **VXNQR Smart Cleaner Pro v4.0** trên Windows 10 và Windows 11.

---

## 1. Yêu cầu hệ thống

- **Hệ điều hành**: Windows 10 (1809+) hoặc Windows 11.
- **Không cần cài đặt phần mềm phụ trợ**: Chỉ dùng `cmd.exe`, **Windows PowerShell 5.1** và thư viện đồ họa `WPF (.NET Framework)` tích hợp sẵn trong mọi bản Windows chuẩn.
- **Quyền hạn**: Quyền **Administrator** (tự động xin quyền qua hộp thoại UAC khi mở; riêng `--self-test` và `--check-update` không cần UAC).

---

## 2. Hai cách cài đặt nhanh

### Cách A — Dùng ngay 1 tệp `.bat` duy nhất (Portable)
1. Tải tệp **`VXNQR-Smart-Cleaner-Pro.bat`** từ trang chủ hoặc mục **Releases (`v4.0.0`)**.
2. Lưu ra **Desktop** → chuột phải chọn **Properties** → tích **Unblock** (nếu có) → **OK**.
3. **Nhấp đúp chuột** để mở trực tiếp **cửa sổ đồ họa Dark-Glass v4.0**!

### Cách B — Cài đặt đầy đủ kèm Lối tắt Icon Logo trên Desktop
1. Tải ZIP dự án (hoặc `git clone https://github.com/0xdatprofile/vxnqr-smart-cleaner-pro.git`).
2. Nhấp đúp **`Create-Desktop-Shortcut.bat`** (hoặc bấm nút **Ghim Lối Tắt + Icon Logo** trong tab `07 · Cập Nhật & Cài Đặt`).

---

## 3. Hướng dẫn sử dụng 7 phân hệ trên Giao diện Dark-Glass GUI

Ngay khi mở lên, 3 thẻ trên cùng hiển thị trực tiếp **Dung lượng ổ C:**, **Bộ nhớ RAM thực tế** (tự cập nhật mỗi 2.7 giây + nút `⚡ Thu RAM` nhanh) và **Chỉ số S.M.A.R.T NVMe/SSD**. Bạn có thể chuyển đổi linh hoạt sang chế độ `CMD` bất cứ lúc nào bằng nút **`>_ Chế độ CMD`** ở góc trên bên phải.

1. **Tab `01 · Quét & Dọn Rác Sâu`**:
   - Bấm **Quét Thử (Dry-Run)** để xem trước toàn bộ các mục rác và dung lượng dự kiến ngay dưới khung **Live Request Stream Console** (`0%` xóa tệp).
   - Bấm **Dọn Thông Minh An Toàn ★** để dọn 5 tầng + 7 chữ ký Heuristic.
   - Bấm **Chạy Tối Ưu Tầng Sâu PRO** sau khi tích chọn các tùy chọn nâng cao mong muốn (Khiên chặn Dump GPU 18 GB, tắt Reserved Storage, hoặc Nén WOF LZX).
2. **Tab `02 · Fix Lag & Tăng Tốc`**:
   - Bấm **Tối Ưu Toàn Diện 1 Chạm ★** để thu hồi RAM nền + làm sạch DNS/TCP Auto-Tuning + giảm trễ UI/MMCSS chuẩn Microsoft + kiểm tra TRIM SSD (hệ thống tự tạo bản sao lưu `registry-default-backup.json` trước khi đổi).
   - Bấm **Hoàn Tác 100% Mặc Định Gốc** bất cứ lúc nào để khôi phục nguyên trạng ban đầu.
3. **Tab `03 · Gỡ Phần Mềm Tận Gốc ★` (Mới ở v4.0)**:
   - Ngay khi bấm mở tab, **Smart Path Hunter** tự động tổng hợp danh sách phần mềm đã cài, công cụ `📦 PORTABLE` và các mục `👻 TÀN DƯ MỒ CÔI` (phần mềm đã bị xóa tay mất bộ gỡ). Gõ vào ô tìm kiếm để lọc tức thì.
   - Nếu muốn gỡ một công cụ bất kỳ nằm ngoài danh sách, bấm **`🎯 Trỏ .EXE / .LNK`** (chọn tệp chạy hoặc icon ngoài Desktop) hoặc **`📂 Trỏ Thư Mục Tool`** — hệ thống tự động mò đường dẫn gốc, đọc chữ ký nhà phát hành và tìm toàn bộ dấu vết liên quan.
   - **Quy trình 3 bước minh bạch & an toàn 100%**:
     - Bấm **`🔍 1. Quét Thử 9 Tầng Dấu Vết`** để xem trước toàn bộ các thư mục `AppData`, `ProgramData`, `.dotfolder`, Shortcut `.lnk`, Startup, Task Scheduler, Service, CrashDump và khóa Registry của phần mềm (`0%` xóa).
     - Hoặc bấm **`🚀 2. Gỡ Gốc + Quét Tàn Dư`** để đóng tiến trình đang khóa, chạy bộ gỡ chính hãng trước rồi tự động quét sâu 9 tầng tàn dư còn sót lại.
     - Kiểm tra các dòng được tích chọn ở bảng dưới rồi bấm **`🗑 3. Diệt Sạch Tàn Dư Đã Tích (.REG Backup)`** — công cụ tự xuất tệp sao lưu `.reg` vào `%LOCALAPPDATA%\VXNQR-Cleaner\backups` trước khi xóa sạch.
4. **Tab `04 · Dọn Dự Án Dev Cũ`**:
   - Chọn thư mục chứa các dự án lập trình của bạn (ví dụ `C:\Projects`) → chọn số ngày nghỉ (`>= 30 ngày` hoặc `>= 60 ngày`) → bấm **Quét Dự Án**.
   - Tích chọn các dòng `node_modules` / Rust `target` / `.next` muốn thu hồi dung lượng rồi bấm **Dọn Các Mục Đã Tích** (mã nguồn, `.git` và tệp `.md` được giữ nguyên 100%).
5. **Tab `05 · Quản Lý Khởi Động`**:
   - Bấm **Làm mới danh sách** → chọn ứng dụng khởi động ngầm không cần thiết → bấm **Tạm tắt mục đang chọn** (được lưu vào kho `startup-vault.json` để bật lại bất kỳ lúc nào). Các mục `🔒 BẢO VỆ` (Defender, Driver, UniKey/EVKey) được khóa cứng an toàn.
6. **Tab `06 · Bác Sĩ Sửa Lỗi Win`**:
   - Cung cấp 6 nút chữa lỗi 1 chạm: **Chữa lỗi Mạng & gỡ Proxy chết sau VPN**, **Chữa Icon trắng & làm mới Explorer**, **Sửa kẹt Windows Update**, **Kiểm tra nhanh `DISM + SFC`**, **Quét & tự vá sâu `SFC /scannow`**, và **Tạo System Restore Point**.
7. **Tab `07 · Cập Nhật & Cài Đặt`**:
   - Bấm **Kiểm tra bản mới** để đối chiếu với GitHub Releases và bấm **Cập nhật OTA ngay** khi có phiên bản mới.

---

## 4. Đặt lịch tự động dọn rác định kỳ

```powershell
$action   = New-ScheduledTaskAction -Execute "cmd.exe" -Argument '/c "C:\Tools\vxnqr-smart-cleaner-pro\VXNQR-Smart-Cleaner-Pro.bat" --auto-safe'
$trigger  = New-ScheduledTaskTrigger -Weekly -DaysOfWeek Sunday -At 12:00PM
$settings = New-ScheduledTaskSettingsSet -StartWhenAvailable -AllowStartIfOnBatteries
Register-ScheduledTask -TaskName "VXNQR-Weekly-Safe-Clean" -Action $action -Trigger $trigger -Settings $settings -RunLevel Highest -Force
```
