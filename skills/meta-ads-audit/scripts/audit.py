#!/usr/bin/env python3
"""Meta Ads (Facebook + Instagram) quantitative audit. Read-only: takes exports, writes findings, never touches the account.

  python3 audit.py exports/ --target-cpa 250 --backend orders.csv --out audit_out
  python3 audit.py ads_by_day.csv age.csv placement.csv --target-roas 3 --lag-days 3

Best input: ad level, broken down by day, last 60-90 days (see references/data-access.md).
"""
import argparse, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from adlib import common_args, load_all
from social import run, save

CFG = dict(platform='Meta Ads', unit='ad set', lag=3, learn_n=50, learn_note='Meta says an ad set settles after about 50 results in the week after its last significant edit.', view_share=.3, freq=4, test_share=.2,
           hook=('v3s', 'v2s', 'plays'),
           checks=dict(tracking='MM03', reconcile='MM04', attribution='MM05', lpv='MM07', diag='MD07', learning='MD01', fragment='MD02', churn='MD03', losers='MD05', marginal='MD06', existing='MD08', segments='MD10', frequency='MD09',
                       concentration='MC01', fatigue='MC02', diversity='MC03', hook='MC04', cadence='MC05', elements='MC12', funnel='MF01', economics='MF03'))

def main():
    args = common_args(argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)).parse_args()
    tabs = load_all(args); F, ctx, X, spend30, tables, T, acc = run(CFG, args, tabs); save(F, ctx, args, tabs, X, spend30, tables)

if __name__ == '__main__': main()
