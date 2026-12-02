/* =====================================================================
   Strava → Lịch chạy cá nhân (tap/)  —  Google Apps Script
   ---------------------------------------------------------------------
   Mỗi 30 phút: lấy các buổi chạy mới trên Strava (Garmin tự đồng bộ sang),
   bỏ vào "hộp thư" stravaMoi trong dữ liệu của app trên Firestore
   (runners/<uid>). Lần tới mở app, app tự ghi các buổi đó vào Nhật ký,
   đánh dấu buổi đã chạy và điều chỉnh lịch, y như khi nhập file Garmin.

   Cách cài: xem apps-script/HUONG_DAN.md.
   Script chạy bằng tài khoản Google của bạn (chủ dự án Firebase), nên
   ghi được vào Firestore mà không cần mật khẩu hay khoá riêng.
   KHÔNG chia sẻ script này: trong đó có mã bí mật ứng dụng Strava.
   ===================================================================== */

/* ---- Điền 2 dòng này từ https://www.strava.com/settings/api ---- */
const STRAVA_CLIENT_ID = '';
const STRAVA_CLIENT_SECRET = '';

/* ---- Bước 2: dán mã "code=..." lấy được sau khi cho phép ---- */
const MA_STRAVA = '';

/* ---- Firebase (đã điền sẵn, giống firebase-config.js) ---- */
const FIREBASE_PROJECT = 'ke-hoach-chay';
/* Mã tài khoản trong app: Hồ sơ → Dữ liệu và quyền riêng tư → "Mã tài khoản".
   Để trống nếu trên Firebase chỉ có 1 người dùng app, script tự tìm. */
const FIREBASE_UID = '';

/* ---- Tuỳ chọn ---- */
const SO_NGAY_LAN_DAU = 30;      // lần chạy đầu lấy lại bao nhiêu ngày
const SO_NGAY_MOI_LAN = 3;       // mỗi lần quét lại bao nhiêu ngày gần nhất (bắt buổi đồng bộ trễ)

/* =====================================================================
   BƯỚC 1. Chạy hàm này, mở đường link trong nhật ký thực thi, bấm Authorize.
   Trình duyệt chuyển tới http://localhost/... và báo không mở được trang:
   bình thường. Chép đoạn sau "code=" (tới trước "&scope") vào MA_STRAVA.
   ===================================================================== */
function buoc1_LayLinkStrava() {
  if (!STRAVA_CLIENT_ID) throw new Error('Chưa điền STRAVA_CLIENT_ID ở đầu file.');
  const url = 'https://www.strava.com/oauth/authorize?client_id=' + encodeURIComponent(STRAVA_CLIENT_ID)
    + '&response_type=code&redirect_uri=' + encodeURIComponent('http://localhost/exchange_token')
    + '&approval_prompt=force&scope=' + encodeURIComponent('read,activity:read_all');
  Logger.log('Mở link này, đăng nhập Strava và bấm Authorize:\n' + url);
}

/* BƯỚC 2. Đổi mã lấy khoá dùng lâu dài (lưu trong Script Properties). */
function buoc2_NhapMaStrava() {
  if (!MA_STRAVA) throw new Error('Chưa dán mã vào MA_STRAVA ở đầu file.');
  const r = stravaToken_({ grant_type: 'authorization_code', code: MA_STRAVA.trim() });
  Logger.log('Đã kết nối Strava cho vận động viên: ' + ((r.athlete && (r.athlete.firstname + ' ' + r.athlete.lastname)) || '?')
    + '. Giờ chạy buoc3_BatTuDong.');
}

/* BƯỚC 3. Kiểm tra Firebase, đồng bộ lần đầu, bật hẹn giờ mỗi 30 phút. */
function buoc3_BatTuDong() {
  const uid = timUid_();
  Logger.log('Tài khoản app: ' + uid);
  dongBo();
  ScriptApp.getProjectTriggers().filter(t => t.getHandlerFunction() === 'dongBo').forEach(t => ScriptApp.deleteTrigger(t));
  ScriptApp.newTrigger('dongBo').timeBased().everyMinutes(30).create();
  Logger.log('Đã bật tự động: cứ 30 phút lấy buổi chạy mới từ Strava.');
}

/* Tắt tự động (nếu cần). */
function tatTuDong() {
  ScriptApp.getProjectTriggers().filter(t => t.getHandlerFunction() === 'dongBo').forEach(t => ScriptApp.deleteTrigger(t));
  Logger.log('Đã tắt.');
}

/* Lấy lại từ đầu N ngày (ví dụ khi app bị xoá dữ liệu). */
function layLai30Ngay() {
  PropertiesService.getScriptProperties().deleteProperty('DA_GUI');
  dongBo(SO_NGAY_LAN_DAU);
}

/* =====================================================================
   Đồng bộ — hẹn giờ gọi hàm này.
   ===================================================================== */
function dongBo(soNgay) {
  const lock = LockService.getScriptLock();
  if (!lock.tryLock(10000)) return;
  try {
    const P = PropertiesService.getScriptProperties();
    const daGui = JSON.parse(P.getProperty('DA_GUI') || '{}');   // {stravaId: 'YYYY-MM-DD'}
    const lanDau = !Object.keys(daGui).length;
    const n = typeof soNgay === 'number' ? soNgay : (lanDau ? SO_NGAY_LAN_DAU : SO_NGAY_MOI_LAN);
    const sau = Math.floor(Date.now() / 1000) - n * 86400 - 86400;

    const ds = stravaGet_('/athlete/activities?per_page=100&after=' + sau)
      .filter(a => /Run$/.test(a.sport_type || a.type || ''));          // Run, TrailRun, VirtualRun
    const moi = ds.filter(a => !daGui[a.id]);
    if (!moi.length) { Logger.log('Không có buổi mới.'); return; }

    /* Ngày nào có buổi mới thì gửi lại TẤT CẢ buổi của ngày đó, vì app cộng các buổi cùng ngày */
    const ngayMoi = new Set(moi.map(a => ngay_(a)));
    const gui = {};
    for (const a of ds) {
      const d = ngay_(a);
      if (!ngayMoi.has(d)) continue;
      (gui[d] = gui[d] || []).push(chuyen_(a));
    }

    ghiFirestore_(S => {
      S.stravaMoi = S.stravaMoi || {};
      for (const [d, xs] of Object.entries(gui)) S.stravaMoi[d] = xs;
      return S;
    });

    const gioiHan = Date.now() - 120 * 86400000;
    for (const a of ds) daGui[a.id] = ngay_(a);
    for (const [id, d] of Object.entries(daGui)) if (new Date(d).getTime() < gioiHan) delete daGui[id];
    P.setProperty('DA_GUI', JSON.stringify(daGui));
    Logger.log('Đã gửi ' + moi.length + ' buổi mới (' + [...ngayMoi].sort().join(', ') + ') vào app.');
  } finally {
    lock.releaseLock();
  }
}

/* ---- Strava activity → dạng app hiểu (giống dòng đọc từ CSV/FIT) ---- */
function ngay_(a) { return String(a.start_date_local).slice(0, 10); }

function chuyen_(a) {
  const km = a.distance / 1000, leo = a.total_elevation_gain;
  let cad = a.average_cadence || null;
  if (cad && cad < 120) cad *= 2;                                    // Strava ghi bước của 1 chân
  const x = {
    id: a.id, date: ngay_(a), km: Math.round(km * 100) / 100, giay: a.moving_time,
    hr: a.has_heartrate ? Math.round(a.average_heartrate) : null,
    hrmax: a.has_heartrate ? Math.round(a.max_heartrate) : null,
    cad: cad ? Math.round(cad) : null, leo: leo != null ? Math.round(leo) : null,
    trail: a.sport_type === 'TrailRun' || (km > 0 && leo / km >= 15),
    may: !!a.trainer, ten: a.name || 'Strava'
  };
  /* Từng km + tim trôi: chỉ buổi từ 20 phút, có nhịp tim, trong 60 ngày */
  if (a.has_heartrate && a.moving_time >= 1200 && Date.now() - new Date(a.start_date).getTime() < 60 * 86400000) {
    try {
      const ct = stravaGet_('/activities/' + a.id + '?include_all_efforts=false');
      const sp = (ct.splits_metric || []).filter(s => s.distance >= 950 && s.moving_time > 0);
      if (sp.length) {
        x.km1 = sp.map(s => [Math.round(s.moving_time * 1000 / s.distance), s.average_heartrate ? Math.round(s.average_heartrate) : null]);
        x.troi = timTroi_(sp);
      }
    } catch (e) { Logger.log('Không lấy được chi tiết ' + a.id + ': ' + e); }
  }
  return x;
}

/* Tim trôi (%): (tim/tốc độ) nửa sau so với nửa đầu, theo thời gian chạy — cùng cách app tính từ file FIT */
function timTroi_(sp) {
  const run = sp.filter(s => s.average_heartrate);
  const T = run.reduce((a, s) => a + s.moving_time, 0);
  if (T < 1200 || run.length < 4) return null;
  const h = [[0, 0, 0], [0, 0, 0]];
  let acc = 0;
  for (const s of run) { const k = acc + s.moving_time / 2 < T / 2 ? 0 : 1; h[k][0] += s.average_heartrate * s.moving_time; h[k][1] += s.distance; h[k][2] += s.moving_time; acc += s.moving_time; }
  if (!h[0][2] || !h[1][2]) return null;
  const e = k => (h[k][0] / h[k][2]) / (h[k][1] / h[k][2]);
  return Math.round((e(1) / e(0) - 1) * 1000) / 10;
}

/* =====================================================================
   Strava API
   ===================================================================== */
function stravaToken_(body) {
  if (!STRAVA_CLIENT_ID || !STRAVA_CLIENT_SECRET) throw new Error('Chưa điền STRAVA_CLIENT_ID / STRAVA_CLIENT_SECRET.');
  const res = UrlFetchApp.fetch('https://www.strava.com/oauth/token', {
    method: 'post', muteHttpExceptions: true,
    payload: Object.assign({ client_id: STRAVA_CLIENT_ID, client_secret: STRAVA_CLIENT_SECRET }, body)
  });
  const r = JSON.parse(res.getContentText() || '{}');
  if (res.getResponseCode() !== 200 || !r.access_token) throw new Error('Strava từ chối: ' + res.getContentText());
  const P = PropertiesService.getScriptProperties();
  P.setProperty('STRAVA_TOKEN', JSON.stringify({ access: r.access_token, refresh: r.refresh_token, het: r.expires_at }));
  return r;
}

function stravaAccess_() {
  const t = JSON.parse(PropertiesService.getScriptProperties().getProperty('STRAVA_TOKEN') || 'null');
  if (!t) throw new Error('Chưa kết nối Strava: chạy buoc1 rồi buoc2.');
  if (t.het - 300 > Date.now() / 1000) return t.access;
  return stravaToken_({ grant_type: 'refresh_token', refresh_token: t.refresh }).access_token;
}

function stravaGet_(path) {
  const res = UrlFetchApp.fetch('https://www.strava.com/api/v3' + path, {
    headers: { Authorization: 'Bearer ' + stravaAccess_() }, muteHttpExceptions: true
  });
  if (res.getResponseCode() === 429) throw new Error('Strava báo gọi quá nhiều, lần sau sẽ thử lại.');
  if (res.getResponseCode() !== 200) throw new Error('Strava ' + res.getResponseCode() + ': ' + res.getContentText().slice(0, 300));
  return JSON.parse(res.getContentText());
}

/* =====================================================================
   Firestore (REST, bằng quyền chủ dự án của tài khoản Google đang chạy)
   Tài liệu runners/<uid>: { s: chuỗi JSON dữ liệu app, v: số phiên bản, t: thời gian }
   ===================================================================== */
const FS_ = 'https://firestore.googleapis.com/v1/projects/' + FIREBASE_PROJECT + '/databases/(default)/documents/';

function fsFetch_(url, opt) {
  opt = opt || {};
  opt.muteHttpExceptions = true;
  opt.headers = Object.assign({ Authorization: 'Bearer ' + ScriptApp.getOAuthToken(), 'X-Goog-User-Project': FIREBASE_PROJECT }, opt.headers || {});
  const res = UrlFetchApp.fetch(url, opt);
  return { code: res.getResponseCode(), body: JSON.parse(res.getContentText() || '{}') };
}

function timUid_() {
  if (FIREBASE_UID) return FIREBASE_UID.trim();
  const P = PropertiesService.getScriptProperties();
  const luu = P.getProperty('UID');
  if (luu) return luu;
  const r = fsFetch_(FS_ + 'runners?pageSize=20&mask.fieldPaths=t');
  if (r.code !== 200) throw new Error('Không đọc được Firestore (' + r.code + '): ' + JSON.stringify(r.body).slice(0, 400));
  const ids = (r.body.documents || []).map(d => d.name.split('/').pop());
  if (ids.length === 1) { P.setProperty('UID', ids[0]); return ids[0]; }
  if (!ids.length) throw new Error('Chưa có dữ liệu app trên Firebase. Mở app Lịch chạy, bấm "Đăng nhập Google" rồi chạy lại.');
  throw new Error('Có ' + ids.length + ' người dùng app. Điền FIREBASE_UID: lấy ở app → Hồ sơ → Dữ liệu và quyền riêng tư → "Mã tài khoản".');
}

/* Đọc → sửa → ghi, chỉ ghi nếu tài liệu chưa bị app sửa giữa chừng (thử lại tối đa 4 lần) */
function ghiFirestore_(sua) {
  const url = FS_ + 'runners/' + timUid_();
  for (let lan = 0; lan < 4; lan++) {
    const r = fsFetch_(url);
    if (r.code !== 200) throw new Error('Không đọc được dữ liệu app (' + r.code + '): ' + JSON.stringify(r.body).slice(0, 400));
    const f = r.body.fields || {};
    const S = sua(JSON.parse((f.s && f.s.stringValue) || '{}'));
    const s = JSON.stringify(S);
    if (s.length > 490000) throw new Error('Dữ liệu app gần giới hạn 500 KB, không ghi thêm.');
    const v = Number((f.v && f.v.integerValue) || 0) + 1;
    const w = fsFetch_(url + '?currentDocument.updateTime=' + encodeURIComponent(r.body.updateTime), {
      method: 'patch', contentType: 'application/json',
      payload: JSON.stringify({ fields: { s: { stringValue: s }, v: { integerValue: String(v) }, t: { integerValue: String(Date.now()) } } })
    });
    if (w.code === 200) return;
    if (w.code !== 400 && w.code !== 409 && w.code !== 412) throw new Error('Không ghi được (' + w.code + '): ' + JSON.stringify(w.body).slice(0, 400));
    Utilities.sleep(1500);
  }
  throw new Error('App đang sửa dữ liệu liên tục, lần sau sẽ thử lại.');
}
