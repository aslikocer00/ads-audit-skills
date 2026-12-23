# Meta Ads playbook: from symptom to cause to fix

## Contents
1. CPA went up
2. Structure
3. Winners and scaling
4. Breakdowns and why they mislead
5. Retargeting and existing customers
6. Leads
7. Subscriptions and apps
8. Is it adding sales?
9. Fixes people get wrong

## 1. CPA went up

Start from `diagnosis` and `funnel` in findings.json.

**First rule out measurement.** Compare with store orders for the same days. Orders steady and Meta down: attribution change, consent banner, or server events. Orders down too: real.

**Price (CPM) up**
- Whole account, near a sales season: normal. Compare results per spend with the same weeks last year, in ratios.
- One campaign with rising frequency and flat reach: audience too small or creative appeals to few. New ideas or wider countries and ages, not more budget.
- After adding cost caps or excluding placements: you bought a narrower auction.

**Click rate (CTR) down**
- One or two ads: wear. See fatigue.csv.
- All ads: season or a weak new batch that took spend. Check launch dates.

**Conversion rate (CVR) down**
- The funnel table names the step. Click to page view: speed or pixel. Page view to cart: price, stock, page. Cart to checkout: delivery cost. Checkout to purchase: payment.
- Only new ads: they attract the wrong people. Cheap clicks with poor conversion usually come from curiosity openings.

## 2. Structure

Default that needs a reason to break: one prospecting campaign per country and goal, few ad sets, all good ads together, plus a small protected test campaign. Reasons to split: different margin, different country, legal category, or a budget someone else owns.

`ad_sets_you_can_feed` is weekly conversions divided by the learning threshold. Going from 9 ad sets to 3 is typical. Merge by moving ads with their post IDs so comments and likes stay.

If even one ad set cannot reach the volume, choose the deepest event that gets 50 a week **and** predicts sales. Check that by comparing its ratio to sales across campaigns. If the ratio varies a lot, the event is a poor substitute.

## 3. Winners and scaling

- `winners.csv` lists ads that beat the target with 90% certainty. They can take more money through a higher campaign budget; you do not need to duplicate them.
- Raise 15-20% at a time and wait 3-4 days. Watch the cost of the **added** conversions: (new spend - old spend) / (new conversions - old conversions). When that passes target, stop.
- An ad that wins with little spend may simply be shown to the easiest people. Expect its CPA to rise as it scales.
- When winners run out, scale is a creative problem, not a budget problem.

## 4. Breakdowns and why they mislead

Average CPA by age, gender or placement is not what an extra unit of budget would cost there. The system buys the cheap opportunities in each segment first, so an expensive-looking placement often keeps the total down. Cutting it moves money to places that were about to become more expensive. This is known as the breakdown effect.

Act on a breakdown only for reasons outside the auction: you do not deliver there, the product is unsuitable for that age, or a lift test says so. The age and placement tables are for understanding, not for cutting.

## 5. Retargeting and existing customers

- High ROAS in retargeting mostly measures people who had already decided. Test by pausing it for two weeks in part of the country, or with a lift test.
- Existing customers in "prospecting" flatter it. Upload a fresh list, define them in account settings, and read cost per **new** customer.
- Advantage+ does its own retargeting inside broad campaigns, so a separate retargeting campaign often buys the same people twice.

## 6. Leads

Cost per lead is the wrong bar. Use cost per qualified lead, by campaign and form. Add one or two questions that take a little effort, call within the hour, and send qualified status back through the Conversions API so the system learns who is good. Cheap leads that nobody reaches are the most common waste in lead accounts.

## 7. Subscriptions and apps

- Know whether the optimised event is trial, account or payment. Ask for trial-to-paid and month-2 retention by campaign and by creative idea. Discount-led ads often bring the worst retention.
- Send the first real payment back as its own event with its value. If volume allows, optimise for it.
- For gaming and streaming: ads showing the actual experience on the buyer's own device tend to attract people who stay. Check that ads state device and connection requirements, since disappointed trials cancel.
- Exclude current subscribers with a list refreshed at least weekly.

## 8. Is it adding sales?

Order of proof, best first:
1. Conversion lift test or geo holdout.
2. Incremental attribution in Ads Manager, if the account has it.
3. Spend changes against total new customers over 8+ weeks.
4. Click-based attribution.
5. Default attribution including views.

If the account spends seriously and has nothing above level 4, recommend a test as an action, with length and region. State the rule in advance: what result changes the budget, and by how much.

## 9. Fixes people get wrong

| Habit | Why it hurts | Instead |
|---|---|---|
| Turning ads off after a bad day | Daily results are mostly noise | Use losers.csv |
| Editing the winning ad | Restarts learning and can lose the winner | Add the new version beside it |
| Stacking interests | Usually narrows delivery at higher cost | Broad, with customer exclusions |
| Cutting the "expensive" placement | Breakdown effect | Leave it unless there is a business reason |
| Duplicating ad sets to scale | Splits conversions, competes with itself | Raise the budget |
| 30 variations of one idea | The system sees one ad | Five ideas |
| Copying a competitor's long-running ad | You see how long it ran, not whether it paid | Take the idea, test it yourself |
