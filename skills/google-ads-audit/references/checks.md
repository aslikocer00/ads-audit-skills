# Google Ads checks

Weight 1-5. `gate` = if this fails, all performance numbers are provisional. Checks marked (auto) are settled by `audit.py` when the export is present; confirm them, don't redo them. `report.py` reads this table, so keep the column order.

## Measurement / Ölçüm

| ID | W | Check | Türkçe | Pass when | How to check | Trap |
|---|---|---|---|---|---|---|
| GM01 | 5 gate | Primary conversion is the real business result | Birincil dönüşüm gerçek iş sonucu | Only sales, paid sign-ups or qualified leads feed the Conversions column | Goals > Summary, or `conversion_actions` query: `primary_for_goal` and `include_in_conversions_metric`. Compare with what the owner calls a sale | Campaign-specific goals can override account defaults: check those campaigns one by one |
| GM02 | 5 gate | No event counted twice (auto) | Aynı olay iki kez sayılmıyor | One primary action per event | `conversions_by_action`; look for GA4 import plus native tag, or app plus web | Counting "Every" is right for sales, wrong for leads |
| GM03 | 5 gate | Tracking ran without a break (auto) | Ölçüm kesintisiz çalıştı | No impossible silence or overnight step | Daily conversions; tag diagnostics; site release dates | A campaign pause or holiday is not an outage |
| GM04 | 4 gate | Platform total fits store or CRM orders (auto) | Platform toplamı gerçek siparişlerle uyumlu | Google claims well under 100% of all orders | `--backend orders.csv` | Google counts by click date, the store by order date: compare 28+ days |
| GM05 | 3 | Conversion values are true (auto, partly) | Dönüşüm değerleri doğru | Values are dynamic, in the right currency, VAT and shipping handled the same way as in the target | Match 10 orders by transaction ID | A correct pattern can still carry the wrong currency |
| GM06 | 3 | Enhanced conversions work | Gelişmiş dönüşümler çalışıyor | Diagnostics show recent matched data, no errors | Goals > conversion action > Diagnostics (UI). Being switched on is not proof that it works | Hashing or consent errors leave it "on" but empty |
| GM07 | 3 | Consent signals are correct | Onay sinyalleri doğru | `ad_storage`, `ad_user_data`, `ad_personalization` follow the banner choice, default denied where the law asks | Tag Assistant: load, accept, reject | A banner that never updates the signal cuts data without any error. Outside the EEA the local law decides what is needed |
| GM08 | 4 | Lead or subscriber quality flows back | Müşteri kalitesi geri besleniyor | Offline or CRM stages (qualified, paid, churned) are imported, recent and near complete | `offline_uploads` query; ask what share of trials become paid, by campaign | NA for shops with immediate payment |
| GM09 | 2 | Windows and lag fit the buying cycle | Dönüşüm penceresi satın alma süresine uygun | Click window covers 95% of conversions | `conversion_lag` query | Changing the window changes reported history: note the date |
| GM10 | 2 | Tagging survives the click | Etiketleme tıklamadan sonra korunuyor | Auto-tagging on; gclid still present after redirects; UTM rules consistent | Click an ad preview and read the final URL | Consent tools and payment redirects strip gclid |

## Bidding and budget / Teklif ve bütçe

| ID | W | Check | Türkçe | Pass when | How to check | Trap |
|---|---|---|---|---|---|---|
| GB01 | 5 | Targets come from unit economics | Hedefler birim ekonomiden geliyor | tCPA/tROAS can be traced to margin or payback, by product line | `economics.py`; compare with the live targets | One target across products with different margins loses money on some and starves others |
| GB02 | 4 | Targets fit budget-limited behaviour (auto) | Hedefler bütçe kısıtlı davranışa uygun | No budget-limited campaign has a target far looser than its results | `campaign_settings` plus daily data | Since 17 Aug 2026 such campaigns drift to the target. See platform-2026.md |
| GB03 | 3 | Enough conversions per bid strategy (auto) | Teklif stratejisi başına yeterli dönüşüm | Few campaigns under about 15 conversions per 30 days | `campaigns.csv` | Working rule, not a Google limit. Portfolio strategies pool data |
| GB04 | 5 | Money sits where it earns (auto) | Para kazandıran yerde | No clear loser, no efficient campaign short of budget | `campaigns.csv`: p_worse_than_target with lost_to_budget | "Limited by budget" on a losing campaign is good news |
| GB05 | 2 | Changes are paced (auto) | Değişiklikler ölçülü | At most one bid or budget change per campaign per conversion cycle | `change_history` | Auto-applied recommendations count as changes |
| GB06 | 3 | Last units of budget still pay (auto) | Son birim bütçe hâlâ kazandırıyor | Marginal CPA near or under target in the largest campaigns | `marginal_cpa` in campaigns.csv; confirm with bid simulators | Estimate only; needs spend that varies |
| GB07 | 3 | Value and new-customer signals are used where they matter | Değer ve yeni müşteri sinyali kullanılıyor | Unequal customer values are told to the bidder (value rules, new-customer goal, tiered lead values) | Compare order values or retention by campaign; `new_customers` query | A new-customer value set too high quietly loosens the real target |
| GB08 | 3 | Recent CPA movement is understood (auto) | CPA değişiminin nedeni biliniyor | No significant worsening, or the driver is named | `diagnosis` in findings.json | Read the mix effect first |

## Searches and keywords / Aramalar ve anahtar kelimeler

| ID | W | Check | Türkçe | Pass when | How to check | Trap |
|---|---|---|---|---|---|---|
| GS01 | 5 | No wasteful search themes (auto) | Boşa harcayan arama teması yok | No theme fails at 90% certainty | negatives.csv, read for meaning | A relevant theme that fails is an offer or page problem |
| GS02 | 4 | Negatives do not block own keywords (auto) | Negatifler kendi kelimelerimizi engellemiyor | No unintended conflict | negative_conflicts.csv | Some conflicts are deliberate routing |
| GS03 | 2 | Negative lists are attached and current | Negatif listeler bağlı ve güncel | Shared lists linked to every relevant campaign, reviewed in the last 60 days | `negatives_shared_links` | An unattached list looks fine in the library |
| GS04 | 4 | Brand and non-brand are separate (auto) | Marka ve marka dışı ayrı | Separate campaigns, targets and reporting | `brand_split`; needs `--brand` | Shopping and PMax pick up brand without showing it in keywords |
| GS05 | 2 | One campaign owns each query (auto) | Her sorgunun tek sahibi var | Little spend on queries served by several campaigns | query_overlap.csv | Overlap costs control rather than money |
| GS06 | 3 | No clearly losing keywords (auto) | Açıkça zarar eden kelime yok | None at 90% certainty | keyword_losers.csv | Judge what it matched, not the keyword text |
| GS07 | 4 | AI Max earns its place (auto) | AI Max katkısını kanıtlıyor | Added reach near target, exclusions set, URLs controlled | `by_match_source`: AI_MAX_KEYWORDLESS, AI_MAX_BROAD_MATCH | It can take credit for queries your keywords would have won |
| GS08 | 1 | Enough of the search spend is visible (auto) | Arama harcamasının çoğu görünür | Over 70% of Search spend appears in the terms report | `search_term_visibility` | Low visibility limits what negatives can fix |
| GS09 | 2 | Proven searches have exact keywords (auto) | Kanıtlanmış aramalar tam eşlemede | Repeated converters covered | harvest.csv | Not needed for every long-tail term |
| GS10 | 4 | Ready for forced migrations | Zorunlu geçişlere hazır | DSA, former broad-match-setting and ACA campaigns have URL exclusions, brand lists and campaign-level negatives | Campaign settings; dates in platform-2026.md | Campaigns moved in September 2026 may already behave differently without anyone noticing |

## Targeting and structure / Hedefleme ve yapı

| ID | W | Check | Türkçe | Pass when | How to check | Trap |
|---|---|---|---|---|---|---|
| GT01 | 4 | Location means people who are there | Konum: orada bulunan kişiler | "Presence" is used unless travellers matter | `positive_geo_target_type`; `geo` report by location type | The default includes people merely interested in the place |
| GT02 | 3 | Network choices are deliberate | Ağ seçimleri bilinçli | Search partners and Display on Search campaigns are off or proven | `network_settings.*`; segment by network | Partners can be good value: judge by data |
| GT03 | 2 | Structure follows economics | Yapı ekonomiye göre | Splits exist only for different margin, goal, country or budget owner | Campaign list | Tidy naming is not a reason to split |
| GT04 | 1 | No segment needs a business rule (auto) | İş kuralı gerektiren kırılım yok | Outliers explained | segments.csv | Smart Bidding already prices segments |
| GT05 | 3 | Placements are clean | Yerleşimler temiz | No large spend on apps, made-for-ads sites or children's channels | `placements` query; content suitability settings | PMax placement reports show impressions, not cost |
| GT06 | 2 | Hours match the ability to respond | Saatler yanıt kapasitesine uygun | Call and lead campaigns run when someone answers | `hours` report plus staff hours | NA for online sales |
| GT07 | 2 | Languages are separated by content | Diller içerikle ayrılmış | One language per ad group, with a page in that language | Ads and URLs; campaign language no longer applies to Search | Turkish and English ads in one group now mix |

## Ads and pages / Reklamlar ve sayfalar

| ID | W | Check | Türkçe | Pass when | How to check | Trap |
|---|---|---|---|---|---|---|
| GA01 | 3 | Ads are approved and complete | Reklamlar onaylı ve eksiksiz | Every live ad group has an approved responsive ad and the useful assets | `ads` query: `approval_status` | Ad strength is a completeness hint, not performance |
| GA02 | 4 | Ad, query and page say the same thing | Reklam, arama ve sayfa aynı şeyi söylüyor | Top 10 themes by spend: page shows the searched product, price and offer above the fold on a phone | Open the pages yourself | Broad pages hide behind an average conversion rate |
| GA03 | 2 | Quality Score is not a tax (auto) | Kalite Puanı maliyeti artırmıyor | Under 20% of keyword spend at 4 or less | `quality_score` | Diagnostic, not a goal |
| GA04 | 2 | Pages are fast and work | Sayfalar hızlı ve çalışıyor | Main pages load quickly on a mid-range phone, no 404, stock shown | PageSpeed field data; `landing_pages` | Lab scores differ from what users get |
| GA05 | 3 | Automatic content is under control | Otomatik içerik kontrol altında | Someone reviewed auto-created text, images from the site and automated promotions | Asset optimisation settings; asset report filtered to Google-made | New defaults switched on in Oct-Dec 2026 |
| GA06 | 2 | Something is being tested | Test yapılıyor | At least one planned experiment running or recently read | Experiments page | Constant edits are not tests |
| GA07 | 3 | No call-only ads left | Yalnızca arama reklamı kalmadı | All replaced by responsive ads with call assets | `ads` query: type CALL_AD | They stop serving in February 2027 |

## Performance Max and Shopping / Performance Max ve Alışveriş

| ID | W | Check | Türkçe | Pass when | How to check | Trap |
|---|---|---|---|---|---|---|
| GP01 | 4 | PMax channel mix pays back (auto) | PMax kanal dağılımı kazandırıyor | No large channel clearly above target | channels.csv | Video assists later searches: test before removing |
| GP02 | 4 | PMax is not living off brand | PMax markadan beslenmiyor | Brand exclusions set, or brand share known and small | `pmax_search_terms` with `--brand` | Great ROAS with a high brand share is the usual sign |
| GP03 | 2 | Asset groups have one theme each | Öğe grupları tek temalı | Own products, own message, own signals | Asset group list | Signals are hints, not targeting |
| GP04 | 4 | Feed sells | Ürün feed'i satıyor | Titles start with what people search, GTIN, sale price, shipping and stock correct, few disapprovals | `product_status`; compare 20 titles with top queries | Price mismatch with the page suspends items |
| GP05 | 4 | Products pay their way (auto) | Ürünler kendini karşılıyor | No clear losers, most of the catalogue shown | product_losers.csv | The clicked product may not be the one bought |
| GP06 | 3 | PMax and Search do not fight | PMax ve Search çatışmıyor | Exact keywords exist for the best queries and their campaigns are not short of budget | query_overlap.csv | A budget-limited Search campaign hands its queries to PMax |
| GP07 | 2 | URLs are controlled | URL'ler kontrollü | Blog, careers, support and out-of-stock pages excluded | Final URL expansion and page exclusions | Turning expansion off altogether can cut good reach |

## Safety and operations / Güvenlik ve işletim

| ID | W | Check | Türkçe | Pass when | How to check | Trap |
|---|---|---|---|---|---|---|
| GO01 | 3 | Auto-apply is chosen, not accidental | Otomatik uygulama bilinçli | Only wanted types are on | `auto_apply` query | It can add broad match and raise budgets by itself |
| GO02 | 3 | Access is tight | Erişim sınırlı | Only current staff, named users, 2-step verification | Access and security | Old agencies often keep admin rights |
| GO03 | 2 | Surcharges are in the target | Ek ücretler hedefe dahil | Billed fees by country included in allowed CPA | Invoice; rates in platform-2026.md | Fees are not in the Cost column |
| GO04 | 2 | Reports survive data limits | Raporlar veri sınırına dayanıklı | Daily history exported and stored | Ask where history lives | Daily data older than 37 months is gone |
