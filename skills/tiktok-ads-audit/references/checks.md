# TikTok Ads checks

Weight 1-5. `gate` = if this fails, all performance numbers are provisional. Checks marked (auto) are settled by `audit.py` when the export is present; confirm them, don't redo them. `report.py` reads this table, so keep the column order.

## Measurement / Ölçüm

| ID | W | Check | Türkçe | Pass when | How to check | Trap |
|---|---|---|---|---|---|---|
| TM01 | 5 gate | Ad groups optimise for the real business result | Reklam grupları gerçek sonuca optimize ediyor | Purchase, paid sign-up or qualified lead is the optimised event | Ad group settings; Events Manager | "Conversions" means a different event in each ad group |
| TM02 | 5 gate | Browser and server events are deduplicated | Tarayıcı ve sunucu olayları tekilleştirilmiş | Same event name and event ID in Pixel and Events API; diagnostics clean | Events Manager > Diagnostics; one test order | Shop plugins often send a second copy |
| TM03 | 5 gate | Tracking ran without a break (auto) | Ölçüm kesintisiz çalıştı | No impossible silence or overnight step | Daily conversions; diagnostics | A viral day looks like a step |
| TM04 | 4 gate | Platform total fits store or CRM orders (auto) | Platform toplamı gerçek siparişlerle uyumlu | TikTok claims well under 100% of all orders | `--backend orders.csv` | Event count "Every" is the web default: repeat events are counted |
| TM05 | 4 | View-through credit is known (auto) | Görüntüleme payı biliniyor | Share of view-only conversions known; same windows when comparing | vta_conversion against cta_conversion; Attribution analytics > Performance comparison | Default for web is 7-day click and 1-day view |
| TM06 | 3 | Matching information is rich | Eşleştirme verisi zengin | Hashed email and phone, external ID, `ttclid` and `_ttp` sent with purchases | Events Manager > match quality | `ttclid` is often lost at the payment redirect |
| TM07 | 3 | Clicks arrive on the page (auto) | Tıklamalar sayfaya ulaşıyor | Over 70% of clicks become landing page views | `lpv_per_click` | In-app browser and consent banners |
| TM08 | 3 | Values and currency are true | Değer ve para birimi doğru | 10 orders match | Test events against the order list | |
| TM09 | 3 | People are asked where they heard of us | Müşteriye "bizi nereden duydunuz" soruluyor | A post-purchase question exists and TikTok is an answer | Checkout or thank-you page | TikTok creates demand that Google and direct collect; click data alone undervalues it |
| TM10 | 4 | There is proof that ads add sales | Reklamın ek satış getirdiğine kanıt var | Conversion lift, geo test or holdout within 12 months | Ask the owner or the rep | |
| TM11 | 4 | Lead or subscriber quality flows back | Müşteri kalitesi geri besleniyor | Paid or qualified stage sent as an event | Events Manager; compare trial-to-paid by campaign | NA for shops with immediate payment |

## Delivery and budget / Yayın ve bütçe

| ID | W | Check | Türkçe | Pass when | How to check | Trap |
|---|---|---|---|---|---|---|
| TD01 | 4 | Enough results per ad group (auto) | Reklam grubu başına yeterli sonuç | Most spend in ad groups with 25 or more results a week | `learning` in findings.json | |
| TD02 | 3 | Budgets can reach that volume (auto) | Bütçeler bu hacme yetiyor | Weekly budget / target CPA is at least half the needed results | `budget_math` | |
| TD03 | 3 | Edits are batched (auto) | Düzenlemeler toplu yapılıyor | No pausing and restarting, no daily budget swings | Change log | TikTok names pausing and re-triggering edits as things to avoid in learning |
| TD04 | 3 | Bid method fits the goal | Teklif yöntemi hedefe uygun | Cost cap near real CPA, or maximum delivery with a budget you can afford | Ad group settings | A cap far below reality stops delivery and looks like bad ads |
| TD05 | 5 | Nothing live is a clear loser (auto) | Açıkça zarar eden yayın yok | None at 90% certainty | losers.csv, campaigns.csv | |
| TD06 | 3 | Last units of budget still pay (auto) | Son birim bütçe hâlâ kazandırıyor | Marginal CPA near or under target | `marginal_cpa` | Estimate only |
| TD07 | 3 | Recent CPA movement is understood (auto) | CPA değişiminin nedeni biliniyor | No significant worsening, or the driver is named | `diagnosis` and `funnel` | |
| TD08 | 3 | Existing customers are excluded (auto) | Mevcut müşteriler hariç tutuluyor | Current customer list excluded from prospecting | Audience settings | |
| TD09 | 2 | Audiences are not exhausted (auto) | Kitle tükenmemiş | Little spend above frequency 4 in 28 days | Frequency and reach report | |
| TD10 | 1 | Segments read correctly (auto) | Kırılımlar doğru okunuyor | No cuts on average CPA by age or hour alone | segments.csv | |
| TD11 | 3 | Placements are chosen | Yerleşimler bilinçli seçilmiş | Spend outside TikTok itself (Pangle and partner apps) is known and justified | Placement breakdown | Cheap clicks there often do not convert |
| TD12 | 3 | Search demand is covered | Arama talebi karşılanıyor | Brand and category searches on TikTok have ads or strong organic videos | Search terms report; search the brand in the app | |
| TD13 | 3 | Smart+ is used knowingly | Smart+ bilinçli kullanılıyor | Known which parts are automated (audience, creative, budget) and asset results are read | Campaign settings; asset report | Two campaigns, manual and Smart+, on one audience compete |

## Creative / Kreatif

| ID | W | Check | Türkçe | Pass when | How to check | Trap |
|---|---|---|---|---|---|---|
| TC01 | 4 | Results do not hang on one video (auto) | Sonuç tek videoya bağlı değil | Top ad under about 40% of spend | `creative` | Never pause the winner to spread spend |
| TC02 | 5 | Worn-out videos are being replaced (auto) | Yıpranan videolar yenileniyor | No large share of spend on declining videos | fatigue.csv, `half_life_days` | |
| TC03 | 4 | Videos give different reasons to buy (auto, partly) | Videolar farklı satın alma nedeni sunuyor | At least 4-5 distinct ideas live | Watch them; map in creative.md | |
| TC04 | 4 | Openings hold attention (auto) | Açılışlar ilgiyi tutuyor | No single weak point across most spend | creative_diagnosis.csv | Judge against this account's median |
| TC05 | 5 | New videos arrive at the pace budget allows (auto) | Yeni video temposu bütçeye uygun | At least half of what the budget can test | `creative` | |
| TC06 | 4 | Videos look like TikTok | Videolar TikTok gibi | Vertical, a person or hands in frame, spoken in the local language, captions, no slow logo opening | Watch with sound on and off | |
| TC07 | 2 | Safe zones and sound are right | Güvenli alan ve ses doğru | Text clear of buttons and caption; licensed music for commercial use | Preview in the app | Trending songs are often not cleared for ads |
| TC08 | 3 | Creator posts are used as ads (auto, partly) | Üretici gönderileri reklam olarak kullanılıyor | Spark Ads tested against own uploads | `by_identity`; authorisation codes and expiry dates | Expired codes stop the ad |
| TC09 | 2 | Comments are looked after | Yorumlar yönetiliyor | Questions answered within a day, scams hidden | Comment management | Unanswered price questions cost sales |
| TC10 | 3 | Claims are true and allowed | İddialar doğru ve kurallara uygun | Prices and results provable; AI content labelled; no rejections | Ad review status | |
| TC11 | 4 | Page continues the video | Sayfa videoyu sürdürüyor | Same product, price and promise on the first screen | Tap the top 5 ads on a phone | |
| TC12 | 2 | Learnings are recorded (auto, partly) | Öğrenilenler kaydediliyor | Names carry idea, person and opening | creative_elements.csv | |

## Funnel and offer / Huni ve teklif

| ID | W | Check | Türkçe | Pass when | How to check | Trap |
|---|---|---|---|---|---|---|
| TF01 | 4 | No funnel step broke (auto) | Huni adımlarında kırılma yok | No step fell significantly | `funnel` | |
| TF02 | 4 | Page works in TikTok's browser | Sayfa TikTok tarayıcısında çalışıyor | Loads fast; login and payment work | Real test purchase from the app | Google sign-in and some wallets fail in in-app browsers |
| TF03 | 5 | The bar comes from unit economics | Hedef birim ekonomiden geliyor | Target CPA or ROAS traced to margin or payback | `economics.py` | |
| TF04 | 3 | Price fits impulse buying | Fiyat anlık satın almaya uygun | Entry offer or trial for colder viewers | Offer against audience | High prices need a middle step |

## TikTok Shop / TikTok Shop

| ID | W | Check | Türkçe | Pass when | How to check | Trap |
|---|---|---|---|---|---|---|
| TS01 | 3 | Shop is available and set up properly | Shop kullanılabilir ve doğru kurulu | Ad account authorised for GMV Max, products complete | Seller Center | NA where TikTok Shop is not offered: check the market first |
| TS02 | 5 | GMV Max is judged on added sales (auto) | GMV Max ek satışa göre değerlendiriliyor | Added sales per unit spent known and above break-even | `--gmvmax` with `--shop` | Its ROI includes organic orders |
| TS03 | 3 | ROI target fits budget use (auto) | ROI hedefi bütçe kullanımına uygun | Budget is used and target is met without large excess | `gmv_max` in findings.json | Low use usually means the target is too high |
| TS04 | 3 | All costs are in the ROI target | Tüm maliyetler ROI hedefinde | Commission, affiliate share, coupons, shipping and returns counted | Settlement report | |
| TS05 | 3 | Enough videos feed GMV Max | GMV Max'i besleyen yeterli video var | Steady flow of own, creator and affiliate videos per product | Creative list per product | |

## Account and operations / Hesap ve işletim

| ID | W | Check | Türkçe | Pass when | How to check | Trap |
|---|---|---|---|---|---|---|
| TA01 | 3 | Access is safe | Erişim güvende | Business Center owns the account, 2-step on, no old agencies | Business Center members and partners | |
| TA02 | 2 | Fees and tax are in the target | Ücret ve vergiler hedefe dahil | Charges on the invoice included in allowed CPA | Invoice | |
| TA03 | 2 | Links are tagged | Bağlantılar etiketli | UTM on every ad; `ttclid` kept | Click an ad, read the URL | |
| TA04 | 2 | Tools are ready for API changes | Araçlar API değişikliklerine hazır | Campaign-creating tools moved off the old manual flow | Vendor; platform-2026.md | |
