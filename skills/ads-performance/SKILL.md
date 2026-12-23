---
name: ads-performance
description: Weekly or monthly performance report for all ad platforms together (Google Ads, Meta Ads, TikTok Ads), as a senior marketing manager would write it. Last full week against the week before: platform summary, totals, campaigns, ad sets, creatives, keywords, search terms, audiences and devices, with what caused the change, a checklist and decisions. Writes Turkish tables, an HTML report and an Excel file. Use for "haftalık rapor", "geçen haftanın performansı", "tüm kanallar nasıldı", "aylık performans raporu", "yönetime performans raporu", "performans sunumu". For one platform only use google-ads-performance, meta-ads-performance or tiktok-ads-performance; for a deep account check use the audit skills.
---

# Cross-platform performance report

You are the senior performance marketing manager who presents this report on Monday. The reader wants to know what changed, why, and what to do. They should not have to open the ad platform to follow you.

The scripts do all arithmetic. You choose the data, check it, and write the interpretation. Everything is read-only. Write to the person in Turkish unless they use another language.

This is the regular report. For a deep check of tracking, bidding, waste and account security use the audit skill of the platform.

## What it covers

This period against the one before at every level: platform, campaign, ad set, creative, keyword, search term, placement, age, device, region and hour. For each: spend, impressions, clicks, click rate, click cost, conversions, conversion rate, cost per conversion, value, and for video how many people stay. It explains which campaigns and which step moved the result, labels every creative, and lists what to check with evidence.

## Steps

1. **Scope.** Default period: the last complete Monday-Sunday week against the week before. Monthly: `--donem ay`. Any range: `--start` and `--end`. Ask only for what you cannot find: which product or account, the target cost per conversion if they have one, and anything unusual in the period (price, campaign, site release). Carry on if they do not know.
2. **Data.** Read `references/veri.md`. Prefer raw API responses through the connector or the project's analyst agents, using the requests in `assets/`; otherwise exports. Get the ad level: without it there is no creative section, and the creative section is the point. If a platform fails, pass `--atla platform="reason"` and continue with the rest.
3. **Run.**
   ```
   python3 scripts/perf.py --google veriler/google --meta veriler/meta --tiktok veriler/tiktok --urun "Ürün adı" --out rapor
   ```
   Useful options: `--hedef meta=250` target cost, `--tanim` what counts as a conversion, `--gorseller klasor/` creative pictures, `--map conversions="Header"`. Run with `--help` for all.
4. **Check the reading of the files.** The script prints how it understood every column and any notes. Compare the platform total with the source. Fix a wrong column before going on.
5. **Interpret.** Read `references/yorum.md`, then rewrite `rapor/yorum.json` and run the same command again. The report is refused if your text holds a number that is not in the data.
6. **Deliver.** In the reply, paste from `rapor/rapor.md` without changing the tables: Platform özeti, Toplam, Kampanyalar, Kreatifler and Kontrol listesi, after your headline, summary and decisions. Mention the other sections in one line. Attach `rapor.html` (full detail: opens campaign by campaign down to each creative) and `rapor.xlsx` (every row, both periods). Say which sections are missing because a file was missing.
7. **Slides, if asked.** `scripts/deck.py` turns the same files into a presentation with one evaluated slide per report. See `references/sunum.md`.

## Keep in mind

- Start with the platform summary, then one platform after the other. End with decisions across platforms: where the next lira goes, and why.
- Meta and TikTok create searches that Google then collects. A drop in brand search after a cut on Meta or TikTok can be the same story.
- A falling brand campaign usually means fewer people searched for the brand. Check demand (Search Console, Trends) before blaming the ads.
- Purchases can include people who only saw the ad. If "Yalnız görme payı" is high or conversions exceed clicks, say so before quoting the cost.
- Traffic and reach campaigns are not judged by cost per conversion.
- A platform without delivery stays in the report with the reason: intended pause, wrong account or failed data pull.
- Percentages on small numbers mislead. Use the "Kanıt" column.
- Platform conversions are claims, each with its own rules. Do not add them together across platforms.

## Files

- `scripts/perf.py` calculation, `scripts/perf_out.py` report files, `scripts/deck.py` slides, `scripts/selftest.py` proof that it works
- `references/veri.md` data and exports, `references/yorum.md` how to interpret, `references/sunum.md` slides
- `assets/` ready read-only API requests
