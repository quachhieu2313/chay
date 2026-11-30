"""Quét chương trình tặng quà / miễn phí / giá dưới 10.000đ của các chuỗi bán lẻ ở TP.HCM -> qua/du-lieu.json.

Nguồn:
  - Google News RSS (tin báo về khuyến mãi của từng chuỗi; gom nhiều chuỗi vào 1 câu tìm, nghỉ giữa các lần để khỏi bị chặn)
  - Co.opmart: trang Tin khuyến mãi chính thức (đọc ngày trong bài)
  - Circle K: trang Ưu đãi đặc biệt hằng tháng

Chạy: python scripts/quet_qua.py        (ghi file)
      python scripts/quet_qua.py --thu  (chỉ in ra, không ghi)
"""
import hashlib
import html
import json
import os
import re
import sys
import time
import unicodedata
import urllib.parse
import urllib.request
from datetime import date, datetime, timedelta, timezone
from email.utils import parsedate_to_datetime

GOC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FILE_RA = os.path.join(GOC, 'qua', 'du-lieu.json')
UA = 'Mozilla/5.0 (compatible; lich-bao-qua/1.0; +https://github.com/quachhieu2313/chay)'
VN = timezone(timedelta(hours=7))
HOM_NAY = datetime.now(VN).date()
GIU_TIN = 21  # tin không rõ hạn: giữ 21 ngày kể từ ngày đăng


def tai(url, lan=3, cho=2):
    loi = None
    for i in range(lan):
        try:
            req = urllib.request.Request(url, headers={'User-Agent': UA, 'Accept-Language': 'vi,en;q=0.8'})
            with urllib.request.urlopen(req, timeout=30) as r:
                return r.read().decode('utf-8', 'replace')
        except urllib.error.HTTPError as e:
            loi = e
            time.sleep(60 if e.code == 429 else cho * (i + 1))  # 429: bị giới hạn tần suất, chờ lâu hơn
        except Exception as e:
            loi = e
            time.sleep(cho * (i + 1))
    raise RuntimeError(f'{url[:120]}: {loi}')


def bo_dau(s):
    s = unicodedata.normalize('NFD', s or '').replace('đ', 'd').replace('Đ', 'D')
    return ''.join(c for c in s if unicodedata.category(c) != 'Mn').lower()


def sach(s):
    return re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', s or ''))).strip()


# ---------- Danh bạ cửa hàng (TP.HCM) ----------
# (tên, nhóm, trang web, mẫu nhận diện trong tiêu đề tin - viết không dấu)
NHOM = {'sieu-thi': 'Siêu thị', 'tien-loi': 'Cửa hàng tiện lợi', 'thuoc': 'Nhà thuốc & mỹ phẩm', 'mall': 'Trung tâm thương mại',
        'an-uong': 'Cà phê & đồ ăn', 'dien-may': 'Điện máy & điện thoại', 'rap': 'Rạp phim', 'online': 'Mua online & giao hàng'}
CUA_HANG = [
    ('Bách hóa Xanh', 'sieu-thi', 'https://www.bachhoaxanh.com/khuyen-mai', r'bach hoa xanh|\bbhx\b'),
    ('WinMart', 'sieu-thi', 'https://winmart.vn/', r'winmart|wincommerce'),
    ('Co.opmart', 'sieu-thi', 'https://co-opmart.com.vn/tin-khuyen-mai', r'co\.? ?op ?(mart|xtra|food)|saigon co\.? ?op'),
    ('Kingfoodmart', 'sieu-thi', 'https://kingfoodmart.com/kingfoodmart/campaigns/khuyen-mai-gia-tot', r'kingfood'),
    ('Lotte Mart', 'sieu-thi', 'https://www.lottemart.vn/', r'lotte ?mart'),
    ('AEON', 'sieu-thi', 'https://www.aeon.com.vn/', r'\baeon\b(?! ?mall)'),
    ('GO! / Big C', 'sieu-thi', 'https://sieuthi-go.vn/', r'\bbig ?c\b|sieu thi go\b|\bgo! '),
    ('MM Mega Market', 'sieu-thi', 'https://mmvietnam.com/', r'mm mega|mega market'),
    ('Emart', 'sieu-thi', '', r'\be-?mart\b'),
    ('Satrafoods', 'sieu-thi', 'https://satrafoods.com.vn/', r'satra'),
    ('Circle K', 'tien-loi', 'https://www.circlek.com.vn/vi/uu-dai-dac-biet/', r'circle ?k\b'),
    ('FamilyMart', 'tien-loi', 'https://famima.vn/special', r'family ?mart'),
    ('7-Eleven', 'tien-loi', 'https://7-eleven.vn/', r'7-? ?eleven'),
    ('GS25', 'tien-loi', 'https://gs25.com.vn/vi/tin-tuc', r'\bgs25\b'),
    ('Ministop', 'tien-loi', 'https://ministop.vn/vi/campaign', r'ministop'),
    ('Long Châu', 'thuoc', 'https://nhathuoclongchau.com.vn/', r'(nha thuoc|fpt) long chau|long chau (tang|mien phi|uu dai|giam)|^long chau'),
    ('An Khang', 'thuoc', 'https://www.nhathuocankhang.com/', r'(nha thuoc|chuoi) an khang|an khang (tang|mien phi|uu dai|giam)'),
    ('Pharmacity', 'thuoc', 'https://www.pharmacity.vn/', r'pharmacity'),
    ('Guardian', 'thuoc', 'https://guardian.com.vn/', r'guardian'),
    ('Watsons', 'thuoc', 'https://watsons.vn/', r'watsons'),
    ('Hasaki', 'thuoc', 'https://hasaki.vn/', r'hasaki'),
    ('Vincom', 'mall', 'https://vincom.com.vn/', r'vincom'),
    ('AEON Mall', 'mall', 'https://aeonmall-vietnam.com/vi/', r'aeon ?mall'),
    ('Crescent Mall', 'mall', 'https://www.crescentmall.com.vn/', r'crescent ?mall'),
    ('SC VivoCity', 'mall', 'https://scvivocity.com.vn/', r'vivo ?city'),
    ('Saigon Centre / Takashimaya', 'mall', 'https://www.saigoncentre.com.vn/', r'saigon centre|takashimaya'),
    ('Vạn Hạnh Mall', 'mall', 'https://vanhanhmall.com/', r'van hanh mall'),
    ('Gigamall', 'mall', 'https://gigamall.com.vn/', r'giga ?mall'),
    ('Thiso Mall', 'mall', '', r'thiso ?mall'),
    ('Estella Place', 'mall', '', r'estella'),
    ('Highlands Coffee', 'an-uong', 'https://www.highlandscoffee.com.vn/', r'highlands'),
    ('Phúc Long', 'an-uong', 'https://phuclong.com.vn/', r'phuc long'),
    ('Starbucks', 'an-uong', 'https://starbucks.vn/', r'starbucks'),
    ('Katinat', 'an-uong', 'https://katinat.vn/', r'katinat'),
    ('The Coffee House', 'an-uong', 'https://thecoffeehouse.com/', r'the coffee house'),
    ('Mixue', 'an-uong', '', r'mixue'),
    ('KFC', 'an-uong', 'https://kfcvietnam.com.vn/', r'\bkfc\b'),
    ('Jollibee', 'an-uong', 'https://jollibee.com.vn/', r'jollibee'),
    ('Lotteria', 'an-uong', 'https://www.lotteria.vn/', r'lotteria'),
    ('Điện Máy Xanh', 'dien-may', 'https://www.dienmayxanh.com/khuyen-mai', r'dien may xanh'),
    ('Thế Giới Di Động', 'dien-may', 'https://www.thegioididong.com/', r'the gioi di dong|\btgdd\b'),
    ('FPT Shop', 'dien-may', 'https://fptshop.com.vn/', r'fpt ?shop'),
    ('CellphoneS', 'dien-may', 'https://cellphones.com.vn/', r'cellphones'),
    ('Nguyễn Kim', 'dien-may', 'https://www.nguyenkim.com/', r'nguyen kim'),
    ('CGV', 'rap', 'https://cgv.vn/', r'\bcgv\b'),
    ('Galaxy Cinema', 'rap', 'https://www.galaxycine.vn/', r'galaxy (cinema|cine)'),
    ('Lotte Cinema', 'rap', 'https://lottecinemavn.com/', r'lotte cinema'),
    ('BHD Star', 'rap', 'https://bhdstar.vn/', r'\bbhd\b'),
    ('Shopee', 'online', 'https://shopee.vn/', r'shopee(?! ?food)'),
    ('ShopeeFood', 'online', '', r'shopee ?food'),
    ('Lazada', 'online', 'https://www.lazada.vn/', r'lazada'),
    ('TikTok Shop', 'online', '', r'tiktok shop'),
    ('GrabFood / GrabMart', 'online', '', r'grab ?(food|mart)'),
]
CUA_RE = [(t, n, re.compile(p)) for t, n, _, p in CUA_HANG]

TU_KM = '(tặng OR "miễn phí" OR "0 đồng" OR "0đ" OR "đồng giá" OR quà OR "mua 1 tặng 1" OR "giá sốc")'
CAU_TIM = [
    '("Bách hóa Xanh" OR "WinMart" OR "Co.opmart" OR "Co.opXtra" OR "Kingfoodmart")',
    '("Lotte Mart" OR "siêu thị AEON" OR "siêu thị GO" OR "Big C" OR "MM Mega Market" OR "Emart" OR "Satra")',
    '("Circle K" OR "FamilyMart" OR "7-Eleven" OR "GS25" OR "Ministop")',
    '("Long Châu" OR "An Khang" OR "Pharmacity" OR "Guardian" OR "Watsons" OR "Hasaki")',
    '("Vincom" OR "AEON Mall" OR "Crescent Mall" OR "Vivo City" OR "Vạn Hạnh Mall" OR "Gigamall" OR "Thiso Mall" OR "Saigon Centre")',
    '("Highlands Coffee" OR "Phúc Long" OR "Starbucks" OR "Katinat" OR "The Coffee House" OR "Mixue")',
    '("KFC" OR "Jollibee" OR "Lotteria")',
    '("Điện Máy Xanh" OR "Thế Giới Di Động" OR "FPT Shop" OR "CellphoneS" OR "Nguyễn Kim")',
    '("CGV" OR "Galaxy Cinema" OR "Lotte Cinema" OR "BHD Star")',
    '("Shopee" OR "Lazada" OR "TikTok Shop" OR "GrabFood" OR "ShopeeFood")',
]
O_HCM = '(TP.HCM OR TPHCM OR "Sài Gòn" OR "TP Hồ Chí Minh")'
CAU_CHUNG = ['("check-in nhận quà" OR "nhận quà miễn phí" OR "phát quà miễn phí" OR "tặng miễn phí" OR "dùng thử miễn phí") ' + O_HCM,
             '"khai trương" (tặng OR quà OR "miễn phí" OR "0 đồng") ' + O_HCM,
             '("đồng giá 1.000" OR "chỉ 1.000 đồng" OR "chỉ 5.000 đồng" OR "chỉ 9.000 đồng" OR "đồng giá 9.000" OR "giá 0 đồng") ' + O_HCM]

# ---------- Lọc & phân loại ----------
# So trên chữ thường CÒN DẤU: bỏ dấu thì "đám tang" thành "tặng", "lãi" thành "lai"...
BO = re.compile(r'bắt giữ|khởi tố|tạm giam|lừa đảo|giả mạo|cháy|kiểm nghiệm|thu hồi|xử phạt|ngộ độc|đóng cửa|cổ phiếu|doanh thu|'
                r'lợi nhuận|\blãi\b|\blỗ\b|\bipo\b|niêm yết|\bceo\b|tổng giám đốc|chủ tịch|thâu tóm|sáp nhập|khó khăn|hộ nghèo|'
                r'người nghèo|từ thiện|bệnh nhân|học bổng|khuyến học|cơ nhỡ|ủng hộ|quyên góp|trao tặng|xe buýt|tài xế|shipper|'
                r'tuyển dụng|nhân sự|công an|tòa án|\bkiện\b|tranh chấp|đấu giá|thị phần|mở rộng|bắc tiến|hiện diện|đám tang|'
                r'là gì|khi nào|có sale không|cẩm nang|bí quyết|vì sao|tại sao|bắt trend|chiến dịch nổi bật|đông nghịt|nguồn hàng|'
                r'sửa chữa|chẩn đoán|trả góp|linh vật|đại hội|laptop|điện thoại|smartphone|\bphim\b.*\bra mắt\b|kỷ lục|xếp hạng|giải thưởng|vinh danh')
CO_KM = re.compile(r'tặng|miễn phí|0 ?đồng|\b0đ\b|\bfree\b|quà|đồng giá|ưu đãi|khuyến mãi|giảm|\bsale\b|giá sốc|giá hời|\bdeal\b|'
                   r'voucher|khai trương|chỉ từ|chỉ còn|hoàn tiền|dùng thử|lì xì')
MIEN_PHI = re.compile(r'miễn phí|\b0 ?đồng\b|\b0đ\b|\bfree\b|phát quà|check-?in nhận quà|nhận quà (miễn phí|tại chỗ|ngay)|dùng thử|'
                      r'tặng (ngay|miễn phí)|lì xì')
TANG = re.compile(r'tặng|quà|mua \d+ tặng \d+|nhân đôi')
NUOC_NGOAI = re.compile(r'\b(úc|australia|nhật bản|hàn quốc|trung quốc|thái lan|singapore|malaysia|indonesia|philippines|'
                        r'châu âu|anh quốc|tại mỹ|ở mỹ|hoa kỳ)\b')
TINH_KHAC = re.compile(r'ha noi|thu do|da nang|hai phong|can tho|\bhue\b|nghe an|thanh hoa|quang ninh|ha long|nha trang|khanh hoa|'
                       r'quy nhon|dak lak|da lat|lam dong|vinh long|ben tre|an giang|kien giang|phu quoc|ca mau|bac ninh|hai duong|'
                       r'nam dinh|thai nguyen|quang binh|quang tri|quang ngai|ha tinh|gia lai|kon tum|dong thap|tay ninh|long an|thu thua|'
                       r'tuyen quang|lao cai|yen bai|son la|dien bien|hoa binh|phu tho|vinh phuc|bac giang|lang son|cao bang|ha giang|'
                       r'thai binh|ha nam|ninh binh|binh dinh|phu yen|ninh thuan|binh thuan|phan thiet|soc trang|bac lieu|tra vinh|hau giang')
HCM = re.compile(r'tp\.? ?hcm|tphcm|ho chi minh|sai gon|saigon|thu duc|go vap|binh thanh|tan binh|phu nhuan|binh tan|tan phu|nha be|'
                 r'cu chi|hoc mon|can gio|binh duong|vung tau')
GIA = re.compile(r'(?<![\d.,])(\d{1,3}(?:[.,]\d{3})+|\d{1,6})\s*(d\b|dong\b|vnd\b|k\b)')


def gia_re(b):
    """Giá sản phẩm dưới 10.000đ trong chuỗi (không dấu). Bỏ số đi sau 'giảm/hoàn/tiết kiệm/hóa đơn từ' (là tiền giảm, mức hóa đơn)."""
    ra = []
    for m in GIA.finditer(b):
        truoc = b[max(0, m.start() - 22):m.start()]
        if re.search(r'giam|hoan|tiet kiem|hoa don|thuong|len den|toi da|\btren\b|\btu\b$', truoc):
            continue
        v = int(re.sub(r'[.,]', '', m.group(1))) * (1000 if m.group(2).startswith('k') else 1)
        if 0 < v < 10000 and (m.group(2).startswith('k') or v >= 500 or re.search(r'[.,]', m.group(1))):
            ra.append(v)
    return min(ra) if ra else None


def thuong(s):
    return unicodedata.normalize('NFC', s or '').lower()


def nhan_cua(t):
    """t: chữ thường còn dấu."""
    n = []
    if MIEN_PHI.search(t):
        n.append('mien-phi')
    if TANG.search(t):
        n.append('tang')
    g = gia_re(bo_dau(t))
    if g:
        n.append('duoi-10k')
    if not n:
        n.append('giam-gia')
    return n, g


THU = {'hai': 'T2', 'ba': 'T3', 'tu': 'T4', 'nam': 'T5', 'sau': 'T6', 'bay': 'T7'}


def hang_tuan(b):
    m = re.search(r'((?:thu (?:hai|ba|tu|nam|sau|bay)|chu nhat)(?:\s*(?:,|va|&)\s*(?:thu (?:hai|ba|tu|nam|sau|bay)|chu nhat))*)\s*(?:hang|moi) tuan', b)
    if not m:
        return ''
    return ', '.join(THU[x] if x in THU else 'CN' for x in re.findall(r'thu (hai|ba|tu|nam|sau|bay)|(chu nhat)', m.group(1)) for x in [x[0] or 'cn'])


def _d(d, m, y):
    try:
        return date(y, m, d)
    except ValueError:
        return None


def khoang_ngay(b, nam=None):
    """'tu ngay 26 den 28/10/2026' | 'tu 1/12 den 31/12/2026' | 'den het 23/09/2026' | '06.11.2026 den 03.12.2026' | 'ngay 6-7/12'.
    b: chuỗi không dấu. Trả (từ, đến) — có thể None."""
    nam = nam or HOM_NAY.year
    N = r'(\d{1,2})[/.-](\d{1,2})(?:[/.-](\d{2,4}))?'
    y_ = lambda y, mac=nam: (int(y) + (2000 if len(y) == 2 else 0)) if y else mac
    m = re.search(r'(?:tu|ngay)\s*(?:ngay\s*)?' + N + r'\s*(?:den|toi|-|–)\s*(?:het\s*)?(?:ngay\s*)?' + N, b)
    if m:
        d1, m1, y1, d2, m2, y2 = m.groups()
        den = _d(int(d2), int(m2), y_(y2))
        tu = _d(int(d1), int(m1), y_(y1, den.year if den else nam))
        if tu and den and tu > den:
            tu = _d(tu.day, tu.month, tu.year - 1)
        return tu, den
    m = re.search(r'(?:tu\s*)?(?:ngay\s*)?(\d{1,2})\s*(?:den|toi|-|–)\s*(?:het\s*)?(?:ngay\s*)?' + N, b)
    if m:
        d1, d2, m2, y2 = m.groups()
        den = _d(int(d2), int(m2), y_(y2))
        if den and 1 <= int(d1) <= int(d2):
            return _d(int(d1), den.month, den.year), den
    m = re.search(r'(?:den|toi)\s*(?:het\s*)?(?:ngay\s*)?' + N, b)
    if m:
        d, mo, y = m.groups()
        return None, _d(int(d), int(mo), y_(y))
    m = re.search(r'(?:ngay|tu|vao|\()\s*(?:ngay\s*)?' + N, b)
    if m:
        d, mo, y = m.groups()
        x = _d(int(d), int(mo), y_(y))
        if x and not re.search(r'^\s*(?:den|toi|-)', b[m.end():m.end() + 6]):
            return x, x if b[m.start():m.start() + 4].startswith(('ngay', '(')) else None
    return None, None


def cua_trong(b):
    ra = []
    for t, n, r in CUA_RE:
        if r.search(b) and t not in ra:
            ra.append(t)
    return ra


def _muc(nguon, url, ten, cua, ngay_tin, chu_them='', tu=None, den=None, chinh_thuc=False):
    t = thuong(ten + ' ' + chu_them)
    b = bo_dau(t)
    nhan, gia = nhan_cua(t)
    if not (tu or den):
        tu, den = khoang_ngay(bo_dau(ten + ' ' + chu_them[:600]), ngay_tin.year)
    nhom = next((n for t, n, _, _ in CUA_HANG if cua and t == cua[0]), '')
    return {'ten': ten, 'cua': cua, 'nhom': nhom, 'tu': tu.isoformat() if tu else None, 'den': den.isoformat() if den else None,
            'ngayTin': ngay_tin.isoformat(), 'nhan': nhan, 'gia': gia, 'hangTuan': hang_tuan(b), 'chinhThuc': chinh_thuc,
            'link': [{'nguon': nguon, 'url': url}]}


# ---------- Google News ----------
def _gnews(q):
    u = 'https://news.google.com/rss/search?' + urllib.parse.urlencode({'q': q, 'hl': 'vi', 'gl': 'VN', 'ceid': 'VN:vi'})
    s = tai(u)
    for it in re.findall(r'<item>(.*?)</item>', s, re.S):
        tieu = html.unescape(re.sub(r'<!\[CDATA\[|\]\]>', '', (re.search(r'<title>(.*?)</title>', it, re.S) or [None, ''])[1]))
        link = (re.search(r'<link>(.*?)</link>', it, re.S) or [None, ''])[1].strip()
        bao = html.unescape((re.search(r'<source[^>]*>(.*?)</source>', it, re.S) or [None, ''])[1]).strip()
        try:
            ngay = parsedate_to_datetime((re.search(r'<pubDate>(.*?)</pubDate>', it) or [None, ''])[1]).astimezone(VN).date()
        except (TypeError, ValueError):
            continue
        if bao and tieu.endswith(' - ' + bao):
            tieu = tieu[:-len(bao) - 3]
        yield tieu.strip(), link, bao, ngay


def quet_tin(nghi=6):
    ra, da = [], set()
    for i, q in enumerate([c + ' ' + TU_KM for c in CAU_TIM] + CAU_CHUNG):
        if i:
            time.sleep(nghi)
        chung = i >= len(CAU_TIM)
        for tieu, link, bao, ngay in _gnews(q + ' when:30d'):
            t = thuong(tieu)
            b = bo_dau(t)
            if link in da or not link.startswith('https://') or ngay < HOM_NAY - timedelta(days=30):
                continue
            da.add(link)
            if BO.search(t) or not CO_KM.search(t) or NUOC_NGOAI.search(t):
                continue
            if TINH_KHAC.search(b) and not HCM.search(b):
                continue  # chương trình ở tỉnh khác
            cua = cua_trong(b)
            if not cua and not (chung and HCM.search(b) and (MIEN_PHI.search(t) or TANG.search(t) or gia_re(b))):
                continue
            ra.append(_muc(bao or 'Báo', link, tieu, cua, ngay))
    return ra


# ---------- Co.opmart (trang chính thức) ----------
def quet_coopmart(toi_da=12):
    s = tai('https://co-opmart.com.vn/tin-khuyen-mai')
    url_ds = list(dict.fromkeys(re.findall(r'href="(/tin-khuyen-mai/[^"#?]+)"', s)))[:toi_da]
    ra = []
    for u in url_ds:
        time.sleep(1)
        url = 'https://co-opmart.com.vn' + u
        try:
            t = tai(url)
        except RuntimeError as e:
            print(f'  [coopmart] {e}', file=sys.stderr)
            continue
        chu = sach(re.sub(r'<script.*?</script>|<style.*?</style>', ' ', t, flags=re.S))
        tieu = sach((re.search(r'<h1[^>]*>(.*?)</h1>', t, re.S) or [None, ''])[1])
        if not tieu:
            continue
        i, k = chu.rfind(tieu), chu.find('Tin khuyến mãi khác')
        than = chu[i + len(tieu):k if k > i else None].strip()
        tu, den = khoang_ngay(bo_dau(tieu + ' ' + than[:1500]))
        if den and den < HOM_NAY:
            continue
        if not den and not tu:
            continue  # không đọc được hạn: bài cũ hay mới đều không chắc, bỏ
        tieu = re.sub(r'^[^\wÀ-ỹ]+|[^\wÀ-ỹ!?)]+$', '', tieu)
        tieu = tieu[0] + tieu[1:].lower() if tieu.isupper() else tieu
        g = _muc('Co.opmart', url, tieu, ['Co.opmart'], HOM_NAY, than[:1500], tu, den, True)
        g['tom'] = than[:220].strip()
        ra.append(g)
    return ra


# ---------- Circle K ----------
def quet_circlek():
    url = 'https://www.circlek.com.vn/vi/specials-offers/'
    t = sach(re.sub(r'<script.*?</script>|<style.*?</style>', ' ', tai(url), flags=re.S))
    ra = []
    for m in re.finditer(r'(KHUYẾN MÃI ĐẶC BIỆT THÁNG \d{1,2}/\d{4})\s*Có hiệu lực từ\s*(.{0,60}?\d{1,2}\.\d{1,2}\.\d{4}.{0,30}?\d{1,2}\.\d{1,2}\.\d{4})', t):
        tu, den = khoang_ngay('tu ' + re.sub(r'\d{1,2}(:\d\d)?\s*[ap]m', '', bo_dau(m.group(2))))
        if den and den >= HOM_NAY:
            g = _muc('Circle K', url, m.group(1).capitalize().replace('circle k', 'Circle K'), ['Circle K'], HOM_NAY, '', tu, den, True)
            g['ten'] = 'Circle K: ' + m.group(1)[0] + m.group(1)[1:].lower()
            ra.append(g)
    return ra


# ---------- Bách hóa Xanh: sản phẩm khuyến mãi giá dưới 10.000đ (trang tải bằng JavaScript -> Playwright) ----------
JS_BHX = r"""()=>[...document.querySelectorAll('.product_price')].map(p=>{
  const c=p.closest('div[title]')||p.parentElement, a=c.querySelector('a[href]'), o=c.parentElement;
  const g=s=>+String(s||'').replace(/[^\d]/g,'');
  const goc=p.querySelector('.line-through'), giam=[...c.querySelectorAll('span')].map(x=>x.textContent.trim()).find(t=>/^-\d+%$/.test(t));
  const img=[...(o?o.querySelectorAll('img'):[])].map(i=>i.src).find(u=>u&&!/icon|\.svg/.test(u));
  const ghi=[...c.querySelectorAll('div')].filter(d=>!d.childElementCount).map(d=>d.textContent.trim())
     .filter(t=>t&&t!==c.title&&!/^[\d.]+đ$/.test(t));
  return {ten:c.getAttribute('title')||'',url:a?a.href:'',gia:g(p.firstChild&&p.firstChild.textContent),
          giaGoc:goc?g(goc.textContent):null,giam:giam||'',ghi:ghi,anh:img||''}})"""


def quet_bhx(cuon=30):
    the = _trinh_duyet('https://www.bachhoaxanh.com/khuyen-mai', '.product_price', JS_BHX, cuon)
    ra, da = [], set()
    for x in the:
        if not x['ten'] or not x['url'].startswith('https://www.bachhoaxanh.com/') or x['url'] in da or not x['gia']:
            continue
        da.add(x['url'])
        ghi = [g for g in x['ghi'] if not g.startswith(('Tuýp', 'Gói', 'Hộp', 'Chai', 'Lon', 'Thùng')) and not re.fullmatch(r'[\d.,]+\s*(g|kg|ml|l|lít|gói|hộp|chai|lon)', g, re.I)]
        don_vi = next((g for g in x['ghi'] if g not in ghi), '')
        tang = any('tặng' in g.lower() for g in ghi)
        if x['gia'] >= 10000 and not tang:
            continue
        ra.append({'id': 'bhx_' + x['url'].rstrip('/').rsplit('/', 1)[-1][:60], 'ten': x['ten'], 'cua': 'Bách hóa Xanh', 'donVi': don_vi,
                   'gia': x['gia'], 'giaGoc': x['giaGoc'] if x['giaGoc'] and x['giaGoc'] > x['gia'] else None, 'giam': x['giam'],
                   'ghi': ' · '.join(dict.fromkeys(ghi))[:80], 'tang': tang, 'url': x['url'], 'anh': x['anh']})
    return sorted(ra, key=lambda g: g['gia'])


# ---------- Bài khuyến mãi trên trang chính thức (GS25, Ministop, 7-Eleven) ----------
CO_QUA = re.compile(r'tặng|quà|trúng|nhận|miễn phí|\b0đ\b|0 đồng|voucher|quay|rinh|đồng giá|mua \d+ tặng')


def _bai_ct(url, bo_tien_to=''):
    """Trả (tiêu đề, thân bài ~3000 ký tự, từ, đến) của 1 bài khuyến mãi."""
    t = tai(url)
    tieu = ''
    for mau in (r'<h1[^>]*>(.*?)</h1>', r'<meta property="og:title" content="([^"]+)"', r'<title>(.*?)</title>'):
        m = re.search(mau, t, re.S)
        if m and sach(m.group(1)):
            tieu = sach(m.group(1))
            break
    if bo_tien_to:
        tieu = re.sub(r'^\s*(' + bo_tien_to + r')\s*[-|–:]\s*|\s*[-|–]\s*(' + bo_tien_to + r')\s*$', '', tieu, flags=re.I)
    chu = sach(re.sub(r'<script.*?</script>|<style.*?</style>|<header.*?</header>|<nav.*?</nav>', ' ', t, flags=re.S))
    i = chu.rfind(tieu[:40]) if tieu else -1
    than = (chu[i + len(tieu):] if i >= 0 else chu)[:3000]
    tu, den = khoang_ngay(bo_dau(than))
    if not (tu or den):  # "Khuyến mãi tháng 11/2026" (nội dung là ảnh): cả tháng đó
        m = re.search(r'thang (\d{1,2})[/.-](\d{4})', bo_dau(tieu))
        if m and 1 <= int(m.group(1)) <= 12:
            tu = date(int(m.group(2)), int(m.group(1)), 1)
            den = (tu.replace(day=28) + timedelta(days=4)).replace(day=1) - timedelta(days=1)
    return tieu, than, tu, den


def _dep(tieu):
    """Bỏ emoji đầu/cuối; tiêu đề viết HOA toàn bộ thì đổi về chữ thường (giữ chữ đầu)."""
    tieu = re.sub(r'^[^\wÀ-ỹ"“]+|[^\wÀ-ỹ!?)"”]+$', '', tieu).strip()
    if tieu and tieu.isupper():
        tieu = tieu[0] + tieu[1:].lower()
        for ten in ('Ministop', 'GS25', 'Circle K', '7-Eleven', 'iPhone', 'Kingfoodmart', 'Co.opmart', 'Việt Nam', 'TP.HCM'):
            tieu = re.sub(re.escape(ten), ten, tieu, flags=re.I)
    return tieu


def _cac_bai(cua, ds_url, bo_tien_to='', dang_hien=False, toi_da=15):
    """dang_hien=True: link lấy từ banner đang chạy trên trang chủ -> bài không ghi ngày vẫn lấy nếu có quà."""
    ra = []
    for url in list(dict.fromkeys(ds_url))[:toi_da]:
        time.sleep(1)
        try:
            tieu, than, tu, den = _bai_ct(url, bo_tien_to)
        except RuntimeError as e:
            print(f'  [{cua}] {e}', file=sys.stderr)
            continue
        if not tieu:
            continue
        if tu or den:
            if (den or tu) < HOM_NAY:
                continue
        elif not (dang_hien and CO_QUA.search(thuong(tieu + ' ' + than[:400]))):
            continue  # không rõ ngày: không biết còn chạy không, bỏ
        g = _muc(cua, url, _dep(tieu), [cua], HOM_NAY, than[:1500], tu, den, True)
        g['tom'] = than[:220].strip()
        ra.append(g)
    return ra


def quet_gs25():
    s = tai('https://gs25.com.vn/vi/tin-tuc')
    url = [u if u.startswith('http') else 'https://gs25.com.vn' + u
           for u in re.findall(r'href="((?:https://gs25\.com\.vn)?/vi/tin-tuc/[^"#?]+)"', s)]
    return _cac_bai('GS25', [u for u in url if 'danh-sach' not in u], 'GS25 Vietnam')


MS_BO = {'all-product', 'best-seller', 'campaign', 'corporate', 'ministopfan', 'ms', 'new-product', 'store', 'contact', 'service'}


def quet_ministop():
    url = []
    for trang in ('https://ministop.vn/vi', 'https://ministop.vn/vi/campaign'):
        s = tai(trang)
        url += ['https://ministop.vn/vi/' + x for x in re.findall(r'href="/vi/([a-z0-9-]+)"', s) if x not in MS_BO]
        time.sleep(1)
    return _cac_bai('Ministop', url, 'Ministop', dang_hien=True, toi_da=25)


def _json_7e():
    s = tai('https://7-eleven.vn/')
    return s.replace('\\"', '"')


def quet_7eleven():
    s = _json_7e()
    # banner đang chạy trên trang chủ -> trang thông tin chương trình
    url = list(dict.fromkeys(re.findall(r'"link":"(https://7-eleven\.vn/thong-tin/[^"]+)"', s)))
    ra = _cac_bai('7-Eleven', url, '7-Eleven', dang_hien=True)
    # banner trỏ tới danh mục sản phẩm của 1 chương trình (vd uong-tra-ito-en-trung-qua-nghi-duong-15-trieu)
    for u in dict.fromkeys(re.findall(r'"link":"(https://7-eleven\.vn/danh-muc/[^"]+)"', s)):
        ten = u.rsplit('/', 1)[-1].replace('-', ' ')
        if re.search(r'\b(trung|qua|tang|nhan|quay|mien phi)\b', ten):
            try:
                tieu, than, tu, den = _bai_ct(u, '7-Eleven')
            except RuntimeError:
                tieu, than, tu, den = '', '', None, None
            tieu = '' if 'Chuỗi cửa hàng' in tieu else tieu
            ra.append(_muc('7-Eleven', u, _dep(tieu) or ten.capitalize(), ['7-Eleven'], HOM_NAY, '', tu, den, True))
    return ra


def sp_7eleven():
    s = _json_7e()
    ra, da = [], set()
    for m in re.finditer(r'\{"id":(\d+),"name":"((?:[^"\\]|\\.)+)","price":(\d+),"have_inventory":(true|false),"image_url":"([^"]*)",'
                         r'"product_type":"\w+","promotion_price":(\d+),"origin_price":(\d+)', s):
        pid, ten, gia, con, anh, km, goc = m.groups()
        try:
            ten = json.loads('"' + ten + '"')
        except ValueError:
            pass
        gia_ban = int(km) or int(gia)
        tang = 'tặng' in ten.lower()
        if pid in da or (gia_ban >= 10000 and not tang) or con != 'true':
            continue
        da.add(pid)
        goc = int(goc) if int(goc) > gia_ban else None
        ra.append({'id': '7e_' + pid, 'ten': ten, 'cua': '7-Eleven', 'donVi': '', 'gia': gia_ban, 'giaGoc': goc,
                   'giam': f'-{round((1 - gia_ban / goc) * 100)}%' if goc else '', 'ghi': 'Đặt qua app/web 7-Eleven hoặc mua tại cửa hàng',
                   'tang': tang, 'url': 'https://7-eleven.vn/', 'anh': anh})
    return ra


def _trinh_duyet(url, cho, js, cuon=20):
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        try:
            b = p.chromium.launch(headless=True)
        except Exception:  # máy Windows chưa tải chromium của Playwright: dùng Edge có sẵn
            b = p.chromium.launch(channel='msedge', headless=True)
        try:
            pg = b.new_page(viewport={'width': 1280, 'height': 1600}, locale='vi-VN')
            pg.goto(url, wait_until='domcontentloaded', timeout=90000)
            pg.wait_for_selector(cho, timeout=60000)
            for _ in range(cuon):  # danh sách tải thêm khi cuộn
                pg.mouse.wheel(0, 4000)
                pg.wait_for_timeout(900)
            return pg.evaluate(js)
        finally:
            b.close()


# ---------- Kingfoodmart (Playwright) ----------
KF_TRANG = 'https://kingfoodmart.com/kingfoodmart/campaigns/khuyen-mai-gia-tot'
JS_KF = r"""()=>[...document.querySelectorAll('a[data-product-id]')].map(a=>{
  const i=a.querySelector('img'),p=a.querySelector('p[title]');
  return {ten:p?p.title:(i?i.alt:''),url:a.href,anh:i?i.src:'',
          ts:[...a.querySelectorAll('div,span,p')].filter(e=>!e.childElementCount).map(e=>e.textContent.trim()).filter(Boolean)}})"""


def sp_kingfood():
    ra, da = [], set()
    for x in _trinh_duyet(KF_TRANG, 'a[data-product-id]', JS_KF):
        so = [t for t in x['ts'] if re.fullmatch(r'[\d.]+(\s*đ)?', t)]
        if not x['ten'] or not so or x['url'] in da:
            continue
        da.add(x['url'])
        gia = int(re.sub(r'\D', '', so[0]))
        goc = int(re.sub(r'\D', '', so[1])) if len(so) > 1 else None
        tang = any('tặng' in t.lower() for t in x['ts'])
        if not gia or (gia >= 10000 and not tang):
            continue
        ra.append({'id': 'kf_' + x['url'].rstrip('/').rsplit('-', 1)[-1], 'ten': x['ten'], 'cua': 'Kingfoodmart', 'donVi': '',
                   'gia': gia, 'giaGoc': goc if goc and goc > gia else None,
                   'giam': next((t for t in x['ts'] if re.fullmatch(r'-\d+%', t)), ''),
                   'ghi': next((re.split(r'\.\s*Quà tặng có hạn', t)[0] for t in x['ts'] if 'tặng' in t.lower()), '')
                   or next((t for t in x['ts'] if t.startswith('Tiết kiệm')), ''), 'tang': tang, 'url': x['url'], 'anh': x['anh']})
    return ra


def quet_kingfood():
    """Chương trình đang chạy trên trang chủ Kingfoodmart (báo ít đưa tin Kingfood)."""
    s = tai('https://kingfoodmart.com/')
    ra = []
    for slug in dict.fromkeys(re.findall(r'href="/kingfoodmart/campaigns/([a-z0-9-]+)"', s)):
        u = 'https://kingfoodmart.com/kingfoodmart/campaigns/' + slug
        time.sleep(1)
        try:
            t = tai(u)
        except RuntimeError:
            continue
        m = re.search(r'"title":"([^"]+)"', t)
        ten = json.loads('"' + m.group(1) + '"') if m else slug.replace('-', ' ').capitalize()
        if not CO_KM.search(thuong(ten)):
            continue  # 'Món ngon mỗi ngày', 'Đặt trước online': không phải khuyến mãi
        ra.append(_muc('Kingfoodmart', u, 'Kingfoodmart: ' + ten, ['Kingfoodmart'], HOM_NAY, '', None, None, True))
    return ra


SAN_PHAM = [('Bách hóa Xanh', 'https://www.bachhoaxanh.com/khuyen-mai', quet_bhx),
            ('7-Eleven', 'https://7-eleven.vn/', sp_7eleven),
            ('Kingfoodmart', KF_TRANG, sp_kingfood)]


NGUON = [('Báo chí (Google News)', 'https://news.google.com/', quet_tin),
         ('Co.opmart', 'https://co-opmart.com.vn/tin-khuyen-mai', quet_coopmart),
         ('Circle K', 'https://www.circlek.com.vn/vi/specials-offers/', quet_circlek),
         ('GS25', 'https://gs25.com.vn/vi/tin-tuc', quet_gs25),
         ('Ministop', 'https://ministop.vn/vi/campaign', quet_ministop),
         ('7-Eleven', 'https://7-eleven.vn/', quet_7eleven),
         ('Kingfoodmart', 'https://kingfoodmart.com/', quet_kingfood)]


# ---------- Gộp tin trùng (nhiều báo đưa cùng 1 chương trình) ----------
BO_TU = {'tai', 'cho', 'cua', 'voi', 'khi', 'va', 'cac', 'nhieu', 'hang', 'nhung', 'mot', 'den', 'tu', 'ngay', 'dip', 'nay', 'se', 'co', 'duoc', 'la'}


def _tu(ten):
    return {w for w in re.findall(r'[a-z0-9]+', bo_dau(ten)) if w not in BO_TU and len(w) > 1}


def gop(ds):
    ra = []
    for g in sorted(ds, key=lambda x: (not x['chinhThuc'], x['ngayTin'])):
        tg = _tu(g['ten'])
        cung = None
        for h in ra:
            if set(h['cua']) != set(g['cua']) or abs((date.fromisoformat(h['ngayTin']) - date.fromisoformat(g['ngayTin'])).days) > 10:
                continue
            th = _tu(h['ten'])
            if tg and th and len(tg & th) / len(tg | th) >= 0.45:
                cung = h
                break
        if not cung:
            ra.append(g)
            continue
        cung['link'] += [l for l in g['link'] if l['url'] not in {x['url'] for x in cung['link']}][:4]
        for k in ('tu', 'den', 'gia', 'hangTuan'):
            if not cung.get(k) and g.get(k):
                cung[k] = g[k]
        cung['nhan'] = [n for n in ('mien-phi', 'tang', 'duoi-10k', 'giam-gia') if n in set(cung['nhan']) | set(g['nhan'])]
        if len(cung['nhan']) > 1 and 'giam-gia' in cung['nhan']:
            cung['nhan'].remove('giam-gia')
    for g in ra:
        g['id'] = hashlib.sha1((','.join(g['cua']) + '|' + g['ten']).encode()).hexdigest()[:12]
    return ra


def con_han(g):
    if g['den']:
        return g['den'] >= HOM_NAY.isoformat()
    if g['tu'] and g['tu'] >= HOM_NAY.isoformat():
        return True
    return g['ngayTin'] >= (HOM_NAY - timedelta(days=GIU_TIN)).isoformat()


def main():
    thu = '--thu' in sys.argv
    cu = {}
    try:
        with open(FILE_RA, encoding='utf-8') as f:
            cu = json.load(f)
    except (OSError, ValueError):
        pass
    tat_ca, nguon_ra = [], []
    for ten, trang, ham in NGUON:
        try:
            ds = ham()
            nguon_ra.append({'ten': ten, 'url': trang, 'so': len(ds), 'luc': datetime.now(VN).isoformat(timespec='minutes')})
            print(f'{ten}: {len(ds)} tin')
        except Exception as e:  # nguồn lỗi: giữ tin cũ của nguồn này
            print(f'{ten}: LỖI {e}', file=sys.stderr)
            ds = [g for g in cu.get('uuDai', []) if g.get('_nguon') == ten]
            truoc = next((n for n in cu.get('nguon', []) if n.get('ten') == ten), {})
            nguon_ra.append({'ten': ten, 'url': trang, 'so': len(ds), 'luc': truoc.get('luc', ''), 'loi': str(e)[:200]})
        for g in ds:
            g['_nguon'] = ten
        tat_ca += ds
    uu = sorted([g for g in gop(tat_ca) if con_han(g)], key=lambda g: (g['den'] or '9999', g['ngayTin']))
    sp = []
    for ten, trang, ham in SAN_PHAM:
        try:
            ds = ham()
            nguon_ra.append({'ten': ten + ' (sản phẩm)', 'url': trang, 'so': len(ds), 'luc': datetime.now(VN).isoformat(timespec='minutes')})
            print(f'{ten}: {len(ds)} sản phẩm')
        except Exception as e:  # giá đổi theo ngày: lỗi thì giữ bản cũ tối đa 2 ngày
            print(f'{ten} (sản phẩm): LỖI {e}', file=sys.stderr)
            truoc = next((n for n in cu.get('nguon', []) if n.get('ten') == ten + ' (sản phẩm)'), {})
            luc = truoc.get('luc', '')
            ds = [g for g in cu.get('sanPham', []) if g.get('cua') == ten] if luc and luc[:10] >= (HOM_NAY - timedelta(days=2)).isoformat() else []
            nguon_ra.append({'ten': ten + ' (sản phẩm)', 'url': trang, 'so': len(ds), 'luc': luc, 'loi': str(e)[:200]})
        sp += ds
    if thu:
        for g in uu:
            print(g['tu'], g['den'], g['ngayTin'], ','.join(g['nhan']), g['gia'] or '', '|', ', '.join(g['cua']) or '-', '|', g['ten'][:90],
                  '|', len(g['link']), g['hangTuan'])
        print(len(uu), 'mục')
        for g in sp:
            print(f"  {g['gia']:>6} {g['giaGoc'] or '':>6} {g['giam']:>5} {g['ten']} ({g['donVi']}) {g['ghi']}")
        return
    if not uu and cu.get('uuDai'):
        sys.exit('Không quét được gì - giữ nguyên file cũ.')
    cua = [{'ten': t, 'nhom': n, 'url': u} for t, n, u, _ in CUA_HANG]
    moi = {'capNhat': datetime.now(VN).isoformat(timespec='minutes'), 'nguon': nguon_ra, 'nhom': NHOM, 'cuaHang': cua, 'uuDai': uu,
           'sanPham': sp}
    if cu and cu.get('uuDai') == uu and cu.get('cuaHang') == cua and cu.get('sanPham') == sp:
        print('Không có gì mới.')
        return
    os.makedirs(os.path.dirname(FILE_RA), exist_ok=True)
    with open(FILE_RA, 'w', encoding='utf-8', newline='\n') as f:
        json.dump(moi, f, ensure_ascii=False, indent=1)
        f.write('\n')
    print(f'Đã ghi {len(uu)} mục vào {FILE_RA}')


if __name__ == '__main__':
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8')
        sys.stderr.reconfigure(encoding='utf-8')
    main()
