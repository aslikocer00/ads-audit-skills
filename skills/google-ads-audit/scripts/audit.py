#!/usr/bin/env python3
"""Google Ads quantitative audit. Read-only: takes exports, writes findings, never touches the account.

  python3 audit.py exports/ --target-cpa 250 --brand "acme,akme" --backend orders.csv --out audit_out
  python3 audit.py campaigns.csv terms.csv --target-roas 4 --days 30
"""
import argparse, os, sys, re
from collections import defaultdict, Counter
from datetime import timedelta
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from adlib import *

def kind(t):
    h = t.has
    if h('lag_bucket'): return 'conversion_lag'
    if h('change_time') or h('changed'): return 'changes'
    if h('action_name'): return 'actions'
    if h('search_term'): return 'terms'
    if h('product') or h('product_title'): return 'products'
    if h('keyword') and not h('cost'): return 'negatives'
    if h('keyword'): return 'keywords'
    if h('ad') and h('cost') or h('ad_strength'): return 'ads'
    for s in ('device', 'hour', 'dow', 'region', 'country', 'age', 'gender', 'placement', 'url'):
        if h(s, 'cost'): return 'segment'
    if h('network', 'cost') and not h('date'): return 'channels'
    if h('date', 'cost') and (h('campaign') or h('conversions')): return 'daily'
    if h('campaign') and (h('budget') or h('bid_strategy') or h('target_cpa') or h('target_roas')) and not h('date'): return 'settings'
    if h('campaign', 'cost'): return 'campaign_total'
    return 'unknown'

def toks(s): return re.findall(r'\w+', fold(s))
def blocks(neg, mt, query):
    """Does a negative keyword block this query? Negatives do not expand to plurals, suffixes or synonyms."""
    n, q, mt = toks(neg), toks(query), (mt or 'BROAD').upper()
    if not n: return False
    if 'EXACT' in mt: return n == q
    if 'PHRASE' in mt: return any(q[i:i + len(n)] == n for i in range(len(q) - len(n) + 1))
    return all(x in q for x in n)

def main():
    ap = common_args(argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter))
    ap.add_argument('--days', type=int, help='length in days of undated exports (search terms, keywords, products)')
    args = ap.parse_args(); tabs = load_all(args); T = defaultdict(list)
    for t in tabs: t.kind = kind(t); T[t.kind].append(t)
    R = lambda k: [r for t in T[k] for r in t.rows]
    ctx = dict(chk_reconcile='GM04', chk_tracking='GM03', chk_diag='GB08', cur=args.currency or next((t.currency for t in tabs if t.currency), ''))
    daily = R('daily')
    if not daily: sys.exit('Need a campaign report segmented by day (date, campaign, impressions, clicks, cost, conversions). Files seen: ' + ', '.join('%s=%s' % (os.path.basename(t.path), t.kind) for t in tabs))
    lag, src = args.lag_days, 'given'
    if lag is None and T['conversion_lag']: lag, src = lag_days(T['conversion_lag'][0]), 'measured: 95% of conversions arrive by then'
    if lag is None: lag, src = 7, 'assumed'
    ctx['lag'], ctx['lag_source'] = min(lag, 30), src
    ds = sorted({r['date'] for r in daily}); end = ds[-1] - timedelta(days=ctx['lag']); start = max(ds[0], end - timedelta(days=59))
    ctx['cur_'] = ctx['cur']; F = Findings('Google Ads', ctx); a0 = defaultdict(lambda: [0, 0, 0])
    for r in daily:
        if r['date'] <= end: a = a0[r['date']]; a[0] += num(r, 'cost'); a[1] += num(r, 'conversions'); a[2] += num(r, 'clicks')
    silent = tracking_breaks(F, [(d, a0[d][2], a0[d][1]) for d in sorted(a0)], dispersion([(a0[d][0], a0[d][1]) for d in sorted(a0)]) or 1.5, ctx, 'Account')
    daily = [r for r in daily if r['date'] not in silent]          # an outage is not bad performance
    mature = [r for r in daily if start <= r['date'] <= end]; days = len({r['date'] for r in mature})
    if days < 7: sys.exit('Fewer than 7 mature days after removing %d lag days; pull a longer range.' % ctx['lag'])
    und = args.days or min(30, days); U = 30 / und
    ctx['range'] = '%s to %s (%d mature days)' % (start, end, days); ctx['undated_days'] = und
    total = tot(mature); set_targets(ctx, args, total)
    byc = defaultdict(lambda: defaultdict(lambda: [0, 0]))
    for r in mature: byc[r.get('campaign')][r['date']][0] += num(r, 'cost'); byc[r.get('campaign')][r['date']][1] += num(r, 'conversions')
    ph = [(dispersion([v[d] for d in sorted(v)]), sum(x[1] for x in v.values())) for v in byc.values()]; ph = [(p, w) for p, w in ph if p]
    ctx['phi'] = phi = sum(p * w for p, w in ph) / sum(w for _, w in ph) if ph else 1.5
    spend30 = {c: sum(x[0] for x in v.values()) * 30 / days for c, v in byc.items()}
    X = {}; cur = ctx.pop('cur_'); M = lambda v: money(v, cur)
    if ctx.get('target_assumed'): F.mark('GB01', 'fail', 'No target or margin supplied, so profitability cannot be judged')
    brand = [toks(b) for b in args.brand.split(',') if b.strip()]
    isb = lambda q: any(any(tk[i:i + len(b)] == b for i in range(len(tk) - len(b) + 1)) or ''.join(b) in ''.join(tk) and len(''.join(b)) >= 5 for tk in [toks(q)] for b in brand)

    # --- measurement
    if silent: X['days_excluded'] = sorted(map(str, silent)); ctx['range'] += ', %d silent-tracking days left out' % len(silent)
    acc = defaultdict(lambda: [0, 0, 0, 0])
    for r in daily:
        if r['date'] <= end: a = acc[r['date']]; a[0] += num(r, 'cost'); a[1] += num(r, 'conversions'); a[2] += num(r, 'clicks'); a[3] += num(r, 'conv_value')
    aphi = dispersion([(acc[d][0], acc[d][1]) for d in sorted(acc)]) or phi
    X['reconciliation'] = reconcile(F, acc, load_backend(args), ctx, 'Google Ads')
    if total['clicks'] and total['conversions'] / total['clicks'] > .4:
        F.add('TRK-HIGH', 'Conversion rate is implausibly high', 'P0', .9, '%.0f conversions from %.0f clicks (%s).' % (total['conversions'], total['clicks'], pct(total['conversions'] / total['clicks'])),
              'A page view, button click or other easy event is probably counted as a primary conversion. Move it to secondary.', impact={'kind': 'risk', 'low': 0, 'high': 0}, check='GM01')
    v = [acc[d][3] / acc[d][1] for d in acc if acc[d][1] >= 1 and acc[d][3] > 0]
    if len(v) >= 14 and max(v) - min(v) < 1e-6 * max(v): F.add('VAL-STATIC', 'Every conversion carries the same value', 'P2', .95, 'Value per conversion is exactly %s on all %d days.' % (M(v[0]), len(v)),
              'Pass real order values (or lead values by quality tier). With a flat value, value bidding equals plain conversion bidding.', impact={'kind': 'risk', 'low': 0, 'high': 0}, check='GM05', trap='Correct if the business truly sells one price.')
    elif len(v) >= 14: F.mark('GM05', 'pass', 'Conversion values vary by day, so they look dynamic. Accuracy still needs a check against real orders')
    act = R('actions')
    if act:
        s = defaultdict(lambda: defaultdict(float)); cat = {}
        for r in act:
            if r.get('date') and r['date'] <= end: s[r['action_name']][r['date']] += num(r, 'conversions')
        s = {k: v for k, v in s.items() if sum(v.values()) >= 20}; names = sorted(s, key=lambda k: -sum(s[k].values())); dd = sorted({d for v in s.values() for d in v}); dup = []
        for i, a in enumerate(names):
            for b in names[i + 1:]:
                x, y = [s[a].get(d, 0) for d in dd], [s[b].get(d, 0) for d in dd]; mx, my = sum(x) / len(x), sum(y) / len(y)
                sx, sy = sum((q - mx) ** 2 for q in x) ** .5, sum((q - my) ** 2 for q in y) ** .5
                if sx and sy and .8 < my / mx < 1.25 and sum((p - mx) * (q - my) for p, q in zip(x, y)) / sx / sy > .85: dup.append((a, b, my / mx))
        X['conversion_actions'] = {k: round(sum(v.values()), 1) for k, v in s.items()}
        if dup:
            a, b, q = dup[0]
            F.add('TRK-DUP', 'Two conversion actions are counting the same event', 'P0', .93, ['"%s" and "%s" move together day by day and have nearly equal totals (ratio %.2f). Both feed the Conversions column.' % (a, b, q),
                  'If so, true CPA is close to double what the account shows and bidding is trained on inflated numbers.'], 'Keep one as primary (normally the native Google tag with order ID), set the other to secondary, then re-base targets the same day.',
                  impact={'kind': 'risk', 'low': 0, 'high': 0}, check='GM02', trap='Two real products can sell in step. Compare transaction IDs or one day of raw orders.', verify='Conversions column falls toward store orders; CPA rises on paper while sales stay flat.', rollback='Set the action back to primary.')
        else: F.mark('GM02', 'pass', 'No two primary actions share the same daily pattern and volume (%d actions compared)' % len(s))

    # --- what changed
    sp = split_periods(daily, ctx['lag'])
    if sp:
        c1, c0, n, _, _ = sp; seg = lambda rows: {g['campaign']: (g['cost'], g['conversions']) for g in group(rows, ['campaign'])}
        X['diagnosis'] = diagnose(F, tot(c1), tot(c0), seg(c1), seg(c0), n, ctx, aphi, 'clicks')

    # --- campaign economics
    st = {r['campaign']: r for r in R('settings')}; bad, sh = bleeders(mature, ['campaign'], ctx, phi, days); badn = {x['campaign'] for x in bad}; camp = []
    for g in sorted(group(mature, ['campaign']), key=lambda g: -g['cost']):
        rows = [r for r in mature if r.get('campaign') == g['campaign']]; c = g['campaign']; tgt = target_for(g['conversions'], g['conv_value'], ctx)
        w = lambda k: (sum((r.get(k) or 0) * num(r, 'impressions') for r in rows if r.get(k) is not None) / max(1, sum(num(r, 'impressions') for r in rows if r.get(k) is not None))) if any(r.get(k) is not None for r in rows) else None
        el = elasticity([(d, s, q) for d, (s, q) in byc[c].items()]); S = st.get(c, {}); cpa = g['cost'] / g['conversions'] if g['conversions'] else None
        camp.append(dict(campaign=c, type=(rows[0].get('channel_type') or S.get('channel_type') or ''), cost_30d=g['cost'] * 30 / days, conv_30d=g['conversions'] * 30 / days, cpa=cpa,
                         roas=g['conv_value'] / g['cost'] if g['cost'] else None, allowed_cpa=tgt, p_worse_than_target=sh.p_cpa_above(g['cost'], g['conversions'], tgt) if tgt else None,
                         impression_share=w('is_share'), lost_to_budget=w('is_lost_budget'), lost_to_rank=w('is_lost_rank'), elasticity=el and el['b'], elasticity_low=el and el['lo'], elasticity_high=el and el['hi'],
                         marginal_cpa=cpa / min(1, el['b']) if el and cpa and el['b'] > .15 else None, set_target_cpa=S.get('target_cpa'), set_target_roas=S.get('target_roas'), daily_budget=S.get('budget')))
    bt = defaultdict(lambda: [0.0, 0.0])
    for r in R('terms'):
        if brand and isb(r['search_term']): bt[r.get('campaign')][0] += num(r, 'cost')
        bt[r.get('campaign')][1] += num(r, 'cost')
    for c in camp: b_, a_ = bt.get(c['campaign'], (0, 0)); c['mostly_brand'] = captive(c['campaign']) or bool(a_ and b_ / a_ > .6)
    X['campaigns'] = camp
    if bad:
        F.add('CMP-LOSE', '%d campaign%s cost clearly more than allowed' % (len(bad), 's' if len(bad) > 1 else ''), 'P1', sum(x['p_bad'] for x in bad) / len(bad),
              ['%s: spent %s per 30d, CPA %s vs %s allowed (%.0f%% sure it is at least 25%% worse).' % (x['campaign'], M(x['cost'] * 30 / days), M(x['cpa']), M(x['target']), min(99, x['p_bad'] * 100)) for x in bad[:6]],
              'Work out which part is failing (queries, products, channel, landing page) before cutting. Then tighten the target in steps of 10-15% or move budget to campaigns with headroom.',
              impact={'kind': 'waste', 'low': sum(x['excess_low'] for x in bad), 'high': sum(x['excess_high'] for x in bad)}, check='GB04', scope={x['campaign']: x['excess'] for x in bad},
              trap='Prospecting campaigns may assist brand demand. Check new-customer share before cutting.', rollback='Restore the earlier target or budget.', table='campaigns.csv')
    win = [c for c in camp if (c['lost_to_budget'] or 0) > .1 and c['p_worse_than_target'] is not None and c['p_worse_than_target'] < .2 and c['cpa'] and c['campaign'] not in badn and not c['mostly_brand']]
    if win:
        ev, up_lo, up_hi = [], 0, 0
        for c in win:
            room = min(1.0, c['lost_to_budget'] / max(.05, c['impression_share'] or (1 - c['lost_to_budget']))); hi = c['conv_30d'] * room * .8; lo = c['conv_30d'] * room * .35; extra = c['cost_30d'] * room
            gain = lambda q: max(0, q * c['allowed_cpa'] - extra * (q / (c['conv_30d'] * room)) ** .5 if q else 0); up_lo += gain(lo); up_hi += gain(hi)
            ev.append('%s: loses %s of impressions to budget at CPA %s vs %s allowed. About %.0f to %.0f more conversions per 30d for up to %s.' % (c['campaign'], pct(c['lost_to_budget']), M(c['cpa']), M(c['allowed_cpa']), lo, hi, M(extra)))
        F.add('CMP-STARVED', 'Profitable campaigns are running out of budget', 'P1', .75, ev, 'Raise budgets 15-20% at a time, funded from the campaigns flagged as too expensive. Check after one full conversion lag each step.',
              impact={'kind': 'upside', 'low': up_lo, 'high': up_hi}, check='GB04', result='warn', trap='Brand and retargeting campaigns were left out on purpose: they look cheap because those people were already coming. Check that none slipped in under another name.', verify='Marginal CPA (extra cost / extra conversions) stays under target.', rollback='Return to the earlier budget.', table='campaigns.csv')
    elif not bad and camp and any(c['lost_to_budget'] is not None for c in camp): F.mark('GB04', 'pass', 'No clear losers and no efficient campaign starved of budget')
    drift = []
    for c in camp:
        tcpa, troas = c['set_target_cpa'], c['set_target_roas']
        if (c['lost_to_budget'] or 0) < .1 or not c['cpa'] or 'APP' in c['type'].upper(): continue
        if tcpa and c['cpa'] < .8 * tcpa: drift.append((c, c['conv_30d'] * (tcpa - c['cpa']), 'CPA %s vs target %s' % (M(c['cpa']), M(tcpa))))
        elif troas and c['roas'] and c['roas'] > 1.25 * troas: drift.append((c, c['cost_30d'] * (1 - troas / c['roas']), 'ROAS %.1f vs target %.1f' % (c['roas'], troas)))
    if drift:
        F.add('BID-DRIFT', 'Loose targets on budget-limited campaigns invite worse results', 'P1', .8, ['%s: %s while limited by budget.' % (c['campaign'], t) for c, _, t in drift] + ['Since 17 Aug 2026 Google steers budget-limited campaigns toward the stated target instead of beating it.'],
              'Set the target to the last mature 30-day actual (or to what the margin allows), in one deliberate change per campaign.', impact={'kind': 'risk', 'low': 0, 'high': sum(x for _, x, _ in drift)}, check='GB02',
              trap='If the owner wants more volume at the stated target, this is working as intended.', verify='CPA/ROAS holds at the reset target for two conversion cycles.', rollback='Restore the earlier target.')
    elif st: F.mark('GB02', 'pass', 'No budget-limited campaign has a target far looser than its results')
    low = [c for c in camp if 0 < c['conv_30d'] < 15 and c['cost_30d'] > 0]
    if len(low) >= 3 and len(low) / len(camp) >= .4:
        s = sum(c['cost_30d'] for c in low)
        F.add('STR-THIN', 'Conversions are spread too thin for automated bidding', 'P2', .7, '%d of %d campaigns get fewer than 15 conversions per 30 days while spending %s (%s of budget).' % (len(low), len(camp), M(s), pct(s / sum(c['cost_30d'] for c in camp))),
              'Merge campaigns that share the same goal, margin and geography, or put them in one portfolio strategy. Keep splits only where target, budget or country really differ.', impact={'kind': 'upside', 'low': 0, 'high': s * .1}, check='GB03', effort='medium',
              trap='15 per month is a working rule, not a Google minimum. Merging mixes margins; keep separate if targets differ.')
    else: F.mark('GB03', 'pass', '%d of %d campaigns have under 15 conversions per 30 days' % (len(low), len(camp)))
    mg = sorted([c for c in camp if c['marginal_cpa'] and c['elasticity_high'] - c['elasticity_low'] < 1.2], key=lambda c: c['marginal_cpa'] / c['allowed_cpa'])
    to = [c for c in mg if not c['mostly_brand']]
    if to: mg = [to[0]] + [c for c in mg if c is not to[0]]
    if to and len(mg) >= 2 and mg[-1]['marginal_cpa'] / mg[-1]['allowed_cpa'] > 1.3 and mg[0]['marginal_cpa'] / mg[0]['allowed_cpa'] < .9:
        a, b = mg[0], mg[-1]; mv = min(b['cost_30d'] * .2, a['cost_30d'] * .3); g = mv / a['marginal_cpa'] - mv / b['marginal_cpa']
        F.add('BUD-SHIFT', 'The next unit of budget is worth more elsewhere', 'P2', .6, ['%s: average CPA %s, but the last units cost about %s each.' % (b['campaign'], M(b['cpa']), M(b['marginal_cpa'])), '%s: the last units cost about %s each.' % (a['campaign'], M(a['marginal_cpa']))],
              'Move about %s per 30d from the first to the second as a two-week test.' % M(mv), impact={'kind': 'upside', 'low': 0, 'high': g * b['allowed_cpa']}, check='GB06', result='warn', trap='Based on natural spend swings, which overstate what extra budget buys. Treat as a test, not a fact.', rollback='Move the budget back.', table='campaigns.csv')

    # --- search queries
    terms = R('terms'); neg_out = []
    if terms:
        for r in terms: r['_b'] = isb(r['search_term'])
        tt = tot(terms); nb = [r for r in terms if not r['_b']]; b = [r for r in terms if r['_b']]
        if brand and b:
            B, N = tot(b), tot(nb); cb, cn = (x['cost'] / x['conversions'] if x['conversions'] else None for x in (B, N)); bl = tt['cost'] / tt['conversions'] if tt['conversions'] else None
            X['brand_split'] = dict(brand_cost=B['cost'], brand_conversions=B['conversions'], brand_cpa=cb, nonbrand_cost=N['cost'], nonbrand_conversions=N['conversions'], nonbrand_cpa=cn, blended_cpa=bl)
            if cn and bl and cb and cn > 1.3 * bl:
                over = ctx['target_cpa'] and cn > ctx['target_cpa'] * 1.1
                F.add('BRAND-MASK', 'Brand searches make the account look better than it is', 'P1' if over else 'P2', .9, 'Brand: CPA %s on %s of search-term spend. Everything else: %s. The blended %s describes neither.' % (M(cb), pct(B['cost'] / tt['cost']), M(cn), M(bl)),
                      'Report and set targets for brand and non-brand separately from now on. Run a brand holdout (pause in a few regions) to see how many brand sales would have come anyway.', impact={'kind': 'risk', 'low': 0, 'high': 0}, check='GS04', result='fail' if over else 'warn')
            mix = [(c, sum(num(r, 'cost') for r in terms if r['campaign'] == c and r['_b']) / max(1e-9, sum(num(r, 'cost') for r in terms if r['campaign'] == c)), sum(num(r, 'cost') for r in terms if r['campaign'] == c)) for c in {r.get('campaign') for r in terms}]
            mix = [(c, s, k) for c, s, k in mix if .08 < s < .7 and k * U > .02 * sum(spend30.values())]
            if mix: F.add('BRAND-LEAK', 'Brand queries are mixed into non-brand campaigns', 'P2', .9, ['%s: %s of its search-term spend is brand.' % (c, pct(s)) for c, s, _ in sorted(mix, key=lambda x: -x[2])[:6]],
                      'Add a brand exclusion list (PMax, AI Max, Shopping) and brand negatives (Search) to these campaigns, with a dedicated exact-match brand campaign to catch the traffic.', impact={'kind': 'risk', 'low': 0, 'high': 0}, check='GS04', trap='Launch or check the brand campaign first, or you lose the traffic.', rollback='Remove the exclusion.')
        elif not brand: X['note_brand'] = 'Brand terms were not supplied, so brand and non-brand could not be separated'
        agg = group(nb, ['campaign', 'search_term']); tsh = Shrink([(x['cost'], x['conversions']) for x in group(nb, ['search_term'])], ITEM_PHI); info = []
        for x in agg:
            tk = toks(x['search_term']); x['g'] = {' '.join(tk[i:i + k]) for k in (1, 2, 3) for i in range(len(tk) - k + 1)} - {w for w in tk if len(w) < 2}; x['live'] = True
            if x['cost'] > 0: info.append(x)
        surf = defaultdict(Counter)                    # folded phrase -> spellings people really typed (negatives are accent-sensitive)
        for x in info:
            raw = re.findall(r'\w+', str(x['search_term']).lower())
            for k in (1, 2, 3):
                for i in range(len(raw) - k + 1): surf[' '.join(fold(z) for z in raw[i:i + k])][' '.join(raw[i:i + k])] += x['cost']
        idx = defaultdict(list)
        for x in info:
            for g in x['g']: idx[g].append(x)
        T0 = target_for(tt['conversions'], tt['conv_value'], ctx); tc = sum(x['cost'] for x in info); vocab = Counter(w for x in info for w in toks(x['search_term']))
        stop = set('ve ile icin bir en the a an and for of in to with de da mi'.split())
        while T0 and len(neg_out) < 60:
            best = None
            for g, xs in idx.items():
                L = [x for x in xs if x['live']]
                c = sum(x['cost'] for x in L)
                if c < .8 * T0 or c > .3 * tc or g in stop: continue
                q = sum(x['conversions'] for x in L); ex = c - q * T0
                if ex <= (best[0] if best else .5 * T0): continue
                if q / ITEM_PHI > .34 * c / T0 and tsh.p_cpa_above(c, q, 1.5 * T0) < .97: continue
                if tsh.p_cpa_above(c, q, 1.5 * T0) < .9: continue
                best = (ex, g, L, c, q)
            if not best: break
            ex, g, L, c, q = best; base = {id(x) for x in L}
            for g2, xs in idx.items():                 # prefer "ikinci el" over "el": longest phrase covering the same searches
                if len(g2.split()) > len(g.split()) and (' ' + best[1] + ' ') in (' ' + g2 + ' ') and sum(x['cost'] for x in xs if id(x) in base) >= .95 * c: g = g2
            L = [x for x in idx[g] if x['live']]; c = sum(x['cost'] for x in L); q = sum(x['conversions'] for x in L); ex = c - q * T0; sp = [s for s, _ in surf[g].most_common()] or [g]
            conv = sorted([x for x in L if x['conversions'] > 0], key=lambda x: -x['conversions']); full = len(L) == 1
            var = sorted(w for w in vocab if len(g) >= 4 and ' ' not in g and w != g and w.startswith(g[:max(4, len(g) - 1)]))[:6]
            neg_out.append(dict(negative=L[0]['search_term'] if full else sp[0], also_typed_as=' | '.join(sp[1:5]), match_type='EXACT' if full else 'PHRASE', cost_30d=c * U, conversions_30d=q * U, net_waste_30d=ex * U, search_terms_hit=len(L), sure=tsh.p_cpa_above(c, q, 1.5 * T0),
                                decision='REVIEW: would block converting terms' if conv else 'block after relevance check', converting_terms_blocked=' | '.join('%s (%.1f)' % (x['search_term'], x['conversions']) for x in conv[:4]),
                                examples=' | '.join(x['search_term'] for x in sorted(L, key=lambda x: -x['cost'])[:4]), other_word_forms=' | '.join(var), campaigns=' | '.join(sorted({str(x['campaign']) for x in L})[:4]), _L=L))
            for x in L: x['live'] = False
        if neg_out:
            sc = defaultdict(float); z = zero_tail(nb, ['search_term'], T0)
            tail = ['Context: %s of non-brand spend had no conversions, but %s would at this volume by chance alone. Only the gap is waste.' % (pct(z['zero_cost'] / z['cost']), pct(z['zero_cost_by_chance'] / z['cost']))]
            for o in neg_out:
                for x in o['_L']: sc[x['campaign']] += max(0, x['cost'] - x['conversions'] * T0) * U
            w = sum(o['net_waste_30d'] for o in neg_out); safe = sum(o['net_waste_30d'] for o in neg_out if not o['converting_terms_blocked'])
            F.add('SQ-WASTE', 'Search themes that spend without converting', 'P1', .9, ['"%s": %s per 30d across %d search terms, %.1f conversions. e.g. %s' % (o['negative'], M(o['cost_30d']), o['search_terms_hit'], o['conversions_30d'], o['examples'][:110]) for o in neg_out[:6]] + tail,
                  'Read negatives.csv row by row for meaning, not just numbers. Add the irrelevant ones as campaign-level negatives (ad-group negatives do not hold on AI Max). For relevant themes that fail, fix the page or offer instead.',
                  impact={'kind': 'waste', 'low': safe * .7, 'high': w}, check='GS01', scope=sc, trap='A relevant theme that does not convert is a landing page or price problem; blocking it hides the problem. Turkish suffixes are not covered by negatives, so add each word form.', verify='Spend on these themes goes to zero within 48h; non-brand conversions hold.', rollback='Remove the negatives; keep them in one shared list so this is one click.', table='negatives.csv')
        if T0: X['zero_conversion_tail_terms'] = zero_tail(nb, ['search_term'], T0)
        if neg_out: pass
        else: F.mark('GS01', 'pass', 'No non-brand search theme is wasteful with 90%% certainty over %d days' % und)
        g = group(terms, ['search_term', 'campaign']); d = defaultdict(list)
        for x in g:
            if x['clicks'] >= 3: d[fold(x['search_term'])].append(x)
        d = {k: v for k, v in d.items() if len(v) > 1}; dc = sum(x['cost'] for v in d.values() for x in v)
        X['query_overlap'] = [dict(search_term=k, campaigns=' | '.join('%s (%s)' % (x['campaign'], M(x['cost'])) for x in v), cost=sum(x['cost'] for x in v)) for k, v in sorted(d.items(), key=lambda kv: -sum(x['cost'] for x in kv[1]))[:100]]
        if tt['cost'] and dc / tt['cost'] > .15: F.add('SQ-OVERLAP', 'Campaigns compete for the same searches', 'P2', .8, '%s of search-term spend goes to queries served by two or more campaigns (%d queries).' % (pct(dc / tt['cost']), len(d)),
                      'Decide one owner per query theme and add cross-negatives. An exact keyword identical to the query wins over broad, phrase and PMax, unless its campaign is short of budget.', impact={'kind': 'upside', 'low': 0, 'high': dc * U * .08}, check='GS05', result='warn', trap='Overlap is a control problem, not automatically a cost problem: Google enters only one ad per account in a given auction slot.', table='query_overlap.csv')
        else: F.mark('GS05', 'pass', 'Only %s of search-term spend is on queries shared by several campaigns' % pct(dc / tt['cost'] if tt['cost'] else 0))
        exact = {fold(r['keyword']) for r in R('keywords') if 'EXACT' in (r.get('match_type') or '').upper()}
        if exact:
            hv = [x for x in group(nb, ['search_term']) if x['conversions'] >= 2 and fold(x['search_term']) not in exact and T0 and tsh.p_cpa_above(x['cost'], x['conversions'], T0) < .3]
            X['harvest'] = sorted([dict(search_term=x['search_term'], cost_30d=x['cost'] * U, conversions_30d=x['conversions'] * U, cpa=x['cost'] / x['conversions']) for x in hv], key=lambda x: -x['conversions_30d'])
            if hv: F.add('SQ-HARVEST', '%d converting searches have no exact keyword' % len(hv), 'P2', .75, ['"%s": %.0f conversions at %s' % (x['search_term'], x['conversions_30d'], M(x['cpa'])) for x in X['harvest'][:5]],
                         'Add the top ones as exact keywords with matching ad copy, and reuse the wording in product titles.', impact={'kind': 'upside', 'low': 0, 'high': 0}, check='GS09', result='warn', table='harvest.csv')
        for dim, lab in (('match_source', 'match source'), ('match_type', 'match type')):
            sg = segment_scan([r for r in nb], dim, ctx, phi, und, lab)
            if sg:
                X['by_' + dim] = sg
                for s in sg:
                    if 'AI_MAX' in s['segment'].upper().replace(' ', '_') and s['p_above_target'] and s['p_above_target'] > .9 and s['cost'] > .05 * tt['cost']:
                        F.add('AIMAX-' + s['segment'], 'AI Max is buying expensive extra traffic', 'P1', s['p_above_target'], '%s: %s spent at CPA %s, %.0f%% likely above target.' % (s['segment'], M(s['cost'] * U), M(s['cpa']), s['p_above_target'] * 100),
                              'Limit it before switching it off: brand and URL exclusions, campaign-level negatives, then turn off search term matching per ad group where it fails.', impact={'kind': 'waste', 'low': 0, 'high': max(0, s['cost'] - s['conversions'] * T0) * U}, check='GS07', rollback='Re-enable at ad-group level.')
                    elif 'AI_MAX' in s['segment'].upper().replace(' ', '_'): F.mark('GS07', 'pass', '%s runs at CPA %s, no strong sign it is above target' % (s['segment'], M(s['cpa'])))
        sc = sum(c['cost_30d'] for c in camp if 'SEARCH' in c['type'].upper()) / 30 * und
        if sc and not any('SHOPPING' in c['type'].upper() for c in camp):
            v = min(1, tt['cost'] / sc); X['search_term_visibility'] = v; F.mark('GS08', 'pass' if v > .7 else 'warn', 'Search terms report explains %s of Search spend; the rest is hidden by Google' % pct(v))

    # --- negatives that block your own keywords
    kws, negs = R('keywords'), R('negatives')
    if kws and negs:
        cf = []
        for ng in negs:
            for k in kws:
                if (ng.get('campaign') in (None, '', k.get('campaign'))) and blocks(ng['keyword'], ng.get('match_type'), k['keyword']):
                    cf.append(dict(negative=ng['keyword'], negative_match=ng.get('match_type'), blocks_keyword=k['keyword'], campaign=k.get('campaign'), scope='campaign' if ng.get('campaign') else 'shared list (check it is attached)'))
        X['negative_conflicts'] = cf[:500]
        if cf: F.add('NEG-CONFLICT', 'Negative keywords block %d of your own keywords' % len({(c['campaign'], c['blocks_keyword']) for c in cf}), 'P1', .85, ['"%s" (%s) blocks "%s" in %s' % (c['negative'], c['negative_match'], c['blocks_keyword'], c['campaign']) for c in cf[:6]],
                     'Remove or narrow the negative, unless the block is deliberate routing between campaigns.', impact={'kind': 'upside', 'low': 0, 'high': 0}, check='GS02', table='negative_conflicts.csv')
        else: F.mark('GS02', 'pass', 'No negative blocks an active keyword (%d x %d compared)' % (len(negs), len(kws)))

    # --- keywords and Quality Score
    if kws:
        q = [r for r in kws if r.get('qs')]; c = sum(num(r, 'cost') for r in q)
        if c:
            w = sum(r['qs'] * num(r, 'cost') for r in q) / c; lowq = [r for r in q if r['qs'] <= 4 and not isb(r['keyword'])]; lc = sum(num(r, 'cost') for r in lowq); comp = Counter()
            for r in lowq:
                for k, n in (('qs_ctr', 'expected CTR'), ('qs_ad', 'ad relevance'), ('qs_lp', 'landing page')):
                    if 'BELOW' in (r.get(k) or '').upper(): comp[n] += num(r, 'cost')
            X['quality_score'] = dict(spend_weighted=w, share_of_cost_at_4_or_less=lc / c, weakest=comp.most_common())
            if lc / c > .2: F.add('QS-LOW', 'Low Quality Score is raising the price of clicks', 'P2', .75, ['%s of keyword spend sits on Quality Score 4 or less (spend-weighted average %.1f).' % (pct(lc / c), w)] + (['Biggest cause by spend: %s (%s).' % (comp.most_common(1)[0][0], M(comp.most_common(1)[0][1] * U))] if comp else []),
                                      'Fix the weakest component on the highest-spend keywords first. Score is a pointer to the problem, not a goal.', impact={'kind': 'upside', 'low': lc * U * .05, 'high': lc * U * .2}, check='GA03', effort='medium', trap='Only shows for exact matches of the keyword; ignore it on competitor terms.')
            else: F.mark('GA03', 'pass', 'Spend-weighted Quality Score %.1f; %s of spend at 4 or less' % (w, pct(lc / c)))
        kb, _ = bleeders([r for r in kws if not isb(r['keyword'])], ['campaign', 'keyword', 'match_type'], ctx, ITEM_PHI, und)
        X['keyword_losers'] = [{k: x[k] for k in ('campaign', 'keyword', 'match_type', 'cost', 'conversions', 'cpa', 'target', 'p_bad', 'excess')} for x in kb]
        if kb:
            sc = defaultdict(float)
            for x in kb: sc[x['campaign']] += x['excess']
            F.add('KW-LOSE', '%d keywords are clearly too expensive' % len(kb), 'P2', .9, ['%s [%s]: %s spent, %.1f conversions' % (x['keyword'], x['match_type'], M(x['cost'] * U), x['conversions']) for x in kb[:5]], 'Check what searches each one matches. Narrow the match type or pause; do not judge keywords missing from this list, they lack evidence.',
                  impact={'kind': 'waste', 'low': sum(x['excess_low'] for x in kb), 'high': sum(x['excess_high'] for x in kb)}, check='GS06', scope=sc, rollback='Re-enable the keyword.', table='keyword_losers.csv')
        else: F.mark('GS06', 'pass', 'No keyword is clearly above target once small samples are allowed for')

    # --- Performance Max channels
    ch = R('channels')
    if ch:
        sg = segment_scan(ch, 'network', ctx, phi, und, 'channel'); X['channels'] = sg
        bl = [s for s in sg or [] if s['p_above_target'] and s['p_above_target'] > .9 and not re.search('search|shopping', s['segment'].lower())]
        if bl:
            ex = sum(max(0, s['cost'] - s['conversions'] * target_for(s['conversions'], 0, ctx)) for s in bl) * U; tcst = sum(s['cost'] for s in sg)
            F.add('PMAX-CHAN', 'Performance Max spends on channels that do not pay back directly', 'P1', .8, ['%s: %s of PMax spend, CPA %s' % (s['segment'], pct(s['cost'] / tcst), M(s['cpa'])) for s in bl],
                  'Exclude junk placements and URLs, improve or remove weak video assets, or test a feed-only setup against the current one. If upper-funnel reach is wanted, buy it on purpose in Demand Gen with its own target.', impact={'kind': 'waste', 'low': 0, 'high': ex}, check='GP01', scope={(ch[0].get('campaign') or 'PMax'): ex * .5},
                  trap='Video and Display assist later searches. Confirm with new-customer data or a geo test before removing.', table='channels.csv')
        elif sg: F.mark('GP01', 'pass', 'No PMax channel outside Search/Shopping is clearly above target')

    # --- products
    pr = R('products')
    if pr and any(num(r, 'cost') for r in pr):
        k = 'product' if any(r.get('product') for r in pr) else 'product_title'; pb, _ = bleeders(pr, [k], ctx, ITEM_PHI, und); g = group(pr, [k]); pc = sum(x['cost'] for x in g); ttl = {r.get(k): r.get('product_title') for r in pr}
        X['product_losers'] = [dict(product=x[k], title=ttl.get(x[k]), cost_30d=x['cost'] * U, conversions=x['conversions'], value=x['conv_value'], roas=x['conv_value'] / x['cost'], sure=x['p_bad'], excess_30d=x['excess']) for x in pb]
        X['zero_conversion_tail_products'] = zero_tail(pr, [k], target_for(sum(x['conversions'] for x in g), sum(x['conv_value'] for x in g), ctx))
        z = [x for x in g if x['impressions'] == 0 or (x['impressions'] < 50 and x['clicks'] == 0)]; X['products_unseen'] = len(z)
        if pb:
            sc = defaultdict(float); cm = {r.get(k): r.get('campaign') for r in pr}
            for x in pb: sc[cm.get(x[k])] += x['excess']
            F.add('SKU-LOSE', '%d products burn budget without paying back' % len(pb), 'P1', .9, ['%s: %s spent per 30d, ROAS %.1f' % ((ttl.get(x[k]) or x[k]), M(x['cost'] * U), x['conv_value'] / x['cost']) for x in pb[:5]], 'Check price, stock and reviews against competitors first. If they cannot be fixed, move them to a low-priority group with a stricter target or exclude them.',
                  impact={'kind': 'waste', 'low': sum(x['excess_low'] for x in pb), 'high': sum(x['excess_high'] for x in pb)}, check='GP05', scope=sc, trap='Entry products can sell others: check what the basket contained, not only the clicked item.', rollback='Remove the exclusion.', table='product_losers.csv')
        if len(z) > .4 * len(g) and len(g) >= 20: F.add('SKU-UNSEEN', '%s of the catalogue is never shown' % pct(len(z) / len(g)), 'P2', .8, '%d of %d products got almost no impressions.' % (len(z), len(g)), 'Put them in a separate campaign with a modest budget and a looser target for 4-6 weeks, after fixing titles and disapprovals.', impact={'kind': 'upside', 'low': 0, 'high': 0}, check='GP05', result='warn', effort='medium')
        if not pb and len(z) <= .4 * len(g): F.mark('GP05', 'pass', 'No clear loss-making products and most of the catalogue is shown')

    # --- segments and change history
    X['segments'] = []
    for t in T['segment']:
        for dim in ('device', 'region', 'country', 'dow', 'hour', 'age', 'gender', 'location_type', 'placement', 'url'):
            if t.has(dim): X['segments'] += segment_scan(t.rows, dim, ctx, phi, und, dim) or []
    if X['segments']:
        hot = [s for s in X['segments'] if s['p_above_target'] and s['p_above_target'] > .95 and s['cost'] * U > .03 * sum(spend30.values())]
        if hot: F.add('SEG-HOT', 'Some segments cost well above target', 'P3', .7, ['%s = %s: %s, CPA %s (range %s to %s)' % (s['dimension'], s['segment'], M(s['cost'] * U), M(s['cpa']), M(s['cpa_low']), M(s['cpa_high'])) for s in sorted(hot, key=lambda s: -s['cost'])[:8]],
                      'Smart Bidding already prices device, hour and place. Act only on segments you know a business reason for (no delivery, no staff, broken mobile checkout).', impact={'kind': 'risk', 'low': 0, 'high': 0}, check='GT04', result='warn', table='segments.csv')
        else: F.mark('GT04', 'pass', 'No large device, region or time segment is clearly above target')
        ia = [s for s in X['segments'] if s['dimension'] == 'location_type' and 'INTEREST' in s['segment'].upper()]; lt = sum(s['cost'] for s in X['segments'] if s['dimension'] == 'location_type')
        if ia and lt and ia[0]['cost'] / lt > .05: F.add('GEO-INTEREST', 'Ads are paid for by people outside the target area', 'P2', .85, '%s of spend went to people only interested in the location, not in it.' % pct(ia[0]['cost'] / lt), 'Switch location option to "Presence" unless you sell to travellers or exporters.', impact={'kind': 'waste', 'low': 0, 'high': max(0, ia[0]['cost'] - ia[0]['conversions'] * (ctx['target_cpa'] or 0)) * U}, check='GT01', rollback='Switch the option back.')
    chg = R('changes')
    if chg:
        big = [r for r in chg if re.search(r'budget|target|bidding|roas|cpa|butce|hedef|teklif', fold(r.get('changed') or ''))]; pc = Counter(r.get('campaign') or '?' for r in big); busy = [(c, n) for c, n in pc.most_common() if n >= 5 and c != '?']
        X['changes'] = dict(total=len(chg), budget_or_bid=len(big), by_user=Counter(r.get('user') or '?' for r in chg).most_common(8), busiest=busy[:8])
        if busy: F.add('CHG-CHURN', 'Bids and budgets are changed too often to read results', 'P2', .75, ['%s: %d bid or budget changes in the exported period.' % b for b in busy[:5]], 'Limit each campaign to one bid or budget change per conversion cycle and write down the reason.', impact={'kind': 'risk', 'low': 0, 'high': 0}, check='GB05', result='warn')
        else: F.mark('GB05', 'pass', '%d bid/budget changes, none concentrated on one campaign' % len(big))

    out = args.out; os.makedirs(out, exist_ok=True)
    for o in neg_out: o.pop('_L', None)
    for name, rows in (('negatives', neg_out), ('campaigns', camp), ('harvest', X.get('harvest')), ('query_overlap', X.get('query_overlap')), ('keyword_losers', X.get('keyword_losers')), ('product_losers', X.get('product_losers')),
                       ('channels', X.get('channels')), ('segments', X.get('segments')), ('negative_conflicts', X.get('negative_conflicts'))):
        if rows: write_csv(os.path.join(out, name + '.csv'), rows, list(rows[0]))
    X['account'] = dict(cost_30d=total['cost'] * 30 / days, conversions_30d=total['conversions'] * 30 / days, cpa=total['cost'] / total['conversions'] if total['conversions'] else None, roas=total['conv_value'] / total['cost'] if total['cost'] else None)
    finish(F, ctx, args, tabs, X, spend30)

if __name__ == '__main__': main()
