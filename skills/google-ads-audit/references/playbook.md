# Google Ads playbook: from symptom to cause to fix

## Contents
1. CPA went up
2. Volume dropped
3. Performance Max
4. AI Max and broad match
5. Search terms with judgement
6. Shopping and feed
7. Subscriptions and apps
8. Budget and target moves
9. Fixes people get wrong

## 1. CPA went up

Start from `diagnosis` in findings.json. The biggest driver tells you which door to open.

**Mix first.** If `mix_share` is high, no campaign got worse; budget moved toward weaker ones. Look at who raised which budget. The fix is allocation.

**Conversion rate (CVR) fell**
- On one date, everywhere: site release, price, stock, checkout, consent banner, tag. Compare with store orders. If orders held steady, it is measurement.
- Slowly, everywhere: offer or competitor price. Check auction insights and prices of the top products.
- One campaign: query mix. Compare search terms between periods; look for AI Max or broad match widening.
- Mobile only: page or payment on phones.

**Cost per click or CPM rose**
- Rank-lost impression share up: competitors bid more, or Quality Score fell. Split by component.
- Budget-limited with a target looser than results, after 17 Aug 2026: expected behaviour. Reset the target.
- Brand CPC up: a competitor on your name, or your own PMax bidding on brand.

**Click rate (CTR) fell**
- More top-of-page AI answers and shopping units on informational queries: check which themes lost clicks. Impressions without clicks on "how to" queries are rarely worth chasing.
- New channel mix in PMax or Demand Gen: CTR falls although nothing got worse.

## 2. Volume dropped

Impression share separates demand from supply. Impressions down with stable share: fewer people searched (check Google Trends, season). Share down through budget: raise budget only if marginal CPA allows. Share down through rank: target too tight, or quality fell. After tightening a target, volume falls within days and recovers partly in one or two conversion cycles, so judge late.

## 3. Performance Max

Answer in this order:
1. **How much is brand?** Run `pmax_search_terms` with `--brand`. If brand is a large share, recompute PMax without it before discussing anything else.
2. **Which channels take the money?** channels.csv. Shopping carrying the results while video and Display take a third of spend is a common pattern.
3. **Which products?** product_losers.csv and the unseen share. PMax tends to concentrate on a few items.
4. **Is it adding or taking over?** When PMax was launched or raised, did total conversions rise, or did Search and Shopping fall by the same amount? Compare totals, not PMax alone.

Fix ladder, lightest first: brand exclusions, URL exclusions, negatives, better product groups, separate targets by margin, feed-only version, Standard Shopping test. Change one step per conversion cycle.

## 4. AI Max and broad match

Judge it on **added** results. Take queries tagged AI_MAX_* and remove those your keywords already covered in the period before. What is left is the real gain. Then look at CPA of that part only.

Works when: strong conversion data, clear pages, value-based goals. Fails when: thin data, many page types (blog, careers, support), regulated claims, or brands with ambiguous names. For a gaming brand, expect searches for free, cracked, APK and competing services; these are often relevant by theme and worthless by intent.

Controls, in order: URL exclusions, brand inclusions and exclusions, campaign-level negatives, text guidelines, then switching search term matching off for the failing ad groups.

## 5. Search terms with judgement

The script finds what fails statistically. You add meaning. Sort each theme into one of four:

| | Relevant to the product | Not relevant |
|---|---|---|
| **Fails** | Fix the page, price or offer; lower the bid. Do not block | Block |
| **Works** | Exact keyword, own ad, better page | Rare. Look before blocking: maybe you misjudge who buys |

Also scan for irrelevant terms the script did not flag because spend is small. If the meaning is plainly wrong, block on relevance. Typical Turkish families to scan: `ücretsiz, bedava, nasıl, nedir, iş ilanı, maaş, şikayet, iptal, müşteri hizmetleri, telefon numarası, ikinci el, hack, apk, indir, crack`. For existing-customer intents (`iptal`, `müşteri hizmetleri`, `giriş`), check that cheap "conversions" there are not logins or support visits.

Never write negatives without having seen a search terms report.

## 6. Shopping and feed

Order of impact: price against competitors, then titles, then images and ratings, then structure and bids. A product 15% above market price will not be rescued by bidding.

Titles: what people type first, then the feature that decides, then brand unless people search the brand. Compare the top 50 titles with the words in `harvest.csv` and the converting terms.

Group products by margin and role (hero, margin, clearance, new), not by catalogue tree. Different targets are the only reason to separate.

## 7. Subscriptions and apps

- Find out which event is optimised: install, account, trial or first payment. Moving one step closer to money usually lowers volume and improves quality. Do it only if the later event has enough volume (see GB03), or send it as a value instead.
- A trial is not a customer. Ask for trial-to-paid and month-2 retention **by campaign**. A campaign with cheap trials and poor retention is a loser that looks like a winner.
- Existing subscribers search the brand to log in. Exclude customer lists from brand and PMax, or conversions such as "sign in" flatter everything.
- Promotions pull conversions forward. Judge a promotion on the 4-6 weeks around it.

## 8. Budget and target moves

- One lever at a time per campaign: budget or target.
- Target steps of 10-15%, budget steps of 15-20%. Wait one full conversion cycle plus the lag.
- Lowering a target cuts volume first and improves CPA second.
- For a sales event or a tracking fault, use seasonality adjustments and data exclusions. They exist for this and keep the bidder from learning the wrong lesson.
- Every money move gets a number that would make you reverse it, written down before the change.

## 9. Fixes people get wrong

| Habit | Why it hurts | Instead |
|---|---|---|
| Pausing every keyword with no conversions | Cuts the long tail that jointly converts | Use the evidence threshold |
| Accepting recommendations to raise the optimisation score | The score rewards adoption, not profit | Judge each on margin |
| Bid adjustments by device or hour under Smart Bidding | Mostly ignored or double-counted | Leave them, except for business rules |
| Splitting campaigns for control | Starves the bidder | Split only on economics |
| Ad strength "Excellent" as a goal | Not tied to conversions | Test messages |
| Raising brand budget because its ROAS is best | Those people were already coming | Holdout test, then decide |
