import os, tempfile, unittest
from helpers import load_module, run, run_json, sample

retention = load_module("yt-retention", "retention")


def write_csv(d, rows, header="Video position (seconds),Absolute audience retention (%)"):
    p = os.path.join(d, "r.csv")
    with open(p, "w") as f:
        f.write(header + "\n" + "".join(f"{x},{y}\n" for x, y in rows))
    return p


class LoadTest(unittest.TestCase):
    def test_header_is_skipped_and_percent_signs_stripped(self):
        with tempfile.TemporaryDirectory() as d:
            p = write_csv(d, [(0, "100%"), (5, "90.5%"), ('"1,000"', "12%")])
            self.assertEqual(retention.load_csv(p), [(0.0, 100.0), (5.0, 90.5), (1000.0, 12.0)])

    def test_sample(self):
        rows = retention.load_csv(sample("retention.csv"))
        self.assertEqual(len(rows), 21)
        self.assertEqual(rows[0], (0.0, 100.0))


class ReportTest(unittest.TestCase):
    def test_percent_axis_sample_with_duration_and_transcript(self):
        r = run_json("yt-retention", "retention.py", sample("retention.csv"), "--duration", "78.6",
                     "--transcript", sample("transcript.srt"))
        self.assertEqual(r["points"], 21)
        self.assertEqual(r["hook_leak"], 27.5)
        self.assertEqual(r["end"], 52.0)
        first = r["cliffs"][0]
        self.assertEqual((first["from"], first["lost"]), (0.0, 14.0))
        # the 9.3% mid-video drop is at 45% of 78.6s, where the audio section starts
        mid = next(c for c in r["cliffs"] if c["from"] == 45.0)
        self.assertEqual((mid["lost"], mid["at_seconds"]), (9.3, 35.4))
        self.assertIn("bad sound", r["said"]["45.0"])

    def test_percent_axis_without_duration_has_no_seconds(self):
        r = run_json("yt-retention", "retention.py", sample("retention.csv"))
        self.assertTrue(all(c["at_seconds"] is None for c in r["cliffs"]))
        self.assertEqual(r["said"], {})

    def test_seconds_axis(self):
        # 150 seconds, a 26-point hook leak by 30s, then a 7-point cliff from 70s to 80s
        ys = [100, 85, 78, 74, 73, 72, 71, 70, 63, 62, 61, 60, 59, 58, 57, 56]
        with tempfile.TemporaryDirectory() as d:
            r = run_json("yt-retention", "retention.py", write_csv(d, [(10 * i, y) for i, y in enumerate(ys)]))
        self.assertEqual(r["hook_leak"], 26.0)
        self.assertEqual(r["cliffs"][0], {"from": 0.0, "to": 10.0, "lost": 15.0, "at_seconds": 0.0})
        self.assertIn({"from": 70.0, "to": 80.0, "lost": 7.0, "at_seconds": 70.0}, r["cliffs"])
        self.assertGreater(r["slide_per_unit"], 0)

    def test_too_few_points(self):
        with tempfile.TemporaryDirectory() as d:
            p = run("yt-retention", "retention.py", write_csv(d, [(0, 100), (50, 60)]))
        self.assertEqual(p.returncode, 1)
        self.assertIn("at least 8", p.stdout)

    def test_text_report(self):
        p = run("yt-retention", "retention.py", sample("retention.csv"), "--duration", "78.6")
        self.assertEqual(p.returncode, 0)
        for word in ("HOOK LEAK", "CLIFFS", "SLIDE", "[leaking]"):
            self.assertIn(word, p.stdout)


if __name__ == "__main__":
    unittest.main()
