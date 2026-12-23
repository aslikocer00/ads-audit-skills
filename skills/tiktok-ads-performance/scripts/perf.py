#!/usr/bin/env python3
"""Weekly (or monthly) performance report for Google Ads, Meta Ads and TikTok Ads, in Turkish.
Compares a period with the one before it at every level the files allow: account, campaign, ad set, creative,
keyword, search term, placement, age, device, region, hour. Explains what moved and lists what to check.

  python3 perf.py --google veriler/google --meta veriler/meta --tiktok veriler/tiktok --urun "Marka" --out rapor
  python3 perf.py --meta veriler/meta --donem ay
Writes rapor.md (tables for the chat), rapor.html (full detail), rapor.xlsx (every row) and yorum.json (your reading).
Run again after editing yorum.json: numbers in your text are checked against the data.
"""
import argparse, json, math, os, re, sys
from collections import defaultdict, Counter
from datetime import date, timedelta
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import deck as D                       # shared formatting, Turkish suffixes, charts; also extends the column names
import adlib as A
from adlib import fold, captive, cpa_ci, rate_ratio_p

# ------------------------------------------------------------------ extra columns this report understands
A.ALIASES['date'] += ['week', 'hafta', 'month', 'ay']
A.ALIASES['objective'] += ['objective type', 'campaign objective type', 'kampanya hedefi']
A.ALIASES['asset_type'] += ['asset group asset field type', 'ad group ad asset view field type', 'asset field type']
A.ALIASES['headline'] += ['headline 1', 'baslik 1', 'creative title']
A.ALIASES['body'] += ['creative body']
A.ALIASES.update({
    'date_end': ['date stop', 'reporting ends', 'raporlama bitisi', 'raporlama sonu'], 'period': ['period', 'donem'],
    'ad_id': ['ad id', 'reklam kimligi', 'ad group ad ad id', 'id'], 'rsa': ['ad group ad ad responsive search ad headlines'],
    'asset_text': ['asset text asset text'], 'asset_video': ['asset youtube video asset youtube video title'], 'asset_name': ['asset name'],
    'thumb': ['creative thumbnail url', 'thumbnail url'], 'result_type': ['result type', 'result indicator', 'sonuc turu', 'sonuc gostergesi'],
    'account': ['account name', 'hesap adi', 'customer descriptive name', 'advertiser name']})
A.TEXT_FIELDS |= {'date_end', 'period', 'ad_id', 'rsa', 'asset_text', 'asset_video', 'asset_name', 'thumb', 'result_type', 'account'}

D.TR.update({'discover': 'Keşfet', 'gmail': 'Gmail', 'maps': 'Haritalar', 'search partners': 'Arama ortakları', 'excellent': 'Mükemmel', 'good': 'İyi', 'average': 'Ortalama', 'poor': 'Zayıf', 'pending': 'Hesaplanıyor', 'no ads': 'Reklam yok'})
NAMES = {'google': 'Google Ads', 'meta': 'Meta Ads', 'tiktok': 'TikTok Ads'}
UNIT = {'google': ('Reklam grubu', 'reklam grubu', 'reklam grupları'), 'meta': ('Reklam seti', 'reklam seti', 'reklam setleri'), 'tiktok': ('Reklam grubu', 'reklam grubu', 'reklam grupları')}
DEFINE = {'google': 'Birincil dönüşüm eylemleri', 'meta': 'Satın alma, kampanyanın varsayılan atıfıyla', 'tiktok': 'Reklam grubunun optimizasyon olayı'}
KEYS = {'campaign', 'adgroup', 'ad', 'asset', 'keyword', 'search_term', 'network', 'device', 'age', 'gender', 'region', 'country', 'placement', 'hour', 'dow', 'url', 'segment', 'customer_type', 'product', 'rival', 'identity_split'}
SUMS = ('impressions', 'clicks', 'link_clicks', 'cost', 'conversions', 'conv_value', 'lpv', 'atc', 'ic', 'plays', 'v2s', 'v3s', 'v6s', 'thruplay', 'p25', 'p50', 'p75', 'p100', 'view_conv', 'click_conv', 'engage_conv', 'reach')
ATTR = ('channel_type', 'objective', 'bid_strategy', 'status', 'camp_status', 'ag_status', 'ad_status', 'ad_type', 'ad_strength', 'asset_type', 'match_type', 'match_source', 'body', 'headline', 'url', 'created', 'thumb', 'identity', 'ad_id', 'platform', 'qs')
SALE = re.compile(r'purchase|satin|alisveris|lead|subscri|abone|trial|deneme|regist|kayit|order|siparis|payment|conversion|donusum|install|yukleme')

# ------------------------------------------------------------------ periods
def periods(last, a):
    """(current start, current end, previous start, previous end). Default: the last complete Monday-Sunday week in the data."""
    if a.start and a.end: s, e = A.parse_date(a.start), A.parse_date(a.end)
    elif a.donem == 'ay':
        first = (last + timedelta(days=1)).replace(day=1) if (last + timedelta(days=1)).day == 1 else last.replace(day=1)
        e = first - timedelta(days=1); s = e.replace(day=1)
    elif a.donem.isdigit(): e = last; s = e - timedelta(days=int(a.donem) - 1)
    else: e = last - timedelta(days=(last.weekday() + 1) % 7); s = e - timedelta(days=6)
    if a.kiyas == 'yil': ps, pe = s - timedelta(days=364), e - timedelta(days=364)          # same weekdays a year ago
    elif a.donem == 'ay' and not a.start: pe = s - timedelta(days=1); ps = pe.replace(day=1)
    else: pe = s - timedelta(days=1); ps = pe - (e - s)
    return s, e, ps, pe

MONTH = ['Ocak', 'Şubat', 'Mart', 'Nisan', 'Mayıs', 'Haziran', 'Temmuz', 'Ağustos', 'Eylül', 'Ekim', 'Kasım', 'Aralık']
def span(s, e):
    if (s.year, s.month) == (e.year, e.month): return '%d-%d %s %d' % (s.day, e.day, MONTH[s.month - 1], s.year)
    return '%d %s%s - %d %s %d' % (s.day, MONTH[s.month - 1], '' if s.year == e.year else ' %d' % s.year, e.day, MONTH[e.month - 1], e.year)

# ------------------------------------------------------------------ files
PREV = re.compile(r'onceki|previous|prev|gecen|eski|last_?week'); EXT = ('.csv', '.tsv', '.txt', '.xlsx', '.xlsm', '.json', '.jsonl')
def read(folder, plat, a):
    """All tables of one platform. Undated files count as the current period unless their name or folder says 'onceki' / 'previous'."""
    D.prepare(plat); ov = dict(m.split('=', 1) for m in a.map); out = []; paths = []
    for p in folder:
        if os.path.isdir(p):
            for root, dirs, files in os.walk(p): dirs.sort(); paths += [os.path.join(root, f) for f in sorted(files) if f.lower().endswith(EXT) and not f.startswith('.')]
        else: paths.append(p)
    for p in paths:
        try: t = A.Table(p, ov, a.decimal)
        except Exception as e: print('OKUNAMADI %s: %s' % (os.path.basename(p), e), file=sys.stderr); continue
        rel = fold(os.path.relpath(p, os.path.commonpath(paths)) if len(paths) > 1 else os.path.basename(p)); t.prev = bool(PREV.search(rel)); t.cols = getattr(t, 'cols', set())
        if t.rows: tidy(t, plat, a)
        out.append(t)
    return out

def tidy(t, plat, a):
    c = t.cols
    for r in t.rows:
        if r.get('rsa'):
            try: h = [x.get('text', '') for x in json.loads(r['rsa']) if isinstance(x, dict)][:2]
            except ValueError: h = []
            if h: r['ad'] = '%s #%s' % (' | '.join(h), str(r.get('ad_id') or r.get('ad') or '')[-4:])
        elif 'ad' not in c and 'headline' in c and 'asset' not in c: r['ad'] = r.get('headline')
        if {'asset_text', 'asset_video', 'asset_name'} & c: r['asset'] = r.get('asset_text') or r.get('asset_video') or r.get('asset_name') or r.get('asset')
        if plat == 'meta' and {'platform', 'placement'} <= c:
            x, y = ((r.get(k) or '').replace('_', ' ').strip() for k in ('platform', 'placement')); v = y if fold(y).startswith(fold(x)) else '%s %s' % (x, y); r['placement'] = v[:1].upper() + v[1:]
        r['_end'] = A.parse_date(r['date_end']) if r.get('date_end') else r.get('date')
    h = A.header_key(t.mapping.get('date', '')); t.gran = 'hafta' if h in ('week', 'hafta') else 'ay' if h in ('month', 'ay') else 'gun' if 'date' in c else 'toplam'
    if any(r.get('date') and r['_end'] != r['date'] for r in t.rows): t.gran = 'hafta'
    if h in ('week', 'hafta', 'month', 'ay') and 'date_end' not in c:                                       # Google writes only the Monday; an unfinished week ends yesterday
        for r in t.rows:
            d = r['date']; e = d + timedelta(days=6) if t.gran == 'hafta' else (d.replace(day=28) + timedelta(days=4)).replace(day=1) - timedelta(days=1); r['_end'] = min(e, date.today() - timedelta(days=1)) if d < date.today() else e
    if 'rsa' in c or ('ad' not in c and 'headline' in c and 'asset' not in c): t.cols = t.cols | {'ad'}
    if {'asset_text', 'asset_video', 'asset_name'} & c: t.cols = t.cols | {'asset'}
    if 'result_type' in c and fold(t.mapping.get('conversions', '')).startswith(('result', 'sonuc')):       # "Results" mixes link clicks and purchases
        kinds = {r.get('result_type') for r in t.rows if r.get('conversions')}; keep = [k for k in kinds if SALE.search(fold(k))]
        if keep and len(kinds) > 1:
            for r in t.rows:
                if r.get('result_type') not in keep: r['conversions'] = 0.0
            t.warnings.append('"Sonuç" sütunu farklı olayları sayıyor; yalnız şunlar dönüşüm sayıldı: %s' % ', '.join(map(str, keep)))

class Book:
    """The rows of one platform, arranged by level and period."""
    def __init__(s, plat, tabs, per):
        s.plat, s.tabs, s.per = plat, tabs, per; s.notes = []; part = []; s.lv = defaultdict(list); s.looks = {}
        cs, ce, ps, pe = per
        for t in tabs:
            c = t.cols; s.notes += ['%s: %s' % (os.path.basename(t.path), w) for w in t.warnings if 'no data rows' not in w]
            if not t.rows: continue
            miss = Counter()
            for r in t.rows:
                d, e = r.get('date'), r.get('_end')
                if d: r['_p'] = 1 if cs <= d and e <= ce else 0 if ps <= d and e <= pe else None; miss[(d, e)] += r['_p'] is None and d != e
                elif 'period' in c: r['_p'] = 0 if PREV.search(fold(r.get('period'))) else 1
                else: r['_p'] = 0 if t.prev else 1
            odd = [k for k, n in miss.items() if n]
            if odd and not any(r['_p'] is not None for r in t.rows): s.notes.append('%s başka bir dönemi kapsıyor (%s); kullanılmadı.' % (os.path.basename(t.path), span(*odd[0])))
            elif any(d < cs or e > ce for d, e in odd) and t.gran == 'hafta' and any((e - d).days > 7 for d, e in odd): s.notes.append('%s içinde seçilen iki döneme uymayan satırlar var (%s); o satırlar kullanılmadı.' % (os.path.basename(t.path), span(*max(odd, key=lambda k: (k[1] - k[0]).days))))
            if 'ad' in c and not {'cost', 'impressions'} & c:                                              # creative texts, no numbers
                for r in t.rows:
                    for k in ('ad', 'ad_id'):
                        if r.get(k): s.looks.setdefault(fold(r[k]), {}).update({x: r[x] for x in ATTR if r.get(x)})
                continue
            if 'cost' in c or 'impressions' in c or 'rival' in c: s.lv[frozenset(c & KEYS)].append(t)
    def rows(s, dims, extra=(), daily=False):
        """Rows of the closest level that has these dimensions. Files that repeat each other are not added together."""
        dims = frozenset(dims); best = sorted((k for k in s.lv if dims <= k and k - dims <= set(extra)), key=lambda k: (daily and not any(t.gran == 'gun' and 'cost' in t.cols for t in s.lv[k]), len(k), -sum(A.num(r, 'cost') for t in s.lv[k] for r in t.rows)))
        if not best: return []
        dimk = sorted(best[0]); out = []; taken = {}                                                       # period -> (granularity, keys already read)
        for t in sorted(s.lv[best[0]], key=lambda t: (-('conversions' in t.cols), t.gran != 'gun', -len(t.cols), -len(t.rows))):
            part = defaultdict(list); skipped = False
            for r in t.rows: part[r['_p']].append(r)
            for p, R in part.items():
                ent = {tuple(r.get(k) for k in dimk) for r in R}; full = {tuple(r.get(k) for k in dimk) + (r.get('date'),) for r in R}; g0, e0, f0 = taken.get(p, (t.gran, set(), set()))
                if (len(ent & e0) > .5 * len(ent)) if g0 != t.gran else (len(full & f0) > .05 * len(full)): skipped = skipped or p is not None; continue
                out += R; taken[p] = (g0, e0 | ent, f0 | full)
            if skipped and 'reach' not in t.cols: s.notes.append('%s, başka bir dosyayla aynı satırları içeriyor; iki kez sayılmadı.' % os.path.basename(t.path))
        s.notes = list(dict.fromkeys(s.notes)); return out
    def reach(s, dims):
        """People reached per entity and period. Only from files with one row per period: daily reach cannot be added up."""
        out = {}; n = Counter()
        for t in s.lv.get(frozenset(dims), []):
            if 'reach' in t.cols and t.gran != 'gun':
                for r in t.rows:
                    if r['_p'] is not None and r.get('reach'): k = (tuple(r.get(d) or '' for d in dims), r['_p']); out[k] = r['reach']; n[k] += 1
        return {k: v for k, v in out.items() if n[k] == 1}

# ------------------------------------------------------------------ metrics
def add(rows, dims):
    """{entity: {1: sums, 0: sums, attributes}} for the two periods."""
    out = {}
    for r in rows:
        if r['_p'] is None: continue
        k = tuple(r.get(d) or '' for d in dims); g = out.get(k)
        if g is None: g = out[k] = {**dict(zip(dims, k)), 1: defaultdict(float), 0: defaultdict(float)}; g['_n'] = {1: Counter(), 0: Counter()}
        b = g[r['_p']]
        for m in SUMS:
            v = r.get(m)
            if v: b[m] += v
        g['_n'][r['_p']]['n'] += 1
        i, sh = r.get('impressions') or 0, r.get('is_share')
        if sh and i:
            el = i / sh; b['elig'] += el; b['isimp'] += i
            for x in ('is_lost_budget', 'is_lost_rank'): b[x] += (r.get(x) or 0) * el
        for m in ATTR:
            if r.get(m) not in (None, '') and (m not in g or r['_p'] == 1): g[m] = r[m]
    for g in out.values():
        for p in (1, 0):
            if g['_n'][p]['n'] > 1: g[p]['reach'] = 0                                                      # reach cannot be added up over days or ads
    return out

div = lambda a, b: a / b if b else None
def metrics(b, ck):
    c, i, k, v, w = b['cost'], b['impressions'], b[ck], b['conversions'], b['conv_value']; h = 'v3s' if b['v3s'] else 'v2s' if b['v2s'] else 'v6s'; e = 'thruplay' if b['thruplay'] else 'v6s' if b['v6s'] and h != 'v6s' else 'p100'
    return dict(cost=c, impressions=i, reach=b['reach'] or None, frequency=div(i, b['reach']), clicks=k, allclicks=b['clicks'], ctr=div(k, i), cpc=div(c, k), cpm=div(c * 1000, i), lpv=b['lpv'] or None, lpr=div(b['lpv'], k) if b['lpv'] else None,
                clpv=div(c, b['lpv']), atc=b['atc'] or None, ic=b['ic'] or None, conversions=v, cvr=div(v, k), cpa=div(c, v), value=w, aov=div(w, v) if w else None, roas=div(w, c) if w else None,
                hook=div(b[h], i) if b[h] else None, hold=div(b[e], b[h]) if b[h] and b[e] else None, view=div(b['view_conv'], v) if b['view_conv'] else None, share=div(b['isimp'], b['elig']), lost_b=div(b['is_lost_budget'], b['elig']), lost_r=div(b['is_lost_rank'], b['elig']))
# label, kind, +1 when higher is better
MET = dict(cost=('Harcama', 'tl', 0), impressions=('Gösterim', 'n', 0), reach=('Erişim', 'n', 0), frequency=('Sıklık', 'd2', 0), clicks=('Tıklama', 'n', 1), allclicks=('Tıklama (tümü)', 'n', 0), ctr=('TO (CTR)', 'p2', 1), cpc=('Ort. TBM', 'tl', -1), cpm=('BGBM (CPM)', 'tl', -1),
           lpv=('Sayfa görüntüleme', 'n', 1), lpr=('Sayfaya ulaşma oranı', 'p', 1), clpv=('Sayfa görüntüleme başı maliyet', 'tl', -1), atc=('Sepete ekleme', 'n', 1), ic=('Ödeme başlatma', 'n', 1), conversions=('Dönüşüm', 'd1', 1), cvr=('Dönüşüm oranı', 'p', 1), cpa=('Dönüşüm başı maliyet', 'tl', -1),
           value=('Dönüşüm değeri', 'tl', 1), aov=('Dönüşüm başı değer', 'tl', 1), roas=('ROAS', 'd2', 1), hook=('İlk saniyelerde tutma', 'p', 1), hold=('Sonuna kadar tutma', 'p', 1), view=('Yalnız görme payı', 'p', 0), share=('Gösterim payı', 'p', 1), lost_b=('Kayıp pay (bütçe)', 'p', -1), lost_r=('Kayıp pay (sıralama)', 'p', -1))
CURR = {'TRY': 'TL', 'EUR': '€', 'USD': '$', 'GBP': '£'}
def fmt(v, kind, cur='TL'):
    if v is None: return '-'
    D.keep(v)
    if kind == 'tl': return '%s %s' % (D.trn(v, 2), cur) if cur else D.trn(v, 2)
    if kind in ('p', 'p2'): return '%' + D.trn(v * 100, 2 if kind == 'p2' and v < .1 else 1)
    return D.trn(v, {'n': 0, 'd1': 1, 'd2': 2}[kind])
def change(a, b, kind='tl'):
    """b -> a. Rates move in points, everything else in percent."""
    if a is None or b is None: return '-'
    if kind in ('p', 'p2'):
        v = (a - b) * 100; D.keep(v / 100); t = D.trn(abs(v), 2 if kind == 'p2' and max(a, b) < .1 else 1); return ('' if not re.search('[1-9]', t) else '-' if v < 0 else '+') + t + ' puan'
    if not b: return 'yeni' if a else '-'
    v = a / b - 1; D.keep(v); t = D.trn(abs(v) * 100, 1); return ('' if t == '0,0' else '-' if v < 0 else '+') + '%' + t
def rel(a, b): return a / b - 1 if a is not None and b else None

GOALS = {'satis': ('Satış', 'cpa'), 'trafik': ('Trafik', 'cpc'), 'erisim': ('Erişim', 'cpm'), 'video': ('Video', 'cpm'), 'etkilesim': ('Etkileşim', 'cpc'), 'uygulama': ('Uygulama', 'cpa')}
def goal(g, plat):
    o = fold(g.get('objective') or '').replace('_', ' '); n = re.sub(r'[_/|\-]+', ' ', fold(g.get('campaign') or '')); ch = str(g.get('channel_type') or '').upper()
    if re.search('app|uygulama', o) or 'APP' in ch or ch == 'MULTI_CHANNEL': return 'uygulama'
    for k, rx in (('trafik', 'traffic|trafik|link click'), ('erisim', 'reach|awareness|erisim|bilinirlik'), ('video', 'video view|video izle'), ('etkilesim', 'engagement|etkilesim|page like')):
        if re.search(rx, o) or (not o and re.search(r'\b(%s)\b' % rx, n)): return k
    return 'satis'

def prefix(names):
    """Leading tokens every campaign shares ("Brand // Google // "), so tables show only what differs."""
    for sep in (' // ', '//', ' | ', '|', ' - ', '_'):
        p = [[x for x in n.split(sep)] for n in names]
        if len(names) < 2 or min(map(len, p)) < 3: continue
        k = 0
        while k < min(map(len, p)) - 1 and len({q[k].strip() for q in p}) == 1: k += 1
        if k: return names[0][:len(sep.join(p[0][:k]) + sep)]
    return ''

# ------------------------------------------------------------------ one platform
class Platform:
    def __init__(s, plat, tabs, per, a):
        s.plat, s.a, s.per = plat, a, per; s.B = B = Book(plat, tabs, per); s.unit = UNIT[plat]; s.checks = []; s.cur = CURR.get(a.currency or next((t.currency for t in tabs if t.currency), '') or 'TRY', a.currency)
        ups = ('adgroup', 'ad')
        s.daily = B.rows(['campaign'], ups, plat != 'google'); cam = s.sum(s.daily, ['campaign'])
        if plat == 'google' and s.daily and frozenset(['campaign']) not in B.lv: B.notes.append('Kampanya raporu yok; kampanya toplamları alt düzeydeki dosyadan hesaplandı. Performance Max harcaması eksik olabilir.')
        tot = lambda k: sum(g[p][k] for g in cam.values() for p in (1, 0)); s.ck = 'link_clicks' if plat != 'google' and tot('link_clicks') else 'clicks'
        for r in B.rows(['campaign', 'network'], ()) + [r for t in tabs for r in t.rows if 'cost' not in t.cols and r.get('campaign')]:          # settings files: objective, type, status
            g = cam.get((r['campaign'],))
            if g:
                for m in ('objective', 'channel_type', 'bid_strategy', 'camp_status'):
                    if r.get(m) and not g.get(m): g[m] = r[m]
        s.camps = s.finish(cam); s.pre = prefix([g['campaign'] for g in s.camps]) if s.camps else ''
        T = {p: defaultdict(float) for p in (1, 0)}
        for g in cam.values():
            for p in (1, 0):
                for k, v in g[p].items():
                    if k != 'reach': T[p][k] += v
        for (_, p), v in B.reach([]).items(): T[p]['reach'] = v
        s.T = {p: metrics(T[p], s.ck) for p in (1, 0)}; s.raw = T; s.live = bool(T[1]['cost'] or T[0]['cost']); s.empty = not any(t.rows for t in tabs); T[1]['cost'] and not T[0]['cost'] and B.notes.append('Önceki dönem için veri yok; değişim sütunları boş kaldı.'); s.lost = not s.live and any(r.get('cost') for t in tabs for r in t.rows)
        hist = defaultdict(lambda: [0.0, 0.0])
        for r in s.daily:
            if r.get('date') and r['date'] == r['_end']: hist[r['date']][0] += A.num(r, 'cost'); hist[r['date']][1] += A.num(r, 'conversions')
        s.days = sorted((d, *v) for d, v in hist.items()); step = {(b[0] - x[0]).days for x, b in zip(s.days, s.days[1:])}; s.isdaily = bool(step) and min(step) == 1
        s.phi = max(1.0, min(5.0, A.dispersion([(c, v) for _, c, v in s.days]))) if s.isdaily and len(s.days) >= 21 else 1.5
        S = [g for g in s.camps if g['goal'] == 'satis']; odd = lambda g: g[1]['conversions'] >= 10 and g[1]['conversions'] > .5 * g[1][s.ck]; s.odd = odd; pool = [g for g in S if not captive(g['campaign']) and not odd(g)] or [g for g in S if not odd(g)] or [g for g in s.camps if not odd(g)] or s.camps; s.avg = div(sum(g[1]['cost'] for g in pool), sum(g[1]['conversions'] for g in pool)); s.bar = a.hedef.get(plat) or s.avg
        s.groups = s.finish(s.sum(B.rows(['campaign', 'adgroup'], ('ad',), plat != 'google') or B.rows(['adgroup'], ('ad',)), ['campaign', 'adgroup']))
        rows = B.rows(['campaign', 'adgroup', 'ad']) or B.rows(['adgroup', 'ad']) or B.rows(['ad']); s.ads = s.finish(s.sum(rows, ['campaign', 'adgroup', 'ad'])); s.adrows = rows
        s.assets = s.finish(add(B.rows(['campaign', 'adgroup', 'asset']) or B.rows(['campaign', 'asset']) or B.rows(['asset'], ('campaign', 'adgroup')), ['campaign', 'adgroup', 'asset']))
        for g in s.ads:
            for k in (g.get('ad'), g.get('ad_id')):
                for x, v in B.looks.get(fold(k), {}).items(): g.setdefault(x, v)
        s.life(); s.judge_creatives(s.ads); s.judge_creatives(s.assets)
    def sum(s, rows, dims):
        G = add(rows, dims)
        for (k, p), v in s.B.reach(dims).items():
            if k in G: G[k][p]['reach'] = v
        return G
    def finish(s, G):
        kind = {g['campaign']: g['goal'] for g in getattr(s, 'camps', [])}; out = []
        for g in G.values():
            if not (g[1]['cost'] or g[0]['cost'] or g[1]['impressions'] or g[0]['impressions'] or g[1]['conversions']): continue
            g['m'] = {p: metrics(g[p], s.ck) for p in (1, 0)}; g['goal'] = kind.get(g.get('campaign')) or goal(g, s.plat); out.append(g)
        return sorted(out, key=lambda g: (-g[1]['cost'], -g[1]['conversions'], -g[1]['impressions'], -g[0]['cost']))
    def name(s, n):
        n = str(n or ''); n = n[len(s.pre):] if s.pre and n.startswith(s.pre) else n; return re.sub(r'\s*//\s*', ' // ', n).strip(' /|')
    def sure(s, g, key='cpa'):
        """p-value that the rate behind this metric really moved."""
        a, b = g[1], g[0]; ck = s.ck
        if key == 'cpa': return rate_ratio_p(a['conversions'], a['cost'], b['conversions'], b['cost'], s.phi)
        if key == 'conversions': return rate_ratio_p(a['conversions'], 1, b['conversions'], 1, s.phi)
        if key == 'cvr': return rate_ratio_p(a['conversions'], a[ck], b['conversions'], b[ck], s.phi)
        if key == 'ctr': return rate_ratio_p(a[ck], a['impressions'], b[ck], b['impressions'], 4)          # clicks are far noisier than pure chance
        if key == 'cpc': return rate_ratio_p(a[ck], a['cost'], b[ck], b['cost'], 4)
        return 0.0 if max(a['impressions'], b['impressions']) > 5000 else 1.0
    def proof(s, g, key='cpa'):
        m = g['m']
        if m[1][key] is None and m[0][key] is None or not g[0]['cost'] or not g[1]['cost']: return '-'
        p = s.sure(g, key); return 'güçlü' if p < .05 else 'orta' if p < .2 else 'zayıf'
    def why(s, a, b):
        """Which part of the funnel moved the conversion cost: auction price, click rate or conversion rate."""
        if not all(x[k] for x in (a, b) for k in ('cpm', 'ctr', 'cvr')): return None
        L = {'cpm': math.log(a['cpm'] / b['cpm']), 'ctr': -math.log(a['ctr'] / b['ctr']), 'cvr': -math.log(a['cvr'] / b['cvr'])}; t = sum(L.values()); k = max(L, key=lambda k: L[k] * (1 if t > 0 else -1)); return k, L, t
    def life(s):
        """First day each creative was seen in the files."""
        first = {}; lo = None
        for r in s.adrows:
            if r.get('date') and A.num(r, 'impressions'):
                k = (r.get('campaign') or '', r.get('adgroup') or '', r.get('ad') or ''); d = r['date']; first[k] = min(first.get(k, d), d); lo = min(lo or d, d)
        for g in s.ads:
            d = A.parse_date(g['created']) if g.get('created') else None; f = first.get((g['campaign'], g['adgroup'], g['ad'])); g['age'] = None; g['age_min'] = False
            if d or f: g['age'] = (s.per[1] - (d or f)).days + 1; g['age_min'] = not d and f == lo
    def judge_creatives(s, L):
        """Label every creative against the others that chase the same goal, only as far as the sample allows."""
        for gl in {g['goal'] for g in L}:
            P = [g for g in L if g['goal'] == gl and g[1]['cost']]; key = GOALS[gl][1]
            if gl in ('satis', 'uygulama') and not sum(g[1]['conversions'] for g in P): key = 'cpc'
            for g in P:
                g['key'] = key; a = g['m'][1]; b = g['m'][0]; oth = [x for x in P if x is not g and not (captive(x['campaign']) ^ captive(g['campaign']))]; tc = sum(x[1]['cost'] for x in oth); D_ = {k: sum(x[1][k] for x in oth) for k in ('conversions', s.ck, 'impressions', 'lpv', 'v3s', 'v2s', 'v6s', 'thruplay')}
                bar = (s.a.hedef.get(s.plat) or div(tc, D_['conversions'])) if key == 'cpa' else div(tc, D_[s.ck]) if key == 'cpc' else div(tc * 1000, D_['impressions']); g['bar'] = bar; tag = 'Ortalama'
                if key == 'cpa' and bar:
                    lo, hi = cpa_ci(g[1]['cost'], g[1]['conversions'], s.phi, .9); tag = 'Güçlü' if hi and hi < bar else 'Zayıf' if lo and lo > bar * 1.05 else 'Ortalama' if g[1]['conversions'] >= 10 else 'Veri az'
                elif bar and a[key]:
                    big = g[1][s.ck] >= 100 if key == 'cpc' else g[1]['impressions'] >= 10000; tag = 'Veri az' if not big else 'Güçlü' if a[key] < bar * .8 else 'Zayıf' if a[key] > bar * 1.25 else 'Ortalama'
                drop = rel(a['ctr'], b['ctr']); fr = rel(a['frequency'], b['frequency'])
                if drop is not None and drop < -.2 and s.sure(g, 'ctr') < .05 and g[0]['impressions'] > 3000: g['tired'] = drop; tag = 'Zayıf, yoruluyor' if tag == 'Zayıf' else 'Yoruluyor'
                if not g[0]['cost'] and tag == 'Veri az': tag = 'Yeni, veri az'
                g['tag'] = tag; g['isnew'] = not g[0]['cost'] and (g.get('age') is None or g['age'] <= 7 * max(1, (s.per[1] - s.per[0]).days // 6))
                # weakest step against the other creatives
                av = {'hook': div(D_['v3s'] or D_['v2s'] or D_['v6s'], sum(x[1]['impressions'] for x in oth if x['m'][1]['hook'])), 'ctr': div(D_[s.ck], D_['impressions']), 'lpr': div(D_['lpv'], D_[s.ck]) if D_['lpv'] else None, 'cvr': div(D_['conversions'], D_[s.ck])}
                n = {'hook': g[1]['impressions'] >= 2000, 'ctr': g[1]['impressions'] >= 3000, 'lpr': g[1][s.ck] >= 100, 'cvr': gl == 'satis' and g[1][s.ck] * (av['cvr'] or 0) >= 5}
                R = {k: a[k] / av[k] for k in av if av[k] and a[k] is not None and n[k]}; g['weak'] = min(R, key=R.get) if R and min(R.values()) < .75 and tag != 'Güçlü' else None; g['weak'] = None if g['weak'] == 'ctr' and g.get('tired') else g['weak']; g['best'] = max(R, key=R.get) if R and max(R.values()) > 1.3 else None
        for g in L:
            if not g[1]['cost']: g['tag'] = 'Bu dönem yayında değil' if g[0]['cost'] else 'Harcama yok'
            g.setdefault('tag', 'Veri az'); g.setdefault('key', 'cpa')
WEAK = {'hook': 'İlk saniyede kaybediyor', 'ctr': 'Tıklatmıyor', 'lpr': 'Sayfa açılmadan kaybediyor', 'cvr': 'Tıklatıyor ama satmıyor'}
BEST = {'hook': 'açılışı güçlü', 'ctr': 'çok tıklatıyor', 'lpr': 'sayfaya iyi ulaşıyor', 'cvr': 'iyi satıyor'}

# ------------------------------------------------------------------ checklist: rules with evidence
def check(s, sev, where, what, proof, act): s.checks.append(dict(sev=sev, where=where, what=D.sfx(what), proof=D.sfx(proof), act=D.sfx(act)))
def checks(s):
    f = lambda v, k='tl': fmt(v, k, s.cur); T, P = s.T[1], s.T[0]; C = check
    if s.lost: C(s, 'Yüksek', NAMES[s.plat], 'Toplam hesaplanamadı', 'Dosyalarda harcama var ama seçilen iki döneme düşen kampanya satırı yok.', 'Tarih aralığını kontrol edin ya da kampanya raporunu ekleyin.'); return
    if not s.live: C(s, 'Bilgi', NAMES[s.plat], 'Bu dönemde yayın yok', 'Dosyalarda hiç satır yok.' if s.empty else 'İki dönemde de harcama sıfır.', 'Bilinçli bir duraklama mı, yanlış hesap mı, veri çekilemedi mi, doğrulayın.'); return
    if not T['cost']: C(s, 'Yüksek', NAMES[s.plat], 'Yayın durdu', 'Önceki dönem %s, bu dönem sıfır.' % f(P['cost']), 'Ödeme, onay ve kampanya durumunu kontrol edin.'); return
    tc, tv = T['cost'], T['conversions']
    for g in s.camps:
        m, q = g['m'][1], g['m'][0]; n = s.name(g['campaign']); sh = m['cost'] / tc
        if s.odd(g):
            C(s, 'Yüksek', n, 'Dönüşüm sayısı tıklamaya göre inandırıcı değil', '%s dönüşüm, %s tıklama.%s' % (f(m['conversions'], 'd1'), f(m['clicks'], 'n'), ' Dönüşümlerin %s\'i yalnız reklamı gören kişilerden.' % f(m['view'], 'p') if m['view'] else ''), 'Atıf ayarını (yalnız görme payı) ve olayın iki kez gönderilip gönderilmediğini kontrol edin. Çözülene kadar bu kampanyanın maliyetini kesin kabul etmeyin.')
        if g['goal'] in ('satis', 'uygulama'):
            if s.avg and not g[1]['conversions'] and m['cost'] > 3 * s.avg:
                C(s, 'Yüksek' if sh > .03 else 'Orta', n, 'Harcama var, dönüşüm yok' + (', önceki dönem de yoktu' if q['cost'] and not g[0]['conversions'] else ''), '%s harcandı; hesap ortalamasıyla yaklaşık %s dönüşüm beklenirdi.' % (f(m['cost']), f(m['cost'] / s.avg, 'n')), 'Kampanyanın amacını doğrulayın. Amaç satışsa durdurup bütçeyi çalışan kampanyaya verin.')
            r = rel(m['cpa'], q['cpa'])
            if r is not None and r > .25:
                p = s.sure(g); w = s.why(m, q); reason = ' Asıl neden: %s.' % {'cpm': 'gösterim pahalandı', 'ctr': 'tıklama oranı düştü', 'cvr': 'dönüşüm oranı düştü'}[w[0]] if w else ''
                ev = '%s\'den %s\'e (%s); dönüşüm %s\'den %s\'e.' % (f(q['cpa']), f(m['cpa']), change(m['cpa'], q['cpa']), f(q['conversions'], 'd1'), f(m['conversions'], 'd1'))
                if p < .2: C(s, 'Yüksek' if sh > .08 and p < .05 else 'Orta', n, 'Dönüşüm başı maliyet arttı', ev + reason, {'cvr': 'Açılış sayfasını, fiyatı ve ölçümü kontrol edin; reklam değil sayfa ya da talep sorunu olabilir.', 'ctr': 'Kreatifleri yenileyin.', 'cpm': 'Rekabeti, hedef kitle daralmasını ve teklif değişikliğini kontrol edin.'}.get(w[0] if w else '', 'Kampanya değişiklik geçmişine bakın.') + (' Marka aramasında talep düşüşünü Search Console ya da Trends ile ayırın.' if captive(g['campaign']) and s.plat == 'google' else ''))
                else: C(s, 'Bilgi', n, 'Yüzde büyük, veri az', ev, 'Bu farka göre işlem yapmayın; bir dönem daha izleyin.')
            if m['lost_b'] and m['lost_b'] > .15 and m['cpa'] and s.bar and m['cpa'] < s.bar and not captive(g['campaign']): C(s, 'Fırsat', n, 'Ucuz kampanya bütçe yüzünden gösterim kaçırıyor', 'Dönüşüm başı %s; gösterim payının %s\'i bütçeden kayıp.' % (f(m['cpa']), f(m['lost_b'], 'p')), 'Bütçeyi haftada %15-20 adımla artırın.')
        elif g['goal'] in ('trafik', 'etkilesim'):
            r = rel(m['cpc'], q['cpc'])
            if r is not None and r > .2 and s.sure(g, 'cpc') < .1: C(s, 'Orta', n, 'Tıklama maliyeti arttı', '%s\'den %s\'e (%s).' % (f(q['cpc']), f(m['cpc']), change(m['cpc'], q['cpc'])), 'Kreatif yorulması ve kitle daralması açısından bakın. Bu kampanya satış için değil trafik için optimize ediliyor.')
        r = rel(m['cost'], q['cost'])
        if r is not None and abs(r) > .3 and max(sh, q['cost'] / (P['cost'] or 1)) >= .05: C(s, 'Bilgi', n, 'Harcama belirgin %s' % ('arttı' if r > 0 else 'azaldı'), '%s\'den %s\'e (%s).' % (f(q['cost']), f(m['cost']), change(m['cost'], q['cost'])), 'Planlı bir değişiklik mi, doğrulayın.')
        if m['frequency'] and m['frequency'] > 4 and not captive(g['campaign']): C(s, 'Orta', n, 'Aynı kişiler reklamı çok görüyor', 'Kişi başı %s gösterim.' % f(m['frequency'], 'd2'), 'Yeni kreatif ekleyin ya da kitleyi genişletin.')
    V = sorted(s.camps, key=lambda g: -g[1]['conversions']); top = V[0]
    if tv >= 20 and len(s.camps) > 2 and top[1]['conversions'] / tv >= .7:
        rest = tc - top[1]['cost']; rv = tv - top[1]['conversions']
        C(s, 'Yüksek', s.name(top['campaign']), 'Dönüşümler tek kampanyaya bağlı', 'Dönüşümlerin %s\'i, harcamanın %s\'i. Bu kampanya dışında dönüşüm başı maliyet %s.' % (f(top[1]['conversions'] / tv, 'p'), f(top[1]['cost'] / tc, 'p'), f(div(rest, rv))), 'Ortalama maliyete bakarak karar vermeyin; bu kampanyayı ve diğerlerini ayrı okuyun.')
    ns = sum(g[1]['cost'] for g in s.camps if g['goal'] in ('trafik', 'erisim', 'video', 'etkilesim'))
    if s.plat != 'google' and ns / tc > .4 and any(g['goal'] == 'satis' for g in s.camps): C(s, 'Orta', NAMES[s.plat], 'Bütçenin çoğu satış için optimize edilmiyor', 'Harcamanın %s\'i trafik, erişim ya da izlenme amaçlı kampanyalarda.' % f(ns / tc, 'p'), 'Amaç satışsa bütçe payını satış kampanyalarına kaydırmayı iki haftalık testle deneyin.')
    r = rel(T['aov'], P['aov'])
    if r is not None and abs(r) > .15 and tv >= 20: C(s, 'Orta', NAMES[s.plat], 'Dönüşüm başı değer değişti', '%s\'den %s\'e (%s).' % (f(P['aov']), f(T['aov']), change(T['aov'], P['aov'])), 'Paket ya da ürün karışımı mı değişti, değer gönderimi mi bozuldu, satış verisiyle karşılaştırın.')
    r = rel(T['lpr'], P['lpr'])
    if T['lpr'] and (T['lpr'] < .6 or (r is not None and r < -.15)): C(s, 'Orta', NAMES[s.plat], 'Tıklamaların bir kısmı sayfaya ulaşmıyor', 'Sayfaya ulaşma oranı %s%s.' % (f(T['lpr'], 'p'), '; önceki dönem %s' % f(P['lpr'], 'p') if P['lpr'] else ''), 'Sayfa hızını telefonda, uygulama içinden ölçün.')
    z = [d for d, c, v in s.days if s.isdaily and s.per[0] <= d <= s.per[1] and s.avg and not v and c > 8 * s.avg]
    if z: C(s, 'Yüksek', NAMES[s.plat], 'Harcama olan günde hiç dönüşüm yok', ', '.join(d.strftime('%d.%m') for d in z), 'Ölçüm etiketini ve etkinlik kayıtlarını o günler için kontrol edin.')
    A_ = [g for g in s.ads if g[1]['cost']]; ac = sum(g[1]['cost'] for g in A_) or 1
    for g in A_:
        if g.get('tired') and g[1]['cost'] / ac > .05: C(s, 'Orta', 'Kreatif: ' + s.short(g), 'Kreatif yoruluyor', 'Tıklama oranı %s\'den %s\'e indi; harcama payı %s.' % (f(g['m'][0]['ctr'], 'p2'), f(g['m'][1]['ctr'], 'p2'), f(g[1]['cost'] / ac, 'p')), 'Yerine geçecek yeni fikri hazırlayın, sonra payını azaltın.')
        elif g['tag'] == 'Zayıf' and g[1]['cost'] / ac > .05: C(s, 'Orta', 'Kreatif: ' + s.short(g), 'Kreatif kesin pahalı', '%s %s; %s %s. Harcama payı %s.' % (MET[g['key']][0], f(g['m'][1][g['key']]) if g['m'][1][g['key']] else 'hesaplanamıyor, dönüşüm yok', s.barname(g), f(g['bar']), f(g[1]['cost'] / ac, 'p')), 'Kapatmayı ya da yenilemeyi değerlendirin.')
        elif g['tag'] == 'Güçlü' and g[1]['cost'] / ac < .25 and not captive(g['campaign']): C(s, 'Fırsat', 'Kreatif: ' + s.short(g), 'Kreatif kesin ucuz, payı düşük', '%s %s; %s %s. Harcama payı %s.' % (MET[g['key']][0], f(g['m'][1][g['key']]), s.barname(g), f(g['bar']), f(g[1]['cost'] / ac, 'p')), 'Yeni varyasyonlarını üretin, daha büyük sette deneyin.')
    if s.plat != 'google' and len(A_) > 2 and s.isdaily and not any(g.get('isnew') for g in A_): C(s, 'Bilgi', NAMES[s.plat], 'Bu dönem yeni kreatif yok', '%s kreatif yayında, hepsi önceki dönemden.' % f(len(A_), 'n'), 'Üretim takvimini kontrol edin.')
    for dim, nm, fix in (('network', 'Kanal', 'Performance Max hedefini, kanal kırılımını ve video öğelerini gözden geçirin.'), ('placement', 'Yerleşim', 'Bu yerleşimi kapatıp iki hafta toplam dönüşümü izleyin.')):
        L = s.level(dim) if any(dim in k for k in s.B.lv) else []; c1, v1 = sum(g[1]['cost'] for g in L), sum(g[1]['conversions'] for g in L)
        for g in L:
            lo = cpa_ci(g[1]['cost'], g[1]['conversions'], max(1.15, s.phi), .95)[0] if v1 else None
            if lo and lo > 1.3 * c1 / v1 and g[1]['cost'] > .05 * c1: C(s, 'Orta', '%s: %s' % (nm, D.tr(g[dim]) or g[dim]), 'Ortalamadan kesin pahalı', '%s harcandı, %s; bu tablonun ortalaması %s.' % (f(g[1]['cost']), 'dönüşüm başı %s' % f(g['m'][1]['cpa']) if g[1]['conversions'] else 'dönüşüm yok', f(c1 / v1)), fix)
    w = [g for g in s.level('search_term') if not g[1]['conversions'] and s.avg and g[1]['cost'] > 2 * s.avg]
    if w: C(s, 'Orta', 'Arama terimleri', 'Dönüşüm getirmeyen pahalı aramalar', '%s arama toplam %s harcadı: %s.' % (f(len(w), 'n'), f(sum(g[1]['cost'] for g in w)), ', '.join('"%s"' % g['search_term'] for g in w[:4])), 'Alakasız olanları negatif listeye ekleyin.')
    order = {'Yüksek': 0, 'Orta': 1, 'Fırsat': 2, 'Bilgi': 3}; s.checks.sort(key=lambda c: order[c['sev']])
def level(s, dim):
    if dim not in s.__dict__.setdefault('_lv', {}):
        dims = [dim] if isinstance(dim, str) else list(dim); s._lv[dim] = s.finish(add([r for r in s.B.rows([d for d in dims if d in KEYS], ('campaign', 'adgroup')) if r.get(dims[0])], dims))
        for g in s._lv[dim]: g['goal'] = 'satis'
    return s._lv[dim]
def barname(s, g): return 'hedef' if g['key'] == 'cpa' and s.a.hedef.get(s.plat) else 'benzerleri'
def short(s, g, k=46):
    n = str(g.get('ad') or g.get('asset') or '?'); n = n[len(s.pre):] if s.pre and n.startswith(s.pre) else n; n = n if len(n) <= k else n[:k - 1] + '…'
    if not hasattr(s, '_dup'): s._dup = {x for x, c in Counter(y for L in (s.ads, s.assets) for y in (z.get('ad') or z.get('asset') for z in L)).items() if c > 1}
    return n + ' (%s)' % g['adgroup'] if (g.get('ad') or g.get('asset')) in s._dup and g.get('adgroup') and k < 200 else n
Platform.level, Platform.short, Platform.run_checks, Platform.barname = level, short, checks, barname

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    for p in NAMES: ap.add_argument('--' + p, nargs='+', metavar='KLASOR', help='%s files or folder' % NAMES[p])
    ap.add_argument('--out', default='rapor'); ap.add_argument('--urun', default='', help='product or brand name for the title')
    ap.add_argument('--donem', default='hafta', help='hafta (last full Monday-Sunday week, default), ay (last full month) or a number of days'); ap.add_argument('--start', help='first day, YYYY-MM-DD'); ap.add_argument('--end', help='last day')
    ap.add_argument('--kiyas', default='onceki', choices=['onceki', 'yil'], help='compare with the period before, or the same weeks last year'); ap.add_argument('--donem-adi', default='', help='period label when the files have no dates')
    ap.add_argument('--hedef', action='append', default=[], metavar='PLATFORM=TL', help='allowed cost per conversion, e.g. meta=250'); ap.add_argument('--tanim', action='append', default=[], metavar='PLATFORM=METIN', help='what counts as a conversion'); ap.add_argument('--atla', action='append', default=[], metavar='PLATFORM=SEBEP', help='platform without data and why')
    ap.add_argument('--currency', default=''); ap.add_argument('--decimal', choices=['.', ',']); ap.add_argument('--map', action='append', default=[], metavar='FIELD=HEADER'); ap.add_argument('--gorseller', help='folder of creative images; file name = ad name or ad id'); ap.add_argument('--ust', type=int, default=25, help='rows per table in rapor.md')
    a = ap.parse_args(); kv = lambda L: dict(x.split('=', 1) for x in L); a.tanim, a.atla = kv(a.tanim), kv(a.atla); a.hedef = {k: float(v.replace(',', '.')) for k, v in kv(a.hedef).items()}
    tabs = {p: read(getattr(a, p), p, a) for p in NAMES if getattr(a, p)}
    if not tabs: ap.error('--google, --meta veya --tiktok ile en az bir klasör verin')
    last = [r['_end'] for L in tabs.values() for t in L for r in t.rows if r.get('_end')]; a.dated = bool(last)
    per = periods(max(last), a) if last else (date(2000, 1, 3), date(2000, 1, 9), date(1999, 12, 27), date(2000, 1, 2))
    a.now, a.then = (span(per[0], per[1]), span(per[2], per[3])) if last else (a.donem_adi or 'bu dönem', 'önceki dönem')
    P = []
    for p, L in tabs.items(): D.prepare(p); P.append(Platform(p, L, per, a)); P[-1].run_checks()
    import perf_out; perf_out.write(P, per, a)
if __name__ == '__main__': main()
