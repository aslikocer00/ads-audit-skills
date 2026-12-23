# Getting the data

Everything here is read-only. Never ask for, store or print passwords, tokens or full account numbers.

## Option A: an API agent or MCP server is available

Use the requests in `assets/insights-queries.json` (field names were checked against Meta's official SDK v27) and save each response unchanged as `.json`. `audit.py` reads the `actions` arrays itself and takes **one** purchase type, never the sum: Meta lists the same purchase as `omni_purchase`, `purchase` and `offsite_conversion.fb_pixel_purchase`, and adding them triples the result. Do not retype or summarise rows by hand.

If an existing agent returns only campaign totals, ask it for `ads_daily` first: ad level, one row per ad per day, 60-90 days. Nearly every creative finding depends on it. Then `adset_settings`, `adsets_28d`, `placements`, `age_gender`.

If a response was cut off, page through it. Totals from a truncated file are wrong.

## Option B: export from Ads Manager

Any language, CSV or Excel. Ads tab, last 60-90 days, **Breakdown > Time > Day**, columns:

Campaign name, Ad set name, Ad name, Impressions, Link clicks, Landing page views, Adds to cart, Checkouts initiated, Purchases, Purchases conversion value, Amount spent, 3-second video plays, ThruPlays.

Turn on **Compare attribution settings** for 7-day click and 1-day view.

Extra files, each without the day breakdown:
- Breakdown by audience segment (new, engaged, existing), age, gender, placement, country.
- Ad sets, last 28 days: Reach, Frequency, Amount spent, Budget, Delivery.

For subscriptions or leads replace Purchases with the event that matters and pass `--map conversions="Exact header"`.

## Things only the interface shows

Ask for screenshots of: Events Manager (event match quality, deduplication, diagnostics) for the purchase event; Experiments; Account quality; the audience segment settings.

## Store or CRM truth

One row per day: date, orders, net revenue, new customers if known. Orders from **all** channels.

## Extra breakdowns for the presentation

Age and gender, devices, regions, hours, landing pages and the rest are optional for the audit and useful for slides. `references/sunum.md` lists which export makes which slide. Use the same date range for all of them.

## Running

```
python3 scripts/audit.py <folder> --target-cpa 250 --backend orders.csv --out audit_out
```
- `--lag-days N`: recent days to leave out, default 3. Use 7 for slow purchases or trials.
- `--target-roas 3`, or `--margin .4 --aov 900` when there is no target.
- `--decimal ,` if totals are off by a factor of 1,000.

Minimum useful input: ads by day for 14+ days. Wear needs 10+ days per ad, elasticity 28+.
