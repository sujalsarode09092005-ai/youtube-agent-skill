#!/usr/bin/env python3
"""deadair.py - an edit decision list from a timestamped transcript.

    python3 deadair.py transcript.srt            # or .vtt, or whisper .json
    python3 deadair.py transcript.srt --floor 0.35 --json

Finds three things and prints the cuts as a list you can act on, newest problem first:
  DEAD    gaps between spoken cues longer than the floor
  FILLER  cues that are only filler ("um", "so yeah", "basically")
  REPEAT  a sentence restarted - the second take of the same opening, even when the wording only
          partly matches (a word swapped, a contraction, a take abandoned after three words)

WHAT IT DOES NOT DO. It does not cut the file. It prints an EDL, the total it would remove, and the
runtime you would land on, and you apply it in whatever editor you use. Nothing here touches media.
"""
import difflib, json, os, re, sys

FILLER_ONLY = re.compile(r"^[\s,.-]*((um+|uh+|er+|ah+|so|okay|ok|right|yeah|like|anyway|basically|"
                         r"actually|you know|i mean|let me see|hold on)[\s,.-]*)+$", re.I)

def parse_ts(s):
    s = s.strip().replace(",", ".")
    p = s.split(":")
    return int(p[0]) * 3600 + int(p[1]) * 60 + float(p[2]) if len(p) == 3 else int(p[0]) * 60 + float(p[1])

def load(path):
    with open(path, encoding="utf-8", errors="replace") as fh: raw = fh.read()
    if path.endswith(".json"):
        d = json.loads(raw)
        segs = d.get("segments", d if isinstance(d, list) else [])
        return [(float(s["start"]), float(s["end"]), (s.get("text") or "").strip()) for s in segs]
    cues, cur = [], None
    for line in raw.splitlines():
        m = re.match(r"\s*(\d[\d:.,]+)\s*-->\s*(\d[\d:.,]+)", line)
        if m:
            cur = [parse_ts(m.group(1)), parse_ts(m.group(2)), []]
            cues.append(cur)
        elif cur is not None and line.strip() and not line.strip().isdigit():
            cur[2].append(line.strip())
    return [(a, b, " ".join(t)) for a, b, t in cues if t]

# Contractions are expanded so "here's" and "here is", or "I'd" and "I would", compare equal - a
# second take very often says the same words with or without the contraction.
CONTRACTIONS = [(r"\bwon't\b", "will not"), (r"\bcan't\b", "can not"), (r"n't\b", " not"),
                (r"'re\b", " are"), (r"'ve\b", " have"), (r"'ll\b", " will"), (r"'d\b", " would"),
                (r"\bi'm\b", "i am"), (r"\blet's\b", "let us"),
                (r"\b(here|there|that|what|it|he|she|who|where)'s\b", r"\1 is")]

def norm(t):
    t = t.lower().replace("\u2019", "'").replace("-", " ")
    for pat, rep in CONTRACTIONS:
        t = re.sub(pat, rep, t)
    return re.sub(r"[^a-z ]", "", t).split()

# Words a speaker throws in front of a second attempt ("so", "okay so", "sorry") - stripped from the
# opening of both takes before they are compared, so "So the first thing" and "The first thing"
# line up.
LEAD_IN = {"um", "umm", "uh", "uhh", "er", "ah", "so", "okay", "ok", "right", "and", "but", "well",
           "sorry", "no", "wait", "like", "yeah", "anyway", "alright", "now"}
OPENING = 8  # how many words of each take's opening are compared
# Openings made only of these ("this is the", "i want to") are how ordinary sentences start, so a
# shared three-word start counts as a restart only when it holds at least one word not in here.
COMMON = set("a an the this that these those it its is are was were be i am you your we "
             "our they he she my me to of in on at for with and or but so if do does did have has had "
             "can will would just going gonna want what how why here there".split())

def opening(t):
    w = norm(t)
    while w and w[0] in LEAD_IN: w = w[1:]
    return w[:OPENING]

def retake(prev, cur):
    """The shared opening if cur restarts prev, else None.

    A retake rarely repeats word for word: the second attempt swaps a word ("need" for "want"),
    drops one, or finishes what the first take abandoned after three words. So this compares the
    first eight words of each take, after the lead-ins, and calls it a restart when either
      - the takes start with the same four words, or the same three when one of them is not a
        COMMON word, or
      - the openings share at least four words in order and line up at least 60%, counted
        against the shorter opening, with the first matched words inside the first two of each.
    """
    a, b = opening(prev), opening(cur)
    if len(a) < 3 or len(b) < 3: return None
    k = 0
    while k < min(len(a), len(b)) and a[k] == b[k]: k += 1
    if k >= 4 or (k == 3 and any(w not in COMMON for w in a[:3])): return a[:k]
    sm = difflib.SequenceMatcher(None, a, b, autojunk=False)
    blocks = [m for m in sm.get_matching_blocks() if m.size]
    shared = sum(m.size for m in blocks)
    if blocks and blocks[0].a <= 1 and blocks[0].b <= 1 and shared >= 4 and shared / min(len(a), len(b)) >= 0.6:
        return [w for m in blocks for w in a[m.a:m.a + m.size]]
    return None

def find_cuts(cues, floor=0.45):
    """The EDL for a list of (start, end, text) cues, sorted by start."""
    cuts = []
    for i, (s, e, t) in enumerate(cues):
        if FILLER_ONLY.match(t):
            cuts.append({"kind": "FILLER", "start": s, "end": e, "why": t.strip()[:48]})
        if i:
            gap = s - cues[i - 1][1]
            if gap > floor:
                keep = floor / 2
                cuts.append({"kind": "DEAD", "start": round(cues[i - 1][1] + keep, 3),
                             "end": round(s - keep, 3), "why": f"{gap:.2f}s gap"})
        # A restart is compared against the last cue that was actually SPEECH. Comparing against
        # the literal previous cue misses every retake with an "um" between the two attempts, which
        # is most of them.
        if t.strip() and not FILLER_ONLY.match(t):
            j = i - 1
            while j >= 0 and (FILLER_ONLY.match(cues[j][2]) or not cues[j][2].strip()): j -= 1
            if j >= 0:
                same = retake(cues[j][2], t)
                if same:
                    cuts.append({"kind": "REPEAT", "start": cues[j][0], "end": cues[j][1],
                                 "why": f'restart of "{" ".join(same[:6])}"'})
    cuts = [c for c in cuts if c["end"] > c["start"]]
    cuts.sort(key=lambda c: c["start"])
    return cuts

def main():
    a = sys.argv[1:]
    as_json = "--json" in a; a = [x for x in a if x != "--json"]
    floor = float(a[a.index("--floor") + 1]) if "--floor" in a else 0.45
    a = [x for x in a if not x.startswith("--") and not re.match(r"^[\d.]+$", x)]
    if not a or not os.path.exists(a[0]): print(__doc__); sys.exit(1)
    cues = load(a[0])
    if not cues: print("no cues found - is this an srt, vtt or whisper json?"); sys.exit(1)
    dur = cues[-1][1]
    cuts = find_cuts(cues, floor)
    removed = sum(c["end"] - c["start"] for c in cuts)
    if as_json:
        print(json.dumps({"source": a[0], "duration": dur, "cuts": cuts,
                          "removed": round(removed, 3), "out": round(dur - removed, 3)}, indent=1)); return
    print(f"\n  {a[0]}   {dur:.2f}s in, {len(cues)} cues, dead-air floor {floor}s\n")
    for c in cuts:
        print(f"    {c['kind']:<7} {c['start']:8.2f} -> {c['end']:8.2f}   {c['end']-c['start']:5.2f}s   {c['why']}")
    print(f"\n  {len(cuts)} cuts, {removed:.2f}s removed, {dur - removed:.2f}s out "
          f"({removed / dur * 100:.1f}% shorter)\n")

if __name__ == "__main__":
    main()
