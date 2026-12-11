import filecmp, os, unittest
from helpers import ROOT, SKILLS

LOCAL = os.path.join(ROOT, ".claude", "skills")


class SkillCopiesTest(unittest.TestCase):
    """skills/ is the plugin source and .claude/skills/ is the project-local install. A fix made in
    one and not the other means the plugin and the local install quietly behave differently."""

    def test_local_install_matches_plugin_source(self):
        def walk(base):
            out = set()
            for d, dirs, files in os.walk(base):
                dirs[:] = [x for x in dirs if x != "__pycache__"]
                out |= {os.path.relpath(os.path.join(d, f), base) for f in files if not f.endswith(".pyc")}
            return out
        src, local = walk(SKILLS), walk(LOCAL)
        self.assertEqual(src, local, "the two skill trees list different files")
        differ = [f for f in sorted(src) if not filecmp.cmp(os.path.join(SKILLS, f), os.path.join(LOCAL, f), shallow=False)]
        self.assertEqual(differ, [], "copy skills/ over .claude/skills/ for these")


if __name__ == "__main__":
    unittest.main()
