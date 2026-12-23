#!/usr/bin/env python3
"""Builds fake accounts with known events and checks that the report finds them, stays quiet on calm accounts and never invents a number.
  python3 selftest.py [accounts per platform, default 20]"""
import csv, json, math, os, random, re, subprocess, sys, tempfile
from datetime import date, timedelta
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.dont_write_bytecode = True
END = date(2026, 11, 22); DAYS = [END - timedelta(days=i) for i in range(34, -1, -1)]; W1 = END - timedelta(days=6)
def pois(m):
    if m > 50: return max(0, round(random.gauss(m, math.sqrt(m))))
    L, k, p = math.exp(-max(m, 0)), 0, 1.0
    while True:
        p *= random.random()
        if p <= L: return k
        k += 1
# campaign, ad set, ad, spend per day, CPM, CTR, conversion rate, hook
ADS = [('Yeni', 'Set A', 'Lider', 3000, 70, .013, .045, .28), ('Yeni', 'Set A', 'Yedek', 1200, 70, .012, .045, .27), ('Yeni', 'Set B', 'Sabit', 1200, 72, .012, .044, .26), ('Yeni', 'Set B', 'Film', 1300, 74, .012, .044, .27), ('Deneme', 'Set C', 'Statik', 1500, 72, .012, .044, .27), ('Deneme', 'Set C', 'Kitap', 1100, 72, .012, .045, .27)]
def build(d, plat, broken):
    goog = plat == 'google'; head = {'google': ['Day', 'Campaign', 'Ad group', 'Ad name', 'Impr.', 'Clicks', 'Cost', 'Conversions', 'Conv. value'], 'meta': ['Gün', 'Kampanya Adı', 'Reklam Seti Adı', 'Reklam Adı', 'Gösterimler', 'Bağlantı Tıklamaları', 'Harcanan Tutar (TRY)', 'Sonuçlar', 'Alışveriş Dönüşüm Değeri', '3 Saniyelik Video Oynatma'], 'tiktok': ['By Day', 'Campaign name', 'Ad group name', 'Ad name', 'Impressions', 'Clicks (destination)', 'Cost', 'Conversions', 'Total purchase value', '2-second video views']}[plat]; R = []; tr = lambda v: '{:,.2f}'.format(v).replace(',', '_').replace('.', ',').replace('_', '.')
    A = list(ADS) + ([('Bos', 'Set D', 'Olu', 900, 70, .012, 0, .27), ('Yeni', 'Set A', 'Taze', 1200, 70, .015, .085, .4)] if broken else [])
    for c, s, a, k, cpm, ctr, cvr, hook in A:
        for t in DAYS:
            if a == 'Taze' and t < W1: continue
            q, v = ctr, cvr
            if broken and a == 'Lider' and t >= W1: q *= .55                     # creative wears out this week
            if broken and a == 'Film': v *= .22; hook = .12                       # weak all along
            if broken and c == 'Deneme' and t >= W1: v *= .4                      # campaign's conversion rate breaks
            cost = k * random.uniform(.94, 1.06); im = round(cost / cpm * 1000); cl = pois(im * q); cv = pois(cl * v); R.append([t, c, s, a, im, cl, cost, cv, cv * 150.0] + ([] if goog else [round(im * hook)]))
    os.makedirs(d, exist_ok=True); g = {}
    with open(d + '/gunluk.csv', 'w', newline='', encoding='utf-8') as f:
        w = csv.writer(f, delimiter=';' if plat == 'meta' else ','); w.writerow(head)
        for r in R: w.writerow([r[0].strftime('%d.%m.%Y') if plat == 'meta' else r[0].isoformat()] + [tr(x) if plat == 'meta' and isinstance(x, float) else '%.2f' % x if isinstance(x, float) else x for x in r[1:]])
    if goog:
        for r in R: x = g.setdefault((r[0], r[1]), [0, 0, 0.0, 0, 0.0]); [x.__setitem__(i, x[i] + r[4 + i]) for i in range(5)]
        with open(d + '/kampanya.csv', 'w', newline='', encoding='utf-8') as f: w = csv.writer(f); w.writerow(['Day', 'Campaign', 'Campaign type', 'Impr.', 'Clicks', 'Cost', 'Conversions', 'Conv. value']); [w.writerow([k[0].isoformat(), k[1], 'Search'] + v) for k, v in g.items()]
    for p in (0, 1):                                                              # the same two weeks again without a day column, as someone would export them by hand
        z = {}; os.makedirs(d + '_el/' + ('bu_hafta' if p else 'onceki_hafta'), exist_ok=True)
        for r in R:
            if (r[0] >= W1) if p else (W1 - timedelta(days=7) <= r[0] < W1): x = z.setdefault(tuple(r[1:4]), [0] * (5 if goog else 6)); [x.__setitem__(i, x[i] + r[4 + i]) for i in range(len(x))]
        with open(d + '_el/%s/reklamlar.csv' % ('bu_hafta' if p else 'onceki_hafta'), 'w', newline='', encoding='utf-8') as f: w = csv.writer(f); w.writerow(['Campaign', 'Ad group' if goog else 'Ad set name', 'Ad name', 'Impr.', 'Clicks' if goog else 'Link clicks', 'Cost', 'Conversions', 'Conv. value', '3-second video plays'][:len(x) + 3]); [w.writerow(list(k) + v) for k, v in z.items()]
    return R
def run(d, plat, out, *k): return subprocess.run([sys.executable, HERE + '/perf.py', '--' + plat, d, '--out', out] + list(k), capture_output=True, text=True, encoding='utf-8')
def load(d, plat, per):
    import perf, deck
    a = type('A', (), dict(map=[], decimal=None, hedef={}, currency='', tanim={}, atla={}))(); t = perf.read([d], plat, a); s = perf.Platform(plat, t, per, a); s.run_checks(); return s
def main():
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 20; per = (W1, END, W1 - timedelta(days=7), W1 - timedelta(days=1)); bad = 0; import re as _r
    for plat in ('google', 'meta', 'tiktok'):
        hit = dict.fromkeys(('toplam birebir', 'yorulan kreatif', 'zayıf kreatif', 'yeni güçlü kreatif', 'maliyeti artan kampanya', 'dönüşümsüz kampanya'), 0); false = 0; fk = 0
        for seed in range(n):
            for broken in (True, False):
                with tempfile.TemporaryDirectory() as d:
                    random.seed(seed * 7 + broken); R = build(d + '/v', plat, broken); s = load(d + '/v', plat, per); T = {g['ad']: g for g in s.ads}; W = [(c['sev'], c['where'], c['what']) for c in s.checks]
                    if broken:
                        hit['toplam birebir'] += abs(s.T[1]['cost'] - sum(r[6] for r in R if r[0] >= W1)) < .5 and s.T[1]['conversions'] == sum(r[7] for r in R if r[0] >= W1); hit['yorulan kreatif'] += 'yorul' in T['Lider']['tag'].lower(); hit['zayıf kreatif'] += 'Zayıf' in T['Film']['tag']; hit['yeni güçlü kreatif'] += T['Taze']['tag'] == 'Güçlü' and T['Taze']['isnew']
                        hit['maliyeti artan kampanya'] += any(w[1] == 'Deneme' and 'maliyet arttı' in w[2] for w in W); hit['dönüşümsüz kampanya'] += any(w[1] == 'Bos' and 'dönüşüm yok' in w[2] for w in W)
                    else: false += sum(w[0] == 'Yüksek' for w in W); fk += sum(bool(g.get('tired')) for g in s.ads)
                    if seed == 0 and broken:
                        p = run(d + '/v', plat, d + '/o'); q = run(d + '/v_el', plat, d + '/e'); ok = p.returncode == q.returncode == 0; x, y = (open(d + z, encoding='utf-8').read() if ok else '' for z in ('/o/rapor.md', '/e/rapor.md')); pick = lambda t: [_r.sub(r',\d\d TL', ' TL', z) for z in _r.findall(r'^\| Kampanya toplamı.*$', t, _r.M)]; same = ok and pick(x) == pick(y) and bool(pick(x))
                        Y = json.load(open(d + '/o/yorum.json', encoding='utf-8')) if ok else {}; Y.update(gozden_gecirildi=True, baslik='Harcama 987.654.321 TL oldu', ozet=['a', 'b'], kararlar=[dict(ne='x')]); json.dump(Y, open(d + '/o/yorum.json', 'w', encoding='utf-8'), ensure_ascii=False); no = run(d + '/v', plat, d + '/o').returncode == 2
                        Y['baslik'] = 'Reklam yoruldu'; json.dump(Y, open(d + '/o/yorum.json', 'w', encoding='utf-8'), ensure_ascii=False); yes = run(d + '/v', plat, d + '/o'); yes = yes.returncode == 0 and 'Reklam yoruldu' in open(d + '/o/rapor.html', encoding='utf-8').read()
                        import zipfile; from xml.etree import ElementTree as ET
                        with zipfile.ZipFile(d + '/o/rapor.xlsx') as zf: [ET.fromstring(zf.read(z)) for z in zf.namelist() if z.endswith('.xml')]
                        ck = {'rapor yazıldı': ok, 'elle indirilen iki dosya aynı sonucu verdi': same, 'uydurma sayı reddedildi': no, 'yorum rapora girdi': yes}; not ok and print(p.stderr[-800:], q.stderr[-800:])
        with tempfile.TemporaryDirectory() as d: random.seed(5); build(d + '/v', plat, True); import deck; ck['sunum üretildi'] = deck.check(d + '/v', plat) >= 3
        print('%s\n  %s\n  sakin hesaplarda acil yanlış alarm: %d, yanlış yorulma: %d (%d hesap)\n  %s' % (plat, ', '.join('%s %d/%d' % (k, v, n) for k, v in hit.items()), false, fk, n, ', '.join('%s: %s' % (k, 'evet' if v else 'HAYIR') for k, v in ck.items())))
        bad += any(v < .9 * n for v in hit.values()) + (false > max(1, .1 * n)) + (fk > max(1, .15 * n)) + (not all(ck.values()))
    print('RESULT:', 'PASS' if not bad else 'CHECK NEEDED'); sys.exit(bool(bad))
if __name__ == '__main__': main()
