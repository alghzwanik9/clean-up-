import os
import tempfile
import unittest

from engine.cleaner import clean_directory_contents
from engine.policy import cache_targets, report_only_paths
from engine.safety import is_safe_to_delete


class SafetyTests(unittest.TestCase):
    def test_roots_and_dev_tree_are_protected(self):
        for path in ("C:\\", "D:\\", r"D:\DEV", r"D:\DEV\ACTIVE\proj\.venv", r"C:\Program Files"):
            self.assertFalse(is_safe_to_delete(path), path)

    def test_user_data_is_protected(self):
        for path, _ in report_only_paths():
            self.assertFalse(is_safe_to_delete(path), path)
            self.assertFalse(is_safe_to_delete(os.path.join(path, "child")), path)

    def test_no_cache_target_is_protected(self):
        for target in cache_targets():
            self.assertTrue(is_safe_to_delete(target.path), target.path)

    def test_allow_inside_lifts_only_children(self):
        home = os.environ["USERPROFILE"]
        root = os.path.join(home, ".vscode", "extensions")
        self.assertFalse(is_safe_to_delete(root, allow_inside=[root]))
        self.assertTrue(is_safe_to_delete(os.path.join(root, "a.b-1.0.0"), allow_inside=[root]))
        self.assertFalse(is_safe_to_delete(os.path.join(home, ".claude", "x"), allow_inside=[root]))


class CleanerTests(unittest.TestCase):
    def test_keeps_directory_and_claude_scratch(self):
        with tempfile.TemporaryDirectory() as tmp:
            os.makedirs(os.path.join(tmp, "claude", "session"))
            os.makedirs(os.path.join(tmp, "junk"))
            with open(os.path.join(tmp, "junk", "a.bin"), "wb") as fh:
                fh.write(b"x" * 1000)
            with open(os.path.join(tmp, "b.tmp"), "wb") as fh:
                fh.write(b"x" * 500)

            result = clean_directory_contents(tmp)

            self.assertTrue(os.path.isdir(tmp))
            self.assertTrue(os.path.isdir(os.path.join(tmp, "claude", "session")))
            self.assertFalse(os.path.exists(os.path.join(tmp, "junk")))
            self.assertEqual(result.freed_bytes, 1500)

    def test_dry_run_deletes_nothing(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "a.tmp")
            with open(path, "wb") as fh:
                fh.write(b"x" * 100)
            result = clean_directory_contents(tmp, dry_run=True)
            self.assertTrue(os.path.exists(path))
            self.assertEqual(result.freed_bytes, 100)


if __name__ == "__main__":
    unittest.main()
