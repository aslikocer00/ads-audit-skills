#!/usr/bin/env python3
"""Proves the analysis works here: builds a fake account with known problems and a healthy one, then checks
that the audit finds the problems and stays quiet on the healthy account.   python3 selftest.py [runs]"""
import csv, json, math, os, random, subprocess, sys, tempfile
from datetime import date, timedelta
HERE = os.path.dirname(os.path.abspath(__file__)); TIKTOK = 'tiktok' in HERE.lower() or '--tiktok' in sys.argv

def pois(m):
    if m <= 0: return 0
    if m > 60: return max(0, round(random.gauss(m, m ** .5)))
    L, k, p = math.exp(-m), 0, 1.0
    while True:
        p *= random.random()
        if p <= L: return k
        k += 1
def w(p, cols, rows):
    with open(p, 'w', newline='', encoding='utf-8-sig') as h: c = csv.writer(h); c.writerow(cols); c.writerows(rows)

EN = ['Day', 'Campaign name', 'Ad set name', 'Ad name', 'Impressions', 'Link clicks', 'Landing page views', 'Adds to cart', 'Checkouts initiated', 'Purchases', 'Purchases conversion value', 'Amount spent (TRY)', '3-second video plays', 'ThruPlays', '1-day view']
TR = ['Gün', 'Kampanya Adı', 'Reklam Seti Adı', 'Reklam Adı', 'Gösterimler', 'Bağlantı Tıklamaları', 'Açılış Sayfası Görüntülemeleri', 'Sepete Eklemeler', 'Ödeme Başlatma İşlemleri', 'Alışverişler', 'Alışveriş Dönüşüm Değeri', 'Harcanan Tutar (TRY)', '3 Saniyelik Video Oynatma', 'ThruPlay', '1 Day View']
TT = ['By Day', 'Campaign name', 'Ad group name', 'Ad name', 'Impressions', 'Clicks (destination)', 'Landing page views', 'Add to cart', 'Initiate checkout', 'Conversions', 'Total purchase value', 'Cost', '2-second video views', 'Video views at 100%', 'VTA conversions']

def build(d, broken, tr):
    T, D = 200.0, [date(2026, 9, 1) + timedelta(days=i) for i in range(70)]; rows = []; ads = []
    names = ['UGC_Ayse_discount', 'UGC_Mehmet_quality', 'Static_price', 'Studio_brandfilm', 'UGC_Elif_unboxing', 'Static_review', 'Demo_howto', 'Demo_compare', 'Founder_story', 'Static_bundle', 'UGC_Can_gift', 'Studio_season']
    nset = 9 if broken else 2
    for i, n in enumerate(names):
        if broken: b = 5200 if i == 0 else 420; cpa = 520 if n.startswith('Studio') else 180
        else: b = 900; cpa = 180
        n2 = n if not broken or i < 1 else 'UGC_Ayse_discount_v%d' % i if i in (4, 6, 7, 8, 10, 1, 9) else n
        ads.append(dict(name=n2, camp='Prospecting' if i < 8 else 'Retargeting', aset='Set %d' % (i % nset), b=b, cpa=cpa, start=0 if broken or i % 3 else random.randint(8, 55), hook=(.12 if broken and i in (0, 5) else .3), tired=broken and i == 0))
    for k, day in enumerate(D):
        season = random.lognormvariate(0, .07); shop = random.lognormvariate(0, .06)
        for a in ads:
            if k < a['start']: continue
            cost = a['b'] * random.lognormvariate(0, .2); imp = cost / 90 * 1000; ctr = .012 * season * (math.exp(-.035 * max(0, k - 25)) if a['tired'] else 1); clk = pois(imp * ctr * random.lognormvariate(0, .05)); cvr = 90 / .012 / 1000 / a['cpa']
            late = broken and k >= 37; lpv = pois(clk * (.58 if broken else .86)); atc = pois(clk * .12); ic = pois(atc * .55); buy = pois(clk * cvr * shop * (.68 if late else 1)); ic = max(ic, 0)
            rows.append([day.strftime('%d.%m.%Y') if tr else day.isoformat(), a['camp'], a['aset'], a['name'], round(imp), clk, lpv, atc, ic, buy, '%.2f' % (buy * random.gauss(800, 80)), '%.2f' % cost, pois(imp * a['hook']), pois(imp * a['hook'] * .3), round(buy * (.45 if broken else .12))])
    H = TT if TIKTOK else TR if tr else EN; w(os.path.join(d, 'ads.csv'), H, rows)
    day_buy = {}
    for r in rows: day_buy[r[0]] = day_buy.get(r[0], 0) + r[9]
    w(os.path.join(d, 'orders.csv'), ['Date', 'Orders', 'Net sales'], [[k, round(v * (.7 if broken else 1.9)), v * 700] for k, v in day_buy.items()])
    w(os.path.join(d, 'segments.csv'), ['Audience segments', 'Amount spent', 'Purchases'], [['New audience', 60000 if broken else 95000, 250], ['Existing customers', 40000 if broken else 5000, 400 if broken else 30]])
    if TIKTOK:
        g, s = [], []
        for x in D:
            org = 60000 * random.lognormvariate(0, .06) * (1.2 if x.weekday() > 4 else 1); c = 5000 * random.lognormvariate(0, .35); add = c * (1.5 if broken else 11); g.append([x.isoformat(), '%.2f' % c, '%.2f' % (add + org * (.8 if broken else .05)), 40, 6000]); s.append([x.isoformat(), '%.2f' % (org + add)])
        w(os.path.join(d, 'gmv.csv'), ['Date', 'Cost', 'Gross revenue', 'Orders', 'Daily budget'], g); w(os.path.join(d, 'shop.csv'), ['Date', 'Total sales'], s)
    return T

def run(broken, seed, tr, keep=None):
    random.seed(seed)
    with tempfile.TemporaryDirectory() as d:
        d = keep or d; os.makedirs(d, exist_ok=True); T = build(d, broken, tr and not TIKTOK); o = os.path.join(d, 'out')
        p = subprocess.run([sys.executable, os.path.join(HERE, 'audit.py'), os.path.join(d, 'ads.csv'), os.path.join(d, 'segments.csv'), '--backend', os.path.join(d, 'orders.csv'), '--target-cpa', str(T), '--margin', '.35', '--out', o] +
                           (['--gmvmax', os.path.join(d, 'gmv.csv'), '--shop', os.path.join(d, 'shop.csv'), '--roi-target', '5'] if TIKTOK else []), capture_output=True, text=True)
        if p.returncode: print(p.stderr); sys.exit(1)
        if keep: print(p.stdout)
        if seed == 0: import deck; run.slides = deck.check(d, 'tiktok' if TIKTOK else 'meta', T)
        return json.load(open(os.path.join(o, 'findings.json'), encoding='utf-8'))

if __name__ == '__main__':
    n = int(next((a for a in sys.argv[1:] if a.isdigit()), 5)); bad = 0; fp = {}
    want = {'REC-1': 'platform over-claims', 'ATT-VIEW': 'view-through inflation', 'LP-LOSS': 'clicks lost before page', 'FUN-BREAK': 'broken funnel step', 'DIAG': 'cause of rising CPA', 'LRN-THIN': 'too many ad sets', 'AD-LOSE': 'losing ads', 'CR-CONC': 'reliance on one ad', 'CR-FATIGUE': 'worn-out ad', 'CR-WEAK': 'weak opening', 'AUD-EXIST': 'existing customers'}
    if TIKTOK: want['GMV-HALO'] = 'GMV Max taking organic credit'; del want['LRN-THIN']      # TikTok's lower bar makes this account fine
    hit = {k: 0 for k in want}
    for s in range(n):
        ids = {f['id'] for f in run(True, s, s % 2)['findings']}
        for k in want: hit[k] += k in ids
        for f in run(False, 1000 + s, s % 2)['findings']:
            if f['severity'] in ('P0', 'P1'): fp[f['id']] = fp.get(f['id'], 0) + 1
    print('Planted problems found (of %d accounts):' % n)
    for k, v in hit.items(): print('  %-11s %-30s %d/%d' % (k, want[k], v, n)); bad += v < .8 * n
    print('Urgent false alarms on healthy accounts:', fp or 'none'); bad += sum(fp.values()) > .4 * n
    print('Presentation: %s' % ('%d slides built, invented number refused' % run.slides if run.slides else 'FAILED')); bad += not run.slides
    print('RESULT:', 'PASS' if not bad else 'CHECK NEEDED'); sys.exit(1 if bad else 0)
