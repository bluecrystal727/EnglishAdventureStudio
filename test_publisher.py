"""Contract tests run without voices, a Windows profile or an Android SDK."""
import unittest
import tempfile
from pathlib import Path
from unittest.mock import patch

import publisher as p


class PublisherTests(unittest.TestCase):
    def setUp(self):
        self.book = p.new_book()
        self.lesson = self.book["lessons"][0]
        self.lesson["script"] = "A: Hello! | Greeting\nB: Hi!"

    def test_parser_preserves_cues_and_translation(self):
        self.assertEqual([("A", "Hello!", "Greeting"), ("B", "Hi!", "")], p.lines(self.lesson))
        p.validate(self.book)

    def test_role_requires_two_distinct_speakers(self):
        self.lesson["script"] = "A: Hello!\nA: Hi!"
        with self.assertRaisesRegex(ValueError, "another speaker"):
            p.validate(self.book)
        self.book["role"] = False
        p.validate(self.book)

    def test_script_validation_also_applies_without_roles(self):
        self.book["role"] = False
        self.lesson["script"] = "Missing the colon"
        with self.assertRaisesRegex(ValueError, "Speaker"):
            p.validate(self.book)

    def test_utf16_limits_match_android(self):
        self.book["title"] = "🌲" * 40
        p.validate(self.book)
        self.book["title"] += "a"
        with self.assertRaises(ValueError):
            p.validate(self.book)
        self.book["title"] = "Book"
        self.lesson["script"] = "🌲" * 17 + ": Hello\nB: Hi"
        with self.assertRaisesRegex(ValueError, "Line 1"):
            p.validate(self.book)

    def test_validation_failure_preserves_existing_export(self):
        with tempfile.TemporaryDirectory() as temp:
            destination = Path(temp) / "copy.dat"
            destination.write_bytes(b"old edition")
            self.book["theme"] = "Unrecognized"
            with self.assertRaises(ValueError):
                p.pack(self.book, destination)
            self.assertEqual(b"old edition", destination.read_bytes())

    def test_initialization_protects_orphaned_database(self):
        with tempfile.TemporaryDirectory() as temp, patch.object(p, "PRIVATE", Path(temp)), patch.object(p, "ASSETS", Path(temp)):
            (Path(temp) / "books.sqlite").touch()
            with self.assertRaisesRegex(RuntimeError, "already provisioned"):
                p.initialize()
            self.assertFalse((Path(temp) / "publisher.dpapi").exists())


if __name__ == "__main__":
    unittest.main()
