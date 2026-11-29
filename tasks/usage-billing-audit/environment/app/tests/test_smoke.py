import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

APP = Path(__file__).resolve().parents[1]


class SmokeTest(unittest.TestCase):
    def test_runs_and_writes_invoices(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "out.json"
            subprocess.run(
                [sys.executable, "-m", "billing.run", "--data-dir", "data",
                 "--month", "2026-10", "--out", str(out)],
                cwd=APP, check=True, capture_output=True,
            )
            result = json.loads(out.read_text())
        self.assertEqual(result["month"], "2026-10")
        self.assertTrue(result["invoices"])
        for inv in result["invoices"]:
            self.assertEqual(inv["subtotal_cents"], sum(l["amount_cents"] for l in inv["lines"]))
            self.assertEqual(inv["total_cents"], inv["subtotal_cents"] + inv["tax_cents"])


if __name__ == "__main__":
    unittest.main()
