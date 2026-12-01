import os
import sys
import unittest

import fakes

sys.path.insert(0, os.path.join(os.path.dirname(fakes.__file__), "..", "..", "tools"))

import notes
from vrmodeler.core.version import VERSION

TEXT = """# Novita'

## 0.2.0
Navigazione.

## 0.1.0
Fondamenta.
- uno
"""


class NotesTests(unittest.TestCase):
    def test_section(self):
        self.assertEqual(notes.section(TEXT, "0.1.0"), "Fondamenta.\n- uno\n")
        self.assertEqual(notes.section(TEXT, "0.2.0"), "Navigazione.\n")

    def test_missing_section(self):
        with self.assertRaises(SystemExit):
            notes.section(TEXT, "9.9.9")

    def test_manifest_version_has_notes(self):
        self.assertEqual(notes.version(), VERSION)
        path = os.path.join(notes.ROOT, "docs", "CHANGELOG.md")
        with open(path, encoding="utf-8") as f:
            self.assertTrue(notes.section(f.read(), VERSION).strip())


if __name__ == "__main__":
    unittest.main()
