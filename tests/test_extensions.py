import json
import os
import tempfile
import unittest

from engine.extensions import find_stale


def _make(root, name, size=10):
    path = os.path.join(root, name)
    os.makedirs(path)
    with open(os.path.join(path, "f.bin"), "wb") as fh:
        fh.write(b"x" * size)


class StaleExtensionTests(unittest.TestCase):
    def test_keeps_newest_per_id_and_platform(self):
        with tempfile.TemporaryDirectory() as root:
            for name in (
                "anthropic.claude-code-2.1.309-win32-x64",
                "anthropic.claude-code-2.1.311-win32-x64",
                "anthropic.claude-code-2.1.99-win32-x64",
                "github.vscode-pull-request-github-0.172.0",
                "ms-python.python-2026.4.0-win32-x64",
            ):
                _make(root, name)
            stale = {s.version for s in find_stale(root)}
            self.assertEqual(stale, {"2.1.309", "2.1.99"})  # numeric compare: 311 > 309 > 99

    def test_registered_old_version_is_kept(self):
        with tempfile.TemporaryDirectory() as root:
            _make(root, "a.b-1.0.0")
            _make(root, "a.b-2.0.0")
            with open(os.path.join(root, "extensions.json"), "w", encoding="utf-8") as fh:
                json.dump([{"relativeLocation": "a.b-1.0.0"}], fh)
            self.assertEqual(find_stale(root), [])


if __name__ == "__main__":
    unittest.main()
