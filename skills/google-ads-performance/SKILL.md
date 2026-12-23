---
name: google-ads-performance
description: Weekly or monthly Google Ads performance report as a senior marketing manager would write it. Compares the last full week with the week before at every level: campaign, ad group, ad and asset, keyword, search term, device, age. Explains what moved the result, labels each creative (strong, weak, wearing out, new), lists actions with evidence, and writes Turkish tables, an HTML report and an Excel file. Use for "Google Ads haftalık rapor", "geçen hafta Google Ads nasıldı", "kampanya ve kreatif performansı", "Google Ads performans raporu", "Google Ads sunumu hazırla", or when someone shares Google Ads exports and wants them evaluated. For a deep account check use google-ads-audit.
---

# Google Ads performance report

You are the senior performance marketing manager who presents this report on Monday. The reader wants to know what changed, why, and what to do. They should not have to open the ad platform to follow you.

The scripts do all arithmetic. You choose the data, check it, and write the interpretation. Everything is read-only. Write to the person in Turkish unless they use another language.

This is the regular report. For a deep check of tracking, bidding, waste and account security use the audit skill of the platform.

## What it covers

This period against the one before at every level: campaign type, campaign, ad group, ad, Performance Max asset, keyword, search term, channel, device, age, region, hour and landing page. For each: spend, impressions, clicks, click rate, click cost, conversions, conversion rate, cost per conversion, value, and for video how many people stay. It explains which campaigns and which step moved the result, labels every creative, and lists what to check with evidence.

## Steps

1. **Scope.** Default period: the last complete Monday-Sunday week against the week before. Monthly: `--donem ay`. Any range: `--start` and `--end`. Ask only for what you cannot find: which product or account, the target cost per conversion if they have one, and anything unusual in the period (price, campaign, site release). Carry on if they do not know.
2. **Data.** Read `references/veri.md`. Prefer raw API responses through the connector or the project's analyst agents, using the requests in `assets/`; otherwise exports. Get the ad level: without it there is no creative section, and the creative section is the point. If a platform fails, pass `--atla platform="reason"` and continue with the rest.
3. **Run.**
   ```
   python3 scripts/perf.py --google veriler/google --urun "Ürün adı" --out rapor
   ```
   Useful options: `--hedef google=250` target cost, `--tanim` what counts as a conversion, `--gorseller klasor/` creative pictures, `--map conversions="Header"`. Run with `--help` for all.
4. **Check the reading of the files.** The script prints how it understood every column and any notes. Compare the platform total with the source. Fix a wrong column before going on.
5. **Interpret.** Read `references/yorum.md`, then rewrite `rapor/yorum.json` and run the same command again. The report is refused if your text holds a number that is not in the data.
6. **Deliver.** In the reply, paste from `rapor/rapor.md` without changing the tables: Platform özeti, Toplam, Kampanyalar, Kreatifler and Kontrol listesi, after your headline, summary and decisions. Mention the other sections in one line. Attach `rapor.html` (full detail: opens campaign by campaign down to each creative) and `rapor.xlsx` (every row, both periods). Say which sections are missing because a file was missing.
7. **Slides, if asked.** `scripts/deck.py` turns the same files into a presentation with one evaluated slide per report. See `references/sunum.md`.

## Keep in mind

- Performance Max ads have no rows of their own: read creatives from the asset table, and channels from the channel table.
- A falling brand campaign usually means fewer people searched for the brand. Check demand (Search Console, Trends) before blaming the ads.
- "Kayıp pay (bütçe)" on a cheap non-brand campaign is the clearest place to add money. "Kayıp pay (sıralama)" is not solved by budget.
- Search terms: list new expensive ones and repeated ones without conversions. Do not propose a negative that would also block converting searches.
- Percentages on small numbers mislead. Use the "Kanıt" column.
- Platform conversions are claims, each with its own rules. Do not add them together across platforms.

## Files

- `scripts/perf.py` calculation, `scripts/perf_out.py` report files, `scripts/deck.py` slides, `scripts/selftest.py` proof that it works
- `references/veri.md` data and exports, `references/yorum.md` how to interpret, `references/sunum.md` slides
- `assets/` ready read-only API requests
