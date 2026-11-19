# Good first issues

Seeded issues for new contributors. File each one on GitHub with
the `good first issue` and `help wanted` labels.

## 1. Add a worst units table

Title: Show the units with the most uncertified defects

Description: After the per-unit summary, print a short table
of the three units with the highest uncertified defect count
(unit, uncertified count, safety-critical count, missed
inspection yes or no), so a fleet manager can see at a
glance which trucks need attention first. Ties should break
by safety-critical count, then by unit name.

Difficulty: Easy

Acceptance criteria: the table appears in text output with the
correct top three for the sample file (T-101 and T-102 tied
at 2 uncertified, then T-103 at 1, T-101 first on the unit
name tiebreak); JSON output is unchanged; a test checks the
table rows.

## 2. Add a defects by severity table

Title: Show defect counts by severity

Description: Add a short table after the per-unit summary
with one line per defect severity (none, minor,
safety-critical, plus any unknown severity values found),
each with the inspection count, so a fleet manager can see
the severity mix at a glance. Inspections with no defect
count under none.

Difficulty: Easy

Acceptance criteria: the severity table appears with the
correct counts for the sample file (minor 9, safety-critical
2, catastrophic 1, none 11); JSON output is unchanged; a
test checks the table rows.

## 3. Support a custom missed inspection window

Title: Let the missed inspection window be configurable

Description: Add a --missed-days flag that sets how many days
a unit can go without an inspection before it counts as
missed. The default stays at one day, so an inspection
yesterday or today is on time.

Difficulty: Easy

Acceptance criteria: a unit last inspected two days ago is
not flagged missed when --missed-days 2 is passed, and is
flagged without the flag; a test covers both cases; README
documents the flag.

## 4. Report the oldest uncertified defect in the summary

Title: Print the single oldest uncertified defect

Description: Add one line to the text summary naming the
oldest uncertified defect (inspection id, unit, defect
description, inspection date, days since reported), so a
fleet manager can act on the worst case without reading
every finding. When nothing is uncertified, the line is
omitted.

Difficulty: Easy

Acceptance criteria: the line appears for the sample file
naming I-017, unit T-106, Headlight out, reported
2026-11-14, 4 days ago; it is absent for the clean file;
JSON output is unchanged; a test checks both cases.
