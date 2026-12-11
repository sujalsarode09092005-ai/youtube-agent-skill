import json, os, tempfile, unittest
from helpers import run, run_json, sample


class SwipeTest(unittest.TestCase):
    def test_sample_outliers_by_own_channel_median(self):
        r = run_json("yt-viral", "swipe.py", sample("collected.json"))
        got = [(o["channel"], o["multiple"], o["median"], o["formula"]) for o in r["outliers"]]
        self.assertEqual(got, [
            ("Desk Setups Daily", 11.77, 35000, "I Tried It"),
            ("Creator Lab", 4.03, 595000, "The Statistic"),
            ("Desk Setups Daily", 2.57, 35000, "The Question"),
        ])

    def test_small_video_on_small_channel_outranks_big_video_on_big_channel(self):
        r = run_json("yt-viral", "swipe.py", sample("collected.json"))
        self.assertLess(r["outliers"][0]["views"], r["outliers"][1]["views"])

    def test_channels_under_four_videos_are_skipped(self):
        r = run_json("yt-viral", "swipe.py", sample("collected.json"))
        self.assertEqual(r["skipped_thin_channels"], [["Tiny New Channel", 2]])
        self.assertNotIn("Tiny New Channel", {o["channel"] for o in r["outliers"]})

    def test_min_threshold(self):
        r = run_json("yt-viral", "swipe.py", sample("collected.json"), "--min", "3")
        self.assertEqual(len(r["outliers"]), 2)
        self.assertTrue(all(o["multiple"] >= 3 for o in r["outliers"]))

    def test_dict_with_videos_key_and_missing_views(self):
        vids = [{"channel": "C", "title": f"Video {i}", "views": v} for i, v in enumerate([10, 10, 10, 100])]
        vids.append({"channel": "C", "title": "no views field"})
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "c.json")
            with open(p, "w") as f:
                json.dump({"videos": vids}, f)
            r = run_json("yt-viral", "swipe.py", p)
        self.assertEqual([(o["title"], o["multiple"]) for o in r["outliers"]], [("Video 3", 10.0)])

    def test_text_report(self):
        p = run("yt-viral", "swipe.py", sample("collected.json"))
        self.assertEqual(p.returncode, 0)
        self.assertIn("formulas among the outliers", p.stdout)
        self.assertIn("Tiny New Channel (2)", p.stdout)


if __name__ == "__main__":
    unittest.main()
