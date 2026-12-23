# Creative audit for TikTok

On TikTok the video is the targeting, the bid and the shop window at once. Expect most of the improvement to come from here. Watch the videos; the scripts only tell you which ones to watch.

## 1. Watch the top ten by spend, then five of the worst

Watch on a phone, once with sound, once without. Note for each:

| Field | Values |
|---|---|
| First frame | person, product, text, screen recording, logo |
| First sentence | the exact words |
| Reason to buy | save money, save time, status, fun, solve a pain, belong, proof |
| Who is speaking | customer, creator, founder, employee, nobody |
| When does the product appear | second |
| Ask | what exactly is the viewer told to do |
| Would you know it is an ad within one second? | yes / no |

Count distinct combinations of reason and speaker. Fewer than four means the account has a variety problem whatever the number of files.

## 2. Read the numbers per video

`creative_diagnosis.csv` compares each video with the account's own median. Hook rate here is 2-second views divided by impressions.

| Pattern | Meaning | Brief |
|---|---|---|
| Weak opening, body holds | Good video that nobody sees | Three new first sentences and first frames, same body |
| Strong opening, body drops | Bait | Answer the opening's promise by second 5 |
| Watched, not clicked | Entertaining, no ask | Say the offer out loud and show it on screen |
| Clicked, not bought | Page, price or wrong audience | Test the page inside the app first |

## 3. Wear

TikTok videos wear out faster than ads elsewhere. How fast in this account is `half_life_days` in fatigue.csv. Use that number, not a rule from a blog.

- Required new winners per month = winners running x 30 / (2 x half-life). This assumes a video stays useful for about two half-lives; change the 2 if this account shows otherwise.
- Required new videos = that number / the account's own hit rate (`hit_rate`).
- If production cannot deliver this, the honest recommendation is less budget or more creators, not more bidding tricks.

New opening on a proven body is the cheapest refresh. New person saying the same lines is second. New idea is third and the only one that adds new buyers.

## 4. Openings that can be tested

Write them in the words local viewers use. Families, with the question each one asks:
- **Problem in one line:** does the viewer recognise themselves?
- **Result first:** is the end state surprising enough to wait for the how?
- **Contradiction:** does it break something they believe?
- **Overheard:** does it feel like someone else's conversation?
- **Demo already running:** does movement carry it without words?
- **Comment reply:** does a real question start the video?

For gaming: gameplay on an unexpected device in the first frame, with the device visible, usually explains the product faster than any sentence. Test that claim, do not assume it.

## 5. Creators

- Same script, three creators, before changing the script: people differ more than words.
- Spark Ads run from the creator's post and keep its comments and likes. Check authorisation end dates.
- Agree in the contract: usage period, edits allowed, raw files, exclusivity.

## 6. Naming that makes the next audit better

`Idea_Person_Opening_Length_Date`, for example `Lag_Can_Question_22s_2612`. `creative_elements.csv` reads the parts and compares results.

## 7. The brief

End with 3-5 briefs. Each has: the finding it answers, reason to buy, speaker, exact first sentence and first frame, what happens until second 5, proof, ask, length, sound, and what must not change from the winning version.
