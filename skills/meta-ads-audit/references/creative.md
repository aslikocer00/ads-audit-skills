# Creative audit

On Meta the ad does most of the targeting. This is the part no script can do for you: look at the ads.

## 1. Map the ideas

Open the live ads, plus anything that took over 2% of spend in the last 60 days. For each, note:

| Field | Values |
|---|---|
| Reason to buy | save money, save time, status, fear of missing out, solve a pain, enjoy, belong, prove it works |
| Buyer | who would stop for this one |
| Awareness | does not know the problem, knows the problem, knows solutions, knows us, ready to buy |
| Proof | none, review, number, demo, expert, before/after |
| Format | talking person, demo, static with text, carousel, founder, meme, brand film |
| Opening | what is seen and heard in the first two seconds |

Then count **distinct combinations of reason and buyer**, not files. That number is the real creative diversity. Compare with `distinct_concepts` in findings.json, which only guesses from names.

Gaps to look for: every ad speaks to people who already know the brand; every ad argues price; no ad answers the main objection; one face in everything.

## 2. Read the numbers per ad

`creative_diagnosis.csv` compares each video with the account's own median:

| Pattern | Meaning | Brief |
|---|---|---|
| Weak opening, body holds | Right story, wrong first two seconds | Three new openings on the same body |
| Strong opening, body drops | The opening promises something else | Rewrite seconds 3-10 to deliver on it |
| People watch, few click | Entertaining, no offer | Show the product and price earlier, one clear ask |
| People click, few buy | Page or audience mismatch | Page first: same promise and price on the first screen |
| Everything fine, CPA high | Offer problem | Change the offer, not the ad |

Static ads have no hold rate. Judge them on click rate and conversion rate.

## 3. Wear

An ad is worn when its click rate falls **faster than the rest of the account**, which is what fatigue.csv tests. If everything falls together, the cause is season, auction or audience size, and new ads will not cure it.

`half_life_days` tells how long until it halves again. Order production so replacements are live before that. With a half-life of 20 days and two weeks to produce, brief today.

Do not edit a running winner. Launch the next version beside it.

## 4. Testing that gives answers

- One question per test: idea, opening, format or offer. Test ideas before openings, and openings before colours.
- Each ad needs about 3x target CPA in spend before you judge it. With zero conversions at that point there is only about a 5% chance it was an ad that meets target.
- Number of tests a week = test budget / (3 x target CPA). More than that and none gets a fair read.
- Expect most new ideas to fail. The account's own hit rate is `hit_rate` in findings.json; plan production from it: winners needed / hit rate.

## 5. Naming that makes the next audit better

`Idea_Person_Format_Opening_Date`, for example `Price_Elif_UGC_Question_2612`. `creative_elements.csv` reads these parts and shows which go with cheaper results. Without consistent names this analysis is weak, so recommend it.

## 6. The brief

End the creative part with 3-5 briefs, not adjectives. Each has: reason to buy, buyer, opening line and image, what is shown, proof, ask, format, length, and which finding it answers. Write opening lines in the market's own language and the way people there talk, taking words from reviews and comments.
