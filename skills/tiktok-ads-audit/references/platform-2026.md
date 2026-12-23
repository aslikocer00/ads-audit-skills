# TikTok Ads: how it counts, and what changed

Checked 23 December 2026. **Official** = read on TikTok's own help pages or in its SDK. **Reported** = trade press or another project citing TikTok. Re-open the source before giving a client a date.

## How TikTok counts

| Rule | Detail | What it means in an audit | Status |
|---|---|---|---|
| Learning phase | Swings usually begin to settle after about 25 results or 7 days. Avoid pausing, edits that restart it, and unreasonable budgets or numbers of creatives | Do not judge an ad group in its first week | Official: ads.tiktok.com/help/article/learning-phase |
| Default attribution, web | 7-day click, 1-day view, event count **Every** | One buyer with two orders counts twice, and a page reload that refires the event does too. For subscriptions and leads consider "Once" | Official: ads.tiktok.com/help/article/attribution-settings-at-the-ad-group-level |
| Default attribution, app | 7-day click, 7-day engaged view, 1-day view | Higher numbers than your measurement partner: expected | Official, same page |
| Default attribution, offline | 28-day click, 1-day view | | Official, same page |
| Engaged view | Watched more than 6 seconds without clicking | Exists for app campaigns | Official |
| GMV Max | **All paid and organic orders** for the chosen products count as GMV Max while it runs. LIVE GMV Max takes every order during the live, even from other shops | Its ROI is not an ad return. Compare total shop sales instead | Official: ads.tiktok.com/resources/help/article/about-attribution-for-gmv-max |
| GMV Max window | 1 day, against 7 days in the older shop ads | Old and new ROI cannot be compared | Official |

## GMV Max mechanics

- The only campaign type for TikTok Shop ads since July 2025 (official).
- **ROI protection** gives ad credit when ROI ends below 90% of target. Among the conditions: more than 20 orders a day. Pausing or deleting the campaign loses that day. Max delivery is not covered (official: about-roi-protection-for-gmv-max-campaigns). If the owner never checked for credits, that is free money to look for.
- Low budget use usually means the ROI target is too high, says TikTok's optimisation guide. ROI above 120% of target with the full budget spent means organic sales inflate it, and the guide suggests raising the budget (official).
- Announced October 2026: affiliate commission, coupons and referral fees will count in its ROI (reported). When that switches on, reported ROI falls with no change in business. Note the date.

## Changes and deadlines

| Date | Change | Do | Status |
|---|---|---|---|
| 1 Jan 2027 | Old manual flow can no longer create or copy non-search sales, app or lead campaigns **through the API**; tools must use the upgraded Smart+ endpoints | Ask every tool vendor | Reported, citing a banner in TikTok's API documentation |
| Oct 2026 | Smart+ for search ads, Smart+ Creative Selection, in-app checkout and others announced, mostly without dates or markets | Do not recommend until you see it in the account | Reported |
| Nov 2026 | Attribution analytics > Performance comparison shows results under different windows | Use it to size view-through credit | Official |

## Traps in the API

- `total_complete_payment_rate` is the **value** of purchases, not a rate. `complete_payment` is the count.
- `conversion` follows each ad group's optimised event, so a sum across ad groups mixes events.

## Fees

No official TikTok fee table was found for Türkiye. Read the invoice and add what it shows.
