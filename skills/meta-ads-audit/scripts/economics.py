#!/usr/bin/env python3
"""What can you afford to pay per conversion? Run this before judging any campaign.

  Shop:          economics.py shop --aov 1200 --margin 0.40 --returns 0.12 --repeat-value 300 --fee 0.05
  Subscription:  economics.py subscription --arpu 199 --margin 0.60 --churn 0.09 --trial-to-paid 0.45 --payback-months 6 --fee 0.05
  Leads:         economics.py leads --deal-value 50000 --margin 0.35 --lead-to-sale 0.04 --fee 0.05

--fee is the platform surcharge billed on top of ad spend. --profit-share is the part of margin you keep as profit (default 0 = break-even).
"""
import argparse, json
def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); sp = ap.add_subparsers(dest='mode', required=True)
    def base(p): p.add_argument('--margin', type=float, required=True, help='contribution margin before ads, 0-1'); p.add_argument('--fee', type=float, default=0); p.add_argument('--profit-share', type=float, default=0); p.add_argument('--incrementality', type=float, default=1, help='share of reported conversions that ads really caused, 0-1'); return p
    s = base(sp.add_parser('shop')); s.add_argument('--aov', type=float, required=True); s.add_argument('--returns', type=float, default=0); s.add_argument('--repeat-value', type=float, default=0, help='extra revenue per new customer within the payback window')
    b = base(sp.add_parser('subscription')); b.add_argument('--arpu', type=float, required=True, help='monthly revenue per subscriber, net of VAT'); b.add_argument('--churn', type=float, required=True, help='monthly churn, 0-1'); b.add_argument('--trial-to-paid', type=float, default=1); b.add_argument('--payback-months', type=float, default=6)
    l = base(sp.add_parser('leads')); l.add_argument('--deal-value', type=float, required=True); l.add_argument('--lead-to-sale', type=float, required=True)
    a = ap.parse_args(); o = {}
    if not 0 < a.margin <= 1: ap.error('--margin must be between 0 and 1')
    if a.mode == 'shop': rev = a.aov * (1 - a.returns) + a.repeat_value; o['revenue_counted'] = rev; per = rev * a.margin; unit = 'order from a new customer'
    elif a.mode == 'subscription':
        if not 0 < a.churn <= 1: ap.error('--churn must be between 0 and 1')
        k = 1 - a.churn; n = a.payback_months; paid = (1 - k ** n) / a.churn; o.update(paid_months_in_window=round(paid, 2), lifetime_months=round(1 / a.churn, 1), value_per_paid_subscriber=round(a.arpu * paid, 2)); per = a.arpu * paid * a.margin; o['allowed_cost_per_paid_subscriber'] = round(per * (1 - a.profit_share) * a.incrementality / (1 + a.fee), 2); per *= a.trial_to_paid; rev = a.arpu * paid * a.trial_to_paid; unit = 'trial or sign-up'
    else: rev = a.deal_value * a.lead_to_sale; per = rev * a.margin; unit = 'lead'
    cpa = per * (1 - a.profit_share) * a.incrementality / (1 + a.fee); o.update(unit=unit, allowed_cpa=round(cpa, 2), allowed_roas=round(rev / cpa, 2) if cpa else None, basis='break-even' if not a.profit_share else 'keeps %.0f%% of margin as profit' % (a.profit_share * 100))
    print(json.dumps(o, indent=1)); print('\nUse: --target-cpa %.2f' % cpa)
if __name__ == '__main__': main()
