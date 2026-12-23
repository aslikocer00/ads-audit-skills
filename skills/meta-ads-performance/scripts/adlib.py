"""adlib - shared core for the ad audit skills. Python 3.9+, standard library only.

Reads messy ad-platform exports (EN/TR headers, UTF-16, 1.234,56 numbers, xlsx, total rows)
and provides the statistics the audits rely on. Nothing here talks to the network.
"""
import csv, io, json, math, os, re, sys, unicodedata, zipfile
from collections import defaultdict, Counter
from datetime import date, datetime, timedelta
from xml.etree import ElementTree as ET

# ------------------------------------------------------------------ text helpers
_TR = str.maketrans({'İ': 'i', 'I': 'i', 'ı': 'i', 'Ş': 's', 'ş': 's', 'Ğ': 'g', 'ğ': 'g', 'Ü': 'u', 'ü': 'u',
                     'Ö': 'o', 'ö': 'o', 'Ç': 'c', 'ç': 'c', 'Â': 'a', 'â': 'a', 'î': 'i', 'û': 'u'})

def fold(s):
    """Case- and diacritic-insensitive key. Treats Turkish I/i forms as one letter."""
    s = str(s or '').translate(_TR).lower()
    return ''.join(c for c in unicodedata.normalize('NFKD', s) if not unicodedata.combining(c))

def header_key(h):
    h = fold(h)
    keep = {'all': 'all', 'tumu': 'all', 'hepsi': 'all', 'budget': 'budget', 'butce': 'budget', 'rank': 'rank', 'siralama': 'rank', 'sira': 'rank',
            'destination': 'destination', 'hedef': 'destination'}
    tag = next((keep[m.strip()] for m in re.findall(r'\(([^)]*)\)', h) if m.strip() in keep), '')
    h = re.sub(r'\([^)]*\)', ' ', h)
    h = re.sub(r'[^a-z0-9%]+', ' ', h).strip()
    h = re.sub(r'^(metrics|segments) ', '', h)
    return h + (' ' + tag if tag and not h.endswith(' ' + tag) else '')

# canonical name -> header keys, in priority order (first one that holds data wins)
ALIASES = {
    'date': ['date', 'day', 'gun', 'tarih', 'date start', 'reporting starts', 'by day', 'stat time day', 'raporlama baslangici'],
    'campaign': ['campaign name', 'campaign', 'kampanya adi', 'kampanya'],
    'adgroup': ['ad group name', 'ad group', 'ad set name', 'adset name', 'adgroup name', 'asset group name', 'reklam grubu adi',
                'reklam grubu', 'reklam seti adi', 'reklam seti'],
    'ad': ['ad name', 'reklam adi', 'ad group ad ad id', 'ad id', 'reklam kimligi', 'ad'],
    'search_term': ['search term', 'search term view search term', 'campaign search term view search term', 'arama terimi'],
    'keyword': ['keyword', 'search keyword', 'ad group criterion keyword text', 'keyword text', 'anahtar kelime', 'arama anahtar kelimesi'],
    'match_type': ['match type', 'search term match type', 'keyword match type', 'ad group criterion keyword match type', 'esleme turu', 'eslesme turu', 'arama terimi esleme turu', 'arama anahtar kelimesi esleme turu',
                   'search keyword match type'],
    'match_source': ['search term match source', 'match source'],
    'channel_type': ['campaign advertising channel type', 'campaign type', 'kampanya turu'],
    'bid_strategy': ['campaign bidding strategy type', 'bid strategy type', 'bid strategy', 'bidding strategy type', 'teklif stratejisi turu'],
    'network': ['ad network type', 'network', 'channel', 'ag', 'network with search partners', 'kanal', 'reklam agi'],
    'device': ['device', 'impression device', 'device platform', 'cihaz', 'operating system', 'isletim sistemi'],
    'country': ['country', 'country territory', 'ulke', 'geographic view country criterion id'],
    'region': ['region', 'geo target region', 'bolge', 'province', 'city'],
    'location_type': ['geographic view location type', 'location type'],
    'hour': ['hour', 'start hour', 'baslangic saati', 'hour of the day', 'hour of day', 'saat', 'gunun saati', 'time of day', 'hourly stats aggregated by advertiser time zone', 'time of day ad account time zone'],
    'dow': ['day of week', 'day of the week', 'haftanin gunu'],
    'age': ['age', 'age range', 'yas', 'yas araligi', 'ad group criterion age range type'],
    'gender': ['gender', 'cinsiyet', 'ad group criterion gender type'],
    'placement': ['placement', 'platform position', 'yerlesim', 'reklam alani'],
    'platform': ['publisher platform', 'platform', 'placement type', 'yerlesim turu', 'reklam alani turu'],
    'customer_type': ['audience segments', 'audience segment', 'new versus returning customers', 'user segment'],
    'impressions': ['impressions', 'impr', 'gosterimler', 'gosterim sayisi', 'gosterim', 'gost', 'gostr'],
    'link_clicks': ['link clicks', 'inline link clicks', 'inline link click', 'outbound clicks', 'baglanti tiklamalari', 'clicks destination', 'destination clicks'],
    'clicks': ['clicks', 'tiklamalar', 'tiklama sayisi', 'tiklama', 'interactions', 'clicks all', 'tiklamalar all'],
    'cost': ['cost', 'cost micros', 'amount spent', 'spend', 'maliyet', 'harcanan tutar', 'harcama', 'total cost'],
    'conversions': ['purchases', 'website purchases', 'purchase', 'purchases website', 'complete payment', 'total purchase', 'conversions', 'alisverisler', 'satin almalar',
                    'donusumler', 'donusum sayisi', 'donusum', 'results', 'sonuclar', 'sonuc sayisi', 'conversion', 'leads', 'orders', 'siparisler'],
    'conv_value': ['purchases conversion value', 'website purchases conversion value', 'conversions value', 'conv value', 'conversion value',
                   'total conv value', 'total purchase value', 'total complete payment value', 'total complete payment rate',
                   'donusum degeri', 'dons degeri', 'donusum deg', 'alisveris donusum degeri', 'satin alma donusum degeri', 'alisverislerin donusum degeri', 'gross revenue', 'gmv', 'revenue'],
    'all_conv': ['all conversions', 'all conv', 'tum donusumler'],
    'reach': ['reach', 'erisim'],
    'frequency': ['frequency', 'siklik'],
    'lpv': ['landing page views', 'website landing page views', 'landing page view', 'acilis sayfasi goruntulemeleri', 'page views', 'total landing page view'],
    'atc': ['adds to cart', 'website adds to cart', 'add to cart', 'web event add to cart', 'total add to cart', 'sepete eklemeler', 'total adds to cart'],
    'ic': ['checkouts initiated', 'website checkouts initiated', 'initiate checkout', 'total initiate checkout', 'odeme baslatma islemleri',
           'baslatilan odemeler', 'total checkouts initiated'],
    'view_conv': ['1 day view', '1d view', 'purchases 1 day view', 'view through conversions', 'vta conversions', 'vta conversion', 'vta complete payment', 'vta purchase', 'view through conv'],
    'click_conv': ['7 day click', '7d click', 'purchases 7 day click', 'cta conversions', 'cta conversion', 'cta purchase'],
    'engage_conv': ['1 day engage through', '1 day engaged view', '1d ev', '1 day engage', 'evta conversions', 'engaged view through conversions'],
    'plays': ['video plays', 'video views', 'video play actions', 'video oynatmalari', 'video goruntulemeleri'],
    'v2s': ['2 second video views', 'video watched 2s', 'video continuous 2 sec watched actions', '2 second continuous video plays', '2 saniyelik video goruntulemeleri'],
    'v3s': ['3 second video plays', '3 second video views', 'video view', '3 saniyelik video oynatma', '3 saniyelik video oynatmalari'],
    'v6s': ['6 second video views', 'video watched 6s', '6 second focused views', '6 saniyelik video goruntulemeleri'],
    'thruplay': ['thruplays', 'thruplay', 'video thruplay watched actions'],
    'p25': ['video plays at 25%', 'video views at 25%', 'video views p25'],
    'p50': ['video plays at 50%', 'video views at 50%', 'video views p50'],
    'p75': ['video plays at 75%', 'video views at 75%', 'video views p75'],
    'p100': ['video plays at 100%', 'video views at 100%', 'video views p100', '100% video views'],
    'avg_watch': ['video average play time', 'average play time per video view', 'average watch time per video view', 'average video play',
                  'average play time per user'],
    'is_share': ['search impression share', 'arama agi gosterim payi', 'search impr share', 'arama ag gosterim payi', 'arama gosterim payi', 'arama gp', 'arama agi gp'],
    'is_lost_budget': ['search budget lost impression share', 'search lost is budget', 'search lost impression share budget', 'arama agi kayip gosterim payi budget', 'arama kayip gosterim payi budget', 'arama agi kayip gp budget', 'arama kayip gp budget'],
    'is_lost_rank': ['search rank lost impression share', 'search lost is rank', 'search lost impression share rank', 'arama agi kayip gosterim payi rank', 'arama kayip gosterim payi rank', 'arama agi kayip gp rank', 'arama kayip gp rank'],
    'qs': ['quality score', 'ad group criterion quality info quality score', 'kalite puani'],
    'qs_ctr': ['ad group criterion quality info search predicted ctr', 'exp ctr', 'expected ctr', 'expected click through rate', 'beklenen tiklama orani', 'beklenen to'],
    'qs_ad': ['ad group criterion quality info creative quality score', 'ad relevance', 'reklam alaka duzeyi', 'reklam alakasi'],
    'qs_lp': ['ad group criterion quality info post click quality score', 'landing page exp', 'landing page experience', 'acilis sayfasi deneyimi', 'acilis sayfasi den'],
    'ad_strength': ['ad group ad ad strength', 'ad strength', 'asset group ad strength'],
    'budget': ['campaign budget amount micros', 'budget', 'daily budget', 'ad set budget', 'campaign budget', 'butce'],
    'target_cpa': ['campaign target cpa target cpa micros', 'campaign maximize conversions target cpa micros', 'target cpa', 'hedef ebm', 'cost cap', 'bid'],
    'target_roas': ['campaign target roas target roas', 'campaign maximize conversion value target roas', 'target roas', 'roi target', 'target roi'],
    'product': ['product item id', 'item id', 'product id', 'shopping product item id', 'urun kimligi', 'sku'],
    'product_title': ['product title', 'title', 'shopping product title', 'urun basligi', 'product name'],
    'status': ['campaign status', 'status', 'delivery', 'ad delivery', 'ad set delivery', 'delivery status', 'primary status', 'durum', 'yayin'],
    'body': ['body', 'primary text', 'text', 'ad text', 'caption', 'birincil metin'],
    'headline': ['headline', 'baslik'],
    'url': ['landing page', 'website url', 'final url', 'expanded landing page view expanded final url', 'acilis sayfasi', 'nihai url', 'web sitesi url', 'web sitesi url si', 'link'],
    'created': ['created time', 'date created', 'ad created', 'launch date', 'create time', 'olusturulma tarihi'],
    'identity': ['identity type', 'ad type', 'spark ads', 'creative type', 'ad format', 'format'],
    'change_time': ['change event change date time', 'date time', 'change date time', 'tarih ve saat'],
    'changed': ['change event changed fields', 'changes', 'activity', 'activity details', 'degisiklikler'],
    'change_type': ['change event change resource type', 'item changed', 'change type'],
    'user': ['change event user email', 'user', 'changed by', 'kullanici'],
    'lag_bucket': ['conversion lag bucket', 'days to conversion'],
    'action_name': ['conversion action name', 'conversion action', 'donusum islemi', 'donusum islemi adi'],
    'new_customers': ['new customers', 'first time customers', 'yeni musteriler', 'new customer orders'],
    'backend_orders': ['backend orders', 'store orders', 'shop orders'],
    'backend_revenue': ['backend revenue', 'store revenue', 'net sales', 'net revenue', 'total sales'],
}
MICROS = re.compile(r'micros$')
TEXT_FIELDS = {'date', 'campaign', 'adgroup', 'ad', 'search_term', 'keyword', 'match_type', 'match_source', 'channel_type', 'bid_strategy',
               'network', 'device', 'country', 'region', 'location_type', 'hour', 'dow', 'age', 'gender', 'placement', 'platform',
               'customer_type', 'qs_ctr', 'qs_ad', 'qs_lp', 'ad_strength', 'product', 'product_title', 'status', 'body', 'headline', 'url',
               'created', 'identity', 'change_time', 'changed', 'change_type', 'user', 'lag_bucket', 'action_name'}
# Turkish interface values -> the English codes the checks look for
_VALUES = {'match_type': (('tam esleme', 'EXACT'), ('sirali esleme', 'PHRASE'), ('genis esleme', 'BROAD')),
           'channel_type': (('performans maksimum', 'PERFORMANCE_MAX'), ('maksimum performans', 'PERFORMANCE_MAX'), ('alisveris', 'SHOPPING'), ('uygulama', 'APP'), ('goruntulu', 'DISPLAY'), ('talep', 'DEMAND_GEN'), ('arama', 'SEARCH')),
           'network': (('arama', 'Google Search'), ('goruntulu', 'Display'), ('alisveris', 'Shopping'), ('kesfet', 'Discover'))}
_VALUES.update({k: (('altinda', 'BELOW_AVERAGE'), ('ustunde', 'ABOVE_AVERAGE'), ('ortalama', 'AVERAGE')) for k in ('qs_ctr', 'qs_ad', 'qs_lp')})
def _english(field, value):
    f = fold(value); return next((e for t, e in _VALUES[field] if t in f), value)

_LOOKUP = {}
for _c, _ks in ALIASES.items():
    for _i, _k in enumerate(_ks):
        _LOOKUP.setdefault(_k, []).append((_c, _i))

# ------------------------------------------------------------------ file reading
def _read_xlsx(path):
    ns = {'m': 'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}
    with zipfile.ZipFile(path) as z:
        if sum(i.file_size for i in z.infolist()) > 800_000_000:
            raise ValueError('workbook too large; export CSV instead')
        shared = []
        if 'xl/sharedStrings.xml' in z.namelist():
            for si in ET.fromstring(z.read('xl/sharedStrings.xml')).findall('m:si', ns):
                shared.append(''.join(t.text or '' for t in si.iter('{%s}t' % ns['m'])))
        sheets = sorted(n for n in z.namelist() if re.match(r'xl/worksheets/sheet\d+\.xml$', n))
        best = []
        for sh in sheets:
            rows = []
            for r in ET.fromstring(z.read(sh)).iter('{%s}row' % ns['m']):
                cells = {}
                for c in r.findall('m:c', ns):
                    ref = re.match(r'[A-Z]+', c.get('r', 'A'))
                    col = 0
                    for ch in (ref.group(0) if ref else 'A'):
                        col = col * 26 + ord(ch) - 64
                    v, t = c.find('m:v', ns), c.get('t')
                    if t == 's' and v is not None: val = shared[int(v.text)]
                    elif t == 'inlineStr': val = ''.join(x.text or '' for x in c.iter('{%s}t' % ns['m']))
                    else: val = v.text if v is not None else ''
                    cells[col - 1] = val or ''
                rows.append([cells.get(i, '') for i in range(max(cells) + 1)] if cells else [])
            if len(rows) > len(best): best = rows
    return best, True

def _read_text(path):
    raw = open(path, 'rb').read()
    if raw[:2] in (b'\xff\xfe', b'\xfe\xff'): txt = raw.decode('utf-16')
    elif raw[:400].count(b'\x00') > 50: txt = raw.decode('utf-16-le', 'replace')
    else:
        try: txt = raw.decode('utf-8-sig')
        except UnicodeDecodeError: txt = raw.decode('cp1254', 'replace')
    head = [l for l in txt.splitlines()[:25] if l.strip()]
    delim = max('\t;,', key=lambda d: max((l.count(d) for l in head), default=0) * (1.01 if d != ',' else 1))
    csv.field_size_limit(10_000_000)
    return list(csv.reader(io.StringIO(txt), delimiter=delim)), delim == ';'

def _flat(o, pre=''):
    """Flatten one API row. Handles Google (nested, camelCase), Meta (actions as lists) and TikTok (dimensions/metrics)."""
    out = {}
    for k, v in o.items():
        k = re.sub(r'(?<=[a-z0-9])(?=[A-Z])', '_', str(k)).lower()
        if k in ('dimensions', 'metrics', 'segments') and isinstance(v, dict): out.update(_flat(v)); continue
        key = pre + k
        if isinstance(v, dict): out.update(_flat(v, key + '.'))
        elif isinstance(v, list) and v and isinstance(v[0], dict) and 'action_type' in v[0]: out.update(_actions(key, v))
        elif isinstance(v, list): out[key] = ', '.join(map(str, v)) if not v or not isinstance(v[0], dict) else json.dumps(v)
        else: out[key] = v
    return out

# Meta reports the same purchase under several action types: take ONE, never the sum
_ACT = {'Purchases': ('omni_purchase', 'purchase', 'offsite_conversion.fb_pixel_purchase'), 'Landing page views': ('omni_landing_page_view', 'landing_page_view'),
        'Adds to cart': ('omni_add_to_cart', 'add_to_cart', 'offsite_conversion.fb_pixel_add_to_cart'), 'Checkouts initiated': ('omni_initiated_checkout', 'initiate_checkout', 'offsite_conversion.fb_pixel_initiate_checkout'),
        'Link clicks': ('link_click',), 'Leads': ('lead', 'offsite_conversion.fb_pixel_lead', 'onsite_conversion.lead_grouped'), '3-second video plays': ('video_view',)}
def _actions(key, lst):
    d = {a.get('action_type'): a for a in lst}; out = {}
    if key in ('actions', 'action_values', 'conversions'):
        for name, types in _ACT.items():
            hit = next((d[t] for t in types if t in d), None)
            if hit is None or (key == 'action_values' and name != 'Purchases'): continue
            out[name + (' conversion value' if key == 'action_values' else '')] = hit.get('value')
            if key == 'actions' and name == 'Purchases':
                for w, n in (('1d_view', '1-day view'), ('7d_click', '7-day click'), ('1d_ev', '1-day engage-through')):
                    if w in hit: out[n] = hit[w]
        for t, a in d.items(): out.setdefault('action:' + str(t), a.get('value')) if key != 'action_values' else None
    else: out[key] = lst[0].get('value')
    return out

def _read_json(path):
    txt = open(path, encoding='utf-8-sig').read().strip()
    try: o = json.loads(txt)
    except ValueError: o = [json.loads(l) for l in txt.splitlines() if l.strip()]
    def rows(x):
        if isinstance(x, list):
            if x and all(isinstance(i, dict) and isinstance(i.get('results'), list) for i in x): return [r for i in x for r in i['results']]   # Google searchStream chunks
            return [r for r in x if isinstance(r, dict)]
        if isinstance(x, dict):
            for k in ('results', 'data', 'list', 'rows', 'campaigns', 'ads'):
                if k in x and isinstance(x[k], (list, dict)):
                    r = rows(x[k])
                    if r: return r
            return [x] if any(not isinstance(v, (dict, list)) for v in x.values()) else []
        return []
    R = [_flat(r) for r in rows(o)]; H = list(dict.fromkeys(k for r in R for k in r))
    return [H] + [['' if r.get(h) is None else str(r[h]) for h in H] for r in R], False

def _decimal_vote(cells):
    dot = com = amb = 0
    for s in cells:
        s = re.sub(r'[^\d.,]', '', s)
        d, c = s.count('.'), s.count(',')
        if d and c:
            if s.rfind('.') > s.rfind(','): dot += 3
            else: com += 3
        elif d > 1: com += 1
        elif c > 1: dot += 1
        elif d == 1 or c == 1:
            sep = '.' if d else ','
            a, b = s.split(sep)
            if len(b) != 3 or a in ('', '0') or len(a) > 3:
                if sep == '.': dot += 1
                else: com += 1
            else: amb += 1
    return dot, com, amb

def parse_num(s, dec='.'):
    if isinstance(s, (int, float)): return float(s)
    s = str(s or '').strip()
    if not s or s in ('--', '-', '—', 'N/A', 'n/a', 'null', 'None'): return None
    pct = '%' in s
    neg = s.startswith('-') or (s.startswith('(') and s.endswith(')'))
    if re.fullmatch(r'-?\d+(\.\d+)?[eE][+-]?\d+', s): return float(s)
    s = re.sub(r'[^\d.,]', '', s)
    if not s: return None
    s = s.replace('.', '').replace(',', '.') if dec == ',' else s.replace(',', '')
    try: v = float(s)
    except ValueError: return None
    return (-v if neg else v) / (100 if pct else 1)

def parse_date(s, dayfirst=True):
    s = str(s or '').strip()
    m = re.match(r'(\d{4})[-/.](\d{1,2})[-/.](\d{1,2})', s)
    try:
        if m: return date(int(m[1]), int(m[2]), int(m[3]))
        if re.fullmatch(r'\d{8}', s): return date(int(s[:4]), int(s[4:6]), int(s[6:]))
        m = re.match(r'(\d{1,2})[-/.](\d{1,2})[-/.](\d{4})', s)
        if m:
            a, b = int(m[1]), int(m[2])
            return date(int(m[3]), b, a) if dayfirst else date(int(m[3]), a, b)
        if re.fullmatch(r'\d{5}(\.0+)?', s): return date(1899, 12, 30) + timedelta(days=int(float(s)))
        for f in ('%b %d, %Y', '%d %b %Y', '%B %d, %Y'):
            try: return datetime.strptime(s, f).date()
            except ValueError: pass
    except ValueError: pass
    return None

_WD = (('mon', 'pazartesi', 'pzt'), ('tue', 'sali', 'sal'), ('wed', 'carsamba', 'car'), ('thu', 'persembe', 'per'), ('fri', 'cuma', 'cum'), ('sat', 'cumartesi', 'cmt'), ('sun', 'pazar', 'paz'))
def weekday(s):
    """0 = Monday. Accepts Monday, MONDAY, Mon, Pazartesi, Pzt."""
    f = fold(s).strip()
    if not f or f[0].isdigit(): return None
    for i, (en, tr, ab) in enumerate(_WD):
        if f in (tr, ab, en) or (f.startswith(en) and f.endswith('day')): return i
    return None

class Table:
    def __init__(self, path, overrides=None, decimal=None):
        self.path, self.warnings, self.mapping, self.currency = path, [], {}, None
        ext = os.path.splitext(path)[1].lower(); is_xlsx = ext in ('.xlsx', '.xlsm', '.json', '.jsonl')     # formats that always use a decimal point
        rows, semicolon = _read_json(path) if ext in ('.json', '.jsonl') else _read_xlsx(path) if is_xlsx else _read_text(path)
        overrides = {k: header_key(v) for k, v in (overrides or {}).items()}
        hi, best = None, 0
        for i, r in enumerate(rows[:25]):
            hit = sum(1 for h in r if header_key(h) in _LOOKUP or header_key(h) in overrides.values())
            if hit > best and hit >= 2: hi, best = i, hit
        self.rows = []
        if hi is None:
            self.warnings.append('no recognisable header row'); return
        hdr, body = rows[hi], [r for r in rows[hi + 1:] if any(str(c).strip() for c in r)]
        keys = [header_key(h) for h in hdr]
        cand = defaultdict(list)
        for j, k in enumerate(keys):
            for c, pr in _LOOKUP.get(k, []): cand[c].append((pr, j))
        for c, k in overrides.items():
            if k in keys: cand[c] = [(-1, keys.index(k))]
            else: self.warnings.append('override for %s: column not found' % c)
        cols, used = {}, set()
        for c, lst in cand.items():
            for pr, j in sorted(lst):
                if j in used and c not in overrides: continue
                blank = ('', '--', '-') if c in TEXT_FIELDS or c in overrides or len(lst) == 1 else ('', '--', '-', '0', '0.0', '0.00', '0,00', '0%')
                if sum(j < len(r) and str(r[j]).strip() not in blank for r in body[:5000]) >= min(2, len(body)):       # an all-zero "Purchases" must not hide a filled "Results"
                    cols[c] = j; used.add(j); self.mapping[c] = hdr[j]; break
            if c not in cols and lst:                                                         # everything is zero: keep the best match so zeros stay visible
                j = next((j for _, j in sorted(lst) if j not in used), None)
                if j is not None and any(j < len(r) and str(r[j]).strip() for r in body[:5000]): cols[c] = j; used.add(j); self.mapping[c] = hdr[j]
        if 'date' in cols and 'dow' not in cols:                    # Google's "Day & hour" card writes weekday names under "Day"
            v = [str(r[cols['date']]) for r in body[:200] if cols['date'] < len(r)]
            if v and sum(weekday(x) is not None for x in v) > .8 * len(v): cols['dow'] = cols.pop('date'); self.mapping['dow'] = self.mapping.pop('date')
        for h in hdr:
            m = re.search(r'\((TRY|TL|USD|EUR|GBP|[A-Z]{3})\)', str(h))
            if m: self.currency = 'TRY' if m[1] == 'TL' else m[1]
        num = {c: j for c, j in cols.items() if c not in TEXT_FIELDS}
        if decimal: dec = decimal
        elif is_xlsx: dec = '.'
        else:
            sample = [str(r[j]) for r in body[:4000] for j in num.values() if j < len(r)]
            d, c, amb = _decimal_vote(sample)
            dec = ',' if c > d or (c == d == 0 and semicolon) else '.'
            if amb and not (c or d): self.warnings.append('decimal separator is ambiguous; assumed "%s". Re-run with --decimal if totals look wrong by 1000x' % dec)
            if c and d and min(c, d) / max(c, d) > .2: self.warnings.append('mixed decimal separators in file')
        self.decimal = dec
        dayfirst = True
        if 'date' in cols:
            f = [re.match(r'(\d{1,2})[-/.](\d{1,2})[-/.]\d{4}', str(r[cols['date']])) for r in body[:3000] if cols['date'] < len(r)]
            f = [m for m in f if m]
            if any(int(m[2]) > 12 for m in f): dayfirst = False
            elif f and not any(int(m[1]) > 12 for m in f): self.warnings.append('day/month order is ambiguous; assumed day first')
        dims = [c for c in cols if c in TEXT_FIELDS]
        for r in body:
            get = lambda c: str(r[cols[c]]).strip() if cols[c] < len(r) else ''
            first = fold(r[0]) if r else ''
            if re.match(r'(total|toplam|grand total)\b', first) or (dims and any(re.match(r'(total|toplam)\s*[:-]', fold(get(c))) for c in dims[:4])): continue
            row = {c: _english(c, get(c)) if c in _VALUES else get(c) for c in dims}
            if dims and not any(row.values()): continue
            ent = [c for c in ('campaign', 'adgroup', 'ad', 'search_term', 'keyword') if c in cols]
            if ent and not any(row[c] for c in ent): continue          # Meta and TikTok totals: names blank, dates filled
            for c, j in num.items():
                v = parse_num(r[j], dec) if j < len(r) else None
                if v is not None and MICROS.search(header_key(hdr[j])): v /= 1e6
                row[c] = v
            if 'date' in row:
                row['date'] = parse_date(row['date'], dayfirst)
                if row['date'] is None: continue
            self.rows.append(row)
        self.cols = set(cols)
        if not self.rows: self.warnings.append('header found but no data rows')
    def has(self, *c): return all(x in getattr(self, 'cols', ()) for x in c)

def num(r, c): return r.get(c) or 0.0

def group(rows, keys, sums=('impressions', 'clicks', 'link_clicks', 'cost', 'conversions', 'conv_value')):
    out = {}
    for r in rows:
        k = tuple(r.get(x) for x in keys)
        g = out.get(k)
        if g is None: g = out[k] = dict(zip(keys, k), **{s: 0.0 for s in sums}, n=0)
        for s in sums: g[s] += r.get(s) or 0.0
        g['n'] += 1
    return list(out.values())

# ------------------------------------------------------------------ statistics
def gammainc(a, x):
    """Regularised lower incomplete gamma P(a, x)."""
    if x <= 0: return 0.0
    if a <= 0: return 1.0
    lg = math.lgamma(a)
    if x < a + 1:
        t = s = 1 / a; n = a
        for _ in range(2000):
            n += 1; t *= x / n; s += t
            if abs(t) < abs(s) * 1e-13: break
        return min(1.0, s * math.exp(-x + a * math.log(x) - lg))
    b = x + 1 - a; c = 1e300; d = 1 / b; h = d
    for i in range(1, 2000):
        an = -i * (i - a); b += 2
        d = an * d + b; d = 1e-300 if abs(d) < 1e-300 else d
        c = b + an / c; c = 1e-300 if abs(c) < 1e-300 else c
        d = 1 / d; dl = d * c; h *= dl
        if abs(dl - 1) < 1e-13: break
    return max(0.0, 1 - math.exp(-x + a * math.log(x) - lg) * h)

def gamma_q(p, a):
    """Quantile of Gamma(shape=a, rate=1)."""
    lo, hi = 0.0, max(10.0, a * 4 + 20)
    while gammainc(a, hi) < p: hi *= 2
    for _ in range(80):
        m = (lo + hi) / 2
        if gammainc(a, m) < p: lo = m
        else: hi = m
    return (lo + hi) / 2

def norm_cdf(z): return .5 * math.erfc(-z / math.sqrt(2))

def poisson_ci(c, level=.9):
    t = (1 - level) / 2
    return (gamma_q(t, c) if c > 0 else 0.0), gamma_q(1 - t, c + 1)

def cpa_ci(cost, conv, phi=1.0, level=.9):
    """CPA interval; upper bound is None when conversions could plausibly be ~0."""
    lo, hi = poisson_ci(conv / phi, level)
    return (cost / (hi * phi) if hi else None), (cost / (lo * phi) if lo > 0 else None)

def rate_ratio_p(c1, e1, c2, e2, phi=1.0):
    """Two-sided p-value that two Poisson rates c/e are equal (log-rate normal approximation, overdispersion adjusted)."""
    if min(e1, e2) <= 0: return 1.0
    a, b = c1 / phi + .5, c2 / phi + .5
    z = (math.log(a / (e1 / phi)) - math.log(b / (e2 / phi))) / math.sqrt(1 / a + 1 / b)
    return 2 * (1 - norm_cdf(abs(z)))

def dispersion(daily):
    """Quasi-Poisson factor from date-ordered [(cost, conv)]. 1 = pure chance; ad accounts are usually above it.
    Each day is compared with its neighbours, so a slow trend is not mistaken for noise."""
    if sum(s for s, _ in daily) <= 0 or sum(c for _, c in daily) < 15: return None
    x = []
    for i, (s, c) in enumerate(daily):
        near = daily[max(0, i - 4):i] + daily[i + 1:i + 5]; S, C = sum(a for a, _ in near), sum(b for _, b in near)
        if S > 0 and C > 0 and C / S * s >= .5: x.append((c - C / S * s) ** 2 / (C / S * s * (1 + s / S)))
    return max(1.0, min(6.0, sum(x) / (len(x) - 1))) if len(x) >= 10 else None

class Shrink:
    """Gamma-Poisson empirical Bayes on conversions per unit of spend.
    Small samples get pulled toward the pool, so 0 conversions on 3 clicks never reads as 'waste'."""
    def __init__(self, items, phi=1.0):          # items: [(cost, conv)]
        items = [(s, c) for s, c in items if s > 0]
        S, C = sum(s for s, _ in items), sum(c for _, c in items)
        self.phi, self.r0 = phi, (C + .5) / S if S else 0.0
        n, denom = len(items), S - (sum(s * s for s, _ in items) / S if S else 0)
        Q = sum(s * (c / s - self.r0) ** 2 for s, c in items)
        tau2 = (Q - (n - 1) * phi * self.r0) / denom if denom > 0 else 0
        a = self.r0 ** 2 / tau2 if tau2 > 0 else 3.0
        self.a = min(3.0, max(.4, a))     # never let the prior outweigh ~3 conversions of real evidence
        self.b = self.a / self.r0 if self.r0 else 1.0
    def post(self, cost, conv): return self.a + conv / self.phi, self.b + cost / self.phi
    def rate(self, cost, conv):
        a, b = self.post(cost, conv); return a / b
    def p_cpa_above(self, cost, conv, cpa):
        a, b = self.post(cost, conv); return gammainc(a, b / cpa)
    def rate_q(self, cost, conv, p):
        a, b = self.post(cost, conv); return gamma_q(p, a) / b

def bayes_fdr(items, key, max_error=.1):
    """Largest set, most certain first, whose average chance of being wrong stays under max_error."""
    out, err = [], 0.0
    for it in sorted(items, key=key, reverse=True):
        if (err + 1 - key(it)) / (len(out) + 1) > max_error: break
        err += 1 - key(it); out.append(it)
    return out

def change_points(series, phi=1.0, min_seg=5, thresh=14.0, depth=2):
    """series: [(day, exposure, count)]. Returns the breaks where count/exposure shifted, strongest first."""
    out = []
    def ll(c, e): return c * math.log(c / e) - c if c > 0 and e > 0 else 0.0
    def rec(lo, hi, d):
        if d == 0 or hi - lo < 2 * min_seg: return
        E = [0.0]; C = [0.0]
        for _, e, c in series[lo:hi]: E.append(E[-1] + e); C.append(C[-1] + c)
        best = (0, None)
        for i in range(min_seg, hi - lo - min_seg + 1):
            e1, c1, e2, c2 = E[i], C[i], E[-1] - E[i], C[-1] - C[i]
            if min(e1, e2) <= 0: continue
            lr = 2 * (ll(c1, e1) + ll(c2, e2) - ll(C[-1], E[-1])) / phi
            if lr > best[0]: best = (lr, i, (c1 / e1, c2 / e2))
        if best[1] and best[0] > thresh:
            i = best[1]; a, b = best[2]
            out.append({'date': series[lo + i][0], 'before': a, 'after': b, 'ratio': b / a if a else None, 'strength': round(best[0], 1)})
            rec(lo, lo + i, d - 1); rec(lo + i, hi, d - 1)
    rec(0, len(series), depth)
    return sorted(out, key=lambda x: -x['strength'])

def decompose_cpa(a, b, click='clicks'):
    """Split the CPA change a->b into auction price (CPM), ad appeal (CTR) and post-click (CVR). Parts add up exactly."""
    need = (a['impressions'], a[click], a['conversions'], a['cost'], b['impressions'], b[click], b['conversions'], b['cost'])
    if min(need) <= 0: return None
    f = lambda x: (x['cost'] / x['impressions'], x[click] / x['impressions'], x['conversions'] / x[click])
    (m0, t0, v0), (m1, t1, v1) = f(a), f(b)
    tot = math.log((b['cost'] / b['conversions']) / (a['cost'] / a['conversions']))
    parts = {'CPM': math.log(m1 / m0), 'CTR': -math.log(t1 / t0), 'CVR': -math.log(v1 / v0)}
    return {'cpa_before': a['cost'] / a['conversions'], 'cpa_after': b['cost'] / b['conversions'], 'change': math.exp(tot) - 1,
            'log_parts': parts, 'share': {k: v / tot for k, v in parts.items()} if abs(tot) > 1e-9 else {},
            'moves': {'CPM': m1 / m0 - 1, 'CTR': t1 / t0 - 1, 'CVR': v1 / v0 - 1}}

def mix_effect(A, B):
    """A, B: {segment: (cost, conv)}. Splits the change in conversions per unit spend into budget moving
    between segments (mix) and segments themselves changing (rate)."""
    Sa, Sb = sum(v[0] for v in A.values()), sum(v[0] for v in B.values())
    if Sa <= 0 or Sb <= 0: return None
    mix = rate = 0.0; pool = (sum(v[1] for v in A.values()) + sum(v[1] for v in B.values())) / (Sa + Sb)
    for k in set(A) | set(B):
        sa, ca = A.get(k, (0, 0)); sb, cb = B.get(k, (0, 0))
        wa, wb = sa / Sa, sb / Sb
        ra = ca / sa if sa else (cb / sb if sb else pool); rb = cb / sb if sb else ra
        mix += (wb - wa) * ((ra + rb) / 2 - pool); rate += (wa + wb) / 2 * (rb - ra)
    return {'mix': mix, 'rate': rate, 'total': mix + rate, 'mix_share': mix / (mix + rate) if mix + rate else 0}

def elasticity(days):
    """days: [(date, cost, conv)]. Slope of log conv on log spend with weekday effects removed.
    Observational: demand moves both sides, so the slope is an upper bound on what extra budget buys."""
    d = [(x.weekday(), math.log(s), math.log(c + .5)) for x, s, c in days if s > 0]
    if len(d) < 28 or sum(c for _, _, c in days) < 60: return None
    m = defaultdict(list)
    for w, a, b in d: m[w].append((a, b))
    mu = {w: (sum(a for a, _ in v) / len(v), sum(b for _, b in v) / len(v)) for w, v in m.items()}
    X = [a - mu[w][0] for w, a, _ in d]; Y = [b - mu[w][1] for w, _, b in d]
    sx = sum(x * x for x in X); sd = math.sqrt(sx / len(X))
    if sd < .18: return None
    b = sum(x * y for x, y in zip(X, Y)) / sx
    se = math.sqrt(sum((y - b * x) ** 2 for x, y in zip(X, Y)) / max(1, len(X) - 1 - len(mu)) / sx)
    return {'b': b, 'lo': b - 1.64 * se, 'hi': b + 1.64 * se, 'n': len(X), 'spend_sd_log': sd}

def trend(points):
    """Weighted slope per day of log(rate). points: [(t, exposure, count)] -> slope, se."""
    p = [(t, math.log((c + .5) / (e + 1)), c + .5) for t, e, c in points if e > 0]
    if len(p) < 5: return None
    W = sum(w for *_, w in p); mt = sum(t * w for t, _, w in p) / W; my = sum(y * w for _, y, w in p) / W
    sx = sum(w * (t - mt) ** 2 for t, _, w in p)
    if sx <= 0: return None
    b = sum(w * (t - mt) * (y - my) for t, y, w in p) / sx
    chi = sum(w * (y - my - b * (t - mt)) ** 2 for t, y, w in p) / max(1, len(p) - 2)
    return b, math.sqrt(max(1.0, chi) / sx)

# ------------------------------------------------------------------ findings
SEV = {'P0': 'Fix now', 'P1': 'This week', 'P2': 'This month', 'P3': 'Backlog'}

class Findings:
    def __init__(self, platform, ctx): self.platform, self.ctx, self.items, self.checks, self.ledger = platform, ctx, [], {}, defaultdict(dict)
    def add(self, id, title, sev, confidence, evidence, action, impact=None, check=None, result='fail', trap=None, verify=None,
            rollback=None, effort='low', scope=None, table=None):
        """impact: {'kind': 'waste'|'upside'|'risk', 'low': x, 'high': y} per 30 days. scope: {campaign: monthly excess} for de-duplication."""
        f = dict(id=id, title=title, severity=sev, confidence=round(confidence, 2), evidence=evidence if isinstance(evidence, list) else [evidence],
                 action=action, impact=impact, check=check, trap=trap, verify=verify, rollback=rollback, effort=effort, table=table, source='script')
        self.items.append(f)
        if scope and impact and impact['kind'] == 'waste':
            for k, v in scope.items(): self.ledger[k][id] = self.ledger[k].get(id, 0) + v
        if check: self.mark(check, result, '%s: %s' % (id, title))
        return f
    def mark(self, check, result, evidence):
        rank = {'fail': 3, 'warn': 2, 'pass': 1, 'na': 0}
        cur = self.checks.get(check)
        if cur is None or rank[result] > rank[cur['result']]: self.checks[check] = {'result': result, 'evidence': evidence, 'by': 'script'}
    def waste(self, spend30):
        """Findings overlap (a bad search term sits inside a bad campaign). Floor counts each campaign's largest
        finding once; ceiling is the sum, capped at that campaign's spend."""
        tot_ = defaultdict(float)
        for v in self.ledger.values():
            for i, x in v.items(): tot_[i] += x
        im = {f['id']: f['impact'] for f in self.items if f['impact']}; sc = lambda i, end: im[i][end] / tot_[i] if tot_[i] else 0
        lo = sum(max(x * sc(i, 'low') for i, x in v.items()) for v in self.ledger.values())
        hi = 0
        for k, v in self.ledger.items(): s = sum(x * sc(i, 'high') for i, x in v.items()); hi += min(s, spend30.get(k, s))
        return round(lo), round(max(lo, hi))

# ------------------------------------------------------------------ shared analyses
def money(v, cur=''):
    if v is None: return 'n/a'
    s = '{:,.0f}'.format(v) if abs(v) >= 100 else '{:,.2f}'.format(v)
    return (s + ' ' + cur).strip()
def pct(v, d=0): return 'n/a' if v is None else ('{:.%df}%%' % d).format(v * 100)

def split_periods(rows, lag, length=None):
    """Drop the immature tail, then return (recent, prior, days_each, last_mature_day, first_day)."""
    ds = sorted({r['date'] for r in rows if r.get('date')})
    if not ds: return None
    end = ds[-1] - timedelta(days=lag); span = (end - ds[0]).days + 1
    if span < 14: return None
    n = min(length or 28, span // 2); n -= n % 7 if n >= 14 else 0
    a, b = end - timedelta(days=n - 1), end - timedelta(days=2 * n - 1)
    return [r for r in rows if a <= r['date'] <= end], [r for r in rows if b <= r['date'] < a], n, end, ds[0]

def tot(rows, keys=('impressions', 'clicks', 'link_clicks', 'cost', 'conversions', 'conv_value')):
    return {k: sum(num(r, k) for r in rows) for k in keys}

def lag_days(table):
    """Days until 95% of conversions have arrived, from a conversion-lag export."""
    order = ['LESS_THAN_ONE_DAY', 'ONE_TO_TWO_DAYS', 'TWO_TO_THREE_DAYS', 'THREE_TO_FOUR_DAYS', 'FOUR_TO_FIVE_DAYS', 'FIVE_TO_SIX_DAYS', 'SIX_TO_SEVEN_DAYS',
             'SEVEN_TO_EIGHT_DAYS', 'EIGHT_TO_NINE_DAYS', 'NINE_TO_TEN_DAYS', 'TEN_TO_ELEVEN_DAYS', 'ELEVEN_TO_TWELVE_DAYS', 'TWELVE_TO_THIRTEEN_DAYS',
             'THIRTEEN_TO_FOURTEEN_DAYS', 'FOURTEEN_TO_TWENTY_ONE_DAYS', 'TWENTY_ONE_TO_THIRTY_DAYS', 'THIRTY_TO_FORTY_FIVE_DAYS', 'FORTY_FIVE_TO_SIXTY_DAYS', 'SIXTY_TO_NINETY_DAYS']
    day = list(range(1, 15)) + [21, 30, 45, 60, 90]
    g = Counter()
    for r in table.rows: g[r['lag_bucket']] += num(r, 'conversions')
    T = sum(g.get(o, 0) for o in order)
    if T < 20: return None
    s = 0
    for o, d in zip(order, day):
        s += g.get(o, 0)
        if s / T >= .95: return d
    return 90

CAPTIVE = re.compile(r'\b(brand|marka|branded|retarget\w*|remarketing|rmkt|rtg|yeniden pazarlama|yeniden hedefleme|loyalty|sadakat|crm|existing|mevcut)\b')
def captive(name):
    """Campaigns that harvest people who had already decided. They always look cheapest, so never send them extra budget on that basis."""
    n = re.sub(r'[_\-|/]+', ' ', fold(name)); return bool(CAPTIVE.search(n)) and not re.search(r'\b(non|no) ?(brand|marka)|marka disi|generic', n)

def target_for(conv, value, ctx):
    """Allowed CPA for an entity. With a ROAS goal it follows the entity's own order value, shrunk toward the account's."""
    if ctx['target_cpa']: return ctx['target_cpa']
    if not ctx.get('target_roas'): return None
    aov = (value + 5 * ctx['aov']) / (conv + 5)
    return aov / ctx['target_roas']

def set_targets(ctx, args, total):
    """Pick the bar everything is judged against, and record where it came from."""
    ctx['aov'] = total['conv_value'] / total['conversions'] if total['conversions'] and total['conv_value'] else (args.aov or 0)
    ctx['target_cpa'], ctx['target_roas'] = args.target_cpa, args.target_roas
    if args.target_cpa or args.target_roas: ctx['target_source'] = 'given by the account owner'
    elif args.margin and (args.aov or ctx['aov']):
        ctx['target_cpa'] = (args.aov or ctx['aov']) * args.margin
        ctx['target_source'] = 'break-even from %.0f%% contribution margin (profit is zero at this CPA)' % (args.margin * 100)
    elif total['conversions']:
        ctx['target_cpa'] = total['cost'] / total['conversions']
        ctx['target_source'] = "ASSUMED: the account's own average CPA. Finds the relatively weak parts, says nothing about profit"
        ctx['target_assumed'] = True
    else: ctx['target_cpa'] = None; ctx['target_source'] = 'none: no conversions and no target given'
    if ctx['target_cpa'] is None and ctx['target_roas'] and not ctx['aov']:
        ctx['target_source'] += ' (but no conversion value in the data, so ROAS checks cannot run)'; ctx['target_roas'] = None

def bleeders(rows, keys, ctx, phi, days, min_ratio=1.25, prob=.9, pool=None):
    """Entities whose true CPA is, with high probability, worse than min_ratio x target."""
    g = [x for x in group(rows, keys) if x['cost'] > 0]
    sh = pool or Shrink([(x['cost'], x['conversions']) for x in g], phi); out = []
    for x in g:
        T = target_for(x['conversions'], x['conv_value'], ctx)
        if not T: continue
        x['target'] = T; x['p_bad'] = sh.p_cpa_above(x['cost'], x['conversions'], T * min_ratio)
        r = [sh.rate_q(x['cost'], x['conversions'], q) for q in (.9, .1)]
        x['excess_low'], x['excess_high'] = (max(0.0, x['cost'] * (1 - q * T)) * 30 / days for q in r)
        x['excess'] = max(0.0, x['cost'] * (1 - sh.rate(x['cost'], x['conversions']) * T)) * 30 / days
        x['cpa'] = x['cost'] / x['conversions'] if x['conversions'] else None
        if x['p_bad'] >= prob and x['excess'] > 0: out.append(x)
    return sorted(bayes_fdr(out, lambda x: x['p_bad']), key=lambda x: -x['excess']), sh

def values(tok):
    """Both readings of a number (1,234.5 and 1.234,5), each with the precision it was written to."""
    v = {}
    for a in (tok.replace(',', ''), tok.replace('.', '').replace(',', '.')):
        try: x = float(a)
        except ValueError: continue
        dec = len(a.split('.')[1]) if '.' in a else 0; zeros = len(a) - len(a.rstrip('0')) if not dec and x else 0
        v[x] = .505 * 10 ** (-dec if dec else zeros)
    return v

# Creative names without version numbers, so "Hook_A_v2" and "Hook_A_v3" count as one idea
VERSION = re.compile(r'^(v\d+|\d+|copy|kopya|kopyasi|copie|new|yeni|final|test|ver\d*|\d{1,2}(ocak|subat|mart|nisan|mayis|haziran|temmuz|agustos|eylul|ekim|kasim|aralik)|q\d)$')
def name_tokens(n): return [w for w in re.split(r'[^a-z0-9%]+', fold(n)) if w]
def concept(n): return ' '.join(w for w in name_tokens(n) if not VERSION.match(w)) or fold(n)

def write_csv(path, rows, cols):
    with open(path, 'w', newline='', encoding='utf-8-sig') as f:
        w = csv.writer(f); w.writerow(cols)
        for r in rows:
            row = []
            for c in cols:
                v = r.get(c); v = round(v, 4) if isinstance(v, float) else v
                if isinstance(v, str) and v[:1] in '=+-@' and v[:1] != '': v = "'" + v     # stop spreadsheet formula injection
                row.append('' if v is None else v)
            w.writerow(row)

def common_args(ap):
    ap.add_argument('files', nargs='+', help='exports (.csv .tsv .xlsx) or API responses (.json .jsonl), or a folder of them')
    ap.add_argument('--out', default='audit_out')
    ap.add_argument('--target-cpa', type=float, help='most you can pay per conversion, in account currency')
    ap.add_argument('--target-roas', type=float, help='e.g. 4 for 400%%')
    ap.add_argument('--margin', type=float, help='contribution margin before ad spend, 0-1. Used for break-even when no target is given')
    ap.add_argument('--aov', type=float, help='average order (or lead) value')
    ap.add_argument('--brand', default='', help='comma-separated brand terms, including common misspellings')
    ap.add_argument('--lag-days', type=int, help='recent days to leave out because conversions are still arriving')
    ap.add_argument('--currency', default='')
    ap.add_argument('--decimal', choices=['.', ','], help='force the decimal separator')
    ap.add_argument('--map', action='append', default=[], metavar='FIELD=HEADER', help='force a column, e.g. --map conversions="Leads"')
    ap.add_argument('--backend', help='store or CRM truth: date, orders, revenue, optionally new customers')
    return ap

def load_all(args):
    paths = []
    for p in args.files:
        if os.path.isdir(p): paths += [os.path.join(p, f) for f in sorted(os.listdir(p)) if f.lower().endswith(('.csv', '.tsv', '.txt', '.xlsx', '.xlsm', '.json', '.jsonl'))]
        else: paths.append(p)
    ov = dict(m.split('=', 1) for m in args.map); tabs = []
    for p in paths:
        if args.backend and os.path.abspath(p) == os.path.abspath(args.backend): continue
        try: tabs.append(Table(p, ov, args.decimal))
        except Exception as e: print('SKIPPED %s: %s' % (os.path.basename(p), e), file=sys.stderr)
    return tabs

def load_backend(args):
    if not args.backend: return None
    t = Table(args.backend, {}, args.decimal); out = {}
    for r in t.rows:
        if not r.get('date'): continue
        o = r.get('backend_orders'); o = r.get('conversions') if o is None else o
        v = r.get('backend_revenue'); v = r.get('conv_value') if v is None else v
        d = out.setdefault(r['date'], [0, 0, 0]); d[0] += o or 0; d[1] += v or 0; d[2] += r.get('new_customers') or 0
    return out

def reconcile(F, daily, backend, ctx, platform):
    """Platform-claimed conversions against what the business really recorded."""
    if not backend: return None
    ds = [d for d in daily if d in backend]
    if len(ds) < 7: return None
    P, B = sum(daily[d][1] for d in ds), sum(backend[d][0] for d in ds)
    cost, rev, new = sum(daily[d][0] for d in ds), sum(backend[d][1] for d in ds), sum(backend[d][2] for d in ds)
    out = dict(days=len(ds), platform_conversions=P, backend_orders=B, claimed_share=P / B if B else None, cost=cost, backend_revenue=rev,
               mer=rev / cost if cost else None, cost_per_new_customer=cost / new if new else None)
    if B and P > B:
        F.add('REC-1', '%s claims more conversions than the business recorded' % platform, 'P0', .97,
              '%s days: platform reports %.0f, store/CRM recorded %.0f orders in total from every channel (%.0f%%).' % (len(ds), P, B, P / B * 100),
              'Find the duplicate or inflated event before acting on any CPA or ROAS in this report. Check event counting ("every" vs "one"), browser+server deduplication and view-through credit.',
              impact={'kind': 'risk', 'low': 0, 'high': 0}, check=ctx['chk_reconcile'], trap='Rule out different definitions first: leads vs orders, gross vs net of cancellations, time zones.',
              verify='Platform conversions fall below store orders within one attribution window of the fix.')
    elif B: F.mark(ctx['chk_reconcile'], 'pass' if P / B < .8 else 'warn', 'Platform claims %.0f%% of all recorded orders over %d days' % (P / B * 100, len(ds)))
    return out

def tracking_breaks(F, series, phi, ctx, label, prefix='TRK'):
    """series: [(date, clicks, conversions)] for the whole account, immature days removed."""
    zero = []; r = sum(c for _, _, c in series) / max(1, sum(e for _, e, _ in series)); run = []
    for d, e, c in series:
        if c == 0 and e > 0: run.append((d, e * r))
        else:
            if run: zero.append(run)
            run = []
    if run: zero.append(run)
    bad = [z for z in zero if sum(x for _, x in z) / phi > 6]
    if bad:
        z = max(bad, key=lambda z: sum(x for _, x in z)); ex = sum(x for _, x in z)
        F.add(prefix + '-ZERO', 'Conversion tracking went silent', 'P0', .97,
              '%s to %s: 0 conversions recorded while the usual rate predicts about %.0f.' % (z[0][0], z[-1][0], ex),
              'Check tag, pixel, consent banner and checkout releases around that date. Tell the platform to ignore those days (Google: data exclusion) so bidding does not learn from the gap.',
              impact={'kind': 'risk', 'low': 0, 'high': 0}, check=ctx['chk_tracking'], verify='A test conversion shows up; daily conversions return to the earlier rate.')
    cps = [c for c in change_points(series, phi) if c['ratio'] is None or c['ratio'] < .65 or c['ratio'] > 1.6]
    in_zero = lambda d: any(z[0][0] <= d <= z[-1][0] + timedelta(days=1) for z in bad)
    for c in [c for c in cps if not in_zero(c['date'])][:2]:
        up = (c['ratio'] or 9) > 1
        F.add(prefix + '-SHIFT-' + str(c['date']), 'Conversion rate %s abruptly on %s' % ('jumped' if up else 'dropped', c['date']), 'P1', .8,
              '%s conversion rate moved from %s to %s from one day to the next and stayed there.' % (label, pct(c['before'], 2), pct(c['after'], 2)),
              ('A lasting overnight jump is more often a duplicate tag or a newly added conversion action than better ads. Compare with store orders for the same dates.' if up else
               'Overnight step changes are usually tracking, consent banner, checkout or price/stock changes, not ad quality. Match the date with site releases and change history before touching campaigns.'),
              impact={'kind': 'risk', 'low': 0, 'high': 0}, check=ctx['chk_tracking'], result='warn', trap='Sales events and stock-outs do this too. Compare with store orders for the same days.')
    if not bad and not cps: F.mark(ctx['chk_tracking'], 'pass', 'No silent stretch or abrupt conversion-rate step in %d days' % len(series))
    return {d for z in bad for d, _ in z}

ITEM_PHI = 1.15   # search terms, keywords, products: day-to-day shocks average out, so dispersion is close to pure chance

def zero_tail(rows, keys, cpa):
    """Spend on items with no conversions, against what chance alone would leave at zero.
    'X% of spend had zero conversions' is meaningless without this: even a perfect account has a zero tail."""
    g = [x for x in group(rows, keys) if x['cost'] > 0]
    if not g or not cpa: return None
    seen = sum(x['cost'] for x in g if x['conversions'] <= 0); chance = sum(x['cost'] * math.exp(-x['cost'] / cpa) for x in g); total = sum(x['cost'] for x in g)
    return {'items': len(g), 'zero_items': sum(1 for x in g if x['conversions'] <= 0), 'cost': total, 'zero_cost': seen, 'zero_cost_by_chance': chance, 'excess': max(0.0, seen - chance)}

def diagnose(F, cur, prv, seg_cur, seg_prv, n, ctx, phi, click, id='DIAG'):
    d = decompose_cpa(prv, cur, click)
    if not d: return None
    p = rate_ratio_p(cur['conversions'], cur['cost'], prv['conversions'], prv['cost'], phi); d['p_value'] = p
    ps = 'p<0.001' if p < .001 else 'p=%.3f' % p; d['mix'] = mix_effect(seg_prv, seg_cur); d['days'] = n
    main = max(d['log_parts'], key=lambda k: d['log_parts'][k] * (1 if d['change'] > 0 else -1)); d['main_driver'] = main
    if d['change'] > .1 and p < .1:
        why = {'CPM': 'the auction got more expensive', 'CTR': 'ads are pulling fewer clicks per impression', 'CVR': 'fewer clickers convert'}[main]
        look = {'CPM': 'Check seasonality, audience size, frequency and quality/rank before cutting budgets.',
                'CTR': 'Look at creative or ad fatigue, query mix and placement mix.',
                'CVR': 'Look after the click first: page speed, stock, price, checkout, tracking. New ads will not fix this.'}[main]
        ev = ['CPA rose %s over the last %d mature days against the %d before (%s to %s, %s).' % (pct(d['change']), n, n, money(d['cpa_before'], ctx['cur']), money(d['cpa_after'], ctx['cur']), ps),
              'Moves: CPM %+.0f%%, CTR %+.0f%%, CVR %+.0f%%. Largest push: %s.' % (d['moves']['CPM'] * 100, d['moves']['CTR'] * 100, d['moves']['CVR'] * 100, main)]
        if d['mix'] and abs(d['mix']['mix_share']) > .4 and d['mix']['mix'] < 0:
            ev.append('%.0f%% of the drop in efficiency is budget moving toward weaker campaigns, not campaigns getting worse.' % (d['mix']['mix_share'] * 100))
        ex = max(0, cur['cost'] - cur['conversions'] * d['cpa_before']) * 30 / n
        F.add(id, 'CPA is up because ' + why, 'P1', min(.95, 1 - p), ev, look, impact={'kind': 'upside', 'low': ex * .3, 'high': ex}, check=ctx['chk_diag'], result='warn',
              trap='Check price changes, promotions and seasonality; the prior period may have been unusually good.')
    else: F.mark(ctx['chk_diag'], 'pass', 'CPA change %+.0f%% over %d days (p=%.2f): no significant deterioration' % (d['change'] * 100, n, p))
    return d

def segment_scan(rows, dim, ctx, phi, days, label):
    """Per-segment CPA with uncertainty. Descriptive: segments are not independent levers under automated delivery."""
    g = [x for x in group(rows, [dim]) if x['cost'] > 0 and x[dim]]
    if len(g) < 2: return None
    sh = Shrink([(x['cost'], x['conversions']) for x in g], phi); out = []
    for x in sorted(g, key=lambda x: -x['cost']):
        T = target_for(x['conversions'], x['conv_value'], ctx); lo, hi = cpa_ci(x['cost'], x['conversions'], phi)
        out.append(dict(dimension=label, segment=x[dim], cost=x['cost'], conversions=x['conversions'], cpa=x['cost'] / x['conversions'] if x['conversions'] else None,
                        cpa_low=lo, cpa_high=hi, p_above_target=sh.p_cpa_above(x['cost'], x['conversions'], T) if T else None))
    return out

def finish(F, ctx, args, tabs, extra, spend30):
    os.makedirs(args.out, exist_ok=True); lo, hi = F.waste(spend30)
    order = {'P0': 0, 'P1': 1, 'P2': 2, 'P3': 3}; spend = sum(spend30.values())
    for f in F.items:                                    # real but small: urgent only if it moves at least 3% of spend
        f['confidence'] = min(.99, f['confidence']); im = f['impact']
        if f['severity'] == 'P1' and im and im['kind'] in ('waste', 'upside') and 0 < im['high'] < .03 * spend: f['severity'] = 'P2'
    F.items.sort(key=lambda f: (order[f['severity']], -((f['impact'] or {}).get('high') or 0) * f['confidence']))
    data = dict(platform=F.platform, generated=str(date.today()), context={k: v for k, v in ctx.items() if not k.startswith('chk_')}, files=[
        dict(file=os.path.basename(t.path), rows=len(t.rows), kind=getattr(t, 'kind', '?'), mapping=t.mapping, decimal=getattr(t, 'decimal', None), warnings=t.warnings) for t in tabs],
        waste_monthly={'floor': lo, 'ceiling': hi}, findings=F.items, checks=F.checks, analysis=extra)
    json.dump(data, open(os.path.join(args.out, 'findings.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1, default=str)
    L = ['# %s: computed findings' % F.platform, '', 'Bar used: %s (%s)' % (money(ctx['target_cpa'], ctx['cur']) + ' CPA' if ctx['target_cpa'] else 'ROAS %s' % ctx['target_roas'], ctx['target_source']),
         'Data: %s. Recent %s days left out for conversion lag. Dispersion %.1f.' % (ctx.get('range', '?'), ctx['lag'], ctx['phi']),
         'Recoverable waste per 30 days, overlaps removed: %s to %s' % (money(lo, ctx['cur']), money(hi, ctx['cur'])), '']
    for t in tabs:
        L.append('- `%s` read as **%s**, %d rows. Columns: %s' % (os.path.basename(t.path), getattr(t, 'kind', '?'), len(t.rows), ', '.join('%s="%s"' % kv for kv in t.mapping.items())))
        L += ['  - WARNING: ' + w for w in t.warnings]
    L.append('')
    for f in F.items:
        im = f['impact']; amt = ' | %s %s to %s / 30d' % (im['kind'], money(im['low'], ctx['cur']), money(im['high'], ctx['cur'])) if im and im['high'] else ''
        L += ['## [%s] %s  (%s)' % (f['severity'], f['title'], f['id']), 'Confidence %d%%%s' % (f['confidence'] * 100, amt)] + ['- ' + e for e in f['evidence']] + ['- **Do:** ' + f['action']]
        for k, n in (('trap', 'Check first'), ('verify', 'Proof it worked'), ('rollback', 'Undo'), ('table', 'Rows')):
            if f.get(k): L.append('- **%s:** %s' % (n, f[k]))
        L.append('')
    L += ['## Checks settled by script'] + ['- %s %s: %s' % (k, v['result'].upper(), v['evidence']) for k, v in sorted(F.checks.items())]
    open(os.path.join(args.out, 'computed.md'), 'w', encoding='utf-8').write('\n'.join(L) + '\n')
    print('\n'.join(L))
