#!/usr/bin/env python3
"""Builds the Turkish presentation: one slide per report, each with a finding as its title, charts, and three blocks
(Veri ne diyor / Neyi kaçırıyoruz / Ne yapmalı), then prioritised actions and the data still missing.
An event and funnel section with a 30-60-90 day plan is added only with --funnel.
Works on whatever reports are in the folder, including exports with no day breakdown.

  python3 deck.py data/ --platform google --template --out audit_out     # 1. computes charts, writes sunum_yorum.json to fill in
  python3 deck.py data/ --platform google --out audit_out                # 2. checks your text against the data, writes sunum.html
"""
import argparse, html, json, os, re, sys
from collections import Counter, defaultdict
from datetime import timedelta
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import adlib as A
from adlib import fold, header_key, num, group, cpa_ci, captive, weekday
import deck_text as K

A.ALIASES.update({
    'opt_score': ['optimization score', 'campaign optimization score', 'optimizasyon puani', 'optimizasyon skoru'], 'ad_type': ['ad type', 'reklam turu', 'ad group ad ad type'],
    'ag_status': ['ad group status', 'ad group state', 'reklam grubu durumu', 'ad set delivery', 'reklam seti yayini'], 'ad_status': ['ad status', 'ad state', 'reklam durumu'], 'camp_status': ['campaign status', 'campaign state', 'kampanya durumu'],
    'kw_status': ['keyword status', 'anahtar kelime durumu'], 'asset': ['asset', 'oge', 'varlik'], 'asset_type': ['asset type', 'oge turu', 'varlik turu'], 'installs': ['installs', 'yuklemeler', 'kurulumlar'], 'inapp': ['in app actions', 'uygulama ici islemler'],
    'segment': ['audience segment', 'audience', 'ad group criterion display name', 'kitle segmenti', 'kitle'], 'targeting': ['targeting setting', 'hedefleme ayari'], 'rival': ['display url domain', 'url domain', 'gorunen url alan adi', 'rakip'], 'overlap': ['overlap rate', 'cakisma orani'],
    'pos_above': ['position above rate', 'ust konum orani', 'ustte konumlanma orani'], 'top_rate': ['top of page rate', 'sayfa ustu orani'], 'abs_top': ['abs top of page rate', 'absolute top of page rate', 'mutlak sayfa ustu orani'], 'outrank': ['outranking share', 'rakipleri gecme payi'],
    'act_source': ['conversion source', 'source', 'kaynak'], 'act_cat': ['conversion action category', 'category', 'kategori', 'goal'], 'act_role': ['action optimization', 'optimization', 'role', 'rol', 'islem optimizasyonu'], 'act_status': ['tracking status', 'izleme durumu', 'conversion action status'],
    'action_name': ['conversion action name', 'conversion action', 'donusum islemi', 'donusum eylemi', 'event name', 'event', 'olay', 'olay adi', 'etkinlik'], 'objective': ['objective', 'campaign objective', 'advertising objective', 'amac'], 'os': ['operating system', 'isletim sistemi', 'web action platform', 'olay platformu'],
    'emq': ['event match quality', 'etkinlik eslesme kalitesi', 'match quality', 'eslesme kalitesi'], 'ad_strength': ['ad strength', 'reklam gucu', 'ad group ad ad strength']})
A.ALIASES['is_share'] = A.ALIASES['is_share'] + ['impression share', 'gosterim payi']
A.ALIASES['customer_type'] = ['audience segments', 'new versus returning customers', 'user segment', 'kitle segmentleri']
A.TEXT_FIELDS |= {'ad_type', 'ag_status', 'ad_status', 'camp_status', 'kw_status', 'asset', 'asset_type', 'segment', 'targeting', 'rival', 'act_source', 'act_cat', 'act_role', 'act_status', 'objective', 'os', 'is_text'}
def prepare(platform):
    if platform == 'google': A.ALIASES['identity'] = ['identity type']      # "Ad type" means the ad format on Google
    A._LOOKUP.clear()
    for c, ks in A.ALIASES.items():
        for i, k in enumerate(ks): A._LOOKUP.setdefault(k, []).append((c, i))

# ------------------------------------------------------------------ Turkish number suffixes: %54'ünü, %22'si, 198'den 288'e
_W = {1: ('i', 0, 0), 2: ('i', 1, 0), 3: ('ü', 0, 1), 4: ('ü', 0, 1), 5: ('i', 0, 1), 6: ('ı', 1, 0), 7: ('i', 1, 0), 8: ('i', 0, 0), 9: ('u', 0, 0), 10: ('u', 0, 0), 20: ('i', 1, 0), 30: ('u', 0, 0), 40: ('ı', 0, 1), 50: ('i', 1, 0), 60: ('ı', 0, 1), 70: ('i', 0, 1), 80: ('i', 0, 0), 90: ('ı', 0, 0)}
def suffix(numtext, kind):
    """kind: i (possessive), ini, inde, in (genitive), den, e. The vowel follows the last spoken word of the number."""
    if numtext.endswith('Mn'): v, vow, hard = 'u', 0, 0
    elif numtext.endswith('B'): v, vow, hard = 'i', 0, 0
    else:
        t = numtext.strip('% '); d = t.split(',')[1] if ',' in t else t.replace('.', ''); n = int(re.sub(r'\D', '', d) or 0)
        v, vow, hard = ('ı', 0, 0) if n == 0 else _W[n % 10] if n % 10 else _W[n % 100] if n % 100 else ('ü', 0, 0) if n % 1000 else ('i', 0, 0) if n % 1000000 else ('u', 0, 0)
    a = 'a' if v in 'ıu' else 'e'; pos = ('s' if vow else '') + v
    return {'i': pos, 'ini': pos + 'n' + v, 'inde': pos + 'nd' + a, 'in': ('n' if vow else '') + v + 'n', 'den': ('t' if hard else 'd') + a + 'n', 'e': ('y' if vow else '') + a}[kind]
_CUR = {'e': 'ye', 'den': 'den', 'i': 'si', 'ini': 'sini', 'inde': 'sinde', 'in': 'nin'}
def sfx(s):
    s = re.sub(r"(?<=[\d\u00a0 ])(TL|₺)'(ini|inde|in|i|den|e)(?=[\s.,;:)]|$)", lambda m: "%s'%s" % (m[1], _CUR[m[2]]), str(s))      # TL'ye, TL'nin
    return re.sub(r"(%?\d[\d.,]*\d|%?\d)( Mn| B)?'(ini|inde|in|i|den|e)(?=[\s.,;:)]|$)", lambda m: '%s%s\'%s' % (m[1], m[2] or '', suffix(m[1] + (m[2] or ''), m[3])), s)

E = lambda s: html.escape(str(s if s is not None else ''), quote=True)
# ------------------------------------------------------------------ numbers: everything printed is remembered, so text can be checked against it
class Rec: cur = set()
def keep(*v):
    for x in v:
        if x is not None: Rec.cur.update((float(x), float(x) * 100, float(x) / 1e3, float(x) / 1e6))
def trn(v, d=0): return '{:,.{}f}'.format(v, d).replace(',', '_').replace('.', ',').replace('_', '.')
def n0(v): keep(v); return '-' if v is None else trn(v)
def dec(v, d=1): keep(v); return '-' if v is None else trn(v, d)
def cmp_(v):
    if v is None: return '-'
    keep(v); a = abs(v)
    return trn(v / 1e6, 2).rstrip('0').rstrip(',') + ' Mn' if a >= 1e6 else trn(v / 1e3, 0 if a >= 1e5 else 1) + ' B' if a >= 1e4 else trn(v)
def pct(v, d=0): keep(v); return '-' if v is None else '%' + trn(v * 100, d)
CUR = ''
def cap(s): s = str(s); return {'i': 'İ', 'ı': 'I'}.get(s[:1], s[:1].upper()) + s[1:]
def tl(v): return cmp_(v) + (' ' + CUR if CUR else '')
def cp(c, k): return c / k if k else None

COL = ['var(--s1)', 'var(--s2)', 'var(--s3)', 'var(--s5)', 'var(--s7)', 'var(--s4)', 'var(--s8)', 'var(--ink3)']
GOOD, WARN, CRIT, NEU = 'var(--good)', 'var(--warn)', 'var(--crit)', 'var(--ink3)'
# ------------------------------------------------------------------ charts (plain HTML/SVG, no scripts needed)
def leg(items): return '<div class="leg">' + ''.join('<span><i style="background:%s"></i>%s</span>' % (c, E(t)) for c, t in items) + '</div>'
def bars(rows, lw=38, mx=None, log=False):      # (label, value, colour, shown, tip)
    import math
    mx = mx or max([r[1] or 0 for r in rows] + [1e-9]); f = (lambda v: math.log10(v + 1) / math.log10(mx + 1)) if log else (lambda v: v / mx)
    return '<div class="hb" style="--lw:%d%%">' % lw + ''.join('<div class="r" data-tip="%s"><div class="lb">%s</div><div class="tr"><div class="br" style="width:%.1f%%;background:%s"></div></div><div class="vl">%s</div></div>' % (E(r[4] if len(r) > 4 else '%s: %s' % (r[0], r[3])), E(r[0]), max(.4, min(100, f(r[1] or 0) * 100)), r[2], r[3]) for r in rows) + '</div>'
def cols(rows, h=190):                           # (label, value, colour, shown, tip)
    mx = max([r[1] or 0 for r in rows] + [1e-9])
    return '<div class="cols" style="height:%dpx">' % h + ''.join('<div class="c" data-tip="%s"><div class="t">%s</div><div class="b" style="height:%.1f%%;background:%s"></div></div>' % (E(r[4] if len(r) > 4 else '%s: %s' % (r[0], r[3])), r[3], max(1, (r[1] or 0) / mx * 86), r[2]) for r in rows) + '</div><div class="xl%s">' % (' tight' if len(rows) > 12 else '') + ''.join('<span>%s</span>' % E(r[0]) for r in rows) + '</div>'
def donut(rows, mid, sub=''):                    # (label, value, colour, shown)
    R, C = 70, 439.823; tot = sum(r[1] for r in rows) or 1; off = 0; s = ''
    for r in rows:
        L = r[1] / tot * C; g = max(L - 2, .5); s += '<circle cx="100" cy="100" r="70" fill="none" stroke="%s" stroke-width="26" stroke-dasharray="%.1f %.1f" stroke-dashoffset="%.1f" transform="rotate(-90 100 100)" data-tip="%s: %s (%s)"/>' % (r[2], g, C - g, -off, E(r[0]), E(r[3]), pct(r[1] / tot, 1)); off += L
    return '<svg viewBox="0 0 200 200" class="dn" role="img" aria-label="%s"><circle cx="100" cy="100" r="70" fill="none" stroke="var(--grid)" stroke-width="26"/>%s<text x="100" y="%d" text-anchor="middle" class="big">%s</text><text x="100" y="117" text-anchor="middle" font-size="10">%s</text></svg>' % (E(', '.join('%s %s' % (r[0], r[3]) for r in rows)), s, 98 if sub else 106, E(mid), E(sub)) + leg([(r[2], r[0]) for r in rows])
def stack(rows, h=28): return '<div class="st" style="height:%dpx">' % h + ''.join('<div data-tip="%s: %s" style="flex:%s;background:%s"></div>' % (E(r[0]), E(r[3]), max(r[1], 1e-6), r[2]) for r in rows if r[1] > 0) + '</div>' + leg([(r[2], '%s %s' % (r[0], r[3])) for r in rows])
def table(head, rows): return '<div class="tw"><table><tr>' + ''.join('<th%s>%s</th>' % (' class="n"' if i else '', E(h)) for i, h in enumerate(head)) + '</tr>' + ''.join('<tr>' + ''.join('<td%s>%s</td>' % (' class="n"' if i else '', c if i else '<b>%s</b>' % c) for i, c in enumerate(r)) + '</tr>' for r in rows) + '</table></div>'
def red(t, bad): return '<span style="color:var(--crit)">%s</span>' % t if bad else t
def line(series, labels, fmt, h=230):            # series: (name, colour, [values])
    W, m = 640, (56, 14, 14, 30); mx = max(v for s in series for v in s[2] if v is not None) * 1.08 or 1; n = len(labels); X = lambda i: m[0] + i / max(1, n - 1) * (W - m[0] - m[1]); Y = lambda v: h - m[3] - v / mx * (h - m[2] - m[3])
    g = ''.join('<line x1="%d" x2="%d" y1="%.1f" y2="%.1f" stroke="var(--grid)"/><text x="%d" y="%.1f" text-anchor="end" font-size="10">%s</text>' % (m[0], W - m[1], Y(mx * k / 4), Y(mx * k / 4), m[0] - 6, Y(mx * k / 4) + 3, fmt(mx * k / 4)) for k in range(5)); st = max(1, n // 6)
    x = ''.join('<text x="%.1f" y="%d" text-anchor="middle" font-size="10">%s</text>' % (X(i), h - 10, E(labels[i])) for i in range(0, n, st)); p = ''
    for nm, c, vs in series: p += '<polyline fill="none" stroke="%s" stroke-width="2.5" stroke-linejoin="round" points="%s"/>' % (c, ' '.join('%.1f,%.1f' % (X(i), Y(v)) for i, v in enumerate(vs) if v is not None))
    return '<svg class="ln" viewBox="0 0 %d %d" role="img" aria-label="%s">%s%s%s</svg>' % (W, h, E(', '.join(s[0] for s in series)), g, x, p) + leg([(c, nm) for nm, c, _ in series])
def scatter(pts, bar, barlab):                   # (label, cost, cpa, colour, tip)
    import math
    W, H, m = 640, 350, (58, 16, 14, 40); xm = max(p[1] for p in pts) * 1.08; ys = [p[2] for p in pts] + [bar]; lo, hi = min(ys) * .75, max(ys) * 1.3; X = lambda v: m[0] + v / xm * (W - m[0] - m[1]); Y = lambda v: H - m[3] - math.log(v / lo) / math.log(hi / lo) * (H - m[2] - m[3])
    tk = [t for t in (10, 20, 50, 100, 200, 500, 1e3, 2e3, 5e3, 1e4, 2e4, 5e4, 1e5) if lo <= t <= hi]; s = ''.join('<line x1="%d" x2="%d" y1="%.1f" y2="%.1f" stroke="var(--grid)"/><text x="%d" y="%.1f" text-anchor="end" font-size="10">%s</text>' % (m[0], W - m[1], Y(t), Y(t), m[0] - 8, Y(t) + 3, trn(t)) for t in tk)
    s += ''.join('<text x="%.1f" y="%d" text-anchor="middle" font-size="10">%s</text>' % (X(xm * k / 4), H - m[3] + 16, cmp_(xm * k / 4)) for k in range(5)) + '<line x1="%d" x2="%d" y1="%.1f" y2="%.1f" stroke="var(--ink3)" stroke-dasharray="4 4"/><text x="%d" y="%.1f" text-anchor="end" font-size="10">%s</text>' % (m[0], W - m[1], Y(bar), Y(bar), W - m[1], Y(bar) - 5, E(barlab)); used = [(W - m[1] - len(barlab) * 6.2, Y(bar) - 8, len(barlab) * 6.2)]
    for p in sorted(pts, key=lambda p: -p[1]): s += '<circle cx="%.1f" cy="%.1f" r="%.1f" fill="%s" fill-opacity=".85" stroke="var(--surf2)" stroke-width="2" data-tip="%s"/>' % (X(p[1]), Y(p[2]), 6 + 13 * (p[1] / xm) ** .5, p[3], E(p[4]))
    for p in sorted(pts, key=lambda p: -p[1])[:9]:
        x, y = X(p[1]), Y(p[2]); r = 9 + 13 * (p[1] / xm) ** .5; t = p[0][:24]; w = len(t) * 6; right = x + r + w < W - 4; bx = x + r if right else x - r - w
        if any(abs(y - b) < 12 and bx < a + c and a < bx + w for a, b, c in used): continue
        used.append((bx, y, w)); s += '<text x="%.1f" y="%.1f" font-size="10" class="ink">%s</text>' % (bx, y + 3, E(t))
    return '<div class="tw"><svg class="sc" viewBox="0 0 %d %d" role="img" aria-label="Harcama ve dönüşüm başına maliyet">%s</svg></div>' % (W, H, s)

# ------------------------------------------------------------------ data access: pick the closest-grained table that can answer the question
FREE = {'date', 'campaign', 'adgroup', 'ad', 'status', 'camp_status', 'ag_status', 'ad_status', 'channel_type', 'bid_strategy', 'objective', 'created', 'body', 'headline', 'ad_type', 'ad_strength', 'identity'}
class Data:
    def __init__(s, tabs): s.tabs, s.used = tabs, []
    def find(s, dims, need=(), ban=(), free=FREE):
        best = None
        for t in s.tabs:
            c = getattr(t, 'cols', set())
            if not t.rows or not set(dims) <= c or not set(need) <= c or set(ban) & c: continue
            extra = (c & A.TEXT_FIELDS) - set(dims); part = extra - free - {'match_type', 'qs_ctr', 'qs_ad', 'qs_lp', 'url'}
            if part: continue
            k = (-len(extra), sum(num(r, 'cost') for r in t.rows))
            if best is None or k > best[0]: best = (k, t)
        return best[1] if best else None
    def src(s, *t): return ', '.join(dict.fromkeys(os.path.basename(x.path) for x in t if x))

SUM = ('impressions', 'clicks', 'link_clicks', 'cost', 'conversions', 'conv_value', 'lpv', 'atc', 'ic', 'reach', 'plays', 'v2s', 'v3s', 'v6s', 'thruplay', 'p25', 'p50', 'p75', 'p100', 'view_conv', 'click_conv', 'engage_conv', 'installs', 'inapp', 'all_conv')
NICE = {'SEARCH': 'Arama', 'PERFORMANCE_MAX': 'Performance Max', 'APP': 'Uygulama', 'MULTI_CHANNEL': 'Uygulama', 'DEMAND_GEN': 'Demand Gen', 'DISCOVERY': 'Demand Gen', 'VIDEO': 'Video', 'DISPLAY': 'Görüntülü', 'SHOPPING': 'Alışveriş'}
def typ(v): return NICE.get(str(v or '').upper().replace(' ', '_'), v or 'Belirtilmemiş')
TR = {'enabled': 'Etkin', 'active': 'Etkin', 'paused': 'Duraklatılmış', 'removed': 'Kaldırılmış', 'eligible': 'Uygun', 'eligible limited': 'Uygun (sınırlı)', 'limited': 'Sınırlı', 'low search volume': 'Düşük arama hacmi', 'not eligible': 'Uygun değil', 'disapproved': 'Reddedilmiş', 'campaign paused': 'Kampanya duraklatılmış', 'ad group paused': 'Grup duraklatılmış', 'rarely shown low quality score': 'Nadiren gösteriliyor (düşük kalite)', 'below first page bid': 'İlk sayfa teklifinin altında',
      'exact': 'Tam eşleme', 'exact match': 'Tam eşleme', 'phrase': 'Sıralı eşleme', 'phrase match': 'Sıralı eşleme', 'broad': 'Geniş eşleme', 'broad match': 'Geniş eşleme', 'exact match close variant': 'Tam eşleme (yakın varyant)', 'phrase match close variant': 'Sıralı eşleme (yakın varyant)', 'near exact': 'Tam eşleme (yakın varyant)', 'near phrase': 'Sıralı eşleme (yakın varyant)', 'ai max': 'AI Max', 'ai max broad match': 'AI Max geniş eşleme', 'ai max keywordless': 'AI Max kelimesiz', 'keyword': 'Anahtar kelime', 'dynamic search ads': 'Dinamik arama', 'advertiser provided keyword': 'Anahtar kelime', 'performance max': 'Performance Max', 'observation': 'Gözlem', 'targeting': 'Hedefleme',
      'responsive search ad': 'Duyarlı arama reklamı', 'expanded dynamic search ad': 'Dinamik arama reklamı', 'mobile app installs ad v2': 'Uygulama yükleme reklamı', 'mobile app engagement ad v2': 'Uygulama etkileşim reklamı', 'app ad': 'Uygulama reklamı', 'demand gen image ad': 'Demand Gen görsel', 'demand gen video ad': 'Demand Gen video', 'performance max ad': 'Performance Max', 'video ad': 'Video reklamı', 'responsive display ad': 'Duyarlı görüntülü reklam', 'search': 'Arama', 'google search': 'Google Arama', 'shopping': 'Alışveriş', 'youtube': 'YouTube', 'display': 'Görüntülü', 'content': 'Görüntülü', 'mixed': 'Karma', 'new': 'Yeni müşteri', 'existing': 'Mevcut müşteri', 'existing customers': 'Mevcut müşteri', 'new audience': 'Yeni kitle', 'engaged audience': 'Etkileşim kuranlar'}
def tr(v): return TR.get(re.sub(r'[^a-z0-9]+', ' ', fold(v or '')).strip(), v) if v else v
def short(n, k=38):
    n = re.sub(r'\s*(//|\|)\s*(search|performance max|app install|demand gen|reach|app engagements?|conversions?|traffic|generic|arama)\b', '', str(n), flags=re.I).strip(); return n if len(n) <= k else n[:k - 1] + '…'

class Deck:
    def __init__(d, plat, D, a, findings):
        d.p, d.D, d.a, d.F = plat, D, a, findings or {}; d.s = []; d.bar = None; d.barsrc = ''; d.X = d.F.get('analysis', {}); d.issues = []; d.ev = []
    def tone(d, cost, conv, bar=None):
        """Red or green only when the sample is large enough to say so; otherwise grey."""
        bar = bar or d.bar
        if not bar or not cost: return NEU
        lo, hi = cpa_ci(cost, conv, max(1.15, d.F.get('context', {}).get('phi') or 0), .98)      # strict, because each slide compares many rows
        return CRIT if lo and lo > bar * 1.05 else GOOD if hi and hi < bar else WARN if conv and cost / conv > bar * 1.1 else NEU
    def tleg(d): return leg([(GOOD, '%s altında (kesin)' % ('Sınırın' if d.barsrc.startswith('izin') else 'Ortalamanın')), (CRIT, '%s üstünde (kesin)' % ('Sınırın' if d.barsrc.startswith('izin') else 'Ortalamanın')), (WARN, 'Üstünde görünüyor, kanıt az'), (NEU, 'Kanıt yetersiz')]) if d.bar else ''
    def add(d, key, eyebrow, title, panels, says, src, caps=(), call=None, wide=False, tail='', miss=None, act=None):
        title, says, act, caps, tail = sfx(title), sfx(says), sfx(act) if act else act, [sfx(c) for c in caps], sfx(tail); call = (call[0], sfx(call[1])) if call else None; panels = [(h, sfx(b)) for h, b in panels]
        from adlib import values                                      # counts and names printed on the slide are also valid in its text
        shown = re.sub(r'<[^>]*?data-tip="([^"]*)"[^>]*>|<[^>]+>', r' \1 ', ' '.join([str(title), str(says), str(act or ''), str(miss or ''), ' '.join(caps), tail, call[1] if call else ''] + ['%s %s' % q for q in panels]))
        for tok in set(re.findall(r'\d[\d.,]*\d|\d', shown)): keep(*values(tok))
        d.s.append(dict(key=key, eyebrow=eyebrow, title=title, panels=panels, says=says, miss=miss or K.MISS.get(key.split(':')[0], ''), act=act or K.ACT.get(key.split(':')[0], ''), src=src, caps=list(caps), call=call, wide=wide, tail=tail, nums=set(Rec.cur))); Rec.cur = set()

    # ---- campaigns
    def campaigns(d):
        t = d.D.find(['campaign'], ['cost']); d.camp = []
        if not t: return
        tkey = 'channel_type' if 'channel_type' in t.cols else 'objective' if 'objective' in t.cols else None; ty = {r['campaign']: r.get(tkey) for r in t.rows} if tkey else {}
        if not tkey:
            for u in d.D.tabs:
                k = next((k for k in ('channel_type', 'objective') if {'campaign', k} <= getattr(u, 'cols', set())), None)
                if k: ty.update({r['campaign']: r[k] for r in u.rows})
        g = [x for x in group(t.rows, ['campaign'], SUM)]; d.allcamp = g; d.camp = sorted([dict(x, type=typ(ty.get(x['campaign'])) if ty else 'Kampanya') for x in g if x['cost'] > 0], key=lambda x: -x['cost']); d.ct = t
        app = lambda x: x['type'] == 'Uygulama'; sale = [x for x in d.camp if not app(x)] or d.camp; C, V = sum(x['cost'] for x in sale), sum(x['conversions'] for x in sale); d.T = dict(cost=sum(x['cost'] for x in d.camp), conv=sum(x['conversions'] for x in d.camp), scost=C, sconv=V, val=sum(x['conv_value'] for x in sale)); d.avg = cp(C, V)
        ctx = d.F.get('context', {}); d.bar = d.a.target_cpa or (ctx.get('target_cpa') if not ctx.get('target_assumed') else None); d.barsrc = 'izin verilen' if d.bar else 'hesap ortalaması'; d.bar = d.bar or d.avg; d.over = ('izin verilen %s sınırının' if d.barsrc.startswith('izin') else 'hesap ortalamasının (%s)') % n0(d.bar)
        types = Counter(); [types.update({x['type']: x['cost']}) for x in d.camp]; d.tc = {k: COL[i % 7] for i, (k, _) in enumerate(types.most_common())}; src = d.D.src(t)
        if len(types) > 1:
            R = [(k, [x for x in d.camp if x['type'] == k]) for k, _ in types.most_common()]; q = [(k, sum(x['cost'] for x in v), sum(x['conversions'] for x in v), len(v)) for k, v in R]; top = q[0]; rest = q[1:]
            w = max([r for r in q if r[0] != 'Uygulama' and r[2]], key=lambda r: r[1] / r[2], default=None); b = min([r for r in q if r[0] != 'Uygulama' and r[2]], key=lambda r: r[1] / r[2], default=None)
            d.add('split', 'Kampanya türleri', 'Harcamanın %s %s tarafında; %s' % (pct(top[1] / d.T['cost']) + '\'i', top[0], ', '.join('%s %s' % (r[0], pct(r[1] / d.T['cost'])) for r in rest[:3])),
                  [('Harcama payı', donut([(k, c, d.tc[k], tl(c)) for k, c, _, _ in q], cmp_(d.T['cost']), CUR)), ('Harcama ve dönüşüm', table(['Tür', 'Kampanya', 'Harcama', 'Dönüşüm', 'Dönüşüm başına'], [[E(k), n0(n), cmp_(c), n0(v), n0(cp(c, v))] for k, c, v, n in q]))],
                  '%s en ucuz (%s), %s en pahalı (%s).' % (b[0], n0(cp(b[1], b[2])), w[0], n0(cp(w[1], w[2]))) if w and b and w != b else 'Harcama tek türde toplanmış.', src, call=('warn', 'Uygulama dönüşümleri kurulum bazlıdır; satış kampanyalarıyla doğrudan karşılaştırılamaz.') if 'Uygulama' in types and len(types) > 1 else None)
        s3 = sum(x['cost'] for x in d.camp[:3]) / d.T['cost']; Q = [x for x in d.camp if not app(x)]; bad = [x for x in Q if d.tone(x['cost'], x['conversions']) == CRIT]; ok = [x for x in Q if d.tone(x['cost'], x['conversions']) == GOOD]; lim = '%s %s' % (d.barsrc, n0(d.bar)) if d.bar else ''
        L = 22; srt = sorted([x for x in Q[:L] if x['conversions']], key=lambda x: x['cost'] / x['conversions']); edge = (sorted(x['cost'] / x['conversions'] for x in srt)[int(len(srt) * .85)] * 1.6) if srt else None
        if len(d.camp) > 1 or d.p == 'google': d.add('camps', 'Kampanya performansı', '%s harcandı, tek dönüşüm kaydı yok: önce ölçümü kontrol edin' % tl(d.T['cost']) if not d.T['conv'] else cap(('En büyük 3 kampanya harcamanın %s\'ini alıyor; ' % pct(s3) if len(d.camp) > 4 else '') + ('Tek kampanya var ve %s kesin üstünde' % d.over if bad and len(Q) == 1 else '%d kampanya %s kesin üstünde' % (len(bad), d.over) if bad else 'sınırı kesin aşan kampanya yok' if d.barsrc.startswith('izin') else 'ortalamadan kesin pahalı kampanya yok')),
              [('Harcama', bars([(short(x['campaign']), x['cost'], d.tc[x['type']], tl(x['cost']), '%s\nHarcama %s · Dönüşüm %s · Dönüşüm başına %s' % (x['campaign'], tl(x['cost']), n0(x['conversions']), n0(cp(x['cost'], x['conversions'])))) for x in d.camp[:L]], 44) + (leg([(c, k) for k, c in d.tc.items()]) if len(d.tc) > 1 else '')),
               ('Dönüşüm başına maliyet · ' + lim, bars([(short(x['campaign'], 32), x['cost'] / x['conversions'], d.tone(x['cost'], x['conversions']), n0(x['cost'] / x['conversions'])) for x in srt], 46, edge) + d.tleg())],
              ('En verimlisi %s (%s). ' % (short(srt[0]['campaign']), n0(srt[0]['cost'] / srt[0]['conversions'])) if len(srt) > 1 else '') + ('Kesin pahalı olanlar: %s.' % ', '.join('%s (%s)' % (short(x['campaign'], 26), n0(cp(x['cost'], x['conversions']))) for x in bad[:4]) if bad else 'Hiçbiri kanıtlanmış biçimde sınırı aşmıyor.' if d.T['conv'] else 'Dönüşüm sütunu sıfır. Bu bir performans sonucu değil, ölçüm sorunu olabilir.'), src,
              caps=['Harcayan %s kampanya var.%s' % (n0(len(d.camp)), ' İlk %d gösteriliyor.' % L if len(d.camp) > L else ''), 'Kırmızı ve yeşil, yalnız örnek büyüklüğü yeterliyse kullanılır.'], wide=True)
        idle = [x for x in d.allcamp if not x['cost']]; pts = [(short(x['campaign'], 24), x['cost'], x['cost'] / x['conversions'], d.tc[x['type']], '%s\nHarcama %s · Dönüşüm başına %s' % (x['campaign'], tl(x['cost']), n0(x['cost'] / x['conversions']))) for x in Q if x['conversions'] >= 1]
        if len(pts) >= 4 and d.bar:
            up = [x for x in Q if x['conversions'] and x['cost'] / x['conversions'] > d.bar]; share = sum(x['cost'] for x in up) / d.T['scost']
            side = [('Envanter', bars([('Harcayan', len(d.camp), 'var(--s3)', n0(len(d.camp))), ('Harcamayan', len(idle), CRIT, n0(len(idle)))], 40) if idle else '')]
            if not idle: side = []
            d.add('scatter', 'Harcama ve verimlilik', 'Paranın %s\'i %s üstündeki kampanyalarda' % (pct(share), d.over), [('Harcama (yatay) ve dönüşüm başına maliyet (dikey, logaritmik)', scatter(pts, d.bar, '%s %s' % (d.barsrc, trn(d.bar))))] + side, 'Çizginin üstündeki büyük daireler bütçeyi sınırdan pahalı kullanıyor: %s.' % ', '.join('%s' % short(x['campaign'], 26) for x in up[:4]) if up else 'Tüm kampanyalar çizginin altında.', src, wide='21')

    def trend(d):
        t = d.D.find(['date'], ['cost', 'conversions'])
        if not t: return
        g = {x['date']: x for x in group(getattr(t, 'full', t.rows), ['date'], SUM)}; ds = sorted(g); k0 = cp(sum(x['cost'] for x in g.values()), sum(x['conversions'] for x in g.values()))
        out = [x for x in ds[:-3] if k0 and not g[x]['conversions'] and g[x]['cost'] > 10 * k0]; ds = [x for x in ds if x not in out]      # full-spend days with no conversion at all: tracking was down
        if len(ds) < 14: return
        W = [ds[max(0, i - 6):i + 1] for i in range(6, len(ds))]; c = [sum(g[x]['cost'] for x in w) / len(w) for w in W]; k = [cp(sum(g[x]['cost'] for x in w), sum(g[x]['conversions'] for x in w)) for w in W]; lab = [w[-1].strftime('%d.%m') for w in W]
        n = min(28, len(ds) // 2 // 7 * 7 or 7); a, b = ds[-2 * n:-n], ds[-n:]; A0 = [sum(g[x][m] for x in a) for m in ('cost', 'conversions')]; B0 = [sum(g[x][m] for x in b) for m in ('cost', 'conversions')]; ka, kb = cp(*A0), cp(*B0); keep(n)
        if not ka or not kb: return
        ch = kb / ka - 1; p = A.rate_ratio_p(B0[1], B0[0], A0[1], A0[0], 1.5); word = 'arttı' if ch > 0 else 'düştü'; move = 'Dönüşüm başına maliyet son %d günde %s %s' % (n, pct(abs(ch)), word) if p < .1 else 'Dönüşüm başına maliyet son %d günde anlamlı değişmedi' % n
        d.add('trend', 'Zaman içinde', '%s: %s\'den %s\'e' % (move, n0(ka), n0(kb)), [('Dönüşüm başına maliyet, 7 günlük ortalama', line([('Dönüşüm başına maliyet', 'var(--s2)', k)] + ([('Sınır', 'var(--ink3)', [d.bar] * len(k))] if d.bar else []), lab, cmp_)), ('Günlük harcama, 7 günlük ortalama', line([('Harcama', 'var(--s1)', c)], lab, cmp_))],
              'Önceki %d gün %s, son %d gün %s. Günlük harcama %s\'den %s\'e.' % (n, n0(ka), n, n0(kb), cmp_(A0[0] / n), cmp_(B0[0] / n)), d.D.src(t), caps=['Dosyadaki son %d gün dışarıda: o günlerin dönüşümleri hâlâ geliyor.' % d.a.cut if d.a.cut else 'Son günler dönüşüm gecikmesi nedeniyle olduğundan pahalı görünebilir.'], call=('crit', 'Şu günlerde normal harcamaya rağmen hiç dönüşüm yok: %s. Ölçüm kesintisi sayılıp karşılaştırmadan çıkarıldı.' % ', '.join(x.strftime('%d.%m') for x in out[:8])) if out else None)

    # ---- one-dimension helper
    def simple(d, key, eyebrow, dims, title, label=lambda r, k: str(tr(r[k[0]])), n=14, h1='Harcama', h2='Dönüşüm başına maliyet', order=None, column=False, ban=()):
        t = d.D.find(dims, ['cost'], ban)
        if not t: return None
        g = [x for x in group(t.rows, dims, SUM) if x['cost'] > 0 and all(x[k] for k in dims)]
        if len(g) < 2: return None
        g.sort(key=order or (lambda x: -x['cost'])); T = sum(x['cost'] for x in g); V = sum(x['conversions'] for x in g); avg = cp(T, V); has = V > 0; S = g[:n]; R1 = [(label(x, dims), x['cost'], 'var(--s1)', tl(x['cost']) if not column else cmp_(x['cost']), '%s\n%s · harcamanın %s\'i · %s dönüşüm' % (label(x, dims), tl(x['cost']), pct(x['cost'] / T), n0(x['conversions']))) for x in S]; f = cols if column else bars
        P = [(h1, f(R1))] + ([(h2 + ' · ortalama ' + n0(avg), f([(label(x, dims), cp(x['cost'], x['conversions']) or 0, d.tone(x['cost'], x['conversions'], avg), n0(cp(x['cost'], x['conversions']))) for x in S]))] if has else [])
        top = max(g, key=lambda x: x['cost']); sure = [x for x in g if d.tone(x['cost'], x['conversions'], avg) == CRIT] if has else []; best = [x for x in g if d.tone(x['cost'], x['conversions'], avg) == GOOD] if has else []
        says = 'En çok harcayan %s (%s).' % (label(top, dims), pct(top['cost'] / T)) + (' Ortalamadan kesin ucuz: %s.' % ', '.join(label(x, dims) for x in best[:3]) if best else '') + (' Kesin pahalı: %s.' % ', '.join(label(x, dims) for x in sure[:3]) if sure else '')
        ttl = title(top, T, best, sure) if callable(title) else title
        cost = lambda x: n0(cp(x['cost'], x['conversions'])); b = min(best, key=lambda x: x['cost'] / x['conversions'], default=None); z = max([x for x in sure if x['conversions']], key=lambda x: x['cost'], default=None)
        if b and b is not top: ttl += '; %s kesin daha ucuz (%s\'e karşı %s)' % (label(b, dims), cost(b), n0(avg))
        elif z and z is not top: ttl += '; %s kesin daha pahalı (%s\'e karşı %s)' % (label(z, dims), cost(z), n0(avg))
        d.add(key, eyebrow, ttl, P, says, d.D.src(t), caps=['', 'Yeşil ve kırmızı, ortalamadan farkı kanıtlanmış olanlardır.'] if has else []); return g, t

    def build(d):
        d.campaigns(); d.trend(); getattr(d, 'pf_' + ('google' if d.p == 'google' else 'social'))(); return d

    # ---- Google-only reports
    def pf_google(d):
        d.events_slides(); D = d.D
        t = D.find(['campaign', 'adgroup'], ['cost'])
        if t: d.adgroups(t)
        t = next((x for x in D.tabs if {'keyword', 'cost'} <= getattr(x, 'cols', set()) and 'search_term' not in x.cols), None)
        if t:
            M = {'EXACT': 'Tam', 'PHRASE': 'Sıralı', 'BROAD': 'Geniş'}; mt = lambda r: next((v for k, v in M.items() if k in str(r.get('match_type') or '').upper()), 'Belirsiz'); R = [dict(r, m=mt(r)) for r in t.rows]; g = sorted(group(R, ['m'], SUM), key=lambda x: -x['cost']); T = sum(x['cost'] for x in g); z = [r for r in t.rows if num(r, 'cost') > 0 and not num(r, 'conversions')]; kw = sorted(group(R, ['keyword', 'm'], SUM), key=lambda x: -x['cost'])[:12]; b = g[0]; e = next((x for x in g if x['m'] == 'Tam'), None); st = Counter(tr(r.get('kw_status') or r.get('status')) for r in t.rows if r.get('kw_status') or r.get('status'))
            tail = ' ve maliyeti tam eşlemenin %s katı' % dec(cp(b['cost'], b['conversions']) / cp(e['cost'], e['conversions'])) if e and e is not b and b['conversions'] and e['conversions'] else ''
            d.add('keywords', 'Anahtar kelimeler', 'Harcamanın %s\'i %s eşlemede%s' % (pct(b['cost'] / T), b['m'].lower(), tail), [('Eşleme türü', bars([(x['m'], x['cost'], 'var(--s1)', '%s · %s' % (tl(x['cost']), pct(x['cost'] / T))) for x in g], 20) + '<h3 class="mt">Dönüşüm başına maliyet</h3>' + bars([(x['m'], cp(x['cost'], x['conversions']) or 0, d.tone(x['cost'], x['conversions']), n0(cp(x['cost'], x['conversions']))) for x in g], 20) + ('<h3 class="mt">Kelime durumu</h3>' + bars([(k, v, NEU, n0(v)) for k, v in st.most_common(5)], 34) if len(st) > 1 else '')),
                  ('En çok harcayan kelimeler', table(['Kelime', 'Eşleme', 'Harcama', 'Dönüşüm', 'Maliyet'], [[E(x['keyword']), x['m'], cmp_(x['cost']), n0(x['conversions']), red(n0(cp(x['cost'], x['conversions'])), d.tone(x['cost'], x['conversions']) == CRIT)] for x in kw]))], '%s kelime %s harcayıp dönüşüm getirmedi (harcamanın %s\'i).' % (n0(len(z)), tl(sum(num(r, 'cost') for r in z)), pct(sum(num(r, 'cost') for r in z) / T)) if z else 'En çok harcayan kelime "%s".' % kw[0]['keyword'], D.src(t))
        t = next((x for x in D.tabs if {'search_term', 'cost'} <= getattr(x, 'cols', set())), None)
        if t: d.terms(t)
        t = next((x for x in D.tabs if 'ad_type' in getattr(x, 'cols', set()) and 'cost' in x.cols), None)
        if t:
            g = sorted(group(t.rows, ['ad_type'], SUM), key=lambda x: -x['cost']); T = sum(x['cost'] for x in g) or 1; st = Counter(tr(r.get('ad_status') or r.get('status') or '?') for r in t.rows); P = [('Reklam türüne göre harcama', bars([(tr(x['ad_type']), x['cost'], 'var(--s1)', tl(x['cost'])) for x in g if x['cost']], 44))]; says = '%s harcamanın %s\'ini taşıyor.' % (tr(g[0]['ad_type']), pct(g[0]['cost'] / T)); ttl = says[:-1]
            if len(st) > 1: P.append(('Reklam durumu (%s reklam)' % n0(len(t.rows)), stack([(k, v, COL[i % 7], n0(v)) for i, (k, v) in enumerate(st.most_common(5))]) + '<h3 class="mt">Listedeki türler</h3>' + bars([(k, v, 'var(--s7)', n0(v)) for k, v in Counter(tr(r['ad_type']) for r in t.rows).most_common(7)], 46)))
            if 'adgroup' in t.cols:
                q = Counter((r.get('campaign'), r['adgroup']) for r in t.rows if num(r, 'cost') > 0 and re.search('responsive search|esnek arama|duyarli arama', fold(r['ad_type']))); one = sum(1 for v in q.values() if v == 1)
                if q: ttl = 'Harcayan %s reklam grubunun %s tek arama reklamı var: mesaj testi yok' % (n0(len(q)), 'hepsinde' if one == len(q) else n0(one) + '\'inde') if one > .6 * len(q) else ttl; says += ' %s grubun %s tek reklamla çalışıyor.' % (n0(len(q)), 'hepsi' if one == len(q) else n0(one) + '\'i')
            d.add('ads', 'Reklamlar', ttl, P, says, D.src(t))
        d.landing()
        t = next((x for x in D.tabs if 'asset' in getattr(x, 'cols', set())), None)
        if t:
            m = 'conversions' if 'conversions' in t.cols else 'installs'; TT = {'headline': 'Başlık', 'description': 'Açıklama', 'youtube video': 'Video', 'horizontal image': 'Yatay görsel'}; g = sorted(group(t.rows, ['asset_type'], SUM), key=lambda x: -x[m]) if 'asset_type' in t.cols else []; top = sorted(t.rows, key=lambda r: -num(r, m))[:10]; nm = lambda x: TT.get(fold(x), x)
            d.add('assets', 'Varlıklar', ('Kazanan mesaj: "%s"' if not top[0].get('asset_type') or re.search('headline|baslik|description|aciklama', fold(top[0]['asset_type'])) else 'En çok dönüşüm getiren varlık: %s') % str(top[0]['asset'])[:60], ([('Varlık türüne göre dönüşüm', bars([(nm(x['asset_type']), x[m], 'var(--s3)', n0(x[m])) for x in g if x[m]], 34))] if g else []) + [('En çok dönüşüm getiren varlıklar', table(['Varlık', 'Dönüşüm'] + (['Kurulum'] if 'installs' in t.cols else []), [[E(str(r['asset'])[:70]), n0(num(r, m))] + ([n0(num(r, 'installs'))] if 'installs' in t.cols else []) for r in top]))], 'İlk sıradaki varlık %s dönüşümle öne çıkıyor.' % n0(num(top[0], m)), D.src(t))
        t = next((x for x in D.tabs if 'segment' in getattr(x, 'cols', set())), None)
        if t:
            L = lambda s: 'Yeniden pazarlama / ziyaretçi' if re.search('remarketing|visitor|ziyaret|viewers|all users|izleyen', fold(s)) else 'Müşteri listesi' if re.search('customer|musteri|abone', fold(s)) else 'Listede olmayan' if re.search('not in|listede olma|outside|unknown', fold(s)) or not s else 'Özel segment' if re.search('custom|ozel', fold(s)) else 'Hazır segment (ilgi / pazar)'
            R = [dict(r, c=L(r['segment'])) for r in t.rows]; g = sorted(group(R, ['c'], SUM), key=lambda x: -x['cost']); T = sum(x['cost'] for x in g) or 1; P = [('Kitle grubuna göre harcama', bars([(x['c'], x['cost'], 'var(--s1)', tl(x['cost'])) for x in g], 46))]; cust = any(x['c'] == 'Müşteri listesi' for x in g)
            if 'targeting' in t.cols: q = sorted(group(t.rows, ['targeting'], SUM), key=lambda x: -x['cost']); P.append(('Hedefleme ayarı', stack([(tr(x['targeting']) or '?', x['cost'], COL[i], tl(x['cost'])) for i, x in enumerate(q)])))
            d.add('audiences', 'Kitleler', 'Harcamanın %s\'i "%s" grubunda%s' % (pct(g[0]['cost'] / T), g[0]['c'].lower(), '' if cust else '; müşteri listesi görünmüyor'), P, '%s kitle satırı var. %s' % (n0(len(t.rows)), 'Müşteri listesi kullanılıyor.' if cust else 'Mevcut müşterileri hariç tutan bir liste görünmüyor.'), D.src(t))
        t = next((x for x in D.tabs if 'rival' in getattr(x, 'cols', set())), None)
        if t:
            me = lambda r: fold(r['rival']) in ('you', 'siz', 'sen'); R = sorted(t.rows, key=lambda r: (not me(r), -num(r, 'overlap')))[:6]; nm = lambda r: 'Siz' if me(r) else r['rival']; M = [('overlap', 'Aynı açık artırmaya girme'), ('pos_above', 'Sizi geçme'), ('top_rate', 'Sayfa üstü'), ('abs_top', 'En üst sıra'), ('outrank', 'Sizin geçme payınız'), ('is_share', 'Gösterim payı')]; P = []
            for f, lab in M:
                q = [(nm(r), r[f], COL[i], pct(r[f], 1)) for i, r in enumerate(R) if r.get(f) is not None and not (me(r) and f in ('overlap', 'pos_above', 'outrank'))]
                if len(q) >= 1 and f in t.cols: P.append((lab, bars([x[:3] + ('&lt;%10',) if f == 'is_share' and x[1] == .1 else x for x in q], 36, max(x[1] for x in q) * 1.15 or 1)))
            r = max([r for r in R if not me(r)], key=lambda r: num(r, 'pos_above'), default=None)
            if r and P: d.add('auction', 'Açık artırma', '%s aynı aramalarda sizi %s oranında geçiyor' % (r['rival'], pct(num(r, 'pos_above'), 1)), P, 'En sık karşılaşılan rakip %s.' % max([x for x in R if not me(x)], key=lambda x: num(x, 'overlap'))['rival'], D.src(t))
        d.breakdowns()
        t = next((x for x in D.tabs if 'opt_score' in getattr(x, 'cols', set())), None)
        if t:
            R = sorted([(r.get('campaign') or '?', r['opt_score'] * (1 if (r['opt_score'] or 0) > 1.5 else 100)) for r in t.rows if r.get('opt_score')], key=lambda x: x[1])
            if len(R) > 1: d.add('optscore', 'Optimizasyon skoru', 'Skorlar %s ile %s arasında; bu bir performans ölçüsü değil' % (dec(R[0][1], 0), dec(R[-1][1], 0)), [('Kampanya bazında skor · ortalama ' + dec(sum(x[1] for x in R) / len(R), 0), bars([(short(n, 44), v, WARN if v < 75 else 'var(--s1)', dec(v)) for n, v in R[:24]], 46, 100))], 'En düşük skor %s kampanyasında (%s).' % (short(R[0][0]), dec(R[0][1])), D.src(t))
        ch = [x for x in D.tabs if 'network' in getattr(x, 'cols', set()) and 'cost' in x.cols and not {'search_term', 'keyword'} & x.cols]
        if ch: d.simple('channels', 'Performance Max kanalları', ['network'], lambda top, T, b, s: 'PMax parasının %s\'i %s kanalında' % (pct(top['cost'] / T), tr(top['network'])))
        d.placements()

    def adgroups(d, t):
        g = sorted([x for x in group(t.rows, ['campaign', 'adgroup'], SUM)], key=lambda x: -x['cost']); S = [x for x in g if x['cost'] > 0]
        if len(S) < 3: return
        T = sum(x['cost'] for x in S); st = Counter(tr(r.get('ag_status') or r.get('status')) for r in t.rows if r.get('ag_status') or r.get('status')); z = [x for x in S if not x['conversions'] and d.bar and x['cost'] > 3 * d.bar]; app = {x['campaign'] for x in d.camp if x['type'] == 'Uygulama'}; top = [x for x in S if x['campaign'] not in app][:14]; sh = sum(x['cost'] for x in S[:10]) / T
        P = [('En çok harcayan gruplar · renk = maliyet', bars([('%s · %s' % (str(x['adgroup'])[:26], short(x['campaign'], 16)), x['cost'], d.tone(x['cost'], x['conversions']), '%s · %s' % (tl(x['cost']), n0(cp(x['cost'], x['conversions'])))) for x in top], 48) + d.tleg())]
        if len(st) > 1: P.insert(0, ('Grup durumu', donut([(k, v, COL[i % 7], n0(v)) for i, (k, v) in enumerate(st.most_common(5))], n0(sum(st.values())), 'grup')))
        d.add('adgroups', 'Reklam grupları', ('%s grubun %s\'i harcadı; paranın %s\'i ilk 10 grupta' % (n0(len(g)), n0(len(S)), pct(sh)) if len(S) > 10 else '%s grubun %s\'i harcadı; en büyüğü paranın %s\'ini alıyor' % (n0(len(g)), n0(len(S)), pct(S[0]['cost'] / T))), P, 'En çok harcayan grup %s (%s dönüşüm başına).' % (top[0]['adgroup'], n0(cp(top[0]['cost'], top[0]['conversions']))), d.D.src(t), call=('crit', '%s grup, sınırın 3 katından fazla harcayıp hiç dönüşüm getirmedi: toplam %s (örn. %s).' % (n0(len(z)), tl(sum(x['cost'] for x in z)), z[0]['adgroup'])) if z else None, wide=True)

    def terms(d, t):
        import math
        g = sorted([x for x in group(t.rows, ['search_term'], SUM) if x['cost'] > 0], key=lambda x: -x['cost']); T = sum(x['cost'] for x in g); V = sum(x['conversions'] for x in g); n = len(g); cum, pts = 0, {}
        marks = sorted({m for m in (1, 10, 30, 100, 300, 1000, 3000, 10000, 30000, 100000) if m < n} | {n})
        for i, x in enumerate(g, 1):
            cum += x['cost']
            if i in marks: pts[i] = cum / T
        W, H, m = 560, 240, (44, 14, 14, 34); X = lambda k: m[0] + math.log10(k) / max(.01, math.log10(n)) * (W - m[0] - m[1]); Y = lambda v: H - m[3] - v * (H - m[2] - m[3])
        svg = '<svg class="ln" viewBox="0 0 %d %d" role="img" aria-label="Kümülatif harcama">' % (W, H) + ''.join('<line x1="%d" x2="%d" y1="%.1f" y2="%.1f" stroke="var(--grid)"/><text x="%d" y="%.1f" text-anchor="end" font-size="10">%%%d</text>' % (m[0], W - m[1], Y(k / 4), Y(k / 4), m[0] - 6, Y(k / 4) + 3, k * 25) for k in range(5)) + '<polyline fill="none" stroke="var(--s1)" stroke-width="2.5" points="%s"/>' % ' '.join('%.1f,%.1f' % (X(k), Y(v)) for k, v in pts.items()) + ''.join('<circle cx="%.1f" cy="%.1f" r="4.5" fill="var(--s1)" stroke="var(--surf2)" stroke-width="2" data-tip="İlk %s terim: harcamanın %s"/>' % (X(k), Y(v), n0(k), pct(v)) for k, v in pts.items()) + ''.join('<text x="%.1f" y="%d" text-anchor="middle" font-size="10">%s</text>' % (X(k), H - 12, cmp_(k)) for k in list(pts)[::2]) + '</svg>'
        z = A.zero_tail(t.rows, ['search_term'], d.bar); brand = [x.strip() for x in d.a.brand.split(',') if x.strip()]; riv = [x.strip() for x in d.a.rivals.split(',') if x.strip()]; has = lambda q, L: any(fold(b).replace(' ', '') in fold(q).replace(' ', '') for b in L)
        cat = lambda q: 'Kendi markanız' if has(q, brand) else 'Rakipler' if has(q, riv) else 'Bedava / kaçak arayan' if re.search(r'\b(bedava|ucretsiz|free|crack|torrent|korsan|apk|hile|full izle|indir)\b', fold(q)) else 'Diğer'
        C = sorted(group([dict(r, k=cat(r['search_term'])) for r in t.rows], ['k'], SUM), key=lambda x: -x['cost']); src = 'match_source' if 'match_source' in t.cols else 'match_type' if 'match_type' in t.cols else None; P = [('Kümülatif harcama (terim sayısı, logaritmik)', svg + '<p class="lead sm">%s terim, %s. Dönüşümsüz terimler harcamanın %s\'i; bu hacimde yaklaşık %s\'i şansla da olurdu.</p>' % (n0(n), tl(T), pct(z['zero_cost'] / z['cost']), pct(z['zero_cost_by_chance'] / z['cost'])))] if z else []
        inner = ''
        if src: inner = table(['Kaynak', 'Harcama', 'Dönüşüm', 'Maliyet'], [[E(tr(x[src]) or '?'), cmp_(x['cost']), n0(x['conversions']), red(n0(cp(x['cost'], x['conversions'])), d.tone(x['cost'], x['conversions']) == CRIT)] for x in sorted(group(t.rows, [src], SUM), key=lambda x: -x['cost']) if x['cost']])
        inner += '<h3 class="mt">Arayan ne istiyor?</h3>' + bars([(x['k'], x['cost'], {'Kendi markanız': 'var(--s3)', 'Diğer': 'var(--s1)'}.get(x['k'], 'var(--s8)'), '%s · %s' % (tl(x['cost']), n0(cp(x['cost'], x['conversions'])))) for x in C], 38); P.append(('Harcama ve maliyet', inner)); b = next((x for x in C if x['k'] == 'Kendi markanız'), None); f = next((k for k in (1000, 100, 10) if k in pts), None)
        says = ('Kendi markanız harcamanın %s\'i ile dönüşümlerin %s\'ini getiriyor. ' % (pct(b['cost'] / T), pct(b['conversions'] / V if V else 0)) if b else 'Marka kelimeleri verilmediği için marka payı ayrılamadı. ') + ' '.join('%s: %s, dönüşüm başına %s.' % (x['k'], tl(x['cost']), n0(cp(x['cost'], x['conversions']))) for x in C if x['k'] in ('Rakipler', 'Bedava / kaçak arayan'))
        d.add('terms', 'Arama terimleri', ('İlk %s arama harcamanın %s\'i; gerisi uzun kuyrukta' % (n0(f), pct(pts[f])) if f else 'Harcama %s farklı aramaya dağılıyor' % n0(n)), P, says, d.D.src(t))

    def landing(d):
        t = next((x for x in d.D.tabs if 'url' in getattr(x, 'cols', set()) and 'cost' in x.cols and not {'search_term', 'keyword', 'placement'} & x.cols), None)
        if not t: return
        cl = lambda u: re.sub(r'^(https?://)?(www\.)?', '', str(u)).split('?')[0].rstrip('/') or '/'; R = sorted([x for x in group([dict(r, u=cl(r['url'])) for r in t.rows], ['u'], SUM) if x['cost'] > 0], key=lambda x: -x['cost']); T = sum(x['cost'] for x in R)
        if len(R) < 2: return
        has = sum(x['conversions'] for x in R) > 0; c = 'link_clicks' if sum(x['link_clicks'] for x in R) else 'clicks'; host = Counter(x['u'].split('/')[0] for x in R).most_common(1)[0][0]; lab = lambda x: (x['u'].replace(host, '') or 'ana sayfa')[-46:]
        to = lambda x: 'ana sayfaya' if lab(x) == 'ana sayfa' else lab(x) + ' sayfasına'
        P = [('Sayfaya göre harcama (%s)' % (n0(len(R)) + (' sayfadan ilk 12' if len(R) > 12 else ' sayfa')), bars([(lab(x), x['cost'], 'var(--s1)' if x['u'].startswith(host) else 'var(--s3)', '%s · %s tık' % (tl(x['cost']), cmp_(x[c]))) for x in R[:12]], 44))] + ([('Dönüşüm başına maliyet', bars([(lab(x), cp(x['cost'], x['conversions']) or 0, d.tone(x['cost'], x['conversions']), n0(cp(x['cost'], x['conversions']))) for x in R[:12]], 46) + d.tleg())] if has else [])
        d.add('landing', 'Açılış sayfaları', 'Harcamanın %s\'i %s gidiyor, %s\'i %s' % (pct(R[0]['cost'] / T), to(R[0]), pct(R[1]['cost'] / T), to(R[1])), P, 'İlk iki sayfa harcamanın %s\'ini alıyor.' % pct((R[0]['cost'] + R[1]['cost']) / T), d.D.src(t))

    # ---- breakdowns shared by all platforms
    def breakdowns(d):
        D = d.D; ag = lambda s: 'Bilinmiyor' if re.search('unknown|undetermined|unspecified|bilinmi', fold(s)) else re.sub(r'(\d+)_(\d+)$', r'\1–\2', re.sub(r'(\d+)_UP$', r'\1+', str(s).replace('AGE_RANGE_', ''))).replace(' - ', '–'); G = {'female': 'Kadın', 'male': 'Erkek', 'kadin': 'Kadın', 'erkek': 'Erkek', 'women': 'Kadın', 'men': 'Erkek'}; gn = lambda s: G.get(fold(s), 'Bilinmiyor')
        t = D.find(['age', 'gender'], ['cost']); u = t or D.find(['age'], ['cost']); im = None if u else D.find(['age', 'gender'], ['impressions']) or D.find(['age'], ['impressions'])
        if u:
            R = [dict(r, age=ag(r['age'])) for r in u.rows if r.get('age')]; g = sorted([x for x in group(R, ['age'], SUM) if x['cost']], key=lambda x: (x['age'] == 'Bilinmiyor', x['age'])); T, V = sum(x['cost'] for x in g), sum(x['conversions'] for x in g); avg = cp(T, V)
            if len(g) > 1 and avg:
                P = [('Yaşa göre harcama', cols([(x['age'], x['cost'], NEU if x['age'] == 'Bilinmiyor' else 'var(--s1)', cmp_(x['cost'])) for x in g])), ('Yaşa göre maliyet · ortalama ' + n0(avg), cols([(x['age'], cp(x['cost'], x['conversions']) or 0, d.tone(x['cost'], x['conversions'], avg), n0(cp(x['cost'], x['conversions']))) for x in g]))]; tail = ''
                if t:
                    H = {(gn(x['gender']), x['age']): x for x in group(R, ['gender', 'age'], SUM)}; H2 = defaultdict(lambda: [0, 0])
                    for (a, b), x in H.items(): H2[(a, b)][0] += x['cost']; H2[(a, b)][1] += x['conversions']
                    ages = [x['age'] for x in g if x['age'] != 'Bilinmiyor']
                    def c(a, b):
                        k, v = H2[(a, b)]; q = cp(k, v)
                        if not q: return '<td class="n">-</td>'
                        w = min(abs(q - avg) / avg, .7) * 60 if d.tone(k, v, avg) in (CRIT, GOOD) else 0; return '<td class="n" style="background:color-mix(in oklab,%s %d%%,var(--surf2))" data-tip="%s %s: harcama %s, %s dönüşüm">%s</td>' % ('var(--s8)' if q > avg else 'var(--s3)', w, a, E(b), tl(k), n0(v), n0(q))
                    tail = '<div class="panel"><h3>Cinsiyet × yaş: maliyet (renk yalnız kanıtlanmış farklarda)</h3><div class="tw"><table><tr><th></th>%s</tr>%s</table></div></div>' % (''.join('<th class="n">%s</th>' % E(a) for a in ages), ''.join('<tr><td><b>%s</b></td>%s</tr>' % (s, ''.join(c(s, a) for a in ages)) for s in ('Kadın', 'Erkek')))
                gt = None if t else D.find(['gender'], ['cost'])
                if gt:
                    z = sorted(group([dict(r, gender=gn(r['gender'])) for r in gt.rows if r.get('gender')], ['gender'], SUM), key=lambda x: -x['cost']); P.append(('Cinsiyet', table(['Cinsiyet', 'Harcama', 'Dönüşüm', 'Maliyet'], [[x['gender'], cmp_(x['cost']), n0(x['conversions']), n0(cp(x['cost'], x['conversions']))] for x in z if x['cost']])))
                q = [x for x in g if x['age'] != 'Bilinmiyor' and x['conversions']]; b = min(q, key=lambda x: x['cost'] / x['conversions']); w = max(q, key=lambda x: x['cost'] / x['conversions']); un = next((x for x in g if x['age'] == 'Bilinmiyor'), None)
                d.add('agegender', 'Yaş ve cinsiyet', ('%s yaş en verimli (%s); %s yaş en pahalı (%s)' % (b['age'], n0(cp(b['cost'], b['conversions'])), w['age'], n0(cp(w['cost'], w['conversions']))) if any(d.tone(x['cost'], x['conversions'], avg) in (GOOD, CRIT) for x in q) else 'Yaş grupları arasında kanıtlanmış maliyet farkı yok'), P, ('Harcamanın %s\'i yaşı bilinmeyen kitlede. ' % pct(un['cost'] / T) if un else '') + 'En çok harcanan yaş %s.' % max(q, key=lambda x: x['cost'])['age'], D.src(u), tail=tail)
        elif im:
            g = sorted(group([dict(r, age=ag(r['age'])) for r in im.rows if r.get('age')], ['age'], SUM), key=lambda x: x['age']); T = sum(x['impressions'] for x in g) or 1; top = max(g, key=lambda x: x['impressions']); d.add('agegender', 'Yaş ve cinsiyet', 'Gösterimin %s\'i %s yaş grubunda' % (pct(top['impressions'] / T), top['age']), [('Yaşa göre gösterim', cols([(x['age'], x['impressions'], 'var(--s1)', cmp_(x['impressions'])) for x in g]))], 'Bu dosyada maliyet ve dönüşüm yok, yalnız gösterim var.', D.src(im))
        DV = {'cep telefonlari': 'Mobil', 'cep telefonu': 'Mobil', 'bilgisayarlar': 'Bilgisayar', 'masaustu': 'Bilgisayar', 'tabletler': 'Tablet', 'tv ekranlari': 'TV ekranı', 'mobile': 'Mobil', 'mobile phones': 'Mobil', 'computers': 'Bilgisayar', 'desktop': 'Bilgisayar', 'tablets': 'Tablet', 'tablet': 'Tablet', 'tv screens': 'TV ekranı', 'connected tv': 'TV ekranı', 'android smartphone': 'Android telefon', 'iphone': 'iPhone', 'ipad': 'iPad', 'android tablet': 'Android tablet', 'other': 'Diğer'}; d.simple('devices', 'Cihazlar', ['device'], lambda top, T, b, s: 'Harcamanın %s\'i %s tarafında' % (pct(top['cost'] / T), (lambda v: v if re.search('^(TV|i[A-Z])|Android', v) else v.lower())(DV.get(fold(top['device']).replace('_', ' '), top['device']))), lambda r, k: DV.get(fold(r['device']).replace('_', ' '), r['device']), column=True)
        d.simple('region', 'Bölgeler', ['region'], lambda top, T, b, s: 'Harcamanın %s\'i %s bölgesinde' % (pct(top['cost'] / T), top['region']))
        DN = ['Pzt', 'Sal', 'Çar', 'Per', 'Cum', 'Cmt', 'Paz']; hh = lambda v: int(re.match(r'\d+', str(v)).group()) if re.match(r'\d+', str(v)) else None
        t = next((x for x in D.tabs if {'dow', 'hour'} <= getattr(x, 'cols', set())), None) or next((x for x in D.tabs if 'hour' in getattr(x, 'cols', set())), None)
        if t:
            m = 'impressions' if any(num(r, 'impressions') for r in t.rows) else 'cost'; H = defaultdict(float); C = defaultdict(lambda: [0, 0])
            for r in t.rows:
                h, w = hh(r['hour']), weekday(r.get('dow')) if r.get('dow') else None
                if h is None: continue
                H[(w, h)] += num(r, m); C[h][0] += num(r, 'cost'); C[h][1] += num(r, 'conversions')
            tot = [sum(v for (w, k), v in H.items() if k == h) for h in range(24)]; pk = sorted(range(24), key=lambda h: -tot[h])[:4]; P = []; lab = 'gösterim' if m == 'impressions' else 'harcama'; mx = max(H.values()) or 1
            if any(w is not None for w, _ in H): P.append(('Gün × saat (%s)' % lab, '<div class="tw"><div class="hm"><div></div>%s%s</div></div>' % (''.join('<div class="h">%d</div>' % h for h in range(24)), ''.join('<div class="d">%s</div>' % DN[w] + ''.join('<div class="c" style="background:color-mix(in oklab,var(--s1) %d%%,var(--surf))" data-tip="%s %d:00 · %s"></div>' % (8 + H[(w, h)] / mx * 84, DN[w], h, n0(H[(w, h)])) for h in range(24)) for w in range(7)))))
            P.append(('Saatlik toplam', cols([(h if h % 3 == 0 else '', tot[h], 'var(--s1)', '', '%d:00 · %s' % (h, n0(tot[h]))) for h in range(24)], 150))); V = sum(v[1] for v in C.values())
            if V > 100: avg = sum(v[0] for v in C.values()) / V; P.append(('Saatlik maliyet · ortalama ' + n0(avg), cols([(h if h % 3 == 0 else '', cp(*C[h]) or 0, d.tone(C[h][0], C[h][1], avg), '', '%d:00 · %s' % (h, n0(cp(*C[h])))) for h in range(24)], 150)))
            wd = [sum(v for (w, h), v in H.items() if w == i) for i in range(7)]
            if any(wd): P.append(('Günlük toplam', cols([(DN[i], wd[i], 'var(--s1)', cmp_(wd[i]) if wd[i] < 1e6 else dec(wd[i] / 1e6) + ' Mn') for i in range(7)], 150)))
            keep(*pk); d.add('dayhour', 'Gün ve saat', ('%s %02d:00 ile %02d:00 arasında yoğunlaşıyor' % (cap(lab), min(pk), max(pk) + 1) if max(pk) - min(pk) == 3 else '%s %s saatlerinde yoğunlaşıyor' % (cap(lab), ', '.join('%02d:00' % h for h in sorted(pk)))), P, 'En yoğun saat %02d:00%s.' % (pk[0], ', en yoğun gün %s' % ['pazartesi', 'salı', 'çarşamba', 'perşembe', 'cuma', 'cumartesi', 'pazar'][max(range(7), key=lambda i: wd[i])] if any(wd) else ''), D.src(t), wide='hm', **(dict(miss='Gece saatlerinde hacim azdır, maliyet oynar. Otomatik teklif saat farkını zaten hesaba katar.', act='Saat kapatmayın. Kanıtlanmış bir fark varsa önce iki haftalık testle doğrulayın.') if V > 100 else {}))

    def placements(d):
        T = [x for x in d.D.tabs if 'placement' in getattr(x, 'cols', set())]
        t = next((x for x in T if any(num(r, 'cost') for r in x.rows)), None)
        if t: d.simple('placecost', 'Yerleşimler', ['placement'], lambda top, T, b, s: 'Harcamanın %s\'i %s yerleşiminde' % (pct(top['cost'] / T), top['placement']), n=16); return
        for i, t in enumerate([x for x in T if any(num(r, 'impressions') for r in x.rows)][:3]):
            g = sorted(group(t.rows, ['placement'], SUM), key=lambda x: -x['impressions']); S = sum(x['impressions'] for x in g) or 1; sm = sum(1 for x in g if x['impressions'] <= 10) / len(g); P = [('En çok gösterim alan yerleşimler (toplam %s)' % cmp_(S), bars([(str(x['placement'])[:44], x['impressions'], 'var(--s2)', cmp_(x['impressions'])) for i, x in enumerate(g[:14]) if i < 5 or x['impressions'] > .002 * S], 50) + '<p class="lead sm">%s yerleşim var, %s\'i 10 ve altında gösterim aldı. Maliyet ve dönüşüm sütunu yok.</p>' % (n0(len(g)), pct(sm)))]
            if 'platform' in t.cols and len({r['platform'] for r in t.rows}) > 1: q = sorted(group(t.rows, ['platform'], SUM), key=lambda x: -x['impressions'])[:6]; P.append(('Yerleşim türü', donut([(x['platform'], x['impressions'], COL[k], cmp_(x['impressions'])) for k, x in enumerate(q)], cmp_(S), 'gösterim')))
            d.add('placements' + (':%d' % i if i else ''), 'Yerleşimler · ' + os.path.splitext(os.path.basename(t.path))[0][:40], 'Gösterimin %s\'i tek yerleşimde: %s' % (pct(g[0]['impressions'] / S), str(g[0]['placement'])[:40]), P, 'İlk beş yerleşim gösterimin %s\'ini alıyor.' % pct(sum(x['impressions'] for x in g[:5]) / S), d.D.src(t))

    # ---- Meta and TikTok
    def pf_social(d):
        D = d.D; unit, unit_of, unit_from = ('reklam seti', 'reklam setinin', 'reklam setinden') if d.p == 'meta' else ('reklam grubu', 'reklam grubunun', 'reklam grubundan'); need = 50 if d.p == 'meta' else 25
        t = D.find(['campaign', 'adgroup'], ['cost'])
        if t:
            R = t.rows; days = 7
            if 'date' in t.cols: e = max(r['date'] for r in R); k = 0 if d.a.cut else 3; R = [r for r in R if e - timedelta(days=7 + k) < r['date'] <= e - timedelta(days=k)]
            elif d.a.days: days = d.a.days
            g = sorted([x for x in group(R, ['campaign', 'adgroup'], SUM) if x['cost'] > 0], key=lambda x: -x['cost'])
            if len(g) > 1:
                wk = lambda x: x['conversions'] * 7 / days; T = sum(x['cost'] for x in g); low = [x for x in g if wk(x) < need]; V = sum(wk(x) for x in g); feed = max(1, int(V // need)); keep(need)
                d.add('adsets', cap(unit) + ' yapısı', ('%s %s %s haftada %d dönüşümün altında' % (n0(len(g)), unit_of, 'hepsi' if len(low) == len(g) else n0(len(low)) + '\'i', need) if low else '%s %s hepsi haftada %d dönüşümü geçiyor' % (n0(len(g)), unit_of, need)), [('Haftalık dönüşüm · gereken: %d' % need, bars([(short(x['adgroup'], 34), wk(x), GOOD if wk(x) >= need else WARN, n0(wk(x))) for x in g[:16]], 44)), ('Harcama ve maliyet', table([cap(unit), 'Harcama', 'Dönüşüm', 'Maliyet'], [[E(short(x['adgroup'], 30)), cmp_(x['cost']), n0(x['conversions']), red(n0(cp(x['cost'], x['conversions'])), d.tone(x['cost'], x['conversions']) == CRIT)] for x in g[:12]]))], 'Haftada toplam %s dönüşüm var; bu yaklaşık %s %s besler.' % (n0(V), n0(feed), unit), D.src(t))
        t = D.find(['ad'], ['cost'])
        if t:
            g = sorted([x for x in group(t.rows, ['ad'], SUM) if x['cost'] > 0], key=lambda x: -x['cost']); T = sum(x['cost'] for x in g); S = g[:16]; ck = 'link_clicks' if sum(x['link_clicks'] for x in g) else 'clicks'; bad = [x for x in g if d.tone(x['cost'], x['conversions']) == CRIT]; ok = [x for x in g if d.tone(x['cost'], x['conversions']) == GOOD]; w = 'video' if d.p == 'tiktok' else 'reklam'; home = {}; [home.setdefault(r['ad'], '%s %s' % (r.get('campaign') or '', r.get('adgroup') or '')) for r in t.rows]; nm = lambda x: x['ad'] + (' (yeniden hedefleme)' if captive(home.get(x['ad'], '')) else '')
            if len(g) > 2:
                d.add('topads', cap(w) + 'lar', 'En büyük %s harcamanın %s\'ini alıyor; ' % (w, pct(g[0]['cost'] / T)) + (', '.join(['%s\'i kanıtlanmış %s' % (n0(len(v)), t) for v, t in ((ok, 'ucuz'), (bad, 'pahalı')) if v]) or 'maliyet farkları henüz kanıtlanmış değil'), [('Harcama', bars([(short(x['ad'], 34), x['cost'], 'var(--s1)', '%s · %s' % (tl(x['cost']), pct(x['cost'] / T))) for x in S], 44)), ('Dönüşüm başına maliyet · %s %s' % (d.barsrc, n0(d.bar)), bars([(short(x['ad'], 34), cp(x['cost'], x['conversions']) or 0, d.tone(x['cost'], x['conversions']), n0(cp(x['cost'], x['conversions']))) for x in S], 46) + d.tleg())], ('Sınırın kesin altında: %s. ' % ', '.join(nm(x) for x in ok[:4]) if ok else '') + ('Kesin üstünde: %s.' % ', '.join(nm(x) for x in bad[:4]) if bad else ''), D.src(t), wide=True)
                d.wear(t, w); d.video(t, g, ck, w)
                from adlib import concept
                first = {}; [first.setdefault(concept(x['ad']), short(x['ad'], 34)) for x in g]; idea = lambda x: first[concept(x['ad'])]; cc = Counter(); [cc.update({idea(x): x['cost']}) for x in g]; k = cc.most_common(7); nr = Counter(idea(x) for x in g)
                if len(cc) > 1: d.add('concepts', 'Fikir çeşitliliği', ('%s %s yalnız %s farklı fikirden geliyor; en büyüğü harcamanın %s\'i' % (n0(len(g)), w, n0(len(cc)), pct(k[0][1] / T)) if len(cc) < len(g) else 'Her %s ayrı bir fikir; en büyüğü harcamanın %s\'i' % (w, pct(k[0][1] / T))), [('Fikir başına harcama', donut([(a, v, COL[i % 8], tl(v)) for i, (a, v) in enumerate(k)], n0(len(cc)), 'fikir')), ('Fikir başına %s sayısı' % w, bars([(a, v, 'var(--s7)', n0(v)) for a, v in nr.most_common(8)], 46))], 'En çok para alan fikir "%s".' % k[0][0], D.src(t))
            if ck and sum(x['lpv'] for x in g): d.steps(t, g, ck)
            a = [sum(x[k] for x in g) for k in ('click_conv', 'engage_conv', 'view_conv')]; V = sum(x['conversions'] for x in g)
            if a[2] and V: a[0] = a[0] or max(0, V - a[2] - a[1]); q = [('Tıklama', a[0], 'var(--s3)', n0(a[0])), ('Etkileşim', a[1], 'var(--s4)', n0(a[1])), ('Yalnız görme', a[2], 'var(--s2)', n0(a[2]))]; q = [x for x in q if x[1]]; d.add('attribution', 'Atıf', 'Bildirilen dönüşümlerin %s\'i tıklamadan, yalnız reklamı gören kişilerden' % pct(a[2] / sum(a)), [('Dönüşüm nereden geliyor?', stack(q, 40)), ('Maliyet hangi tanıma göre?', bars([('Tümü dahil', cp(T, sum(a)), 'var(--s1)', n0(cp(T, sum(a)))), ('Yalnız tıklama', cp(T, a[0]), 'var(--s3)', n0(cp(T, a[0])))], 34))], 'Yalnız tıklama sayılırsa dönüşüm başına maliyet %s yerine %s olur.' % (n0(cp(T, sum(a))), n0(cp(T, a[0]))), D.src(t))
        d.simple('segments', 'Yeni ve mevcut müşteri', ['customer_type'], lambda top, T, b, s: 'Harcamanın %s\'i "%s" grubuna gidiyor' % (pct(top['cost'] / T), str(tr(top['customer_type'])).lower()))
        d.simple('identity', 'Reklam kimliği', ['identity'], lambda top, T, b, s: 'Harcamanın %s\'i "%s" üzerinden' % (pct(top['cost'] / T), top['identity']), ban=('ad',)) or d.simple('identity', 'Reklam kimliği', ['identity'], lambda top, T, b, s: 'Harcamanın %s\'i "%s" üzerinden' % (pct(top['cost'] / T), top['identity']))
        t = next((x for x in D.tabs if {'adgroup', 'frequency', 'cost'} <= getattr(x, 'cols', set()) and 'date' not in x.cols), None)
        if t: R = sorted([r for r in t.rows if r.get('frequency')], key=lambda r: -num(r, 'cost'))[:14]; hot = [r for r in R if r['frequency'] > 4]; d.add('frequency', 'Sıklık ve erişim', ('%s %s %s\'inde kişi başı gösterim 4\'ün üstünde' % (n0(len(R)), unit_from, n0(len(hot))) if hot else 'Kişi başı gösterim her yerde 4\'ün altında'), [('Kişi başı gösterim', bars([(short(r['adgroup'], 34), r['frequency'], WARN if r['frequency'] > 4 else 'var(--s1)', dec(r['frequency'])) for r in R], 44))] + ([('Erişim', bars([(short(r['adgroup'], 34), num(r, 'reach'), 'var(--s7)', cmp_(num(r, 'reach'))) for r in R], 44))] if 'reach' in t.cols else []), 'En yüksek sıklık %s (%s).' % (max(R, key=lambda r: r['frequency'])['adgroup'], dec(max(r['frequency'] for r in R))), D.src(t))
        d.placements(); d.breakdowns(); d.landing()
        g = d.X.get('gmv_max')
        if g: k = g.get('incremental_roi'); d.add('gmv', 'TikTok Shop · GMV Max', 'Bildirilen ROI %s; harcama değiştiğinde satış yalnız %s kat değişiyor' % (dec(g['reported_roi']), dec(k)) if k is not None else 'GMV Max ROI %s: organik siparişler dahil' % dec(g['reported_roi']), [('Bildirilen ve tahmini gerçek getiri', bars([('Bildirilen ROI', g['reported_roi'], 'var(--s1)', dec(g['reported_roi']))] + ([('Tahmini ek satış', max(0, k), 'var(--s2)', dec(k))] if k is not None else []) + ([('Hedef', g['roi_target'], NEU, dec(g['roi_target']))] if g.get('roi_target') else []), 40))], 'Harcama %s, bildirilen satış %s.' % (tl(g['cost']), tl(g['reported_revenue'])), 'GMV Max ve mağaza satış raporu')
        d.events_slides()

    def wear(d, t, w):
        F = [f for f in d.X.get('fatigue') or [] if f.get('tired')] or None
        if not F or 'date' not in t.cols: return
        f = max(F, key=lambda f: f['cost']); ck = 'link_clicks' if 'link_clicks' in t.cols else 'clicks'; g = group(getattr(t, 'full', t.rows), ['ad', 'date'], SUM); ds = sorted({x['date'] for x in g}); q = {'a': defaultdict(lambda: [0, 0]), 'o': defaultdict(lambda: [0, 0])}
        for x in g: k = q['a' if x['ad'] == f['ad'] else 'o'][x['date']]; k[0] += x[ck]; k[1] += x['impressions']
        roll = lambda z: [cp(sum(z[x][0] for x in ds[max(0, i - 6):i + 1]), sum(z[x][1] for x in ds[max(0, i - 6):i + 1])) for i in range(6, len(ds))]; al = d.X['fatigue']; now = group(t.rows, ['ad'], ('cost',)); tc = sum(x['cost'] for x in now); sh = {x['ad']: x['cost'] / tc for x in now}; al = [dict(x, share=sh.get(x['ad'], 0)) for x in al]; f = dict(f, share=sh.get(f['ad'], 0)); L = sorted(al, key=lambda x: -x['cost'])[:10]
        d.add('wear', 'Yorulma', 'En büyük %s yaklaşık %s günde bir yarılanıyor ve hâlâ harcamanın %s\'ini alıyor' % (w, n0(f['half_life_days']), pct(f['share'])), [('Tıklama oranı, 7 günlük ortalama', line([(f['ad'][:34], 'var(--s8)', roll(q['a'])), ('Hesabın geri kalanı', 'var(--s1)', roll(q['o']))], [x.strftime('%d.%m') for x in ds[6:]], lambda v: '%' + trn(v * 100, 2))), ('Hesaba göre tıklama oranı değişimi', table([cap(w), 'Pay', 'Değişim', 'Son 7 gün maliyeti'], [[E(short(x['ad'], 30)), pct(x['share']), red(('' if abs(x['ctr_change_vs_account']) < .005 else '-' if x['ctr_change_vs_account'] < 0 else '+') + pct(abs(x['ctr_change_vs_account'])), x['tired']), n0(x['cpa_last7'])] for x in L]))], 'Son 7 günde %s başına maliyeti %s.' % ('dönüşüm', n0(f['cpa_last7'])), d.D.src(t), caps=['Karşılaştırma aynı günlerdeki diğer reklamlarla yapılır; sezon etkisi elenmiştir.'])

    def video(d, t, g, ck, w):
        hk = next((h for h in ('v2s', 'v3s', 'v6s', 'plays') if sum(x[h] for x in g)), None); V = [x for x in g if hk and x[hk] and x['impressions']]
        if len(V) < 2: return
        NM = {'v2s': '2 sn', 'v3s': '3 sn', 'v6s': '6 sn', 'thruplay': 'ThruPlay', 'p25': '%25', 'p50': '%50', 'p75': '%75', 'p100': 'Sonuna kadar', 'plays': 'Oynatma'}; st = [k for k in ('plays', 'v2s', 'v3s', 'v6s', 'p25', 'p50', 'p75', 'thruplay', 'p100') if sum(x[k] for x in V)]; imp = sum(x['impressions'] for x in V); st = sorted(st, key=lambda k: -sum(x[k] for x in V)); hd = next((k for k in ('thruplay', 'p75', 'p100', 'p50') if k in st and k != hk), None); rd = {x['ad']: x['reading'] for x in d.F.get('_diag', [])}
        rate = lambda x: x[hk] / x['impressions']; avg = sum(x[hk] for x in V) / imp; b, z = max(V, key=rate), min(V, key=rate)
        d.add('video', 'Video izlenme', ('Açılış oranı %s ile %s arasında değişiyor: %s en güçlü, %s en zayıf' % (pct(rate(z)), pct(rate(b)), short(b['ad'], 28), short(z['ad'], 28)) if rate(b) > 1.15 * rate(z) else 'Videoların açılış oranı birbirine yakın: ortalama %s' % pct(avg)), [('İzleyicinin ne kadarı kalıyor? (gösterime oran)', cols([(NM[k], sum(x[k] for x in V) / imp, 'var(--s1)', pct(sum(x[k] for x in V) / imp)) for k in st])), (cap(w) + ' bazında', table([cap(w), 'Açılış', 'Kalma' if hd else 'Oynatma', 'Tıklama', 'Maliyet'], [[E(short(x['ad'], 30)), red(pct(rate(x)), rate(x) < .75 * avg), pct(x[hd] / x[hk]) if hd else n0(x['plays']), pct(x[ck] / x['impressions'], 2), n0(cp(x['cost'], x['conversions']))] for x in V[:12]]))], 'Hesap ortalaması %s. Ortalamanın belirgin altında kalanlar kırmızı.' % pct(avg), d.D.src(t))

    def steps(d, t, g, ck):
        N = {ck: 'Tıklama', 'lpv': 'Sayfa görüntüleme', 'atc': 'Sepet', 'ic': 'Ödeme başlatma', 'conversions': 'Dönüşüm'}; S = [k for k in (ck, 'lpv', 'atc', 'ic', 'conversions') if sum(x[k] for x in g)]; v = [sum(x[k] for x in g) for k in S]; P = [('Adım adım (logaritmik)', bars([(N[k], x, 'var(--s3)' if k == 'conversions' else 'var(--s1)', n0(x)) for k, x in zip(S, v)], 36, log=True)), ('Adım geçiş oranı', bars([('%s → %s' % (N[a], N[b]), y / x, 'var(--s7)', pct(y / x, 1)) for a, b, x, y in zip(S, S[1:], v, v[1:])], 52))]
        f = [x for x in d.X.get('funnel') or [] if x.get('change') is not None and x['change'] < -.15 and x['p'] < .02]; w = min(f, key=lambda x: x['change']) if f else None; nm = lambda s: ' → '.join(N.get(p, p) for p in s.split(' -> '))
        d.add('steps', 'Tıklamadan satışa', '%s adımı son dönemde %s kötüleşti' % (nm(w['step']), pct(-w['change'])) if w else 'Ödenen tıklamaların %s\'i sayfaya hiç ulaşmıyor' % pct(1 - v[1] / v[0]) if v[1] / v[0] < .7 else 'Tıklamaların %s\'i sayfaya ulaşıyor, %s\'i dönüşüyor' % (pct(v[1] / v[0]), pct(v[-1] / v[0], 1)), P, ('%s oranı %s\'den %s\'e indi.' % (nm(w['step']), pct(w['before'], 1), pct(w['after'], 1)) if w else 'Son dönemde anlamlı kırılma yok.') + ' Tıklamaların %s\'i sayfaya ulaşıyor.' % pct(v[1] / v[0]), d.D.src(t))

    # ---- events and funnel
    def load_events(d):
        t = next((x for x in d.D.tabs if 'action_name' in getattr(x, 'cols', set()) and 'date' not in x.cols), None)
        if not t: return None
        RX = [('aware', r'youtube|video view|takip|follow|masthead'), ('churn', r'cancel|iptal|churn|unsubscribe|refund|iade'), ('renew', r'renew|yenile|subscription convert|repeat'), ('activation', r'first (play|use|watch)|aktivasyon|activation|ilk (izleme|oyun|kullanim)|watch'), ('crm', r'offline|crm|ltv|cevrimdisi'), ('trial', r'trial|deneme'), ('payinfo', r'payment ?info|odeme bilgi'), ('checkout', r'checkout|odeme basla'), ('cart', r'add ?to ?cart|sepet|select item|paket sec|abone ol|plan sec'), ('purchase', r'purchase|satin al|satis|complete ?payment|subscribe|order|siparis'),
              ('signup', r'sign ?up|registration|kayit|login|giris|uye ol'), ('install', r'install|first open|kurulum|yukleme|indirme'), ('qualified', r'qualified|nitelikli'), ('lead', r'lead|form'), ('view', r'view ?item|view ?content|content view|icerik|search result|urun gor'), ('visit', r'page ?view|session|landing|sayfa|pageview')]
        for r in t.rows:
            s = fold(re.sub(r'(?<=[a-z])(?=[A-Z])', ' ', str(r['action_name']))).replace('_', ' '); al = s + ' ' + fold(r.get('os') or r.get('device') or '') + ' ' + fold(r.get('platform') or '') + ' ' + fold(r.get('act_source') or ''); step = next((k for k, x in RX if re.search(x, s)), None) or next((k for k, x in RX if re.search(x, fold(r.get('act_cat') or ''))), None); stt = fold(r.get('act_status') or r.get('status') or ''); n = r.get('conversions') if r.get('conversions') is not None else r.get('all_conv')
            pl = 'iOS' if re.search(r'\bios\b|iphone|app store', al) else 'Android' if re.search(r'android|google play|\bplay\b', al) else 'Web'
            if re.search('removed|kaldiril|silin', stt): d.removed = getattr(d, 'removed', 0) + 1; continue
            d.ev.append(dict(name=str(r['action_name']), step=step, pl=pl, n=n, val=r.get('conv_value'), prim=not re.search('secondary|ikincil', fold(r.get('act_role') or 'primary')), bad=bool(re.search('misconfig|hatali|no recent|inactive|etkin degil|unverified|dogrulanmamis|dikkat|attention', stt)), src=r.get('act_source') or '', emq=r.get('emq')))
        for e in d.ev:
            e['why'] = 'hatalı yapılandırma' if e['bad'] else 'hiç tetiklenmiyor' if e['n'] is not None and e['n'] <= 1 else 'ana hedefte olmamalı' if e['prim'] and e['step'] in ('renew', 'visit', 'aware', 'view', 'churn') else 'eşleşme puanı düşük (%s)' % trn(e['emq'], 1) if e['emq'] and e['emq'] < 5 else ''
        for pl in ('Web', 'Android', 'iOS'):
            q = {k: max([e['n'] or 0 for e in d.ev if e['pl'] == pl and e['step'] == k] + [0]) for k in ('cart', 'checkout', 'purchase', 'trial')}; end = max(q['purchase'], q['trial'])
            for e in d.ev:
                if e['pl'] == pl and e['step'] == 'checkout' and end and (e['n'] or 0) < .5 * end and not e['why']: e['why'] = 'satın almadan az: eksik tetikleniyor'
            P = [e for e in d.ev if e['pl'] == pl and e['step'] == 'purchase' and (e['n'] or 0) > 5]
            if len(P) > 1:
                hi, lo = max(P, key=lambda e: e['n']), min(P, key=lambda e: e['n'])
                if hi['n'] > 1.3 * lo['n']: lo['why'] = lo['why'] or 'iki kaynak uyuşmuyor (%s / %s)' % (n0(lo['n']), n0(hi['n'])); d.issues.append('%s satın alma iki kaynaktan farklı geliyor: %s ve %s' % (pl, n0(lo['n']), n0(hi['n'])))
                elif sum(e['prim'] for e in P) > 1: lo['why'] = lo['why'] or 'iki ana hedef: çift sayım riski'; d.issues.append('%s tarafında iki satın alma eylemi birden ana hedef' % pl)
        return t

    def events_slides(d):
        if not d.a.funnel: return
        t = d.load_events(); d.evt = t
        if not t: return
        ev = d.ev; P = [e for e in ev if e['step'] == 'purchase' or e['step'] == 'trial']; bad = [e for e in ev if e['why']]; pr = [e for e in ev if e['prim']]; rm = getattr(d, 'removed', 0); av = [(e, e['val'] / e['n']) for e in P if e['val'] and e['n']]; word = 'dönüşüm eyleminin' if d.p == 'google' else 'olayın'
        st = [('Sağlam', len(ev) - len(bad), 'var(--s3)', n0(len(ev) - len(bad))), ('Sorunlu', len(bad), 'var(--s8)', n0(len(bad)))] + ([('Kaldırılmış', rm, 'var(--line)', n0(rm))] if rm else [])
        d.add('ev_struct', 'Dönüşüm olayları · yapı', '%s %s %s\'inde sorun var' % (n0(len(ev)), word, n0(len(bad))) if bad else '%s olayın hepsi sağlam görünüyor' % n0(len(ev)), [('Durum', stack(st, 34) + '<h3 class="mt">Rol</h3>' + stack([('Ana hedef', len(pr), 'var(--s1)', n0(len(pr))), ('İkincil', len(ev) - len(pr), 'var(--s7)', n0(len(ev) - len(pr)))])), ('Satış kaynakları', bars([('%s · %s' % (e['pl'], e['name'][:26]), e['n'] or 0, 'var(--s1)' if e['prim'] else 'var(--s7)', n0(e['n'])) for e in sorted(P, key=lambda e: -(e['n'] or 0))[:8]], 52) + ('<h3 class="mt">Ortalama değer</h3>' + bars([('%s · %s' % (e['pl'], e['name'][:26]), v, CRIT if v < .3 * max(x[1] for x in av) else 'var(--s1)', n0(v)) for e, v in av], 52) if av else ''))] + ([('Sorunlu olaylar', table(['Olay', 'Yer', 'Sorun'], [[E(e['name'][:34]), e['pl'], E(e['why'])] for e in bad[:10]]))] if bad else []), '; '.join('%s (%s): %s' % (e['name'], e['pl'], e['why']) for e in bad[:3]) + '.' if bad else 'Kopuk ya da çift olay görünmüyor.', d.D.src(t))
        q = sorted([e for e in pr if e['step'] not in ('purchase', 'trial', 'qualified') and e['n']], key=lambda e: -e['n'])[:9]
        if q: d.add('ev_mix', 'Dönüşüm olayları · bileşim', 'Ana hedeflerin %s\'i satış değil: %s' % (n0(len(q)), ', '.join(e['name'] for e in q[:3])), [('Satış olmayan ana hedefler', bars([('%s · %s' % (e['pl'], e['name'][:26]), e['n'], WARN, n0(e['n'])) for e in q], 50))] + ([('"Dönüşüm" sütununda ne var?', stack([(k, sum(x['conversions'] for x in d.camp if x['type'] == k), d.tc[k], pct(sum(x['conversions'] for x in d.camp if x['type'] == k) / d.T['conv'])) for k in d.tc], 34))] if len(d.tc) > 1 and d.T['conv'] else []), 'Satış dışındaki olaylar teklif sistemine "başarı" diye öğretiliyor.', d.D.src(t))

    def funnel(d):
        need = [s for s in K.MODEL[d.a.model] if s != 'install' or any(e['pl'] != 'Web' for e in d.ev)]; ev = d.ev; pls = [p for p in ('Web', 'Android', 'iOS') if any(e['pl'] == p for e in ev)] or ['Web']; src = d.D.src(d.evt) if getattr(d, 'evt', None) else 'Önerilen yapı'; state = {}
        if ev:
            for s in need:
                q = [e for e in ev if e['step'] == s]; state[s] = 'no' if not q else 'warn' if any(e['why'] for e in q) or (s in ('purchase', 'checkout', 'cart', 'signup') and len({e['pl'] for e in q}) < len(pls)) else 'ok'
            c = Counter(state.values()); chips = ''; I = dict(ok='✓', warn='!', no='✗')
            for t, ss in K.GROUPS:
                ss = [s for s in ss if s in need or s == 'aware']; row = ''
                for s in ss:
                    q = sorted([e for e in ev if e['step'] == s], key=lambda e: -(e['n'] or 0))[:4]; row += ''.join('<div class="chip %s"><span class="ci">%s</span><span class="ct">%s · %s</span><span class="cv">%s</span></div>' % ('warn' if e['why'] else 'ok', I['warn' if e['why'] else 'ok'], e['pl'], E(e['name'][:30]), E(e['why'] or n0(e['n']))) for e in q) if q else ('<div class="chip no"><span class="ci">✗</span><span class="ct">%s</span></div>' % E(K.STEP[s]) if s in need else '')
                if row: chips += '<div class="fs"><div class="fh">%s</div>%s</div>' % (E(t), row)
            miss = [K.STEP[s] for s in need if state[s] == 'no']; warn = [K.STEP[s] for s in need if state[s] == 'warn']; f = lambda n, c_, l, t: '<div class="kpi"><div class="v" style="color:%s">%s</div><div class="l">%s</div><div class="n">%s</div></div>' % (c_, n0(n), l, E(t[:110] or '-'))
            d.miss, d.warn = miss, warn
            d.add('fn_now', 'Funnel · mevcut durum', 'Funnel\'ın %s adımı sağlam, %s adımı sorunlu, %s adımı hiç ölçülmüyor' % (n0(c['ok']), n0(c['warn']), n0(c['no'])), [], 'Ölçülmeyenler: %s.' % ', '.join(miss).lower() if miss else 'Tüm beklenen adımlar ölçülüyor.', src, tail='<div class="kpis">%s%s%s</div><div class="funnel">%s</div>%s' % (f(c['ok'], GOOD, 'Adım sağlam', ', '.join(K.STEP[s] for s in need if state[s] == 'ok')), f(c['warn'], WARN, 'Adım sorunlu', ', '.join(warn)), f(c['no'], CRIT, 'Adım yok', ', '.join(miss)), chips, leg([(GOOD, '✓ Ölçülüyor'), (WARN, '! Sorunlu'), (CRIT, '✗ Ölçülmüyor')])), miss='Olmayan adımlar bu listede görünmeyenlerdir; sitede ya da uygulamada var olup reklam hesabına aktarılmıyor olabilir.', act='Önce sorunlu olayları düzeltin, sonra eksik adımları ekleyin: %s.' % ', '.join(miss[:3]).lower() if miss else 'Sorunlu olayları düzeltin.')
            PN = []; says = []
            for p in pls:
                q = [(s, max((e['n'] or 0) for e in ev if e['pl'] == p and e['step'] == s)) for s in ('visit', 'view', 'install', 'signup', 'cart', 'checkout', 'payinfo', 'trial', 'purchase') if any(e['pl'] == p and e['step'] == s for e in ev)]
                if not q: continue
                v = dict(q); end = v.get('trial') or v.get('purchase'); a = v.get('cart') or v.get('checkout'); note = '%s → %s: <b>%s</b>' % ('Sepet' if v.get('cart') else 'Ödeme', 'deneme' if v.get('trial') else 'satın alma', pct(end / a, 1)) if a and end else ''; note and says.append('%s tarafında %s' % (p, re.sub('<.*?>', '', note).lower())); PN.append(('%s (logaritmik)' % p, bars([(K.STEP[s].split(' /')[0].split(' ·')[0], n, 'var(--s3)' if s in ('purchase', 'trial') else CRIT if n <= 1 else 'var(--s1)', n0(n)) for s, n in q], 48, log=True) + ('<p class="lead sm">%s</p>' % note if note else '')))
            if PN: d.add('fn_vol', 'Funnel · platform hacimleri', 'Platformlar aynı adımları ölçmüyor: %s' % ', '.join('%s %d adım' % (p, len({e['step'] for e in ev if e['pl'] == p and e['step']})) for p in pls) if len(pls) > 1 else 'Web funnel\'ı: hangi adımda kaç kişi kalıyor?', PN, '. '.join(says) + '.' if says else 'Adım oranı hesaplanacak kadar olay yok.', src, miss='Sayılar reklam hesabına aktarılan olaylardır, tüm kullanıcılar değildir. Kişinin webden uygulamaya geçişi burada görünmez.', act='Aynı olay adlarını ve parametrelerini her platformda kullanın. Kopuk adımı önce kendi telefonunuzda deneyin.')
            def cell(s, p):
                q = [e for e in ev if e['pl'] == p and e['step'] == s]
                if p == 'Web' and s == 'install': return '<td><span class="pill">–</span></td>'
                if not q: return '<td><span class="pill crit">✗</span></td>'
                e = next((x for x in q if x['why']), q[0]); return '<td><span class="pill %s">%s</span> <span class="sm">%s</span></td>' % ('warn' if e['why'] else 'good', '!' if e['why'] else '✓', E(e['why'] or '%s · %s' % (e['name'][:24], n0(e['n']))))
            full = sum(all(any(e['pl'] == p and e['step'] == s and not e['why'] for e in ev) or (p == 'Web' and s == 'install') for p in pls) for s in need)
            d.add('fn_inv', 'Funnel · olay envanteri', 'Beklenen %s adımın %s\'i tüm platformlarda sağlam' % (n0(len(need)), n0(full)), [], 'En büyük boşluklar: %s.' % (', '.join(miss[:4]).lower() or 'yok'), src, tail='<div class="panel tw"><table><tr><th>Adım</th>%s</tr>%s</table></div>' % (''.join('<th>%s</th>' % p for p in pls), ''.join('<tr><td><b>%s</b></td>%s</tr>' % (E(K.STEP[s]), ''.join(cell(s, p) for p in pls)) for s in need)), miss='Web ve uygulama aynı kişinin yolculuğu olsa da tek kimlikle bağlanmıyorsa geçişler kaybolur.', act='Hesap kimliğini (hash\'lenmiş) web ve uygulamada aynı biçimde gönderin.')
        rc = {'Birincil': 'good', 'İkincil': 'warn', 'Kalite': 'warn', 'Değer': 'good'}; ids = ['aware'] + need; nm = K.EVENTS[d.p]
        d.add('fn_ideal', 'Funnel · ideal yapı', 'İdeal funnel: %s adım, her adımda tek olay ve tek rol' % n0(len(ids)), [], 'Teklif sistemine tek ana hedef verilir: satın alma. Diğer adımlar sinyal, kitle ya da rapor içindir.', 'Önerilen yapı', tail='<div class="ideal">%s</div>' % ''.join('<div class="ir" style="--w:%d%%"><div class="in">%s</div><div class="ie">%s</div><div><span class="pill %s">%s</span></div><div class="iu">%s</div></div>' % (100 - i * 44 / max(1, len(ids) - 1), E(K.STEP[s]), E(nm.get(s, 'video_view · gösterim')), rc.get(K.IDEAL[s][0], ''), K.IDEAL[s][0], E(K.IDEAL[s][1])) for i, s in enumerate(ids)), miss='Satın alma seyrekse sistem yavaş öğrenir. O zaman satışı iyi tahmin eden bir önceki adım geçici ana hedef olabilir.', act='Ana hedefi satın almaya çekin, kayıt ve ödeme başlatmayı ikincil sinyal olarak ekleyin.')
        d.add('fn_bid', 'Funnel · teklif eşlemesi', 'Hangi kampanya hangi olayı hedeflemeli, olay hangi bilgilerle gönderilmeli', [('Kampanya türü ve hedef olay', table(['Kampanya', 'Hedef olay', 'Strateji'], [['%s' % E(a), E(b), E(c)] for a, b, c in K.BIDMAP[d.p]]).replace('class="n"', '')), ('Olayla gönderilecek bilgiler', '<div class="chips">%s</div><h3 class="mt">Altyapı</h3><ul class="f">%s</ul>' % (''.join('<span class="pill">%s</span>' % E(x) for x in K.PARAMS[d.p]), ''.join('<li>%s</li>' % x for x in K.INFRA[d.p])))], 'Olay bilgileri her yerde aynı olursa tek satın alma olayı tüm kampanyaları besler.', 'Önerilen yapı', miss='Değer ve işlem numarası tutarsızsa değer bazlı teklif yanlış öğrenir.', act='Satın almayı ödeme sisteminden, net gelir ve işlem numarasıyla gönderin.')

# ------------------------------------------------------------------ page
CSS = ''':root{--bg:#eef0f4;--surf:#fff;--surf2:#f5f6f9;--ink:#0f1520;--ink2:#47505f;--ink3:#6f7887;--line:#dfe3ea;--grid:#e3e7ee;--s1:#2a78d6;--s2:#eb6834;--s3:#1baf7a;--s4:#eda100;--s5:#e87ba4;--s7:#6250d6;--s8:#e34948;--crit:#c8342f;--good:#0f8a5f;--warn:#b97800;--cb:#fbe9e8;--gb:#e3f4ec;--wb:#fcf1d9;--disp:'Bricolage Grotesque','Segoe UI',system-ui,sans-serif;--body:'IBM Plex Sans','Segoe UI',system-ui,sans-serif;--mono:'IBM Plex Mono',ui-monospace,Menlo,monospace}
@media(prefers-color-scheme:dark){:root:not([data-theme=light]){--bg:#0b0e13;--surf:#141922;--surf2:#1a202b;--ink:#eef0f4;--ink2:#b4bbc8;--ink3:#8d96a6;--line:#262d3a;--grid:#252c39;--s1:#3987e5;--s2:#d95926;--s3:#199e70;--s4:#c98500;--s5:#d55181;--s7:#9085e9;--s8:#e66767;--crit:#f08a86;--good:#4fcf9c;--warn:#e8b34a;--cb:#3a1f1f;--gb:#16342a;--wb:#382d12;color-scheme:dark}}
:root[data-theme=dark]{--bg:#0b0e13;--surf:#141922;--surf2:#1a202b;--ink:#eef0f4;--ink2:#b4bbc8;--ink3:#8d96a6;--line:#262d3a;--grid:#252c39;--s1:#3987e5;--s2:#d95926;--s3:#199e70;--s4:#c98500;--s5:#d55181;--s7:#9085e9;--s8:#e66767;--crit:#f08a86;--good:#4fcf9c;--warn:#e8b34a;--cb:#3a1f1f;--gb:#16342a;--wb:#382d12;color-scheme:dark}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:15px/1.5 var(--body);padding:24px 16px 64px}.deck{max-width:1180px;margin:0 auto;display:flex;flex-direction:column;gap:24px}.slide{background:var(--surf);border:1px solid var(--line);border-radius:14px;padding:clamp(18px,3.2vw,40px);display:flex;flex-direction:column;gap:20px;scroll-margin-top:16px;min-width:0}
.eyebrow{font:500 12px/1.2 var(--mono);color:var(--ink3)}h1,h2{font-family:var(--disp);text-wrap:balance;margin:0;letter-spacing:-.02em}h2{font-size:clamp(22px,3vw,34px);line-height:1.14;font-weight:700;max-width:30em}h3{font:600 13px/1.3 var(--body);color:var(--ink2);margin:0 0 10px}.mt{margin-top:20px}.lead{color:var(--ink2);max-width:64ch;margin:0}.sm{font-size:12.5px}p.sm{margin-top:10px}
.grid{display:grid;gap:22px;grid-template-columns:repeat(auto-fit,minmax(min(100%,340px),1fr))}.grid>*{min-width:0}.panel{background:var(--surf2);border-radius:10px;padding:16px 18px;min-width:0}.grid.hmw{grid-template-columns:repeat(auto-fit,minmax(min(100%,420px),1fr))}.grid.hmw>:first-child{grid-column:1/-1}@media(min-width:860px){.grid.w21{grid-template-columns:2fr 1fr}}.grid>:only-child .hb{--lw:30%!important}
.cover{padding-block:clamp(40px,8vw,96px);background:radial-gradient(900px 340px at 85% -10%,color-mix(in srgb,var(--s1) 22%,transparent),transparent 70%),var(--surf)}.cover h1{font-size:clamp(36px,7.4vw,84px);font-weight:800;line-height:1;max-width:11em}.cover h1 span{color:var(--s1)}.meta{display:flex;flex-wrap:wrap;gap:8px 28px;font:400 13px var(--mono);color:var(--ink2)}
.kpis{display:grid;gap:14px;grid-template-columns:repeat(auto-fit,minmax(150px,1fr))}.kpi{background:var(--surf2);border-radius:10px;padding:14px 16px;min-width:0}.kpi .v{font:700 clamp(22px,3vw,34px)/1.1 var(--disp);letter-spacing:-.02em}.kpi .l{font-weight:600;font-size:13px;color:var(--ink2);margin-top:6px}.kpi .n{font-size:12.5px;color:var(--ink2);margin-top:4px}
.pill{display:inline-block;font:500 12px var(--mono);padding:3px 8px;border-radius:999px;background:var(--surf2);border:1px solid var(--line);color:var(--ink2)}.pill.crit{background:var(--cb);color:var(--crit);border-color:transparent}.pill.good{background:var(--gb);color:var(--good);border-color:transparent}.pill.warn{background:var(--wb);color:var(--warn);border-color:transparent}
.callout{border-radius:10px;padding:13px 16px;font-size:14px;background:var(--wb);display:flex;gap:10px}.callout.crit{background:var(--cb)}.callout.good{background:var(--gb)}.callout::before{content:"";flex:none;width:8px;height:8px;border-radius:50%;margin-top:7px;background:var(--warn)}.callout.crit::before{background:var(--crit)}.callout.good::before{background:var(--good)}ul.f{margin:0;padding-left:1.1em;display:flex;flex-direction:column;gap:8px;color:var(--ink2)}ul.f b{color:var(--ink)}
.hb{display:flex;flex-direction:column;gap:7px}.hb .r{display:grid;grid-template-columns:minmax(84px,var(--lw)) minmax(24px,1fr) auto;gap:10px;align-items:center;font-size:12.5px}.hb .lb{color:var(--ink2);overflow:hidden;text-overflow:ellipsis;white-space:nowrap}.hb .tr{height:14px}.hb .br{height:100%;border-radius:0 4px 4px 0;min-width:2px}.hb .vl{font:400 12px var(--mono);text-align:right;white-space:nowrap}
.leg{display:flex;flex-wrap:wrap;gap:6px 16px;font-size:12px;color:var(--ink2);margin-top:12px}.leg i{display:inline-block;width:10px;height:10px;border-radius:2px;margin-right:6px;vertical-align:-1px}.cols{display:flex;align-items:flex-end;gap:8px;border-bottom:1px solid var(--line)}.cols .c{flex:1;min-width:0;display:flex;flex-direction:column;justify-content:flex-end;height:100%;align-items:center}.cols .b{width:100%;max-width:56px;border-radius:4px 4px 0 0;min-height:2px}.cols .t{font:400 11px var(--mono);margin-bottom:4px;white-space:nowrap}.xl{display:flex;gap:8px;font-size:11.5px;color:var(--ink2);margin-top:6px}.xl span{flex:1;text-align:center;min-width:0;overflow-wrap:break-word}.xl.tight{gap:0}.xl.tight span{white-space:nowrap;overflow:visible;width:0}
.st{display:flex;gap:2px;border-radius:5px;overflow:hidden}.st div{min-width:3px}.dn{width:100%;max-width:230px;margin:auto}.tw{overflow-x:auto}table{border-collapse:collapse;width:100%;font-size:12.5px}th{font-weight:600;font-size:12px;color:var(--ink3);text-align:left;padding:6px 8px;border-bottom:1px solid var(--line)}td{padding:6px 8px;border-bottom:1px solid var(--grid);color:var(--ink2);vertical-align:top}td.n,th.n{text-align:right}td.n{font-family:var(--mono);white-space:nowrap}td b{color:var(--ink);font-weight:500;overflow-wrap:anywhere}
.hm{display:grid;grid-template-columns:36px repeat(24,minmax(0,1fr));gap:2px;font:400 10px var(--mono);color:var(--ink3);min-width:640px}.hm .c{aspect-ratio:1.5;border-radius:2px;min-height:14px}.hm .d{display:flex;align-items:center}.hm .h{text-align:center;padding-bottom:2px}svg{display:block;max-width:100%;height:auto}svg text{font-family:var(--mono);fill:var(--ink2)}svg .big{font:700 22px var(--disp);fill:var(--ink)}svg .ink{fill:var(--ink)}.grid>:only-child svg{max-width:820px;margin-inline:auto}@media(max-width:600px){.tw table{min-width:430px}svg.ln text{font-size:17px}svg.sc{min-width:540px}}
.ins{display:grid;gap:12px;grid-template-columns:repeat(auto-fit,minmax(min(100%,260px),1fr))}.ins>div{background:var(--surf2);border-radius:10px;padding:13px 16px}.ins h4{margin:0 0 6px;font:600 13px/1.2 var(--body)}.ins p{margin:0;font-size:13.5px;color:var(--ink2)}.ins .a h4{color:var(--s1)}.ins .b h4{color:var(--warn)}.ins .c h4{color:var(--good)}.cap{margin-top:12px;padding-top:10px;border-top:1px dashed var(--line);font-size:12.5px;color:var(--ink2)}.src{font:400 11.5px var(--mono);color:var(--ink3);margin-top:auto;padding-top:4px}
.divider{background:var(--ink);border:0}.divider h2{color:var(--bg);font-size:clamp(30px,5vw,56px)}.divider .eyebrow,.divider p{color:var(--bg);opacity:.7;margin:0;max-width:56ch}.recs{display:grid;gap:12px;grid-template-columns:repeat(auto-fit,minmax(min(100%,300px),1fr))}.rec{background:var(--surf2);border-radius:10px;padding:14px 16px;display:flex;flex-direction:column;gap:6px;align-items:flex-start}.rec b{font-family:var(--disp);font-size:16px}.rec p{margin:0;color:var(--ink2);font-size:13.5px}
.funnel{display:grid;gap:10px;grid-template-columns:repeat(auto-fit,minmax(168px,1fr))}.fs{background:var(--surf2);border-radius:10px;padding:12px;display:flex;flex-direction:column;gap:6px;min-width:0}.fh{font:700 14px var(--disp);margin-bottom:4px}.chip{display:grid;grid-template-columns:16px minmax(0,1fr);gap:2px 6px;font-size:12px;border-radius:7px;padding:6px 8px;background:var(--surf);border:1px solid var(--line)}.chip .ci{font:600 12px var(--mono)}.chip .ct{color:var(--ink2);overflow-wrap:anywhere}.chip .cv{grid-column:2;font:500 12px var(--mono)}.chip.ok .ci{color:var(--good)}.chip.warn{background:var(--wb)}.chip.warn .ci{color:var(--warn)}.chip.no{background:transparent;border-style:dashed}.chip.no .ci{color:var(--crit)}
.ideal{display:flex;flex-direction:column;gap:6px}.ir{display:grid;grid-template-columns:150px 1.2fr 86px 1.4fr;gap:12px;align-items:center;background:var(--surf2);border-radius:8px;padding:8px 14px;max-width:var(--w);margin-inline:auto;width:100%;font-size:12.5px}.in{font:700 13.5px var(--disp)}.ie{font:400 12px var(--mono);overflow-wrap:anywhere}.iu{color:var(--ink2)}@media(max-width:820px){.ir{grid-template-columns:1fr;max-width:100%;gap:4px}}.chips{display:flex;flex-wrap:wrap;gap:6px}
.tip{position:fixed;z-index:50;pointer-events:none;background:var(--ink);color:var(--bg);font:400 12px/1.4 var(--mono);padding:7px 10px;border-radius:6px;max-width:300px;opacity:0;white-space:pre-line}.pg{position:fixed;right:14px;bottom:12px;font:500 12px var(--mono);background:var(--ink);color:var(--bg);padding:6px 10px;border-radius:999px;z-index:20}
@media print{@page{size:340mm 191mm;margin:7mm}.deck{max-width:none;display:block}.ins,.panel,.rec,.kpi{break-inside:avoid}body{background:#fff;padding:0}.slide{break-after:page;break-inside:avoid;border:0;border-radius:0;padding:4mm 6mm;gap:14px;box-shadow:none;print-color-adjust:exact;-webkit-print-color-adjust:exact}.pg,.tip{display:none}.slide{zoom:.8}#dayhour{zoom:.56}#camps{zoom:.62}.slide:last-child{break-after:auto}}'''
JS = '''{const t=document.getElementById('tip');document.addEventListener('mousemove',e=>{const x=e.target.closest&&e.target.closest('[data-tip]');if(!x){t.style.opacity=0;return}t.textContent=x.getAttribute('data-tip');t.style.opacity=1;t.style.left=Math.min(e.clientX+14,innerWidth-t.offsetWidth-8)+'px';t.style.top=Math.min(e.clientY+16,innerHeight-t.offsetHeight-8)+'px'});const s=[...document.querySelectorAll('.slide')],p=document.getElementById('pg'),c=()=>{let b=0;s.forEach((x,i)=>{if(x.getBoundingClientRect().top<innerHeight*.4)b=i});return b},u=()=>p.textContent=(c()+1)+' / '+s.length;addEventListener('scroll',u,{passive:true});u();addEventListener('keydown',e=>{const f=['ArrowRight','PageDown'].includes(e.key),g=['ArrowLeft','PageUp'].includes(e.key);if(f||g){e.preventDefault();s[Math.max(0,Math.min(s.length-1,c()+(f?1:-1)))].scrollIntoView({block:'start'})}});const d=document.querySelector('.deck');addEventListener('beforeprint',()=>{d.style.cssText='width:1232px;max-width:none;gap:0';s.forEach(x=>{x.style.zoom=1;const h=x.offsetHeight;x.style.zoom=Math.min(1,Math.max(.4,640/h))})});addEventListener('afterprint',()=>{d.style.cssText='';s.forEach(x=>x.style.zoom='')})}'''

def rich(s): return re.sub(r'\*\*(.+?)\*\*', r'<b>\1</b>', re.sub(r'(?<=[\dBn]) (?=(?:B|Mn|₺|€|\$)(?![a-zçğıöşü]))', '\u00a0', E(s)))
def slide(x):
    P = ''.join('<div class="panel"><h3>%s</h3>%s%s</div>' % (E(h), b, '<div class="cap">%s</div>' % rich(x['caps'][i]) if i < len(x['caps']) and x['caps'][i] else '') for i, (h, b) in enumerate(x['panels']))
    return '<section class="slide" id="%s"><div class="eyebrow">%s</div><h2>%s</h2>%s%s%s<div class="ins"><div class="a"><h4>Veri ne diyor?</h4><p>%s</p></div><div class="b"><h4>Neyi kaçırıyoruz?</h4><p>%s</p></div><div class="c"><h4>Ne yapmalı?</h4><p>%s</p></div></div><div class="src">Kaynak: %s</div></section>' % (
        E(x['key'].replace(':', '-')), E(x['eyebrow']), rich(x['title']), '<div class="grid%s">%s</div>' % (' hmw' if x['wide'] == 'hm' and len(x['panels']) > 1 else ' w21' if x['wide'] == '21' and len(x['panels']) == 2 else '', P) if P else '', x['tail'], '<div class="callout %s"><span>%s</span></div>' % (x['call'][0], rich(x['call'][1])) if x['call'] else '', rich(x['says']), rich(x['miss']), rich(x['act']), E(x['src']))
NUM = re.compile(r'(?<![\w.,/-])(\d[\d.,]*\d|\d)(?![\w/]|-\d)')
def stray(text, S):
    from adlib import values
    import bisect
    text = re.sub(r'(?<![\d.,:])(?:[0-3]?\d\.[01]\d(?:\.\d{4})?|[0-2]?\d:[0-5]\d)(?![.,]?\d)|\d{1,2}[–-]\d{1,2}(?=\s*(yaş|gün|hafta))', ' ', str(text))      # dates and times; 3.718 is a number, not a date
    out = []
    for tok in NUM.findall(text):
        ok = False
        for v, tol in values(tok).items():
            if v <= 10 and v == int(v) or 1990 <= v <= 2100 and v == int(v): ok = True; break
            i = bisect.bisect_left(S, v - tol); ok = i < len(S) and S[i] <= v + tol
            if ok: break
        if not ok: out.append(tok)
    return out

def main():
    global CUR
    ap = A.common_args(argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)); ap.add_argument('--platform', required=True, choices=['google', 'meta', 'tiktok']); ap.add_argument('--template', action='store_true'); ap.add_argument('--funnel', action='store_true', help='add the event and funnel section (best with a list of conversion events)'); ap.add_argument('--model', default='abonelik', choices=list(K.MODEL), help='business type, decides which funnel steps are expected'); ap.add_argument('--rivals', default='', help='comma-separated competitor names'); ap.add_argument('--lag', type=int, help='newest days to leave out of files with a day column (default: what the audit measured, else 3)'); ap.add_argument('--last', type=int, default=30, help='files with a day column: use the last N days, except in trend charts (0 = all days)'); ap.add_argument('--days', type=int, help='length in days of undated exports'); ap.add_argument('--draft', action='store_true', help='write the deck even if text has not been reviewed (marks it as a draft)')
    a = ap.parse_args(); prepare(a.platform); tabs = [t for t in A.load_all(a) if t.rows]; fp = os.path.join(a.out, 'findings.json'); F = json.load(open(fp, encoding='utf-8')) if os.path.exists(fp) else None; os.makedirs(a.out, exist_ok=True)
    if not tabs: sys.exit('No readable report in the folder.')
    cur = a.currency or next((t.currency for t in tabs if t.currency), '') or ((F or {}).get('context', {}).get('cur') or ''); CUR = {'TRY': '₺', 'EUR': '€', 'USD': '$', 'GBP': '£'}.get(cur, cur)
    ds = sorted({r['date'] for t in tabs if 'date' in t.cols for r in t.rows if r.get('date')}); start = ds[0] if ds else None
    a.cut = 0
    if ds and (ds[-1] - ds[0]).days >= 20:                       # leave out the newest days, whose conversions are still arriving; same rule as the audit
        a.cut = a.lag if a.lag is not None else int(((F or {}).get('context') or {}).get('lag') or 3); end = ds[-1] - timedelta(days=a.cut); ds = [x for x in ds if x <= end]
        for t in tabs:
            if 'date' in t.cols: t.rows = [r for r in t.rows if r.get('date') and r['date'] <= end]
    if ds and a.last and (ds[-1] - ds[0]).days >= a.last:       # one period for every slide; trends keep the full history
        start = ds[-1] - timedelta(days=a.last - 1)
        for t in tabs:
            if 'date' in t.cols: t.full = t.rows; t.rows = [r for r in t.rows if r.get('date') and r['date'] >= start]
        tabs = [t for t in tabs if t.rows]
    for t in tabs:                                               # "feed" means nothing without its platform
        if {'platform', 'placement', 'cost'} <= getattr(t, 'cols', set()) and a.platform == 'meta':
            for r in t.rows: a_, b_ = ((r.get(k) or '').replace('_', ' ').strip() for k in ('platform', 'placement')); v = b_ if fold(b_).startswith(fold(a_)) else '%s %s' % (a_, b_); r['placement'] = v[:1].upper() + v[1:]
            t.cols = t.cols - {'platform'}
    d = Deck(a.platform, Data(tabs), a, F).build()
    if not d.camp: sys.exit('No campaign costs found. Files read: ' + ', '.join('%s (%s)' % (os.path.basename(t.path), ', '.join(sorted(t.cols))) for t in tabs))
    n1 = len(d.s)
    if a.funnel: d.funnel()
    period = '%s – %s' % (start.strftime('%d.%m.%Y'), ds[-1].strftime('%d.%m.%Y')) if ds else 'belirtilmedi'; PN = {'google': 'Google Ads', 'meta': 'Meta Ads', 'tiktok': 'TikTok Ads'}[a.platform]; Rec.cur = set()
    q = [x for x in d.camp if x['type'] != 'Uygulama' and x['conversions']]; best = min(q, key=lambda x: x['cost'] / x['conversions']) if q else None; w = (F or {}).get('waste_monthly') or {}
    kp = [(tl(d.T['cost']), 'Harcama', '%s kampanya' % n0(len(d.camp))), (n0(d.T['conv']), 'Bildirilen dönüşüm', '%s\'i uygulama' % pct(1 - d.T['sconv'] / d.T['conv']) if d.T['conv'] and d.T['sconv'] < d.T['conv'] else 'Platformun saydığı'), (n0(d.avg), 'Dönüşüm başına maliyet', '%s: %s' % (cap(d.barsrc), n0(d.bar)) if d.barsrc.startswith('izin') else 'Hedef verilmedi')] + ([(n0(cp(best['cost'], best['conversions'])), 'En ucuz kampanya', short(best['campaign'], 30))] if best and len(q) > 1 else []) + ([(tl(w['floor']), 'Kanıtlı israf / 30 gün', 'Üst sınır %s' % tl(w['ceiling']))] if w.get('ceiling') else [])
    glob = set(Rec.cur); rp = os.path.join(a.out, 'sunum_yorum.json')
    have = {x['key'] for x in d.s} | ({'islost'} if any({'is_lost_budget'} & t.cols for t in tabs if hasattr(t, 'cols')) else set()) | ({'hourcost'} if any({'hour', 'cost', 'conversions'} <= getattr(t, 'cols', set()) for t in tabs) else set())
    if a.template:
        if os.path.exists(rp): sys.exit('sunum_yorum.json already exists; delete it to start over.')
        T = dict(client='', period=period, summary=dict(title='', good=[], risks=[]), slides={x['key']: dict(include=True, title=x['title'], says=x['says'], miss=x['miss'], act=x['act'], caps=x['caps'], reviewed=False) for x in d.s}, recs=[dict(when='Hemen', title='', text='')], roadmap=[] if not a.funnel else [dict(when='0–30 gün', title='Temizlik', text=('Düzelt: %s. ' % ', '.join(dict.fromkeys('%s %s (%s)' % (e['pl'], e['name'], e['why']) for e in d.ev if e['why'])) if any(e['why'] for e in d.ev) else '')), dict(when='30–60 gün', title='Eksik adımlar', text='Ekle: %s.' % ', '.join(getattr(d, 'miss', [])).lower() if getattr(d, 'miss', None) else ''), dict(when='60–90 gün', title='Değer ve kalıcılık', text='')], missing=dict(reports=[t for k, t in K.NEED[a.platform] if k not in have], questions=K.ASK[1:] if d.barsrc.startswith('izin') else K.ASK), sources=[])
        json.dump(T, open(rp, 'w', encoding='utf-8'), ensure_ascii=False, indent=1); print('%d slides computed. Wrote %s. Review every slide, then run again without --template.' % (len(d.s), rp))
        for t in tabs: print('  %-46s %6d rows  %s' % (os.path.basename(t.path)[:46], len(t.rows), ', '.join('%s=%s' % kv for kv in t.mapping.items())[:170])); [print('     WARNING', x) for x in t.warnings]
        return
    if not os.path.exists(rp): sys.exit('Run with --template first, then fill in sunum_yorum.json.')
    R = json.load(open(rp, encoding='utf-8')); err, soft = [], []; Rec.cur = set(); [keep(v) for s in R.get('sources', []) for tok in re.findall(r'\d[\d.,]*\d|\d', str(s)) for v in A.values(tok)]; extra = set(Rec.cur); out = []; allnum = set(glob) | extra
    for x in d.s:
        allnum |= x['nums']; r = R['slides'].get(x['key'])
        if r is None: soft.append('%s is new since the template; using computed text' % x['key']); r = {}
        if r.get('include') is False: continue
        for k in ('title', 'says', 'miss', 'act', 'caps'):
            if r.get(k): x[k] = [sfx(c) for c in r[k]] if k == 'caps' else sfx(r[k])
        if not r.get('reviewed'): soft.append('%s: text not reviewed' % x['key'])
        b = stray(' '.join([x['title'], x['says'], x['act'], x['miss']] + [c for c in x['caps'] if c]), sorted(x['nums'] | extra))
        if b: err.append('slide %s uses numbers that are not in its own data: %s' % (x['key'], ', '.join(b[:6])))
        out.append(x)
    G = sorted(allnum); S = R.get('summary') or {}
    for nm, tx in [('summary', ' '.join([S.get('title') or ''] + (S.get('good') or []) + (S.get('risks') or [])))] + [('rec "%s"' % r.get('title', '')[:30], '%s %s' % (r.get('title'), r.get('text'))) for r in R.get('recs', []) + R.get('roadmap', [])]:
        b = stray(tx, G)
        if b: err.append('%s uses numbers found nowhere in the deck: %s' % (nm, ', '.join(b[:6])))
    recs = [r for r in R.get('recs', []) if r.get('title') and r.get('text')]
    if not a.draft:
        if not S.get('title') or not S.get('good') or not S.get('risks'): err.append('summary needs a title, good and risks')
        if len(recs) < 3: err.append('write at least 3 recommendations in recs')
        nr = [s.split(':')[0] for s in soft if 'not reviewed' in s]
        if nr: err.append('not reviewed yet (set "reviewed": true after checking each): ' + ', '.join(nr))
    if err: print('Deck not written. Fix these in sunum_yorum.json:\n  ' + '\n  '.join(err)); sys.exit(2)
    k1 = {x['key'] for x in d.s[:n1]}; A1, A2 = [x for x in out if x['key'] in k1], [x for x in out if x['key'] not in k1]; pc = lambda w: 'crit' if fold(w).startswith(('hemen', '0')) else 'warn' if re.search('hafta|30.60', fold(w)) else 'good' if re.search('60.90', fold(w)) else ''
    rec = lambda L: '<div class="recs">%s</div>' % ''.join('<div class="rec"><span class="pill %s">%s</span><b>%s</b><p>%s</p></div>' % (pc(r['when']), E(r['when']), E(r['title']), rich(r['text'])) for r in L); li = lambda L: '<ul class="f">%s</ul>' % ''.join('<li>%s</li>' % rich(i) for i in L); div = lambda e, t, p: '<section class="slide divider"><div class="eyebrow">%s</div><h2>%s</h2><p>%s</p></section>' % (e, t, p)
    H = ['<section class="slide cover"><div class="eyebrow">%s</div><h1>%s <span>performans değerlendirmesi</span></h1><p class="lead">Her rapor ayrı ayrı değerlendirildi. Her slayt üç soruya cevap verir: veri ne diyor, neyi kaçırıyoruz, ne yapmalı?</p><div class="meta"><span>Dönem: %s</span><span>Para birimi: %s</span><span>%s rapor dosyası</span>%s</div></section>' % (E(R.get('client') or 'Hesap'), PN, E(R.get('period') or period), E(cur or 'belirtilmedi'), len(tabs), '<span>TASLAK: metinler gözden geçirilmedi</span>' if a.draft else '')]
    H.append('<section class="slide" id="ozet"><div class="eyebrow">Özet</div><h2>%s</h2><div class="kpis">%s</div>%s</section>' % (rich(S.get('title') or 'Özet'), ''.join('<div class="kpi"><div class="v">%s</div><div class="l">%s</div><div class="n">%s</div></div>' % (E(v), E(l), E(sfx(n))) for v, l, n in kp), '<div class="grid"><div class="panel"><h3>Ne iyi çalışıyor?</h3>%s</div><div class="panel"><h3>Ana riskler</h3>%s</div></div>' % (li(S.get('good') or []), li(S.get('risks') or [])) if S.get('good') else ''))
    H += [slide(x) for x in A1] if not A2 else [div('Bölüm 1', 'Rapor bazında performans', '%d rapor slaytı. Renkler yalnız örnek büyüklüğü yeterli olduğunda kırmızı ya da yeşildir.' % len(A1))] + [slide(x) for x in A1] + [div('Bölüm 2', 'Olay ve funnel analizi', 'Neyi ölçüyoruz, neyi ölçemiyoruz, ideal yapı nasıl olmalı ve oraya nasıl gideriz?')] + [slide(x) for x in A2]
    rm = [r for r in R.get('roadmap', []) if r.get('text')]
    if rm: H.append('<section class="slide" id="yol"><div class="eyebrow">Funnel · yol haritası</div><h2>30–60–90 gün: önce temizlik, sonra eksik adımlar, sonra değer</h2>%s<div class="callout good"><span>Başarı ölçütü: "Dönüşüm" sütunu yalnız gelir getiren satışı saysın, kampanyalar tek tanımla karşılaştırılabilsin.</span></div></section>' % rec(rm))
    if recs: H.append('<section class="slide" id="oneriler"><div class="eyebrow">Öneriler</div><h2>Ne, ne zaman yapılmalı?</h2>%s</section>' % rec(recs))
    M = R.get('missing') or {}; H.append('<section class="slide" id="eksik"><div class="eyebrow">Sonraki adım</div><h2>Karar için eksik olanlar</h2><div class="grid"><div class="panel"><h3>İstenen raporlar</h3>%s</div><div class="panel"><h3>Cevap bekleyen sorular</h3>%s</div></div></section>' % (li(M.get('reports') or []), li(M.get('questions') or [])))
    page = '<!doctype html>\n<html lang="tr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>%s %s sunumu</title><link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Bricolage+Grotesque:opsz,wght@12..96,700;12..96,800&family=IBM+Plex+Mono:wght@400;500&family=IBM+Plex+Sans:wght@400;500;600&display=swap"><style>%s</style></head><body><div class="deck">%s</div><div class="tip" id="tip"></div><div class="pg" id="pg"></div><script>%s</script></body></html>' % (E(R.get('client') or 'Hesap'), PN, CSS, '\n'.join(H), JS)
    open(os.path.join(a.out, 'sunum.html'), 'w', encoding='utf-8').write(page); [print('note:', s) for s in soft if 'new since' in s]; print('Wrote %s: %d slides (%d report slides, %d funnel slides)' % (os.path.join(a.out, 'sunum.html'), len(H), len(A1), len(A2)))
def check(folder, platform, target=None, extra=()):
    """Self-test helper: the deck builds, and an invented number in a title is refused. Returns the number of slides, or 0 when something is wrong."""
    import subprocess, tempfile
    with tempfile.TemporaryDirectory() as o:
        run = lambda *k: subprocess.run([sys.executable, os.path.abspath(__file__), folder, '--platform', platform, '--out', o] + (['--target-cpa', str(target)] if target else []) + list(extra) + list(k), capture_output=True, text=True, encoding='utf-8')
        a = run('--template'); b = run('--draft'); p = os.path.join(o, 'sunum_yorum.json')
        if a.returncode or b.returncode or not os.path.exists(os.path.join(o, 'sunum.html')): print((a.stderr + b.stderr + a.stdout[-300:] + b.stdout[-600:])[-1500:]); return 0
        r = json.load(open(p, encoding='utf-8')); n = len(r['slides']); k = next(iter(r['slides'])); r['slides'][k]['title'] = 'Harcama 987.654.321 TRY oldu'; json.dump(r, open(p, 'w', encoding='utf-8'), ensure_ascii=False)
        return n if run('--draft').returncode == 2 else 0
if __name__ == '__main__': main()
