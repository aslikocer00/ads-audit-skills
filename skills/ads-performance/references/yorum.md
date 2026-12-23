# Reading the report like a senior marketing manager

The script fills every table and drafts a plain reading. The draft says what the numbers say. Your work is what a manager is paid for: why it happened, whether it matters, and what to do on Monday.

## Read in this order

1. **Is the measurement believable?** Look at the checklist first. More conversions than clicks, days with spend and no conversions, or a sudden change in value per conversion mean the problem may be tracking. Say that before any performance conclusion.
2. **What moved the total?** "Ne değiştirdi?" shows which campaigns made the difference. Two campaigns usually explain most of it. Name them.
3. **Which step moved?** Price of an impression, click rate or conversion rate. Click rate points to the creative, conversion rate to the page, the offer, demand or tracking, price to competition or audience size.
4. **Which creative is behind it?** Follow the campaign down to ad set and creative. A campaign's cost often rises because one large creative wears out while the others are fine.
5. **Is it proven?** The "Kanıt" column. "zayıf" means the change may be chance, however large the percentage. 27 conversions falling to 4 is news; 3 rising to 6 is not.
6. **What is hidden in an average?** One campaign can carry the platform's average. Read the account with and without it.

## Judge each campaign by its job

| Goal | Look at | Do not |
|---|---|---|
| Sales, leads | Cost per conversion, ROAS | Praise it for clicks |
| Traffic | Cost per click and per landing page view, share reaching the page | Judge it by cost per conversion, or celebrate its 3 purchases |
| Reach, video | CPM, frequency, hold rate | Expect conversions this week |
| Brand search, retargeting | Whether demand itself moved | Recommend more budget because it is cheap. Those people were already coming |

## Fill in yorum.json

The first run writes it with drafts per section. Rewrite, then set `"gozden_gecirildi": true` and run the same command again.

- `baslik`: the week in one sentence, with the cause. "Google'da dönüşüm marka aramasındaki düşüş yüzünden azaldı; Meta'da maliyeti ana reklamın yorulması artırıyor."
- `ozet`: 3-5 points a director reads in one minute. Lead with the decision each one leads to.
- `kararlar`: 3-7 actions. `ne` starts with a verb and names the campaign, ad set or creative. `neden` holds the number. `ne_zaman`: Hemen, Bu hafta, Gelecek hafta, İzle. Merge duplicates and drop anything you would not defend in a meeting.
- Each section (`toplam`, `neden`, `kampanya`, `grup`, `kreatif`, `varlik`, `kelime`, `terim`, `kirilim`): 2-5 short sentences. Delete drafts that say nothing. Connect the levels: say which creative explains the campaign.
- `kaynaklar`: where a number came from when it is not in the report, for example the client's sales figure.

Rules:
- A number that is not in that section's own data stops the build. Do not work around it: check it.
- Mark a guess as a guess: "olabilir", "doğrulanmalı", and say what would confirm it.
- "Kesin" only for creatives labelled Güçlü or Zayıf, segments marked "kesin", and changes with strong evidence.
- Never compare or add up conversions of different platforms. Each counts in its own way, often the same sale.
- Mention the last days: late conversions still arrive, so the newest week tends to look a little worse than it is.
- Known events go first: a price change, a campaign, a holiday, a site release. Ask if you do not know and the movement is large.
- Plain Turkish, "siz" form. Explain an abbreviation the first time.

## Creative labels

| Label | Meaning |
|---|---|
| Güçlü / Zayıf | Clearly better or worse than the target, or than creatives with the same goal when there is no target |
| Yoruluyor | Click rate fell by more than 20% against the previous period, beyond chance |
| Yeni, veri az / Veri az | Too early to judge. Leave it running |
| Ortalama | No proven difference |

"Okuma" shows the weakest step: ilk saniyede kaybediyor (opening), tıklatmıyor (message or offer), sayfa açılmadan kaybediyor (page speed), tıklatıyor ama satmıyor (page, price or wrong audience). Write the next brief from that step, not from taste.

Check before recommending: an ad you scale in one place must not be one you stop in another, and a new creative with a few good days is a candidate, not a winner.
