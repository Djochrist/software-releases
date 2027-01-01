"""Contrôles du choix de la révision source, sans réseau ni secret."""
import unittest
import subprocess
from github_build import source_ref, public_failure, WINDOWS_PHASES


class SourceRefTests(unittest.TestCase):
    def test_main_ignores_previous_pin(self):
        self.assertEqual(source_ref("main", "a" * 40), "refs/heads/main")
        self.assertEqual(source_ref("main", ""), "refs/heads/main")

    def test_pinned(self):
        self.assertEqual(source_ref("pinned", "a" * 40), "a" * 40)

    def test_failure_redaction(self):
        for code, label in WINDOWS_PHASES.items():
            err = subprocess.CalledProcessError(code, ["private-path"], stderr="private-log")
            self.assertEqual(public_failure("Exécution de la recette",err,True),f"{label} : code {code}")
            self.assertNotIn(label,public_failure("Exécution de la recette",err,False))
            self.assertEqual(public_failure("Lecture des sources",err,True),f"Lecture des sources : code {code}")
        for err in [ValueError("private"), subprocess.TimeoutExpired("private",1)]:
            self.assertNotIn("private",public_failure("Configuration",err))

    def test_invalid(self):
        for selection, value in [("pinned", ""), ("pinned", "main"),
                                 ("pinned", "a" * 39), ("other", "a" * 40)]:
            with self.assertRaises(ValueError):
                source_ref(selection, value)


if __name__ == "__main__":
    unittest.main()
