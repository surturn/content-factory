"""Draft the content-aware edit plan for one video (rules.md, rule 1).

    python plan_edit.py "Why ME/Reel1" take1.mp4     write a draft to work/plans/take1.json
    python plan_edit.py "Why ME/Reel1" take1.mp4 --show    print the review sheet of the current plan
    python plan_edit.py "Why ME/Reel1" take1.mp4 --force   redraft, even over a reviewed plan

The draft is heuristics only: sentences, likely retakes and false starts,
hook candidates and emphasis words. Claude then reads the transcript, fixes the
plan by hand (keep / drop, hook, emphasis) and sets "reviewed": true.
build_short.py refuses an unreviewed plan.

Plan format (content/<Project>/<Episode>/work/plans/<stem>.json):
{
  "reviewed": false,
  "sentences": [{"id": 1, "first": 0, "last": 11, "start": 0.0, "end": 3.1,
                 "text": "...", "keep": true, "note": ""}],
  "hook": null,              sentence id played first as the cold open
  "hook_repeat": false,      true: it also stays in its original place
  "hook_candidates": [4, 9, 2],
  "emphasis": [5, 17, 40],   word indices (into the transcript) to highlight
  "drop_words": [[30, 33]],  word index ranges cut inside kept sentences (restarts, stumbles)
  "look": null,              remotion engine: "natural", "soft", "studio", "solid" or
                             {"preset": "studio", "accent": "#00e0ff"}; no default
  "effects": [],             [{"name": "text-behind", "intent": "emphasis",
                               "first": 12, "last": 17, "text": "NO NEW\\nGPU"}]
                             full-screen effects and their "assets" pictures: CLAUDE.md
  "notes": ""
}
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from difflib import SequenceMatcher
from pathlib import Path

from factory import ROOT, ensure_layout, episode_name, resolve_episode
from fx.status import move

TEMPLATE = ROOT / "template-short"
CFG = json.loads((TEMPLATE / "template.json").read_text(encoding="utf-8"))

STOP = set("""a an the and or but so if then than that this these those to of in on at for
with from by as is are was were be been being it its it's i i'm i've me my we our you your
he she they them their there here what when where which who whom how why not no yes do does
did done have has had just really very also into out up down over about like can could would
should will going gonna get got make made one some any all more most much many thing things
""".split())
STRONG = set("""never always secret mistake stop wrong truth nobody everyone everybody biggest
best worst only free fast faster hours minutes money broke rich fail failed failing win won
crazy insane simple easy hard proof result results why how stopped quit""".split())


def norm(w: str) -> str:
    return re.sub(r"[^\w']+", "", w.lower())


def split_sentences(words: list[dict], fillers: set[str]) -> list[dict]:
    sents, cur = [], []
    for i, w in enumerate(words):
        if cur and w["start"] - words[cur[-1]]["end"] > 0.7:
            sents.append(cur)
            cur = []
        cur.append(i)
        if w["word"].rstrip()[-1:] in ".?!":
            sents.append(cur)
            cur = []
    if cur:
        sents.append(cur)
    out = []
    for n, idx in enumerate(sents, 1):
        text = " ".join(words[i]["word"] for i in idx)
        out.append({"id": n, "first": idx[0], "last": idx[-1],
                    "start": words[idx[0]]["start"], "end": words[idx[-1]]["end"],
                    "text": text, "keep": True, "note": ""})
    return out


def tokens(s: dict, words: list[dict], fillers: set[str]) -> list[str]:
    return [t for t in (norm(words[i]["word"]) for i in range(s["first"], s["last"] + 1))
            if t and t not in fillers]


def mark_retakes(sents: list[dict], words: list[dict], fillers: set[str]) -> None:
    for i, a in enumerate(sents):
        ta = tokens(a, words, fillers)
        if not ta:
            a["keep"], a["note"] = False, "only fillers"
            continue
        for b in sents[i + 1:i + 4]:
            tb = tokens(b, words, fillers)
            if not tb:
                continue
            sim = SequenceMatcher(None, ta, tb).ratio()
            same_start = len(ta) >= 2 and ta[:2] == tb[:2] and len(ta) <= len(tb)
            if sim >= 0.6 or (same_start and sim >= 0.35):
                a["keep"], a["note"] = False, f"likely retake of #{b['id']} (similarity {sim:.2f})"
                break
        else:
            ends_clean = words[a["last"]]["word"].rstrip()[-1:] in ".?!"
            if len(ta) <= 3 and not ends_clean and a is not sents[-1]:
                a["keep"], a["note"] = False, "likely false start"


def find_restarts(sents: list[dict], words: list[dict], fillers: set[str]) -> list[list[int]]:
    """Inside a kept sentence, a phrase that starts, breaks off and starts again
    ("every silence, every, every silence and ...") keeps only the last start."""
    drops = []
    for s in sents:
        if not s["keep"]:
            continue
        idx = [i for i in range(s["first"], s["last"] + 1) if norm(words[i]["word"]) not in fillers]
        toks = [norm(words[i]["word"]) for i in idx]
        k = 0
        while k < len(toks) - 2:
            restart = None
            for j in range(k + 1, min(k + 6, len(toks) - 1)):
                if toks[j] == toks[k] and toks[j + 1] == toks[k + 1] if j + 1 < len(toks) else False:
                    restart = j
            if restart is None and k + 1 < len(toks) and toks[k] == toks[k + 1]:
                restart = k + 1  # stutter: "every, every"
            if restart is not None:
                drops.append([idx[k], idx[restart] - 1])
                k = restart
            else:
                k += 1
    return drops


def hook_score(s: dict, words: list[dict], fillers: set[str]) -> float:
    toks = tokens(s, words, fillers)
    if not 4 <= len(toks) <= 18:
        return -1
    score = 0.0
    score += 3 * any(any(c.isdigit() for c in t) for t in toks)
    score += 2 * s["text"].rstrip().endswith("?")
    score += 2 * any(t in ("you", "your", "you're") for t in toks)
    score += 2 * sum(t in STRONG for t in toks)
    score += 1 if 6 <= len(toks) <= 14 else 0
    return score


def pick_emphasis(s: dict, words: list[dict], fillers: set[str]) -> list[int]:
    cands = []
    for i in range(s["first"], s["last"] + 1):
        t = norm(words[i]["word"])
        if not t or t in fillers or t in STOP:
            continue
        digit = any(c.isdigit() for c in t)
        if digit or len(t) >= 6 or t in STRONG:
            cands.append((3 if digit else 2 if t in STRONG else 1, len(t), i))
    cands.sort(reverse=True)
    return sorted(i for *_, i in cands[:2])


def draft(words: list[dict]) -> dict:
    fillers = set(CFG["cuts"]["fillers"])
    sents = split_sentences(words, fillers)
    mark_retakes(sents, words, fillers)
    drops = find_restarts(sents, words, fillers)
    for a, b in drops:
        for s in sents:
            if s["first"] <= a <= s["last"]:
                s["note"] = (s["note"] + "; " if s["note"] else "") + f"restart cut: words {a}-{b}"
    kept = [s for s in sents if s["keep"]]
    ranked = sorted(kept, key=lambda s: hook_score(s, words, fillers), reverse=True)
    emphasis = [i for s in kept for i in pick_emphasis(s, words, fillers)]
    return {
        "reviewed": False,
        "sentences": sents,
        "hook": None,
        "hook_repeat": False,
        "hook_candidates": [s["id"] for s in ranked[:3] if hook_score(s, words, fillers) >= 0],
        "emphasis": emphasis,
        "drop_words": drops,
        "look": None,
        "effects": [],
        "notes": "",
    }


def fmt(t: float) -> str:
    return f"{int(t // 60)}:{t % 60:05.2f}"


def show(plan: dict, words: list[dict], index: bool = False) -> None:
    em = set(plan.get("emphasis", []))
    dropped = {i for a, b in plan.get("drop_words", []) for i in range(a, b + 1)}
    print(f"reviewed: {plan.get('reviewed')}   hook: {plan.get('hook')}"
          f" (repeat: {plan.get('hook_repeat')})   candidates: {plan.get('hook_candidates')}")
    print(f"look: {plan.get('look')}   effects: "
          + (", ".join(f"{e['name']}@{e['first']}" for e in plan.get("effects", [])) or "none"))
    kept = 0.0
    for s in plan["sentences"]:
        flag = "KEEP" if s["keep"] else "drop"
        if s["keep"]:
            kept += s["end"] - s["start"]
        hook = " HOOK" if s["id"] == plan.get("hook") else ""
        text = " ".join(
            (f"~{words[i]['word']}~" if i in dropped else
             f"*{words[i]['word']}*" if i in em else words[i]["word"])
            + (f"[{i}]" if index else "")
            for i in range(s["first"], s["last"] + 1))
        note = f"   <- {s['note']}" if s.get("note") else ""
        print(f"#{s['id']:<3} {fmt(s['start'])}-{fmt(s['end'])} {flag}{hook}  {text}{note}")
    print(f"kept speech about {kept:.1f}s (before silence and filler cuts); "
          f"*word* = emphasis, ~word~ = cut")
    if plan.get("notes"):
        print(f"notes: {plan['notes']}")


def main() -> int:
    ap = argparse.ArgumentParser(description="draft or show a content-aware edit plan")
    ap.add_argument("project")
    ap.add_argument("raw", help="video file name in the episode's raw/ (or its stem)")
    ap.add_argument("--show", action="store_true")
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--index", action="store_true", help="show word indices for editing the plan")
    args = ap.parse_args()

    content = resolve_episode(args.project)
    dirs = ensure_layout(content)
    stem = Path(args.raw).stem
    tr = dirs["transcripts"] / f"{stem}.json"
    if not tr.exists():
        sys.exit(f'no transcript {tr.relative_to(ROOT)}: run python batch_transcribe.py "{episode_name(content)}"')
    words = json.loads(tr.read_text(encoding="utf-8"))
    path = dirs["plans"] / f"{stem}.json"

    if args.show:
        if not path.exists():
            sys.exit(f"no plan yet: python plan_edit.py \"{episode_name(content)}\" {args.raw}")
        show(json.loads(path.read_text(encoding="utf-8")), words, args.index)
        return 0

    if path.exists() and not args.force:
        old = json.loads(path.read_text(encoding="utf-8"))
        if old.get("reviewed"):
            sys.exit(f"{path.relative_to(ROOT)} is already reviewed; use --force to redraft")
    plan = draft(words)
    move(content, stem, "planned")
    path.write_text(json.dumps(plan, indent=1, ensure_ascii=False), encoding="utf-8")
    print(f"draft  {path.relative_to(ROOT)}  (review it, then set \"reviewed\": true)")
    show(plan, words, args.index)
    return 0


if __name__ == "__main__":
    sys.exit(main())
