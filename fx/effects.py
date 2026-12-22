"""Turn the plan's effects (word indices) into film-time events, and check pacing."""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from fx.overlays import (MIN_VERDICT, OverlayError, caption_arrow_event, check_palette, counter_event,
                         interjection_event, load_fx, load_icons, loop_event, strip_event, tag_colour,
                         tag_spans, verdict_event)

# name: (natural seconds, does it stretch to cover the chosen words)
SCREEN = {
    "photo-wall": (2.5, True), "scroll-up": (2.5, True), "collage": (2.0, True),
    "phone-showcase": (2.5, True), "room": (2.5, True), "opening-arc": (1.8, False),
    "old-tv": (2.0, True), "size-variety": (1.8, True), "phantom-hand": (2.0, False),
    "gloomy-rewind": (1.5, False), "retro-print": (2.0, True), "tear-away": (1.2, False),
    "tear-paper": (1.6, False), "canvas-flip": (2.5, True), "paper-scraps": (1.8, False),
}
SECONDS = {name: seconds for name, (seconds, _) in SCREEN.items()}
NAMES = ("text-behind", "floating-card", "zoom-through", "counter", "caption-arrow", "interjection", "verdict",
         *SCREEN)
# Effects that can take a palette colour with "tag" (issue #18). #19, #21 and #23 add theirs.
TAGGABLE = ("text-behind", "floating-card", "counter", "caption-arrow", "interjection")
# Effects that can dim and blur the picture behind them with "focus": true (issue #20).
FOCUSABLE = ("floating-card", "counter")
NEEDS_TEXT = ("text-behind", "floating-card", "retro-print", "caption-arrow", "interjection")
NEEDS_PICTURES = ("photo-wall", "scroll-up", "collage", "phone-showcase", "room", "canvas-flip")
# These hide the speaker; together they may take at most a fifth of the video.
COVERS = NEEDS_PICTURES
MAX_HIDDEN = 0.2
PICTURES = (".png", ".jpg", ".jpeg", ".webp")
TEARS = ("tear-away", "tear-paper")
INTENTS = ("emphasis", "proof", "pattern-break", "transition")
MIN_HOLD = 1.2        # seconds a text effect stays up, so it can be read
ZOOM_SECONDS = 0.45   # zoom-through may pass 115% only for under 0.5 s
MAX_GAP = 10.0
MIN_STEP = 3.0
STRIP_HOLD = 4.0      # s the strip stays after its last icon
PACED_ONLY = ("icon", "loop", "verdict")   # count for the 10 s rule, exempt from the 3 s rule


class EffectError(Exception):
    pass


@dataclass(frozen=True)
class FxEvent:
    name: str
    intent: str
    start: float
    end: float
    text: str | None
    asset: str | None
    assets: tuple[str, ...] = ()
    page: str | None = None   # tear effects: the picture torn away (default: the frame before)
    extra: dict = field(default_factory=dict, compare=False)   # what the renderers draw from


def _runs(first: int, last: int, played: list[tuple[int, object]]) -> list[tuple]:
    """(first segment, last segment) of every place where words first..last
    play in order with nothing else in between."""
    runs = []
    for i, (w, seg) in enumerate(played):
        if w != first:
            continue
        j = i
        while played[j][0] != last:
            nxt = played[j + 1][0] if j + 1 < len(played) else None
            if nxt is None or not played[j][0] < nxt <= last:
                break
            j += 1
        if played[j][0] == last:
            runs.append((seg, played[j][1]))
    return runs


def word_span(label: str, entry: dict, words: list[dict], segs: list) -> tuple[float, float]:
    """Film time of words entry["first"]..entry["last"]."""
    played = [(i, s) for s in segs for i in s.words]
    kept = {i for i, _ in played}
    first, last = entry["first"], entry.get("last", entry["first"])
    for i in (first, last):
        if i not in kept:
            raise EffectError(f"{label}: word {i} was cut from the film")
    runs, nth = _runs(first, last, played), entry.get("occurrence", 1)
    if not 1 <= nth <= len(runs):
        raise EffectError(f"{label}: words {first}-{last} do not play back to back "
                          f"(occurrence {nth}); a moved or repeated hook splits them")
    a, b = runs[nth - 1]
    return (a.at + max(0.0, words[first]["start"] - a.src_in),
            b.at + min(b.length, words[last]["end"] - b.src_in))


def resolve_effects(plan: dict, words: list[dict], segs: list) -> list[FxEvent]:
    total = segs[-1].at + segs[-1].length if segs else 0.0
    palette = _palette(plan)
    events = []
    for fx in plan.get("effects", []):
        name, intent, text = fx.get("name"), fx.get("intent"), fx.get("text")
        if name not in NAMES:
            raise EffectError(f"unknown effect {name!r}; known: {', '.join(NAMES)}")
        if intent not in INTENTS:
            raise EffectError(f"{name}: intent must be one of {', '.join(INTENTS)}, not {intent!r}")
        if name in NEEDS_TEXT and not text:
            raise EffectError(f"{name}: needs text")
        assets = tuple(fx.get("assets") or ([fx["asset"]] if fx.get("asset") else []))
        if name in NEEDS_PICTURES and not assets:
            raise EffectError(f'{name}: needs "assets", picture files inside the episode folder')
        if bad := [a for a in assets if Path(a).suffix.lower() not in PICTURES]:
            raise EffectError(f"{name}: not a picture: {', '.join(bad)}")
        # A piece that opens on a tear has no frame before it: "page" names the picture the
        # viewer saw last (the end of the previous piece), so that is what tears away.
        page = fx.get("page")
        if page and name not in TEARS:
            raise EffectError(f'{name}: "page" is for {" and ".join(TEARS)} only')
        if page and Path(page).suffix.lower() not in PICTURES:
            raise EffectError(f"{name}: page is not a picture: {page}")

        tag = fx.get("tag")
        if tag is not None and name not in TAGGABLE:
            raise EffectError(f"{name}: takes no tag; tags colour {', '.join(TAGGABLE)}")
        focus = fx.get("focus", False)
        if focus not in (True, False):
            raise EffectError(f'{name}: "focus" is true or false, not {focus!r}')
        if focus and name not in FOCUSABLE:
            raise EffectError(f"{name}: takes no focus; focus dims the picture behind {', '.join(FOCUSABLE)}")

        extra: dict = {}
        if name == "interjection":
            start, end, extra = _interjection(fx, words, segs)
        else:
            start, end = word_span(name, fx, words, segs)
        if name == "interjection":
            pass   # its hold comes from the text (interjection_hold)
        elif name == "counter":
            end, extra = _counter(fx, words, start, end)
        elif name == "caption-arrow":
            end, extra = _caption_arrow(fx, start, total)
        elif name == "verdict":
            end, extra = _verdict(fx, start, end)
        elif name == "zoom-through":
            end = start + ZOOM_SECONDS
        elif name in SCREEN:
            seconds, stretches = SCREEN[name]
            end = max(end, start + seconds) if stretches else start + seconds
        else:
            end = max(end, start + MIN_HOLD)
        if tag is not None:
            try:
                extra = {**extra, "accent": tag_colour(tag, palette, "")}
            except OverlayError as e:
                raise EffectError(f"{name}: {e}") from None
        if focus:
            extra = {**extra, "focus": True}
        events.append(FxEvent(name, intent, round(start, 3), round(min(end, total), 3),
                              text, fx.get("asset"), assets, page, extra))
    return sorted(events, key=lambda e: e.start)


def focus_spans(events: list[FxEvent]) -> list[tuple[float, float]]:
    """(start, end) of every effect that dims and blurs the picture behind it."""
    return [(e.start, e.end) for e in events if e.extra.get("focus")]


def resolve_strip(plan: dict, words: list[dict], segs: list, total: float
                  ) -> tuple[dict | None, dict | None, list[FxEvent]]:
    """The plan's "icons" and "loop" as the strip event, the ring event and pacing events.
    Each icon shows at the film start of its word "first"; the ring opens and closes at the
    starts of its words "open" and "close"."""
    start_of = lambda label, i, nth=1: word_span(label, {"first": i, "last": i, "occurrence": nth},  # noqa: E731
                                                 words, segs)[0]
    loop, pacing = None, []
    if spec := plan.get("loop"):
        if "open" not in spec or "close" not in spec:
            raise EffectError('loop: needs "open" and "close", word indices')
        a, b = start_of("loop open", spec["open"]), start_of("loop close", spec["close"])
        try:
            loop = loop_event(a, b, total)
        except OverlayError as e:
            raise EffectError(str(e)) from None
        pacing += [FxEvent("loop", "transition", a, a + 0.4, None, None),
                   FxEvent("loop", "transition", b, b + 0.4, None, None)]
    items = []
    for number, entry in enumerate(plan.get("icons", []), 1):
        label = f"icons {number}"
        if "first" not in entry or "icon" not in entry:
            raise EffectError(f'{label}: needs "first" and "icon"')
        t = start_of(label, entry["first"], entry.get("occurrence", 1))
        items.append((t, entry["icon"], entry.get("label", "")))
        try:
            strip_event(items[-1:], t + 1, load_icons())      # name the entry that is wrong
        except OverlayError as e:
            raise EffectError(f"{label}: {e}") from None
        pacing.append(FxEvent("icon", "proof", round(t, 3), round(t + 0.5, 3), entry["icon"], None))
    strip = None
    if items:
        end = min(total, max(items[-1][0] + STRIP_HOLD, loop["end"] if loop else 0.0))
        try:
            strip = strip_event(items, end, load_icons())
        except OverlayError as e:
            raise EffectError(f"icons: {e}") from None
    return strip, loop, pacing


def check_strip(strip: dict | None, loop: dict | None, events: list[FxEvent]) -> list[str]:
    """The strip and ring sit just above the captions: footage takes the picture and the
    caption-arrow's line sits in the same band, so neither may run with them."""
    spans = [(x["start"], x["end"]) for x in (strip, loop) if x]
    if not spans:
        return []
    a, b = min(s for s, _ in spans), max(e for _, e in spans)
    return [f"icon strip and {e.name} overlap at {max(a, e.start):.1f}s" for e in events
            if e.name in ("footage", "caption-arrow") and e.start < b - 1e-3 and a < e.end - 1e-3]


def _palette(plan: dict) -> dict:
    try:
        return check_palette(plan.get("palette", {}), load_fx()["palette_ground"])
    except OverlayError as e:
        raise EffectError(str(e)) from None


def resolve_tag_words(plan: dict, words: list[dict], segs: list) -> list[dict]:
    """The plan's tag_words as film-time spans: [{start, end, color}], for caption colours."""
    palette, spans = _palette(plan), []
    for number, entry in enumerate(plan.get("tag_words", []), 1):
        label = f"tag_words {number}"
        if "first" not in entry or "tag" not in entry:
            raise EffectError(f'{label}: needs "first" and "tag"')
        start, end = word_span(label, entry, words, segs)
        spans.append((start, end, entry["tag"]))
    try:
        return tag_spans(spans, palette)
    except OverlayError as e:
        raise EffectError(f"tag_words: {e}") from None


def _interjection(fx: dict, words: list[dict], segs: list) -> tuple[float, float, dict]:
    """Starts 0.05 s after word "after" ends in the film; it takes no first or last."""
    if "first" in fx or "last" in fx:
        raise EffectError('interjection: use "after" (the word it follows), not "first" or "last"')
    if "after" not in fx:
        raise EffectError('interjection: needs "after", the word it follows')
    span = {"first": fx["after"], "last": fx["after"], "occurrence": fx.get("occurrence", 1)}
    start = word_span("interjection", span, words, segs)[1] + 0.05
    try:
        ev = interjection_event(start, fx["text"], tag=fx.get("tag"))
    except OverlayError as e:
        raise EffectError(f"interjection: {e}") from None
    return ev["start"], ev["end"], {"tag": ev["tag"]}


def _verdict(fx: dict, start: float, end: float) -> tuple[float, dict]:
    """Held from word "first" to word "last", at least long enough to read."""
    if not fx.get("verdict"):
        raise EffectError('verdict: needs "verdict", one of VERIFIED, UNVERIFIED, SATIRE, OPINION')
    try:
        ev = verdict_event(start, max(end, start + MIN_VERDICT), fx["verdict"], fx.get("note", ""))
    except OverlayError as e:
        raise EffectError(f"verdict: {e}") from None
    return ev["end"], {"verdict": ev["verdict"], "colour": ev["colour"], "note": ev["note"]}


def _caption_arrow(fx: dict, start: float, total: float) -> tuple[float, dict]:
    """Held from word "first" to the end of the video."""
    try:
        ev = caption_arrow_event(start, total, fx["text"], load_fx()["caption_arrow"], tag=fx.get("tag"))
    except OverlayError as e:
        raise EffectError(f"caption-arrow: {e}") from None
    return total, {key: ev[key] for key in ("tag", "draw", "size", "text_y", "curve", "head", "text_box")}


def _counter(fx: dict, words: list[dict], start: float, end: float) -> tuple[float, dict]:
    """A counter runs from word "first" and lands on the start of word "last"."""
    if fx.get("last") is None or fx["last"] == fx["first"]:
        raise EffectError('counter: needs "last", the word the number lands on, after "first"')
    for key in ("from", "to"):
        if isinstance(fx.get(key), bool) or not isinstance(fx.get(key), (int, float)):
            raise EffectError(f'counter: needs a number in "{key}"')
    said = words[fx["last"]]
    land = end - (said["end"] - said["start"])
    try:
        ev = counter_event(start, land, fx["from"], fx["to"], end=max(end, land + MIN_HOLD),
                           prefix=fx.get("prefix", ""), suffix=fx.get("suffix", ""),
                           decimals=fx.get("decimals", 0), label=fx.get("label", ""), tag=fx.get("tag"))
    except OverlayError as e:
        raise EffectError(f"counter: {e}") from None
    return ev["end"], {key: ev[key] for key in ("label", "tag", "steps")}


def check_effects(events: list[FxEvent], total: float) -> list[str]:
    """Problems with pacing: something changes at least every 10 s, at most
    one new effect per 3 s."""
    events = sorted(events, key=lambda e: e.start)
    problems, quiet_from = [], 0.0
    for e in events:
        if e.start - quiet_from > MAX_GAP:
            problems.append(f"nothing happens from {quiet_from:.1f}s to {e.start:.1f}s "
                            f"(limit {MAX_GAP:.0f}s)")
        quiet_from = max(quiet_from, e.end)
    if total - quiet_from > MAX_GAP:
        problems.append(f"nothing happens from {quiet_from:.1f}s to the end at {total:.1f}s "
                        f"(limit {MAX_GAP:.0f}s)")
    for a, b in zip(events, events[1:]):
        # Footage moments may follow each other closely, and so may the icon strip's beats;
        # a verdict sits on top of whatever demo it stamps.
        if b.start - a.start < MIN_STEP and not a.name == b.name == "footage" \
                and not {a.name, b.name} & set(PACED_ONLY):
            problems.append(f"{a.name} at {a.start:.1f}s and {b.name} at {b.start:.1f}s start "
                            f"within {MIN_STEP:.0f}s")
    screens = [e for e in events if e.name in SCREEN]
    for a, b in zip(screens, screens[1:]):
        if b.start < a.end - 1e-3:
            problems.append(f"{a.name} and {b.name} overlap at {b.start:.1f}s")
    # One stamp at a time in the top right.
    stamps = [e for e in events if e.name == "verdict"]
    for a, b in zip(stamps, stamps[1:]):
        if b.start < a.end - 1e-3:
            problems.append(f"verdict and verdict overlap at {b.start:.1f}s")
    # A counter sits in the floating card's slot (top left).
    slot = [e for e in events if e.name in ("counter", "floating-card")]
    for i, a in enumerate(slot):
        for b in slot[i + 1:]:
            if "counter" in (a.name, b.name) and b.start < a.end - 1e-3 and a.start < b.end - 1e-3:
                problems.append(f"{a.name} and {b.name} overlap at {max(a.start, b.start):.1f}s")
    # Footage takes the picture, so nothing else may run with it.
    foot = [e for e in events if e.name == "footage"]
    clash = ("footage", "text-behind", "floating-card", "counter", "caption-arrow", *SCREEN)
    for f in foot:
        for e in events:
            if e is not f and e.name in clash and (e.name != "footage" or e.start >= f.start) \
                    and e.start < f.end - 1e-3 and f.start < e.end - 1e-3:
                problems.append(f"footage and {e.name} overlap at {max(e.start, f.start):.1f}s")
    # The outro: one caption-arrow, and nothing starts after it.
    arrows = [e for e in events if e.name == "caption-arrow"]
    if len(arrows) > 1:
        problems.append(f"{len(arrows)} caption-arrows; a video ends with one caption-arrow")
    if arrows:
        first = arrows[0]
        for e in events:
            if e is not first and e.start > first.start + 1e-3 and e.name != "caption-arrow":
                problems.append(f"nothing may start after caption-arrow at {first.start:.1f}s")
                break
    hidden = sum(e.end - e.start for e in events if e.name in COVERS)
    if total and hidden > total * MAX_HIDDEN + 1e-3:
        problems.append(f"the speaker is hidden for {hidden:.1f}s of {total:.1f}s "
                        f"(limit {MAX_HIDDEN:.0%})")
    return problems


def missing_assets(events: list[FxEvent], content: Path) -> list[str]:
    wanted = dict.fromkeys([a for e in events for a in e.assets] + [e.page for e in events if e.page])
    return [a for a in wanted if not (content / a).is_file()]
