import json
import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from update_hint import latest_typeerror

class HintTest(unittest.TestCase):
    def test_historical_ignored(self):
        self.assertEqual(latest_typeerror([{"app":"typeerror","version":"1.0.4"}]),"none\n")
    def test_numeric_order(self):
        self.assertEqual(latest_typeerror([{"app":"typeerror-uptodown","version":v} for v in ("1.2.0","1.10.0")]),"1.10.0\n")
    def test_invalid(self):
        with self.assertRaises(ValueError):
            latest_typeerror([{"app":"typeerror-uptodown","version":"1.00.0"}])
    def test_production_consistency(self):
        root=Path(__file__).resolve().parents[1]/"docs"
        self.assertEqual((root/"typeerror/latest.txt").read_text(),latest_typeerror(json.loads((root/"catalog.json").read_text())))
if __name__ == "__main__":
    unittest.main()
