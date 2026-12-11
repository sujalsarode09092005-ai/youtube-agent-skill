import unittest
from helpers import load_module, run, run_json, sample

title = load_module("yt-package", "title")


def issue_kinds(r):
    return {k for k, _ in r["issues"]}


class CheckTest(unittest.TestCase):
    def test_strong_title_has_no_issues(self):
        r = title.check("I Tried 5 Budget Mics for 30 Days", thumb="ONE WINNER")
        self.assertEqual(r["issues"], [])
        self.assertEqual(r["score"], 100)

    def test_thumbnail_repeating_the_title(self):
        r = title.check("I Tried 5 Budget Mics for 30 Days", thumb="BUDGET MICS")
        self.assertIn("duplicate", issue_kinds(r))
        self.assertIn("budget, mics", dict(r["issues"])["duplicate"])

    def test_long_title_reports_desktop_and_mobile(self):
        r = title.check("x" * 30 + " " + "y" * 35)
        self.assertTrue({"length", "mobile"} <= issue_kinds(r))
        self.assertIn("hard limit", dict(title.check("z " * 60)["issues"])["length"])

    def test_vague_shouting_and_no_number(self):
        r = title.check("The ULTIMATE INSANE CRAZY Guide")
        self.assertTrue({"vague", "shouting", "no-number"} <= issue_kinds(r))

    def test_filler_front(self):
        self.assertNotIn("front-load", issue_kinds(title.check("How to fix 3 audio mistakes")))
        self.assertIn("front-load", issue_kinds(title.check("This is how 3 mics sound")))

    def test_wordy_thumbnail(self):
        self.assertIn("thumb-length", issue_kinds(title.check("Mic test 2026", thumb="ONE TWO THREE FOUR FIVE")))

    def test_score_stays_in_range(self):
        for t in ("", "a", "THE ULTIMATE INSANE CRAZY AMAZING EPIC " * 5):
            self.assertTrue(0 <= title.check(t)["score"] <= 100)


class CliTest(unittest.TestCase):
    def test_file_is_ranked_best_first(self):
        rows = run_json("yt-package", "title.py", sample("titles.txt"), "--thumb", "MIC TEST")
        scores = [r["score"] for r in rows]
        self.assertEqual(scores, sorted(scores, reverse=True))
        self.assertEqual(rows[0]["title"], "I Tried 5 Budget Mics for 30 Days")
        self.assertTrue(rows[-1]["title"].startswith("The ULTIMATE"))

    def test_single_title(self):
        p = run("yt-package", "title.py", "--title", "I Tried 5 Budget Mics", "--thumb", "WINNER")
        self.assertEqual(p.returncode, 0)
        self.assertIn("score", p.stdout)

    def test_no_input_prints_usage(self):
        self.assertEqual(run("yt-package", "title.py").returncode, 1)


if __name__ == "__main__":
    unittest.main()
