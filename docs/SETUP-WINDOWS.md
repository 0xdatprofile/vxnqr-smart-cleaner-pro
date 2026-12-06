# Hướng dẫn Cài đặt & Sử dụng trên Windows 10 / 11

Tài liệu này hướng dẫn từng bước rõ ràng nhất để bất kỳ ai sử dụng Windows 10 hoặc Windows 11 đều có thể tải về, thiết lập icon đẹp trên Desktop và vận hành **VXNQR Smart Cleaner Pro** an toàn 100%.

---

## 1. Yêu cầu hệ thống

- **Hệ điều hành**: Windows 10 (1809 trở lên) hoặc Windows 11 (64-bit / 32-bit).
- **Thành phần có sẵn**: Chỉ sử dụng `cmd.exe` và **Windows PowerShell 5.1** tích hợp sẵn trong Windows — **không cần cài Python, Node.js hay .NET thêm**.
- **Quyền hạn**: Quyền **Administrator** (công cụ sẽ tự động bật hộp thoại UAC hỏi xác nhận khi mở).

---

## 2. Hai cách cài đặt trên máy Windows

### Cách A — Dùng siêu gọn với 1 tệp `.bat` duy nhất (Portable)

Phù hợp khi muốn chép vào USB hoặc gửi nhanh cho bạn bè qua Telegram/Zalo:

1. Tải tệp **`VXNQR-Smart-Cleaner-Pro.bat`** từ trang chủ repo hoặc mục **Releases**.
2. Đặt tệp tại **Desktop** (hoặc bất kỳ thư mục nào, hỗ trợ cả đường dẫn có dấu cách và tiếng Việt).
3. Nếu tải từ Internet, nên bỏ chặn SmartScreen 1 lần duy nhất:
   - Nhấp **chuột phải** vào `VXNQR-Smart-Cleaner-Pro.bat` → chọn **Properties** (Thuộc tính).
   - Ở góc dưới cùng tab **General**, tích chọn **Unblock** (Bỏ chặn) → bấm **Apply** → **OK**.
4. **Nhấp đúp chuột** vào tệp → bấm **Yes** ở cửa sổ UAC để mở giao diện chính.

> Nếu chưa tích Unblock mà bấm mở thẳng, Windows Defender SmartScreen có thể hiện bảng xanh **"Windows protected your PC"**. Đây là cơ chế mặc định với mọi tệp `.bat` tải từ Internet chưa mua chứng chỉ EV Code Signing. Bạn chỉ cần bấm dòng chữ **More info** → bấm nút **Run anyway** (toàn bộ mã nguồn đều mở 100% dạng văn bản thuần để bạn mở bằng Notepad kiểm tra trước khi chạy).

### Cách B — Cài đặt đầy đủ kèm Icon Logo đẹp trên Desktop (Khuyên dùng)

Phù hợp cho máy cá nhân muốn có biểu tượng ứng dụng chuyên nghiệp ngay trên màn hình Desktop:

1. **Tải toàn bộ dự án**:
   - **Bằng trình duyệt**: Bấm nút xanh **Code** → **Download ZIP** → giải nén vào một thư mục cố định (ví dụ: `C:\Tools\vxnqr-smart-cleaner-pro\`).
   - **Hoặc bằng Git**:
     ```powershell
     git clone https://github.com/0xdatprofile/vxnqr-smart-cleaner-pro.git C:\Tools\vxnqr-smart-cleaner-pro
     ```
2. Vào thư mục vừa giải nén, **nhấp đúp chuột** vào tệp **`Create-Desktop-Shortcut.bat`**.
3. Ngay lập tức, biểu tượng **`VXNQR Smart Cleaner Pro`** (có sẵn logo khiên xanh cyan/ngọc bích `assets\icon.ico` và đã bật sẵn quyền Administrator) sẽ xuất hiện trên Desktop của bạn.
4. *(Lưu ý: Không xóa thư mục giải nén sau khi tạo lối tắt, vì lối tắt trỏ về thư mục đó).*

---

## 3. Quy trình sử dụng chuẩn an toàn nhất

Khi mở công cụ, màn hình sẽ tự động chuyển sang font Unicode TrueType (`Cascadia Mono` / `Consolas`) chuẩn tiếng Việt 100%. Bạn chỉ cần **bấm trực tiếp 1 phím số** (không cần nhấn Enter):

### Bước 1 — Chạy Quét thử trước (Bấm phím `1`)

- Chế độ **Dry-Run (0% xóa)** quét qua toàn bộ 5 tầng + bộ nhận diện Heuristic và liệt kê từng mục rác phát hiện được cùng dung lượng dự kiến giải phóng.
- Giúp bạn kiểm chứng trước 100% những gì sẽ được dọn trên máy mình hoặc máy người khác.

### Bước 2 — Dọn thông minh an toàn (Bấm phím `2` — Khuyên dùng)

- Thực hiện dọn sạch 5 tầng rác kỹ thuật + các mục rác ngoài vùng đã khớp chữ ký an toàn.
- **Mẹo tối đa dung lượng**: Nếu muốn dọn luôn bộ nhớ đệm của **Chrome / Edge / Firefox / Discord**, hãy **đóng trình duyệt** trước khi bấm phím `2` (khi trình duyệt đang mở, công cụ tự động bỏ qua để bảo vệ phiên làm việc — và ngay cả khi dọn lúc đã đóng, toàn bộ Cookie, mật khẩu, tab/bookmark, Extension vẫn được giữ nguyên 100%).

### Bước 3 — Tối ưu chuyên sâu Pro (Bấm phím `3` — Nên chạy 1 lần đầu)

Ngoài toàn bộ mục `[2]`, chế độ Pro chạy thêm 5 tối ưu tầng sâu cho máy Windows:

1. **Gỡ các gói `Microsoft.WindowsAppRuntime` cũ không còn ứng dụng nào phụ thuộc**: Giữ lại chính xác các phiên bản đang được hệ thống dùng, giúp nhẹ `C:\Program Files\WindowsApps` thêm ~0,5–1,5 GB.
2. **Khiên chặn dump GPU 15–20 GB (`FullLiveReportsMax = 0`)**: Hỏi xác nhận `[Y/N]`. Ngăn Windows đổ cả 15–20 GB bộ nhớ RAM xuống `C:\Windows\LiveKernelReports\` khi driver card đồ họa bị treo thoáng qua (vẫn giữ nguyên minidump nhỏ vài MB để chẩn đoán lỗi).
3. **Tắt NTFS Reserved Storage (~5–7 GB)**: Chỉ đề xuất hỏi `[Y/N]` khi ổ C đang còn trống **trên 80 GB**.
4. **Dọn cache an toàn trong WSL2 Ubuntu** (nếu máy có chạy WSL2): Chỉ xóa `/root/.npm/_cacache`, `apt-get clean` và rút gọn log `journal` về 20 MB — **không tắt WSL** và không chạm dữ liệu người dùng.
5. **Nén trong suốt WOF LZX (`compact /exe:lzx`)**: Hỏi xác nhận `[Y/N]`. Áp dụng cơ chế nén chính hãng của nhân Windows (`wof.sys`, giống `CompactOS`) lên các thư mục SDK/công cụ tĩnh lớn (`Visual Studio`, `Windows Kits`, `Python`, `.NET`, `Git`, `Go`, `.rustup`, `WPS Office`...). **Không xóa bất kỳ tệp nào**, có thể tiết kiệm **5–10 GB** thực trên ổ C.

### Bước 4 — Phân tích ổ C & Tạo điểm khôi phục (Phím `4` và `5`)

- Bấm **`4`** để xem Top 10 thư mục nặng nhất trong User Profile và Top 10 tệp đơn lẻ ≥ 300 MB (chỉ xem, tự bạn quyết định xử lý thủ công).
- Bấm **`5`** để tạo nhanh 1 **System Restore Point** mới sau khi máy đã sạch sẽ.

---

## 4. Cách hoàn tác (Undo) các tùy chọn Pro nếu cần

Mọi tối ưu ở chế độ `[3] Pro` đều sử dụng API/lệnh chính thống của Microsoft và có thể đảo ngược chỉ bằng 1 dòng lệnh PowerShell (quyền Admin):

| Tùy chọn Pro | Lệnh hoàn tác về mặc định Windows |
| :--- | :--- |
| Bật lại NTFS Reserved Storage | `dism /Online /Set-ReservedStorageState /State:Enabled` |
| Bật lại Full Live Kernel Reports | `Remove-ItemProperty -Path "HKLM:\SYSTEM\CurrentControlSet\Control\CrashControl\FullLiveKernelReports" -Name "FullLiveReportsMax"` |
| Giải nén WOF LZX cho 1 thư mục | `compact /u /s:"C:\Duong\Dan\Thu\Muc" /a /i` |

---

## 5. Đặt lịch tự động dọn rác hằng tuần (Tùy chọn nâng cao)

Nếu muốn Windows tự động dọn rác Tầng 1–5 mỗi Chủ Nhật lúc 12:00 trưa mà không cần bấm tay:

```powershell
$action   = New-ScheduledTaskAction -Execute "cmd.exe" -Argument '/c "C:\Tools\vxnqr-smart-cleaner-pro\VXNQR-Smart-Cleaner-Pro.bat" --auto-safe'
$trigger  = New-ScheduledTaskTrigger -Weekly -DaysOfWeek Sunday -At 12:00PM
$settings = New-ScheduledTaskSettingsSet -StartWhenAvailable -AllowStartIfOnBatteries
Register-ScheduledTask -TaskName "VXNQR-Weekly-Safe-Clean" -Action $action -Trigger $trigger -Settings $settings -RunLevel Highest -Force
```

Toàn bộ lịch sử dọn tự động được lưu sạch sẽ tại:
`%LOCALAPPDATA%\VXNQR-Cleaner\logs\clean-YYYYMMDD-HHMMSS.log`

---

## 6. Xử lý sự cố thường gặp (FAQ)

- **Hỏi: Mở file `.bat` bị lỗi font tiếng Việt trên Windows 10 đời rất cũ?**
  - *Đáp*: Công cụ tự động gọi Win32 `SetCurrentConsoleFontEx` để chuyển sang `Cascadia Mono` → `Consolas` → `Lucida Console`. Nếu cửa sổ `cmd.exe` của bạn đang bật **Use legacy console**, hãy nhấp chuột phải thanh tiêu đề cửa sổ → **Properties** → bỏ tích **Use legacy console** → mở lại là mượt 100%.
- **Hỏi: Công cụ có làm mất đăng nhập Chrome, tài liệu Desktop, file `.md` skill hay dữ liệu AI không?**
  - *Đáp*: **Tuyệt đối không.** Bạn có thể tự kiểm chứng ngay bằng lệnh `VXNQR-Smart-Cleaner-Pro.bat --self-test` — hệ thống sẽ chạy bài kiểm tra chặn cứng 16 đường dẫn nhạy cảm và hiển thị kết quả `16/16`.
- **Hỏi: Tại sao chạy xong vẫn còn vài tệp trong `%TEMP%` bị ghi "bỏ qua đang khóa"?**
  - *Đáp*: Đó là các tệp đang được Windows hoặc ứng dụng đang mở sử dụng trực tiếp (hoặc mới tạo dưới 6 giờ). Công cụ chủ động bỏ qua thay vì ép đóng ứng dụng của bạn.
