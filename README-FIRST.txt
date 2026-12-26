FINNVEST 4.1.0 — FULL STANDALONE / FRESH DEVICE INSTALLATION
==========================================================

No previous Finnvest version is needed. This archive contains the
original application's source and curricula plus the cumulative 4.1.0
update. It contains no copied database or virtual environment. Accounts
and progress start fresh on this device. Follow the regular account
and guardian approval process. Use fictional financial information.

1. Extract this ZIP to a normal local folder.
2. Install Python 3.12 or newer (if it is not already installed).
   The first launch needs internet to download Python dependencies.
3. Open a terminal in the extracted Finnvest-4.1.0 folder.

   Mac or Linux:
       python3 verify_standalone.py
       python3 RUN-FINNVEST.py

   Windows:
       py -3 verify_standalone.py
       py -3 RUN-FINNVEST.py

   The existing Mac launcher is also included:
       /bin/zsh -f ./RUN-FINNVEST-MAC.command

4. Open http://127.0.0.1:8001/ in a web browser. Stop with Ctrl+C.

For optional Finny model or voice features, the original setup scripts
and source (when present) are included but model weights, downloaded
runtimes, and private settings are not. Local model downloads and
guardian email delivery may require separate configuration. Do not
bypass the approval process. No previous installation is required.

IMPORTANT: This release is for a local, supervised test. It does not
configure production hosting. Before sharing, a responsible adult must
review the original code/configuration, bundled original lesson media,
privacy requirements and credentials. Neither file checksums nor source
preflight prove actual full application startup on all operating systems.
Read BETA-TEST-PLAN.md and RELEASE-VALIDATION.md for existing limitations.

While the server is running, run the loopback smoke check:
    python3 tools/check_local_beta.py

The release validation report describes the previously tested update,
not a claim that the generated full archive has passed integration tests.
