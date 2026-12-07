# Hướng dẫn Cài đặt & Sử dụng trên Windows 10 / 11 (Phiên bản v2.0)

Tài liệu này hướng dẫn từng bước rõ ràng nhất để bất kỳ ai sử dụng Windows 10 hoặc Windows 11 đều có thể tải về, gắn icon đẹp trên Desktop và vận hành **VXNQR Smart Cleaner Pro v2.0** an toàn 100%.

---

## 1. Yêu cầu hệ thống

- **Hệ điều hành**: Windows 10 (1809 trở lên) hoặc Windows 11 (64-bit / 32-bit).
- **Thành phần có sẵn**: Chỉ sử dụng `cmd.exe` và **Windows PowerShell 5.1** tích hợp sẵn trong Windows — **không cần cài Python, Node.js hay .NET thêm**.
- **Quyền hạn**: Quyền **Administrator** (công cụ tự động bật hộp thoại UAC khi mở; riêng lệnh kiểm thử `--self-test` chạy được ngay cả khi không cần UAC).

---

## 2. Hai cách cài đặt trên máy Windows

### Cách A — Dùng siêu gọn với 1 tệp `.bat` duy nhất (Portable)

Phù hợp khi muốn đặt ngay trên Desktop, chép vào USB kỹ thuật hoặc gửi nhanh cho bạn bè:

1. Tải tệp **`VXNQR-Smart-Cleaner-Pro.bat`** từ trang chủ repo hoặc mục **Releases (`v2.0.0`)**.
2. Đặt tệp tại **Desktop** (hoặc bất kỳ thư mục nào).
3. Bỏ chặn SmartScreen 1 lần duy nhất (nếu tải qua trình duyệt):
   - Nhấp **chuột phải** vào `VXNQR-Smart-Cleaner-Pro.bat` → chọn **Properties** (Thuộc tính).
   - Ở góc dưới tab **General**, tích **Unblock** → bấm **Apply** → **OK**.
4. **Nhấp đúp chuột** vào tệp → bấm **Yes** ở cửa sổ UAC để mở giao diện chính.

> Nếu chưa tích Unblock mà mở thẳng, Windows SmartScreen có thể hiện bảng xanh **"Windows protected your PC"**. Bạn chỉ cần bấm **More info** → **Run anyway** (toàn bộ mã nguồn là văn bản thuần 100%, không mã hóa ẩn, có thể mở bằng Notepad kiểm tra bất kỳ lúc nào).

### Cách B — Cài đặt đầy đủ kèm Icon Logo đẹp trên Desktop (Khuyên dùng)

1. **Tải toàn bộ dự án**:
   - **Bằng trình duyệt**: Bấm nút xanh **Code** → **Download ZIP** → giải nén vào thư mục cố định (ví dụ: `C:\Tools\vxnqr-smart-cleaner-pro\`).
   - **Hoặc bằng Git**:
     ```powershell
     git clone https://github.com/0xdatprofile/vxnqr-smart-cleaner-pro.git C:\Tools\vxnqr-smart-cleaner-pro
     ```
2. Nhấp đúp chuột vào **`Create-Desktop-Shortcut.bat`** (hoặc bấm phím **`7`** ngay trong menu chính của công cụ).
3. Biểu tượng **`VXNQR Smart Cleaner Pro`** gắn sẵn logo `assets\icon.ico` và quyền Administrator sẽ xuất hiện ngay trên Desktop.

---

## 3. Quy trình vận hành chuẩn cho máy mượt & bền ổ cứng nhất

Khi mở công cụ, thanh tiêu đề tự động hiển thị trực tiếp **tình trạng S.M.A.R.T ổ cứng (NVMe/SSD, nhiệt độ, TRIM)** và **mức sử dụng RAM**. Bạn chỉ cần **bấm trực tiếp phím số `[0–7]`** (không cần nhấn Enter):

### Bước 1 — Quét thử xem trực tiếp Live Request Log (Phím `1`)

- Chế độ **Dry-Run (0% xóa)** chạy qua đủ 5 tầng mở rộng + Heuristic v2.0.
- Bạn sẽ thấy từng dòng yêu cầu `REQ#001`, `REQ#002`... chạy mượt trên `cmd.exe`, hiển thị rõ tệp nào được nhận diện là rác, mục nào đã sạch `0 B` và mục nào được `[KHIÊN]` khóa bảo vệ.

### Bước 2 — Dọn thông minh an toàn (Phím `2` — Khuyên dùng định kỳ)

- Dọn sạch toàn bộ rác kỹ thuật 5 tầng + 7 chữ ký Heuristic ngoài vùng.
- **Mẹo tối đa dung lượng**: Đóng các trình duyệt (**Chrome, Edge, Brave, Opera GX, Firefox...**) và ứng dụng chat/media (**Discord, Teams, Slack, Steam**) trước khi bấm phím `2` nếu muốn dọn luôn bộ đệm của chúng (công cụ vẫn giữ nguyên **100% Cookie, đăng nhập, lịch sử, Extension và dự án**).

### Bước 3 — Tối ưu chuyên sâu Pro (Phím `3` — Nên chạy 1 lần mỗi tháng)

Chạy toàn bộ mục `[2]` và kiểm tra thêm 5 hạng mục tầng sâu:
1. Gỡ các gói `Microsoft.WindowsAppRuntime` cũ không còn ứng dụng nào phụ thuộc.
2. Bật khiên `FullLiveReportsMax = 0` chặn Windows tự sinh tệp dump GPU 15–20 GB.
3. Tắt NTFS Reserved Storage (~5–7 GB, chỉ gợi ý khi ổ C còn trống > 80 GB).
4. Dọn cache an toàn trong WSL2 Ubuntu mà không tắt WSL.
5. **Nén WOF LZX thông minh**: Tự kiểm tra và **bỏ qua các thư mục SDK đã được nén từ trước** để tránh ghi lặp lại lên ổ SSD.

### Bước 4 — Trung tâm Fix Lag & Tối ưu RAM / Mạng / FPS (Phím `4` — Mới ở v2.0)

Bấm phím **`4`** để mở bảng điều khiển tăng tốc thời gian thực:
- **`[A]` Tối ưu toàn diện 1 chạm ★**: Tự sao lưu Registry gốc → Giải phóng RAM rảnh → Làm sạch DNS & khôi phục chuẩn `TCP Auto-Tuning = normal` → Giảm độ trễ menu & ưu tiên khung hình GPU/MMCSS chuẩn Microsoft → Xác thực lệnh `TRIM` bảo vệ ổ SSD.
- **`[R]` Giải phóng RAM tức thì (2 giây)**: Thu gọn Working-Set của các tiến trình chạy nền mà không làm văng ứng dụng đang mở.
- **`[N]` Tối ưu Mạng, DNS & Đo Ping**: Làm mới bộ đệm mạng mà không làm rớt SSH/VPN, đo trực tiếp độ trễ kết nối tới Cloudflare (`1.1.1.1:443`) trước và sau.
- **`[P]` Chế độ Nguồn điện thông minh**: Tự nhận biết **Máy bàn (Desktop)** hay **Laptop (có Pin)** để tư vấn chuyển `Balanced`, `High Performance` hoặc `Ultimate Performance` (chống nhân bản trùng lặp GUID).
- **`[U]` Hoàn tác 100% về mặc định gốc**: Khôi phục nguyên trạng toàn bộ khóa Registry từ bản sao lưu `%LOCALAPPDATA%\VXNQR-Cleaner\backups\registry-default-backup.json` và đưa gói nguồn về `Balanced`.

### Bước 5 — Kiểm tra S.M.A.R.T SSD & Tạo điểm khôi phục (Phím `5` và `6`)

- Phím **`5`**: Xem bảng chỉ số S.M.A.R.T NAND (Nhiệt độ, Độ mòn `%`, Giờ chạy, trạng thái TRIM), Top 10 thư mục nặng nhất, Top 10 tệp ≥ 300 MB và gợi ý các thư mục `AppData` cũ > 120 ngày không còn dùng.
- Phím **`6`**: Tạo nhanh 1 **System Restore Point** sạch.

---

## 4. Cách hoàn tác (Undo) mọi thiết lập

- **Với các tối ưu Fix Lag (Mục `[4]`)**: Chỉ cần mở công cụ → bấm **`4`** → bấm **`U`** (hoặc chạy lệnh `VXNQR-Smart-Cleaner-Pro.bat --undo-tweaks`).
- **Với các tùy chọn tầng sâu ở chế độ `[3] Pro`**:

| Tùy chọn Pro | Lệnh hoàn tác về mặc định Windows |
| :--- | :--- |
| Bật lại NTFS Reserved Storage | `dism /Online /Set-ReservedStorageState /State:Enabled` |
| Bật lại Full Live Kernel Reports | `Remove-ItemProperty -Path "HKLM:\SYSTEM\CurrentControlSet\Control\CrashControl\FullLiveKernelReports" -Name "FullLiveReportsMax"` |
| Giải nén WOF LZX cho 1 thư mục | `compact /u /s:"C:\Duong\Dan\Thu\Muc" /a /i` |

---

## 5. Đặt lịch tự động dọn rác hằng tuần

```powershell
$action   = New-ScheduledTaskAction -Execute "cmd.exe" -Argument '/c "C:\Tools\vxnqr-smart-cleaner-pro\VXNQR-Smart-Cleaner-Pro.bat" --auto-safe'
$trigger  = New-ScheduledTaskTrigger -Weekly -DaysOfWeek Sunday -At 12:00PM
$settings = New-ScheduledTaskSettingsSet -StartWhenAvailable -AllowStartIfOnBatteries
Register-ScheduledTask -TaskName "VXNQR-Weekly-Safe-Clean" -Action $action -Trigger $trigger -Settings $settings -RunLevel Highest -Force
```

Nhật ký chi tiết từng tệp luôn được lưu minh bạch tại: `%LOCALAPPDATA%\VXNQR-Cleaner\logs\`.
