# Episode 3 (RAM series): scripts, clip map and fact sheet

Series: "Making AI Personal, Not Boring". Three vertical reels (Part 1, 2, 3).
Format: on-camera hook and intro, voiceover over motion graphics, on-camera outro.
Master: 9:16, 1080x1920, 30 fps. Keep faces and text out of the bottom third and top edge.
House rules: no em dashes, no emojis, accurate burned-in captions (word by word), nothing posts and nothing is spent without an explicit yes.

## 1. Clip map (BEST GUESS: confirm by transcript before editing)

Basis: recording time order, clip length, one frame per clip, and the phone rotation tag.
All on-camera clips are 1280x720 HEVC (portrait via rotation tag), 30 fps, AAC 48 kHz.

| File (start time) | Length | Best guess | Notes |
|---|---|---|---|
| 20261129_170334 | 7.9s | Part 1 hook take | grey tee, hands down |
| 20261129_170347 | 8.0s | Part 1 hook take (snap) | grey tee, hand raised |
| 20261129_170435 | 7.1s | Part 1 hook take B (S10 in hand) | grey tee |
| 20261129_170549 | 10.2s | Part 1 series intro | grey tee, S10 in hand |
| 20261129_171644 | 82.5s | Part 1 VOICEOVER (12 lines) | 4K H.264, audio is what we need |
| 20261129_173331 | 8.5s | Part 2 hook | striped tee, tighter framing |
| 20261129_173414 | 5.9s | Part 2 bumper or hook retake | striped tee |
| 20261129_173910 | 69.2s | Part 2 VOICEOVER (5 or 6 lines) | HEVC 720p |
| 20261129_174025 | 13.0s | Part 2 outro | striped tee, reading script |
| 20261129_174459 | 8.0s | Part 3 hook | striped tee |
| 20261129_180019 | 91.7s | Part 3 VOICEOVER (6 to 8 lines) | HEVC 720p |
| 20261129_180601 | 14.3s | Part 3 outro | striped tee |
| 20261129_181331 | 16.4s | Part 1 outro pickup | striped tee; same rotation tag (270) as the Part 1 grey clips |
| Screen_Recording_..._Device care | 10.4s | S10 RAM screen for Part 1 | USE THIS. Shows Memory 64% used, 5.2 GB / 8 GB |
| Screen_Recording_..._Settings | 19.9s | S10 settings path | PRIVACY: the first ~12s is the About phone page showing the phone number, IMEI and a person's name. Do not use those seconds. Use only the Settings list onward, if at all |

Other assets in this folder: ram-ep3-logos/ (cards and logos on dark), ram-ep3-3d.blend (AI chip, rack, 4-card carousel).

## 2. Known issues to handle or report

1. Shirt mismatch in Part 1: hook and intro are in a grey tee, the outro pickup is in a striped tee. Report it. Options: reshoot the outro in the grey tee, or reshoot hook and intro in the striped tee.
2. On-camera clips are only 720p. Upscaling to 1080x1920 will be slightly soft. Use lanczos plus a light sharpen, and report that the next shoot should be 1080p or 4K.
3. Mixed rotation tags (270 and 90). Autorotate everything during proxy creation.
4. HEVC source. Transcode to H.264 for proxies and exports, because the phone cannot play HEVC.
5. Part 1 voiceover line 5 says "sold out for all of 2026". With a December release this reads as already over. Suggest a pickup: "The AI memory these racks use is already sold out through next year." Part 1 line 10 ("this year's memory") is an optional pickup too.
6. Voiceover clips are single long takes with pauses and retakes. Split by line using the transcript and pick the best take per line.

## 3. Scripts

### PART 1

On camera
- Hook (medium, locked, seated, chest-up): "The future is AI-powered, but unfortunately your wallet isn't." Snap on "AI-powered". Take A empty hand, Take B holding the S10. Cut on the snap.
- Intro: "I'm Sydney. This is Making AI Personal, Not Boring. Today: how AI is making your next device cost more."

Voiceover (graphic in brackets)
1. [S10 screen recording, then the 20% to 54% card] "This S10 has 8 gigs. And in cheap phones? Memory used to be a fifth of the parts cost. Now it's over half."
2. [console graphic] "A PS5 has 16."
3. [chip stack builds] "One AI chip carries 288 gigs. That's 18 PS5s. On one chip."
4. [pull back to the rack] "And they come in racks. 72 chips per cabinet, plus 17 terabytes of high-speed memory to feed them."
5. [SOLD OUT stamp] "The AI memory these racks use is sold out for all of 2026." (see issue 5)
6. [countdown] "Guess how many S10s' worth of memory one rack eats. Closest guess gets pinned."
7. [wafer split, then the 10,000 counter] "AI memory needs about three times the silicon for the same space. So one rack eats the memory of almost 10,000 S10s."
8. [Samsung, SK Hynix, Micron logo cards] "Who makes it? Mostly three companies. Samsung, SK Hynix, Micron."
9. [Microsoft, Meta, OpenAI stamp cards] "Microsoft's budget went up 25 billion because of chip prices. Meta added 10 billion, blaming memory in particular. And OpenAI lined up deals that could need up to 40 percent of the world's RAM."
10. [gadget carousel, then the 70% pie] "Up to 70 percent of this year's memory is expected to land in data centres. Your phone, laptop, PS5, even your car fight over the rest."
11. [price tag rising, RAM shrinking] "So budget phones get pricier, or quietly ship with less RAM."
12. [black screen, white text] "You can ignore AI. Its supply chain is not ignoring you."

On camera outro (FIXED): "Comment how close your guess was. They're spending record money, so why can't money fix this? That's Part 2." Then a follow prompt.

### PART 2

On camera
- Hook (on-screen text: "Why not just build more?"): "Everyone asks why they don't just build more RAM factories. The answer isn't what you want to hear."
- Bumper: "Making AI Personal, Not Boring. Part 2."

Voiceover
1. [warehouse vs fab split, "3 to 5 years" counter] "A warehouse takes months. A chip factory takes years. Intel puts a typical one at three to five years."
2. [timeline: Feb 2027, mid 2027] "And yes, they're building. SK Hynix's first Yongin fab is due in February 2027. Micron expects its first Idaho fab to start making wafers around mid 2027."
3. [wafer split, 3 slices vs 1] "Here's the catch. Micron says AI memory takes about three times the silicon of regular RAM for the same capacity. So a factory that switches to it ships fewer total gigabytes."
4. [SOLD OUT stamp over 2027, 2028, 2029] "And the output is already spoken for. SK Hynix says its DRAM and HBM are effectively sold out through 2029, counting deals still in talks. Signed long-term contracts already cover over half of its 2027 and 2028 capacity."
5. [Micron CEO card] "Micron's CEO says most of next year's memory is already sold, and he can't see when supply and demand will balance out. Its executives also warned that new factories won't ease prices right away."
6. (optional cut) [HBM chip] "The next generation is booked too. SK Hynix says it has finalized its 2027 HBM volumes and prices with major customers."

On camera outro: "Money can buy a factory. It can't buy the years it takes to finish one. Part 3 is what this means for your next upgrade. Comment the year of the phone in your pocket."

### PART 3

On camera hook (default A): "Your next phone will probably cost more, and some will ship with less memory. Here's what's coming."
Alternates: B "Gartner expects the sub 500 dollar laptop to be gone by 2028. Here's why." C "Same phone, higher price. Here's what that looks like inside a spec sheet."

Voiceover
1. [spec sheet, RAM row] "Phones first. TrendForce expects top-end phones to settle at 12 gigs, with fewer 16 gig models. Mid-range goes to 8, entry-level to 4."
2. [price tag +13%] "Gartner expects phone prices to end the year about 13 percent above last year. Same spec, higher price. That's shrinkflation inside a spec sheet."
3. [laptop tag] "Laptops. Dell, Lenovo and HP warned of 15 to 20 percent hikes. HP's CFO said memory went from about 15 percent of its PC build cost to about 35. Gartner expects PC prices up about 17 percent."
4. [console and GPU] "Gaming. Sony raised the PS5 by 100 dollars in March, and Nintendo and Microsoft raised console prices too. Nvidia reportedly planned no new gaming GPU this year, a first in about 30 years."
5. (optional cut) "Sony is reportedly weighing a PS6 delay to 2028 or 2029."
6. [forecast split] "How long? Forecasts disagree. Micron's CEO expects 2027 and 2028 to be tighter than this year. Gartner expects relief from late 2027, with bigger drops in 2028."
7. (optional cut) [contracts] "The next round is already being booked. SK Hynix has 14 long-term customers and has finalized its 2027 HBM volumes and prices."
8. [black screen] "This isn't a glitch. Long-term contracts let the biggest buyers lock up supply years ahead, and everyone else pays what's left."

On camera outro: "If your phone or laptop still works, keeping it a bit longer may be your cheapest upgrade. If your business depends on hardware, put higher memory costs in your budget now. Comment the device you're keeping alive."

## 4. Fact sheet for on-screen numbers (every number on screen must match this)

Part 1 (names and dates as researched; URLs not on file, re-find before use)
- Budget-phone memory share of parts cost 20% to 54%: Counterpoint.
- Microsoft: $25B of its $190B 2026 capex due to rising component costs: The Register, 30 Apr 2026.
- Meta: at least $10B more capex, blamed on "higher component costs, particularly memory pricing": Gizmodo.
- OpenAI: non-binding letters of intent with Samsung and SK Hynix, up to 900k wafers a month, about 40% of DRAM output: Reuters via Tom's Hardware, Oct 2025. A March 2026 report says actual volumes are minimal. Label as "letters of intent".
- Up to 70% of 2026 memory to data centres: WSJ via Tom's Hardware.
- HBM from all three suppliers sold out through 2026: StorageNewsletter, Aug 2026.
- S10: 8GB LPDDR4X. PS5: 16GB. Blackwell Ultra chip: 288GB HBM3e (18 PS5s). GB300 NVL72 rack: 72 GPUs, 20TB HBM, 17TB LPDDR5X.
- Rack maths: (20TB x 3) + 17TB is about 77TB, divided by 8GB is about 9,600 S10s ("almost 10,000"). Derived figure, show the working in the first comment.
- Do NOT use: "95% share" (Samsung 38% DRAM, CXMT 9%, so the big three hold nearly 9 in 10), "$71 billion single order", the M-Kopa "3-4x chip cost" claim (unverified).

Part 2
- Typical fab takes three to five years: Intel, "How a Semiconductor Factory Works" (newsroom.intel.com/tech101/how-a-semiconductor-factory-works).
- SK Hynix first Yongin fab due Feb 2027: Reuters via The Star, 15 Jan 2026 (thestar.com.my/tech/tech-news/2026/01/15/exclusive-sk-hynix-speeds-up-new-chip-fab-opening-to-meet-memory-demand-executive-says).
- Micron first Idaho fab, first wafer output mid-calendar 2027: Micron release, May 2026 (iconnect007.com/article/150159).
- HBM takes about 3x the wafer area of DDR5 for the same capacity: Micron at Hot Chips 2026, Tom's Hardware, Aug 2026.
- SK Hynix DRAM and HBM effectively sold out through 2029, long-term agreements over 50% of 2027 and 2028 capacity, 14 LTA customers, 2027 HBM volumes and prices finalized: TrendForce, 28 Oct 2026 (trendforce.com/news/?p=65818) and SBS News, 28 Oct 2026.
- Micron CEO: demand exceeds supply in 2027 and 2028, most of next year's memory sold, no line of sight to balance, new factories will not ease prices right away: The Register, 1 Oct 2026 (theregister.com/a/5300346).

Part 3
- TrendForce phone RAM: high-end settles at 12GB, 16GB falls back, mid-range 8GB, entry 4GB; average capacity still rises to 8.5GB: TrendForce via eeNews Europe, May 2026 (eenewseurope.com/en/mobile-dram-prices-smartphone-production).
- Gartner: PC prices +17%, smartphone prices +13% versus 2025; sub-$500 PC segment gone by 2028; consumer PC lifetimes up about 20%: Gartner release, 26 Feb 2026. These are forecasts, label them.
- Gartner First Take, 2 Oct 2026: DRAM price relief from late 2027 to 1H28, bigger declines in 2028 (gartner.com/en/documents/8463745). Forecast.
- IDC: Lenovo, Dell, HP, Acer, Asus warned of 15 to 20% hikes (PCWorld). Dell 15 to 20% per TrendForce, 5 Dec 2025.
- HP CFO: RAM from about 15 to 18% of PC build cost to about 35%: Ars Technica, 25 Feb 2026.
- Sony raised US PS5 by $100 (18%), March 2026: Wccftech, 27 Mar 2026. Sony, Microsoft and Nintendo have raised console prices: Notebookcheck.
- Nvidia reportedly plans no new gaming GPU in 2026, first time in three decades: The Information via Engadget, Feb 2026. Always say "reportedly".
- Sony reportedly considering PS6 delay to 2028 or 2029: Bloomberg via TechSpot, Feb 2026. Always say "reportedly".
