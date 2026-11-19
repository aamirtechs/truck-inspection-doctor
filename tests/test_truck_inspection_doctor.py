"""Tests for truck-inspection-doctor."""

import io
import json
import os
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from datetime import datetime, timezone

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import truck_inspection_doctor as tid

EXAMPLES = os.path.join(os.path.dirname(os.path.dirname(
    os.path.abspath(__file__))), "examples")

AS_OF = datetime(2026, 11, 18, tzinfo=timezone.utc)

HEADER = ("inspection_id,unit_id,driver,inspection_date,"
          "defect_found,defect_severity,defect_description,"
          "repair_certified,repair_certified_at,dispatched,"
          "driver_signed,odometer\n")


def write_csv(content):
    """Write content to a temp CSV file and return its path."""
    handle = tempfile.NamedTemporaryFile(
        "w", suffix=".csv", delete=False, encoding="utf-8")
    handle.write(content)
    handle.close()
    return handle.name


def row(inspection_id="I-1", unit="T-101", driver="Ana",
        date="2026-11-18", defect="no", severity="none",
        description="", certified="no", certified_at="",
        dispatched="no", signed="yes", odometer="120100"):
    """Build one CSV row with the standard columns."""
    return ",".join([inspection_id, unit, driver, date, defect,
                     severity, description, certified, certified_at,
                     dispatched, signed, odometer]) + "\n"


def parse(content, as_of=AS_OF):
    """Parse CSV content and return (inspections, findings)."""
    return tid.parse_csv(write_csv(content), as_of)


def audit(content, as_of=AS_OF):
    """Parse CSV content and audit it, returning all findings."""
    inspections, findings = parse(content, as_of)
    findings.extend(tid.audit(inspections, as_of))
    return inspections, findings


def rules(findings):
    """Return the sorted rule names of a findings list."""
    return sorted(item.rule for item in findings)


def by_rule(findings, rule):
    """Return the findings with one rule name."""
    return [item for item in findings if item.rule == rule]


def run_cli(args):
    """Run the CLI with args, capturing stdout, returning (code, out)."""
    buffer = io.StringIO()
    with redirect_stdout(buffer):
        code = tid.main(args)
    return code, buffer.getvalue()


class TestParseTimestamp(unittest.TestCase):
    def test_iso_with_time(self):
        parsed = tid.parse_timestamp("2026-11-17 09:00")
        self.assertEqual((parsed.year, parsed.month, parsed.day,
                          parsed.hour), (2026, 11, 17, 9))

    def test_iso_with_z(self):
        parsed = tid.parse_timestamp("2026-11-17T09:00:00Z")
        self.assertEqual(parsed.tzinfo, timezone.utc)

    def test_date_only(self):
        parsed = tid.parse_timestamp("2026-11-17")
        self.assertEqual((parsed.year, parsed.month, parsed.day),
                         (2026, 11, 17))

    def test_day_month_year(self):
        parsed = tid.parse_timestamp("17/11/2026 09:00")
        self.assertEqual((parsed.day, parsed.month), (17, 11))

    def test_unreadable_returns_none(self):
        self.assertIsNone(tid.parse_timestamp("not-a-date"))

    def test_empty_returns_none(self):
        self.assertIsNone(tid.parse_timestamp(""))
        self.assertIsNone(tid.parse_timestamp(None))


class TestParseBool(unittest.TestCase):
    def test_true_values(self):
        for value in ("yes", "true", "1", "y", "YES", "True"):
            self.assertTrue(tid.parse_bool(value))

    def test_false_values(self):
        for value in ("no", "false", "0", "n", "", "NO"):
            self.assertFalse(tid.parse_bool(value))

    def test_unreadable_returns_none(self):
        self.assertIsNone(tid.parse_bool("maybe"))


class TestParseCsv(unittest.TestCase):
    def test_header_aliases(self):
        content = ("id,unit,date\n"
                   "I-1,T-101,2026-11-18\n")
        inspections, findings = parse(content)
        self.assertEqual(len(inspections), 1)
        self.assertEqual(inspections[0]["id"], "I-1")
        self.assertEqual(inspections[0]["unit"], "T-101")

    def test_bom_header(self):
        content = "\ufeff" + HEADER + row()
        inspections, findings = parse(content)
        self.assertEqual(len(inspections), 1)

    def test_extra_columns_ignored(self):
        content = (HEADER.rstrip("\n") + ",notes\n"
                   + row().rstrip("\n") + ",ok\n")
        inspections, findings = parse(content)
        self.assertEqual(len(inspections), 1)
        self.assertEqual(findings, [])

    def test_missing_id_column(self):
        content = "unit_id,inspection_date\nT-101,2026-11-18\n"
        with self.assertRaises(ValueError):
            parse(content)

    def test_missing_unit_column(self):
        content = "inspection_id,inspection_date\nI-1,2026-11-18\n"
        with self.assertRaises(ValueError):
            parse(content)

    def test_missing_date_column(self):
        content = "inspection_id,unit_id\nI-1,T-101\n"
        with self.assertRaises(ValueError):
            parse(content)

    def test_empty_file(self):
        with self.assertRaises(ValueError):
            parse("")

    def test_unreadable_file(self):
        with self.assertRaises(ValueError):
            tid.parse_csv("/nonexistent/inspections.csv", AS_OF)

    def test_blank_lines_skipped(self):
        content = HEADER + "\n" + row() + "\n"
        inspections, findings = parse(content)
        self.assertEqual(len(inspections), 1)

    def test_malformed_row(self):
        content = HEADER + row() + row("I-2")[:-1] + ",extra\n"
        inspections, findings = parse(content)
        self.assertEqual(len(inspections), 1)
        self.assertEqual(rules(findings), ["malformed-row"])

    def test_duplicate_inspection_id(self):
        content = HEADER + row("I-1") + row("I-1")
        inspections, findings = parse(content)
        self.assertEqual(rules(findings), ["duplicate-inspection-id"])

    def test_missing_inspection_id(self):
        content = HEADER + row(inspection_id="")
        inspections, findings = parse(content)
        self.assertEqual(rules(findings), ["missing-inspection-id"])

    def test_missing_unit_id(self):
        content = HEADER + row(unit="")
        inspections, findings = parse(content)
        self.assertEqual(rules(findings), ["missing-unit-id"])

    def test_missing_inspection_date(self):
        content = HEADER + row(date="")
        inspections, findings = parse(content)
        self.assertEqual(rules(findings), ["missing-inspection-date"])

    def test_invalid_inspection_date(self):
        content = HEADER + row(date="not-a-date")
        inspections, findings = parse(content)
        self.assertEqual(rules(findings), ["invalid-timestamp"])

    def test_invalid_certified_date(self):
        content = HEADER + row(defect="yes", severity="minor",
                               description="Wiper",
                               certified="yes",
                               certified_at="not-a-date")
        inspections, findings = parse(content)
        self.assertEqual(rules(findings), ["invalid-timestamp"])

    def test_future_inspection_date(self):
        content = HEADER + row(date="2026-12-01")
        inspections, findings = parse(content)
        self.assertEqual(rules(findings), ["future-timestamp"])


class TestAuditRules(unittest.TestCase):
    def test_clean_inspection(self):
        inspections, findings = audit(HEADER + row())
        self.assertEqual(findings, [])

    def test_missing_signature(self):
        inspections, findings = audit(HEADER + row(signed="no"))
        self.assertEqual(rules(findings), ["missing-signature"])

    def test_missing_odometer(self):
        inspections, findings = audit(HEADER + row(odometer=""))
        self.assertEqual(rules(findings), ["missing-odometer"])

    def test_safety_critical_uncertified(self):
        inspections, findings = audit(
            HEADER + row(defect="yes", severity="safety-critical",
                         description="Brake air leak"))
        self.assertEqual(rules(findings), ["defect-not-certified"])

    def test_safety_critical_dispatched(self):
        inspections, findings = audit(
            HEADER + row(defect="yes", severity="safety-critical",
                         description="Brake air leak",
                         certified="yes",
                         certified_at="2026-11-18",
                         dispatched="yes"))
        self.assertEqual(rules(findings),
                         ["safety-critical-dispatched"])

    def test_safety_critical_both_errors(self):
        inspections, findings = audit(
            HEADER + row(defect="yes", severity="safety-critical",
                         description="Brake air leak",
                         dispatched="yes"))
        self.assertEqual(rules(findings),
                         ["defect-not-certified",
                          "safety-critical-dispatched"])

    def test_certified_safety_critical_is_clean(self):
        inspections, findings = audit(
            HEADER + row(defect="yes", severity="safety-critical",
                         description="Cracked windshield",
                         certified="yes",
                         certified_at="2026-11-18"))
        self.assertEqual(findings, [])

    def test_minor_defect_uncertified(self):
        inspections, findings = audit(
            HEADER + row(defect="yes", severity="minor",
                         description="Worn wiper blade"))
        self.assertEqual(rules(findings),
                         ["minor-defect-uncertified"])

    def test_minor_defect_certified_is_clean(self):
        inspections, findings = audit(
            HEADER + row(defect="yes", severity="minor",
                         description="Worn wiper blade",
                         certified="yes",
                         certified_at="2026-11-18"))
        self.assertEqual(findings, [])

    def test_defect_no_description(self):
        inspections, findings = audit(
            HEADER + row(defect="yes", severity="minor",
                         certified="yes",
                         certified_at="2026-11-18"))
        self.assertEqual(rules(findings), ["defect-no-description"])

    def test_invalid_severity(self):
        inspections, findings = audit(
            HEADER + row(defect="yes", severity="catastrophic",
                         description="Steering play"))
        self.assertEqual(rules(findings), ["invalid-severity"])

    def test_missing_severity(self):
        inspections, findings = audit(
            HEADER + row(defect="yes", severity="",
                         description="Steering play"))
        self.assertEqual(rules(findings), ["missing-severity"])

    def test_duplicate_defect_no_fix(self):
        content = HEADER + row("I-1", date="2026-11-17",
                               defect="yes", severity="minor",
                               description="Worn wiper blade") \
            + row("I-2", date="2026-11-18",
                  defect="yes", severity="minor",
                  description="Worn wiper blade")
        inspections, findings = audit(content)
        self.assertEqual(rules(findings),
                         ["duplicate-defect",
                          "minor-defect-uncertified",
                          "minor-defect-uncertified"])

    def test_recurring_defect_after_fix(self):
        content = HEADER + row("I-1", date="2026-11-16",
                               defect="yes", severity="minor",
                               description="Worn wiper blade",
                               certified="yes",
                               certified_at="2026-11-16") \
            + row("I-2", date="2026-11-18",
                  defect="yes", severity="minor",
                  description="Worn wiper blade")
        inspections, findings = audit(content)
        self.assertIn("recurring-defect", rules(findings))
        self.assertIn("duplicate-defect", rules(findings))
        self.assertIn("minor-defect-uncertified", rules(findings))

    def test_same_defect_different_unit_is_clean(self):
        content = HEADER + row("I-1", unit="T-101", date="2026-11-17",
                               defect="yes", severity="minor",
                               description="Worn wiper blade",
                               certified="yes",
                               certified_at="2026-11-17") \
            + row("I-2", unit="T-102", date="2026-11-18",
                  defect="yes", severity="minor",
                  description="Worn wiper blade",
                  certified="yes",
                  certified_at="2026-11-18")
        inspections, findings = audit(content)
        self.assertEqual(findings, [])

    def test_missed_inspection(self):
        content = HEADER + row("I-1", date="2026-11-16")
        inspections, findings = audit(content)
        self.assertEqual(rules(findings), ["missed-inspection"])

    def test_yesterday_inspection_is_not_missed(self):
        content = HEADER + row("I-1", date="2026-11-17")
        inspections, findings = audit(content)
        self.assertEqual(findings, [])

    def test_today_inspection_is_not_missed(self):
        content = HEADER + row("I-1", date="2026-11-18")
        inspections, findings = audit(content)
        self.assertEqual(findings, [])

    def test_future_inspection_does_not_cover_missed(self):
        content = HEADER + row("I-1", date="2026-11-16") \
            + row("I-2", date="2026-12-01")
        inspections, findings = audit(content)
        self.assertEqual(rules(findings),
                         ["future-timestamp", "missed-inspection"])

    def test_missed_inspection_attached_to_latest_row(self):
        content = HEADER + row("I-1", date="2026-11-15") \
            + row("I-2", date="2026-11-16")
        inspections, findings = audit(content)
        missed = by_rule(findings, "missed-inspection")
        self.assertEqual(len(missed), 1)
        self.assertEqual(missed[0].inspection, "I-2")
        self.assertIn("T-101", missed[0].message)


class TestSummarize(unittest.TestCase):
    def test_sample_summary(self):
        path = os.path.join(EXAMPLES, "inspections.csv")
        inspections, findings = tid.parse_csv(path, AS_OF)
        findings.extend(tid.audit(inspections, AS_OF))
        summary = tid.summarize(inspections, findings, AS_OF)
        self.assertEqual(summary["inspections"], 23)
        self.assertEqual(summary["findings"], 24)
        self.assertEqual(summary["errors"], 15)
        self.assertEqual(summary["warnings"], 9)
        self.assertEqual(summary["units"], 7)
        self.assertEqual(summary["units_missed"], 2)
        self.assertEqual(summary["safety_critical"], 2)
        self.assertEqual(summary["uncertified_defects"], 6)

    def test_clean_summary(self):
        path = os.path.join(EXAMPLES, "clean.csv")
        inspections, findings = tid.parse_csv(path, AS_OF)
        findings.extend(tid.audit(inspections, AS_OF))
        summary = tid.summarize(inspections, findings, AS_OF)
        self.assertEqual(summary["findings"], 0)
        self.assertEqual(summary["units"], 3)
        self.assertEqual(summary["units_missed"], 0)

    def test_per_unit(self):
        path = os.path.join(EXAMPLES, "inspections.csv")
        inspections, findings = tid.parse_csv(path, AS_OF)
        findings.extend(tid.audit(inspections, AS_OF))
        summary = tid.summarize(inspections, findings, AS_OF)
        units = {item["unit"]: item
                 for item in summary["per_unit"]}
        self.assertEqual(units["T-102"]["inspections"], 3)
        self.assertEqual(units["T-102"]["defects"], 3)
        self.assertEqual(units["T-102"]["uncertified"], 2)
        self.assertEqual(units["T-103"]["safety_critical"], 1)
        self.assertEqual(units["T-107"]["inspections"], 1)


class TestCli(unittest.TestCase):
    def test_sample_text_output(self):
        path = os.path.join(EXAMPLES, "inspections.csv")
        code, out = run_cli([path, "--as-of", "2026-11-18"])
        self.assertEqual(code, 0)
        self.assertIn("Inspections: 23, findings: 24, errors: 15, "
                      "warnings: 9", out)
        self.assertIn("Units: 7, units with a missed daily "
                      "inspection: 2", out)
        self.assertIn("safety-critical defects: 2, uncertified "
                      "defects: 6", out)

    def test_check_exits_1_on_sample(self):
        path = os.path.join(EXAMPLES, "inspections.csv")
        code, out = run_cli([path, "--as-of", "2026-11-18",
                             "--check"])
        self.assertEqual(code, 1)

    def test_clean_check_exits_0(self):
        path = os.path.join(EXAMPLES, "clean.csv")
        code, out = run_cli([path, "--as-of", "2026-11-18",
                             "--check"])
        self.assertEqual(code, 0)
        self.assertIn("All inspections clean.", out)

    def test_warnings_only_check_exits_0(self):
        path = os.path.join(EXAMPLES, "warnings-only.csv")
        code, out = run_cli([path, "--as-of", "2026-11-18",
                             "--check"])
        self.assertEqual(code, 0)

    def test_warnings_only_strict_exits_1(self):
        path = os.path.join(EXAMPLES, "warnings-only.csv")
        code, out = run_cli([path, "--as-of", "2026-11-18",
                             "--check", "--strict"])
        self.assertEqual(code, 1)

    def test_json_output(self):
        path = os.path.join(EXAMPLES, "clean.csv")
        code, out = run_cli([path, "--as-of", "2026-11-18",
                             "--json"])
        self.assertEqual(code, 0)
        report = json.loads(out)
        self.assertEqual(report["inspections"], 3)
        self.assertEqual(report["findings"], [])
        self.assertEqual(report["units"], 3)

    def test_json_findings_shape(self):
        path = os.path.join(EXAMPLES, "inspections.csv")
        code, out = run_cli([path, "--as-of", "2026-11-18",
                             "--json"])
        report = json.loads(out)
        self.assertEqual(len(report["findings"]), 24)
        first = report["findings"][0]
        self.assertEqual(set(first), {"inspection", "rule",
                                     "severity", "message"})

    def test_out_writes_file(self):
        path = os.path.join(EXAMPLES, "clean.csv")
        handle = tempfile.NamedTemporaryFile(
            "w", suffix=".txt", delete=False, encoding="utf-8")
        handle.close()
        code, out = run_cli([path, "--as-of", "2026-11-18",
                             "--out", handle.name])
        self.assertEqual(code, 0)
        self.assertEqual(out, "")
        with open(handle.name, encoding="utf-8") as reader:
            self.assertIn("All inspections clean.", reader.read())
        os.unlink(handle.name)

    def test_missing_file_exits_2(self):
        code, out = run_cli(["/nonexistent/inspections.csv"])
        self.assertEqual(code, 2)

    def test_bad_as_of_exits_2(self):
        path = os.path.join(EXAMPLES, "clean.csv")
        code, out = run_cli([path, "--as-of", "not-a-date"])
        self.assertEqual(code, 2)


if __name__ == "__main__":
    unittest.main()
