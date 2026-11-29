import itertools
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


APP = Path("/app")
sys.path.insert(0, str(APP))

from checkout.__main__ import import_events, inventory, load_catalog


class CheckoutImporterTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.data_dir = Path(self.temp.name) / "data"
        self.catalog_path = APP / "catalog.csv"
        self.catalog = load_catalog(self.catalog_path)

    def tearDown(self):
        self.temp.cleanup()

    def apply(self, filename):
        import_events(APP / "uploads" / filename, self.data_dir)
        return inventory(self.catalog, self.data_dir)

    def test_inventory_is_independent_of_upload_order(self):
        expected = {
            "CAM-17": ("checked_out", "Morgan"),
            "LAP-03": ("available", None),
            "MIC-02": ("available", None),
            "TRI-04": ("available", None),
        }
        core_uploads = [
            "01-current.csv",
            "02-correction.csv",
            "03-late-records.csv",
        ]
        for order in itertools.permutations(core_uploads):
            with self.subTest(order=order):
                self.data_dir = Path(self.temp.name) / ("data-" + "-".join(order))
                for filename in order:
                    self.apply(filename)
                result = self.apply("04-reupload.csv")
                actual = {
                    row["item_id"]: (row["status"], row["checked_out_to"])
                    for row in result
                }
                self.assertEqual(actual, expected)

    def test_reuploads_are_idempotent(self):
        self.apply("01-current.csv")
        self.apply("02-correction.csv")
        self.apply("03-late-records.csv")
        before = (self.data_dir / "events.jsonl").read_text()
        self.apply("04-reupload.csv")
        after = (self.data_dir / "events.jsonl").read_text()
        self.assertEqual(after, before)

    def test_conflicting_duplicate_is_rejected_without_partial_write(self):
        self.apply("01-current.csv")
        before = (self.data_dir / "events.jsonl").read_text()
        conflict = Path(self.temp.name) / "conflict.csv"
        conflict.write_text(
            "event_id,occurred_at,item_id,action,person,supersedes_event_id\n"
            "cam-checkout,2026-11-01T08:00:00Z,CAM-17,checkout,Other,\n"
            "new-event,2026-11-24T08:00:00Z,TRI-04,checkout,Pat,\n"
        )
        with self.assertRaises(ValueError):
            import_events(conflict, self.data_dir)
        self.assertEqual((self.data_dir / "events.jsonl").read_text(), before)

    def test_correction_for_a_different_item_is_rejected(self):
        original = Path(self.temp.name) / "original.csv"
        original.write_text(
            "event_id,occurred_at,item_id,action,person,supersedes_event_id\n"
            "event-a,2026-11-01T08:00:00Z,CAM-17,checkout,Avery,\n"
        )
        correction = Path(self.temp.name) / "correction.csv"
        correction.write_text(
            "event_id,occurred_at,item_id,action,person,supersedes_event_id\n"
            "event-b,2026-11-02T08:00:00Z,MIC-02,checkout,Bea,event-a\n"
        )
        import_events(original, self.data_dir)
        before = (self.data_dir / "events.jsonl").read_text()
        with self.assertRaises(ValueError):
            import_events(correction, self.data_dir)
        self.assertEqual((self.data_dir / "events.jsonl").read_text(), before)

    def test_correction_cycle_is_rejected_without_writing(self):
        cycle = Path(self.temp.name) / "cycle.csv"
        cycle.write_text(
            "event_id,occurred_at,item_id,action,person,supersedes_event_id\n"
            "event-a,2026-11-01T08:00:00Z,CAM-17,checkout,Avery,event-b\n"
            "event-b,2026-11-02T08:00:00Z,CAM-17,checkout,Bea,event-a\n"
        )
        with self.assertRaises(ValueError):
            import_events(cycle, self.data_dir)
        self.assertFalse((self.data_dir / "events.jsonl").exists())

    def test_cli_reports_reconstructed_inventory(self):
        for filename in (
            "01-current.csv",
            "03-late-records.csv",
            "02-correction.csv",
        ):
            subprocess.run(
                [
                    sys.executable,
                    "-m",
                    "checkout",
                    "--data-dir",
                    str(self.data_dir),
                    "import",
                    str(APP / "uploads" / filename),
                ],
                cwd=APP,
                check=True,
                capture_output=True,
                text=True,
            )
        output = subprocess.run(
            [
                sys.executable,
                "-m",
                "checkout",
                "--data-dir",
                str(self.data_dir),
                "inventory",
            ],
            cwd=APP,
            check=True,
            capture_output=True,
            text=True,
        )
        rows = json.loads(output.stdout)
        camera = next(row for row in rows if row["item_id"] == "CAM-17")
        microphone = next(row for row in rows if row["item_id"] == "MIC-02")
        self.assertEqual((camera["status"], camera["checked_out_to"]), ("checked_out", "Morgan"))
        self.assertEqual((microphone["status"], microphone["checked_out_to"]), ("available", None))


if __name__ == "__main__":
    unittest.main()
