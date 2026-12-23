"""Writes the performance report: rapor.md, rapor.html, rapor.xlsx and yorum.json."""
import base64, json, os, re, sys, zipfile
from collections import defaultdict
from datetime import timedelta
from xml.sax.saxutils import escape
import deck as D
import perf as X
from perf import MET, GOALS, WEAK, BEST, NAMES, fmt, change, rel, div, D as _d
from adlib import num, weekday, fold, captive
E = D.E; Rec = D.Rec

class Sec:
    """One section: tables, charts and what the numbers say. Remembers every number it prints."""
    def __init__(s, key, title): s.key, s.title, s.tables, s.html, s.auto, s.nums = key, title, [], '', [], set()
    def table(s, head, rows, title='', html_only=False): s.tables.append((title, head, rows, html_only)); return s
    def close(s):
        for tx in [str(c[0] if isinstance(c, tuple) else c) for _, h, R, _ in s.tables for r in R for c in r] + s.auto:
            for tok in re.findall(r'\d[\d.,]*\d|\d', tx): D.keep(*X.A.values(tok))
        s.auto = [D.sfx(x) for x in s.auto]; s.nums = set(Rec.cur); Rec.cur = set(); return s

def tone(a, b, key, sure=True):
    better = MET[key][2]; r = rel(a, b)
    if r is None or not better or abs(r) < .005: return ''
    return ('good' if r * better > 0 else 'bad') if sure else 'dim'
def cell(s, g, key):
    """This period's value."""
    return fmt(g['m'][1][key], MET[key][1], s.cur)
def delta(s, g, key):
    a, b = g['m'][1][key], g['m'][0][key]; t = 'cpa' if key == 'roas' else key; ok = s.sure(g, t) < .2 if t in ('cpa', 'cvr', 'ctr', 'cpc', 'conversions') else True
    return (change(a, b, MET[key][1]), tone(a, b, key, ok), fmt(b, MET[key][1], s.cur))
def was(d): return ' title="Önceki: %s"' % E(d[2]) if len(d) > 2 and d[2] != '-' else ''
def chip(d): return '<i class="%s"%s>%s</i>' % (d[1], was(d), d[0])
def reason(s, g):
    w = s.why(g['m'][1], g['m'][0]); r = rel(g['m'][1]['cpa'], g['m'][0]['cpa'])
    if not w or r is None or abs(r) < .05: return ''
    up = r > 0; return {'cpm': 'gösterim %s' % ('pahalandı' if up else 'ucuzladı'), 'ctr': 'tıklama oranı %s' % ('düştü' if up else 'arttı'), 'cvr': 'dönüşüm oranı %s' % ('düştü' if up else 'arttı')}[w[0]]
def move(r): return 'değişmedi' if r is None or abs(r) < .005 else '%s %s' % ('%' + D.trn(abs(r) * 100, 1), 'arttı' if r > 0 else 'azaldı')
def main_metric(s, g):
    k = 'clpv' if g['goal'] == 'trafik' and g['m'][1]['clpv'] and g['m'][0]['clpv'] else GOALS[g['goal']][1]; return k
def read_creative(g):
    if not g[1]['cost']: return ''
    t = []
    if g.get('tired'): t.append('tıklama oranı %s düştü' % ('%' + D.trn(-g['tired'] * 100, 0)))
    if g.get('weak'): t.append(WEAK[g['weak']].lower().replace('i̇', 'i'))
    if g.get('best') and g.get('best') != g.get('weak'): t.append(BEST[g['best']])
    if g.get('isnew'): t.insert(0, 'bu dönem başladı')
    if captive(g['campaign']) and g['tag'] == 'Güçlü': t.append('zaten ilgilenen kitle')
    return '; '.join(t)
TAGC = {'Güçlü': 'good', 'Zayıf': 'bad', 'Zayıf, yoruluyor': 'bad', 'Yoruluyor': 'warn', 'Yeni, veri az': 'info', 'Veri az': 'dim'}
def ago(g): return '-' if g.get('age') is None else ('%s%d gün' % ('en az ' if g['age_min'] else '', g['age']))

# ------------------------------------------------------------------ sections of one platform
def sections(s, a):
    S = []; T, P = s.T[1], s.T[0]; f = lambda v, k='tl': fmt(v, k, s.cur); cl = ('Bağlantı tıklaması' if s.ck == 'link_clicks' else 'Tıklama'); unit = s.unit; nm = s.name; top = a.ust; Rec.cur = set()
    if not s.live: z = Sec('toplam', 'Toplam'); z.auto = ['Dosyalarda harcama var, ama seçilen iki döneme düşen kampanya satırı bulunamadı. Bu, yayın olmadığı anlamına gelmez.' if s.lost else 'Dosyalarda hiç satır yok: yayın olmayabilir ya da veri çekilememiş olabilir.' if s.empty else 'Bu iki dönemde yayın yok.']; return [z.close()]
    lab = lambda k: cl if k == 'clicks' else MET[k][0]
    # weekly history
    W = defaultdict(lambda: defaultdict(float)); cs, ce, ps, pe = s.per; n = (ce - cs).days + 1
    for r in s.daily:
        if r.get('_end') and n in (7,) and r['_end'] <= ce: k = (ce - r['_end']).days // 7; [W[k].__setitem__(m, W[k][m] + num(r, m)) for m in ('impressions', 'clicks', 'link_clicks', 'cost', 'conversions', 'conv_value')]
    if W and s.daily: lo = min(r['date'] for r in s.daily if r.get('date')); W = {k: v for k, v in W.items() if ce - timedelta(days=7 * k + 6) >= lo and k < 9}
    M = {k: X.metrics(X.defaultdict(float, v), s.ck) for k, v in W.items()}; avg4 = None
    if len(M) >= 5 and all(k in W for k in (1, 2, 3, 4)): q = defaultdict(float); [q.__setitem__(m, q[m] + v) for k in (1, 2, 3, 4) for m, v in W[k].items()]; avg4 = X.metrics(q, s.ck); [avg4.__setitem__(m, avg4[m] / 4) for m in ('cost', 'impressions', 'clicks', 'conversions', 'value')]
    # ---- totals
    z = Sec('toplam', 'Toplam'); keys = [k for k in ('cost', 'impressions', 'reach', 'frequency', 'cpm', 'clicks', 'allclicks', 'ctr', 'cpc', 'lpv', 'lpr', 'atc', 'ic', 'conversions', 'cvr', 'cpa', 'value', 'aov', 'roas', 'share', 'lost_b', 'lost_r') if (T[k] or P[k]) and not (k == 'allclicks' and s.ck == 'clicks')]
    if avg4 and not any(avg4.get(k) for k in ('cost',)): avg4 = None
    gt = dict({1: s.raw[1], 0: s.raw[0], 'm': s.T}); rows = [[lab(k), f(T[k], MET[k][1]), f(P[k], MET[k][1]), delta(s, gt, k)] + ([f(avg4.get(k), MET[k][1]) if k not in ('reach', 'frequency', 'lpv', 'lpr', 'atc', 'ic', 'share', 'lost_b', 'lost_r', 'allclicks') else '-'] if avg4 else []) for k in keys]
    z.table(['Metrik', a.now_short, a.then_short, 'Değişim'] + (['Önceki 4 hafta ort.'] if avg4 else []), rows)
    z.auto.append('Harcama %s, dönüşüm %s.' % (move(rel(T['cost'], P['cost'])), move(rel(T['conversions'], P['conversions']))) + (' Dönüşüm başı maliyet %s\'den %s\'e geldi (%s).' % (f(P['cpa']), f(T['cpa']), change(T['cpa'], P['cpa'])) if T['cpa'] and P['cpa'] else ''))
    w = s.why(T, P)
    if w and abs(w[2]) > .04:
        k = w[0]; z.auto.append('Maliyetteki değişimin asıl kaynağı %s: %s\'den %s\'e.%s' % ({'cpm': 'gösterim fiyatı', 'ctr': 'tıklama oranı', 'cvr': 'dönüşüm oranı'}[k], f(P[k], MET[k][1]), f(T[k], MET[k][1]), ' Tıklama maliyeti %s.' % move(rel(T['cpc'], P['cpc'])) if k == 'cvr' else ''))
        z.auto.append('Bu fark %s.' % {'güçlü': 'şansla açıklanamayacak kadar büyük', 'orta': 'büyük olasılıkla gerçek, ama kesin değil', 'zayıf': 'haftalık dalgalanma payının içinde kalabilir'}.get(s.proof(gt), 'için kanıt yok'))
    if T['aov'] and P['aov'] and abs(rel(T['aov'], P['aov'])) > .1: z.auto.append('Dönüşüm başı değer %s\'den %s\'e geldi; bu yüzden toplam değer dönüşüm sayısı kadar değişmedi (%s).' % (f(P['aov']), f(T['aov']), change(T['value'], P['value'])))
    if s.isdaily:
        dd = [x for x in s.days if x[0] > ce - timedelta(days=max(28, 2 * n)) and x[0] <= ce]
        if len(dd) > 8: L = [x[0].strftime('%d.%m') for x in dd]; z.html = '<div class="two"><div class="panel"><h4>Günlük harcama</h4>%s</div><div class="panel"><h4>Günlük dönüşüm</h4>%s</div></div>' % (D.line([('Harcama', 'var(--s1)', [x[1] for x in dd])], L, D.cmp_, 190), D.line([('Dönüşüm', 'var(--s3)', [x[2] for x in dd])], L, D.cmp_, 190))
    if len(M) >= 3: z.table(['Hafta', 'Harcama', cl, 'TO (CTR)', 'Dönüşüm', 'Dönüşüm başı maliyet', 'Dönüşüm değeri'], [[X.span(ce - timedelta(days=7 * k + 6), ce - timedelta(days=7 * k))[:-5], f(m['cost']), f(m['clicks'], 'n'), f(m['ctr'], 'p2'), f(m['conversions'], 'd1'), f(m['cpa']), f(m['value'])] for k, m in sorted(M.items())], 'Son %d hafta' % len(M))
    S.append(z.close())
    # ---- what moved
    d = T['conversions'] - P['conversions']; C = sorted([(g, g[1]['conversions'] - g[0]['conversions'], g[1]['cost'] - g[0]['cost']) for g in s.camps], key=lambda x: x[1] if d < 0 else -x[1])
    if len(s.camps) > 1 and abs(d) >= 1:
        z = Sec('neden', 'Ne değiştirdi?'); mv = [x for x in C if x[1] * d > 0][:8]; ot = sorted([x for x in C if x[1] * d < 0], key=lambda x: -abs(x[1]))[:4]; gross = sum(x[1] for x in C if x[1] * d > 0)
        z.table(['Kampanya', 'Dönüşüm farkı', 'Farkın payı', 'Harcama farkı', 'Dönüşüm başı maliyet', 'Asıl neden'], [[nm(g['campaign']), ('%s%s' % ('+' if x > 0 else '-', f(abs(x), 'd1')), 'good' if x > 0 else 'bad'), f(x / gross, 'p') if x * d > 0 else 'ters yönde', '%s%s' % ('+' if c > 0 else '-' if c < 0 else '', f(abs(c))), '%s → %s' % (f(g['m'][0]['cpa']), f(g['m'][1]['cpa'])), reason(s, g) or '-'] for g, x, c in mv + ot])
        k = 0; ac = 0
        for x in mv: ac += x[1]; k += 1; 
        k = next((i for i in range(1, len(mv) + 1) if sum(x[1] for x in mv[:i]) / gross >= .6), len(mv)); sh = sum(x[1] for x in mv[:k]) / gross
        z.auto.append('Dönüşüm %s\'den %s\'e %s. %s %s\'i %s kampanyadan geliyor: %s.' % (f(P['conversions'], 'd1'), f(T['conversions'], 'd1'), 'indi' if d < 0 else 'çıktı', 'Kaybın' if d < 0 else 'Artışın', f(sh, 'p'), 'tek' if k == 1 else str(k), ', '.join('%s (%s\'den %s\'e)' % (nm(x[0]['campaign']), f(x[0][0]['conversions'], 'd1'), f(x[0][1]['conversions'], 'd1')) for x in mv[:k])))
        cap_ = [x for x in mv[:k] if captive(x[0]['campaign'])]
        if cap_ and d < 0 and s.plat == 'google': z.auto.append('Bunların içinde marka araması var. Marka araması talebi yansıtır: düşüş reklamdan değil, o hafta markayı arayan kişi sayısından gelebilir. Marka teriminin arama hacmiyle karşılaştırın.')
        if ot: z.auto.append('Ters yönde gidenler: %s.' % ', '.join('%s (%s%s)' % (nm(x[0]['campaign']), '+' if x[1] > 0 else '-', f(abs(x[1]), 'd1')) for x in ot[:3]))
        mx = max(abs(x[1]) for x in mv + ot); z.html = '<div class="panel"><h4>Dönüşüm farkına katkı</h4>%s</div>' % D.bars([(nm(g['campaign']), abs(x), 'var(--good)' if x > 0 else 'var(--crit)', '%s%s' % ('+' if x > 0 else '-', f(abs(x), 'd1'))) for g, x, _ in mv + ot], 46, mx)
        S.append(z.close())
    # ---- campaign types
    kinds = defaultdict(lambda: {1: defaultdict(float), 0: defaultdict(float)})
    for g in s.camps:
        k = D.typ(g.get('channel_type')) if s.plat == 'google' and g.get('channel_type') else GOALS[g['goal']][0]
        for p in (1, 0):
            for m, v in g[p].items(): kinds[k][p][m] += v if m != 'reach' else 0
    if len(kinds) > 1:
        z = Sec('tur', 'Kampanya türü' if s.plat == 'google' else 'Kampanya amacı'); K = sorted(((k, dict(v, m={p: X.metrics(v[p], s.ck) for p in (1, 0)})) for k, v in kinds.items()), key=lambda x: -x[1][1]['cost'])
        z.table(['Tür' if s.plat == 'google' else 'Amaç', 'Harcama', 'Pay', 'Değişim', cl, 'Ort. TBM', 'Dönüşüm', 'Değişim', 'Dönüşüm başı maliyet', 'Değişim'], [[k, cell(s, g, 'cost'), f(g[1]['cost'] / T['cost'] if T['cost'] else 0, 'p'), delta(s, g, 'cost'), cell(s, g, 'clicks'), cell(s, g, 'cpc'), cell(s, g, 'conversions'), delta(s, g, 'conversions'), cell(s, g, 'cpa'), delta(s, g, 'cpa')] for k, g in K]); ns = [(k, g) for k, g in K if k in ('Trafik', 'Erişim', 'Video', 'Etkileşim')]
        z.auto.append('Harcamanın %s\'i %s tarafında.' % (f(K[0][1][1]['cost'] / (T['cost'] or 1), 'p'), K[0][0]))
        if ns: z.auto.append('%s kampanyalarını dönüşüm başı maliyetle değerlendirmeyin; onlar için tıklama ve sayfa görüntüleme maliyetine bakılır.' % ' ve '.join(k for k, _ in ns))
        S.append(z.close())
    # ---- campaigns
    mixed = any(g['goal'] not in ('satis', 'uygulama') for g in s.camps); z = Sec('kampanya', 'Kampanyalar'); R = []
    for g in s.camps:
        k = main_metric(s, g); R.append([nm(g['campaign']), GOALS[g['goal']][0] if s.plat != 'google' or not g.get('channel_type') else D.typ(g['channel_type']), cell(s, g, 'cost'), delta(s, g, 'cost'), cell(s, g, 'clicks'), cell(s, g, 'ctr'), cell(s, g, 'conversions'), delta(s, g, 'conversions'), cell(s, g, 'cpa'), delta(s, g, 'cpa'), s.proof(g)] + ([('%s %s (%s)' % (MET[k][0], f(g['m'][1][k]), change(g['m'][1][k], g['m'][0][k])) if g['goal'] not in ('satis', 'uygulama') else 'Dönüşüm başı maliyet')] if mixed else []))
    R.append(['Kampanya toplamı', '', f(T['cost']), delta(s, gt, 'cost'), f(T['clicks'], 'n'), f(T['ctr'], 'p2'), f(T['conversions'], 'd1'), delta(s, gt, 'conversions'), f(T['cpa']), delta(s, gt, 'cpa'), s.proof(gt)] + ([''] if mixed else [])); z.table(['Kampanya', 'Tür' if s.plat == 'google' else 'Amaç', 'Harcama', 'Değişim', cl, 'TO (CTR)', 'Dönüşüm', 'Değişim', 'Dönüşüm başı maliyet', 'Değişim (maliyet)', 'Kanıt'] + (['Ana ölçüt'] if mixed else []), R)
    J = [g for g in s.camps if g['goal'] in ('satis', 'uygulama') and g[1]['conversions'] and not captive(g['campaign']) and not s.odd(g)]
    if len(J) > 1 and s.bar:
        b = min(J, key=lambda g: g['m'][1]['cpa']); worse = [g for g in J if g['m'][1]['cpa'] > 1.25 * s.bar and g[1]['cost'] > .03 * T['cost']]
        z.auto.append('Marka ve yeniden hedefleme dışında en ucuz kampanya %s: dönüşüm başı %s.' % (nm(b['campaign']), f(b['m'][1]['cpa'])))
        if worse: z.auto.append('%s olan %s\'nin belirgin üstünde kalanlar: %s. Bunlar harcamanın %s\'i.' % ('Hedef' if s.plat in a.hedef else 'Marka dışı ortalama', f(s.bar), ', '.join('%s (%s)' % (nm(g['campaign']), f(g['m'][1]['cpa'])) for g in worse[:4]), f(sum(g[1]['cost'] for g in worse) / T['cost'], 'p')))
    up = [g for g in s.camps if g['goal'] in ('satis', 'uygulama') and s.proof(g) == 'güçlü' and abs(rel(g['m'][1]['cpa'], g['m'][0]['cpa']) or 0) > .1]
    if up: z.auto.append('Maliyet değişimi kanıtlı olanlar: %s.' % ', '.join('%s (%s)' % (nm(g['campaign']), change(g['m'][1]['cpa'], g['m'][0]['cpa'])) for g in up[:4]))
    else: z.auto.append('Hiçbir satış kampanyasındaki maliyet değişimi tek başına güçlü kanıta ulaşmıyor; yüzdeleri dikkatli okuyun.')
    S.append(z.close())
    # ---- ad sets
    if s.groups:
        z = Sec('grup', unit[0] + ('setleri' if s.plat == 'meta' else '')); z.title = unit[2][:1].upper() + unit[2][1:]; G = [g for g in s.groups if g[1]['cost'] or g[0]['cost']]; fr = any(g['m'][1]['frequency'] for g in G)
        z.table([unit[0], 'Kampanya', 'Harcama', 'Değişim'] + (['Sıklık'] if fr else []) + ['TO (CTR)', 'Ort. TBM', 'Dönüşüm', 'Değişim', 'Dönüşüm başı maliyet', 'Değişim (maliyet)', 'Kanıt'], [[g['adgroup'], nm(g['campaign']), cell(s, g, 'cost'), delta(s, g, 'cost')] + ([cell(s, g, 'frequency')] if fr else []) + [cell(s, g, 'ctr'), cell(s, g, 'cpc'), cell(s, g, 'conversions'), delta(s, g, 'conversions'), cell(s, g, 'cpa'), delta(s, g, 'cpa'), s.proof(g)] for g in G]); tc = sum(g[1]['cost'] for g in G) or 1
        z.auto.append('%s %s harcadı. ' % (f(sum(1 for g in G if g[1]['cost']), 'n'), unit[1]) + ('İlk 3 %s bu düzeydeki harcamanın %s\'ini aldı.' % (unit[1], f(sum(g[1]['cost'] for g in G[:3]) / tc, 'p')) if len(G) > 5 else 'En büyüğü %s: harcamanın %s\'i.' % (G[0]['adgroup'], f(G[0][1]['cost'] / tc, 'p'))))
        if tc < .9 * T['cost']: z.auto.append('Bu düzey toplam harcamanın %s\'ini kapsıyor; kalanı burada ayrı görünmeyen kampanyalarda.' % f(tc / T['cost'], 'p'))
        bad = [g for g in G if g['goal'] == 'satis' and s.bar and X.cpa_ci(g[1]['cost'], g[1]['conversions'], s.phi, .9)[0] and X.cpa_ci(g[1]['cost'], g[1]['conversions'], s.phi, .9)[0] > 1.05 * s.bar]
        if bad: z.auto.append('Kesin pahalı olanlar: %s.' % ', '.join('%s (%s)' % (g['adgroup'], f(g['m'][1]['cpa']) if g[1]['conversions'] else 'dönüşüm yok, %s' % f(g[1]['cost'])) for g in bad[:4]))
        S.append(z.close())
    # ---- creatives
    if s.ads: S.append(creatives(s, a, 'kreatif', 'Kreatifler' if s.plat != 'google' else 'Reklamlar', s.ads, 'ad').close())
    if s.assets: S.append(creatives(s, a, 'varlik', 'Öğeler (başlık, görsel, video)', s.assets, 'asset').close())
    # ---- keywords and searches
    K = s.level(('keyword', 'match_type')) if any({'keyword'} <= k and 'search_term' not in k for k in s.B.lv) else []
    if K:
        z = Sec('kelime', 'Anahtar kelimeler'); qs = any(g.get('qs') for g in K); tc = sum(g[1]['cost'] for g in K) or 1
        z.table(['Anahtar kelime', 'Eşleme', 'Harcama', 'Değişim', 'Tıklama', 'Ort. TBM', 'Dönüşüm', 'Değişim', 'Dönüşüm başı maliyet', 'Değişim (maliyet)'] + (['Kalite puanı'] if qs else []), [[g['keyword'], D.tr(g['match_type']) or '-', cell(s, g, 'cost'), delta(s, g, 'cost'), cell(s, g, 'clicks'), cell(s, g, 'cpc'), cell(s, g, 'conversions'), delta(s, g, 'conversions'), cell(s, g, 'cpa'), delta(s, g, 'cpa')] + ([f(g['qs'], 'n') if g.get('qs') else '-'] if qs else []) for g in K]); no = [g for g in K if not g[1]['conversions'] and g[1]['cost']]
        z.auto.append('En çok harcayan kelime "%s" (%s, dönüşüm başı %s).' % (K[0]['keyword'], f(K[0][1]['cost']), f(K[0]['m'][1]['cpa']))); no and z.auto.append('Dönüşüm getirmeyen %s kelime %s harcadı; kelime harcamasının %s\'i.' % (f(len(no), 'n'), f(sum(g[1]['cost'] for g in no)), f(sum(g[1]['cost'] for g in no) / tc, 'p')))
        low = [g for g in K if g.get('qs') and g['qs'] <= 4]
        if low: z.auto.append('Kalite puanı 4 ve altı olan kelimeler harcamanın %s\'i.' % f(sum(g[1]['cost'] for g in low) / tc, 'p'))
        S.append(z.close())
    Q = s.level('search_term')
    if Q:
        z = Sec('terim', 'Arama terimleri'); tc = sum(g[1]['cost'] for g in Q) or 1; H = ['Arama terimi', 'Harcama', 'Değişim', 'Tıklama', 'Dönüşüm', 'Değişim', 'Dönüşüm başı maliyet']; row = lambda g: [g['search_term'], cell(s, g, 'cost'), delta(s, g, 'cost'), cell(s, g, 'clicks'), cell(s, g, 'conversions'), delta(s, g, 'conversions'), cell(s, g, 'cpa')]
        z.table(H, [row(g) for g in Q[:200]], 'En çok harcayanlar'); new = [g for g in Q if not g[0]['cost'] and not g[0]['impressions'] and g[1]['cost']]; no = sorted([g for g in Q if not g[1]['conversions'] and g[1]['cost']], key=lambda g: -g[1]['cost']); had = any(g[0]['cost'] for g in Q)
        if had and new: z.table(H, [row(g) for g in new[:60]], 'Bu dönem ilk kez görünenler'); z.auto.append('Bu dönem ilk kez %s arama harcadı: toplam %s, %s dönüşüm.' % (f(len(new), 'n'), f(sum(g[1]['cost'] for g in new)), f(sum(g[1]['conversions'] for g in new), 'd1')))
        if no:
            z.table(H, [row(g) for g in no[:60]], 'Dönüşüm getirmeyenler'); zt = X.A.zero_tail([dict(search_term=g['search_term'], cost=g[1]['cost'], conversions=g[1]['conversions']) for g in Q], ['search_term'], s.avg)
            z.auto.append('Dönüşümsüz aramalar harcamanın %s\'i (%s).' % (f(sum(g[1]['cost'] for g in no) / tc, 'p'), f(sum(g[1]['cost'] for g in no))) + (' Bu hacimde yaklaşık %s\'i şansla da dönüşümsüz kalırdı.' % f(zt['zero_cost_by_chance'] / zt['cost'], 'p') if zt else ''))
        S.append(z.close())
    # ---- breakdowns
    z = Sec('kirilim', 'Kırılımlar'); G_ = {'female': 'Kadın', 'male': 'Erkek', 'kadin': 'Kadın', 'erkek': 'Erkek'}; DV = {'mobile': 'Mobil', 'mobile phones': 'Mobil', 'cep telefonlari': 'Mobil', 'desktop': 'Bilgisayar', 'computers': 'Bilgisayar', 'bilgisayarlar': 'Bilgisayar', 'tablets': 'Tablet', 'tablet': 'Tablet', 'connected tv': 'TV ekranı', 'tv screens': 'TV ekranı', 'iphone': 'iPhone', 'android smartphone': 'Android telefon'}
    show = {'gender': lambda v: G_.get(fold(v), 'Bilinmiyor'), 'device': lambda v: DV.get(fold(v).replace('_', ' '), v), 'age': lambda v: 'Bilinmiyor' if re.search('unknown|undeter|bilinmi', fold(v)) else re.sub(r'(\d+)_(\d+)$', r'\1-\2', re.sub(r'(\d+)_UP$', r'\1+', str(v).replace('AGE_RANGE_', ''))), 'dow': lambda v: ['Pazartesi', 'Salı', 'Çarşamba', 'Perşembe', 'Cuma', 'Cumartesi', 'Pazar'][weekday(v)] if weekday(v) is not None else v}
    for dim, ti in (('network', 'Kanal (Performance Max)' if s.plat == 'google' else 'Kanal'), ('placement', 'Yerleşim'), ('customer_type', 'Yeni ve mevcut müşteri'), ('segment', 'Kitle'), ('device', 'Cihaz'), ('age', 'Yaş'), ('gender', 'Cinsiyet'), ('region', 'Bölge'), ('url', 'Açılış sayfası'), ('dow', 'Gün'), ('hour', 'Saat')):
        ks = [k for k in s.B.lv if dim in k and k - {dim} <= {'campaign', 'adgroup', 'age', 'gender', 'dow', 'hour'} and not (dim in ('campaign',))]
        if not ks: continue
        L = s.finish(X.add([r for r in s.B.rows([dim], ('campaign', 'adgroup', 'age', 'gender', 'dow', 'hour')) if r.get(dim)], [dim]))
        if len(L) < 2 or not sum(g[1]['cost'] for g in L): continue
        tc, tv = sum(g[1]['cost'] for g in L), sum(g[1]['conversions'] for g in L); av = div(tc, tv); sh = show.get(dim, lambda v: D.tr(v) or v)
        if dim in ('hour', 'dow', 'age'): L.sort(key=lambda g: (weekday(g[dim]) if dim == 'dow' else int((re.search(r'\d+', str(g[dim])) or [99])[0]) if re.search(r'\d', str(g[dim])) else 99) or 0)
        def verdict(g):
            if not av: return ''
            lo, hi = X.cpa_ci(g[1]['cost'], g[1]['conversions'], max(1.15, s.phi), .95); return ('kesin ucuz', 'good') if hi and hi < av else ('kesin pahalı', 'bad') if lo and lo > av * 1.05 else 'fark kanıtlı değil'
        z.table([ti, 'Harcama', 'Pay', 'Değişim', 'TO (CTR)', 'Dönüşüm', 'Değişim', 'Dönüşüm başı maliyet', 'Değişim (maliyet)', 'Ortalamaya göre'], [[sh(g[dim]), cell(s, g, 'cost'), f(g[1]['cost'] / tc, 'p'), delta(s, g, 'cost'), cell(s, g, 'ctr'), cell(s, g, 'conversions'), delta(s, g, 'conversions'), cell(s, g, 'cpa'), delta(s, g, 'cpa'), verdict(g)] for g in L if g[1]['cost'] or g[0]['cost']], ti, dim == 'hour')
        V = [(g, verdict(g)) for g in L]; ch = [g for g, v in V if v and v[0] == 'kesin ucuz']; ex = [g for g, v in V if v and v[0] == 'kesin pahalı']; big = max(L, key=lambda g: g[1]['cost'])
        if dim != 'hour' and (ch or ex): z.auto.append('%s: en çok harcayan %s (%s).' % (ti, sh(big[dim]), f(big[1]['cost'] / tc, 'p')) + (' Ortalamadan (%s) kesin ucuz: %s.' % (f(av), ', '.join('%s (%s)' % (sh(g[dim]), f(g['m'][1]['cpa'])) for g in ch[:3])) if ch else '') + (' Kesin pahalı: %s.' % ', '.join('%s (%s)' % (sh(g[dim]), f(g['m'][1]['cpa']) if g[1]['conversions'] else 'dönüşüm yok') for g in ex[:3]) if ex else ''))
        elif dim != 'hour': z.auto.append('%s: en çok harcayan %s (%s); aradaki maliyet farkları kanıtlanacak kadar büyük değil.' % (ti, sh(big[dim]), f(big[1]['cost'] / tc, 'p')))
        if dim == 'hour': z.html += '<div class="panel"><h4>Saate göre harcama</h4>%s</div>' % D.cols([(sh(g[dim]), g[1]['cost'], 'var(--s1)', '', '%s:00 · %s · %s dönüşüm' % (sh(g[dim]), f(g[1]['cost']), f(g[1]['conversions'], 'd1'))) for g in L], 130)
    A_ = next((t for t in s.B.tabs if 'rival' in t.cols and t.rows), None)
    if A_: z.table(['Rakip', 'Gösterim payı', 'Aynı açık artırmaya girme', 'Sizi geçme', 'Sayfa üstü', 'En üst sıra', 'Sizin geçme payınız'], [[r['rival']] + [f(r.get(k), 'p') if r.get(k) is not None else '-' for k in ('is_share', 'overlap', 'pos_above', 'top_rate', 'abs_top', 'outrank')] for r in A_.rows if r['_p'] == 1][:10], 'Açık artırma')
    if z.tables: S.append(z.close())
    # ---- checklist
    z = Sec('kontrol', 'Kontrol listesi'); SV = {'Yüksek': 'bad', 'Orta': 'warn', 'Fırsat': 'good', 'Bilgi': 'dim'}
    if s.checks: z.table(['Önem', 'Nerede', 'Ne oldu', 'Kanıt', 'Ne yapmalı'], [[(c['sev'], SV[c['sev']]), c['where'], c['what'], c['proof'], c['act']] for c in s.checks])
    else: z.auto = ['Kurallara takılan bir durum yok.']
    S.append(z.close()); return S

def creatives(s, a, key, title, L, dim):
    f = lambda v, k='tl': fmt(v, k, s.cur); z = Sec(key, title); on = [g for g in L if g[1]['cost'] or g[1]['conversions']]; off = [g for g in L if not g[1]['cost'] and g[0]['cost']]; tc = sum(g[1]['cost'] for g in on) or 1; nm = s.name
    hk = any(g['m'][1]['hook'] for g in on); hd = any(g['m'][1]['hold'] for g in on); fr = any(g['m'][1]['frequency'] for g in on); st = any(g.get('ad_strength') for g in on); vid = '3 sn izleme' if any(g[1]['v3s'] for g in on) else '2 sn izleme' if any(g[1]['v2s'] for g in on) else '6 sn izleme'; mix = any(g['key'] != 'cpa' for g in on); ty = dim == 'asset' and any(g.get('asset_type') for g in on)
    AT = {'headline': 'Başlık', 'long headline': 'Uzun başlık', 'description': 'Açıklama', 'youtube video': 'Video', 'marketing image': 'Görsel', 'square marketing image': 'Kare görsel', 'portrait marketing image': 'Dikey görsel', 'logo': 'Logo', 'business name': 'İşletme adı', 'sitelink': 'Site bağlantısı', 'callout': 'Açıklama metni'}; at = lambda g: AT.get(fold(g.get('asset_type') or '').replace('_', ' '), g.get('asset_type') or '-')
    full = lambda g: s.short(g, 300)
    z.table(['Kreatif' if dim == 'ad' else 'Öğe', 'Durum'] + (['Tür'] if ty else []) + ['Kampanya', 'Harcama', 'Pay', 'Değişim'] + (['Sıklık'] if fr else []) + ([vid] if hk else []) + (['Kalma'] if hd else []) + ['TO (CTR)', 'Değişim (TO)', 'Ort. TBM', 'Dönüşüm', 'Değişim', 'Dönüşüm başı maliyet', 'Değişim (maliyet)'] + (['Reklam gücü'] if st else []) + ['Okuma'],
            [[full(g), (g['tag'], TAGC.get(g['tag'], ''))] + ([at(g)] if ty else []) + [nm(g['campaign']) + (' › ' + g['adgroup'] if g.get('adgroup') else ''), cell(s, g, 'cost'), f(g[1]['cost'] / tc, 'p'), delta(s, g, 'cost')] + ([cell(s, g, 'frequency')] if fr else []) + ([cell(s, g, 'hook')] if hk else []) + ([cell(s, g, 'hold')] if hd else []) + [cell(s, g, 'ctr'), delta(s, g, 'ctr'), cell(s, g, 'cpc'), cell(s, g, 'conversions'), delta(s, g, 'conversions'), cell(s, g, 'cpa'), delta(s, g, 'cpa')] + ([D.TR.get(str(g.get('ad_strength') or '').lower(), g.get('ad_strength') or '-')] if st else []) + [read_creative(g)] for g in on])
    if off: z.table(['Kreatif' if dim == 'ad' else 'Öğe', 'Kampanya', 'Önceki dönem harcaması', 'Önceki dönem dönüşümü', 'Dönüşüm başı maliyet'], [[full(g), nm(g['campaign']), f(g['m'][0]['cost']), f(g['m'][0]['conversions'], 'd1'), f(g['m'][0]['cpa'])] for g in off[:40]], 'Bu dönem harcamayanlar')
    if on:
        z.auto.append('%s %s harcadı; en büyüğü %s, bu düzeydeki harcamanın %s\'i.' % (f(len(on), 'n'), 'kreatif' if dim == 'ad' else 'öğe', s.short(on[0]), f(on[0][1]['cost'] / tc, 'p')))
        m = lambda g: '%s (%s)' % (s.short(g), f(g['m'][1][g['key']])); B = lambda *t: [g for g in on if g['tag'] in t]; kname = 'Sıralama ölçütü kampanyanın amacına göre değişir: satışta dönüşüm maliyeti, trafikte tıklama maliyeti.' if mix else ''
        if B('Güçlü'): z.auto.append('%s kesin ucuz: %s.' % ('Hedefe göre' if s.plat in a.hedef and not mix else 'Karşılaştırma ölçütüne göre' if s.plat in a.hedef else 'Benzerlerine göre', ', '.join(m(g) for g in B('Güçlü')[:4])))
        if B('Zayıf', 'Zayıf, yoruluyor'): z.auto.append('Kesin pahalı: %s.' % ', '.join(m(g) for g in B('Zayıf', 'Zayıf, yoruluyor')[:4]))
        mv = sorted([(g, g[1]['conversions'] - g[0]['conversions']) for g in L], key=lambda x: x[1]); lose, gain = mv[0], mv[-1]; tell = lambda x: '%s (%s\'den %s\'e)' % (s.short(x[0]), f(x[0][0]['conversions'], 'd1'), f(x[0][1]['conversions'], 'd1'))
        if dim == 'ad' and max(-lose[1], gain[1]) >= 5: z.auto.append(' '.join(x for x in ('Dönüşümü en çok düşen: %s.' % tell(lose) if lose[1] <= -5 else '', 'En çok artan: %s.' % tell(gain) if gain[1] >= 5 else '') if x))
        t = [g for g in on if g.get('tired')]
        if t: z.auto.append('Yorulma işareti: %s.' % ', '.join('%s (tıklama oranı %s\'den %s\'e)' % (s.short(g), f(g['m'][0]['ctr'], 'p2'), f(g['m'][1]['ctr'], 'p2')) for g in t[:4]))
        n = [g for g in on if g.get('isnew')]
        if n: z.auto.append('Bu dönem başlayan: %s.' % ', '.join(s.short(g) for g in n[:5]))
        w = [g for g in on if g.get('weak') and g[1]['cost'] / tc > .04]
        if w: z.auto.append('Nerede kaybediyorlar: %s.' % '; '.join('%s: %s' % (s.short(g), WEAK[g['weak']].lower().replace('i̇', 'i')) for g in w[:4]))
        kname and z.auto.append(kname)
        if tc < .85 * s.T[1]['cost'] and dim == 'ad': z.auto.append('Bu tablo toplam harcamanın %s\'ini kapsıyor%s.' % (f(tc / s.T[1]['cost'], 'p'), '; Performance Max reklamları ayrı satır vermez, onlar için öğe tablosuna bakın' if s.plat == 'google' else ''))
        if dim == 'asset': z.auto.append('Öğe rakamları birlikte gösterildikleri reklamlardan tekrar tekrar sayılır. Toplanmaz, yalnız sıralama için kullanılır.')
    z.html = cards(s, a, on[:12], tc, dim, at); return z

def picture(a, g):
    if a.gorseller:
        if not hasattr(a, '_pics'): a._pics = {fold(os.path.splitext(n)[0]): os.path.join(a.gorseller, n) for n in os.listdir(a.gorseller) if n.lower().endswith(('.png', '.jpg', '.jpeg', '.webp', '.gif'))}
        p = next((a._pics[fold(k)] for k in (g.get('ad_id'), g.get('ad'), g.get('asset')) if k and fold(k) in a._pics), None)
        if p and os.path.getsize(p) < 900000: return 'data:image/%s;base64,%s' % (os.path.splitext(p)[1][1:].lower().replace('jpg', 'jpeg'), base64.b64encode(open(p, 'rb').read()).decode())
    return g['thumb'] if str(g.get('thumb') or '').startswith('https://') else ''
def spark(v, w=120, h=26):
    v = [x for x in v]; q = [x for x in v if x is not None]
    if len(q) < 4 or not max(q): return ''
    m = max(q); return '<svg class="spk" viewBox="0 0 %d %d" aria-hidden="true"><polyline fill="none" stroke="var(--s1)" stroke-width="2" points="%s"/></svg>' % (w, h, ' '.join('%.1f,%.1f' % (i / (len(v) - 1) * w, h - 2 - x / m * (h - 4)) for i, x in enumerate(v) if x is not None))
def cards(s, a, L, tc, dim, at):
    if not L: return ''
    f = lambda v, k='tl': fmt(v, k, s.cur); by = defaultdict(lambda: defaultdict(lambda: [0, 0])); o = ''
    if s.isdaily and dim == 'ad':
        for r in s.adrows:
            if r.get('date') and r['date'] <= s.per[1]: b = by[(r.get('campaign') or '', r.get('adgroup') or '', r.get('ad') or '')][r['date']]; b[0] += num(r, s.ck); b[1] += num(r, 'impressions')
    for g in L:
        img = picture(a, g); d = sorted(by.get((g['campaign'], g.get('adgroup') or '', g.get('ad') or ''), {}).items())[-28:]; sp = spark([b[0] / b[1] if b[1] > 200 else None for _, b in d]); q = g['m'][1]
        ks = ['cost', g['key'], 'ctr'] + (['hook'] if q['hook'] else []) + (['hold'] if q['hold'] else []) + (['conversions'] if g['key'] != 'cpa' or not q['cpa'] else ['conversions']) + (['frequency'] if q['frequency'] else [])
        o += '<div class="cre">%s<div class="ct"><b>%s</b><span class="tag %s">%s</span></div><div class="cs">%s</div>%s<dl>%s</dl>%s%s</div>' % ('<img src="%s" alt="" loading="lazy">' % E(img) if img else '', E(s.short(g, 90)), TAGC.get(g['tag'], ''), E(g['tag']), E(s.name(g['campaign']) + (' › ' + g['adgroup'] if g.get('adgroup') else '')), '<p class="cb">%s</p>' % E(' · '.join(x for x in (g.get('headline'), g.get('body')) if x and x != g.get('ad'))[:220]) if g.get('headline') or g.get('body') else '',
            ''.join('<div><dt>%s</dt><dd>%s %s</dd></div>' % (E(MET[k][0]), f(q[k], MET[k][1]), chip(delta(s, g, k))) for k in dict.fromkeys(ks)), '<div class="cs">Tıklama oranı, son %d gün%s</div>' % (len(d), sp) if sp else '', '<p class="cr">%s</p>' % E(' · '.join(x for x in (D.cap(read_creative(g)) if read_creative(g) else '', 'yayında %s' % ago(g) if g.get('age') else '') if x)) if read_creative(g) or g.get('age') else '')
    return '<div class="cres">%s</div>' % o

# ------------------------------------------------------------------ campaign > ad set > creative tree
def tree(s):
    f = lambda v, k='tl': fmt(v, k, s.cur); child = s.ads or s.assets; hk = any(g['m'][1]['hook'] for g in child); vk = any(g['m'][1]['value'] for g in s.camps); fr = any(g['m'][1]['frequency'] for g in s.camps + s.groups + child); K = ['cost', 'impressions'] + (['frequency'] if fr else []) + ['cpm', 'clicks', 'ctr', 'cpc'] + (['hook', 'hold'] if hk else []) + (['lpr'] if any(g['m'][1]['lpr'] for g in s.camps) else []) + ['conversions', 'cvr', 'cpa'] + (['value', 'roas'] if vk else []); DK = {'cost', 'ctr', 'cpc', 'conversions', 'cvr', 'cpa', 'roas'}
    by, ch = defaultdict(list), defaultdict(list); [by[g['campaign']].append(g) for g in s.groups]; have = {(g['campaign'], g['adgroup']) for g in s.groups}; [ch[(g['campaign'], g.get('adgroup') or '')].append(g) for g in (s.ads + s.assets if s.plat == 'google' else child)]
    def row(g, lv, label, i, par, kids, tag=''):
        return '<tr class="l%d" data-id="%s" data-par="%s"%s><td class="nm">%s%s%s</td>%s</tr>' % (lv, i, par, ' hidden' if lv else '', '<button aria-expanded="false" aria-label="Aç">▸</button>' if kids else '<span class="sp"></span>', E(label), ' <span class="tag %s">%s</span>' % (TAGC.get(tag, ''), E(tag)) if tag else '', ''.join('<td class="n">%s%s</td>' % (f(g['m'][1][k], MET[k][1]).replace(' ', '\u00a0'), chip(delta(s, g, k)) if k in DK else '') for k in K))
    o = ''
    for i, c in enumerate(s.camps):
        G = by.get(c['campaign'], []); loose = ch.get((c['campaign'], ''), []); o += row(c, 0, s.name(c['campaign']), 'c%d' % i, '', G or loose)
        for j, g in enumerate(G):
            A_ = ch.get((c['campaign'], g['adgroup']), []); o += row(g, 1, g['adgroup'], 'c%dg%d' % (i, j), 'c%d' % i, A_)
            for q, x in enumerate(A_[:60]): o += row(x, 2, s.short(x, 90), 'c%dg%da%d' % (i, j, q), 'c%dg%d' % (i, j), None, x['tag'])
        for q, x in enumerate(loose[:60]): o += row(x, 1, s.short(x, 90), 'c%da%d' % (i, q), 'c%d' % i, None, x['tag'])
    return '<div class="tw tree"><table><thead><tr><th>Kampanya › %s › kreatif</th>%s</tr></thead><tbody>%s</tbody></table></div>' % (s.unit[1], ''.join('<th class="n">%s</th>' % E(('Bağlantı tıklaması' if s.ck == 'link_clicks' else 'Tıklama') if k == 'clicks' else MET[k][0]) for k in K), o)

# ------------------------------------------------------------------ files
txt = lambda c: str(c[0] if isinstance(c, tuple) else c)
def md_table(h, R, n): return '\n'.join(['| %s |' % ' | '.join(h), '|%s' % ('---|' * len(h))] + ['| %s |' % ' | '.join(txt(c).replace('|', '/') for c in r) for r in (R[:n] + R[-1:] if len(R) > n and txt(R[-1][0]).endswith('toplamı') else R[:n])] + (['', '_%d satırdan ilk %d gösteriliyor; tamamı rapor.xlsx içinde._' % (len(R), n)] if len(R) > n else []))
def ht_table(h, R, n=60): return '<div class="tw"><table class="srt"><thead><tr>%s</tr></thead><tbody>%s</tbody></table></div>%s' % (''.join('<th%s>%s</th>' % ('' if i == 0 else ' class="n"' if re.search(r'^[-+]?[%\d]|^-$|yeni', txt(R[0][i]) if R else '') else '', E(x)) for i, x in enumerate(h)), ''.join('<tr%s>%s</tr>' % (' class="sum"' if txt(r[0]).endswith('toplamı') else '', ''.join('<td%s>%s</td>' % (' class="n"' if i and re.match(r'^[-+]?%?\d[\d.,]*( (TL|puan|[€$£]))?$|^[-+]%|^-$|^yeni$', txt(c)) else '', ('<span class="%s"%s>%s</span>' % (c[1], was(c), E(c[0])) if isinstance(c, tuple) and (c[1] or len(c) > 2) else E(txt(c)))) for i, c in enumerate(r))) for r in R[:n]), '<p class="note">%d satırdan ilk %d. Tamamı rapor.xlsx içinde.</p>' % (len(R), n) if len(R) > n else '')

def xlsx(path, sheets):
    """Plain .xlsx with a frozen, filterable header. sheets: [(name, header, rows)]; numbers stay numbers."""
    def ref(c): 
        s = ''; c += 1
        while c: c, r = divmod(c - 1, 26); s = chr(65 + r) + s
        return s
    def cellx(v, r, c):
        if v is None or v == '': return ''
        if isinstance(v, tuple): v, st = v
        else: st = 0
        at = '%s%d' % (ref(c), r)
        if isinstance(v, (int, float)): return '<c r="%s" s="%d"><v>%r</v></c>' % (at, st or 2, round(v, 6))
        return '<c r="%s" s="%d" t="inlineStr"><is><t xml:space="preserve">%s</t></is></c>' % (at, st, escape(re.sub(r'[\x00-\x08\x0b\x0c\x0e-\x1f]', '', str(v))))
    used = set(); names = []
    for n, _, _ in sheets:
        n = re.sub(r'[\[\]:*?/\\]', ' ', n)[:31]; b = n; i = 2
        while n.lower() in used: n = '%s %d' % (b[:28], i); i += 1
        used.add(n.lower()); names.append(n)
    with zipfile.ZipFile(path, 'w', zipfile.ZIP_DEFLATED) as z:
        z.writestr('[Content_Types].xml', '<?xml version="1.0" encoding="UTF-8"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/><Override PartName="/xl/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml"/>%s</Types>' % ''.join('<Override PartName="/xl/worksheets/sheet%d.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>' % (i + 1) for i in range(len(sheets))))
        z.writestr('_rels/.rels', '<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/></Relationships>')
        z.writestr('xl/workbook.xml', '<?xml version="1.0" encoding="UTF-8"?><workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"><sheets>%s</sheets></workbook>' % ''.join('<sheet name="%s" sheetId="%d" r:id="rId%d"/>' % (escape(n, {'"': '&quot;'}), i + 1, i + 1) for i, n in enumerate(names)))
        z.writestr('xl/_rels/workbook.xml.rels', '<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">%s<Relationship Id="rId%d" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/></Relationships>' % (''.join('<Relationship Id="rId%d" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet%d.xml"/>' % (i + 1, i + 1) for i in range(len(sheets))), len(sheets) + 1))
        z.writestr('xl/styles.xml', '<?xml version="1.0" encoding="UTF-8"?><styleSheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"><numFmts count="1"><numFmt numFmtId="164" formatCode="0.0%"/></numFmts><fonts count="2"><font><sz val="11"/><name val="Calibri"/></font><font><b/><sz val="11"/><color rgb="FFFFFFFF"/><name val="Calibri"/></font></fonts><fills count="3"><fill><patternFill patternType="none"/></fill><fill><patternFill patternType="gray125"/></fill><fill><patternFill patternType="solid"><fgColor rgb="FF1F3A5F"/></patternFill></fill></fills><borders count="1"><border/></borders><cellStyleXfs count="1"><xf/></cellStyleXfs><cellXfs count="5"><xf/><xf fontId="1" fillId="2" applyFont="1" applyFill="1" applyAlignment="1"><alignment wrapText="1" vertical="center"/></xf><xf numFmtId="4" applyNumberFormat="1"/><xf numFmtId="164" applyNumberFormat="1"/><xf numFmtId="3" applyNumberFormat="1"/></cellXfs></styleSheet>')
        for i, (_, h, R) in enumerate(sheets):
            wd = [min(60, max([len(str(x)) * .8 + 3] + [len(str(r[j][0] if isinstance(r[j], tuple) else r[j] or '')) + 2 for r in R[:200] if not isinstance(r[j][0] if isinstance(r[j], tuple) else r[j], float)])) for j, x in enumerate(h)]
            z.writestr('xl/worksheets/sheet%d.xml' % (i + 1), '<?xml version="1.0" encoding="UTF-8"?><worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"><sheetViews><sheetView workbookViewId="0"><pane ySplit="1" xSplit="1" topLeftCell="B2" activePane="bottomRight" state="frozen"/></sheetView></sheetViews><cols>%s</cols><sheetData>%s</sheetData><autoFilter ref="A1:%s%d"/></worksheet>' % (''.join('<col min="%d" max="%d" width="%.1f" customWidth="1"/>' % (j + 1, j + 1, max(9, x)) for j, x in enumerate(wd)), '<row r="1" ht="32" customHeight="1">%s</row>' % ''.join(cellx((x, 1), 1, j) for j, x in enumerate(h)) + ''.join('<row r="%d">%s</row>' % (k + 2, ''.join(cellx(v, k + 2, j) for j, v in enumerate(r))) for k, r in enumerate(R)), ref(len(h) - 1), len(R) + 1))
def sheets(P, a):
    out = []; ST = {'tl': 2, 'n': 4, 'd1': 2, 'd2': 2, 'p': 3, 'p2': 3}; KS = ['cost', 'impressions', 'reach', 'frequency', 'cpm', 'clicks', 'ctr', 'cpc', 'hook', 'hold', 'lpv', 'lpr', 'atc', 'ic', 'conversions', 'cvr', 'cpa', 'value', 'aov', 'roas', 'view', 'share', 'lost_b', 'lost_r']
    def sheet(s, name, L, dims, extra=()):
        ks = [k for k in KS if any(g['m'][p][k] for g in L for p in (1, 0))]; h = [d[1] for d in dims] + [e[1] for e in extra]
        for k in ks: lb = ('Bağlantı tıklaması' if s.ck == 'link_clicks' else 'Tıklama') if k == 'clicks' else MET[k][0]; h += [lb, lb + ' (önceki)', lb + ' (değişim)']
        R = []
        for g in L:
            r = [g.get(d[0]) or '' for d in dims] + [e[0](g) for e in extra]
            for k in ks: x, y = g['m'][1][k], g['m'][0][k]; t = ST[MET[k][1]]; r += [(x, t) if x is not None else None, (y, t) if y is not None else None, ((x - y) if MET[k][1] in ('p', 'p2') else (x / y - 1), 3) if x is not None and y else None]
            R.append(r)
        if L: out.append(('%s %s' % (NAMES[s.plat].split()[0], name), h, R))
    for s in P:
        if not s.live: continue
        pr = (lambda g: s.proof(g), 'Kanıt (maliyet değişimi)'); sheet(s, 'Kampanyalar', s.camps, [('campaign', 'Kampanya')], [(lambda g: GOALS[g['goal']][0], 'Amaç'), pr]); sheet(s, 'Setler' if s.plat == 'meta' else 'Gruplar', s.groups, [('campaign', 'Kampanya'), ('adgroup', s.unit[0])], [pr])
        cre = [(lambda g: g['tag'], 'Durum'), (read_creative, 'Okuma'), (lambda g: ago(g), 'Yayında'), (lambda g: g.get('headline') or '', 'Başlık'), (lambda g: g.get('body') or '', 'Metin')]
        sheet(s, 'Kreatifler' if s.plat != 'google' else 'Reklamlar', s.ads, [('campaign', 'Kampanya'), ('adgroup', s.unit[0]), ('ad', 'Kreatif')], cre); sheet(s, 'Öğeler', s.assets, [('campaign', 'Kampanya'), ('adgroup', 'Grup'), ('asset', 'Öğe'), ('asset_type', 'Tür')], cre[:2])
        if s.plat == 'google': sheet(s, 'Kelimeler', s.level(('keyword', 'match_type')) if any('keyword' in k and 'search_term' not in k for k in s.B.lv) else [], [('keyword', 'Anahtar kelime'), ('match_type', 'Eşleme')], [(lambda g: g.get('qs') or '', 'Kalite puanı')]); sheet(s, 'Arama terimleri', s.level('search_term')[:5000], [('search_term', 'Arama terimi')])
        for d, n in (('network', 'Kanallar'), ('placement', 'Yerleşim'), ('customer_type', 'Yeni-mevcut'), ('device', 'Cihaz'), ('age', 'Yaş'), ('gender', 'Cinsiyet'), ('region', 'Bölge'), ('url', 'Açılış sayfası'), ('hour', 'Saat'), ('dow', 'Gün')):
            L = s.finish(X.add([r for r in s.B.rows([d], ('campaign', 'adgroup', 'age', 'gender', 'dow', 'hour')) if r.get(d)], [d])); sheet(s, n, L, [(d, n)])
        if s.checks: out.append(('%s Kontrol listesi' % NAMES[s.plat].split()[0], ['Önem', 'Nerede', 'Ne oldu', 'Kanıt', 'Ne yapmalı'], [[c[k] for k in ('sev', 'where', 'what', 'proof', 'act')] for c in s.checks]))
    return out

CSS2 = '''body{padding:0 0 64px}.wrap{max-width:1240px;margin:0 auto;padding:20px 16px}.top{position:sticky;top:0;z-index:10;background:var(--surf);border-bottom:1px solid var(--line);display:flex;gap:16px;overflow-x:auto;white-space:nowrap;padding:8px 16px;font-size:13px}.top a{color:var(--ink2);text-decoration:none;padding:4px 0}.top a:hover,.top a:focus-visible{color:var(--s1);text-decoration:underline}.top b{color:var(--ink);padding:4px 0}h1{font-size:clamp(26px,4vw,42px);line-height:1.1}h2.pl{font-size:28px;margin:44px 0 4px;padding-top:18px;border-top:2px solid var(--ink)}section.s{background:var(--surf);border:1px solid var(--line);border-radius:12px;padding:18px 20px;margin-top:16px;scroll-margin-top:56px;min-width:0}section.s>h3{font:700 19px/1.25 var(--disp);color:var(--ink);margin:0 0 12px}h4{font:600 13px var(--body);color:var(--ink2);margin:14px 0 8px}.panel h4{margin-top:0}.two{display:grid;gap:14px;grid-template-columns:repeat(auto-fit,minmax(min(100%,340px),1fr))}.two>*,.panel{min-width:0}.panel{margin-top:12px}.two .panel{margin-top:0}
.read{margin:0 0 14px;padding:12px 16px 12px 32px;background:var(--surf2);border-radius:10px;display:flex;flex-direction:column;gap:6px;color:var(--ink2);font-size:14px}.read b{color:var(--ink)}.good{color:var(--good)}.bad{color:var(--crit)}.warn{color:var(--warn)}.info{color:var(--s1)}.dim{color:var(--ink3)}.note{font-size:12.5px;color:var(--ink3);margin:8px 0 0}td i,dd i{font-style:normal;font-size:11px;display:block}dd i{display:inline}td.n i:not(.good):not(.bad){color:var(--ink3)}tr.sum td{font-weight:600;color:var(--ink);border-top:2px solid var(--line)}.srt th{cursor:pointer}.srt th:hover{color:var(--ink)}table{font-variant-numeric:tabular-nums}td:first-child{color:var(--ink);min-width:170px;overflow-wrap:anywhere}section.s td:nth-child(3):not(.n){min-width:150px}.tw{max-height:640px;overflow:auto}thead th{position:sticky;top:0;background:var(--surf);z-index:1;vertical-align:bottom}
.tree table{font-size:12px}.tree td.nm{position:sticky;left:0;background:var(--surf);min-width:280px;max-width:360px;z-index:1}.tree thead th:first-child{left:0;z-index:2}.tree .l0 td{font-weight:500;color:var(--ink)}.tree .l1 td.nm{padding-left:26px}.tree .l2 td.nm{padding-left:52px;color:var(--ink2)}.tree .l1 td,.tree .l1 td.nm{background:var(--surf2)}.tree button{border:0;background:none;color:var(--ink2);cursor:pointer;font:inherit;width:20px;padding:2px}.tree button[aria-expanded=true]{transform:rotate(90deg)}.sp{display:inline-block;width:20px}
.tag{display:inline-block;font:500 11px var(--mono);padding:2px 7px;border-radius:99px;background:var(--surf2);border:1px solid var(--line);white-space:nowrap}.tag.good{background:var(--gb);border-color:transparent}.tag.bad{background:var(--cb);border-color:transparent}.tag.warn{background:var(--wb);border-color:transparent}.cres{display:grid;gap:12px;grid-template-columns:repeat(auto-fill,minmax(min(100%,270px),1fr));margin-bottom:16px}.cre{background:var(--surf2);border-radius:10px;padding:14px;min-width:0;display:flex;flex-direction:column;gap:8px}.cre img{width:100%;aspect-ratio:1.4;object-fit:cover;border-radius:7px}.ct{display:flex;gap:8px;justify-content:space-between;align-items:flex-start}.ct b{font-size:13.5px;overflow-wrap:anywhere;min-width:0}.cs{font-size:12px;color:var(--ink3);overflow-wrap:anywhere}.cb{margin:0;font-size:12.5px;color:var(--ink2)}.cr{margin:0;font-size:12.5px;color:var(--ink)}.cre dl{margin:0;display:grid;gap:3px}.cre dl div{display:flex;justify-content:space-between;gap:8px;font-size:12.5px}dt{color:var(--ink2)}dd{margin:0;font-variant-numeric:tabular-nums;text-align:right}.spk{height:26px;width:120px;margin-top:4px}
.dec{display:grid;gap:12px;grid-template-columns:repeat(auto-fit,minmax(min(100%,280px),1fr))}@media(max-width:700px){.wrap{padding:12px 10px}section.s{padding:14px}.tw table{width:max-content;min-width:100%}td:first-child{min-width:112px;max-width:150px}td:not(.n){max-width:220px}td:last-child:not(.n){min-width:150px}.tree td.nm{min-width:138px;max-width:150px;overflow-wrap:anywhere}.tree .l1 td.nm{padding-left:14px}.tree .l2 td.nm{padding-left:24px}}
@media print{@page{size:A4 landscape;margin:9mm}.top{display:none}.tw{max-height:none;overflow:visible}table{font-size:8.5px}td,th{padding:3px 4px}section.s{border:0;padding:6px 0;break-inside:auto}tr,.cre,.panel{break-inside:avoid}thead th{position:static}.tree td.nm{position:static;min-width:120px}.wrap{padding:0;max-width:none}td:first-child{min-width:80px}}'''
JS2 = '''document.querySelectorAll('.tree button').forEach(b=>b.onclick=()=>{const r=b.closest('tr'),t=r.parentNode,o=b.getAttribute('aria-expanded')!=='true';b.setAttribute('aria-expanded',o);const f=(id,s)=>t.querySelectorAll('[data-par="'+id+'"]').forEach(x=>{x.hidden=!s;if(!s){const q=x.querySelector('button');if(q)q.setAttribute('aria-expanded',false);f(x.dataset.id,false)}});f(r.dataset.id,o)});
const N=s=>{s=s.replace(/puan|TL|[€$£%\\s]/g,'').replace(/\\./g,'').replace(',','.');const v=parseFloat(s);return isNaN(v)?null:v};document.querySelectorAll('.srt th').forEach(h=>h.onclick=()=>{const t=h.closest('table'),b=t.tBodies[0],i=h.cellIndex,d=h.dataset.d==='1'?-1:1;h.dataset.d=d;const R=[...b.rows].filter(r=>!r.classList.contains('sum')),S=[...b.rows].filter(r=>r.classList.contains('sum'));R.sort((x,y)=>{const p=x.cells[i].textContent,q=y.cells[i].textContent,m=N(p),n=N(q);return i&&(m!==null||n!==null)?d*((n===null?-1e18:n)-(m===null?-1e18:m)):-d*q.localeCompare(p,'tr')});b.append(...R,...S)});'''

def turkish(n):
    for a, b in (('no recognisable header row', 'sütun başlıkları tanınmadı, dosya kullanılmadı'), ('decimal separator is ambiguous; assumed', 'ondalık ayırıcı belirsiz; şu varsayıldı:'), ('Re-run with --decimal if totals look wrong by 1000x', 'Toplamlar 1.000 kat yanlışsa --decimal ile yeniden çalıştırın'), ('mixed decimal separators in file', 'dosyada iki farklı ondalık ayırıcı var'), ('day/month order is ambiguous; assumed day first', 'gün/ay sırası belirsiz; önce gün varsayıldı'), ('override for', 'zorlanan sütun'), ('column not found', 'bulunamadı')): n = n.replace(a, b)
    return n
def jobs(allc):
    """Draft to-do list: one line per place, most urgent first."""
    out = {}
    for s, c in allc:
        if c['sev'] not in ('Yüksek', 'Fırsat'): continue
        k = (s.plat, c['where']); w = '%s: %s' % (c['what'], c['proof'])
        if k in out: out[k]['neden'] += ' ' + w
        else: out[k] = dict(ne_zaman='Bu hafta', ne=c['act'], nerede='%s · %s' % (NAMES[s.plat], c['where']) if c['where'] != NAMES[s.plat] else c['where'], neden=w, _o=c['sev'] != 'Yüksek')
    return [{k: v for k, v in x.items() if k != '_o'} for x in sorted(out.values(), key=lambda x: x['_o'])]

def write(P, per, a):
    os.makedirs(a.out, exist_ok=True); wk = (per[1] - per[0]).days == 6 and a.dated; a.now_short, a.then_short = ('Bu hafta', 'Önceki hafta') if wk and a.kiyas == 'onceki' else ('Bu dönem', 'Geçen yıl' if a.kiyas == 'yil' else 'Önceki dönem')
    SS = [(s, sections(s, a)) for s in P]; Rec.cur = set(); live = [s for s in P if s.live]
    # ---- platform summary
    ov = Sec('platform', 'Platform özeti'); R = [[NAMES[s.plat], fmt(s.T[1]['cost'], 'tl', s.cur), change(s.T[1]['cost'], s.T[0]['cost']), fmt(s.T[1]['impressions'], 'n'), fmt(s.T[1]['clicks'], 'n'), fmt(s.T[1]['conversions'], 'd1'), change(s.T[1]['conversions'], s.T[0]['conversions']), fmt(s.T[1]['cpa'], 'tl', s.cur), change(s.T[1]['cpa'], s.T[0]['cpa']), a.tanim.get(s.plat, X.DEFINE[s.plat])] for s in P]
    if len(live) > 1 and len({s.cur for s in live}) == 1: c1, c0 = (sum(s.T[p]['cost'] for s in live) for p in (1, 0)); R.append(['Platform toplamı', fmt(c1, 'tl', live[0].cur), change(c1, c0), fmt(sum(s.T[1]['impressions'] for s in live), 'n'), fmt(sum(s.T[1]['clicks'] for s in live), 'n'), '-', '-', '-', '-', 'Platformların tanımı farklı, toplanmaz'])
    ov.table(['Platform', 'Harcama', 'Değişim', 'Gösterim', 'Tıklama', 'Dönüşüm', 'Değişim', 'Dönüşüm başı maliyet', 'Değişim (maliyet)', 'Dönüşüm tanımı'], R); ov.close()
    # ---- your reading: first run writes a draft, later runs use what you wrote
    yp = os.path.join(a.out, 'yorum.json'); allc = [(s, c) for s in P for c in s.checks]; draft = dict(_nasil='Metinleri bu hesaba göre yeniden yazın, sonra gozden_gecirildi alanını true yapıp betiği yeniden çalıştırın. Sayılar veriyle karşılaştırılır.', donem=a.now, gozden_gecirildi=False, baslik='', ozet=[], kararlar=jobs(allc)[:7], kaynaklar=[], **{s.plat: {z.key: z.auto for z in Z if z.key != 'kontrol'} for s, Z in SS})
    Y = None
    if os.path.exists(yp):
        Y = json.load(open(yp, encoding='utf-8'))
        if Y.get('donem') != a.now: sys.exit('yorum.json başka bir döneme ait (%s). Silin ya da --out ile yeni klasör verin.' % Y.get('donem'))
    ok = bool(Y and Y.get('gozden_gecirildi'))
    if Y and not ok: print('NOT: yorum.json gözden geçirilmedi (gozden_gecirildi: false); otomatik okuma kullanılıyor.')
    if ok:
        Rec.cur = set(); [D.keep(v) for t in Y.get('kaynaklar', []) for tok in re.findall(r'\d[\d.,]*\d|\d', str(t)) for v in X.A.values(tok)]; ex = set(Rec.cur); err = []; ev = set(ov.nums) | ex
        for s, Z in SS:
            for z in Z:
                ev |= z.nums; w = (Y.get(s.plat) or {}).get(z.key)
                if w is not None and z.key != 'kontrol':
                    bad = D.stray(' '.join(w), sorted(z.nums | ov.nums | ex)); bad and err.append('%s / %s: bu bölümün verisinde olmayan sayılar: %s' % (NAMES[s.plat], z.title, ', '.join(bad[:6]))); z.auto = [D.sfx(x) for x in w]
        G = sorted(ev); al = [('baslik', Y.get('baslik', ''))] + [('ozet', x) for x in Y.get('ozet', [])] + [('kararlar', ' '.join(str(k.get(q, '')) for q in ('ne', 'nerede', 'neden'))) for k in Y.get('kararlar', [])]
        for n, t in al:
            bad = D.stray(t, G); bad and err.append('%s: raporda olmayan sayılar: %s' % (n, ', '.join(bad[:6])))
        if not Y.get('baslik') or len(Y.get('ozet', [])) < 2 or not Y.get('kararlar'): err.append('baslik, en az 2 maddelik ozet ve kararlar doldurulmalı')
        if err: print('Rapor yazılmadı. yorum.json içinde düzeltin:\n  ' + '\n  '.join(err)); sys.exit(2)
    elif not Y: json.dump(draft, open(yp, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    Q = Y if ok else draft; title = '%s %s' % (a.urun or 'Reklam', 'haftalık performans' if wk else 'performans raporu'); skip = ['%s: %s' % (NAMES.get(k, k), v) for k, v in a.atla.items()]
    notes = [turkish(n) for s in P for n in s.B.notes] + (['Dönemlerin gün sayısı farklı (%d ve %d gün); toplamları buna göre okuyun.' % ((per[1] - per[0]).days + 1, (per[3] - per[2]).days + 1)] if per[1] - per[0] != per[3] - per[2] else []) + (['Son günlerin dönüşümleri sonradan artabilir; platformlar geç gelen dönüşümleri tıklamanın olduğu güne yazar.'] if a.dated else []) + ['Kanıt sütunu maliyet değişiminin şansla açıklanıp açıklanamayacağını gösterir: güçlü, orta, zayıf.', 'Doğrulama: her platformun kendi arayüzünde aynı tarih aralığının toplam harcama, tıklama ve dönüşümünü bu tabloyla karşılaştırın.']; notes = list(dict.fromkeys(notes))
    # ---- markdown
    m = ['# ' + title, '', 'Dönem: %s (kıyas: %s)' % (a.now, a.then), '']
    if ok: m += ['## %s' % Q['baslik'], ''] + ['- ' + D.sfx(x) for x in Q['ozet']] + ['']
    if Q.get('kararlar'): m += ['## Kararlar' if ok else '## Öne çıkan işler', '', md_table(['Ne zaman', 'Ne yapmalı', 'Nerede', 'Neden'], [[k.get('ne_zaman', ''), k.get('ne', ''), k.get('nerede', ''), D.sfx(k.get('neden', ''))] for k in Q['kararlar']], 20), '']
    m += ['## Platform özeti', '', md_table(*ov.tables[0][1:3], 20), ''] + ['- Atlandı, %s' % x for x in skip] + ['']
    for s, Z in SS:
        m += ['# ' + NAMES[s.plat], '']
        for z in Z:
            m += ['## ' + z.title, '']
            for t, h, R_, honly in z.tables:
                if honly: continue
                if t and t != z.title: m += ['**%s**' % t, '']
                drop = [i for i, x in enumerate(h) if x in ('Sayfa üstü',)]; m += [md_table(h, R_, a.ust), '']
            m += ['- ' + x for x in z.auto] + ['']
    m += ['## Notlar', ''] + ['- ' + x for x in notes]; open(os.path.join(a.out, 'rapor.md'), 'w', encoding='utf-8').write('\n'.join(m) + '\n')
    # ---- html
    rd = lambda L: '<ul class="read">%s</ul>' % ''.join('<li>%s</li>' % D.rich(x) for x in L) if L else ''; H = ['<h1>%s</h1><div class="meta" style="margin-top:8px"><span>%s</span><span>Kıyas: %s</span>%s</div>' % (E(title), E(a.now), E(a.then), '' if ok else '<span>Otomatik okuma, yorum eklenmedi</span>')]
    H.append('<section class="s" id="ozet"><h3>%s</h3>%s%s</section>' % (D.rich(Q.get('baslik') or 'Platform özeti'), rd([D.sfx(x) for x in Q.get('ozet', [])]), ht_table(*ov.tables[0][1:3]) + ''.join('<p class="note">Atlandı, %s</p>' % E(x) for x in skip)))
    if Q.get('kararlar'): H.append('<section class="s" id="kararlar"><h3>%s</h3><div class="dec">%s</div></section>' % ('Kararlar' if ok else 'Öne çıkan işler', ''.join('<div class="rec"><span class="pill">%s</span><b>%s</b><p>%s</p><p class="note">%s</p></div>' % (E(k.get('ne_zaman', '')), D.rich(k.get('ne', '')), D.rich(D.sfx(k.get('neden', ''))), E(k.get('nerede', ''))) for k in Q['kararlar'])))
    nav = '<a href="#ozet">Özet</a>'
    for s, Z in SS:
        nav += '<b>%s</b>' % NAMES[s.plat] + ''.join('<a href="#%s-%s">%s</a>' % (s.plat, z.key, E(z.title.split(' (')[0])) for z in Z); H.append('<h2 class="pl" id="%s">%s</h2>' % (s.plat, NAMES[s.plat]))
        for z in Z:
            Rec.cur = set(); H.append('<section class="s" id="%s-%s"><h3>%s</h3>%s%s%s</section>' % (s.plat, z.key, E(z.title), rd(z.auto), (tree(s) + '<h4>Kampanya tablosu</h4>' if z.key == 'kampanya' and (s.groups or s.ads or s.assets) else '') + z.html if z.key != 'kirilim' else '', ''.join(('<h4>%s</h4>' % E(t) if t and t != z.title else '') + ht_table(h, R_) for t, h, R_, _ in z.tables) + (z.html if z.key == 'kirilim' else '')))
    H.append('<section class="s"><h3>Notlar</h3><ul class="f">%s</ul></section>' % ''.join('<li>%s</li>' % E(x) for x in notes))
    open(os.path.join(a.out, 'rapor.html'), 'w', encoding='utf-8').write('<!doctype html>\n<html lang="tr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>%s %s</title><link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Bricolage+Grotesque:opsz,wght@12..96,700&family=IBM+Plex+Mono:wght@400;500&family=IBM+Plex+Sans:wght@400;500;600&display=swap"><style>%s%s</style></head><body><nav class="top">%s</nav><div class="wrap">%s</div><div class="tip" id="tip"></div><script>%s%s</script></body></html>' % (E(title), E(a.now), D.CSS, CSS2, nav, '\n'.join(H), D.JS.split("const s=[")[0] + '}', JS2))
    xlsx(os.path.join(a.out, 'rapor.xlsx'), sheets(P, a) or [('Boş', ['Veri yok'], [])])
    print('%s | %s (kıyas: %s)' % (title, a.now, a.then))
    for s in P:
        print('  %-10s harcama %s, dönüşüm %s | kampanya %d, %s %d, kreatif %d, öğe %d | kontrol: %d' % (NAMES[s.plat], fmt(s.T[1]['cost'], 'tl', s.cur), fmt(s.T[1]['conversions'], 'd1'), len(s.camps), s.unit[1], len(s.groups), len(s.ads), len(s.assets), len(s.checks)))
        for t in s.B.tabs: print('     %-40s %6d satır  %s' % (os.path.basename(t.path)[:40], len(t.rows), ', '.join('%s=%s' % kv for kv in t.mapping.items())[:150]))
    for n in notes[:-2]: print('  NOT:', n)
    print('Yazıldı: %s/rapor.md, rapor.html, rapor.xlsx%s' % (a.out, '' if ok else ', yorum.json (gözden geçirilmeyi bekliyor)'))
