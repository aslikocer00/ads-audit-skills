# Getting the data

The report goes as deep as the files allow. A campaign file alone gives totals and campaigns. An ad-level file gives everything down to the creative. Missing files only remove sections; nothing is guessed.

## Folder layout

```
veriler/
  google/   any number of files
  meta/
  tiktok/
```
File names do not matter. Files are recognised from their columns, in Turkish or English, as CSV, Excel or unchanged API JSON.

**Dates.** Best is a file with a day (or week) column that covers both periods. The script picks the last complete Monday-Sunday week and the week before by itself.

**No day column?** Download the same report twice and separate the periods by folder: `meta/bu_hafta/` and `meta/onceki_hafta/`. Any folder or file name containing "onceki" or "previous" counts as the earlier period. Say which dates they cover with `--donem-adi "14-20 Aralık 2026"`.

## Where it comes from

1. **A connector, API or the project's own analyst agents.** Use the read-only requests in `assets/`. Save each raw response to a file, unchanged. If an agent fetches the data, have it write the response to the file itself: retyping or summarising rows is where numbers go wrong. A plain JSON list of rows with the platform's own field names also works; add `"period": "current"` or `"period": "previous"` when there are no dates.
2. **Exports from the interface**, below.

Never call anything that writes to the account.

## What to export

### Google Ads
| File | Columns |
|---|---|
| Campaigns, segmented by **day**, last 8 weeks (required) | Campaign type, impressions, clicks, cost, conversions, conversion value, search impression share, lost IS (budget), lost IS (rank) |
| Ad groups; Ads; Asset groups, segmented by **week** | Same metrics; ad type, ad strength, headline |
| Assets of Performance Max, by week | Asset, asset type, same metrics |
| Search keywords; Search terms, by week | Match type, Quality Score |
| Devices, age, gender, locations, hours, landing pages, PMax channels | Cost and conversions |

### Meta Ads
| File | Columns |
|---|---|
| **Ad level, by day**, last 5 weeks (required) | Campaign, objective, ad set, ad, impressions, link clicks, landing page views, checkouts, purchases, purchase value, amount spent, 3-second plays, ThruPlays, 1-day view |
| Ad, ad set, campaign and account level **by week** | Reach, frequency. Daily reach cannot be added up |
| One file per breakdown, by week | Placement, age and gender, device, region, audience segment |

### TikTok Ads
| File | Columns |
|---|---|
| **Ad level, by day**, last 5 weeks (required) | Campaign, objective, ad group, ad, impressions, destination clicks, landing page views, conversions, cost, 2-second and 6-second views, VTA conversions |
| One file per breakdown | Placement, age, gender, operating system, reach and frequency |

## Creative pictures and texts (optional)

- Texts: Meta's `creative_texts` request, or any file with ad name (or ad id), headline and text and no numbers. They appear on the creative cards.
- Pictures: a folder of images named after the ad or its id, passed with `--gorseller klasor/`. They are embedded in the HTML.

## Traps the script handles, and you should know

- **Meta "Results" mixes events.** For traffic campaigns it counts clicks. With a "Result type" column only purchases, leads or registrations are counted, and a note says so. Without that column use the Purchases column: `--map conversions="Purchases"`.
- **Performance Max has no rows in the ads report.** Its creatives are in the asset report. Asset figures overlap and never add up to the campaign.
- **The same rows in two files** (a daily and a weekly export) are counted once.
- **Google weekly rows carry the Monday.** The current unfinished week is never used.
- If totals look 1,000 times too big or small, force the separator with `--decimal ,`.
