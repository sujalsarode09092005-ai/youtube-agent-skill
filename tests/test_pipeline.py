import json, os, tempfile, unittest
from helpers import run, run_json


class PipelineTest(unittest.TestCase):
    """Every run gets its own YT_HOME, so nothing touches ~/.claude/youtube."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.env = {"YT_HOME": self.tmp.name}
        self.root = os.path.join(self.tmp.name, "videos")

    def tearDown(self):
        self.tmp.cleanup()

    def new(self, idea):
        p = run("yt-video", "pipeline.py", "new", idea, env=self.env)
        self.assertEqual(p.returncode, 0, p.stderr)
        return p.stdout.strip(), p.stderr

    def touch(self, folder, *names):
        for n in names:
            open(os.path.join(folder, n), "w").close()

    def status(self, name):
        return run_json("yt-video", "pipeline.py", "status", name, env=self.env)

    def test_new_makes_a_slugged_folder_with_an_idea_file(self):
        path, err = self.new("I edited 30 videos with AI, and here's what happened!")
        self.assertEqual(os.path.basename(path), "i-edited-30-videos-with-ai")
        self.assertTrue(os.path.isfile(os.path.join(path, "idea.md")))
        self.assertIn("no voice file", err)

    def test_same_idea_twice_gets_a_suffix(self):
        a, _ = self.new("Budget mic test")
        b, _ = self.new("Budget mic test")
        self.assertEqual(os.path.basename(b), os.path.basename(a) + "-2")

    def test_stages_advance_as_files_appear(self):
        path, _ = self.new("Budget mic test")
        self.assertEqual(self.status("budget")["next"]["stage"], "script")  # viral is optional
        self.touch(path, "script.md", "package.md")
        r = self.status("budget")
        self.assertEqual((r["next"]["stage"], r["next"]["state"]), ("record", "waiting on you"))
        self.touch(path, "transcript.vtt")
        r = self.status("budget")
        self.assertEqual(r["transcript"], "transcript.vtt")
        self.assertEqual((r["next"]["stage"], r["next"]["state"]), ("edit", "next"))

    def test_retention_waits_for_the_csv(self):
        path, _ = self.new("Budget mic test")
        self.touch(path, "script.md", "package.md", "transcript.srt", "edl.md", "chapters.md",
                   "description.md", "published.md")
        r = self.status("budget")
        self.assertEqual((r["next"]["stage"], r["next"]["state"]), ("retention", "waiting on you"))
        self.touch(path, "retention.csv")
        r = self.status("budget")
        self.assertEqual((r["next"]["stage"], r["next"]["state"]), ("retention", "next"))
        self.assertIn("retention.csv", r["next"]["todo"])
        self.touch(path, "retention.md")
        self.assertIsNone(self.status("budget")["next"])

    def test_voice_file_is_detected(self):
        self.new("Budget mic test")
        self.assertFalse(self.status("budget")["voice"])
        open(os.path.join(self.tmp.name, "voice.md"), "w").close()
        self.assertTrue(self.status("budget")["voice"])

    def test_ambiguous_prefix_is_refused(self):
        self.new("Budget mic test")
        self.new("Budget camera test")
        p = run("yt-video", "pipeline.py", "status", "budget", env=self.env)
        self.assertNotEqual(p.returncode, 0)
        self.assertIn("matches 2 videos", p.stderr)

    def test_status_of_everything(self):
        p = run("yt-video", "pipeline.py", "status", env=self.env)
        self.assertIn("no videos", p.stdout)
        self.new("Budget mic test")
        self.new("Lighting on a budget")
        reports = run_json("yt-video", "pipeline.py", "status", env=self.env)
        self.assertEqual([r["video"] for r in reports], ["budget-mic-test", "lighting-on-a-budget"])

    def test_unknown_video_and_command(self):
        self.assertNotEqual(run("yt-video", "pipeline.py", "status", "nope", env=self.env).returncode, 0)
        self.assertNotEqual(run("yt-video", "pipeline.py", "publish", env=self.env).returncode, 0)


if __name__ == "__main__":
    unittest.main()
