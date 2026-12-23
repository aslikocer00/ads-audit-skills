# TikTok Ads playbook: from symptom to cause to fix

## Contents
1. CPA went up
2. Spend stopped or never started
3. Structure and Smart+
4. "TikTok does not convert"
5. TikTok Shop and GMV Max
6. Subscriptions and apps
7. Scaling
8. Fixes people get wrong

## 1. CPA went up

Start from `diagnosis` and `funnel` in findings.json, and compare with store orders on the same days.

- **CTR down on the main video:** wear. The most frequent cause on TikTok. Check fatigue.csv, then the launch dates of new videos.
- **CPM up across the account:** season, or a narrowed audience after an edit. Check the change log.
- **CVR down, same videos:** page, price, stock or tracking. Test inside the app.
- **CVR down, new videos:** they bring curious people, not buyers. Compare first sentences.
- **After a budget jump or pause:** learning restarted. Wait a week before deciding.

## 2. Spend stopped or never started

Check in this order: rejected ads, expired creator authorisation, balance or payment, cost cap below real CPA, audience too small, too many ads sharing a small budget, and for GMV Max an ROI target above what the shop reaches. A cap that blocks delivery looks like bad creative; raise the cap 20-30% for two days to tell the two apart, and write down the limit first.

## 3. Structure and Smart+

Default: one prospecting campaign per country and goal with few ad groups, plus a test campaign with its own budget. Smart+ is a sound default when the event is right and videos are plentiful. Read its asset report, since the campaign average hides that one video does the work.

Run manual and Smart+ side by side only as a planned test with split audiences. Otherwise they bid for the same people and neither result can be read.

Automated audience and creative choices do not fix a weak event. If Smart+ optimises for page views, it will find people who view pages.

## 4. "TikTok does not convert"

Before accepting this, separate three cases:
1. **It creates demand others collect.** Signs: brand searches, direct visits and total new customers rise with TikTok spend; post-purchase survey names TikTok more often than click data does. Test by switching off one region for three weeks.
2. **It reaches the wrong people.** Signs: good click rate, very low cart rate, much lower than other channels on the same page.
3. **It is measured badly.** Signs: clicks far above landing page views, `ttclid` lost, no Events API.

The opposite error is as common: view-through credit makes it look better than it is. Check `view_share`. The region test settles both.

## 5. TikTok Shop and GMV Max

1. **Never read its ROI as ad return.** It includes organic orders. With `--gmvmax` and `--shop`, the script estimates how total shop sales move with spend; `incremental_roi` is that number.
2. Break-even ROI = 1 / contribution margin after commission, affiliate share, coupons, shipping and returns. Example: 30% left means 3.3.
3. Compare `incremental_roi` with break-even, not with the target.
4. If spend barely varies, the estimate is impossible. Run a holdout: remove a comparable product group from GMV Max for two weeks and compare total sales of both groups with the weeks before.
5. Then tune: target too high shows as unused budget; target too low shows as spend growing faster than total shop sales.
6. Ask for ROI protection credits.

## 6. Subscriptions and apps

- Use event count "Once" for sign-ups, or repeat events inflate results.
- Track install, sign-up, trial and payment as separate events. Judge videos on **paid** subscribers after the trial ends, not on trials. That takes a cohort: trials started in week X, paid by week X + trial length.
- In-app browsers break logins. If sign-up needs Google or Apple login, test it on both phone systems.
- Young audiences bring cheap trials and weak payment. Compare trial-to-paid by age before celebrating low CPA. Do not target minors with paid subscriptions, and check local rules.
- For gaming: show the real device, real delay and real library. Overpromising is paid back in cancellations.

## 7. Scaling

- Scale by adding winners, then budget. Raise 20% at most per step and wait 3 days.
- Watch the cost of added conversions: (new spend - old spend) / (new conversions - old conversions).
- When a video wins, order five versions the same day: its half-life has already started.
- Extra budget without extra videos shortens the life of the ones you have.

## 8. Fixes people get wrong

| Habit | Why it hurts | Instead |
|---|---|---|
| Reusing Instagram ads with a logo opening | Skipped in the first second | Rebuild the first 3 seconds |
| Pausing at night or on weekends by hand | Restarts learning | Budget or schedule set once |
| Judging after two days | Results are still arriving | Wait out the lag and learning |
| Killing videos on click rate alone | Some low-click videos sell | Use losers.csv |
| Interest stacking | The video already selects the audience | Broad, with customer exclusions |
| Chasing trends with the brand's voice | Looks late and costs trust | Own recurring format |
