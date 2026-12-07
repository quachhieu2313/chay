/* Hẹn giờ quét cho trang Chạy (repo quachhieu2313/chay).
   GitHub hay bỏ hoặc trễ hàng chục tiếng các lượt chạy theo lịch (cron) của repo ít hoạt động,
   nên để Google gọi thay: mỗi giờ quét Lịch giải, 5:30 sáng quét Lịch bào quà, 4 giờ sáng quét Kết quả giải.

   Cài một lần:
   1. GitHub → Settings → Developer settings → Fine-grained tokens → Generate new token
      Repository access: Only select repositories → chay; Permissions → Actions: Read and write.
   2. script.google.com → Dự án mới → dán file này.
      Project Settings (bánh răng) → Script properties → thêm GH_TOKEN = token vừa tạo.
   3. Chọn hàm caiHenGio → Run → cho phép quyền. Xong.
   Lượt nào lỗi (token hết hạn...) Google sẽ gửi mail báo. */

const REPO = 'quachhieu2313/chay';

function chayWorkflow_(file) {
  const tok = PropertiesService.getScriptProperties().getProperty('GH_TOKEN');
  if (!tok) throw new Error('Chưa có GH_TOKEN trong Script properties');
  const r = UrlFetchApp.fetch(`https://api.github.com/repos/${REPO}/actions/workflows/${file}/dispatches`, {
    method: 'post',
    contentType: 'application/json',
    headers: { Authorization: 'Bearer ' + tok, Accept: 'application/vnd.github+json' },
    payload: JSON.stringify({ ref: 'main' }),
    muteHttpExceptions: true,
  });
  if (r.getResponseCode() !== 204) throw new Error(file + ': ' + r.getResponseCode() + ' ' + r.getContentText().slice(0, 300));
}

function quetGiai() { chayWorkflow_('quet-giai.yml'); }
function quetQua() { chayWorkflow_('quet-qua.yml'); }
function quetKetQua() { chayWorkflow_('quet-ket-qua.yml'); }

/* Chạy hàm này một lần: xoá hẹn giờ cũ, đặt lại, rồi quét luôn cả hai. */
function caiHenGio() {
  for (const t of ScriptApp.getProjectTriggers()) ScriptApp.deleteTrigger(t);
  ScriptApp.newTrigger('quetGiai').timeBased().everyHours(1).create();
  ScriptApp.newTrigger('quetQua').timeBased().atHour(5).nearMinute(30).everyDays(1).inTimezone('Asia/Ho_Chi_Minh').create();
  ScriptApp.newTrigger('quetKetQua').timeBased().atHour(4).nearMinute(15).everyDays(1).inTimezone('Asia/Ho_Chi_Minh').create();
  quetGiai();
  quetQua();
  quetKetQua();
}
