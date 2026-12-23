#!/usr/bin/env python3
"""TikTok Ads quantitative audit, including TikTok Shop GMV Max. Read-only: takes exports, writes findings, never touches the account.

  python3 audit.py exports/ --target-cpa 250 --backend orders.csv --out audit_out
  python3 audit.py ads_by_day.xlsx --target-roas 3 --gmvmax gmvmax_by_day.csv --shop shop_gmv_by_day.csv --roi-target 5
"""
import argparse, math, os, sys
from collections import defaultdict
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from adlib import *
from social import run, save

CFG = dict(platform='TikTok Ads', unit='ad group', lag=3, learn_n=25, learn_note='TikTok says swings start to settle after about 25 results or 7 days; roughly 50 a week is a common comfort level.', view_share=.3, freq=4, test_share=.3,
           hook=('v2s', 'v3s', 'v6s', 'plays'),
           checks=dict(tracking='TM03', reconcile='TM04', attribution='TM05', lpv='TM07', diag='TD07', learning='TD01', fragment='TD02', churn='TD03', losers='TD05', marginal='TD06', existing='TD08', segments='TD10', frequency='TD09',
                       concentration='TC01', fatigue='TC02', diversity='TC03', hook='TC04', cadence='TC05', elements='TC12', funnel='TF01', economics='TF03'))

def gmvmax(F, ctx, X, args):
    """GMV Max counts every paid AND organic order for its products, so its ROI is not an ad return.
    Estimate what the ads added from how total shop sales move with ad spend."""
    g = Table(args.gmvmax, dict(m.split('=', 1) for m in args.map), args.decimal); cur = ctx['cur']; M = lambda v: money(v, cur); d = defaultdict(lambda: [0, 0, 0])
    for r in g.rows:
        if r.get('date'): v = d[r['date']]; v[0] += num(r, 'cost'); v[1] += num(r, 'conv_value'); v[2] += num(r, 'conversions')
    C, V = sum(v[0] for v in d.values()), sum(v[1] for v in d.values())
    if not C: return
    out = X['gmv_max'] = dict(days=len(d), cost=C, reported_revenue=V, reported_roi=V / C); roi = V / C; tgt = args.roi_target or next((r['target_roas'] for r in g.rows if r.get('target_roas')), None)
    if tgt: out['roi_target'] = tgt
    if args.shop:
        s = defaultdict(float)
        for r in Table(args.shop, {}, args.decimal).rows:
            if r.get('date'): s[r['date']] += r.get('backend_revenue') if r.get('backend_revenue') is not None else num(r, 'conv_value')
        ds = sorted(k for k in d if k in s)
        if len(ds) >= 28:
            m = defaultdict(list)
            for k in ds: m[k.weekday()].append(k)
            mx = {w: (sum(d[k][0] for k in v) / len(v), sum(s[k] for k in v) / len(v)) for w, v in m.items()}; x = [d[k][0] - mx[k.weekday()][0] for k in ds]; y = [s[k] - mx[k.weekday()][1] for k in ds]; sx = sum(q * q for q in x); mean = C / len(d)
            if sx and (sx / len(x)) ** .5 / mean > .12:
                b = sum(p * q for p, q in zip(x, y)) / sx; se = (sum((q - b * p) ** 2 for p, q in zip(x, y)) / max(1, len(x) - 1 - len(m)) / sx) ** .5; lo, hi = b - 1.64 * se, b + 1.64 * se
                out.update(incremental_roi=b, incremental_low=lo, incremental_high=hi, claimed_share_of_shop=sum(d[k][1] for k in ds) / max(1, sum(s[k] for k in ds)))
                if hi < .7 * roi: F.add('GMV-HALO', 'GMV Max takes credit for sales that happen anyway', 'P0' if args.margin and hi * args.margin < 1 else 'P1', .8, ['Reported ROI %.1f. When spend moves up or down, total shop sales move by only about %.1f per unit spent (range %.1f to %.1f).' % (roi, b, max(0, lo), hi), 'GMV Max counts all paid and organic orders for its products while it runs.'] + (['At a %.0f%% margin the ads need %.1f to break even.' % (args.margin * 100, 1 / args.margin)] if args.margin else []),
                          'Set the ROI target from the added sales, not the reported ones. Confirm with a 2-week test: take a comparable product group out of GMV Max and compare total sales.', impact={'kind': 'risk', 'low': 0, 'high': 0}, check='TS02', trap='Estimated from natural swings. Boosting spend on days that sell well anyway makes ads look better than this, not worse.', verify='Total shop sales, not GMV Max sales, move in the test group.')
                else: F.mark('TS02', 'pass', 'Shop sales respond to spend about as reported (%.1f vs %.1f)' % (b, roi))
            else: F.mark('TS02', 'warn', 'Spend barely varies, so added sales cannot be separated from organic. Run a product holdout')
    else: F.mark('TS02', 'warn', 'Reported ROI %.1f includes organic orders. Supply total shop sales per day (--shop) to estimate the ad-driven part' % roi)
    if tgt:
        bud = [r['budget'] for r in g.rows if r.get('budget')]; use = C / len(d) / (sum(bud) / len(bud)) if bud else None; out['budget_use'] = use
        if use is not None and use < .6: F.add('GMV-TIGHT', 'ROI target is too high to spend the budget', 'P2', .8, 'Only %s of budget is used at ROI target %.1f.' % (pct(use), tgt), 'Lower the target 10% at a time until delivery recovers, but not below break-even.', impact={'kind': 'upside', 'low': 0, 'high': 0}, check='TS03', result='warn')
        elif roi > 1.2 * tgt and (use is None or use > .9): F.add('GMV-CAPPED', 'GMV Max beats its target because organic sales inflate it', 'P2', .75, 'ROI %.1f against a target of %.1f%s.' % (roi, tgt, ' with the budget fully used' if use else ''), 'TikTok\'s own guide says to raise the budget here. Do it in steps and watch total shop sales, since reported ROI will fall as paid share grows.', impact={'kind': 'upside', 'low': 0, 'high': 0}, check='TS03', result='warn')
        else: F.mark('TS03', 'pass', 'ROI %.1f against target %.1f' % (roi, tgt))

def main():
    ap = common_args(argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter))
    ap.add_argument('--gmvmax', help='GMV Max report by day: date, cost, gross revenue, orders'); ap.add_argument('--shop', help='TOTAL TikTok Shop sales by day, all sources'); ap.add_argument('--roi-target', type=float)
    args = ap.parse_args(); skip = {os.path.abspath(p) for p in (args.gmvmax, args.shop) if p}; tabs = [t for t in load_all(args) if os.path.abspath(t.path) not in skip]
    if args.gmvmax and not tabs:
        ctx = dict(cur=args.currency, target_cpa=None, target_roas=args.target_roas, target_source='not used for GMV Max', lag=0, phi=1.0, range='GMV Max only'); F, X = Findings('TikTok Ads', ctx), {}; gmvmax(F, ctx, X, args); return save(F, ctx, args, [], X, {}, {})
    F, ctx, X, spend30, tables, T, acc = run(CFG, args, tabs)
    ident = [t for t in tabs if t.has('identity', 'cost')]
    if ident:
        X['by_identity'] = segment_scan([r for t in ident for r in t.rows], 'identity', ctx, max(1.3, ctx['phi']), 30, 'ad identity'); F.mark('TC08', 'pass' if X['by_identity'] else 'warn', 'Compared: ' + ', '.join('%s CPA %s' % (s['segment'], money(s['cpa'], ctx['cur'])) for s in X['by_identity'] or []))
    if args.gmvmax: gmvmax(F, ctx, X, args)
    save(F, ctx, args, tabs, X, spend30, tables)

if __name__ == '__main__': main()
