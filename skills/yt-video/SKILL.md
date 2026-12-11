---
name: yt-video
description: >-
  Take one YouTube video from idea to after it is published by running the
  other yt-* skills in order - viral, script, package, then edit, chapters,
  SEO and Shorts once it is recorded, then retention and comments once it is
  live - with each step handing its output to the next. Use for "make a
  video", "run the whole thing", "take this idea all the way", "where am I
  on my video", "what's next", or to pick a video back up later.
---

# yt-video

The other ten skills each do one job. This one runs them in order on ONE video, and keeps the
hand-offs in a folder so the chain survives between sessions.

```bash
python3 pipeline.py new "the idea in one line"   # make the video's folder
python3 pipeline.py status                       # every video and what it is waiting on
python3 pipeline.py status <slug>                # one video, stage by stage
```

## The folder is the hand-off

Every video lives in `~/.claude/youtube/videos/<slug>/`. Each stage reads the files before it and
writes exactly one file of its own. Read the earlier files before you start a stage. Never ask the
user for something an earlier stage already wrote down.

| stage | skill | reads | writes |
| --- | --- | --- | --- |
| idea | (the user) | - | `idea.md` |
| viral (optional) | `/yt-viral` | `idea.md` | `viral.md` |
| script | `/yt-script` | `idea.md`, `viral.md` | `hooks.txt`, `script.md` |
| package | `/yt-package` | `script.md` (the winning hook, the payoff) | `package.md` |
| **record** | **the user** | `script.md` | `transcript.srt` / `.vtt` / `.json` |
| edit | `/yt-edit` | the transcript | `edl.md` |
| chapters | `/yt-chapters` | the transcript, `edl.md` | `chapters.md` |
| seo | `/yt-seo` | `package.md`, `chapters.md` | `description.md` |
| shorts (optional) | `/yt-shorts` | the transcript, `edl.md` | `shorts.md` |
| **publish** | **the user** | everything above | `published.md` (URL, date) |
| retention | `/yt-retention` | `retention.csv`, the transcript | `retention.md` |
| comments (optional) | `/yt-comment` | `script.md`, pasted comments | `comments.md` |

Each `.md` file holds what that skill hands back, in the format the skill already uses, and nothing
else. Those files are the hand-off between stages.

## Running it

1. **Voice first.** If `~/.claude/youtube/voice.md` does not exist, stop and write it, the way
   `/yt-script` describes. Every stage after this reads it.
2. **Find or make the video.** If the user names an idea, run `pipeline.py new`. If they name an
   existing one, or say "where was I", run `pipeline.py status` and pick up from its `next:` line.
3. **Run one stage at a time** by following that skill's own SKILL.md (`../yt-script/SKILL.md` and
   the rest) exactly: its tools, its rules, its hand-back. Its tools sit beside it, so call
   `../yt-script/hookscore.py`, `../yt-package/title.py`, `../yt-edit/deadair.py`,
   `../yt-chapters/chapters.py`, `../yt-retention/retention.py` and `../yt-viral/swipe.py` with
   paths into the video folder.
4. **Write the stage's file, then stop at the gate.** Show the output and ask the stage's question:
   **ship it, or change it?** "Ship it" means you write the file and move to the next stage. "Change
   it" means you redo this stage. Do not run three stages and show them all at the end. A weak hook
   carried into packaging gets more expensive to fix with every stage.
5. **At a "you" stage, stop and say exactly what is needed**: "record it and drop the transcript in
   `<folder>`", "upload it and paste the URL", "after 48 hours, export retention from Studio ->
   Analytics -> Engagement". Then end the turn. Do not invent a transcript, a URL or a retention
   curve to keep the chain going.

## Carrying things forward

These are the hand-offs that make the chain worth more than running each skill on its own:

- **The hook to the title.** `/yt-package` starts from the winning hook in `script.md`. The title
  makes the promise, the first 15 seconds confirm it, and the thumbnail adds what neither of them
  says.
- **The edit to the chapters and the Shorts.** Chapters and Shorts timecodes come from the
  transcript AFTER the cuts in `edl.md`. If the user has not applied the cuts yet, say the timecodes
  are pre-edit.
- **The title to the description.** `/yt-seo` writes its three queries against the title in
  `package.md` and pastes `chapters.md` in place. If a query is missing from the title, send the
  user back to `package.md`. Do not paper over it in the description.
- **Retention back to the script.** A hook leak in `retention.md` is a `/yt-script` problem on the
  NEXT video. A flat slide is a `/yt-edit` problem. Healthy retention with low views is a
  `/yt-package` problem. Name which one in the last line of `retention.md`, so the next video's
  `idea.md` starts from it.

## What to hand back at each step

- the stage's own output, as its skill specifies
- one line: what was written to which file
- the `next:` line from `pipeline.py status`

## The gate

Nothing here publishes. This skill writes and you publish. Every output ends in a block the user
copies, and the last line of every run is the question: **ship it, or change it?**
