# The slide presentation (sunum)

A self-contained Turkish HTML deck: one slide per report the account manager exports. Every slide has a finding as its title, charts, and three blocks: **Veri ne diyor / Neyi kaçırıyoruz / Ne yapmalı**, plus the source file. It opens in any browser, moves with the arrow keys and prints to PDF with one slide per page.

It works for any account. Slides appear only for reports that exist in the folder, so ten exports give about ten slides.

## Make it

The deck needs exports in one folder per platform. `perf.py` and `deck.py` read the same files.

```
# 0. Optional: if the audit skill of the platform was run, give the same --out folder. The deck then uses its target and evidence rules.
python3 scripts/deck.py <folder> --platform google --target-cpa <n> --brand "<terms>" --rivals "<names>" --out audit_out --template
# 1. Fill in audit_out/sunum_yorum.json (next section)
python3 scripts/deck.py <folder> --platform google --target-cpa <n> --brand "<terms>" --rivals "<names>" --out audit_out
```
Use `--platform meta` or `tiktok` for the others, and the same options in both runs. Other options:

- `--days N` length of exports that have no day column (affects weekly conversion counts)
- `--last N` window for files with a day column, default 30. `--lag N` newest days to leave out
- `--currency TRY` when the headers do not say it
- `--funnel` adds an event and funnel section with a 30-60-90 day plan. Leave it off unless the person asks for event, conversion setup or funnel analysis. It needs a list of conversion events, and `--model abonelik|magaza|lead`

Check the printed column mapping before writing anything. If a report you expected has no slide, its columns were probably not recognised: rename the header or use `--map field="Header"`.

## Write it

`sunum_yorum.json` holds a drafted title and text for every slide. The draft only states the obvious, and its *miss* and *act* sentences are the same for every account. Your job is to turn it into this account's story. Set `"reviewed": true` on a slide only after you have done that.

| Field | Good | Weak |
|---|---|---|
| `title` | The finding with one or two numbers: "Ana sayfa harcamanın %39'unu alıyor; oyun sayfaları yarı maliyete satıyor" | "Açılış sayfaları" or a list of shares |
| `says` | Two to four short sentences that compare: best, worst, how much money is behind each, and the exception | Repeating the title |
| `miss` | What this report cannot show, or the other explanation that fits: a mix effect, brand demand, a missing column | "Daha fazla veri gerekir" |
| `act` | One or two steps naming the campaign, page or ad, with the amount or the test length | "Optimize edin" |

Then write `summary` (one-sentence verdict, 3-5 good things, 3-5 risks) and `recs` (3-8 actions, most urgent first, `when` = Hemen / Bu hafta / Bu ay). Trim `missing` to what would really change a decision.

Rules that keep it credible:

- **Say "kesin" only for green and red.** Amber means "looks expensive, thin evidence" and grey means no conclusion.
- **Cheap brand and retargeting campaigns are not wins to scale.** Those people were already coming.
- **Do not claim what the report cannot see.** No customer list in an audience report does not prove customers are not excluded.
- **Read the slides against each other.** An ad you scale on one slide must not be one you close on another.
- **Drop slides that say nothing** with `"include": false`. Twelve sharp slides beat twenty.
- **Numbers are checked.** A number that is not in the slide's own data stops the build. If it comes from the client or another file, add a line to `sources` saying where it is from.
- Plain Turkish, "siz" form, no unexplained abbreviations. Number suffixes (%54'ünü, 198'den) are corrected for you.

Finally open `sunum.html` and look at every slide. Give it to the person as a file. It holds account data, so do not publish it anywhere unless they ask.

## Which export gives which slide

Every file: CSV or Excel, any language. Cost **and** conversions in the same file is what makes a slide useful; impressions alone only show where ads appeared.

### Google Ads
| Slide | Report | Columns beyond cost and conversions |
|---|---|---|
| Campaign types, campaigns, spend against cost | Campaigns | Campaign type, status |
| Trend | Campaigns, segmented by day, 60+ days | Day |
| Ad groups | Ad groups | Campaign, status |
| Keywords | Search keywords | Match type, status |
| Search terms | Search terms | Match type or source |
| Ads | Ads | Ad type, status, campaign, ad group |
| Landing pages | Landing pages | Clicks |
| Assets | Asset report, or App asset report | Asset, asset type |
| Audiences | Audiences | Targeting setting |
| Auction | Auction insights | All rate columns |
| Age and gender | Report editor: age, gender | |
| Devices, regions | Devices; Locations | |
| Day and hour | Report editor: day of week, hour | Impressions |
| Optimization score | Campaigns | Optimization score |
| Performance Max channels | Channel performance | |
| Placements | Where ads showed (PMax, App, Display) | Placement type, impressions |

### Meta Ads
| Slide | Report |
|---|---|
| Trend, ad sets, ads, wear, video, ideas, click-to-sale, attribution | Ad level, by day, 60+ days: impressions, link clicks, landing page views, checkouts, results, 3-second plays, ThruPlay, 1-day view |
| New and existing customers | Breakdown by audience segment |
| Frequency | Ad set level without days: reach, frequency |
| Placements, age and gender, devices, regions, hours | One export per breakdown |
| Landing pages | Breakdown or list by website URL |

### TikTok Ads
| Slide | Report |
|---|---|
| Trend, ad groups, videos, wear, watching, ideas, click-to-sale, attribution | Ad level, by day, 60+ days: impressions, destination clicks, landing page views, conversions, 2 and 6-second views, views at 100%, VTA conversions |
| Identity | By ad type or identity: Spark Ads against own account |
| Placements, age and gender, operating system, regions, hours | One export per breakdown |
| GMV Max | Comes from the TikTok audit skill, `audit.py --gmvmax --shop` |

The wear slide, and a broken step in click-to-sale, need `findings.json` from the audit skill in the same `--out` folder.
