# Chạy và nhà mình

Trang tĩnh (HTML + CSS + JS, không cần build), chạy trên GitHub Pages:

- `index.html`: trang chủ, có link tới các trang dưới.
- `bai-tap-bo-tro.html`: bài tập bổ trợ (kỹ thuật chạy, sức mạnh, tạ, core, giãn cơ) và buổi mẫu.
- `dong-bo.js`: đồng bộ đánh dấu, ghi chép, mức tạ của 2 trang trên giữa các máy. Chưa đăng nhập thì chỉ lưu trên trình duyệt đang dùng (localStorage); bấm "Đăng nhập Google để lưu lên mạng" ở đầu trang (cùng tài khoản với trang Kế hoạch) thì lưu thêm lên Firestore ở `habits/lich-tap_<uid>` và `habits/bo-tro_<uid>`. Không cần sửa Rules. Nút tắt hình chuyển động và tab đang xem vẫn riêng từng máy.
- `tap/`: **Lịch chạy cá nhân**, dùng cho nhiều người. Mỗi người điền hồ sơ (tuổi, nhịp tim nghỉ/tối đa, km mỗi tuần, kết quả gần đây, mục tiêu road hoặc trail, ngày rảnh), trang tự tạo lịch theo tuần và nhận xét sau mỗi buổi chạy.
  - `tap/lich.js`: bộ tạo lịch (không cần mạng). Vùng nhịp tim Karvonen, pace theo VDOT, chia giai đoạn nền/tăng cường/cao điểm/giảm tải, tăng khối lượng tối đa khoảng 10% mỗi tuần, tuần giảm tải mỗi 4 tuần, tối đa 2 bài nặng không liền nhau, trail tính số mét leo và chạy dài hai ngày liền.
  - `tap/app.js`: giao diện. Lịch không lưu mà tạo lại từ hồ sơ; chỉ lưu hồ sơ, ghi chép, ô đánh dấu, kiểm tra buổi sáng, giày.
    Sửa hồ sơ giữa chừng thì các tuần đã qua giữ theo hồ sơ cũ (`hs.cu`). Lịch tự giảm tuần sau khi có đau, tim cao, quá sức, bỏ nhiều buổi, sáng chưa hồi phục (người dùng bấm giữ nguyên được).
    Có: kiểm tra buổi sáng, chỉnh pace theo trời nóng, kế hoạch ngày thi, thời gian mục tiêu, vùng theo LTHR, nhật ký và ghi buổi ngoài lịch, theo dõi km giày, xuất lịch .ics, trang hướng dẫn.
  - Tập nhiều năm (road): `hs.lienTuc`, `hs.daiHan`. Hết khối thì `khoiTiep()` tạo khối mới từ nhật ký (km 4 tuần, buổi dài 8 tuần, VDOT tốt nhất 90 ngày từ các buổi hết sức), chu kỳ nền → tốc độ → sức bền (→ marathon), đỉnh khối lượng +8% (`dinhMoi`). Khối cũ lưu ở `hs.khoi` để tra ngày cũ. Trang Lộ trình: thể lực, khối, dự báo 3 năm, kỷ lục, km mỗi tháng, cảnh báo tải 7 ngày/28 ngày.
  - `tap/doc-file.js`: đọc file .fit/.tcx/.gpx/.zip (Garmin Export Original) ngay trong trình duyệt; không lưu toạ độ.
  - `tap/manifest.webmanifest`, `tap/sw.js`, `tap/icon-*.png`: cài lên điện thoại như ứng dụng, mở được khi không có mạng. Đổi file của trang thì không cần đổi gì; đổi danh sách file cần lưu thì tăng `V` trong `sw.js`.
  - Dữ liệu: localStorage, và nếu đăng nhập Google thì `runners/<uid>` trên Firestore. Cần thêm khối `match /runners/{uid}` trong `firestore.rules` vào Rules trên console (không cần đổi email). Đăng xuất xoá bản trên máy; trang Dữ liệu có tải về JSON và xoá vĩnh viễn.
- `giai/`: **Lịch giải chạy**. Danh sách giải sắp diễn ra ở Việt Nam, lọc theo loại, cự ly, vùng, tháng. Đánh dấu Quan tâm / Đã đăng ký (lưu trên máy, đăng nhập Google thì đồng bộ ở `habits/giai_<uid>`, không cần sửa Rules), thêm giải tự nhập, xuất .ics. Giải đã đăng ký có nút "Thêm vào lịch tập": mở `tap/?gp=<ngày>&km=&dh=&ten=` và điền sẵn ô "Ngày này đi chạy giải?" của ngày đó.
  - `scripts/quet_giai.py`: quét rồi gộp giải trùng giữa các trang, đoán vùng theo địa điểm, ghi `giai/du-lieu.json`. Chạy thử: `python scripts/quet_giai.py --thu`.
    - Đọc thẳng HTML (thư viện chuẩn Python): Pace8 (danh sách sự kiện), EnjoySport (`llms.txt` + JSON-LD từng giải), 5BIB (`/giai-chay`), iRace (giải thật: sitemap sự kiện `irace.vn`, mở trang giải sửa trong ~10 tháng, đọc JSON-LD; bỏ "thử thách" kéo dài > 7 ngày), TikPik (`/events/` 1 trang, mở trang giải sắp tới lấy cự ly), iRace Online (`app.irace.vn`, bỏ giải nội bộ doanh nghiệp miễn phí), VietRace365 (giải còn nút Đăng ký, đọc "Thời gian tính thành tích" trong trang giải).
    - Cần trình duyệt (Playwright, danh sách tải bằng JavaScript): ActiUp (`/vi/events/sports`, lật trang tới khi gặp trang toàn giải đã qua), vRace (`/su-kien`). Máy không có Playwright thì 2 nguồn này báo lỗi, giữ dữ liệu cũ, các nguồn khác vẫn chạy.
    - iRace Online, VietRace365, vRace là giải online: loại `online`, trang mặc định ẩn, chọn "Chỉ giải online" hoặc "Tất cả" để xem.
  - Tab **Mới nhất**: script ghi `lanDau` (lúc đầu tiên thấy giải) và `daThay` (link trang bán vé -> lúc thấy) trong `giai/du-lieu.json`; giải có link đã từng thấy thì không tính là mới. Tab liệt kê giải mới trong 14 ngày, chia theo ngày, kèm giờ phát hiện; nhãn "Mới" ở các tab khác cho giải mới trong 3 ngày.
  - Bộ nhớ đệm `boNho` trong `giai/du-lieu.json`: trang giải iRace chỉ mở lại khi `lastmod` trong sitemap đổi, cự ly TikPik chỉ lấy 1 lần mỗi trang. Lần quét thường mất khoảng 1–2 phút thay vì 3–5 phút.
  - `.github/workflows/quet-giai.yml`: chạy script mỗi giờ (phút thứ 7) và commit nếu có thay đổi (chạy tay ở tab Actions). Một trang lỗi thì giữ giải cũ của trang đó tối đa 14 ngày.
- `qua/`: **Lịch bào quà**. Chương trình tặng quà, miễn phí, 0đ, hàng giá dưới 10.000đ ở TP.HCM. Tab Đang có (mặc định ẩn tin chỉ giảm giá), Sản phẩm hời (dưới 10.000đ, mua là được tặng), Đã lưu (Lưu / Đã bào xong, tự ghi chương trình), Danh bạ cửa hàng (~50 chuỗi). Đồng bộ ở `habits/qua_<uid>`.
  - `scripts/quet_qua.py`: Google News RSS (10 câu tìm gom theo nhóm chuỗi + 3 câu chung "check-in nhận quà", "khai trương tặng", "đồng giá 1.000đ"; nghỉ 6 giây giữa các lần, bị 429 thì chờ 60 giây), Co.opmart (`/tin-khuyen-mai`, đọc hạn trong bài), Circle K (ưu đãi tháng), GS25 (`/vi/tin-tuc`, đọc hạn trong thể lệ), Ministop (bài trên trang chủ + `/vi/campaign`), 7-Eleven (banner chương trình + dữ liệu sản phẩm nhúng trong trang chủ), Kingfoodmart (chiến dịch trên trang chủ; sản phẩm bằng Playwright), Bách hóa Xanh (Playwright, `/khuyen-mai`). Sản phẩm: giữ giá < 10.000đ hoặc có "tặng" (mua X tặng Y). Chương trình lấy từ trang chính thức luôn hiện, kể cả khi chỉ giảm giá. Lọc bằng chữ còn dấu (bỏ dấu thì "đám tang" thành "tặng"); bỏ tin bắt bớ, từ thiện, tỉnh khác, nước ngoài, bài cẩm nang. Tin không rõ hạn giữ 21 ngày. Chạy thử: `python scripts/quet_qua.py --thu`.
  - `.github/workflows/quet-qua.yml`: chạy lúc 05:30 mỗi ngày, commit `qua/du-lieu.json` nếu có thay đổi.
  - Không quét được: Long Châu (Cloudflare chặn trình duyệt tự động), WinMart (phải chọn cửa hàng), Lotte Mart, Kingfoodmart (không có giá trong trang) - chỉ có link trong danh bạ và tin báo.
- `thong-tin-giai/`: **Thông tin giải**. So thành tích với kết quả các giải đã diễn ra. Tab Vị trí của tôi (top bao nhiêu %, phân bố thời gian, các mốc cần đạt, theo năm, theo vùng), Chọn giải podium (mỗi giải một dòng, chấm là hạng 3 tổng hoặc nhóm tuổi từng năm so với thời gian của bạn), Sắp diễn ra (giải trong `giai/du-lieu.json` ghép với kết quả năm trước theo tên), Lịch sử (ghi nhận thành tích theo ngày). Nhập thời gian hoặc pace; cự ly chưa nhập thì ước tính theo Riegel, hệ số sức bền tự tính khi nhập từ 2 cự ly. Hồ sơ, bộ lọc, lịch sử lưu ở localStorage và, nếu đăng nhập Google, `thongtingiai/<uid>`: cần thêm khối `match /thongtingiai/{uid}` trong `firestore.rules` vào Rules trên console.
  - `scripts/quet_ket_qua.py`: ghi `thong-tin-giai/du-lieu.json`, chỉ gồm cự ly, giới tính, nhóm tuổi, thời gian (không tên, bib). Nguồn accessrace (API công khai) và 5BIB (`NGUON_5BIB=1`, 5BIB đã đồng ý; robots.txt của họ chặn `/api` với người chưa được phép, giữ nghỉ 2 giây). Người về đích 5BIB: hạng tổng là số dương và có thời gian (giải cũ để trống TimingPoint). Cự ly ghi "Nội bộ" bị bỏ. Giải đã có thì bỏ qua, giải trong 7 ngày gần đây lấy lại. Phân loại road / trail / nội bộ / khác (tiếp sức, aquathlon) theo tên giải; vùng dùng chung hàm với `quet_giai.py`. Nhập từ dữ liệu đã tải trên máy: `python scripts/quet_ket_qua.py --nhap <thư mục có data/>`.
  - `.github/workflows/quet-ket-qua.yml`: chạy 04:17 mỗi ngày, commit nếu có giải mới (giải 7 ngày gần đây của cả 2 nguồn được lấy lại vì kết quả hay được sửa). Trang luôn tải `du-lieu.json` mới (no-cache), để mở qua đêm thì quay lại tab sau 30 phút tự tải lại; giải mới so với lần trước mở trang (nhớ trên máy) hiện ở dòng "Có N giải mới".
- `bai-tap-data.js`: thư viện bài tập dùng chung (hình động, nội dung, buổi mẫu) cho `bai-tap-bo-tro.html` và `tap/`.
- `ke-hoach-nha-minh.html`: kế hoạch chung của hai vợ chồng (tập luyện, lịch chung, việc nhà, bữa ăn, thói quen). Đăng nhập bằng Google, dữ liệu lưu trên Firebase Firestore nên hai người thấy cùng một dữ liệu.

Trang công khai: ai có link cũng mở được phần chữ cố định trong HTML (kể cả số nhịp tim trong lịch tập). Dữ liệu trong trang Kế hoạch thì chỉ 2 email được cho phép mới đọc, ghi được.

## 1. Xuất bản bằng GitHub Pages (làm một lần)

1. Tạo repo trống tên `chay` (Public) trên tài khoản `quachhieu2313`, không tick thêm README.
2. Đẩy mã lên nhánh `main`:
   ```
   git push -u origin main
   ```
3. Repo → **Settings → Pages** → Source: *Deploy from a branch* → Branch `main`, thư mục `/ (root)` → Save. Vài phút sau trang chạy tại `https://quachhieu2313.github.io/chay/`.

## 2. Tạo Firebase cho trang Kế hoạch (làm một lần, miễn phí)

1. Vào https://console.firebase.google.com → **Create a project** (tên tuỳ ý, ví dụ `ke-hoach-nha-minh`). Không cần bật Google Analytics.
2. **Build → Authentication → Get started → Sign-in method → Google → Enable** → chọn email hỗ trợ → Save.
3. **Authentication → Settings → Authorized domains → Add domain**: `quachhieu2313.github.io`.
4. **Build → Firestore Database → Create database** → chọn vùng `asia-southeast1` (Singapore) → *Start in production mode*.
5. **Firestore → Rules**: dán nội dung file `firestore.rules`, thay 2 email mẫu bằng email Google của Hiếu và của vợ → **Publish**. Chỉ sửa email trên console, không commit email thật lên GitHub.
6. **Project settings (bánh răng) → General → Your apps → biểu tượng `</>` (Web)** → đặt tên app → Register. Chép các giá trị trong `firebaseConfig` vào `firebase-config.js` (thay các chữ `DIEN_...`), rồi:
   ```
   git add firebase-config.js
   git commit -m "Điền cấu hình Firebase"
   git push
   ```
   Các giá trị này được phép công khai; dữ liệu được bảo vệ bằng rules ở bước 5.

## 3. Lần đầu dùng trang Kế hoạch

1. Hiếu mở `https://quachhieu2313.github.io/chay/ke-hoach-nha-minh.html` → **Đăng nhập bằng Google** → bấm **Tôi là Hiếu**.
2. Cuối trang bấm **Nhập từ file** → chọn `du_lieu_ban_dau.json` (nằm ở `Desktop\chay`, không có trong repo). File này là dữ liệu đang có trên bản claude.ai: lịch tập 2 người 23/11–6/12, 6 việc nhà, thực đơn tuần, nhịp tim/HRV ngày 23/11.
3. Gửi link cho vợ: cô ấy đăng nhập Google (email phải nằm trong rules) → bấm **Tôi là vợ của Hiếu**.

Email chưa có trong rules sẽ thấy thông báo "Tài khoản này chưa được cấp quyền" và không đọc được gì.

## Sao lưu

Cuối trang Kế hoạch có **Xuất ra file** (tải toàn bộ dữ liệu về máy dạng JSON) và **Nhập từ file** (ghi đè các mục cùng mã, không xoá mục khác). File `*.json` bị `.gitignore` chặn để không lỡ đẩy dữ liệu cá nhân lên GitHub.

## Giới hạn

- Gói miễn phí Firestore (Spark): 50.000 lượt đọc, 20.000 lượt ghi mỗi ngày, dư cho 2 người.
- Mỗi lần mở trang đọc toàn bộ dữ liệu; sau vài năm nếu nhiều dữ liệu thì nên xoá bớt tuần cũ.
- Trình duyệt chặn cửa sổ bật lên thì trang tự chuyển sang đăng nhập kiểu chuyển trang.
