from pathlib import Path
from shutil import copytree, ignore_patterns
from tempfile import TemporaryDirectory
import unittest

from scripts.check_release import verify


class ReleaseTest(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.tree = Path(temp.name) / "release"
        copytree(Path(__file__).resolve().parents[1], self.tree,
                 ignore=ignore_patterns(".git", "__pycache__"))

    def test_inventory_rejects_extra_and_missing(self):
        n, links, syntax = verify(self.tree)
        self.assertEqual((n, syntax), (17, 7))
        self.assertGreater(links, 12)
        temp = self.tree / "ci-local.json"
        temp.write_text("{}\n")
        with self.assertRaisesRegex(ValueError, "unexpected public path"):
            verify(self.tree)
        temp.unlink()
        (self.tree / ".gitignore").unlink()
        with self.assertRaisesRegex(ValueError, "missing public paths"):
            verify(self.tree)

    def test_known_token_pattern_link_and_symlink(self):
        readme = self.tree / "README.md"
        content = readme.read_text()
        readme.write_text(content + "\n" + "gh" + "p_" + "z" * 32 + "\n")
        with self.assertRaisesRegex(ValueError, "possible secret"):
            verify(self.tree)
        readme.write_text(content + "\n[broken](missing.md)\n")
        with self.assertRaisesRegex(ValueError, "broken local link"):
            verify(self.tree)
        readme.unlink()
        readme.symlink_to(self.tree / "NOTICE.md")
        with self.assertRaisesRegex(ValueError, "unexpected file type"):
            verify(self.tree)
