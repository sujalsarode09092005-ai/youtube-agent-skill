#!/usr/bin/env python3
"""pipeline.py - one folder per video, and which skill runs next.

Every skill in the pack writes its output into the video's folder, and the next skill reads it from
there. This tool does not write scripts or titles. It reads the folder, says what is done, what is
waiting on YOU (recording, uploading, exporting), and which skill to run next with which files.

    python3 pipeline.py new "I edited 30 videos with AI"   # make the folder, print its path
    python3 pipeline.py status                             # every video and its next step
    python3 pipeline.py status ai-editing-30-videos        # one video, stage by stage
    python3 pipeline.py status ai-editing --json           # machine-readable

The root is ~/.claude/youtube/videos, or $YT_HOME/videos when YT_HOME is set.
"""
import json, os, re, sys
from datetime import date

YT_HOME = os.path.expanduser(os.environ.get("YT_HOME", "~/.claude/youtube"))
ROOT = os.path.join(YT_HOME, "videos")
VOICE = os.path.join(YT_HOME, "voice.md")
TRANSCRIPTS = ("transcript.srt", "transcript.vtt", "transcript.json")

# (key, who, done-when-any-of-these-exist, what to do, optional)
# who: "skill" means Claude runs a skill; "you" means it is waiting on the creator.
STAGES = [
    ("idea",      "you",   ["idea.md"],         "write the one-line idea and who it is for", False),
    ("viral",     "skill", ["viral.md"],        "/yt-viral - what already works in this niche", True),
    ("script",    "skill", ["script.md"],       "/yt-script - five hooks scored, then the script", False),
    ("package",   "skill", ["package.md"],      "/yt-package - title and thumbnail as one pairing", False),
    ("record",    "you",   list(TRANSCRIPTS),   "record it, then drop transcript.srt|vtt|json here", False),
    ("edit",      "skill", ["edl.md"],          "/yt-edit - edit decision list from the transcript", False),
    ("chapters",  "skill", ["chapters.md"],     "/yt-chapters - validated chapters", False),
    ("seo",       "skill", ["description.md"],  "/yt-seo - description, tags, the three queries", False),
    ("shorts",    "skill", ["shorts.md"],       "/yt-shorts - the Shorts inside it", True),
    ("publish",   "you",   ["published.md"],    "upload it, then write the URL and date in published.md", False),
    ("retention", "skill", ["retention.md"],    "/yt-retention - export retention.csv after ~48h first", False),
    ("comments",  "skill", ["comments.md"],     "/yt-comment - triage and reply", True),
]

def slugify(text):
    s = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return "-".join(s.split("-")[:6]) or "video"

def resolve(name):
    """Exact folder name, else the one folder that starts with it."""
    if not os.path.isdir(ROOT):
        return None
    if os.path.isdir(os.path.join(ROOT, name)):
        return name
    hits = [d for d in sorted(os.listdir(ROOT)) if d.startswith(name) and os.path.isdir(os.path.join(ROOT, d))]
    if len(hits) > 1:
        sys.exit(f"'{name}' matches {len(hits)} videos: {', '.join(hits)}. Give more of the name.")
    return hits[0] if hits else None

def stage_report(folder):
    path = os.path.join(ROOT, folder)
    have = set(os.listdir(path))
    rows, nxt = [], None
    for key, who, files, todo, optional in STAGES:
        found = [f for f in files if f in have]
        done = bool(found)
        # retention needs its input before the skill can run
        blocked = key == "retention" and not done and "retention.csv" not in have
        if key == "retention" and "retention.csv" in have:
            todo = "/yt-retention - read retention.csv against the transcript"
        if done:
            state = "done"
        elif nxt is None and not optional:
            state = "waiting on you" if who == "you" or blocked else "next"
        else:
            state = "optional" if optional else "todo"
        row = {"stage": key, "who": who, "state": state, "files": found or files, "todo": todo}
        rows.append(row)
        if nxt is None and state in ("next", "waiting on you"):
            nxt = row
    transcript = next((t for t in TRANSCRIPTS if t in have), None)
    return {"video": folder, "path": path, "voice": os.path.exists(VOICE),
            "transcript": transcript, "stages": rows, "next": nxt}

def cmd_new(idea):
    os.makedirs(ROOT, exist_ok=True)
    base = slug = slugify(idea)
    n = 2
    while os.path.exists(os.path.join(ROOT, slug)):
        slug, n = f"{base}-{n}", n + 1
    path = os.path.join(ROOT, slug)
    os.makedirs(path)
    with open(os.path.join(path, "idea.md"), "w") as f:
        f.write(f"# {idea}\n\nstarted: {date.today().isoformat()}\n\n"
                "## Who it is for\n\n(one person, specifically)\n\n"
                "## Feed or search\n\n(subscriber feed, or a query someone types?)\n")
    print(path)
    if not os.path.exists(VOICE):
        print(f"no voice file at {VOICE} - every skill reads it; write it first", file=sys.stderr)

def print_one(r):
    print(f"\n  {r['video']}\n  {'-' * len(r['video'])}")
    print(f"  {'voice.md':<10} {'found' if r['voice'] else 'MISSING - write it before /yt-script'}")
    for s in r["stages"]:
        mark = {"done": "x", "next": ">", "waiting on you": "!", "optional": "~", "todo": " "}[s["state"]]
        print(f"  [{mark}] {s['stage']:<10} {s['state']:<15} {s['todo'] if s['state'] != 'done' else ', '.join(s['files'])}")
    n = r["next"]
    print(f"\n  next: {n['todo'] if n else 'nothing - this video has been through every stage'}")
    print(f"  folder: {r['path']}\n")

def cmd_status(name, as_json):
    if name:
        folder = resolve(name)
        if not folder:
            sys.exit(f"no video folder matching '{name}' under {ROOT}")
        r = stage_report(folder)
        print(json.dumps(r, indent=2)) if as_json else print_one(r)
        return
    folders = sorted(d for d in os.listdir(ROOT) if os.path.isdir(os.path.join(ROOT, d))) if os.path.isdir(ROOT) else []
    reports = [stage_report(f) for f in folders]
    if as_json:
        print(json.dumps(reports, indent=2)); return
    if not reports:
        print(f"no videos under {ROOT} yet - start one with: pipeline.py new \"the idea\""); return
    width = max(len(r["video"]) for r in reports)
    for r in reports:
        n = r["next"]
        print(f"  {r['video']:<{width}}  {(n['stage'] + ': ' + n['todo']) if n else 'complete'}")

def main(argv):
    as_json = "--json" in argv
    args = [a for a in argv if a != "--json"]
    if not args or args[0] in ("-h", "--help"):
        print(__doc__); return
    if args[0] == "new":
        if len(args) < 2:
            sys.exit('usage: pipeline.py new "the idea in one line"')
        cmd_new(" ".join(args[1:]))
    elif args[0] == "status":
        cmd_status(args[1] if len(args) > 1 else None, as_json)
    else:
        sys.exit(f"unknown command '{args[0]}' - use new or status")

if __name__ == "__main__":
    main(sys.argv[1:])
