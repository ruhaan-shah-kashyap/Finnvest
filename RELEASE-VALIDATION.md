# Finnvest 4.1.0 — release validation

Internal test and beta preparation update based on the 4.0.0 overlay.
No database migration or modification of original video content.

| Check | Observed result |
|---|---|
| All ten cumulative 3.x milestone gates | Passed (isolated) |
| Python syntax | 60 files parsed |
| JavaScript syntax | 18 files parsed |
| JavaScript behavior | 14 suites passed, synthetic DOM/API where applicable |
| Testing Lab | 16 catalog scenarios; record/update/clear, guard, account isolation, local download, report schema |
| Report validation | Valid/malformed reports, duplicate result IDs, issue categorization, aggregation and privacy-first prioritization |
| Local HTTP smoke checker | 15 checks passed against loopback HTTP fixture; unauthorized success, missing assets and offline failure correctly detected |
| Course/assessment | 75 adult lessons, 750 questions; 2,048 sequence configurations |
| Practice/classroom/guide | 14 practice exercises, 36 questions; 18 worksheet plans, 18 reference cards |
| Public sites, backup, Finny | Existing isolated public, backup, policy, mocked-model and reliability regression checks passed |
| Original media | 48 MP4s and the original video map matched the original 2.7.6 ZIP byte-for-byte by SHA-256 |
| Real-browser fixture | Attempted, blocked: Chromium executable unavailable |

The 16 new guided scenarios are instructions for human testers, not
sixteen completed real-user tests. No installed-server result, actual
student beta, or actual visual verification is claimed.

## Outstanding dependencies and gates

The available package is a cumulative overlay, not the full installation.
It lacks 24 required original source/assets, all 50 original child lesson
files and the original integration fixture. SQLAlchemy and pytest were
unavailable in the verification environment. The updated browser fixture
includes the Testing Lab at four viewport sizes and both tracks, but could
not be launched here. Real authenticated database, actual local model/voice,
security/privacy review, accessibility review, host operations and educator
pilot evaluation remain outstanding. Use BETA-TEST-PLAN.md on the complete
installation. Legacy private CSP remains report-only; the conversation
concurrency guard remains single-process.

## Commands

- `python tools/verify_milestones.py` (all ten gates and new checks)
- `python tests/verify_update.py --strict --media`
- `python tests/check_browser_300.py` (requires working Chromium)
- `/bin/bash ./CHECK-FINNVEST-LIVE-MAC.command` while the complete server is running
- `python tools/release_gate.py` for read-only prerequisites

No public beta approval, compliance certification or numeric product score
is implied by the automated checks.
