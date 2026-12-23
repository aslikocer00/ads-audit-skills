#!/usr/bin/env python3
"""Turns findings.json (computed) + review.json (your judgement) into the client report. Refuses to write it while
the review has gaps: unaddressed urgent findings, verdicts without evidence, or numbers that come from nowhere.

  python3 report.py --out audit_out --lang tr            # reads audit_out/findings.json and audit_out/review.json
  python3 report.py --out audit_out --template           # writes a review.json to fill in
"""
import argparse, csv, html, json, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from adlib import write_csv
L = {'en': dict(title='Ad account audit', verdict='Verdict', spend='Spend / 30 days', conv='Conversions / 30 days', cpa='Cost per conversion', bar='Allowed', roas='ROAS', waste='Recoverable waste / 30 days', health='Health', cover='Evidence coverage', none='not scored', actions='What to do', now='Now', week='This week', month='This month',
                why='Why', do='Do', exp='Expected', first='Check first', proof='Proof it worked', undo='Undo', leave='Leave alone', unseen='Could not be checked', more='%d smaller checks also not seen; they are marked in the table below.', need='What would settle it', hyp='Hypotheses, not facts', test='Test', checks='All checks', method='How this was measured', dismissed='Findings set aside',
                gate='Measurement problems come first. Until they are fixed, every CPA and ROAS below is provisional.', low='Less than 60% of the applicable checks could be judged, so no health score is given.', prov='Provisional: 60-80% of checks could be judged.', assumed='No target or margin was given. The bar is the account average, which finds weak spots but says nothing about profit.',
                res={'pass': 'OK', 'fail': 'Problem', 'warn': 'Watch', 'unknown': 'Not seen', 'na': 'N/A'}, source='Data', sure='sure'),
     'tr': dict(title='Reklam hesabı denetimi', verdict='Sonuç', spend='Harcama / 30 gün', conv='Dönüşüm / 30 gün', cpa='Dönüşüm başı maliyet', bar='İzin verilen', roas='ROAS', waste='Geri kazanılabilir israf / 30 gün', health='Sağlık', cover='Kanıt kapsamı', none='puanlanmadı', actions='Yapılacaklar', now='Hemen', week='Bu hafta', month='Bu ay',
                why='Neden', do='Yapılacak', exp='Beklenen etki', first='Önce kontrol et', proof='İşe yaradığının kanıtı', undo='Geri alma', leave='Dokunmayın', unseen='Kontrol edilemeyenler', more='Ayrıca %d küçük kontrol görülemedi; aşağıdaki tabloda işaretli.', need='Netleştirmek için gereken', hyp='Varsayımlar (kesin bilgi değil)', test='Test', checks='Tüm kontroller', method='Nasıl ölçüldü', dismissed='Kenara ayrılan bulgular',
                gate='Önce ölçüm sorunları. Bunlar düzelene kadar aşağıdaki tüm CPA ve ROAS değerleri geçicidir.', low='Geçerli kontrollerin %60\'ından azı değerlendirilebildi, bu yüzden sağlık puanı verilmedi.', prov='Geçici puan: kontrollerin %60-80\'i değerlendirilebildi.', assumed='Hedef ya da kâr marjı verilmedi. Kıyas hesabın kendi ortalaması; zayıf noktaları bulur, kârlılık hakkında bir şey söylemez.',
                res={'pass': 'Tamam', 'fail': 'Sorun', 'warn': 'İzle', 'unknown': 'Görülmedi', 'na': 'Geçerli değil'}, source='Veri', sure='emin')}

def load_checks(path):
    out, cat = {}, ''
    for ln in open(path, encoding='utf-8'):
        if ln.startswith('## '): cat = ln[3:].strip()
        m = re.match(r'\|\s*([A-Z]{2}\d{2})\s*\|\s*(\d)\s*(gate)?\s*\|(.*)\|\s*$', ln)
        if m:
            c = [x.strip() for x in m[4].split('|')]; en, tr = (cat.split(' / ') + [cat])[:2]
            out[m[1]] = dict(weight=int(m[2]), gate=bool(m[3]), name=c[0], name_tr=c[1], how=c[3] if len(c) > 3 else '', cat=en, cat_tr=tr)
    return out

NUM = re.compile(r'(?<![\w.,/-])(\d[\d.,]*\d|\d)(?![\w/]|-\d)')
def values(tok):
    """Both readings of a number (1,234.5 and 1.234,5), each with the precision it was written to."""
    v = {}
    for a in (tok.replace(',', ''), tok.replace('.', '').replace(',', '.')):
        try: x = float(a)
        except ValueError: continue
        dec = len(a.split('.')[1]) if '.' in a else 0; zeros = len(a) - len(a.rstrip('0')) if not dec and x else 0
        v[x] = .505 * 10 ** (-dec if dec else zeros)
    return v
def known(data, out, review):
    S = set()
    def walk(o):
        if isinstance(o, bool): return
        if isinstance(o, (int, float)): S.add(float(o)); S.add(float(o) * 100)
        elif isinstance(o, str):
            for t in re.findall(r'\d[\d.,]*\d|\d', o): S.update(values(t).keys())
        elif isinstance(o, dict): [walk(x) for x in o.values()]
        elif isinstance(o, list): [walk(x) for x in o]
    walk(data); walk(review.get('sources', []))
    for f in os.listdir(out):
        if f.endswith('.csv') and f != 'actions.csv':
            for i, r in enumerate(csv.reader(open(os.path.join(out, f), encoding='utf-8-sig'))):
                if i > 400: break
                for c in r:
                    if re.fullmatch(r'-?[\d.]+', c or ''): S.add(float(c)); S.add(float(c) * 100)
    return sorted(S)
def traceable(tok, S):
    """True if the number equals something in the data, rounded the way it was written. Small counts and years are let through."""
    import bisect
    for v, tol in values(tok).items():
        if v <= 31 and v == int(v) or 1990 <= v <= 2100 and v == int(v): return True
        i = bisect.bisect_left(S, v - tol)
        if i < len(S) and S[i] <= v + tol: return True
    return False

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); ap.add_argument('--out', default='audit_out'); ap.add_argument('--lang', choices=list(L), default='en'); ap.add_argument('--template', action='store_true'); ap.add_argument('--checks', default=os.path.join(HERE, '..', 'references', 'checks.md'))
    a = ap.parse_args(); D = json.load(open(os.path.join(a.out, 'findings.json'), encoding='utf-8')); C = load_checks(a.checks); rp = os.path.join(a.out, 'review.json'); F = {f['id']: f for f in D['findings']}; cur = D['context'].get('cur', '')
    if a.template:
        if os.path.exists(rp): sys.exit('review.json already exists; delete it first to start over.')
        t = dict(client='', verdict='Three sentences: is the account healthy, what is the biggest problem, what is the first move.', actions=[dict(finding=f['id'], when='now' if f['severity'] == 'P0' else 'week' if f['severity'] == 'P1' else 'month', title=f['title'], why=' '.join(f['evidence']), do=f['action'], expected='', check_first=f['trap'] or '', proof=f['verify'] or '', undo=f['rollback'] or '') for f in D['findings'] if f['severity'] in ('P0', 'P1', 'P2')],
                 leave_alone=[], hypotheses=[dict(claim='', test='')], dismissed=[], sources=[], checks={k: dict(result=(D['checks'].get(k) or {}).get('result', 'unknown'), evidence=(D['checks'].get(k) or {}).get('evidence', '')) for k in C})
        json.dump(t, open(rp, 'w', encoding='utf-8'), ensure_ascii=False, indent=1); print('Wrote', rp); return
    if not os.path.exists(rp): sys.exit('No review.json yet. Run with --template first, then fill it in.')
    R = json.load(open(rp, encoding='utf-8')); T = L[a.lang]; err, warn = [], []
    done = {x.get('finding') for x in R.get('actions', [])} | {x.get('finding') for x in R.get('dismissed', [])}
    for f in D['findings']:
        if f['severity'] in ('P0', 'P1') and f['id'] not in done: err.append('%s (%s) is urgent but neither an action nor dismissed with a reason' % (f['id'], f['title']))
    for x in R.get('dismissed', []):
        if not x.get('reason'): err.append('dismissed %s has no reason' % x.get('finding'))
    K = {}
    for k, c in C.items():
        m = (R.get('checks') or {}).get(k); s = D['checks'].get(k); K[k] = r = dict(c, result=(m or s or {}).get('result', 'unknown'), evidence=(m or {}).get('evidence') or (s or {}).get('evidence', ''))
        if r['result'] not in T['res']: err.append('%s: unknown result "%s"' % (k, r['result']))
        if r['result'] in ('pass', 'fail', 'warn') and len(r['evidence']) < 8: err.append('%s is marked %s without evidence' % (k, r['result']))
        if s and m and s['result'] == 'fail' and m.get('result') == 'pass' and not m.get('override_reason'): err.append('%s: the data says fail; marking it pass needs override_reason' % k)
        if a.lang != 'en' and r['result'] == 'unknown' and r['weight'] >= 4 and not r['evidence']: warn.append('%s was not seen and is important: write in "evidence" what the client should send' % k)
        if a.lang != 'en' and s and r['result'] in ('fail', 'warn') and r['evidence'] == s['evidence']: warn.append('%s evidence is still in English' % k)
    for k in (R.get('checks') or {}):
        if k not in C: err.append('unknown check id ' + k)
    S = known(D, a.out, R); txt = [('verdict', R.get('verdict', ''))] + [('action "%s"' % x.get('title', '')[:40], ' '.join(str(x.get(k) or '') for k in ('title', 'why', 'do', 'expected', 'proof'))) for x in R.get('actions', [])] + [('leave_alone', str(x)) for x in R.get('leave_alone', [])] + [('check ' + k, v['evidence']) for k, v in K.items()]
    for where, s in txt:
        s = re.sub(r'\d{4}-\d\d-\d\d|\d{1,2}\.\d{1,2}\.\d{4}', ' ', s); b = [t for t in NUM.findall(s) if not traceable(t, S)]
        if b: err.append('%s uses numbers found nowhere in the data: %s. Correct them, or add the origin to "sources"' % (where, ', '.join(b[:6])))
    if not R.get('verdict') or R['verdict'].startswith('Three sentences'): err.append('verdict is empty')
    if warn: print('Warnings:\n  ' + '\n  '.join(warn))
    if err: print('Report not written. Fix these in review.json:\n  ' + '\n  '.join(err)); sys.exit(2)

    ap_ = [c for c in K.values() if c['result'] != 'na']; j = [c for c in ap_ if c['result'] != 'unknown']; W = lambda x: sum(c['weight'] for c in x); cov = W(j) / W(ap_) if ap_ else 0; h = sum(c['weight'] * {'pass': 1, 'warn': .5, 'fail': 0}[c['result']] for c in j) / W(j) * 100 if j else 0; gate = [k for k, c in K.items() if c['gate'] and c['result'] == 'fail']; score = None if cov < .6 else round(h)
    m = lambda v: '-' if v is None else ('{:,.0f}'.format(v) if abs(v) >= 100 else '{:,.2f}'.format(v)); loc = (lambda s: s.replace(',', '_').replace('.', ',').replace('_', '.')) if a.lang == 'tr' else (lambda s: s); M = lambda v: (loc(m(v)) + ' ' + cur).strip(); acc = D['analysis'].get('account') or {}; w = D['waste_monthly']; X = D['context']; nm = lambda c: c['name_tr'] if a.lang == 'tr' and c['name_tr'] else c['name']; ct = lambda c: c['cat_tr'] if a.lang == 'tr' else c['cat']
    if a.lang == 'tr':
        for k in ('range', 'target_source', 'lag_source'):
            s = re.sub(r'(\d{4})-(\d\d)-(\d\d)', r'\3.\2.\1', str(X.get(k, '')))
            for e, t in (('silent-tracking days left out', 'ölçümsüz gün çıkarıldı'), ('mature days', 'olgun gün'), (' to ', ' - '), ('given by the account owner', 'hesap sahibinin verdiği hedef'), ("ASSUMED: the account's own average CPA. Finds the relatively weak parts, says nothing about profit", 'VARSAYIM: hesabın kendi ortalaması'),
                         ('contribution margin (profit is zero at this CPA)', 'katkı marjına göre başa baş noktası'), ('break-even from ', ''), ('measured: 95% of conversions arrive by then', 'ölçüldü: dönüşümlerin %95\'i bu sürede geliyor'), ('assumed', 'varsayım'), ('default', 'varsayılan'), ('given', 'verildi')): s = s.replace(e, t)
            X[k] = s
    bar = M(X['target_cpa']) if X.get('target_cpa') else ('ROAS %s' % X['target_roas'] if X.get('target_roas') else '-')
    stats = [(T['spend'], M(acc.get('cost_30d'))), (T['conv'], loc(m(acc.get('conversions_30d')))), (T['cpa'], M(acc.get('cpa')), '%s: %s' % (T['bar'], bar)), (T['waste'], (M(w['ceiling']) if m(w['floor']) == m(w['ceiling']) else '%s – %s' % (loc(m(w['floor'])), M(w['ceiling']))) if w['ceiling'] else '-'), (T['health'], '%d / 100' % score if score is not None else T['none']), (T['cover'], ('%%%d' if a.lang == 'tr' else '%d%%') % round(cov * 100))]
    notes = ([T['gate']] if gate else []) + ([T['low']] if cov < .6 else [T['prov']] if cov < .8 else []) + ([T['assumed']] if X.get('target_assumed') else []); E = lambda s: html.escape(str(s or '')).replace('\n', '<br>')
    md = ['# %s: %s%s' % (T['title'], D['platform'], ' / ' + R['client'] if R.get('client') else ''), '', '%s: %s' % (T['source'], X.get('range', '')), '', '**%s.** %s' % (T['verdict'], R['verdict']), ''] + ['> ' + n for n in notes] + ['', '| ' + ' | '.join(s[0] for s in stats) + ' |', '|' + '---|' * len(stats), '| ' + ' | '.join(s[1] for s in stats) + ' |', '', '## ' + T['actions']]
    H = []
    for wn in ('now', 'week', 'month'):
        A = [x for x in R.get('actions', []) if x.get('when') == wn]
        if not A: continue
        md += ['', '### ' + T[wn]]; H.append('<h3>%s</h3>' % T[wn])
        for x in A:
            f = F.get(x.get('finding')); rows = [(T[l], x.get(k)) for k, l in (('why', 'why'), ('do', 'do'), ('expected', 'exp'), ('check_first', 'first'), ('proof', 'proof'), ('undo', 'undo')) if x.get(k)]; sure = '%s%d %s' % ('%' if a.lang == 'tr' else '', f['confidence'] * 100, T['sure']) if f and a.lang == 'tr' else ('%d%% %s' % (f['confidence'] * 100, T['sure']) if f else '')
            md += ['', '**%s**%s' % (x['title'], ' (%s)' % sure if sure else '')] + ['- %s: %s' % r for r in rows]; H.append('<article><h4>%s</h4>%s<dl>%s</dl></article>' % (E(x['title']), '<span class="sure">%s</span>' % sure if sure else '', ''.join('<dt>%s</dt><dd>%s</dd>' % (E(k), E(v)) for k, v in rows)))
    def lst(t, items):
        if not items: return
        md.extend(['', '## ' + t] + ['- ' + i for i in items]); H.append('<h2>%s</h2><ul>%s</ul>' % (E(t), ''.join('<li>%s</li>' % E(i) for i in items)))
    lst(T['leave'], R.get('leave_alone')); lst(T['hyp'], ['%s. %s: %s' % (x['claim'].rstrip('.'), T['test'], x.get('test', '')) for x in R.get('hypotheses', []) if x.get('claim')]); lst(T['dismissed'], ['%s: %s' % (x['finding'], x['reason']) for x in R.get('dismissed', [])]); U = [c for c in K.values() if c['result'] == 'unknown']; big = [c for c in U if c['weight'] >= 4]; lst(T['unseen'], [nm(c) + ('. %s: %s' % (T['need'], c['evidence'] or c['how'].replace('`', '')) if c['evidence'] or a.lang == 'en' else '') for c in big] + ([T['more'] % (len(U) - len(big))] if len(U) > len(big) else []))
    md += ['', '## ' + T['checks'], '', '| ID | | |  |', '|---|---|---|---|'] + ['| %s | %s | %s | %s |' % (k, nm(c), T['res'][c['result']], c['evidence'].replace('|', '/')) for k, c in K.items()]; H.append('<h2>%s</h2>' % T['checks']); cat = None
    for k, c in K.items():
        if ct(c) != cat: H.append(('</table>' if cat else '') + '<h3>%s</h3><table>' % E(ct(c))); cat = ct(c)
        H.append('<tr class="%s"><td>%s</td><td>%s</td><td>%s</td><td>%s</td></tr>' % (c['result'], k, E(nm(c)), T['res'][c['result']], E(c['evidence'])))
    H.append('</table>'); mt = ('%s. %s: %s (%s). Dönüşüm gecikmesi için son %s gün dışarıda bırakıldı (%s). Dağılım katsayısı %.1f.' if a.lang == 'tr' else '%s. %s: %s (%s). Last %s days left out for conversion lag (%s). Dispersion factor %.1f.') % (X.get('range', ''), T['bar'], bar, X.get('target_source', ''), X.get('lag'), X.get('lag_source', ''), X.get('phi', 1)); md += ['', '## ' + T['method'], mt]; H.append('<h2>%s</h2><p class="q">%s</p>' % (T['method'], E(mt)))
    css = ''':root{--bg:#fbfbf9;--fg:#1c2024;--mut:#626a73;--line:#dcdfe0;--card:#fff;--bad:#a8321f;--warn:#8a5a00;--ok:#2b6b46;--acc:#17456b}@media(prefers-color-scheme:dark){:root{--bg:#14171a;--fg:#e8eaec;--mut:#9aa3ab;--line:#30363c;--card:#1b1f23;--bad:#f08a76;--warn:#e0b25a;--ok:#7cc79a;--acc:#8fc0ea}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--fg);font:16px/1.55 system-ui,-apple-system,"Segoe UI",sans-serif}main{max-width:920px;margin:0 auto;padding:40px 20px 80px}h1{font-size:28px;line-height:1.2;margin:0 0 6px}h2{font-size:21px;margin:44px 0 12px;padding-top:18px;border-top:1px solid var(--line)}h3{font-size:16px;margin:26px 0 10px;color:var(--acc)}h4{font-size:17px;margin:0;display:inline}.q{color:var(--mut);font-size:14px}.verdict{font-size:19px;line-height:1.5;margin:20px 0}.note{border:1px solid var(--warn);color:var(--warn);border-radius:6px;padding:10px 14px;margin:10px 0}
.stats{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(230px,45%),1fr));border:1px solid var(--line);border-radius:8px;background:var(--card);margin:22px 0;overflow:hidden}.stats div{padding:14px 16px;box-shadow:0 0 0 1px var(--line)}.stats b{display:block;font-size:20px;font-variant-numeric:tabular-nums}.stats span,.stats small{color:var(--mut);font-size:13px}article{background:var(--card);border:1px solid var(--line);border-radius:8px;padding:16px 18px;margin:12px 0;break-inside:avoid}.sure{color:var(--mut);font-size:13px;margin-left:10px}dl{display:grid;grid-template-columns:minmax(110px,150px) 1fr;gap:6px 14px;margin:12px 0 0}dt{color:var(--mut);font-size:14px}dd{margin:0}
table{width:100%;border-collapse:collapse;font-size:14px}td{padding:8px 10px 8px 0;border-bottom:1px solid var(--line);vertical-align:top;overflow-wrap:anywhere}td:first-child{color:var(--mut);width:52px}td:nth-child(2){width:32%}td:nth-child(3){width:92px;font-weight:600}.fail td:nth-child(3){color:var(--bad)}.warn td:nth-child(3){color:var(--warn)}.pass td:nth-child(3){color:var(--ok)}.unknown,.na{color:var(--mut)}@media(max-width:600px){dl{grid-template-columns:1fr;gap:2px}dd{margin-bottom:8px}td{display:block;border:0;padding:2px 0;width:auto!important}tr{display:block;padding:10px 0;border-bottom:1px solid var(--line)}}@media print{body{background:#fff}h2{break-after:avoid}}'''
    page = '<!DOCTYPE html><html lang="%s"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>%s: %s</title><style>%s</style></head><body><main><h1>%s: %s%s</h1><p class="q">%s: %s</p><p class="verdict">%s</p>%s<div class="stats">%s</div><h2>%s</h2>%s</main></body></html>' % (a.lang, T['title'], D['platform'], css, T['title'], D['platform'], ' / ' + E(R['client']) if R.get('client') else '', T['source'], E(X.get('range', '')), E(R['verdict']), ''.join('<p class="note">%s</p>' % E(n) for n in notes), ''.join('<div><span>%s</span><b>%s</b>%s</div>' % (E(s[0]), E(s[1]), '<small>%s</small>' % E(s[2]) if len(s) > 2 else '') for s in stats), T['actions'], ''.join(H))
    open(os.path.join(a.out, 'report.html'), 'w', encoding='utf-8').write(page); open(os.path.join(a.out, 'report.md'), 'w', encoding='utf-8').write('\n'.join(md) + '\n'); write_csv(os.path.join(a.out, 'actions.csv'), [dict(when=x.get('when'), finding=x.get('finding'), title=x.get('title'), do=x.get('do'), check_first=x.get('check_first'), proof=x.get('proof'), undo=x.get('undo'), approved='') for x in R.get('actions', [])], ['when', 'finding', 'title', 'do', 'check_first', 'proof', 'undo', 'approved'])
    print('Wrote report.html, report.md, actions.csv in %s. Health %s, coverage %d%%%s' % (a.out, score if score is not None else 'not scored', cov * 100, ', measurement gate FAILED: ' + ', '.join(gate) if gate else ''))
if __name__ == '__main__': main()
