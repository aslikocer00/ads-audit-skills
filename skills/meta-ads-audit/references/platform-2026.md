# Meta Ads: what changed, and what it does to an audit

Checked 23 December 2026. **Official** = read on Meta's own page or in its SDK. **Reported** = several trade sources agree and cite Meta, whose own page needs a login. Re-open the source before giving a client a date.

## Changes that alter how you read the numbers

| Date | Change | What it means in an audit | Status |
|---|---|---|---|
| 3 Mar 2026 | Click-through attribution counts **link clicks only**. Conversions after a like, share, save or similar moved to a separate "engage-through" window of 1 day | Click-based results before and after this date are not comparable. A "drop" in spring 2026 with steady store orders is this change | Reported (Meta: business.meta.com/news/click-attribution, login needed) |
| 12 Jan 2026 | 7-day and 28-day view windows left the Insights API | Old dashboards lost conversions overnight. 1-day view remains | Reported |
| 2025-2026 | Similar ads are treated as one creative when the system chooses what to show (Andromeda retrieval) | Ten crops of one ad are one chance, not ten. Diversity of ideas beats number of files. Meta publishes no required number of ads | Reported |
| 2025-2026 | Advantage+ is the default setup for sales, leads and app campaigns; most targeting inputs are suggestions | Auditing interests in detail wastes time. Audit customer exclusions, countries, age limits, creative and signals | Reported |
| 19 May 2026 | Old Advantage+ shopping and app campaigns can no longer be created or edited through the API | Automation that manages them has stopped working | Reported |

## Learning phase

Meta says an ad set usually leaves learning after about 50 results in the week following its last significant edit. "Learning limited" means it is not expected to get there. It is not a penalty. (Meta Business Help, quoted by several sources in Dec 2026.)

## Attribution windows you will see

- `7d_click`: link clicks since March 2026.
- `1d_ev`: engaged view or engage-through within a day.
- `1d_view`: saw the ad, did not click.
- `incrementality`: Meta's model of conversions that would not have happened anyway. The window exists in the official SDK; not every account returns data. Prefer it over click windows for deciding budgets, and confirm with a lift test.

## Location fees billed on top of spend

Since 1 July 2026, by where the ad is shown (reported; Meta help 1238737454289085):

| Türkiye | Austria | France | Italy | Spain | United Kingdom |
|---|---|---|---|---|---|
| 5% | 5% | 3% | 3% | 3% | 2% |

Google announced a lower Türkiye rate for 2027. Check whether Meta follows. Pass the rate to `economics.py --fee`.

## API versions

SDK v27.0 is current (official). Reported: v24.0 has expired, v25.0 runs until 23 Feb 2027. Placement changes from v26.0 reached all versions on 27 Oct 2026, and the separate Instagram Explore placement is gone.

## Useful fields many people do not know

The official v27 SDK lists `creative_diversity_score`, `creative_diversity_label`, `creative_fatigue_summary` and `creative_fatigued_ads` in Insights, and `learning_stage_info` and `low_creative_reach` on ad sets. Availability differs by account. If they return data, compare them with fatigue.csv; if they disagree, look at the ads.
