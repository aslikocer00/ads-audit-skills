#!/usr/bin/env python3
"""Proves the analysis works here: builds a fake account with known problems and a healthy one, then checks
that the audit finds the problems and stays quiet on the healthy account.   python3 selftest.py [runs]"""
import csv, json, math, os, random, subprocess, sys, tempfile
from datetime import date, timedelta
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from adlib import fold

def pois(m):
    if m <= 0: return 0
    if m > 60: return max(0, round(random.gauss(m, m ** .5)))
    L, k, p = math.exp(-m), 0, 1.0
    while True:
        p *= random.random()
        if p <= L: return k
        k += 1

def w(p, cols, rows, tr=False):
    f = lambda v: ('{:,.2f}'.format(v).replace(',', '_').replace('.', ',').replace('_', '.') if tr else '%.2f' % v) if isinstance(v, float) else v
    with open(p, 'w', newline='', encoding='utf-16' if tr else 'utf-8') as h:
        c = csv.writer(h, delimiter='\t' if tr else ',')
        if tr: c.writerow(['Kampanya raporu']); c.writerow(['1 Eylül 2026 - 9 Kasım 2026'])
        c.writerow(cols); [c.writerow([f(v) for v in r]) for r in rows]
        if tr: c.writerow(['Toplam: Kampanyalar'] + ['--'] * (len(cols) - 1))

def build(d, broken, tr=False):
    T = 200.0; D = [date(2026, 9, 1) + timedelta(days=i) for i in range(70)]
    # name, daily cost, true CPA, share lost to budget
    C = [('Marka', 300, 60 if broken else 120, .02), ('Search Generic', 2500, 190 if not broken else 185, .03), ('Search Winner', 1200, 170 if not broken else 95, .02 if not broken else .38), ('PMax All', 2200, 185 if not broken else 420, .01), ('Shopping', 1500, 180, .04)]
    rows = []; acts = []
    for day in D:
        tot = 0
        for n, c, cpa, lb in C:
            cost = c * random.lognormvariate(0, .25) * (1.15 if day.weekday() < 5 else .8); conv = pois(cost / cpa * random.lognormvariate(0, .12)); clk = pois(cost / 9)
            if broken and date(2026, 10, 20) <= day <= date(2026, 10, 23): conv = 0
            tot += conv; ds = day.strftime('%d.%m.%Y') if tr else day.isoformat()
            rows.append([ds, n, clk * 14, clk, float(cost), float(conv), float(conv * random.gauss(800, 60)), .55, lb])
        acts += [[day.isoformat(), 'Purchase', tot], [day.isoformat(), 'GA4 purchase' if broken else 'Newsletter', round(tot * random.uniform(.93, 1.0)) if broken else pois(1.5)]]
    H = ['Gün', 'Kampanya', 'Gösterimler', 'Tıklamalar', 'Maliyet', 'Dönüşümler', 'Dönüşüm değeri', 'Arama ağı gösterim payı', 'Arama ağı kayıp gösterim payı (bütçe)'] if tr else ['Day', 'Campaign', 'Impr.', 'Clicks', 'Cost', 'Conversions', 'Conv. value', 'Search impr. share', 'Search lost IS (budget)']
    w(os.path.join(d, 'campaigns.csv'), H, rows, tr); w(os.path.join(d, 'actions.csv'), ['Date', 'Conversion action name', 'Conversions'], acts)
    w(os.path.join(d, 'settings.csv'), ['Campaign', 'Bid strategy type', 'Target CPA', 'Budget'], [[n, 'Target CPA', 200.0, float(c)] for n, c, _, _ in C])
    heads = ['deri ceket', 'kadın çanta', 'erkek bot', 'yün kazak', 'spor ayakkabı', 'keten gömlek']; mod = ['siyah', 'kahverengi', 'büyük beden', 'fiyat', 'modelleri', 'indirimli', 'online', 'istanbul', 'kaliteli', 'yeni sezon']
    bad = ['ücretsiz', 'ikinci el', 'nasıl yapılır', 'iş ilanı']; terms = []
    for h in heads:
        for i, m in enumerate(mod):
            for m2 in mod[i + 1:] + ['']:
                c = random.lognormvariate(4.2, 1.1); terms.append([(h + ' ' + m + ' ' + m2).strip(), 'Search Generic', pois(c / 8), float(c), pois(c / 175)])
        for b in bad:
            for m2 in ['', 'siyah', 'model', 'nerede', 'istanbul']:
                c = random.lognormvariate(4.9, .5); terms.append([('%s %s %s' % (h, b, m2)).strip(), 'Search Generic', pois(c / 8), float(c), 0 if broken else pois(c / 175)])
    for t in ('acme', 'acme çanta', 'acme mağaza'): terms.append([t, 'Marka', 500, 2500.0, pois(2500 / 55 if broken else 2500 / 170)])
    w(os.path.join(d, 'terms.csv'), ['Search term', 'Campaign', 'Clicks', 'Cost', 'Conversions'], terms)
    kw = [[h, 'Search Generic', 'Exact match', 3 if broken and i < 3 else 7, 'Below average' if broken and i < 3 else 'Average', 300, 2600.0, pois(2600 / 170)] for i, h in enumerate(heads)]
    if tr:
        for k in kw: k[2], k[4] = 'Tam eşleme', 'Ortalamanın altında' if 'Below' in k[4] else 'Ortalama'
    w(os.path.join(d, 'keywords.csv'), ['Anahtar kelime', 'Kampanya', 'Eşleme türü', 'Kalite Puanı', 'Açılış sayfası deneyimi', 'Tıklamalar', 'Maliyet', 'Dönüşümler'] if tr else ['Keyword', 'Campaign', 'Match type', 'Quality Score', 'Landing page exp.', 'Clicks', 'Cost', 'Conversions'], kw)
    w(os.path.join(d, 'negatives.csv'), ['Kampanya', 'Anahtar kelime', 'Eşleme türü'] if tr else ['Campaign', 'Keyword', 'Match type'], [['Search Generic', 'bot' if broken else 'kiralık', 'Sıralı eşleme' if tr else 'Phrase match'], ['Search Generic', 'deri', 'Tam eşleme' if tr else 'Exact match']])
    pr = [['sku%d' % i, 'Shopping', 4000, 90, 1500.0 if i < 4 else 700.0, pois((1500 if i < 4 else 700) / 175.0 if not broken or i > 3 else .15), 0] for i in range(40)]
    for r in pr: r[6] = float(r[5] * 800)
    w(os.path.join(d, 'products.csv'), ['Item ID', 'Campaign', 'Impr.', 'Clicks', 'Cost', 'Conversions', 'Conv. value'], pr)
    w(os.path.join(d, 'orders.csv'), ['Date', 'Orders', 'Net sales'], [[x.isoformat(), pois(18 if broken else 95), 40000.0] for x in D])
    return T

def run(broken, seed, tr=False):
    random.seed(seed)
    with tempfile.TemporaryDirectory() as d:
        T = build(d, broken, tr); o = os.path.join(d, 'out')
        p = subprocess.run([sys.executable, os.path.join(HERE, 'audit.py')] + [os.path.join(d, f) for f in ('campaigns.csv', 'actions.csv', 'settings.csv', 'terms.csv', 'keywords.csv', 'negatives.csv', 'products.csv')] +
                           ['--backend', os.path.join(d, 'orders.csv'), '--target-cpa', str(T), '--brand', 'acme', '--lag-days', '5', '--days', '30', '--out', o], capture_output=True, text=True)
        if p.returncode: print(p.stderr); sys.exit(1)
        if seed == 0: import deck; run.slides = deck.check(d, 'google', T)
        r = json.load(open(os.path.join(o, 'findings.json'), encoding='utf-8')); r['negs'] = open(os.path.join(o, 'negatives.csv'), encoding='utf-8-sig').read() if os.path.exists(os.path.join(o, 'negatives.csv')) else ''
        return r

if __name__ == '__main__':
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 5; bad = 0
    want = {'TRK-ZERO': 'silent tracking', 'TRK-DUP': 'duplicate conversion', 'REC-1': 'platform over-claims', 'CMP-LOSE': 'losing campaign', 'CMP-STARVED': 'starved winner', 'BID-DRIFT': 'loose target',
            'SQ-WASTE': 'wasteful searches', 'BRAND-MASK': 'brand flattering results', 'NEG-CONFLICT': 'negative blocks keyword', 'QS-LOW': 'low quality score', 'SKU-LOSE': 'losing products'}
    hit = {k: 0 for k in want}; themes = {'ucretsiz': 0, 'ikinci': 0, 'nasil': 0, 'ilani': 0}; fp = {}
    for s in range(n):
        r = run(True, s, tr=s % 2 == 1); ids = {f['id'] for f in r['findings']}
        for k in want: hit[k] += k in ids
        cf = [c['blocks_keyword'] for c in r['analysis'].get('negative_conflicts', [])]; bad += cf != ['erkek bot']      # exact negative "deri" must not block "deri ceket"
        for t in themes: themes[t] += t in fold(r['negs'])
        for f in run(False, 1000 + s)['findings']:
            if f['severity'] in ('P0', 'P1'): fp[f['id']] = fp.get(f['id'], 0) + 1
    print('Planted problems found (of %d accounts):' % n)
    for k, v in hit.items(): print('  %-13s %-26s %d/%d' % (k, want[k], v, n)); bad += v < .8 * n
    print('Wasteful themes recovered:', ', '.join('%s %d/%d' % (k, v, n) for k, v in themes.items()))
    print('Urgent false alarms on healthy accounts:', fp or 'none'); bad += sum(fp.values()) > .4 * n
    print('Presentation: %s' % ('%d slides built, invented number refused' % run.slides if run.slides else 'FAILED')); bad += not run.slides
    print('RESULT:', 'PASS' if not bad else 'CHECK NEEDED'); sys.exit(1 if bad else 0)
