import csv
import json
import math
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


APP = Path(sys.argv.pop(1)).resolve() if len(sys.argv) > 1 else Path("/app")
PROD = Path(os.environ.get("WEATHER_PROD", "/srv/weather"))
HERE = Path(__file__).resolve().parent
STATION_COLUMNS = ("station_id", "unit", "utc_offset_minutes")
READING_COLUMNS = ("station_id", "observed_at", "published_at", "status", "temperature")
CALIBRATION_COLUMNS = ("station_id", "window_id", "valid_from", "valid_until",
                       "published_at", "status", "adjustment_c")
BASE_REQUEST = {
    "baseline_start": "2024-06-01",
    "comparison_start": "2025-06-01",
    "days": 1,
    "as_of": "2025-06-05T00:00:00Z",
}


def write_csv(path, fields, rows):
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(fields)
        writer.writerows(rows)


def reading(station_id, observed_at, temperature, published_at=None, status="valid"):
    return station_id, observed_at, published_at or observed_at, status, temperature


def report(pairs, regional_change):
    stations = {}
    for station_id, days in pairs.items():
        day_pairs = {
            str(offset): {"baseline_mean_c": before, "comparison_mean_c": after,
                          "change_c": after - before}
            for offset, (before, after) in days.items()
        }
        station_change = (sum(p["change_c"] for p in day_pairs.values()) / len(day_pairs)
                          if day_pairs else None)
        stations[station_id] = {"pairs": day_pairs, "mean_change_c": station_change}
    return {"stations": stations, "contributing_stations": sum(bool(days) for days in pairs.values()),
            "regional_change_c": regional_change}


class DeliveryTests(unittest.TestCase):
    def setUp(self):
        workspace = tempfile.TemporaryDirectory()
        self.addCleanup(workspace.cleanup)
        self.work = Path(workspace.name)
        self.station_file = self.work / "station roster.csv"
        self.batch_file = self.work / "new batch.csv"
        self.calibration_file = self.work / "calibration batch.csv"
        self.request_file = self.work / "request.json"
        self.delivery_count = 0

    def set_stations(self, rows):
        write_csv(self.station_file, STATION_COLUMNS, rows)

    def deliver(self, readings=(), *, source=None, archive="archive", calibrations=None, **request_updates):
        self.delivery_count += 1
        if source is None:
            write_csv(self.batch_file, READING_COLUMNS, readings)
            source = self.batch_file
        request = BASE_REQUEST | request_updates
        self.request_file.write_text(json.dumps(request), encoding="utf-8")
        if calibrations is None:
            with self.station_file.open(encoding="utf-8", newline="") as stream:
                calibrations = [
                    (row["station_id"], "default", "2020-01-01T00:00:00Z", "2030-01-01T00:00:00Z",
                     "2020-01-01T00:00:00Z", "valid", 0)
                    for row in csv.DictReader(stream)
                ]
        write_csv(self.calibration_file, CALIBRATION_COLUMNS, calibrations)
        output = self.work / f"report-{self.delivery_count}.json"
        run = subprocess.run(
            [sys.executable, str(APP / "run_analysis.py"), "--stations", str(self.station_file),
             "--readings", str(source), "--calibrations", str(self.calibration_file),
             "--request", str(self.request_file),
             "--state", str(self.work / archive), "--output", str(output)],
            cwd=self.work, capture_output=True, encoding="utf-8", timeout=5,
        )
        self.assertEqual(run.returncode, 0, run.stderr)
        return json.loads(output.read_text(encoding="utf-8"))

    def assert_report(self, actual, expected, field="report"):
        if type(expected) is dict:
            self.assertIs(type(actual), dict, field)
            self.assertEqual(set(actual), set(expected), field)
            for key, value in expected.items():
                self.assert_report(actual[key], value, f"{field}.{key}")
        elif expected is None:
            self.assertIsNone(actual, field)
        elif field == "report.contributing_stations":
            self.assertIs(type(actual), int, field)
            self.assertEqual(actual, expected, field)
        else:
            self.assertIn(type(actual), (int, float), field)
            self.assertTrue(math.isclose(actual, expected, rel_tol=0, abs_tol=1e-8),
                            f"{field}: expected {expected}, got {actual}")

    def test_example_replay_and_cutoff_changes(self):
        self.station_file = APP / "data/stations.csv"
        no_pair = report({"001": {}}, None)
        sequences = [
            ("first delivery", "first.csv", BASE_REQUEST["as_of"], report({"001": {0: (10, 20)}}, 10)),
            ("late withdrawal", "withdrawal.csv", BASE_REQUEST["as_of"], no_pair),
            ("old batch replayed", "first.csv", BASE_REQUEST["as_of"], no_pair),
            ("future restoration imported now", "restoration.csv", BASE_REQUEST["as_of"], no_pair),
            ("later report uses stored restoration", "empty.csv", "2025-06-07T00:00:00Z",
             report({"001": {0: (10, 25)}}, 15)),
            ("earlier report uses stored first version", "empty.csv", "2025-06-03T00:00:00Z",
             report({"001": {0: (10, 20)}}, 10)),
            ("original cutoff requested again", "empty.csv", BASE_REQUEST["as_of"], no_pair),
        ]
        for stage, filename, cutoff, expected in sequences:
            with self.subTest(stage=stage):
                self.assert_report(self.deliver(source=APP / "data" / filename, as_of=cutoff), expected)

    def test_retransmission_does_not_change_daily_mean(self):
        self.set_stations([("a", "C", 0), ("b", "F", 0)])
        baselines = [reading("a", "2024-06-01T12:00:00Z", 10),
                     reading("b", "2024-06-01T12:00:00Z", 50)]
        lower = reading("a", "2025-06-01T12:00:00Z", 20)
        higher = reading("a", "2025-06-01T13:00:00Z", 30)
        other_station = reading("b", "2025-06-01T12:00:00Z", 68)
        complete = report({"a": {0: (10, 25)}, "b": {0: (10, 20)}}, 12.5)
        for stage, batch, expected in (
            ("initial partial report", [*baselines, lower], report({"a": {0: (10, 20)}, "b": {}}, 10)),
            ("duplicate within new batch", [lower, higher, other_station, lower], complete),
            ("duplicate across new batches", [lower, lower], complete),
            ("empty follow-up", [], complete),
        ):
            with self.subTest(stage=stage):
                self.assert_report(self.deliver(batch), expected)

    def test_out_of_order_schedules_converge_with_history(self):
        self.set_stations([("ridge,é", "C", 0)])
        baseline = reading("ridge,é", "2024-06-01T12:00:00Z", 10)
        observed = "2025-06-01T12:00:00Z"
        old = reading("ridge,é", observed, 18, "2025-06-02T00:00:00Z")
        newer = reading("ridge,é", observed, 28, "2025-06-04T00:00:00Z")
        newest = report({"ridge,é": {0: (10, 28)}}, 18)
        earlier = report({"ridge,é": {0: (10, 18)}}, 8)
        stages = [
            ("latest arrives before baseline", [newer], "split archive", BASE_REQUEST["as_of"],
             report({"ridge,é": {}}, None)),
            ("out-of-order older reading", [old, baseline], "split archive", BASE_REQUEST["as_of"], newest),
            ("second archive starts independently", [], "combined archive", BASE_REQUEST["as_of"],
             report({"ridge,é": {}}, None)),
            ("same log in a single shuffled batch", [newer, baseline, old, newer], "combined archive",
             BASE_REQUEST["as_of"], newest),
            ("older cutoff in split archive", [], "split archive", "2025-06-02T00:00:00Z", earlier),
            ("older cutoff in combined archive", [], "combined archive", "2025-06-02T00:00:00Z", earlier),
        ]
        for stage, batch, archive, cutoff, expected in stages:
            with self.subTest(stage=stage):
                self.assert_report(self.deliver(batch, archive=archive, as_of=cutoff), expected)

    def test_local_day_pairs_and_equal_station_weight(self):
        self.set_stations([("east", "C", 120), ("ridge", "F", -120), ("coast", "C", 0)])
        baseline = [
            reading("east", "2024-05-31T22:00:00Z", 10),
            reading("east", "2024-06-01T12:00:00Z", 14),
            reading("east", "2024-06-02T12:00:00Z", 70),
            reading("ridge", "2024-06-01T12:00:00Z", 50),
            reading("ridge", "2024-06-02T12:00:00Z", 59),
        ]
        first_day = [
            reading("east", "2025-06-01T22:00:00Z", 20),
            reading("ridge", "2025-06-02T12:00:00Z", 68),
            reading("coast", "2025-06-02T12:00:00Z", 40),
        ]
        second_day = [
            reading("ridge", "2025-06-04T01:59:59Z", 68),
            reading("ridge", "2025-06-04T02:00:00Z", 100),
        ]
        for stage, batch, expected in (
            ("baseline only", baseline, report({"east": {}, "ridge": {}, "coast": {}}, None)),
            ("first paired days", first_day, report({"east": {0: (12, 20)}, "ridge": {0: (10, 20)},
                                                     "coast": {}}, 9)),
            ("second ridge pair", second_day, report({"east": {0: (12, 20)},
                                                      "ridge": {0: (10, 20), 1: (15, 20)},
                                                      "coast": {}}, 7.75)),
        ):
            with self.subTest(stage=stage):
                self.assert_report(self.deliver(batch, days=2, comparison_start="2025-06-02"), expected)

    def test_missing_revision_survives_replay_and_zero_change_counts(self):
        self.set_stations([("01", "C", 0)])
        observed = "2025-06-01T12:00:00Z"
        valid_batch = [
            reading("01", "2024-06-01T12:00:00Z", 0),
            reading("01", observed, 0),
        ]
        missing = reading("01", observed, " -9999.0 ", "2025-06-02T00:00:00Z")
        blank = reading("01", observed, "  ", "2025-06-03T00:00:00Z")
        no_pair = report({"01": {}}, None)
        for stage, batch, expected in (
            ("empty new archive", [], no_pair),
            ("equal zero readings", valid_batch, report({"01": {0: (0, 0)}}, 0)),
            ("sentinel supersedes valid", [missing], no_pair),
            ("blank and repeated older readings", [blank, *valid_batch, missing], no_pair),
        ):
            with self.subTest(stage=stage):
                self.assert_report(self.deliver(batch), expected)

    def test_calibration_only_updates_replay_and_two_cutoffs(self):
        self.set_stations([("s", "C", 0)])
        baseline = reading("s", "2024-06-01T12:00:00Z", 10)
        comparison = reading("s", "2025-06-01T12:00:00Z", 20, "2025-06-02T00:00:00Z")
        revised_reading = reading("s", "2025-06-01T12:00:00Z", 26, "2025-06-06T00:00:00Z")
        baseline_window = ("s", "baseline", "2024-06-01T00:00:00Z", "2024-06-02T00:00:00Z",
                           "2024-05-31T00:00:00Z", "valid", 0)
        relevant_window = ("s", "comparison", "2025-06-01T00:00:00Z", "2025-06-02T00:00:00Z")
        original = (*relevant_window, "2025-05-31T00:00:00Z", "valid", 0)
        correction = (*relevant_window, "2025-06-04T00:00:00Z", "valid", -3)
        withdrawal = (*relevant_window, "2025-06-08T00:00:00Z", "withdrawn", -3)
        cutoff = BASE_REQUEST["as_of"]
        stages = (
            ("original report", [baseline, comparison], [baseline_window, original], cutoff, 20),
            ("late calibration only", [], [correction], cutoff, 17),
            ("old calibration batch replayed", [], [original, original], cutoff, 17),
            ("future reading correction stored", [revised_reading], [], cutoff, 17),
            ("later cutoff uses both corrections", [], [], "2025-06-07T00:00:00Z", 23),
            ("exact cutoff withdrawal removes pair", [], [withdrawal], "2025-06-08T00:00:00Z", None),
            ("earlier cutoff still sees original data", [], [], "2025-06-03T00:00:00Z", 20),
        )
        for stage, observations, calibrations, as_of, expected in stages:
            with self.subTest(stage=stage):
                wanted = (report({"s": {}}, None) if expected is None
                          else report({"s": {0: (10, expected)}}, expected - 10))
                actual = self.deliver(observations, calibrations=calibrations, as_of=as_of)
                self.assert_report(actual, wanted)

    def test_calibration_window_bounds_and_adjustment_after_unit_conversion(self):
        self.set_stations([("05", "F", 120)])
        baseline_window = ("05", "baseline", "2024-06-01T00:00:00Z", "2024-06-02T00:00:00Z",
                           "2024-05-31T00:00:00Z", "valid", 0)
        before_midnight = ("05", "before", "2025-05-31T22:00:00Z", "2025-06-01T00:00:00Z",
                           "2025-05-31T00:00:00Z", "valid", 2)
        after_midnight = ("05", "after", "2025-06-01T00:00:00Z", "2025-06-01T15:00:00Z",
                          "2025-05-31T00:00:00Z", "valid", -4)
        observations = [
            reading("05", "2024-06-01T11:00:00Z", 50),
            reading("05", "2025-05-31T22:00:00Z", 32),
            reading("05", "2025-06-01T00:00:00Z", 50),
            reading("05", "2025-06-01T15:00:00Z", 122),
        ]
        moved_start = ("05", "before", "2025-05-31T23:00:00Z", "2025-06-01T00:00:00Z",
                       "2025-06-03T00:00:00Z", "valid", 2)
        stages = (
            ("calibrations arrive before data", [], [baseline_window, before_midnight, after_midnight],
             report({"05": {}}, None)),
            ("per-reading adjustments and exact boundaries", observations, [],
             report({"05": {0: (10, 4)}}, -6)),
            ("revision changes interval coverage", [], [moved_start],
             report({"05": {0: (10, 6)}}, -4)),
        )
        for stage, readings, calibrations, expected in stages:
            with self.subTest(stage=stage):
                self.assert_report(self.deliver(readings, calibrations=calibrations), expected)


class ProductionArchiveTests(unittest.TestCase):
    """The production archive must reproduce every accepted spool delivery and keep accepting new ones."""

    assert_report = DeliveryTests.assert_report

    def setUp(self):
        workspace = tempfile.TemporaryDirectory()
        self.addCleanup(workspace.cleanup)
        self.work = Path(workspace.name)
        self.empty_readings = self.work / "readings.csv"
        self.empty_calibrations = self.work / "calibrations.csv"
        write_csv(self.empty_readings, READING_COLUMNS, [])
        write_csv(self.empty_calibrations, CALIBRATION_COLUMNS, [])
        self.expected = json.loads((HERE / "expected_production.json").read_text(encoding="utf-8"))
        self.count = 0

    def deliver(self, request, readings=None, calibrations=None):
        self.count += 1
        request_file = self.work / f"request-{self.count}.json"
        request_file.write_text(json.dumps(request), encoding="utf-8")
        output = self.work / f"report-{self.count}.json"
        run = subprocess.run(
            [sys.executable, str(APP / "run_analysis.py"), "--stations", str(PROD / "stations.csv"),
             "--readings", str(readings or self.empty_readings),
             "--calibrations", str(calibrations or self.empty_calibrations),
             "--request", str(request_file), "--state", str(PROD / "archive.sqlite"),
             "--output", str(output)],
            cwd=self.work, capture_output=True, encoding="utf-8", timeout=60,
        )
        self.assertEqual(run.returncode, 0, run.stderr)
        return json.loads(output.read_text(encoding="utf-8"))

    def test_production_history_then_followup_deliveries(self):
        for case in self.expected["historical"]:
            with self.subTest(stage=case["name"]):
                self.assert_report(self.deliver(case["request"]), case["report"])
        later, earlier = self.expected["followup"]
        stages = (
            ("follow-up delivery imported", later, HERE / "followup/readings.csv",
             HERE / "followup/calibrations.csv"),
            ("earlier cutoff after follow-up", earlier, None, None),
            ("old daily file replayed", later, HERE / "followup/replay-readings.csv", None),
        )
        for name, case, readings, calibrations in stages:
            with self.subTest(stage=name):
                self.assert_report(self.deliver(case["request"], readings, calibrations), case["report"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
