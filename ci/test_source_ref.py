"""Contrôles du choix de la révision source, sans réseau ni secret."""
import unittest
from github_build import source_ref


class SourceRefTests(unittest.TestCase):
    def test_main_ignores_previous_pin(self):
        self.assertEqual(source_ref("main", "a" * 40), "refs/heads/main")
        self.assertEqual(source_ref("main", ""), "refs/heads/main")

    def test_pinned(self):
        self.assertEqual(source_ref("pinned", "a" * 40), "a" * 40)

    def test_invalid(self):
        for selection, value in [("pinned", ""), ("pinned", "main"),
                                 ("pinned", "a" * 39), ("other", "a" * 40)]:
            with self.assertRaises(ValueError):
                source_ref(selection, value)


if __name__ == "__main__":
    unittest.main()
