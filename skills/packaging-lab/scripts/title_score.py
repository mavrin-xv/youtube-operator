#!/usr/bin/env python3
"""Score YouTube title drafts against packaging rules. A lint, not a CTR prediction.

The score says whether a title breaks known rules (too long, buried keyword, hype words,
caps, thumbnail repeating the title). It cannot say which title viewers will pick; only
YouTube's Test & Compare (decided on watch time share) can. Use it to drop the weak drafts
before you spend a test slot on them.

Points (100):
  length          15  30-60 chars best; mobile cuts near 60; hard fail above 100 (YouTube limit)
  front-loaded    15  every word of --keyword inside the first 40 chars (search videos)
  concrete        10  a number, a price, a measurement or a named object count
  plain language  20  minus 10 per hype or bait phrase ("ultimate", "nobody tells you", ...)
  no exclamation  10
  no shouting     10  no ALL-CAPS word longer than 4 letters (acronyms are fine)
  word count      10  4 to 10 words
  thumbnail text  10  0 to 4 words; for --surface browse it must not repeat title words

Usage:
  python title_score.py "Why Your Tabletop Cupped" "The ULTIMATE Guide to Wood Movement!!" --keyword "tabletop cupped"
  python title_score.py --file titles.txt --keyword "tabletop" --thumb "3 FIXES" --surface search
  python title_score.py "..." --format json
  python title_score.py --file titles.txt --config my-channel.json

The word lists and thresholds below are shipped defaults. --config PATH reads the "titles" section
of a JSON file (keys as in templates/youtube-operator.example.json) and overrides them. Without
--config nothing changes.

Exit codes: 0 ok, 1 at least one title over 100 characters or containing < or >.
"""
import argparse
import json
import re
import sys

BAIT = ["ultimate", "insane", "nobody tells you", "no one tells you", "you won't believe", "mind-blowing", "mind blowing",
        "shocking", "secret", "hack", "hacks", "game changer", "game-changer", "must watch", "must-watch", "best ever",
        "crazy", "epic", "unbelievable", "gone wrong", "life-changing", "everything you need to know", "will blow your mind"]
VAGUE = ["things", "stuff", "everything", "tips and tricks", "some tips"]
STOP = set("a an the and or of to in on for with my your you i is are why how what this that it at by from vs".split())
CFG = {"front_chars": 40, "best_length": [30, 60], "bait_penalty": 10, "vague_penalty": 5,
       "max_thumb_words": 4, "word_count": [4, 10]}

def load_config(path, section):
    if not path:
        return {}
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
    except OSError as e:
        raise SystemExit(f"config: cannot read {path}: {e.strerror}")
    except ValueError as e:
        raise SystemExit(f"config: {path} is not valid JSON ({e})")
    sec = data.get(section) if isinstance(data, dict) else None
    return sec if isinstance(sec, dict) else {}


def str_list(v, key):
    if not isinstance(v, list) or not all(isinstance(x, str) and x for x in v):
        raise SystemExit(f"config: {key} must be a list of non-empty strings")
    return v


def number(v, key):
    if isinstance(v, bool) or not isinstance(v, (int, float)):
        raise SystemExit(f"config: {key} must be a number")
    return v


def apply_config(cfg):
    global BAIT, VAGUE, STOP
    if "bait" in cfg:
        BAIT = [b.lower() for b in str_list(cfg["bait"], "titles.bait")]
    if "vague" in cfg:
        VAGUE = [v.lower() for v in str_list(cfg["vague"], "titles.vague")]
    if "stop_words" in cfg:
        STOP = {w.lower() for w in str_list(cfg["stop_words"], "titles.stop_words")}
    for k in ("front_chars", "bait_penalty", "vague_penalty", "max_thumb_words"):
        if k in cfg:
            CFG[k] = number(cfg[k], "titles." + k)
    for k in ("best_length", "word_count"):
        if k in cfg:
            v = cfg[k]
            if not isinstance(v, list) or len(v) != 2:
                raise SystemExit(f"config: titles.{k} must be [min, max]")
            CFG[k] = [number(v[0], "titles." + k), number(v[1], "titles." + k)]


def content_words(s):
    return {w for w in re.findall(r"[a-z0-9$]+", s.lower()) if w not in STOP}


def score(title, keyword, thumb, surface):
    t = title.strip()
    low = t.lower()
    checks, fatal = [], []
    n = len(t)
    if n > 100:
        fatal.append(f"{n} chars, YouTube allows 100")
    if "<" in t or ">" in t:
        fatal.append("contains < or >, YouTube rejects them in titles")
    lo, hi = CFG["best_length"]
    front = CFG["front_chars"]
    pts = 15 if lo <= n <= hi else 10 if hi < n <= hi + 10 else 8 if n < lo else 4
    checks.append(("length", pts, 15, f"{n} chars" + ("" if n <= hi else f"; mobile shows about: \"{t[:hi - 3]}...\"")))
    if keyword:
        kws = keyword.lower().split()
        head = low[:front]
        if all(k in head for k in kws):
            checks.append(("front-loaded", 15, 15, f"'{keyword}' in first {front} chars"))
        elif all(k in low for k in kws):
            checks.append(("front-loaded", 7, 15, f"'{keyword}' present but after char {front}"))
        else:
            checks.append(("front-loaded", 0, 15, f"'{keyword}' missing"))
    else:
        checks.append(("front-loaded", 10, 15, "no --keyword given; for search videos pass the viewer's phrase"))
    concrete = re.search(r"\d|\$|£|€|\b(one|two|three|four|five|six|seven|eight|nine|ten)\b", low)
    checks.append(("concrete", 10 if concrete else 0, 10, "has a number or price" if concrete else "no number, price or count"))
    hits = [b for b in BAIT if re.search(r"(?<![a-z])" + re.escape(b) + r"(?![a-z])", low)]
    vague = [v for v in VAGUE if re.search(r"\b" + re.escape(v) + r"\b", low)]
    plain = max(0, 20 - CFG["bait_penalty"] * len(hits) - CFG["vague_penalty"] * len(vague))
    checks.append(("plain language", plain, 20, ("bait: " + ", ".join(hits) if hits else "no bait words") +
                   ("; vague: " + ", ".join(vague) if vague else "")))
    checks.append(("no exclamation", 0 if "!" in t else 10, 10, "has '!'" if "!" in t else "ok"))
    caps = [w for w in re.findall(r"\b[A-Z]{5,}\b", t)]
    checks.append(("no shouting", 0 if caps else 10, 10, "caps: " + ", ".join(caps) if caps else "ok"))
    wc = len(t.split())
    checks.append(("word count", 10 if CFG["word_count"][0] <= wc <= CFG["word_count"][1] else 5, 10, f"{wc} words"))
    max_thumb = CFG["max_thumb_words"]
    if thumb is None:
        checks.append(("thumbnail text", 5, 10, f"no --thumb given; plan 0-{max_thumb} words of thumbnail text with the title"))
    else:
        tw = len(thumb.split())
        overlap = content_words(thumb) & content_words(t)
        p = 10 if tw <= max_thumb else 3
        note = f"{tw} words"
        if surface == "browse" and overlap:
            p = min(p, 3)
            note += f"; repeats title words {sorted(overlap)} (browse: the thumbnail should tell the other half)"
        elif overlap:
            note += "; repeats the topic noun, fine for search"
        checks.append(("thumbnail text", p, 10, note))
    notes = []
    if t.endswith("?") and surface == "browse":
        notes.append("question title: no built-in advantage; keep it only if it is what the viewer types")
    return {"title": t, "score": sum(c[1] for c in checks), "fatal": fatal,
            "checks": [{"check": c[0], "points": c[1], "max": c[2], "note": c[3]} for c in checks], "notes": notes}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("titles", nargs="*")
    ap.add_argument("--file", help="one title per line")
    ap.add_argument("--keyword", help="the viewer's search phrase, for search videos")
    ap.add_argument("--thumb", help="planned thumbnail text")
    ap.add_argument("--surface", choices=["search", "browse"], default="search", help="where most views will come from")
    ap.add_argument("--format", choices=["md", "json"], default="md")
    ap.add_argument("--config", help="JSON file; its \"titles\" section overrides the built-in lists and thresholds")
    a = ap.parse_args()
    apply_config(load_config(a.config, "titles"))
    titles = list(a.titles)
    if a.file:
        with open(a.file, encoding="utf-8") as f:
            titles += [l.strip() for l in f if l.strip() and not l.startswith("#")]
    if not titles:
        ap.error("give at least one title")
    res = sorted((score(t, a.keyword, a.thumb, a.surface) for t in titles), key=lambda r: (bool(r["fatal"]), -r["score"]))
    if a.format == "json":
        print(json.dumps(res, indent=1, ensure_ascii=False))
    else:
        for i, r in enumerate(res, 1):
            status = "FAIL " + "; ".join(r["fatal"]) if r["fatal"] else f"{r['score']}/100"
            print(f"{i}. {status}  {r['title']}")
            for c in r["checks"]:
                if c["points"] < c["max"]:
                    print(f"     -{c['max'] - c['points']:>2}  {c['check']}: {c['note']}")
            for n in r["notes"]:
                print(f"     note: {n}")
        print("\nA lint, not a prediction. Put the top 2 or 3 into Test & Compare; watch time share picks the winner.")
    sys.exit(1 if any(r["fatal"] for r in res) else 0)


if __name__ == "__main__":
    main()
