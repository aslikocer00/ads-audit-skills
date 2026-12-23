# Getting the data

Everything here is read-only. Never ask for, store or print passwords, tokens or full account numbers.

## Option A: an API agent or MCP server is available

Use the requests in `assets/report-queries.json` (metric names come from TikTok's official SDK) and save each response unchanged as `.json`. `audit.py` reads the dimensions and metrics itself. Do not retype or summarise rows by hand.

If an existing agent returns only campaign totals, ask it for `ads_daily` first: `AUCTION_AD` level, dimensions `ad_id` and `stat_time_day`, 60-90 days. Nearly every creative finding depends on it.

Two traps: `total_complete_payment_rate` is money, not a rate. `conversion` means whatever each ad group optimises for; use `complete_payment` or your subscription event when ad groups differ.

If a response was cut off, page through it. Totals from a truncated file are wrong.

## Option B: export from Ads Manager

Any language, CSV or Excel. Custom report, ad level, dimension **By day**, last 60-90 days, columns:

Campaign name, Ad group name, Ad name, Impressions, Clicks (destination), Landing page views, Add to cart, Initiate checkout, the purchase or sign-up event, its total value, Cost, Video views, 2-second and 6-second video views, Video views at 50% and 100%, view-through conversions.

Extra files without the day dimension: placement, age, gender, country.

For subscriptions or leads pass `--map conversions="Exact header"`.

## TikTok Shop

- GMV Max by day: Date, Cost, Gross revenue, Orders, and budget and ROI target if shown.
- **Total** shop sales by day from Seller Center, every source together. Without this file the added sales cannot be estimated.

## Things only the interface shows

Ask for screenshots of: Events Manager diagnostics and match quality, attribution settings of one ad group, Attribution analytics > Performance comparison.

## Store or CRM truth

One row per day: date, orders, net revenue, new customers if known. Orders from **all** channels.

## Extra breakdowns for the presentation

Age and gender, devices, regions, hours, landing pages and the rest are optional for the audit and useful for slides. `references/sunum.md` lists which export makes which slide. Use the same date range for all of them.

## Running

```
python3 scripts/audit.py <folder> --target-cpa 250 --backend orders.csv --out audit_out
python3 scripts/audit.py <folder> --target-roas 3 --margin .35 --gmvmax gmvmax.csv --shop shop_total.csv --roi-target 5
```
- `--lag-days N`: recent days to leave out, default 3. Use 7 for trials.
- `--decimal ,` if totals are off by a factor of 1,000.

Minimum useful input: ads by day for 14+ days. Wear needs 10+ days per ad, elasticity and GMV Max estimates 28+.
