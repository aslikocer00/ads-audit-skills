"""social - analyses shared by the Meta and TikTok audits (creative-led, delivery-automated platforms)."""
import os, re, sys
from collections import Counter, defaultdict
from datetime import timedelta
from statistics import median
from adlib import *

SUM = ('impressions', 'clicks', 'link_clicks', 'cost', 'conversions', 'conv_value', 'lpv', 'atc', 'ic', 'plays', 'v2s', 'v3s', 'v6s', 'thruplay', 'p25', 'p50', 'p75', 'p100', 'view_conv', 'click_conv', 'engage_conv')

def kind(t):
    h = t.has
    if h('change_time') or h('changed'): return 'changes'
    for s in ('customer_type', 'age', 'gender', 'placement', 'platform', 'device', 'country', 'region', 'hour', 'dow'):
        if h(s, 'cost') and not (h('date') and h('ad')): return 'segment'
    if h('date', 'cost') and h('ad'): return 'ads_daily'
    if h('date', 'cost') and h('adgroup'): return 'adsets_daily'
    if h('date', 'cost'): return 'campaign_daily'
    if h('ad', 'cost'): return 'ads_total'
    if h('adgroup', 'cost') and h('frequency'): return 'adsets_total'
    if h('adgroup') and (h('budget') or h('status')): return 'settings'
    if h('adgroup', 'cost') or h('campaign', 'cost'): return 'adsets_total'
    return 'unknown'

VERSION = re.compile(r'^(v\d+|\d+|copy|kopya|kopyasi|copie|new|yeni|final|test|ver\d*|\d{1,2}(ocak|subat|mart|nisan|mayis|haziran|temmuz|agustos|eylul|ekim|kasim|aralik)|q\d)$')
def name_tokens(n): return [w for w in re.split(r'[^a-z0-9%]+', fold(n)) if w]
def concept(n): return ' '.join(w for w in name_tokens(n) if not VERSION.match(w)) or fold(n)

def run(cfg, args, tabs):
    T = defaultdict(list)
    for t in tabs: t.kind = kind(t); T[t.kind].append(t)
    C = cfg['checks']; R = lambda k: [r for t in T[k] for r in t.rows]
    ctx = dict(chk_reconcile=C['reconcile'], chk_tracking=C['tracking'], chk_diag=C['diag'], cur=args.currency or next((t.currency for t in tabs if t.currency), ''))
    level = next((k for k in ('ads_daily', 'adsets_daily', 'campaign_daily') if T[k]), None)
    if not level: sys.exit('Need a report broken down by day, ideally by ad (date, campaign, ad set, ad, impressions, link clicks, spend, purchases, value). Files seen: ' + ', '.join('%s=%s' % (os.path.basename(t.path), t.kind) for t in tabs))
    daily = R(level); has = set().union(*[t.cols for t in T[level]]); click = 'link_clicks' if 'link_clicks' in has else 'clicks'; ctx['click_metric'] = click; ctx['level'] = level
    lag = args.lag_days if args.lag_days is not None else cfg['lag']; ctx['lag'], ctx['lag_source'] = lag, 'given' if args.lag_days is not None else 'default'
    ds = sorted({r['date'] for r in daily}); end = ds[-1] - timedelta(days=lag); start = max(ds[0], end - timedelta(days=59))
    F = Findings(cfg['platform'], ctx); a0 = defaultdict(lambda: [0, 0, 0, 0])
    for r in daily:
        if r['date'] <= end: a = a0[r['date']]; a[0] += num(r, 'cost'); a[1] += num(r, 'conversions'); a[2] += num(r, click); a[3] += num(r, 'conv_value')
    if len(a0) < 7: sys.exit('Fewer than 7 mature days once %d recent days are left out; export a longer range.' % lag)
    silent = tracking_breaks(F, [(d, a0[d][2], a0[d][1]) for d in sorted(a0)], dispersion([(a0[d][0], a0[d][1]) for d in sorted(a0)]) or 1.5, ctx, 'Account')
    daily = [r for r in daily if r['date'] not in silent]; mature = [r for r in daily if start <= r['date'] <= end]; days = len({r['date'] for r in mature}); X = {}
    ctx['range'] = '%s to %s (%d mature days%s)' % (start, end, days, ', %d silent-tracking days left out' % len(silent) if silent else '')
    acc = {d: v for d, v in a0.items() if d not in silent}; total = tot(mature, SUM); set_targets(ctx, args, total)
    aphi = dispersion([(acc[d][0], acc[d][1]) for d in sorted(acc)]) or 1.5; ctx['phi'] = aphi; cur = ctx['cur']; M = lambda v: money(v, cur); U = 30 / days
    if ctx.get('target_assumed'): F.mark(C['economics'], 'fail', 'No target or margin supplied, so profitability cannot be judged')
    byc = defaultdict(lambda: defaultdict(lambda: [0, 0]))
    for r in mature: x = byc[r.get('campaign')][r['date']]; x[0] += num(r, 'cost'); x[1] += num(r, 'conversions')
    spend30 = {c: sum(x[0] for x in v.values()) * U for c, v in byc.items()}; T0 = target_for(total['conversions'], total['conv_value'], ctx) if ctx['target_cpa'] or ctx['target_roas'] else None
    X['reconciliation'] = reconcile(F, acc, load_backend(args), ctx, cfg['platform'])
    X['account'] = dict(cost_30d=total['cost'] * U, conversions_30d=total['conversions'] * U, cpa=total['cost'] / total['conversions'] if total['conversions'] else None, roas=total['conv_value'] / total['cost'] if total['cost'] else None,
                        cpm=total['cost'] / total['impressions'] * 1000 if total['impressions'] else None, ctr=total[click] / total['impressions'] if total['impressions'] else None, cvr=total['conversions'] / total[click] if total[click] else None)

    # --- attribution mix
    att = {k: total[k] for k in ('click_conv', 'engage_conv', 'view_conv') if k in has}
    if total['view_conv'] and total['conversions']:
        s = total['view_conv'] / max(total['conversions'], sum(att.values())); X['attribution'] = dict(att, view_share=s)
        if s > cfg['view_share']: F.add('ATT-VIEW', 'Much of the reported result is people who only saw the ad', 'P1', .85, '%s of conversions are view-through (no click).' % pct(s),
              'Judge campaigns on click-based results plus an incrementality test (conversion lift or geo holdout), not on the default total. Compare campaigns only under the same setting.', impact={'kind': 'risk', 'low': 0, 'high': 0}, check=C['attribution'], result='warn', trap='High view-through share is typical for retargeting and strong brands, where those people would often have bought anyway.')
        else: F.mark(C['attribution'], 'pass', 'View-through is %s of reported conversions' % pct(s))

    # --- after the click
    if 'lpv' in has and total['link_clicks'] and total['lpv']:
        q = total['lpv'] / total['link_clicks']; X['lpv_per_click'] = q
        if q < .7: F.add('LP-LOSS', '%s of paid clicks never reach the page' % pct(1 - q), 'P1', .85, '{:,.0f} link clicks produced {:,.0f} landing page views ({}).'.format(total['link_clicks'], total['lpv'], pct(q)),
              'Test the page on a mid-range phone over 4G, inside the in-app browser. Check load time, redirects and whether the pixel fires late or waits for consent.', impact={'kind': 'waste', 'low': 0, 'high': total['cost'] * U * (.8 - q) * .5}, check=C['lpv'], verify='Page views per click above 80%.', effort='medium', trap='If the pixel waits for cookie consent, the loss is in measurement, not in visitors.')
        else: F.mark(C['lpv'], 'pass', '%s of link clicks reach the page' % pct(q))
    sp = split_periods(daily, lag)
    if sp:
        c1, c0, n, _, _ = sp; seg = lambda rows: {g['campaign']: (g['cost'], g['conversions']) for g in group(rows, ['campaign'])}; a, b = tot(c0, SUM), tot(c1, SUM)
        X['diagnosis'] = diagnose(F, b, a, seg(c1), seg(c0), n, ctx, aphi, click)
        steps = [s for s in (click, 'lpv', 'atc', 'ic', 'conversions') if (s in has or s == click) and total[s]]; fn = []
        for u, v in zip(steps, steps[1:]):
            if a[u] and b[u]: fn.append(dict(step='%s -> %s' % (u, v), before=a[v] / a[u], after=b[v] / b[u], change=(b[v] / b[u]) / (a[v] / a[u]) - 1 if a[v] else None, p=rate_ratio_p(b[v], b[u], a[v], a[u], max(1.5, aphi))))
        X['funnel'] = fn; brk = [f for f in fn if f['change'] is not None and f['change'] < -.15 and f['p'] < .02]
        if brk:
            w = min(brk, key=lambda f: f['change']); F.add('FUN-BREAK', 'One funnel step got clearly worse: ' + w['step'], 'P1', .85, '%s fell from %s to %s (%+.0f%%, %s). Other steps are listed in the analysis.' % (w['step'], pct(w['before'], 1), pct(w['after'], 1), w['change'] * 100, 'p<0.001' if w['p'] < .001 else 'p=%.3f' % w['p']),
                  'Look for what changed on the site at that step: price, shipping cost, stock, form fields, payment provider, page version.', impact={'kind': 'upside', 'low': 0, 'high': b['cost'] * 30 / n * -w['change'] * .5}, check=C['funnel'], effort='medium', trap='If two neighbouring steps move in opposite directions, an event was redefined or is firing twice.')
        elif fn: F.mark(C['funnel'], 'pass', 'No funnel step worsened significantly between periods')

    # --- learning volume
    wk = [r for r in daily if end - timedelta(days=6) <= r['date'] <= end]
    if level != 'campaign_daily':
        g = [x for x in group(wk, ['campaign', 'adgroup']) if x['cost'] > 0]; low = [x for x in g if x['conversions'] < cfg['learn_n']]; s = sum(x['cost'] for x in g); wc = sum(x['conversions'] for x in g); feed = max(1, int(wc // cfg['learn_n']))
        X['learning'] = dict(ad_sets=len(g), below=len(low), share_of_spend_below=sum(x['cost'] for x in low) / s if s else 0, weekly_conversions=wc, ad_sets_you_can_feed=feed, threshold=cfg['learn_n'])
        sb = X['learning']['share_of_spend_below']
        # second condition: far too many sets, even if one large set just clears the bar this week
        if s and (sb > .5 and len(g) > feed + 1 or sb > .3 and len(g) >= 3 * feed):
            F.add('LRN-THIN', 'Too many %ss for the number of conversions' % cfg['unit'], 'P1' if len(g) >= 2 * feed + 2 else 'P2', .8, ['%d %ss share %.0f conversions a week; %d of them (%s of spend) got fewer than %d.' % (len(g), cfg['unit'], wc, len(low), pct(X['learning']['share_of_spend_below']), cfg['learn_n']),
                  'That volume properly feeds about %d. %s' % (feed, cfg['learn_note'])], 'Merge %ss that share country, goal and offer until about %d remain. Move the proven ads over with their post IDs so likes and comments stay.' % (cfg['unit'], feed),
                  impact={'kind': 'upside', 'low': s * 30 / 7 * .02, 'high': s * 30 / 7 * .12}, check=C['learning'], effort='medium', trap='Keep separate: different countries, margins, or a protected test budget.', rollback='Re-enable the paused %ss.' % cfg['unit'])
        else: F.mark(C['learning'], 'pass' if s and X['learning']['share_of_spend_below'] < .3 else 'warn', '%d %ss, %.0f conversions a week, %s of spend below %d each' % (len(g), cfg['unit'], wc, pct(X['learning']['share_of_spend_below']), cfg['learn_n']))
    st = [r for r in R('settings') if r.get('budget')]
    if st and T0:
        im = [r for r in st if r['budget'] * 7 / T0 < cfg['learn_n'] * .5]; X['budget_math'] = dict(checked=len(st), cannot_reach=len(im))
        if len(im) > len(st) / 2: F.add('BUD-SMALL', 'Budgets are too small to ever collect enough conversions', 'P2', .8, '%d of %d %ss have a weekly budget that buys fewer than %d conversions at the target CPA.' % (len(im), len(st), cfg['unit'], cfg['learn_n'] // 2),
              'Fewer, larger %ss, or optimise for an earlier event with proven correlation to sales.' % cfg['unit'], impact={'kind': 'risk', 'low': 0, 'high': 0}, check=C['fragment'], result='warn')
        else: F.mark(C['fragment'], 'pass', 'Most budgets can buy enough conversions per week at target')

    # --- losers, at the highest level that explains them
    camp = []
    if T0:
        cb, sh = bleeders(mature, ['campaign'], ctx, aphi, days); badc = {x['campaign'] for x in cb}
        for x in sorted(group(mature, ['campaign']), key=lambda x: -x['cost']):
            t = target_for(x['conversions'], x['conv_value'], ctx); el = elasticity([(d, s, q) for d, (s, q) in byc[x['campaign']].items()]); cpa = x['cost'] / x['conversions'] if x['conversions'] else None
            camp.append(dict(campaign=x['campaign'], harvests_existing_demand=captive(x['campaign']), cost_30d=x['cost'] * U, conv_30d=x['conversions'] * U, cpa=cpa, roas=x['conv_value'] / x['cost'] if x['cost'] else None, allowed_cpa=t, p_worse_than_target=sh.p_cpa_above(x['cost'], x['conversions'], t), elasticity=el and el['b'], elasticity_low=el and el['lo'], elasticity_high=el and el['hi'], marginal_cpa=cpa / min(1, el['b']) if el and cpa and el['b'] > .15 else None))
        if cb: F.add('CMP-LOSE', '%d campaign%s cost clearly more than allowed' % (len(cb), 's' if len(cb) > 1 else ''), 'P1', sum(x['p_bad'] for x in cb) / len(cb), ['%s: %s per 30d, CPA %s vs %s allowed (%.0f%% sure it is at least 25%% worse).' % (x['campaign'], M(x['cost'] * U), M(x['cpa']), M(x['target']), min(99, x['p_bad'] * 100)) for x in cb[:6]],
                     'Check creative, offer and tracking for this campaign first. If those are sound, cut its budget by 20-30% and move it to campaigns with proven headroom.', impact={'kind': 'waste', 'low': sum(x['excess_low'] for x in cb), 'high': sum(x['excess_high'] for x in cb)}, check=C['losers'], scope={x['campaign']: x['excess'] for x in cb}, rollback='Restore the budget.', table='campaigns.csv',
                     trap='Prospecting is supposed to look worse than retargeting. Compare on new customers before cutting it.')
        if level != 'campaign_daily':
            k = ['campaign', 'adgroup', 'ad'] if level == 'ads_daily' else ['campaign', 'adgroup']; lb, _ = bleeders(mature, k, ctx, ITEM_PHI, days); recent = {tuple(x[y] for y in k) for x in group([r for r in mature if r['date'] > end - timedelta(days=7)], k) if x['cost'] > 0}
            lb = [x for x in lb if tuple(x[y] for y in k) in recent]; X['losers'] = [{y: x[y] for y in k + ['cost', 'conversions', 'cpa', 'target', 'p_bad', 'excess']} for x in lb]
            if lb:
                sc = defaultdict(float)
                for x in lb: sc[x['campaign']] += x['excess']
                F.add('AD-LOSE', '%d live %s%s clearly too expensive' % (len(lb), 'ad' if level == 'ads_daily' else cfg['unit'], ' is' if len(lb) == 1 else 's are'), 'P1', .9, ['%s: %s spent, %.0f conversions, CPA %s (%.0f%% sure)' % (x[k[-1]], M(x['cost']), x['conversions'], M(x['cpa']), min(99, x['p_bad'] * 100)) for x in lb[:6]],
                      'Turn these off once replacements are ready, so the budget does not pile onto the rest. Leave every other ad alone: the data does not yet prove they are bad.' + ''.join(' Exception: "%s" carries %s of spend. Do not switch it off in one go; launch replacements beside it and move the budget over in steps as they prove themselves.' % (x[k[-1]], pct(x['cost'] / total['cost'])) for x in lb if x['cost'] > .25 * total['cost']), impact={'kind': 'waste', 'low': sum(x['excess_low'] for x in lb), 'high': sum(x['excess_high'] for x in lb)}, check=C['losers'], scope=sc, rollback='Turn the ad back on.', table='losers.csv', trap='An expensive ad can still feed cheaper retargeting. If total results drop after switching off, turn it back on.')
        if not cb and not X.get('losers'): F.mark(C['losers'], 'pass', 'No campaign or ad is above target with 90% certainty')
        mg = sorted([c for c in camp if c['marginal_cpa'] and c['elasticity_high'] - c['elasticity_low'] < 1.2], key=lambda c: c['marginal_cpa'] / c['allowed_cpa'])
        to = [c for c in mg if not c['harvests_existing_demand']]; mg = [to[0]] + [c for c in mg if c is not to[0]] if to else mg
        if to and len(mg) >= 2 and mg[-1]['marginal_cpa'] / mg[-1]['allowed_cpa'] > 1.3 and mg[0]['marginal_cpa'] / mg[0]['allowed_cpa'] < .9:
            a, b = mg[0], mg[-1]; mv = min(b['cost_30d'] * .2, a['cost_30d'] * .3); F.add('BUD-SHIFT', 'The next unit of budget is worth more elsewhere', 'P2', .6, ['%s: average CPA %s, last units about %s each.' % (b['campaign'], M(b['cpa']), M(b['marginal_cpa'])), '%s: last units about %s each.' % (a['campaign'], M(a['marginal_cpa']))],
                  'Move about %s per 30d from the first to the second as a two-week test.' % M(mv), impact={'kind': 'upside', 'low': 0, 'high': (mv / a['marginal_cpa'] - mv / b['marginal_cpa']) * b['allowed_cpa']}, check=C['marginal'], result='warn', trap='Based on natural spend swings, which overstate what extra budget buys.', rollback='Move the budget back.', table='campaigns.csv')
    X['campaigns'] = camp

    # --- creative portfolio
    diag = []; elements = []
    if level == 'ads_daily':
        ads = [x for x in group(mature, ['ad'], SUM) if x['cost'] > 0]; S = sum(x['cost'] for x in ads); ads.sort(key=lambda x: -x['cost']); eff = 1 / sum((x['cost'] / S) ** 2 for x in ads); first = {}
        for r in R('ads_daily'):
            if num(r, 'cost') > 0 and (r['ad'] not in first or r['date'] < first[r['ad']]): first[r['ad']] = r['date']
        t0 = min(first.values()); wks = max(1, (end - t0).days - 6) / 7; new = [a for a, d in first.items() if t0 + timedelta(days=7) <= d <= end]; age = sum(((end - first[x['ad']]).days) * x['cost'] for x in ads) / S; con = Counter(concept(x['ad']) for x in ads); cc = Counter()
        for x in ads: cc[concept(x['ad'])] += x['cost']
        ash = Shrink([(x['cost'], x['conversions']) for x in ads], ITEM_PHI); X['creative'] = pf = dict(ads_with_spend=len(ads), top_ad_share=ads[0]['cost'] / S, top3_share=sum(x['cost'] for x in ads[:3]) / S, effective_ads=eff, distinct_concepts=len(con), top_concept_share=cc.most_common(1)[0][1] / S, new_ads_per_week=len(new) / wks, spend_weighted_age_days=age)
        def concentration(tired_names):
            top = ads[0]['ad']; spent = top in tired_names or any(x.get('ad') == top for x in X.get('losers') or [])
            if not (pf['top_ad_share'] > .4 or eff < 3 and len(ads) >= 6): return F.mark(C['concentration'], 'pass', 'Top ad %s of spend, effectively %.1f ads' % (pct(pf['top_ad_share']), eff))
            F.add('CR-CONC', 'Results hang on very few ads', 'P1' if pf['top_ad_share'] > .5 else 'P2', .9, '"%s" takes %s of spend; the top 3 take %s. In effect the account runs %.1f ads.' % (ads[0]['ad'], pct(pf['top_ad_share']), pct(pf['top3_share']), eff), ('This ad is past its best but still carries the account. Build its successors first: 3-5 ads on the same selling point with new people, openings and formats, plus 2 on a new selling point. Then move its budget over in steps.' if spent else 'Do not touch the winner. Build 3-5 new ads on the same selling point with different people, openings and formats, plus 2 on a new selling point, and launch them beside it.'), impact={'kind': 'risk', 'low': 0, 'high': 0}, check=C['concentration'], effort='medium', result='warn')
        if len(ads) >= 8 and len(con) / len(ads) < .4: F.add('CR-SAME', 'Many ads, few ideas', 'P2', .65, '%d ads come from only %d ideas judging by their names; one idea takes %s of spend.' % (len(ads), len(con), pct(pf['top_concept_share'])), 'Brief different reasons to buy, not new colours or crops of the same ad. Similar ads are treated as one by the delivery system.', impact={'kind': 'risk', 'low': 0, 'high': 0}, check=C['diversity'], result='warn', effort='medium', trap='Based on ad names. Look at the actual ads before saying this to the client.')
        judged = [a for a in new if (x := next((y for y in ads if y['ad'] == a), None)) and T0 and x['cost'] >= 2 * T0]; hits = [a for a in judged for x in ads if x['ad'] == a and ash.p_cpa_above(x['cost'], x['conversions'], T0) < .4]; pf.update(new_ads_judged=len(judged), new_ads_that_won=len(hits), hit_rate=len(hits) / len(judged) if judged else None)
        need = max(1, round(S * U / 30 * 7 * cfg['test_share'] / (3 * T0))) if T0 else None; pf['tests_per_week_budget_allows'] = need
        if need and pf['new_ads_per_week'] < .5 * min(need, 12): F.add('CR-PACE', 'New ads arrive too slowly', 'P2', .7, '%.1f new ads a week; the spend-weighted age of what runs is %.0f days. This budget can properly test about %d a week.' % (pf['new_ads_per_week'], age, min(need, 12)), 'Set a weekly production slot for about %d new ads. Each needs roughly 3x target CPA in spend for a fair read.' % min(need, 12), impact={'kind': 'risk', 'low': 0, 'high': 0}, check=C['cadence'], result='warn', effort='high')
        elif need: F.mark(C['cadence'], 'pass', '%.1f new ads a week against room for about %d' % (pf['new_ads_per_week'], min(need, 12)))

        # fatigue: each ad's click-rate trend compared with the rest of the account on the same days
        by = defaultdict(list); allc = defaultdict(lambda: [0, 0])
        for r in mature: by[r['ad']].append(r); allc[r['date']][0] += num(r, 'impressions'); allc[r['date']][1] += num(r, click)
        fat = []
        for x in ads:
            if x['cost'] < .02 * S and (not T0 or x['cost'] < 3 * T0): continue
            dd = defaultdict(lambda: [0, 0])
            for r in by[x['ad']]:
                if r['date'] > end - timedelta(days=28): dd[r['date']][0] += num(r, 'impressions'); dd[r['date']][1] += num(r, click)
            if len(dd) < 10 or sum(v[1] for v in dd.values()) < 80: continue
            own = trend([((d - start).days, *v) for d, v in sorted(dd.items())]); oth = trend([((d - start).days, allc[d][0] - v[0], allc[d][1] - v[1]) for d, v in sorted(dd.items()) if allc[d][0] > v[0]])
            if not own: continue
            sl, se = own; osl, ose = oth or (0, 0); span = max(dd) - min(dd); rel = sl - osl; z = rel / (se ** 2 + ose ** 2) ** .5; drop = math.exp(rel * span.days) - 1; last = tot([r for r in by[x['ad']] if r['date'] > end - timedelta(days=7)])
            fat.append(dict(ad=x['ad'], cost=x['cost'], share=x['cost'] / S, ctr_change_vs_account=drop, z=z, half_life_days=math.log(2) / -rel if rel < 0 else None, days_live=(end - first[x['ad']]).days, cpa_last7=last['cost'] / last['conversions'] if last['conversions'] else None, cpa_all=x['cost'] / x['conversions'] if x['conversions'] else None, tired=z < -2.6 and drop < -.2))
        X['fatigue'] = fat; tired = [f for f in fat if f['tired']]; concentration({f['ad'] for f in tired})
        if tired:
            sf = sum(f['share'] for f in tired); hl = [f['half_life_days'] for f in tired]
            F.add('CR-FATIGUE', '%d ad%s carrying %s of spend %s wearing out' % (len(tired), 's' if len(tired) > 1 else '', pct(sf), 'are' if len(tired) > 1 else 'is'), 'P1' if sf > .25 else 'P2', .88, ['%s: click rate %+.0f%% against the rest of the account, halving about every %.0f days.' % (f['ad'], f['ctr_change_vs_account'] * 100, f['half_life_days']) for f in sorted(tired, key=lambda f: -f['cost'])[:6]], 'Have replacements live before these hit half their peak. Keep the selling point, change the opening, the person and the format. Do not edit the running ad; add new ones beside it.',
                  impact={'kind': 'upside', 'low': 0, 'high': sum(f['cost'] * U * min(.3, -f['ctr_change_vs_account'] / 2) for f in tired)}, check=C['fatigue'], effort='medium', trap='Already corrected for account-wide swings (season, auction). A changed audience or placement mix for one ad can still imitate wear.', table='fatigue.csv')
        elif fat: F.mark(C['fatigue'], 'pass', '%d ads tested, none declining faster than the rest of the account' % len(fat))

        # where each ad loses people
        hook = next((h for h in cfg['hook'] if h in has), None); hold = next((h for h in ('thruplay', 'p75', 'p100', 'p50') if h in has and h != hook), None)
        vid = [x for x in ads if hook and x[hook] > 0 and x['impressions'] > 1000]
        if len(vid) >= 4:
            rt = lambda x: (x[hook] / x['impressions'], x[hold] / x[hook] if hold else None, x[click] / x['impressions'], x['conversions'] / x[click] if x[click] else 0); md = [median([v for v in col if v is not None]) if any(v is not None for v in col) else None for col in zip(*map(rt, vid))]
            for x in vid:
                h, o, c, v = rt(x); lo = lambda a, i: a is not None and md[i] and a < .75 * md[i]; ev = x['conversions'] / ITEM_PHI >= 3 or T0 and x['cost'] > 4 * T0
                why = ('Opening is weak: same body, new first 2 seconds' if lo(h, 0) and not lo(o, 1) else 'Opening promises something the video does not deliver: rewrite seconds 3-10' if lo(o, 1) and not lo(h, 0) else 'Opening and body both weak: drop the idea' if lo(h, 0) and lo(o, 1) else
                       'People watch but do not click: clearer offer and call to action' if lo(c, 2) else 'People click but do not buy: page does not match the ad, or wrong audience' if lo(v, 3) and ev else 'No clear weak point')
                diag.append(dict(ad=x['ad'], cost=x['cost'], hook_rate=h, hold_rate=o, click_rate=c, conversion_rate=v, cpa=x['cost'] / x['conversions'] if x['conversions'] else None, reading=why))
            X['creative_medians'] = dict(hook_metric=hook, hook=md[0], hold_metric=hold, hold=md[1], click_rate=md[2], conversion_rate=md[3]); wk_ = Counter(); 
            for d in diag: wk_[d['reading']] += d['cost']
            wk_.pop('No clear weak point', None); s = sum(wk_.values()) / sum(d['cost'] for d in diag)
            if wk_ and s > .3: F.add('CR-WEAK', 'Videos lose people at an identifiable point', 'P2', .7, ['%s (%s of video spend)' % (k, pct(v / sum(d['cost'] for d in diag))) for k, v in wk_.most_common(3)], 'Use creative_diagnosis.csv as the brief: it names the part to remake for each ad.', impact={'kind': 'upside', 'low': 0, 'high': 0}, check=C['hook'], result='warn', effort='medium', table='creative_diagnosis.csv', trap='Compared with this account\'s own median, not an industry figure.')
            else: F.mark(C['hook'], 'pass', 'Most video spend shows no single weak point')

        # which naming elements go with cheaper results
        if T0:
            tk = {x['ad']: set(name_tokens(x['ad'])) for x in ads}; df = Counter(w for s in tk.values() for w in s)
            same = defaultdict(list)
            for w in df: same[frozenset(a for a, s in tk.items() if w in s)].append(w)      # names that always appear together count as one element
            for ws in same.values():
                w, n = ws[0], df[ws[0]]
                ws = [z for z in ws if len(z) >= 2 and not z.isdigit() and not VERSION.match(z)]
                if n < 3 or n > .8 * len(ads) or not ws: continue
                A, B = tot([x for x in ads if w in tk[x['ad']]]), tot([x for x in ads if w not in tk[x['ad']]])
                if A['cost'] < 4 * T0 or B['cost'] < 4 * T0 or not B['conversions']: continue
                p = rate_ratio_p(A['conversions'], A['cost'], B['conversions'], B['cost'], 2.5); elements.append(dict(element=' + '.join(sorted(ws)), ads=n, cost=A['cost'], cpa=A['cost'] / A['conversions'] if A['conversions'] else None, cpa_without=B['cost'] / B['conversions'], efficiency_vs_rest=(A['conversions'] / A['cost']) / (B['conversions'] / B['cost']) - 1, p=p))
            elements.sort(key=lambda e: e['p']); m = len(elements); sig = [e for i, e in enumerate(elements) if e['p'] <= .1 * (i + 1) / m]
            if sig: F.add('CR-ELEM', 'Some creative elements go with better or worse results', 'P3', .65, ['"%s" (%d ads): %+.0f%% conversions per unit of spend against ads without it' % (e['element'], e['ads'], e['efficiency_vs_rest'] * 100) for e in sig[:6]], 'Turn the strongest into a proper test: same ad with and without the element.', impact={'kind': 'upside', 'low': 0, 'high': 0}, check=C['elements'], result='warn', table='creative_elements.csv', trap='Correlation: the element may just sit on a better offer or season.')
            X['winners'] = [dict(ad=x['ad'], cost=x['cost'], conversions=x['conversions'], cpa=x['cost'] / x['conversions'], sure_beats_target=1 - ash.p_cpa_above(x['cost'], x['conversions'], T0)) for x in ads if x['conversions'] and ash.p_cpa_above(x['cost'], x['conversions'], T0) < .1]

    # --- segments
    X['segments'] = []
    for t in T['segment']:
        for dim in ('customer_type', 'age', 'gender', 'platform', 'placement', 'device', 'country', 'region', 'hour'):
            if t.has(dim): X['segments'] += segment_scan(t.rows, dim, ctx, max(aphi, 1.3), 30, dim) or []
    ex = [s for s in X['segments'] if s['dimension'] == 'customer_type']; te = sum(s['cost'] for s in ex)
    if te:
        e = sum(s['cost'] for s in ex if re.search(r'exist|return|mevcut|geri donen', fold(s['segment']))) / te; X['existing_customer_share'] = e
        if e > .25: F.add('AUD-EXIST', '%s of spend goes to people who already bought' % pct(e), 'P1', .85, 'They convert cheaply and flatter the averages, but many would buy again without an ad.', 'Upload a fresh customer list, define existing customers in account settings, and cap or exclude them in prospecting. Report cost per new customer.', impact={'kind': 'risk', 'low': 0, 'high': 0}, check=C['existing'], trap='Fine for consumables where reminding customers is the plan.')
        else: F.mark(C['existing'], 'pass', '%s of spend reaches existing customers' % pct(e))
    if X['segments']: F.mark(C['segments'], 'pass', '%d segments compared; descriptive only, see segments.csv' % len(X['segments']))
    fr = [r for r in R('adsets_total') if r.get('frequency')]
    if fr:
        s = sum(num(r, 'cost') for r in fr); hot = [r for r in fr if r['frequency'] > cfg['freq']]; hs = sum(num(r, 'cost') for r in hot) / s if s else 0; X['frequency'] = dict(spend_weighted=sum(r['frequency'] * num(r, 'cost') for r in fr) / s if s else None, share_above=hs, line=cfg['freq'])
        F.mark(C['frequency'], 'warn' if hs > .3 else 'pass', '%s of spend is in %ss with frequency above %.0f in the exported period' % (pct(hs), cfg['unit'], cfg['freq']))
    chg = R('changes')
    if chg:
        big = Counter(r.get('adgroup') or r.get('campaign') or r.get('ad') or '?' for r in chg if re.search(r'budget|bid|audience|targeting|creative|optimi|butce|teklif|hedef|kitle', fold((r.get('changed') or '') + ' ' + (r.get('change_type') or '')))); X['changes'] = big.most_common(15)
        if sum(n for _, n in big.most_common(5)) >= 15: F.add('CHG-CHURN', 'Constant edits keep restarting the learning phase', 'P2', .7, ['%s: %d significant edits in the exported period' % b for b in big.most_common(5)], 'Batch edits into one weekly slot and duplicate instead of editing when testing.', impact={'kind': 'risk', 'low': 0, 'high': 0}, check=C['churn'], result='warn')
        else: F.mark(C['churn'], 'pass', 'Edit frequency looks reasonable')
    return F, ctx, X, spend30, dict(campaigns=camp, losers=X.get('losers'), fatigue=X.get('fatigue'), creative_diagnosis=diag, creative_elements=elements, winners=X.get('winners'), segments=X.get('segments')), T, acc

def save(F, ctx, args, tabs, X, spend30, tables):
    os.makedirs(args.out, exist_ok=True)
    for n, rows in tables.items():
        if rows: write_csv(os.path.join(args.out, n + '.csv'), rows, list(rows[0]))
    finish(F, ctx, args, tabs, X, spend30)
