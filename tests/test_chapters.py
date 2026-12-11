import os, tempfile, unittest
from helpers import load_module, run, run_json, sample

chapters = load_module("yt-chapters", "chapters")


class ChaptersTest(unittest.TestCase):
    def test_sample_chapters_follow_youtube_rules(self):
        r = run_json("yt-chapters", "chapters.py", sample("transcript.srt"), "--target", "4")
        ch = r["chapters"]
        self.assertTrue(r["valid"])
        self.assertEqual(len(ch), 4)
        self.assertEqual((ch[0]["start"], ch[0]["label"]), (0.0, "0:00"))
        self.assertTrue(all(c["seconds"] >= 10 for c in ch))
        starts = [c["start"] for c in ch]
        self.assertEqual(starts, sorted(starts))

    def test_boundaries_land_on_the_long_pauses(self):
        # The sample pauses 2.1s before "Put the window...", 1.6s before "So yeah" and 2.4s before
        # "Finally editing" - each chapter after the first starts on one of those cues.
        r = run_json("yt-chapters", "chapters.py", sample("transcript.srt"), "--target", "4")
        cues = {c[0]: c[2] for c in chapters.load(sample("transcript.srt"))}
        self.assertEqual([cues[c["start"]] for c in r["chapters"][1:]],
                         ["Put the window in front of you, never behind you.", "So yeah",
                          "Finally editing, which is where your retention is won or lost."])

    def test_draft_titles_are_stable_across_runs(self):
        # keywords() is a set; titles used to depend on per-process hash order.
        titles = {tuple(c["draft_title"] for c in run_json("yt-chapters", "chapters.py", sample("transcript.srt"),
                                                            env={"PYTHONHASHSEED": str(seed)})["chapters"])
                  for seed in range(6)}
        self.assertEqual(len(titles), 1, titles)

    def test_same_chapters_from_every_transcript_format(self):
        srt = run_json("yt-chapters", "chapters.py", sample("transcript.srt"))
        for name in ("transcript.vtt", "transcript.json"):
            with self.subTest(name=name):
                self.assertEqual(run_json("yt-chapters", "chapters.py", sample(name)), srt)

    def test_target_caps_the_count(self):
        r = run_json("yt-chapters", "chapters.py", sample("transcript.srt"), "--target", "3")
        self.assertEqual(len(r["chapters"]), 3)

    def test_too_few_cues(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "short.srt")
            with open(p, "w") as f:
                f.write("1\n00:00:00,000 --> 00:00:02,000\nhello there\n\n")
            proc = run("yt-chapters", "chapters.py", p)
        self.assertEqual(proc.returncode, 1)
        self.assertIn("too few cues", proc.stdout)

    def test_mmss(self):
        self.assertEqual(chapters.mmss(0), "0:00")
        self.assertEqual(chapters.mmss(75.9), "1:15")
        self.assertEqual(chapters.mmss(3725), "1:02:05")

    def test_keywords_drop_stopwords_and_short_words(self):
        self.assertEqual(chapters.keywords("The lighting is what you should fix first"),
                         {"lighting", "first"})


if __name__ == "__main__":
    unittest.main()
