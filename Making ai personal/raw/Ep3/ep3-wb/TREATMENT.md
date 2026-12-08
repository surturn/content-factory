# Episode 3 motion graphics, v2: whiteboard story (Part 1 pilot)

Style: Whiteboard Explainer (`whiteboard`). Sydney asked for "more interactivity, like a
whiteboard story" after the Dark Tech Keynote pilot (`../ep3-mg/`, kept as it is).

## Brief

- **Same constraints as v1:**
  - Sydney's voiceover.
  - 1080x1920 at 30 fps.
  - Silent inserts.
  - Each insert under 6 s.
  - The reel's own burned captions (dark plate, centred at 1180 px).
  - Every figure from the fact sheet.
- **Colour logic:** three marker colours.
  - **Black** `#23262c` for things, words and numbers.
  - **Yellow** `#F5B800` for one thing only: your phone, the S10. It is the caption yellow, and it
    is used only as a hatch, never for text on white.
  - **Red** `#c8413a` for the problem: sold out, the price.
- **Layout:** board content sits in screen 240 to 1060 px. The caption band (1100 to 1260) holds
  board only, no drawing. The board itself fills the frame, like a stage.

## What changes from v1

- **One continuous board.** The whole of Part 1 is drawn on a single whiteboard (2400 x 6700
  world units).
- **One clock for every beat.** All 17 inserts are windows into one board timeline (reel time T).
  The camera and the drawing carry on across every cut between inserts, so the cuts disappear.
- **Floating markers, no hands.** They fly in from the right edge and write each word as it is
  spoken. Two black pens can work at once.
- **Moving props:**
  - logo cards held by magnets;
  - a pin magnet for "gets pinned";
  - an eraser for "less RAM" and for "ignore AI".

## Three candidate structures

1. **A snake down the board.** Regions alternate left and right down the board. The pen draws
   the connecting arrow and the camera rides it to the next idea. Chosen: the script is a chain
   (phone, console, chip, rack, sold out, makers, buyers, the rest, your phone), and a supply
   chain is literally a line.
2. **A debate, two halves.** Your phone on the left half, the AI rack on the right, both drawn
   in parallel. Strong idea, but too cramped in a vertical frame.
3. **A timeline.** One long line, with each fact hanging off it. Weaker: the facts are about
   scale, not time.

## Logline and arc

A marker draws your phone, then draws the machine that eats its memory, then comes back for
your phone.

- **Setup:** your S10, hatched yellow, next to a PS5.
- **Turn:**
  - the arrow runs down to the AI chip, then across to a rack of 72 chips;
  - a red SOLD OUT stamp;
  - a guess with a pin magnet;
  - wafers, and the pull-back to almost 10,000 phones.
- **Who:** magnet cards for the three makers, then the buyers list.
- **The pie:** 70% to data centres, with your phone crammed into the rest.
- **Ending:**
  - your phone again, big;
  - the red price tag goes up and the eraser takes half its RAM;
  - "you can ignore AI": the eraser wipes the tag;
  - "its supply chain is not ignoring you": the red marker circles your phone.

## Benchmark

- Learn from **RSA-style whiteboard explainers**: one board, a camera that travels instead of
  cutting, writing that finishes on the word.
- Learn from **minutephysics**: one sentence, one drawing.
- Take nothing from either: no drawings, hands, music or layouts.

## Shot list (reel time T, in seconds)

| T | Beat | Board region | Camera | Writing lands on |
|---|---|---|---|---|
| 15.0 to 20.1 | L01, L02 | A: phone, PS5, cost bar | Hold, then a slight push | "fifth" (20%), "over half" (54%), "16" (16GB) |
| 20.1 to 25.1 | L03 | B: AI chip, 18 small consoles | Rides the arrow down from A | "288GB", "PS5s" |
| 25.1 to 31.8 | L04a, L04b | C: rack, 8 x 9 grid | Pull back wide, then into the rack | "72", "17" (+17TB) |
| 31.8 to 36.1 | L05 | C: red SOLD OUT stamp | Slow push (freeze) | "sold", "2026" |
| 36.1 to 41.8 | L06 | E: "how many S10s?", a big "?", comment box | Rides the arrow down | "S10s", "eats", pin magnet on "pinned" |
| 41.8 to 45.7 | L07a | F: two wafers, 1 block against 3 | Whips left | "three" (about 3x silicon) |
| 45.7 to 49.4 | L07b | G: 60 phones, yours hatched | Dives in to one phone, then pulls back | "almost 10,000" on "10,000" |
| 49.4 to 54.7 | L08 | H: "Who makes it?", 3 magnet cards | Pans right | the cards drop on "Samsung", "SK", "Micron" |
| 54.7 to 66.9 | L09a, b, c | I: buyers list | Tracks down row by row | "+$25B", "+$10B", "up to 40%", "letters of intent" |
| 66.9 to 75.7 | L10a, L10b | J: pie, 70% hatched; gadgets crammed in the rest | Whips left, then pushes in | "70%", "data centres", then each gadget on its name |
| 75.7 to 83.6 | L11, L12 | K: big phone, RAM bar, red tag | Holds, slow push | "pricier", eraser on "less RAM", eraser on "ignore", red circle on "not ignoring you" |

## Cue map

There is no music. The picture locks to the spoken words. Every draw call has a deadline
(`by`) equal to a word start from `beats/part1.json`, and the engine solves the hand speed so
the writing finishes on the word.

## Sound design

None in the inserts (Sydney's earlier choice). The style's marker hiss, magnet clicks and
eraser rub are the obvious next pass, ducked under the voice.

## Type

All board text is single-line handwriting (EMS Tech, OFL), written stroke by stroke. Titles are
at least 60 units tall, labels 32 to 50, sources 26.
