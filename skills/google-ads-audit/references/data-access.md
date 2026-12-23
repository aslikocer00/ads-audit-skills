# Getting the data

Everything here is read-only. Never ask for, store or print passwords, tokens or full account numbers.

## Option A: an API agent or MCP server is available

Run the queries in `assets/queries.gaql` (field names were checked against the official SDK for API v25 and v26) and save each response unchanged as `.json` or `.jsonl` in one folder. `audit.py` reads Google's nested JSON, including search-stream chunks, and converts micros itself. Do not retype or summarise rows into a table by hand: that is where errors come from.

If an existing agent returns only campaign totals, ask it for these three first:
1. `campaigns_daily`, 60-90 days (backbone, required)
2. `search_terms`, last 30 days
3. `campaign_settings`

Then `conversions_by_action`, `conversion_lag`, `conversion_actions`, `keywords`, `pmax_channels`, `products`, `change_history` (30 days at most).

If a response was cut off, say so: totals from a truncated file are wrong. Page through it instead.

## Option B: exports from the interface

Any language, CSV or Excel, 1.234,56 or 1,234.56. Name files as you like.

| Report | Where | Must include |
|---|---|---|
| Campaigns by day | Campaigns > Segment > Day | Impr., Clicks, Cost, Conversions, Conv. value, Search impr. share, Search lost IS (budget), Search lost IS (rank) |
| Search terms | Insights and reports > Search terms, last 30 days | Campaign, Match type, Clicks, Cost, Conversions, Conv. value |
| Keywords | Keywords, last 30 days | Campaign, Match type, Quality Score and its three parts, Cost, Conversions |
| Campaign settings | Campaigns, no segment | Bid strategy type, Target CPA or ROAS, Budget |
| Conversions by action | Report editor | Day, Conversion action, Conversions |
| PMax channels | Channel performance on the campaign | Channel, Cost, Conversions, Conv. value |
| Products | Products, last 30 days | Item ID, Title, Campaign, Impr., Clicks, Cost, Conversions, Conv. value |
| Change history | Change history > Download | Date & time, User, Campaign, Changes |
| Negative keywords | Keywords > Negative | Campaign, Keyword, Match type |

## Store or CRM truth

One row per day: date, orders, net revenue, and new customers if known. Orders from **all** channels, not just Google. This one file is worth more than any other extra.

## Extra breakdowns for the presentation

Age and gender, devices, regions, hours, landing pages and the rest are optional for the audit and useful for slides. `references/sunum.md` lists which export makes which slide. Use the same date range for all of them.

## Running

```
python3 scripts/audit.py <folder> --target-cpa 250 --brand "marka,marka adi,yanlis yazim" --backend orders.csv --out audit_out
```
- `--days N`: length of undated exports (search terms, keywords, products). Default 30.
- `--lag-days N`: otherwise measured from the lag report, else 7.
- `--target-roas 4` for shops with real values. `--margin .4 --aov 900` when there is no target.
- `--map conversions="Header"` if the wrong column was picked.
- `--decimal ,` if totals are off by a factor of 1,000.

Minimum useful input: campaigns by day for 14+ days after the lag. 60 days gives trends, 90 gives elasticity.
