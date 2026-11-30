"""Quét lịch giải chạy từ các trang bán vé ở Việt Nam, ghi ra giai/du-lieu.json cho trang giai/.

Chạy:  python scripts/quet_giai.py            (từ thư mục gốc repo)
       python scripts/quet_giai.py --thu      (in kết quả, không ghi file)
Chỉ dùng thư viện chuẩn của Python (3.8+), không cần pip install.
GitHub Actions (.github/workflows/quet-giai.yml) chạy mỗi sáng và commit file nếu có thay đổi.

Nguồn (thêm nguồn mới: viết 1 hàm trả về list giải theo dạng ở _giai(), thêm vào NGUON):
- Pace8:      https://pace8.vn/su-kien  (danh sách có phân trang, đọc thẳng thẻ sự kiện)
- EnjoySport: https://enjoysport.vn/llms.txt liệt kê giải sắp diễn ra; từng trang giải có JSON-LD schema.org SportsEvent
Một nguồn lỗi thì vẫn giữ giải cũ của nguồn đó trong file (tối đa 14 ngày) và ghi lỗi vào "nguon".
"""
import html
import json
import os
import re
import sys
import time
import unicodedata
import urllib.request
from datetime import date, datetime, timedelta, timezone

GOC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FILE_RA = os.path.join(GOC, 'giai', 'du-lieu.json')
UA = 'Mozilla/5.0 (compatible; lich-giai-chay/1.0; +https://github.com/quachhieu2313/chay)'
VN = timezone(timedelta(hours=7))
HOM_NAY = datetime.now(VN).date()
NGHI_GIAY = 1.0  # nghỉ giữa 2 lần tải trang của cùng 1 trang web
# Bộ nhớ đệm giữa các lần quét (quét mỗi giờ): trang giải không đổi thì khỏi mở lại.
# irace: url -> {'m': lastmod trong sitemap, 'g': giải đọc được hoặc None}; tikpik: url -> [cự ly]
BO_NHO = {'irace': {}, 'tikpik': {}}


def tai(url, lan=3):
    loi = None
    for i in range(lan):
        try:
            req = urllib.request.Request(url, headers={'User-Agent': UA, 'Accept-Language': 'vi,en;q=0.8'})
            with urllib.request.urlopen(req, timeout=30) as r:
                return r.read().decode('utf-8', 'replace')
        except Exception as e:  # mạng chập chờn: thử lại
            loi = e
            time.sleep(2 * (i + 1))
    raise RuntimeError(f'{url}: {loi}')


def bo_dau(s):
    s = unicodedata.normalize('NFD', s or '').replace('đ', 'd').replace('Đ', 'D')
    return ''.join(c for c in s if unicodedata.category(c) != 'Mn').lower()


def sach(s):
    return re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', s or ''))).strip()


# ---------- Vùng miền theo địa điểm ----------
# Tên riêng nằm trước tên tỉnh (vd Măng Đen thuộc Quảng Ngãi mới nhưng là Tây Nguyên). Có cả tên tỉnh cũ (trước 7/2025).
VUNG = [
    ('tay-nguyen', 'mang den|kon tum|da lat|dalat|lam dong|bao loc|di linh|lang biang|dak lak|buon ma thuot|dak nong|gia nghia|gia lai|pleiku|ta dung'),
    ('bac', 'ha noi|hanoi|sa pa|sapa|lao cai|ha giang|dong van|meo vac|yen bai|mu cang chai|ta xua|moc chau|son la|dien bien|lai chau|'
            'hoa binh|mai chau|phu tho|vinh phuc|tam dao|tuyen quang|cao bang|lang son|bac kan|ba be|thai nguyen|bac giang|bac ninh|'
            'quang ninh|ha long|halong|co to|van don|hai phong|cat ba|hai duong|hung yen|thai binh|nam dinh|ha nam|ninh binh|trang an|'
            'tam coc|cuc phuong|ho tay|ho guom|soc son|ba vi|bac son|mau son'),
    ('trung', 'thanh hoa|sam son|pu luong|nghe an|vinh|cua lo|ha tinh|quang binh|dong hoi|phong nha|quang tri|hue|thua thien|da nang|danang|son tra|ba na|hoi an|quang nam|tam ky|quang ngai|'
              'ly son|binh dinh|quy nhon|phu yen|tuy hoa|khanh hoa|nha trang|cam ranh|ninh thuan|phan rang|vinh hy|binh thuan|phan thiet|'
              'mui ne|lagi|la gi'),
    ('nam', 'global city|thao dien|phu my hung|dat thep|tan an hoi|ho chi minh|tp\\.? ?hcm|hcmc|sai gon|saigon|thu duc|can gio|cu chi|binh duong|thu dau mot|dong nai|bien hoa|ba ria|vung tau|'
            'long hai|ho tram|con dao|tay ninh|nui ba den|binh phuoc|bu gia map|long an|tien giang|my tho|ben tre|vinh long|tra vinh|'
            'dong thap|sa dec|can tho|hau giang|soc trang|bac lieu|ca mau|an giang|chau doc|kien giang|rach gia|phu quoc|ha tien'),
]
VUNG_RE = [(v, re.compile(r'\b(' + p + r')\b')) for v, p in VUNG]


NUOC_NGOAI = re.compile(r'\b(myanmar|thailand|thai lan|laos|lao pdr|cambodia|campuchia|singapore|malaysia|indonesia|bali|'
                        r'philippines|japan|nhat ban|korea|han quoc|china|trung quoc|taiwan|dai loan|hong kong|nepal|'
                        r'france|chamonix|usa|australia)\b')


def vung_cua(noi):
    s = bo_dau(noi)
    if NUOC_NGOAI.search(s):
        return 'nuoc-ngoai'
    for v, r in VUNG_RE:
        if r.search(s):
            return v
    return ''


# ---------- Cự ly ----------
def cu_ly(chuoi_list):
    """['10KM', '21KM', '3 KM LATE', 'Half Marathon'] -> [10, 21.1, 3] (km, bỏ trùng, tăng dần)."""
    ra = set()
    for c in chuoi_list:
        b = bo_dau(c)
        if re.search(r'\bfull ?marathon\b', b):
            ra.add(42.2)
        elif re.search(r'\bhalf ?marathon\b', b):
            ra.add(21.1)
        for m in re.finditer(r'(\d+(?:[.,]\d+)?)\s*k(?:m)?\b', b):
            k = float(m.group(1).replace(',', '.'))
            if 0.5 <= k <= 500:
                ra.add({21.0: 21.1, 42.0: 42.2, 21.097: 21.1, 42.195: 42.2}.get(k, k))
    return sorted(ra)


def loai_cua(*chu):
    b = bo_dau(' '.join(c for c in chu if c))
    if re.search(r'triathlon|ironman|ironkids|duathlon|aquathlon|festrival|sunrise sprint|\b70\.3\b', b):
        return 'tri'
    if re.search(r'aqua warriors|obstacle|vuot chuong ngai|spartan', b):
        return 'khac'
    if re.search(r'trail|ultra|mountain|dia hinh|jungle|summit|\bsky', b):
        return 'trail'
    if re.search(r'mountain bike|\bmtb\b|xe dap|cycling|\bboi\b|swim', b) and not re.search(r'\brun|chay', b):
        return 'khac'
    return 'road'


def _vung(noi, ten):
    # Măng Đen nay thuộc Quảng Ngãi: trang ghi 'Quảng Ngãi' nhưng tên giải có 'Măng Đen' thì vẫn là Tây Nguyên
    v, vt = vung_cua(noi), vung_cua(ten)
    return vt if vt == 'tay-nguyen' else (v or vt)


def _giai(nguon, url, ten, ngay, den=None, noi='', loai='', km=None, gia=None, anh='', nuoc='VN'):
    return {'ten': ten.strip(), 'ngay': ngay.isoformat(), 'den': (den or ngay).isoformat(), 'noi': noi.strip(),
            'vung': _vung(noi, ten) if nuoc == 'VN' else 'nuoc-ngoai', 'loai': loai or loai_cua(ten),
            'km': km or [], 'gia': gia, 'anh': anh, 'link': [{'nguon': nguon, 'url': url}]}


# ---------- Pace8 ----------
def _ngay_pace8(s):
    """'Chủ nhật, 06 tháng 12, 2026' | '15 - 17 tháng 01, 2027' | '31 - 02 tháng 01, 2027' | '30 tháng 12, 2026 - 02 tháng 01, 2027'."""
    b = bo_dau(s)
    m = re.search(r'(\d{1,2})\s*thang\s*(\d{1,2}),?\s*(\d{4})\s*-\s*(\d{1,2})\s*thang\s*(\d{1,2}),?\s*(\d{4})', b)
    if m:
        d1, m1, y1, d2, m2, y2 = map(int, m.groups())
        return date(y1, m1, d1), date(y2, m2, d2)
    m = re.search(r'(\d{1,2})\s*thang\s*(\d{1,2})\s*-\s*(\d{1,2})\s*thang\s*(\d{1,2}),?\s*(\d{4})', b)
    if m:  # "31 tháng 10 - 01 tháng 11, 2026" (năm chỉ ghi ở cuối)
        d1, m1, d2, m2, y = map(int, m.groups())
        return date(y - (1 if m1 > m2 else 0), m1, d1), date(y, m2, d2)
    m = re.search(r'(\d{1,2})\s*-\s*(\d{1,2})\s*thang\s*(\d{1,2}),?\s*(\d{4})', b)
    if m:
        d1, d2, mo, y = map(int, m.groups())
        den = date(y, mo, d2)
        if d1 > d2:  # qua tháng: "31 - 02 tháng 01, 2027" = 31/12/2026 - 02/01/2027
            truoc = den.replace(day=1) - timedelta(days=1)
            return truoc.replace(day=d1), den
        return date(y, mo, d1), den
    m = re.search(r'(\d{1,2})\s*thang\s*(\d{1,2}),?\s*(\d{4})', b)
    if m:
        d, mo, y = map(int, m.groups())
        return date(y, mo, d), date(y, mo, d)
    return None, None


def quet_pace8():
    ra, trang, da_xem = [], 1, set()
    while trang <= 20:
        s = tai('https://pace8.vn/su-kien' + (f'?&page={trang}' if trang > 1 else ''))
        the = re.split(r'<div class="card event-card', s)[1:]
        if not the:
            break
        for t in the:
            m = re.search(r'post-title[^>]*>\s*<a[^>]*href="(https://pace8\.vn/su-kien/[^"]+)"[^>]*>(.*?)</a>', t, re.S)
            if not m or m.group(1) in da_xem:
                continue
            url, ten = m.group(1), sach(m.group(2))
            da_xem.add(url)
            md = re.search(r'post-date.*?<span>(.*?)</span>', t, re.S)
            tu, den = _ngay_pace8(sach(md.group(1)) if md else '')
            if not tu:
                print(f'  [pace8] bỏ qua {ten}: không đọc được ngày', file=sys.stderr)
                continue
            mn = re.search(r'post-comments[^>]*>(.*?)</li>', t, re.S)
            noi = sach(mn.group(1)) if mn else ''
            nhan = [sach(x) for x in re.findall(r'class="badge[^"]*style-05"[^>]*>(.*?)</span>', t, re.S)]
            culy = [sach(x) for x in re.findall(r'class="badge[^"]*style-01"[^>]*>(.*?)</span>', t, re.S)]
            ma = re.search(r'<img src="([^"]+)"', t)
            loai = loai_cua(' '.join(nhan)) if nhan else loai_cua(ten)
            ra.append(_giai('Pace8', url, ten, tu, den, noi, loai, cu_ly(culy), None, ma.group(1) if ma else ''))
        if f'page={trang + 1}' not in s:
            break
        trang += 1
        time.sleep(NGHI_GIAY)
    return ra


# ---------- EnjoySport ----------
def _ld_sportsevent(s):
    for m in re.finditer(r'<script[^>]*application/ld\+json[^>]*>(.*?)</script>', s, re.S):
        try:
            d = json.loads(m.group(1))
        except ValueError:
            continue
        for x in (d if isinstance(d, list) else [d]):
            if isinstance(x, dict) and x.get('@type') in ('SportsEvent', 'Event'):
                return x
    return None


def quet_enjoysport():
    s = tai('https://enjoysport.vn/llms.txt')
    phan = s.split('## Upcoming', 1)
    url_ds = re.findall(r'VI:\s*(https://enjoysport\.vn/vi/event/[\w\-]+)', phan[1] if len(phan) > 1 else s)
    ra = []
    for url in dict.fromkeys(url_ds):
        time.sleep(NGHI_GIAY)
        try:
            ev = _ld_sportsevent(tai(url))
        except RuntimeError as e:
            print(f'  [enjoysport] {e}', file=sys.stderr)
            continue
        if not ev or not ev.get('startDate'):
            continue
        tu = datetime.fromisoformat(ev['startDate'][:10]).date()
        den = datetime.fromisoformat(ev['endDate'][:10]).date() if ev.get('endDate') else tu
        if den < tu:
            den = tu
        loc = ev.get('location') or {}
        dc = loc.get('address') or {}
        noi = loc.get('name') or dc.get('streetAddress') or ''
        if dc.get('addressRegion') and bo_dau(dc['addressRegion']) not in bo_dau(noi):
            noi += ', ' + dc['addressRegion']
        nuoc = (dc.get('addressCountry') or 'VN').upper()
        if nuoc not in ('VN', 'VIETNAM', 'VIET NAM'):
            nuoc = 'KHAC'
        else:
            nuoc = 'VN'
        offers = ev.get('offers') or {}
        ten_ve = [o.get('name', '') for o in (offers.get('offers') or []) if isinstance(o, dict)]
        mo_ta = ev.get('description') or ''
        mc = re.search(r'Cự ly:\s*([^.\n]+)', mo_ta)
        km = cu_ly(([mc.group(1)] if mc else []) + ten_ve)
        gia = offers.get('lowPrice')
        anh = ev.get('image')
        anh = anh[0] if isinstance(anh, list) and anh else (anh if isinstance(anh, str) else '')
        loai = loai_cua(ev.get('sport', ''), ev.get('name', ''))
        ra.append(_giai('EnjoySport', url, sach(ev.get('name', '')), tu, den, noi, loai, km,
                        int(gia) if isinstance(gia, (int, float)) and gia > 0 else None, anh, nuoc))
    return ra


def _dmy(chuoi, nam_mac_dinh=None):
    """Mọi ngày dạng d/m/yyyy trong chuỗi -> [date]. Năm gõ sai (vd '206') thì lấy nam_mac_dinh."""
    ra = []
    for d, m, y in re.findall(r'\b(\d{1,2})/(\d{1,2})/(\d{2,4})\b', chuoi):
        y = int(y)
        if y < 2000:
            if not nam_mac_dinh:
                continue
            y = nam_mac_dinh
        try:
            ra.append(date(y, int(m), int(d)))
        except ValueError:
            pass
    return ra


ONLINE = 'Online, chạy ở đâu cũng được (ghi nhận qua app)'


def _online(g):
    g['loai'], g['vung'] = 'online', 'online'
    return g


# ---------- 5BIB ----------
def quet_5bib():
    s = tai('https://5bib.com/giai-chay')
    ra = []
    for m in re.finditer(r'<a[^>]*href="(/giai-chay/[^"/]+)"[^>]*>(.*?)</a>', s, re.S):
        url, t = 'https://5bib.com' + m.group(1), m.group(2)
        ten = sach((re.search(r'<h3[^>]*>(.*?)</h3>', t, re.S) or [None, ''])[1])
        tt = sach((re.search(r'<span[^>]*rounded-full[^>]*>(.*?)</span>', t, re.S) or [None, ''])[1])
        p = [sach(x) for x in re.findall(r'<p[^>]*>(.*?)</p>', t, re.S)]
        ngay = next((_dmy(x) for x in p if x.startswith('📅') and _dmy(x)), [])
        if not ten or not ngay or 'kết thúc' in tt.lower():
            continue
        noi = next((x.lstrip('📍 ').strip() for x in p if x.startswith('📍')), '')
        km = cu_ly([x for x in p if re.search(r'\d\s*km', x, re.I) and not x.startswith(('📅', '📍', 'Đăng ký'))])
        anh = re.search(r'background-image:url\(([^)]+)\)', t)
        ra.append(_giai('5BIB', url, ten, ngay[0], ngay[-1], noi, '', km, None, anh.group(1) if anh else ''))
    return ra


# ---------- iRace (giải online) ----------
# Bỏ giải "Doanh nghiệp" miễn phí (giải nội bộ cho nhân viên công ty) và giải đã đóng đăng ký.
# Giải "N ngày từ khi đăng ký" (thử thách cá nhân, không có ngày cố định) thì tính từ hôm nay.
def quet_irace():
    s = tai('https://app.irace.vn/')
    ra = []
    for t in re.split(r'<div class="card h-100 event-card', s)[1:]:
        mu = re.search(r'href="(https://app\.irace\.vn/[^"]+)"', t)
        ten = sach((re.search(r'<h5 class="event-title"[^>]*>(.*?)</h5>', t, re.S) or [None, ''])[1])
        nhan = sach(' '.join(re.findall(r'<span class="badge-custom[^"]*"[^>]*>(.*?)</span>', t, re.S)))
        thoi = sach((re.search(r'fa-calendar.*?<span>(.*?)</span>', t, re.S) or [None, ''])[1])
        if not mu or not ten or re.search(r'đóng đăng ký|kết thúc', nhan, re.I):
            continue
        if 'Doanh nghiệp' in nhan and 'Miễn phí' in nhan:
            continue
        ngay, noi = _dmy(thoi), ONLINE
        if not ngay:
            mn = re.search(r'(\d+)\s*ngày từ khi đăng ký', thoi)
            if not mn:
                continue
            ngay = [HOM_NAY, HOM_NAY + timedelta(days=int(mn.group(1)) - 1)]
            noi = f'Online, chạy trong {mn.group(1)} ngày kể từ lúc đăng ký (ghi nhận qua app)'
        mg = re.search(r'([\d.]+)\s*đ', nhan)
        gia = int(mg.group(1).replace('.', '')) if mg else None
        anh = re.search(r'data-src="([^"]+)"', t)
        g = _giai('iRace Online', mu.group(1), ten, ngay[0], ngay[-1], noi, 'online', cu_ly([ten]), gia, anh.group(1) if anh else '')
        ra.append(_online(g))
    return ra


def _cu_ly_trong(chu):
    """Cự ly ghi trong bài giới thiệu: chỉ đọc đoạn ngay sau chữ 'cự ly' để khỏi bắt nhầm số khác."""
    b = bo_dau(sach(re.sub(r'<!--.*?-->', ' ', chu, flags=re.S)))  # TikPik để sót lịch trình giải khác trong comment
    return cu_ly([b[m.end():m.end() + 160] for m in re.finditer(r'cu ly', b)])


# ---------- iRace.vn (giải chạy thật toàn quốc) ----------
# Danh sách ở /su-kien/ tải bằng JavaScript, nên đọc sitemap sự kiện công khai (dành cho máy tìm kiếm),
# chỉ mở các trang giải sửa trong ~10 tháng gần đây, lấy ngày từ JSON-LD Event của từng trang.
def _irace_1(url):
    """Đọc 1 trang giải iRace -> giải (dict) hoặc None (online, thử thách dài ngày, không có ngày)."""
    t = tai(url)
    ev = _ld_sportsevent(t) or {}

    def _iso(k):
        m = re.match(r'(\d{4})-(\d{1,2})-(\d{1,2})', str(ev.get(k, '')))
        return date(*map(int, m.groups())) if m else None
    tu, den = _iso('startDate'), _iso('endDate')
    chu = sach(t)
    if not tu:
        d = _dmy((re.search(r'Thời gian:\s*([^|]{0,40})', chu) or [None, ''])[1])
        tu = d[0] if d else None
    if not tu or 'Online' in str(ev.get('eventAttendanceMode', '')):
        return None
    if den and (den - tu).days > 7:  # 'thử thách' kéo dài hàng tháng (thực chất chạy online), không phải giải
        return None
    ten = sach(ev.get('name', '')) or sach((re.search(r'<title>(.*?)</title>', t, re.S) or [None, ''])[1]).split(' - ')[0]
    noi = sach((re.search(r'Địa điểm:\s*(.{0,80}?)(?:\s+Bảng giá|\s+Thông tin|\s+Giới thiệu|\s+Xem thêm|$)', chu) or [None, ''])[1])
    if not noi:
        loc = ev.get('location') or []
        loc = loc[0] if isinstance(loc, list) and loc else loc
        if isinstance(loc, dict):
            noi = sach((loc.get('address') or {}).get('streetAddress', '') if isinstance(loc.get('address'), dict) else '') or sach(loc.get('name', ''))
    km = cu_ly([(re.search(r'Cự ly:\s*([^:]{0,80}?)\s*Thời gian', chu) or [None, ''])[1]]) or _cu_ly_trong(t[:200000])
    loai_txt = (re.search(r'Thể loại:\s*(\S+\s*\S*)', chu) or [None, ''])[1]
    anh = ev.get('image') if isinstance(ev.get('image'), str) else ''
    return _giai('iRace', url, ten, tu, max(den or tu, tu), noi, loai_cua(loai_txt, ten), km, None, anh)


# ---------- iRace.vn (giải chạy thật toàn quốc) ----------
# Danh sách ở /su-kien/ tải bằng JavaScript, nên đọc sitemap sự kiện công khai (dành cho máy tìm kiếm),
# chỉ mở các trang giải sửa trong ~10 tháng gần đây (và chỉ khi ngày sửa khác lần quét trước), lấy ngày từ JSON-LD.
def quet_irace_vn(so_ngay=300):
    s = ''.join(tai(u) for u in re.findall(r'<loc>(https://irace\.vn/ajde_events-sitemap\d*\.xml)</loc>',
                                               tai('https://irace.vn/sitemap_index.xml')))
    moc = (HOM_NAY - timedelta(days=so_ngay)).isoformat()
    ds = dict((u, m) for u, m in re.findall(r'<loc>(https://irace\.vn/su-kien/[^<]+)</loc>.*?<lastmod>([^<]+)', s, re.S) if m >= moc)
    cu, moi = BO_NHO.get('irace', {}), {}
    ra, da_co, mo = [], set(), 0
    for url, m in ds.items():
        c = cu.get(url)
        if c and c.get('m') == m:
            g = c.get('g')
        else:
            time.sleep(NGHI_GIAY / 2)
            mo += 1
            try:
                g = _irace_1(url)
            except RuntimeError as e:
                print(f'  [irace.vn] {e}', file=sys.stderr)
                continue
        moi[url] = {'m': m, 'g': g}
        if not g or g['den'] < HOM_NAY.isoformat():
            continue
        tu = date.fromisoformat(g['ngay'])
        khoa = frozenset(_tu(g['ten']))
        if any(k == khoa and abs((n - tu).days) <= 7 for k, n in da_co):  # cùng 1 giải đăng 2 trang
            continue
        da_co.add((khoa, tu))
        ra.append(json.loads(json.dumps(g)))
    BO_NHO['irace'] = moi
    print(f'  [irace.vn] mở {mo}/{len(ds)} trang (còn lại dùng bộ nhớ đệm)', file=sys.stderr)
    return ra


# ---------- TikPik (1 trang liệt kê mọi sự kiện; mở trang từng giải sắp tới để lấy cự ly) ----------
def quet_tikpik():
    s = tai('https://tikpik.vn/events/')
    ra, da_xem, tp_moi = [], set(), {}
    for c in re.split(r'<div class="bg-white rounded-lg shadow-md', s)[1:]:
        mu = re.search(r'href="(/events/[^"]+)"', c)
        if not mu or mu.group(1) in da_xem:
            continue
        da_xem.add(mu.group(1))
        o = [sach(x.split('>', 1)[1]) for x in re.sub(r'<svg.*?</svg>', '', c, flags=re.S).split('<') if '>' in x]
        o = [x for x in o if x]
        ngay = next((d for x in o if re.fullmatch(r'\d{1,2}/\d{1,2}/\d{4}.*', x) for d in _dmy(x)), None)
        if not ngay or ngay < HOM_NAY or len(o) < 4 or o[0] not in ('Road Running', 'Trail Running'):
            continue  # 'Training Challenge' = thử thách online của câu lạc bộ, bỏ
        i = 2 if o[1] in ('Còn vé', 'Hết vé', 'Sắp mở bán', 'Đã kết thúc') or 'PIN' in o[1] else 1
        if 'kết thúc' in o[1] or 'PIN' in o[1]:
            continue
        ten, noi = o[i], o[i + 1]
        noi = ', '.join(dict.fromkeys(x.strip() for x in noi.split(',')))  # 'Hà Nội, Hà Nội' -> 'Hà Nội'
        gia = next((int(o[k + 1].replace('.', '')) for k in range(len(o) - 1)
                    if o[k] == 'Giá từ' and re.fullmatch(r'[\d.]+', o[k + 1])), None)
        url = 'https://tikpik.vn' + mu.group(1)
        km = BO_NHO.get('tikpik', {}).get(url)
        if km is None:
            km = []
            time.sleep(NGHI_GIAY / 2)
            try:
                km = _cu_ly_trong(tai(url))
                tp_moi[url] = km
            except RuntimeError as e:
                print(f'  [tikpik] {e}', file=sys.stderr)
        else:
            tp_moi[url] = km
        anh = re.search(r'<img src="([^"]+)"', c)
        nuoc = 'NN' if NUOC_NGOAI.search(bo_dau(noi)) or re.search(r'siem reap', bo_dau(noi)) else 'VN'
        ra.append(_giai('TikPik', url, ten, ngay, ngay, noi,
                        'trail' if o[0] == 'Trail Running' else loai_cua(ten), km, gia,
                        ('https://tikpik.vn' + anh.group(1)) if anh and anh.group(1).startswith('/') else (anh.group(1) if anh else ''), nuoc))
    BO_NHO['tikpik'] = tp_moi
    return ra


# ---------- VietRace365 (giải online; chỉ đọc trang các giải còn nút Đăng ký) ----------
def quet_vietrace365(toi_da=30):
    s = tai('https://vietrace365.vn/races/running-races')
    slug = []
    for it in re.split(r'<div class="race-item ', s)[1:]:
        m = re.search(r'href="/races/(?!collection/)([^"]+)"', it)
        chu = sach(it)
        if m and 'Đăng ký' in chu and 'kết thúc' not in chu and m.group(1) not in slug:
            slug.append(m.group(1))
    ra = []
    for sl in slug[:toi_da]:
        time.sleep(NGHI_GIAY)
        url = 'https://vietrace365.vn/races/' + sl
        try:
            h = tai(url)
        except RuntimeError as e:
            print(f'  [vietrace365] {e}', file=sys.stderr)
            continue
        ten = sach((re.search(r'<meta property="og:title" content="([^"]*)"', h) or [None, ''])[1]).split(' - VietRace365')[0]
        chu = sach(re.sub(r'<script.*?</script>|<style.*?</style>', ' ', h, flags=re.S))
        # "Thời gian tính thành tích: 00:00 ngày 1/12/2026 đến 23:59 ngày 31/12/2026"; không có thì lấy thời gian đăng ký
        ngay = []
        for moc in ('tính thành tích', 'Thời gian thi đấu', 'Thời gian diễn ra', 'Thời gian đăng ký', 'Thời gian'):
            i = chu.find(moc)
            if i >= 0:
                doan = chu[i:i + 220]
                nam = max((int(y) for y in re.findall(r'/(20\d\d)\b', doan)), default=None)
                ngay = _dmy(doan, nam)
                if len(ngay) >= 2:
                    break
        if not ten or len(ngay) < 2:
            print(f'  [vietrace365] bỏ qua {sl}: không đọc được ngày', file=sys.stderr)
            continue
        tu, den = ngay[0], ngay[1]
        if den < tu:
            tu, den = den, tu
        i = chu.find('Cự ly tham gia')
        culy = re.findall(r'(\S+(?: \S+){0,3}) - (\d+(?:[.,]\d+)?)\s*KM', chu[i + 14:i + 600], re.I) if i >= 0 else []
        chay = [k + 'km' for n, k in culy if not re.search(r'swim|bơi|ride|đạp|bike', n, re.I)]
        anh = re.search(r'<meta property="og:image" content="([^"]+)"', h)
        g = _giai('VietRace365', url, ten, tu, den, ONLINE, 'online', cu_ly(chay), None, anh.group(1) if anh else '')
        ra.append(_online(g))
    return ra


# ---------- Nguồn cần trình duyệt (trang tự tải danh sách bằng JavaScript): ActiUp, vRace ----------
# Mở trang công khai bằng Playwright như người xem bình thường. Máy chưa cài Playwright thì 2 nguồn này báo lỗi,
# các nguồn khác vẫn chạy. Cài: pip install playwright && python -m playwright install chromium
def _trinh_duyet(lam):
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        try:
            b = p.chromium.launch(headless=True)
        except Exception:  # máy Windows chưa tải chromium của Playwright: dùng Edge có sẵn
            b = p.chromium.launch(channel='msedge', headless=True)
        try:
            pg = b.new_page(viewport={'width': 1280, 'height': 1600}, locale='vi-VN')
            pg.set_default_timeout(60000)
            return lam(pg)
        finally:
            b.close()


NHAN_THE = {'nổi bật', 'đề xuất', 'mới', 'hot', 'sắp diễn ra', 'đang mở bán', 'chỉ từ', 'miễn phí'}
JS_ACTIUP = r"""()=>[...document.querySelectorAll('a[href^="/vi/event/"]')]
  .filter(a=>!/\/tickets/.test(a.getAttribute('href'))&&a.innerText.trim())
  .map(a=>[a.getAttribute('href').split('?')[0],a.innerText.split('\n').map(s=>s.trim()).filter(Boolean)])"""


def quet_actiup(toi_da_trang=10):
    def lam(pg):
        pg.goto('https://actiup.net/vi/events/sports', wait_until='networkidle')
        pg.wait_for_timeout(1500)
        ra, da = [], set()
        for trang in range(1, toi_da_trang + 1):
            con_sap_toi = False
            for href, dong in pg.evaluate(JS_ACTIUP):
                url = 'https://actiup.net' + href
                i = next((k for k, x in enumerate(dong) if _ngay_pace8(x)[0]), None)
                if url in da or i is None:
                    continue
                da.add(url)
                tu, den = _ngay_pace8(dong[i])
                if den >= HOM_NAY:
                    con_sap_toi = True
                ten = ' '.join(x for x in dong[:i] if x.lower() not in NHAN_THE)
                noi = dong[i + 1] if i + 1 < len(dong) and dong[i + 1].lower() not in NHAN_THE else ''
                mg = re.search(r'([\d.]+)\s*đ', ' '.join(dong[i + 1:]))
                gia = int(mg.group(1).replace('.', '')) if mg else None
                if ten and den >= HOM_NAY:
                    ra.append(_giai('ActiUp', url, ten, tu, den, noi, '', [], gia or None, ''))
            nut = pg.locator(f'button[aria-label="Go to page {trang + 1}"]')
            if not con_sap_toi or not nut.count():
                break  # trang mới đăng trước: gặp trang toàn giải đã qua thì thôi
            nut.first.evaluate('b=>b.click()')  # bấm bằng JS để không vướng popup khuyến mãi
            pg.wait_for_load_state('networkidle')
            pg.wait_for_timeout(1000 + int(NGHI_GIAY * 1000))
        return ra
    return _trinh_duyet(lam)


JS_VRACE = r"""()=>[...document.querySelectorAll('.item-race')].map(c=>{const a=c.querySelector('.name-race a');
  return [a&&a.getAttribute('href'),a&&a.innerText.trim(),(c.querySelector('.date')||{}).innerText||'',
          (c.querySelector('.label-tournament')||{}).innerText||'',(c.querySelector('.wrap-price')||{}).innerText||'',
          (c.querySelector('img')||{}).src||'']})"""


def quet_vrace():
    def lam(pg):
        pg.goto('https://vrace.com.vn/su-kien', wait_until='networkidle')
        pg.wait_for_timeout(1500)
        ra = []
        for href, ten, ngay_chu, mon, gia_chu, anh in pg.evaluate(JS_VRACE):
            ngay = _dmy(ngay_chu)
            if not href or not ten or len(ngay) < 2 or ngay[1] < HOM_NAY or 'chạy' not in mon.lower():
                continue
            mg = re.search(r'([\d.]+)\s*đ', gia_chu)
            g = _giai('vRace', 'https://vrace.com.vn' + href if href.startswith('/') else href, ten, ngay[0], ngay[1],
                      ONLINE, 'online', cu_ly([ten]), int(mg.group(1).replace('.', '')) if mg else None, anh)
            ra.append(_online(g))
        return ra
    return _trinh_duyet(lam)


NGUON = [('Pace8', 'https://pace8.vn/su-kien', quet_pace8),
         ('EnjoySport', 'https://enjoysport.vn/vi/events', quet_enjoysport),
         ('5BIB', 'https://5bib.com/giai-chay', quet_5bib),
         ('iRace', 'https://irace.vn/su-kien/', quet_irace_vn),
         ('TikPik', 'https://tikpik.vn/events/', quet_tikpik),
         ('iRace Online', 'https://app.irace.vn/', quet_irace),
         ('VietRace365', 'https://vietrace365.vn/races/running-races', quet_vietrace365),
         ('ActiUp', 'https://actiup.net/vi/events/sports', quet_actiup),
         ('vRace', 'https://vrace.com.vn/su-kien', quet_vrace)]


# ---------- Gộp giải trùng giữa các trang ----------
BO_TU = {'giai', 'chay', 'run', 'race', 'marathon', 'the', 'va', 'and', 'vietnam', 'viet', 'nam', 'tp', 'thanh', 'pho',
         'quoc', 'te', 'mua', 'thu', 'legacy', 'in', 'of'}
# Trang tiếng Anh, trang tiếng Việt: quy về cùng 1 cách viết trước khi so tên
# Chỉ trùng tên thành phố (vd 'Hồ Chí Minh') thì chưa đủ để coi là 1 giải
TU_YEU = {'ho', 'chi', 'minh', 'ha', 'noi', 'sai', 'gon', 'da', 'nang', 'long', 'bay', 'hcm', 'night', 'half', 'trail', 'ultra', 'kids'}
DONG_NGHIA = [(r'\binternational\b', 'quoc te'), (r'\bheritage\b', 'di san'), (r'\bcity\b', 'thanh pho'),
              (r'\bdanang\b', 'da nang'), (r'\bhalong\b', 'ha long'), (r'\bhanoi\b', 'ha noi'), (r'\bdalat\b', 'da lat'),
              (r'\bsaigon\b', 'sai gon'), (r'\bhcmc\b', 'ho chi minh')]


def _tu(ten):
    b = bo_dau(ten)
    for a, c in DONG_NGHIA:
        b = re.sub(a, c, b)
    return {w for w in re.findall(r'[a-z0-9]+', b) if not re.fullmatch(r'20\d\d|\d', w) and w not in BO_TU} or {b}


def _loi(ten):
    """Tên chính, bỏ phụ đề sau dấu gạch: 'Nghệ An Legacy Marathon – Dấu chân quê Bác' -> {nghe, an}."""
    return _tu(re.split(r'\s[-–—:|]\s', ten)[0])


def ma_giai(g):
    w = [x for x in re.findall(r'[a-z0-9]+', bo_dau(g['ten'])) if not re.fullmatch(r'20\d\d', x)]
    return g['ngay'] + '_' + '-'.join(w)[:50]


def gop(ds):
    ra = []
    for g in sorted(ds, key=lambda x: (x['ngay'], x['ten'])):
        tu = _tu(g['ten'])
        cung = None
        for h in ra:
            # khoảng ngày phải giao nhau (lệch 1 ngày vẫn tính: trang ghi ngày nhận bib, trang ghi ngày chạy)
            if h['ngay'] > (date.fromisoformat(g['den']) + timedelta(days=1)).isoformat() or \
                    g['ngay'] > (date.fromisoformat(h['den']) + timedelta(days=1)).isoformat():
                continue
            if {l['nguon'] for l in h['link']} & {l['nguon'] for l in g['link']}:
                continue  # cùng 1 trang bán vé = 2 giải khác nhau (vd IRONKIDS và SUNRISE SPRINT cùng ngày)
            if (h['loai'] == 'online') != (g['loai'] == 'online'):  # giải online ăn theo giải thật (vd 5KM Virtual Run ...) thì để riêng
                continue
            th = _tu(h['ten'])
            lg, lh = _loi(g['ten']), _loi(h['ten'])
            if tu != th and not ((tu | lg) & (th | lh)) - TU_YEU:
                continue
            if len(tu & th) / len(tu | th) >= 0.5 or tu <= th or th <= tu or                     (len(lg) >= 2 and lg <= th) or (len(lh) >= 2 and lh <= tu):
                cung = h
                break
        if not cung:
            ra.append(g)
            continue
        cung['link'] += [l for l in g['link'] if l['url'] not in {x['url'] for x in cung['link']}]
        cung['km'] = sorted(set(cung['km']) | set(g['km']))
        cung['den'] = max(cung['den'], g['den'])
        for k in ('noi', 'anh', 'vung'):
            if not cung[k] and g[k]:
                cung[k] = g[k]
        if g['gia'] and (not cung['gia'] or g['gia'] < cung['gia']):
            cung['gia'] = g['gia']
    for g in ra:
        g['id'] = ma_giai(g)
    return ra


def danh_dau_moi(giai, cu):
    """Ghi 'lanDau' = lúc đầu tiên thấy giải trên trang bán vé (để tab Mới nhất săn early bird / flash sale).
    Nhớ theo link từng trang (daThay: url -> lúc thấy) nên đổi tên, đổi id, nguồn lỗi vài hôm rồi quay lại vẫn không bị coi là mới.
    Lần đầu chạy (file cũ chưa có daThay): mọi giải đang có coi như đã có từ trước (lanDau = '')."""
    bay_gio = datetime.now(VN).isoformat(timespec='minutes')
    moc = 'daThay' in cu
    da_thay = dict(cu.get('daThay', {}))
    if not moc:
        for g in cu.get('giai', []):
            for l in g['link']:
                da_thay.setdefault(l['url'], '')
    for g in giai:
        cu_thay = [da_thay[l['url']] for l in g['link'] if l['url'] in da_thay]
        g['lanDau'] = min(cu_thay) if cu_thay else (bay_gio if moc or cu.get('giai') else '')
        for l in g['link']:
            da_thay.setdefault(l['url'], g['lanDau'])
    # bỏ link cũ hơn 1 năm không còn trong danh sách cho file khỏi phình
    con = {l['url'] for g in giai for l in g['link']}
    han = (HOM_NAY - timedelta(days=365)).isoformat()
    return {u: t for u, t in sorted(da_thay.items()) if u in con or (t and t >= han)}


def main():
    thu = '--thu' in sys.argv
    cu = {}
    try:
        with open(FILE_RA, encoding='utf-8') as f:
            cu = json.load(f)
    except (OSError, ValueError):
        pass
    for k, v in (cu.get('boNho') or {}).items():
        BO_NHO[k] = v
    tat_ca, nguon_ra = [], []
    for ten, trang, ham in NGUON:
        try:
            ds = ham()
            nguon_ra.append({'ten': ten, 'url': trang, 'so': len(ds), 'luc': datetime.now(VN).isoformat(timespec='minutes')})
            print(f'{ten}: {len(ds)} giải')
        except Exception as e:  # nguồn lỗi: giữ giải cũ của nguồn này (nếu lần quét được gần nhất trong 14 ngày)
            print(f'{ten}: LỖI {e}', file=sys.stderr)
            truoc = next((n for n in cu.get('nguon', []) if n.get('ten') == ten), {})
            luc = truoc.get('luc', '')
            ds = []
            if luc and datetime.fromisoformat(luc).date() >= HOM_NAY - timedelta(days=14):
                for g in cu.get('giai', []):
                    l = [x for x in g['link'] if x['nguon'] == ten]
                    if l:
                        ds.append({**g, 'link': l})
            nguon_ra.append({'ten': ten, 'url': trang, 'so': len(ds), 'luc': luc, 'loi': str(e)[:200]})
        tat_ca += ds
    giai = [g for g in gop(tat_ca) if g['den'] >= HOM_NAY.isoformat()]
    da_thay = danh_dau_moi(giai, cu)
    if thu:
        for g in giai:
            print(g['lanDau'] or '-', g['ngay'], g['loai'], g['vung'] or '?', g['km'], g['ten'], '|', g['noi'], '|', ', '.join(l['nguon'] for l in g['link']))
        return
    if not giai and cu.get('giai'):
        sys.exit('Không quét được giải nào - giữ nguyên file cũ.')
    moi = {'capNhat': datetime.now(VN).isoformat(timespec='minutes'), 'nguon': nguon_ra, 'giai': giai, 'daThay': da_thay,
           'boNho': BO_NHO}
    if cu and cu.get('giai') == giai and cu.get('daThay') == da_thay and cu.get('boNho') == BO_NHO and [(n['ten'], n['so'], n.get('loi')) for n in cu.get('nguon', [])] == \
            [(n['ten'], n['so'], n.get('loi')) for n in nguon_ra]:
        print('Không có gì mới.')
        return
    os.makedirs(os.path.dirname(FILE_RA), exist_ok=True)
    with open(FILE_RA, 'w', encoding='utf-8', newline='\n') as f:
        json.dump(moi, f, ensure_ascii=False, indent=1)
        f.write('\n')
    print(f'Đã ghi {len(giai)} giải vào {FILE_RA}')


if __name__ == '__main__':
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8')
        sys.stderr.reconfigure(encoding='utf-8')
    main()
