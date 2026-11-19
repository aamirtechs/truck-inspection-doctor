# Changelog

## 1.0.0 - 2026-11-19

Initial release.

* Daily inspection audit over a fleet DVIR and pre-trip
  inspection CSV export: units with a missed daily
  inspection, defects with no repair certification,
  safety-critical defects with the truck still dispatched,
  defects reported twice with no fix, and defects that came
  back after a certified fix.
* Signature and data quality checks: inspections with no
  driver signature, duplicate and missing inspection ids,
  missing unit ids and inspection dates, malformed rows,
  invalid and future timestamps, missing and invalid defect
  severities, and defects with no description.
* A per-unit summary table with inspections, defects,
  safety-critical defects, and uncertified defects per unit,
  plus the unit count, the missed-inspection count, the
  safety-critical count, and the uncertified defect count.
* Defensive timestamp parsing (ISO 8601 with or without a
  timezone, plus common day/month/year forms) and yes/no
  parsing; a bad row is reported as a finding and never
  crashes the run. UTF-8 BOM headers and extra columns
  handled.
* Findings carry an inspection id, a rule name, a severity
  (error or warning), and a message; errors and warnings are
  counted in the summary.
* Text and --json output, --out file output, and an --as-of
  threshold, and a --check CI gate that exits 1 on errors
  (and on warnings with --strict).
* Zero dependencies, Python 3.10 or newer.
