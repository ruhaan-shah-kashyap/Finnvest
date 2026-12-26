# Finnvest 4.1.0 — internal alpha and beta preparation

**Goal:** establish observable evidence before inviting outside testers. An
internal test and a synthetic regression test are not a public beta or
production certification.

## Gate 1 — complete local installation

1. Keep your existing installation and backup. Apply this cumulative update to
   the complete installed Finnvest folder, not to a previous update ZIP.
2. Launch the new installation using RUN-FINNVEST-MAC.command. In another
   Terminal, from the new Finnvest-4.1.0 folder, run:
   
   ```sh
   /bin/bash ./CHECK-FINNVEST-LIVE-MAC.command
   ```
   
   This checks the running loopback server's liveness, database readiness,
   public HTML, referenced static assets and unauthenticated denial on six
   private routes. It does not sign in, submit data, read private response
   bodies, or contact external hosts. A failed check must be investigated.
   Use --port if the local server runs on a different port.
3. Stop the server and run VERIFY-FINNVEST-MAC.command. With a configured
   Chromium installation, add --browser. Follow the prerequisite report.
   Run full original application integration on a disposable database only
   after verifying that the test fixtures isolate it from real accounts.

## Gate 2 — supervised internal alpha

Use a disposable, approved test account and fictional money values. Complete
the normal account/guardian approval process; do not bypass it. Do not use
real student data, real names, financial details, chat logs or credentials
in a test report. Do not connect real financial services.

1. Open **Testing** in the signed-in app.
2. Select the generic device category if desired. Start with the reload
   recovery scenario before recording other results: a reload clears the
   in-memory testing session.
3. Follow each scenario and compare the outcome with its expected result.
   Use the Open button to switch to the relevant page. Return to Testing
   to record an observation.
4. Choose Passed, Problem observed, Could not test, or Not applicable.
   For problems or blocked tests, select only the predefined issue type,
   impact and frequency. Do not mark unavailable dependencies as tested.
5. Open Report preview and save the JSON locally. Nothing uploads
   automatically. Share only voluntarily with the supervising tester.
   Export before any reload, sign-out or clear-session action. Retake a
   test by selecting its existing result and replacing it.

The checklist includes lesson discovery, reading, original video playback,
assessment, fictional notes, practice/retry, practice activity, insights,
worksheets, written guide, local tutor, navigation, keyboard access,
narrow screens, reload recovery and a report/export check. It does not
replace functional, accessibility, model-quality or privacy audits.

## Gate 3 — review the evidence

The owner can review saved structured reports using the local tool:

```sh
python3 tools/beta_reports.py /path/to/report-one.json /path/to/report-two.json
```

Pass --json for machine-readable aggregate output. Provide distinct files,
one final JSON report per testing session (avoid duplicate copies).
The tool rejects unsupported versions, unknown categories, duplicate
scenario records and unexpected fields. Counts are observations, not
unique users or statistical measures of educational effectiveness.

- **P0 — Privacy concern:** stop that testing area, inform the supervising
  adult/reviewer and resolve the issue before inviting anyone else.
- **P1 — Task blocker:** resolve crash, unavailable required dependency,
  inability to finish, or incorrect saved result; rerun the affected checks.
- **P2 — Degraded experience:** resolve misleading or confusing feedback,
  accessibility barriers and slow responses.
- **P3 — Cosmetic:** batch minor visual fixes.

Do not include private records or screenshots containing account details
in any issue tracker. The local report deliberately excludes free text.
Retest resolved issues and preserve separate, clearly labeled evidence.

## Gate 4 — conditions before inviting external testers

Complete actual browser and database integration; evaluate configured
Finny model and voice behavior; verify backup and restore; obtain an adult
supervisor and qualified review of data handling, consent, access controls,
retention, hosting and security. Include educators in an accessibility
and curriculum review. Agree on testing scope, feedback handling and
appropriate permissions before inviting participants. Keep the first pilot
small, supervised and fictional-data-only. Do not advertise the app as
production-ready on the basis of these checks.
