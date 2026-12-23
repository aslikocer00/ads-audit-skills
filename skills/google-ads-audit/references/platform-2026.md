# Google Ads: what changed, and what it does to an audit

Checked 23 December 2026. Platform rules move monthly. For anything dated after that day, or before telling a client a deadline, open the source again. **Official** = read on Google's own page. **Reported** = read in trade press or another audit project that cites Google; verify before relying on it.

## Changes that alter how you read the numbers

| Date | Change | What it means in an audit | Status |
|---|---|---|---|
| 17 Aug 2026 | Target CPA/ROAS campaigns that are limited by budget now move toward the stated target instead of beating it. Affects Search, Shopping, PMax, Demand Gen, Travel. Not App, Video reach or Video view | A CPA rise after mid-August on such a campaign is often this, not decay. Fix the target, not the ads. Google suggests setting it to last month's actual, leaving out the lag period | Official: support.google.com/google-ads/answer/17061251 |
| Sep 2026 | Campaigns with the campaign-level broad match setting or automatically created assets became AI Max in place. Former broad-match campaigns: search term matching on, text customisation and URL expansion off, brand lists kept. Former ACA campaigns: matching and text customisation on, URL expansion off | "Nobody changed anything, but queries got wider in September" has a cause. Compare August with October by `match_source` | Official: developers.google.com/ads/blog/posts/2026/08/migrate-campaign-level-broad-match-and |
| Late Sep 2026 | Campaign language setting no longer applies to Search, AI Max or the Search part of PMax | Languages must be separated by ad and page. Turkish and English in one ad group will mix | Reported (Developer Blog 13 Aug 2026) |
| 15 Jun 2026 | Whether Google Ads may collect cookies and IDs is governed by Consent Mode `ad_storage`, no longer by Google Signals in GA4 | Conversion loss from mid-June: check the consent banner first | Reported: support.google.com/analytics/answer/17016975 |
| 1 Jun 2026 | Daily reporting data is kept 37 months, monthly 11 years, reach and frequency 3 years | Export history now | Reported |

## Deadlines ahead

| Date | What happens | Do |
|---|---|---|
| Jan 2027 | New Dynamic Search Ads creation ends. Google's June post says January; its August post ties it to the February migration. Plan for January | Stop building on DSA |
| 15 Jan 2027 | Reminder to accounts with DSA | |
| 1-28 Feb 2027 | Remaining DSA ad groups become standard ad groups with AI Max on (official, August post) | Migrate by hand first: URL exclusions, brand lists, campaign-level negatives |
| Feb 2027 | Call-only ads stop serving (reported; help page 16619010) | Replace with responsive ads plus call assets |
| 1 Jan 2027 | Surcharge changes, see below | Update allowed CPA |

## Defaults that switched on by themselves

- **Automated promotions** for Search and PMax with linked location assets, since 12 Oct 2026 (reported). Can show an offer nobody approved. Turn off at account level or review weekly.
- **Images taken from landing pages** for PMax campaigns created since 4 Dec 2026, even when account-level dynamic images are off (reported, Developer Blog Oct 2026). Check image rights and expired offers.
- **Demand Gen Display traffic** is controlled only at ad-group level since the week of 1 Dec 2026 (reported). Check channel controls in each ad group.

## Which campaign gets the query

Official order (support.google.com/google-ads/answer/2756257):
1. An exact keyword identical to the search beats every broad or phrase keyword and Performance Max.
2. Then phrase, broad and AI Max keywords, or PMax search themes, that are identical to the search.
3. Otherwise relevance picks the candidates, then Ad Rank decides.

Exceptions: a keyword in a budget-restricted campaign may not enter. Shopping ads are outside these rules. "Identical" covers spelling fixes, not plurals or synonyms.

So: to protect a query from PMax, own it as an exact keyword **and** keep that campaign out of budget limits.

## Negatives

- Negatives do not cover plurals, synonyms or suffixes. In Turkish this matters more, because endings make new words: the negative `ucuz` blocks `ucuz çanta` but not `ucuza çanta` or `en ucuzu`. `negatives.csv` lists other forms seen in the data.
- On AI Max campaigns use campaign-level negatives. An ad-group negative lets the query come back through a neighbouring ad group (reported).
- PMax takes up to 10,000 negatives per campaign plus shared lists (reported). They act on Search and Shopping inventory only.

## Surcharges billed on top of spend

Not in the Cost column. Charged by where the ad is **shown**, not where the business is.

| Country | 2026 | From 1 Jan 2027 |
|---|---|---|
| Türkiye | 4.5% | 2.25% |
| France | 2% | 3% |
| Italy | 2.5% | 3% |
| Spain | 3% | 3% |
| Austria | 5% | check |
| United Kingdom | 2% | check |
| Brazil | - | 2.9% (reported) |

Source: support.google.com/google-ads/answer/9750227 for the rates in force; ppc.land and ppcnewsfeed for January 2027. Pass the rate to `economics.py --fee`.

## Offline conversions

Reported: accounts without recent uploads through the old Google Ads API method are refused and must use the Data Manager API. If imports stopped around mid-June 2026, look here first.
