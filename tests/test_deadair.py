import json, os, tempfile, unittest
from helpers import load_module, run, run_json, sample

deadair = load_module("yt-edit", "deadair")


class ParseTest(unittest.TestCase):
    def test_parse_ts(self):
        self.assertEqual(deadair.parse_ts("00:01:02,500"), 62.5)
        self.assertEqual(deadair.parse_ts("01:00:00.250"), 3600.25)
        self.assertEqual(deadair.parse_ts("02:03.5"), 123.5)

    def test_srt_vtt_and_whisper_json_load_the_same_cues(self):
        srt = deadair.load(sample("transcript.srt"))
        vtt = deadair.load(sample("transcript.vtt"))
        whisper = deadair.load(sample("transcript.json"))
        self.assertEqual(len(srt), 22)
        self.assertEqual(srt, vtt)
        self.assertEqual(srt, whisper)
        self.assertEqual(srt[0], (0.0, 3.2, "Most people starting a channel buy the wrong gear first."))

    def test_multiline_cue_text_is_joined(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "t.srt")
            with open(p, "w") as f:
                f.write("1\n00:00:00,000 --> 00:00:02,000\nfirst line\nsecond line\n\n")
            self.assertEqual(deadair.load(p), [(0.0, 2.0, "first line second line")])


class RetakeTest(unittest.TestCase):
    RETAKES = [
        # exact restart, the old behaviour
        ("I want to show you the menu settings", "I want to show you the menu settings again"),
        # lead-in word in front of the first take
        ("So the key light should sit", "The key light should sit about forty five degrees off your face."),
        # first take abandoned after a few words
        ("The first thing you", "The first thing you need to do is open the settings"),
        # one word swapped
        ("So the first thing you need to do is", "The first thing you want to do is open settings"),
        # contractions and a synonym in the second take
        ("Here is the cheapest microphone setup I'd", "Okay here's the cheapest mic setup I would actually recommend."),
        # a word inserted in the second take
        ("Okay the trick with thumbnails is the", "The real trick with thumbnails is contrast"),
    ]
    DIFFERENT = [
        ("This camera costs two hundred dollars.", "This microphone is the one I use every day."),
        ("I think the lighting matters most.", "I think you should start with audio instead."),
        ("This is the part where it breaks.", "This is the best camera I own."),
        ("Now open the settings menu.", "Then click on the export button."),
        ("You need a good microphone for this.", "You need to understand why audio matters more."),
        ("Um", "Um"),  # too short to be a sentence at all
    ]

    def test_partial_overlap_retakes_are_caught(self):
        for prev, cur in self.RETAKES:
            with self.subTest(prev=prev):
                self.assertTrue(deadair.retake(prev, cur), f"missed retake: {prev!r} -> {cur!r}")

    def test_different_sentences_are_not_retakes(self):
        for prev, cur in self.DIFFERENT:
            with self.subTest(prev=prev):
                self.assertIsNone(deadair.retake(prev, cur))

    def test_contractions_normalise(self):
        self.assertEqual(deadair.norm("Here's what I'd do, don't"), ["here", "is", "what", "i", "would", "do", "do", "not"])
        self.assertEqual(deadair.norm("It’s fine"), ["it", "is", "fine"])


class FindCutsTest(unittest.TestCase):
    def setUp(self):
        self.cuts = deadair.find_cuts(deadair.load(sample("transcript.srt")))

    def kinds(self, kind):
        return [c for c in self.cuts if c["kind"] == kind]

    def test_sample_edl(self):
        self.assertEqual([c["why"] for c in self.kinds("FILLER")], ["Um", "So yeah", "Uh, basically"])
        self.assertEqual(len(self.kinds("DEAD")), 4)
        repeats = [(c["start"], c["end"]) for c in self.kinds("REPEAT")]
        self.assertEqual(repeats, [(20.7, 23.1), (41.5, 44.5)])

    def test_cuts_are_sorted_and_non_empty(self):
        starts = [c["start"] for c in self.cuts]
        self.assertEqual(starts, sorted(starts))
        self.assertTrue(all(c["end"] > c["start"] for c in self.cuts))

    def test_dead_air_keeps_a_breath_each_side(self):
        cues = [(0.0, 2.0, "First sentence of the video here."), (4.0, 6.0, "Second sentence a bit later.")]
        (cut,) = deadair.find_cuts(cues, floor=0.4)
        self.assertEqual((cut["kind"], cut["start"], cut["end"]), ("DEAD", 2.2, 3.8))

    def test_retake_is_found_across_a_filler_cue(self):
        cues = [(0.0, 2.0, "So the first thing you"), (2.1, 2.6, "um"),
                (2.7, 6.0, "The first thing you want to do is open settings")]
        kinds = [(c["kind"], c["start"]) for c in deadair.find_cuts(cues)]
        self.assertIn(("REPEAT", 0.0), kinds)
        self.assertIn(("FILLER", 2.1), kinds)

    def test_floor_controls_dead_air(self):
        cues = deadair.load(sample("transcript.srt"))
        self.assertGreater(len([c for c in deadair.find_cuts(cues, 0.25) if c["kind"] == "DEAD"]),
                           len([c for c in deadair.find_cuts(cues, 1.0) if c["kind"] == "DEAD"]))


class CliTest(unittest.TestCase):
    def test_json_report_adds_up(self):
        r = run_json("yt-edit", "deadair.py", sample("transcript.srt"))
        self.assertEqual(r["duration"], 78.6)
        self.assertAlmostEqual(r["removed"], sum(c["end"] - c["start"] for c in r["cuts"]), places=2)
        self.assertAlmostEqual(r["out"], r["duration"] - r["removed"], places=2)

    def test_floor_flag(self):
        r = run_json("yt-edit", "deadair.py", sample("transcript.srt"), "--floor", "2.2")
        self.assertEqual(len([c for c in r["cuts"] if c["kind"] == "DEAD"]), 1)

    def test_text_report(self):
        p = run("yt-edit", "deadair.py", sample("transcript.vtt"))
        self.assertEqual(p.returncode, 0)
        self.assertIn("REPEAT", p.stdout)
        self.assertIn("cuts,", p.stdout)

    def test_missing_file_prints_usage(self):
        p = run("yt-edit", "deadair.py", "no-such-file.srt")
        self.assertEqual(p.returncode, 1)
        self.assertIn("deadair.py", p.stdout)


if __name__ == "__main__":
    unittest.main()
