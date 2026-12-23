# Meta Ads checks

Weight 1-5. `gate` = if this fails, all performance numbers are provisional. Checks marked (auto) are settled by `audit.py` when the export is present; confirm them, don't redo them. `report.py` reads this table, so keep the column order.

## Measurement / Ölçüm

| ID | W | Check | Türkçe | Pass when | How to check | Trap |
|---|---|---|---|---|---|---|
| MM01 | 5 gate | Ad sets optimise for the real business result | Reklam setleri gerçek sonuca optimize ediyor | Purchase, paid sign-up or qualified lead is the optimised event | `optimization_goal` and `promoted_object`; Events Manager | "Results" in Ads Manager changes meaning by ad set |
| MM02 | 5 gate | Browser and server events are deduplicated | Tarayıcı ve sunucu olayları tekilleştirilmiş | Same event name and event ID on both; Events Manager shows deduplication | Events Manager > event > Event deduplication; place one test order | Duplicates from a shop plugin plus tag manager are common |
| MM03 | 5 gate | Tracking ran without a break (auto) | Ölçüm kesintisiz çalıştı | No impossible silence or overnight step | Daily purchases; dataset diagnostics | Sales events look like steps too |
| MM04 | 4 gate | Platform total fits store or CRM orders (auto) | Platform toplamı gerçek siparişlerle uyumlu | Meta claims well under 100% of all orders | `--backend orders.csv` | Meta counts on the day of the ad, the store on the day of the order |
| MM05 | 4 | Attribution setting is known and compared like with like (auto, partly) | Atıf ayarı biliniyor | Same setting across compared campaigns; view-through share known | Compare attribution settings column; `attribution_spec` | A lower CPA after switching to include views is not an improvement |
| MM06 | 3 | Matching information is rich | Eşleştirme verisi zengin | Purchase event sends hashed email, phone, external ID, click ID and browser ID | Events Manager > event match quality, parameters | A high score on page views says nothing about purchases |
| MM07 | 3 | Clicks arrive on the page (auto) | Tıklamalar sayfaya ulaşıyor | Over 70% of link clicks become landing page views | `lpv_per_click` | A pixel waiting for consent looks like loss |
| MM08 | 3 | Values and currency are true | Değer ve para birimi doğru | 10 orders match in value and currency | Test events against the order list | One wrong currency ruins value optimisation |
| MM09 | 3 | Baselines were reset after the March 2026 attribution change | Mart 2026 atıf değişikliği hesaba katıldı | Nobody compares click-based results across 3 March 2026 without a note | Reports in use; platform-2026.md | It looks like a sudden performance drop |
| MM10 | 4 | There is proof that ads add sales | Reklamın ek satış getirdiğine kanıt var | Conversion lift, geo holdout or incremental attribution within 12 months | Experiments; ask the owner | Platform ROAS is not proof |
| MM11 | 4 | Lead or subscriber quality flows back | Müşteri kalitesi geri besleniyor | CRM stages or paid conversions sent through Conversions API | Events Manager; compare lead-to-sale rate by campaign | NA for shops with immediate payment |

## Delivery and budget / Yayın ve bütçe

| ID | W | Check | Türkçe | Pass when | How to check | Trap |
|---|---|---|---|---|---|---|
| MD01 | 4 | Enough results per ad set (auto) | Reklam seti başına yeterli sonuç | Most spend in ad sets near 50 results a week | `learning` in findings.json | Learning limited is a symptom, not a penalty |
| MD02 | 3 | Budgets can reach that volume (auto) | Bütçeler bu hacme yetiyor | Weekly budget / target CPA is at least half the needed results | `budget_math` | Optimising for an easier event is a trade: check that it predicts sales |
| MD03 | 2 | Edits are batched (auto) | Düzenlemeler toplu yapılıyor | No constant significant edits | Activity history | Even good edits reset learning |
| MD04 | 3 | Budget level and caps are deliberate | Bütçe düzeyi ve sınırlar bilinçli | Campaign budget for similar ad sets, ad set budget for protected tests; caps near real CPA | `bid_strategy`, `bid_amount` | A cost cap below reality looks like "ads stopped working" |
| MD05 | 5 | Nothing live is a clear loser (auto) | Açıkça zarar eden yayın yok | None at 90% certainty | losers.csv, campaigns.csv | Prospecting should cost more than retargeting |
| MD06 | 3 | Last units of budget still pay (auto) | Son birim bütçe hâlâ kazandırıyor | Marginal CPA near or under target | `marginal_cpa` | Estimate only |
| MD07 | 3 | Recent CPA movement is understood (auto) | CPA değişiminin nedeni biliniyor | No significant worsening, or the driver is named | `diagnosis` and `funnel` | See MM09 for spring 2026 |
| MD08 | 4 | Existing customers are controlled (auto) | Mevcut müşteriler kontrol altında | Customer list current, defined in account settings, share of spend known | Breakdown by audience segment | An old list makes customers look new |
| MD09 | 2 | Audiences are not exhausted (auto) | Kitle tükenmemiş | Little spend above frequency 4 in 28 days, reach still growing | adsets_28d; reach against spend | Retargeting naturally runs higher |
| MD10 | 1 | Segments read correctly (auto) | Kırılımlar doğru okunuyor | No cuts made on average CPA by age or placement | segments.csv | Breakdown effect, see playbook section 4 |
| MD11 | 2 | Placements and countries fit the business | Yerleşim ve ülkeler işe uygun | Only served countries; exclusions have a reason | `targeting`; placements breakdown | Fewer placements usually raise cost |
| MD12 | 3 | Special categories are declared | Özel kategoriler bildirilmiş | Housing, jobs, credit and politics declared where relevant | `special_ad_categories` | Rules differ by country |

## Creative / Kreatif

| ID | W | Check | Türkçe | Pass when | How to check | Trap |
|---|---|---|---|---|---|---|
| MC01 | 4 | Results do not hang on one ad (auto) | Sonuç tek reklama bağlı değil | Top ad under about 40% of spend | `creative` in findings.json | Never pause the winner to spread spend |
| MC02 | 4 | Worn-out ads are being replaced (auto) | Yıpranan reklamlar yenileniyor | No large share of spend on declining ads | fatigue.csv | Corrected for account-wide swings |
| MC03 | 5 | Ads give different reasons to buy (auto, partly) | Reklamlar farklı satın alma nedeni sunuyor | At least 4-5 distinct ideas live | Look at the ads and fill the map in creative.md | New colours and crops are the same ad to the system |
| MC04 | 3 | Openings and bodies hold attention (auto) | Açılış ve içerik ilgiyi tutuyor | No single weak point across most video spend | creative_diagnosis.csv | Judge against this account's median |
| MC05 | 4 | New ads arrive at the pace budget allows (auto) | Yeni reklam temposu bütçeye uygun | New ads per week at least half of what budget can test | `creative` | More ads than budget can test is waste too |
| MC06 | 3 | Main objections are answered | Temel itirazlar yanıtlanıyor | Price, trust, delivery, effort and "why not the other one" each have an ad | Reviews, support tickets, comments under ads | |
| MC07 | 2 | Formats fit the placement | Format yerleşime uygun | 9:16 with safe margins for Reels and Stories, 4:5 for feed, readable without sound | Preview per placement | |
| MC08 | 3 | Creators and customers appear | Üretici ve müşteri içerikleri var | Partnership or customer-made ads in the mix, permissions in order | Ad list | |
| MC09 | 2 | Automatic enhancements were reviewed | Otomatik geliştirmeler incelendi | Someone checked what the system changes in image, text and music | `degrees_of_freedom_spec`; ad preview | Defaults change; new ads may switch them on |
| MC10 | 3 | Claims are true and allowed | İddialar doğru ve kurallara uygun | Prices, discounts and results can be proven; no rejected ads | `ad_review_feedback` | Before/after and health claims |
| MC11 | 4 | Page continues the ad | Sayfa reklamı sürdürüyor | Same product, price and promise in the first screen | Click the top 5 ads on a phone | |
| MC12 | 2 | Learnings are recorded (auto, partly) | Öğrenilenler kaydediliyor | Names carry idea, format and person; results by element are known | creative_elements.csv | Correlation, not proof |

## Funnel and offer / Huni ve teklif

| ID | W | Check | Türkçe | Pass when | How to check | Trap |
|---|---|---|---|---|---|---|
| MF01 | 4 | No funnel step broke (auto) | Huni adımlarında kırılma yok | No step fell significantly | `funnel` | Redefined events look like broken steps |
| MF02 | 3 | Page works in the in-app browser | Sayfa uygulama içi tarayıcıda çalışıyor | Loads fast; payment works inside Instagram's browser | Test purchase on a phone | Wallets and 3-D Secure often fail there |
| MF03 | 5 | The bar comes from unit economics | Hedef birim ekonomiden geliyor | Target CPA or ROAS traced to margin or payback | `economics.py` | Break-even on first order may be too strict for subscriptions |
| MF04 | 3 | Lead forms filter and get answered fast | Lead formu eliyor, hızlı dönülüyor | Qualifying question; first contact within an hour | Form settings; CRM timestamps | NA without lead ads |
| MF05 | 3 | Catalogue is healthy | Katalog sağlıklı | High match with pixel events, few rejected items, correct price and stock | Commerce Manager | NA without catalogue ads |

## Account and operations / Hesap ve işletim

| ID | W | Check | Türkçe | Pass when | How to check | Trap |
|---|---|---|---|---|---|---|
| MA01 | 3 | Access and payment are safe | Erişim ve ödeme güvende | Two-factor required, no unknown admins or partners, backup payment method | Business settings | Lost admin access is the most expensive problem on Meta |
| MA02 | 2 | Location fees are in the target | Konum ücretleri hedefe dahil | Fees by country included in allowed CPA | Billing; platform-2026.md | Fees come on top of Amount spent |
| MA03 | 2 | Tools use a supported API version | Araçlar desteklenen API sürümünde | No tool on an expired version | Ask vendors; platform-2026.md | |
| MA04 | 2 | Links are tagged | Bağlantılar etiketli | UTM with campaign, ad set and ad on every ad | `url_tags` | |
| MA05 | 2 | Account quality is clean | Hesap kalitesi temiz | No restrictions, low rejection rate | Account quality page | |
