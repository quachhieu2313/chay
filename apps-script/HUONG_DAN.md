# Tự động lấy buổi chạy từ Strava vào Lịch chạy cá nhân

Garmin tự đồng bộ sang Strava. Script này chạy trên máy chủ Google, cứ 30 phút lấy buổi chạy mới từ Strava và gửi vào app (tap/). Mở app là buổi chạy đã nằm trong Nhật ký, được đánh dấu xong, và lịch các ngày sau tự điều chỉnh.

Cần: tài khoản Google **chủ dự án Firebase `ke-hoach-chay`**, cũng là tài khoản bạn đăng nhập trong app.

## 1. Tạo ứng dụng Strava (khoảng 3 phút)

1. Mở https://www.strava.com/settings/api và đăng nhập Strava.
2. Điền:
   - Application Name: `Lich chay ca nhan`
   - Category: `Training`
   - Website: địa chỉ trang Lịch chạy của bạn
   - **Authorization Callback Domain: `localhost`**
3. Bấm Create. Strava yêu cầu tải biểu tượng lên: dùng file `tap/icon-192.png`.
4. Ghi lại **Client ID** và **Client Secret** (bấm Show).

## 2. Tạo script (khoảng 3 phút)

1. Mở https://script.google.com bằng đúng tài khoản Google ở trên, bấm **Dự án mới**, đặt tên `Strava → Lịch chạy`.
2. Bấm biểu tượng bánh răng **Cài đặt dự án**, bật **Hiển thị tệp kê khai "appsscript.json" trong trình chỉnh sửa**.
3. Quay lại **Trình chỉnh sửa**:
   - Mở `appsscript.json`, xoá hết, dán nội dung file `appsscript.json` ở thư mục này.
   - Mở `Code.gs`, xoá hết, dán nội dung file `strava-dong-bo.gs`.
4. Ở đầu `Code.gs`, điền `STRAVA_CLIENT_ID` và `STRAVA_CLIENT_SECRET`. Bấm Lưu (Ctrl+S).

## 3. Kết nối Strava

1. Trên thanh công cụ, chọn hàm **`buoc1_LayLinkStrava`**, bấm **Chạy**.
2. Lần đầu Google hỏi quyền: chọn tài khoản → **Nâng cao** → **Đi tới … (không an toàn)** → **Cho phép**. Cảnh báo này là vì script do bạn tự viết, chưa qua Google duyệt.
3. Trong **Nhật ký thực thi** có một đường link. Mở link, bấm **Authorize** trên Strava.
4. Trình duyệt chuyển tới `http://localhost/exchange_token?state=&code=XXXX&scope=...` và báo không mở được trang: bình thường. Chép phần **XXXX** (sau `code=`, trước `&scope`).
5. Dán vào `MA_STRAVA = 'XXXX'` ở đầu file, Lưu, rồi chạy hàm **`buoc2_NhapMaStrava`**. Nhật ký báo "Đã kết nối Strava".

Mã này chỉ dùng được một lần và hết hạn sau vài phút. Nếu báo lỗi, làm lại từ bước 3.1.

## 4. Bật tự động

1. Trong app Lịch chạy, chắc chắn đã **Đăng nhập Google** (nút góc trên báo đang đồng bộ).
2. Chạy hàm **`buoc3_BatTuDong`**. Script lấy 30 ngày gần nhất, rồi bật hẹn giờ 30 phút một lần.
3. Mở app: trang Hôm nay báo "Đã nhận N buổi chạy từ Strava". Xem tiến bộ ở **Lộ trình → Tiến bộ sức bền**.

Nếu báo "Có 2 người dùng app" (ví dụ vợ cũng đăng nhập app): trong app vào **Hồ sơ → Dữ liệu và quyền riêng tư**, chép **Mã tài khoản**, dán vào `FIREBASE_UID` ở đầu file, Lưu và chạy lại `buoc3_BatTuDong`.

## Hoạt động thế nào

- Buổi chạy (Run, Trail Run, chạy máy) được lấy km, thời gian di chuyển, tim trung bình, tim tối đa, nhịp bước, độ leo. Buổi từ 20 phút có thêm pace và tim từng km, và **tim trôi**.
- Nhiều buổi cùng ngày thì cộng lại, như khi nhập file Garmin.
- **Ngày bạn đã ghi tay trong app được giữ nguyên**, không bị ghi đè.
- Script không đọc vị trí hay đường chạy.

## Khi có lỗi

| Lỗi | Cách xử lý |
|---|---|
| `Không đọc được Firestore (403)` | Đang chạy script bằng tài khoản Google khác với chủ dự án Firebase. Mở script bằng đúng tài khoản. |
| `Chưa có dữ liệu app trên Firebase` | Mở app, bấm Đăng nhập Google, đợi báo đồng bộ xong rồi chạy lại. |
| `Strava từ chối` hoặc `Strava 401` | Đã bấm thu hồi quyền trên Strava, hoặc đổi Client Secret. Làm lại mục 3. |
| Buổi mới chưa hiện | Garmin có thể mất vài phút mới đẩy sang Strava. Script chạy 30 phút một lần, hoặc chạy tay hàm `dongBo`. |

Các hàm khác: `tatTuDong` (tắt hẹn giờ), `layLai30Ngay` (gửi lại 30 ngày gần nhất).

Không chia sẻ dự án script: trong đó có Client Secret của Strava.
