# Hướng dẫn Cài đặt, Sử dụng & Tự Build trên Windows 10 / 11 (v5.2)

**VXNQR Smart Cleaner Pro v5.2** cung cấp song song **2 phiên bản chính thức** trong cùng một kho mã nguồn để đáp ứng mọi nhu cầu sử dụng.

---

## 1. Chọn phiên bản phù hợp & Cài đặt trong 30 giây

### Cách 1 — Bản Desktop App Hiện Đại `VXNQR-Smart-Cleaner-Pro.exe` (Khuyên dùng)
1. Tải tệp **`VXNQR-Smart-Cleaner-Pro.exe`** từ trang [**Releases v5.2.0**](https://github.com/0xdatprofile/vxnqr-smart-cleaner-pro/releases/latest) (chỉ ~19.3 MB, dạng Portable chạy ngay không cần cài đặt).
2. Đặt ở Desktop hoặc thư mục bất kỳ → **Nhấp đúp chuột** → bấm **Yes** ở hộp thoại UAC để mở giao diện **Obsidian Aurora Studio v5.2** (tận dụng Edge WebView2 có sẵn trên mọi bản Windows 10/11, tự động nhận diện DPI Per-Monitor V2 và căn khớp khung cửa sổ thông minh từ màn `1366×768` tới `4K`).
3. Chuyển đổi linh hoạt giữa **Chế độ Tối (`Obsidian`)** và **Chế độ Sáng (`Porcelain`)** ngay ở góc dưới bên trái.

### Cách 2 — Bản Siêu Gọn 1 Tệp `VXNQR-Smart-Cleaner-Pro.bat` (Portable thuần văn bản)
1. Tải duy nhất tệp **`VXNQR-Smart-Cleaner-Pro.bat`** (~348 KB).
2. Nhấp đúp chuột để mở cửa sổ WPF Dark-Glass hoặc chạy cờ `--cmd` / `--auto-safe` / `--scan-uninstall="..."` cho tự động hóa.

---

## 2. Hướng dẫn sử dụng nhanh 8 phân hệ trên Desktop Studio v5.2

1. **`01 · Dọn nhanh (18 mục · Byte Vật Lý Thực)`**: Tự động quét 18 danh mục rác an toàn chuẩn byte vật lý thực (`GetCompressedFileSizeW`, khử 100% Sparse/Hardlink/Cloud ảo) trong `~2.6 giây` (Thùng rác giải mã tên gốc `$I`/`$R`, Delivery Optimization `NetworkService`, Desktop App Cache, GPU Shader Cache, File trùng 3 lớp SHA-256, Phiên bản phần mềm cũ không đang chạy, `GoogleUpdater crx_cache`, `EdgeUpdate`, CapCut, Cache trình duyệt, Zalo PC, Temp `>6h`, CrashDumps, RDP Cache, Dev Cache, Docker, Model AI HuggingFace). Bấm nút **`Soi tệp`** ở cuối mỗi dòng để xem **2 Tab** (*Từng tệp lớn nhất Top 500* + *Theo thư mục nguồn khớp 100%*) và **bỏ tích giữ lại bất kỳ tệp lẻ nào** trước khi dọn.
2. **`02 · Dọn chuyên sâu`**: Chọn ổ (`C:\`, `D:\`, `E:\`...) và bấm **Quét toàn ổ MFT** — đọc thẳng bảng **NTFS `$MFT`** theo tổng Data-Run Clusters vật lý thật (`no > 0`, khớp `>99.3%` Windows Explorer) trong vài giây và gom nhóm 8 khu vực chiếm dung lượng lớn nhất (Build code dự án cũ `>= 30 ngày`, Cache lập trình, AI & model, Docker/WSL, Tải về, Video...). Hỗ trợ bấm **Soi Top 200 tệp** trong từng thư mục và mặc định chuyển an toàn vào **Thùng rác Windows** (kèm nút **Dọn Thùng rác ngay**).
3. **`03 · Cây thư mục`**: Dùng chung kết quả quét `$MFT` (chi tiết tới `1 MB`, hiển thị minh bạch vùng hệ thống `$MFT / $UsnJrnl`) để duyệt cây thư mục mở rộng theo dung lượng vật lý thật hoặc chuyển sang tab **File lớn nhất** (Top 400 tệp nặng nhất trên ổ).
4. **`04 · Gỡ tận gốc 9 tầng (PRO)`**:
   - Lọc tức thì theo `Tất cả` / `Mồ côi` / `>60 ngày chưa mở` (`UserAssist`) / `Portable`, hoặc bấm **`Trỏ .EXE / .LNK`** / **`Trỏ Thư mục Tool`** cho bất kỳ tool Portable nào.
   - Bấm vào phần mềm để tự động truy vết đủ **9 tầng dấu vết** (`Thư mục gốc` → `AppData`/`ProgramData` → `.dotfolder` → `.LNK` → `Startup` → `Task` → `Service` → `CrashDumps` → `Registry`).
   - Bấm **Gỡ gốc + Quét sót** hoặc **Diệt (N)** (tự động sao lưu khóa Registry ra tệp `.reg` tại `%LOCALAPPDATA%\VXNQR-Cleaner\backups`).
5. **`05 · Fix Lag & RAM`**: Thu hồi RAM nền bằng Win32 `EmptyWorkingSet`, tối ưu DNS/TCP/Ping, chọn gói nguồn Power Plan và **Hoàn tác 100% mặc định gốc**.
6. **`06 · Khởi động`**: Tạm tắt / bật lại các ứng dụng khởi động cùng Windows qua kho `startup-vault.json`, khóa cứng bảo vệ Defender / Driver / UniKey.
7. **`07 · Bác sĩ Windows`**: 6 nút chữa lỗi 1 chạm: Gỡ Proxy nội bộ chết sau VPN, tái tạo Icon Cache & làm mới Explorer, làm mới Windows Update, `DISM + SFC` và tạo System Restore Point.
8. **`08 · Tình trạng`**: Xem S.M.A.R.T chi tiết toàn bộ ổ cứng vật lý (`NVMe`, `SATA`, `USB SSD`), dung lượng tất cả phân vùng và kiểm tra bản cập nhật mới OTA.
9. **Ngăn kéo `Live Request Stream`** ở cạnh dưới cùng: Bấm để mở/thu gọn dòng nhật ký `REQ#001`... chi tiết theo thời gian thực.

---

## 3. Tự build Desktop Studio từ mã nguồn (dành cho lập trình viên)

Yêu cầu: **Python 3.12+** và **Node.js 20+**.

```powershell
git clone https://github.com/0xdatprofile/vxnqr-smart-cleaner-pro.git
cd vxnqr-smart-cleaner-pro

# 1. Cài đặt phụ thuộc & build giao diện React 19 + Tailwind CSS v4
cd app\webui
npm install
npm run build
cd ..\..

# 2. Chạy thử trực tiếp từ Python (hoặc kiểm định Khiên 8 lớp)
py -m pip install -r requirements.txt pyinstaller
py app\main.py --self-test
py app\main.py

# 3. Đóng gói 1 tệp VXNQR-Smart-Cleaner-Pro.exe độc lập
py -m PyInstaller --onefile --noconsole --name "VXNQR-Smart-Cleaner-Pro" --icon "assets\icon.ico" --add-data "app\webui\dist;webui\dist" --paths "app" --collect-all webview --noconfirm "app\main.py"
```
