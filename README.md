# truck-inspection-doctor

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://github.com/aamirtechs/truck-inspection-doctor/blob/main/LICENSE) [![PRs Welcome](https://img.shields.io/badge/PRs-welcome-brightgreen.svg)](https://github.com/aamirtechs/truck-inspection-doctor/issues)

A zero-dependency Python CLI that audits a fleet DVIR and
pre-trip inspection CSV export for the compliance problems
that put a truck out of service: units with a missed daily
inspection, defects with no repair certification,
safety-critical defects with the truck still dispatched,
defects reported twice with no fix, inspections with no
driver signature, duplicate inspection ids, and bad data
such as malformed rows, invalid or future dates, and
missing fields. It also prints a per-unit summary table, so
a fleet manager can see which trucks are out of compliance.

49 CFR 396.11 and 396.13 require a daily driver vehicle
inspection report covering 11 named items, a repair
certification before the truck runs again, and 3-month
retention, and the FMCSA 2026 rule explicitly authorizes
electronic DVIRs. Electronic DVIRs live in paid fleet SaaS,
but nobody audits the exported inspections file offline to
say which units are out of compliance. This tool is that
audit: it flags every gap from the export alone, and never
touches your fleet system.

## Install

Requires Python 3.10 or newer. No dependencies beyond the
standard library.

```bash
pip install truck-inspection-doctor
```

Or run it straight from the source checkout:

```bash
python3 truck_inspection_doctor.py examples/inspections.csv
```

## Input format

A CSV export with a header row, from an electronic DVIR app
or a fleet inspection spreadsheet. Columns used:
`inspection_id` (or `id`), `unit_id` (or `unit`),
`driver`, `inspection_date` (or `date`),
`defect_found`, `defect_severity`, `defect_description`,
`repair_certified`, `repair_certified_at`, `dispatched`,
`driver_signed`, and `odometer`. Extra columns are ignored,
so a full inspections export works as-is. A UTF-8 BOM header
is handled. Only `inspection_id`, `unit_id`, and
`inspection_date` are required; the other columns are
optional, and the checks that need a missing column are
skipped.

Yes/no fields accept `yes`, `no`, `true`, `false`, `1`,
`0`, `y`, and `n` (case-insensitive).

Dates accept ISO 8601 with or without a timezone
(`2026-11-18`, `2026-11-18T09:00:00Z`), plus
day/month/year and month/day/year forms. A date with no
timezone is read as UTC.

```csv
inspection_id,unit_id,driver,inspection_date,defect_found,defect_severity,defect_description,repair_certified,repair_certified_at,dispatched,driver_signed,odometer
I-001,T-101,Ana,2026-11-18,no,none,,no,,no,yes,120100
I-002,T-102,Ben,2026-11-18,yes,minor,Worn wiper blade,no,,no,yes,98450
I-003,T-103,Cara,2026-11-17,yes,safety-critical,Brake air leak,no,,yes,yes,201300
I-004,T-104,Dan,2026-11-16,no,none,,no,,no,yes,150000
I-005,T-105,Eve,2026-11-18,yes,safety-critical,Cracked windshield,yes,2026-11-18,no,yes,88200
```

## What it checks

Errors, the ones that mean a truck is out of compliance or
data that cannot be trusted:

* `missed-inspection`: a unit whose latest inspection is
  more than one day before `--as-of`, so the daily
  inspection for yesterday is missing. The finding is
  attached to the unit's latest inspection row. A
  future-dated inspection does not cover the gap.
* `defect-not-certified`: a safety-critical defect with no
  repair certification, so the truck must not run until it
  is certified.
* `safety-critical-dispatched`: a safety-critical defect
  was found and the truck was still dispatched.
* `duplicate-defect`: the same defect description on the
  same unit reported again with no repair certification, so
  it was reported twice with no fix.
* `missing-signature`: an inspection with no driver
  signature, so the DVIR is not a signed driver report.
* `duplicate-inspection-id`: the same inspection id twice
  in the export.
* `missing-inspection-id`: a row with no inspection id, so
  the inspection cannot be matched to a unit.
* `missing-unit-id`: an inspection with no unit id, so it
  cannot be matched to a truck.
* `missing-inspection-date`: an inspection with no
  inspection date, so the daily inspection chain cannot be
  checked.
* `missing-severity`: a defect was found but no defect
  severity is recorded.
* `invalid-severity`: a defect severity that is not a known
  severity (none, minor, safety-critical).
* `malformed-row`: a row with the wrong number of fields.
  The row is skipped and reported, never a crash.
* `invalid-timestamp`: a date field that matches no known
  format. The row is still audited on the fields that did
  parse.
* `future-timestamp`: an `inspection_date` after `--as-of`
  (default now).

Warnings, patterns worth investigating:

* `minor-defect-uncertified`: a minor defect with no repair
  certification, so it should be fixed before it becomes a
  safety problem.
* `recurring-defect`: a defect on a unit that was certified
  before and came back, so the fix did not hold. A defect
  that comes back uncertified fires both this and
  `duplicate-defect`.
* `defect-no-description`: a defect was found but no defect
  description is recorded, so the repair cannot be matched
  to a fix.
* `missing-odometer`: an inspection with no odometer
  reading, so mileage between inspections cannot be
  checked.

The summary reports the unit count, the units with a missed
daily inspection, the safety-critical defect count, the
uncertified defect count, and a per-unit table with
inspections, defects, safety-critical defects, and
uncertified defects per unit.

## Usage

```bash
python3 truck_inspection_doctor.py examples/inspections.csv --as-of 2026-11-18
```

Captured output:

```
ERROR [invalid-timestamp] I-014: inspection_date 'not-a-date' is not a readable date
ERROR [future-timestamp] I-015: inspection_date 2026-12-01 00:00 is after the as-of date 2026-11-18 00:00
ERROR [duplicate-inspection-id] I-001: inspection id appears more than once in the export
ERROR [malformed-row] row 21: row has 13 fields but the header has 12, so the row was skipped
ERROR [missing-inspection-id] row 22: row has no inspection id, so the inspection cannot be matched to a unit
ERROR [missing-unit-id] I-020: inspection has no unit id, so it cannot be matched to a truck
ERROR [missing-inspection-date] I-021: inspection has no inspection date, so the daily inspection chain cannot be checked
WARNING [minor-defect-uncertified] I-002: a minor defect has no repair certification, so it should be fixed before it becomes a safety problem
ERROR [duplicate-defect] I-002: defect 'Worn wiper blade' on unit T-102 was already reported and has no repair certification, so it was reported twice with no fix
WARNING [recurring-defect] I-002: defect 'Worn wiper blade' on unit T-102 was certified before and came back, so the fix did not hold
ERROR [defect-not-certified] I-003: a safety-critical defect has no repair certification, so the truck must not run until it is certified
ERROR [safety-critical-dispatched] I-003: a safety-critical defect was found and the truck was still dispatched
WARNING [minor-defect-uncertified] I-007: a minor defect has no repair certification, so it should be fixed before it becomes a safety problem
ERROR [duplicate-defect] I-007: defect 'Worn wiper blade' on unit T-102 was already reported and has no repair certification, so it was reported twice with no fix
WARNING [recurring-defect] I-007: defect 'Worn wiper blade' on unit T-102 was certified before and came back, so the fix did not hold
ERROR [missing-signature] I-008: inspection has no driver signature, so the DVIR is not a signed driver report
WARNING [defect-no-description] I-010: a defect was found but no defect description is recorded, so the repair cannot be matched to a fix
WARNING [minor-defect-uncertified] I-010: a minor defect has no repair certification, so it should be fixed before it becomes a safety problem
WARNING [defect-no-description] I-016: a defect was found but no defect description is recorded, so the repair cannot be matched to a fix
WARNING [minor-defect-uncertified] I-017: a minor defect has no repair certification, so it should be fixed before it becomes a safety problem
WARNING [missing-odometer] I-018: inspection has no odometer reading, so mileage between inspections cannot be checked
ERROR [invalid-severity] I-022: defect severity 'catastrophic' is not a known severity (none, minor, safety-critical)
ERROR [missed-inspection] I-004: unit T-104 has no inspection since 2026-11-16, so the daily inspection for 2026-11-17 is missing
ERROR [missed-inspection] I-009: unit T-106 has no inspection since 2026-11-15, so the daily inspection for 2026-11-17 is missing

Inspections: 23, findings: 24, errors: 15, warnings: 9
Units: 7, units with a missed daily inspection: 2, safety-critical defects: 2, uncertified defects: 6

Per-unit summary:
unit        inspections  defects   safety  uncertified
(no unit)             1        0        0            0
T-101                 6        3        0            2
T-102                 3        3        0            2
T-103                 4        1        1            1
T-104                 3        1        0            0
T-105                 3        3        1            0
T-106                 2        1        0            1
T-107                 1        0        0            0
```

The sample has 24 rows; the malformed row 21 is skipped, so
23 inspections are audited. The headline numbers are 2
units with a missed daily inspection (T-104 and T-106), 2
safety-critical defects, and 6 uncertified defects. The
worst case is T-103: a brake air leak with no repair
certification, and the truck was still dispatched. T-102
shows the same wiper blade defect three days running, twice
with no fix after it was certified once, so the fix did not
hold.

Use it as a CI gate: `--check` exits 1 when any error is
found, and 0 otherwise. On the sample above it exits 1:

```bash
python3 truck_inspection_doctor.py examples/inspections.csv --as-of 2026-11-18 --check
```

On `examples/clean.csv`, three clean inspections, it exits 0:

```
Inspections: 3, findings: 0, errors: 0, warnings: 0
Units: 3, units with a missed daily inspection: 0, safety-critical defects: 0, uncertified defects: 0

Per-unit summary:
unit        inspections  defects   safety  uncertified
T-101                 1        0        0            0
T-102                 1        1        0            0
T-103                 1        0        0            0

All inspections clean.
```

With `--strict`, `--check` also fails on warnings.
`examples/warnings-only.csv` has one minor defect with no
repair certification and one inspection with no odometer
reading, so it passes `--check` (exit 0) and fails
`--check --strict` (exit 1).

`--json` emits the summary, the per-unit table, and the
findings as JSON, and `--out` writes the report to a file.

## Options

| Flag | Meaning |
| --- | --- |
| `--as-of` | Date to compare timestamps against, for example 2026-11-18 (default: now) |
| `--json` | Emit JSON instead of text |
| `--check` | Exit 1 if any error is found |
| `--strict` | With --check, also exit 1 on warnings |
| `--out` | Write the report to a file |

## Edge cases

* A row with too many or too few fields is a malformed-row
  error and is skipped; the rest of the file is still
  audited.
* A bad date is an error, and the row is still audited on
  the fields that did parse, so one bad value never hides
  the other problems on the inspection. An inspection with
  an unreadable date is left out of the missed-inspection
  chain, so it never hides a missed day.
* A future-dated inspection is an error and does not count
  as the unit's latest inspection, so a future date never
  covers a missed daily inspection.
* Defect matching is per unit and case-insensitive on the
  description, so the same wiper blade on two different
  trucks is two different defects.
* A defect reported twice with no fix fires
  `duplicate-defect`; a defect that comes back after a
  certified fix fires `recurring-defect` as well.
* A blank line in the file is skipped silently. An
  inspection with no unit is grouped under `(no unit)` in
  the per-unit table.
* `--as-of` makes runs reproducible: without it, the
  future-timestamp check compares against the current time.

## Tests

```bash
python3 -m unittest discover -s tests -v
```

59 tests, all passing: timestamp and yes/no parsing, header
aliases and BOM handling, malformed rows, duplicate and
missing inspection and unit ids, missing inspection dates,
invalid and future timestamps, missing signatures and
odometers, safety-critical certification and dispatch rules,
minor defect rules, defect description and severity rules,
duplicate and recurring defect grouping, missed-inspection
windows, summary counts and per-unit tables, text and JSON
output, `--out` file output, and `--check` and `--strict`
exit codes. The same 59 tests pass under pytest.

## License

MIT. See [LICENSE](LICENSE).
