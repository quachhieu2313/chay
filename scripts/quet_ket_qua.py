"""Quét kết quả các giải chạy đã diễn ra -> thong-tin-giai/du-lieu.json cho trang Thông tin giải.

Chỉ lưu cự ly, giới tính, nhóm tuổi (theo cách giải tự đặt) và thời gian về đích (chip time, thiếu thì gun time).
KHÔNG lưu tên, số bib, đường dẫn cá nhân: file này nằm công khai trên GitHub Pages.

Nguồn:
  - accessrace.com: API công khai /api/events (trang không cấm thu thập).
  - 5BIB: khi biến môi trường NGUON_5BIB=1 (workflow đang bật). 5BIB đã đồng ý cho lấy kết quả qua
    result.5bib.com/api/race-results; robots.txt của họ chặn /api với người chưa được phép, nên đừng bỏ nghỉ 2 giây giữa các lần gọi.

Cách chạy:
  python scripts/quet_ket_qua.py                 lấy giải mới (giải đã có thì bỏ qua, trừ giải trong 7 ngày gần đây: lấy lại vì kết quả hay được sửa)
  python scripts/quet_ket_qua.py --nhap THU_MUC  nhập dữ liệu đã tải trên máy: THU_MUC/data/*.json (accessrace), THU_MUC/data_5bib/*.json (5BIB)
  python scripts/quet_ket_qua.py --thu           chỉ in, không ghi file
"""
import json, os, re, sys, time, unicodedata, urllib.parse, urllib.request
from datetime import datetime, timedelta, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from quet_giai import _vung  # noqa: E402  vùng miền theo địa điểm/tên giải, dùng chung với Lịch giải

GOC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FILE_RA = os.path.join(GOC, 'thong-tin-giai', 'du-lieu.json')
VN = timezone(timedelta(hours=7))
BAY_GIO = datetime.now(VN)
UA = 'Mozilla/5.0 (compatible; thong-tin-giai/1.0; +https://github.com/quachhieu2313/chay)'

TRAIL = (r'TRAIL|ULTRA|LEO NÚI|SKY ?RUN|CHINH PHỤC ĐỈNH|ĐỈNH|ĐÁ CỔ|PAVI|BA VÌ|NÚI CHÓP CHÀI|MOUNTAIN|MOUNT PATHS|JUNGLE|'
         r'CRAZY TOUR|HÀM LỢN|GEOPARK|SUMMIT|DISCOVERY MARATHON')
KHAC = r'TIẾP SỨC|EKIDEN|AQUATHLON|DUATHLON|TRIATHLON|IRONMAN|AMAZING RACE'
NOI_BO = (r'HỘI THAO|SPORTDAY|SPORT DAY|FAMILY|COMMUNITY|CREW|JAPFA|MB 30 NĂM|SNP RUN|PVD RUN|PTSC|ACER|VICC|OPELLA|'
          r'SAIGONTOURIST|HUTECH|ĐẠI HỌC|SINH VIÊN|HỌC SINH|HOA SEN|HLU|RĂNG HÀM MẶT|TC-HICT|PET\'S SPEED|ONE PVI|HÀNH TRÌNH 25 NĂM|'
          r'TIẾN NÔNG|ROX LIVING|PARKRUN|MOVING DAY|SPEED UNMATCHED|EMERALD|CENTRAL 20|CLUB CHAMPIONSHIP|BREAKING 450|TEST RUN|'
          r'BROOKS|ANESSA|THIỆN HẠNH|MỖI BƯỚC CHÂN|TRÁI TIM YÊU THƯƠNG|AMAZING SPORTS|MASAN|CÔNG ĐOÀN|ĐẠI HỘI THỂ THAO|TEAM BUILDING')
BO_TU = {'GIAI', 'CHAY', 'TINH', 'THANH', 'PHO', 'NAM', 'MO', 'RONG', 'LAN', 'THU', 'HUYEN', 'XA', 'BO', 'CUP', 'VA', 'CUA'}
NHANH = {'5': 13 * 60, '10': 27 * 60, '21': 60 * 60, '42': 125 * 60}   # nhanh hơn mức này là nhập sai hoặc đường ngắn


def khong_dau(s):
    s = unicodedata.normalize('NFD', (s or '').replace('Đ', 'D').replace('đ', 'd'))
    return ''.join(c for c in s if unicodedata.category(c) != 'Mn').upper()


def chuoi_giai(ten):
    """Khoá gộp các năm của cùng 1 giải (Đông Hà 2024/2025/2026...). Trang web dùng đúng công thức này (app.js: chuoi)."""
    s = khong_dau(ten)
    if 'KPA KLONG' in s:
        return 'KPA KLONG PLEIKU'
    s = re.split(r'\b20\d\d\b|LAN THU', s)[0]
    p = re.split(r'\s[-–|:]\s', s)
    if len(p) > 1 and len([w for w in re.findall(r'[A-Z0-9]+', p[0]) if w not in BO_TU]) >= 3:
        s = p[0]
    return ' '.join(sorted({w for w in re.findall(r'[A-Z0-9]+', s) if w not in BO_TU}))


def loai_giai(ten, cac_cu_ly=''):
    h = (ten or '').upper()
    if re.search(KHAC, h):
        return 'khac'
    if re.search(TRAIL, h) or re.search(r'TRAIL', cac_cu_ly.upper()):
        return 'trail'
    if re.search(NOI_BO, h):
        return 'noi_bo'
    return 'road'


def cu_ly(s):
    """'21KM' -> ('21', 21.0); '10KM NHÓM 1' -> ('10', 10.0); '12.08KM' -> ('', 12.08); 'KIDS' -> ('', None)."""
    b = khong_dau(s)
    if re.search(r'\bFULL ?MARATHON\b', b):
        return '42', 42.195
    if re.search(r'\bHALF ?MARATHON\b', b):
        return '21', 21.0975
    m = re.search(r'(\d+(?:[.,]\d+)?)\s*K(?:M)?(?![A-Z0-9])', b) or re.match(r'^(?:NAM|NU)?[_ ]?(\d+(?:[.,]\d+)?)$', b.strip())
    if not m or re.search(r'KID|TIEP SUC|RELAY|FAMILY', b):
        return '', None
    k = float(m.group(1).replace(',', '.'))
    if not 0.5 <= k <= 250:
        return '', None
    for ten, lo, hi in (('5', 4.9, 5.2), ('10', 9.9, 10.5), ('21', 21, 21.3), ('42', 42, 42.4)):
        if lo <= k <= hi:
            return ten, k
    return '', k


def giay(t):
    t = str(t or '').strip()
    if not t or t.startswith('-'):
        return None
    try:
        p = [float(x) for x in t.split(':')]
    except ValueError:
        return None
    s = p[0] * 3600 + p[1] * 60 + p[2] if len(p) == 3 else p[0] * 60 + p[1] if len(p) == 2 else None
    return int(round(s)) if s and s > 0 else None


def nen(dong):
    """dong: [(nhãn cự ly, giới 'M'/'F', giây, nhóm tuổi)] -> danh sách mục {cl, km, ten, g, t[], n[]} đã lọc."""
    nhom = {}
    for c, g, t, a in dong:
        if g in ('M', 'F') and t:
            nhom.setdefault((c.strip().upper(), g), []).append((t, (a or '').strip()))
    ra = []
    for (c, g), x in sorted(nhom.items()):
        cl, km = cu_ly(c)
        if km is None or 'NOI BO' in khong_dau(c):   # cự ly chỉ dành cho nhân viên thì bỏ
            continue
        x.sort()
        if cl in NHANH:
            x = [y for y in x if y[0] >= NHANH[cl]]
        if len(x) < 5 or len({y[0] for y in x}) < len(x) * 0.5:   # quá ít người, hoặc thời gian nhập trùng hàng loạt
            continue
        ra.append({'ten': c, 'cl': cl, 'km': round(km, 3), 'g': g, 't': [y[0] for y in x], 'n': [y[1] for y in x]})
    return ra


def gioi(s):
    s = (s or '').strip().lower()
    return 'M' if s in ('nam', 'male', 'm') else 'F' if s in ('nữ', 'nu', 'female', 'f') else ''


def giai_moi(nguon, gid, ten, ngay, noi, muc, url=''):
    cac = ' '.join(m['ten'] for m in muc)
    return {'k': f'{nguon}:{gid}', 'nguon': nguon, 'ten': re.sub(r'\s+', ' ', ten or '').strip(), 'ngay': (ngay or '')[:10],
            'noi': noi or '', 'vung': _vung(noi or '', ten or ''), 'loai': loai_giai(ten, cac), 'chuoi': chuoi_giai(ten),
            'url': url, 'muc': muc}


# ---------- accessrace ----------
def _ar_dong(rows):
    return [(r.get('distanceName') or '', gioi(r.get('gender')), giay(r.get('chipTime')) or giay(r.get('gunTime')), r.get('ageGroup'))
            for r in rows if (r.get('status') or '').upper() == 'FINISHER']


def _ar_giai(e, rows):
    return giai_moi('accessrace', e['id'], e.get('name'), e.get('startDate'), e.get('place'), nen(_ar_dong(rows)),
                    'https://accessrace.com' + (e.get('link') or '') if (e.get('link') or '').startswith('/') else (e.get('link') or ''))


def tai(url, params=None, json_=True, nghi=1.2):
    u = url + ('?' + urllib.parse.urlencode(params) if params else '')
    for lan in range(3):
        try:
            req = urllib.request.Request(u, headers={'User-Agent': UA, 'Accept': 'application/json, text/xml, */*'})
            with urllib.request.urlopen(req, timeout=40) as r:
                b = r.read().decode('utf-8')
            time.sleep(nghi)
            return json.loads(b) if json_ else b
        except Exception as e:  # noqa: BLE001
            print(f'   lỗi {e}, thử lại', file=sys.stderr)
            time.sleep(8 * (lan + 1))
    raise RuntimeError('không tải được ' + u)


def quet_accessrace(da_co, bo):
    goc = 'https://accessrace.com/api/events'
    ds = []
    for trang in range(100):
        d = tai(goc + '/getEvents', {'skip': trang * 50, 'limit': 50, 'total': 0}).get('data') or {}
        x = d if isinstance(d, list) else d.get('items') or []
        ds += x
        if len(x) < 50:
            break
    moi, so = [], 0
    for e in ds:
        k, ngay = 'accessrace:' + e['id'], (e.get('startDate') or '')[:10]
        if not ngay or ngay >= BAY_GIO.date().isoformat() or k in bo:
            continue
        gan_day = ngay >= (BAY_GIO.date() - timedelta(days=7)).isoformat()
        if k in da_co and not gan_day:
            continue
        rows, skip = [], 0
        while True:
            d = tai(f'{goc}/{e["id"]}/scoreboard', {'skip': skip, 'limit': 200}).get('data') or {}
            x = d.get('items') or []
            rows += x
            skip += len(x)
            if not x or skip >= (d.get('total') or 0):
                break
        g = _ar_giai(e, rows)
        if g['muc']:
            moi.append(g)
            so += 1
            print(f'accessrace + {ngay} {g["ten"][:60]} ({sum(len(m["t"]) for m in g["muc"])} người)')
        elif ngay < (BAY_GIO.date() - timedelta(days=30)).isoformat():
            bo.add(k)   # 30 ngày vẫn chưa có kết quả dùng được: thôi không hỏi nữa
    return moi, len(ds)


# ---------- 5BIB (chỉ khi NGUON_5BIB=1) ----------
def _5b_ve_dich(r):
    """Về đích: có hạng tổng là số dương và có thời gian. Giải cũ để trống TimingPoint, có giải ghi 'Finished',
    giải chạy vòng ghi 'Lap 6'; DNF/DNS thì hạng là chữ, người chưa xong thì hạng trống."""
    h = str(r.get('OverallRank') or '').strip()
    return h.isdigit() and int(h) > 0 and bool(giay(r.get('ChipTime')) or giay(r.get('GunTime')))


def _5b_giai(race, results):
    ten_cl = {c['courseId']: c.get('name') or c.get('distance') or c['courseId'] for c in race.get('courses') or []}
    dong = []
    for cid, rows in results.items():
        for r in rows:
            if _5b_ve_dich(r):
                dong.append((ten_cl.get(cid, cid), gioi(r.get('Gender')), giay(r.get('ChipTime')) or giay(r.get('GunTime')), r.get('Category')))
    return giai_moi('5bib', race.get('slug') or race.get('id'), race.get('title'), race.get('startDate'),
                    race.get('province') or race.get('location'), nen(dong), f'https://result.5bib.com/races/{race.get("slug")}')


def quet_5bib(da_co, bo):
    api = 'https://result.5bib.com/api'
    xml = tai('https://5bib.com/sitemap-races.xml', json_=False, nghi=2)
    slugs = sorted(set(re.findall(r'/giai-chay/([^/<\s]+)/ket-qua', xml)))
    moi = []
    for slug in slugs:
        k = '5bib:' + slug
        if k in bo:
            continue
        if k in da_co and da_co[k]['ngay'] < (BAY_GIO.date() - timedelta(days=7)).isoformat():
            continue   # đã có; giải trong 7 ngày gần đây thì lấy lại vì kết quả hay được sửa sau giải
        race = (tai(f'{api}/races/slug/{urllib.parse.quote(slug)}', nghi=2) or {}).get('data') or {}
        if not race.get('id') or race.get('status') != 'ended':
            continue
        results = {}
        for c in race.get('courses') or []:
            rows, trang = [], 1
            while True:
                d = tai(f'{api}/race-results', {'raceId': race['id'], 'course_id': c['courseId'], 'pageNo': trang, 'pageSize': 100,
                                                'sortField': 'OverallRank', 'sortDirection': 'ASC'}, nghi=2)
                x = d.get('data') or []
                rows += x
                if not x or trang >= ((d.get('pagination') or {}).get('totalPages') or 0):
                    break
                trang += 1
            results[c['courseId']] = rows
        g = _5b_giai(race, results)
        if g['muc']:
            moi.append(g)
            print(f'5BIB + {g["ngay"]} {g["ten"][:60]} ({sum(len(m["t"]) for m in g["muc"])} người)')
        else:
            bo.add(k)
    return moi, len(slugs)


# ---------- Nhập dữ liệu đã tải trên máy ----------
def nhap(thu_muc):
    ra = []
    for sub, lam in (('data', lambda x: _ar_giai(x['event'], x['rows'])), ('data_5bib', lambda x: _5b_giai(x['race'], x['results']))):
        d = os.path.join(thu_muc, sub)
        if sub == 'data_5bib' and os.environ.get('NGUON_5BIB') != '1':
            continue   # 5BIB: chỉ gộp khi NGUON_5BIB=1 (xem đầu file)
        if not os.path.isdir(d):
            continue
        for fn in sorted(os.listdir(d)):
            if fn.endswith('.json'):
                g = lam(json.load(open(os.path.join(d, fn), encoding='utf-8')))
                if g['muc'] and g['ngay']:
                    ra.append(g)
    print(f'Nhập {len(ra)} giải từ {thu_muc}')
    return ra


# ---------- Đọc/ghi file gọn cho trang web ----------
def doc_cu():
    if not os.path.exists(FILE_RA):
        return {}, set(), []
    cu = json.load(open(FILE_RA, encoding='utf-8'))
    nhom = cu.get('nhom') or []
    giai = {}
    for i, g in enumerate(cu.get('giai') or []):
        giai[g['k']] = {**g, 'muc': []}
    ds = list(giai.values())
    for m in cu.get('muc') or []:
        gi, ten, cl, km, g, t, n = m
        ds[gi]['muc'].append({'ten': ten, 'cl': cl, 'km': km, 'g': g, 't': t, 'n': [nhom[j] for j in n] if n else [''] * len(t)})
    return giai, set(cu.get('bo') or []), cu.get('nguon') or []


def ghi(giai, bo, nguon, thu=False):
    ds = sorted(giai.values(), key=lambda g: (g['ngay'], g['k']))
    nhom, chi_so, muc = [], {}, []
    for gi, g in enumerate(ds):
        for m in g['muc']:
            n = None
            if any(m['n']):
                n = []
                for a in m['n']:
                    if a not in chi_so:
                        chi_so[a] = len(nhom)
                        nhom.append(a)
                    n.append(chi_so[a])
            muc.append([gi, m['ten'], m['cl'], m['km'], m['g'], m['t'], n])
    ra = {'capNhat': BAY_GIO.isoformat(timespec='minutes'), 'nguon': nguon,
          'giai': [{k: v for k, v in g.items() if k != 'muc'} for g in ds], 'nhom': nhom, 'muc': muc, 'bo': sorted(bo)}
    so_nguoi = sum(len(m[5]) for m in muc)
    print(f'{len(ds)} giải, {len(muc)} bảng kết quả, {so_nguoi} lượt về đích')
    if thu:
        return
    os.makedirs(os.path.dirname(FILE_RA), exist_ok=True)
    with open(FILE_RA, 'w', encoding='utf-8', newline='\n') as f:
        json.dump(ra, f, ensure_ascii=False, separators=(',', ':'))
        f.write('\n')
    print(f'Đã ghi {FILE_RA} ({os.path.getsize(FILE_RA) // 1024} KB)')


def main():
    a = sys.argv[1:]
    thu = '--thu' in a
    giai, bo, nguon_cu = doc_cu()
    truoc = json.dumps(sorted((k, g['ngay'], len(g['muc']), sum(len(m['t']) for m in g['muc'])) for k, g in giai.items()))
    nguon = {n['ten']: n for n in nguon_cu}
    if '--nhap' in a:
        for g in nhap(a[a.index('--nhap') + 1]):
            giai[g['k']] = g
            ten = 'accessrace' if g['nguon'] == 'accessrace' else '5BIB'
            nguon.setdefault(ten, {'ten': ten, 'luc': BAY_GIO.isoformat(timespec='minutes')})
    else:
        cac = [('accessrace', quet_accessrace)]
        if os.environ.get('NGUON_5BIB') == '1':
            cac.append(('5BIB', quet_5bib))
        for ten, ham in cac:
            try:
                moi, tong = ham(giai, bo)
                for g in moi:
                    giai[g['k']] = g
                nguon[ten] = {'ten': ten, 'luc': BAY_GIO.isoformat(timespec='minutes'), 'xem': tong}
            except Exception as e:  # noqa: BLE001  nguồn lỗi: giữ dữ liệu cũ, ghi lỗi
                print(f'{ten}: LỖI {e}', file=sys.stderr)
                nguon[ten] = {**nguon.get(ten, {'ten': ten}), 'loi': str(e)[:200]}
    for n in nguon.values():
        key = 'accessrace' if n['ten'] == 'accessrace' else '5bib'
        n['giai'] = sum(1 for g in giai.values() if g['nguon'] == key)
    sau = json.dumps(sorted((k, g['ngay'], len(g['muc']), sum(len(m['t']) for m in g['muc'])) for k, g in giai.items()))
    if sau == truoc and not thu and os.path.exists(FILE_RA):
        print('Không có giải mới.')
        return
    ghi(giai, bo, list(nguon.values()), thu)


if __name__ == '__main__':
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8')
        sys.stderr.reconfigure(encoding='utf-8')
    main()
