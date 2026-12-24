# Finnvest

Finnvest is an educational personal-finance learning application built around **simulated money**. It combines lessons and practice activities with a virtual financial environment for learning concepts such as budgeting, saving, borrowing, and markets.

The application includes a FastAPI backend, a browser-based frontend, lesson and assessment content, video lessons, and Finny, an AI learning coach designed to run with locally hosted models. Model runtimes and model weights are not bundled with this repository.

> **Educational use only.** Finnvest uses fictional balances and simulated financial activities. It is not a bank, brokerage, lender, payment service, or source of individualized financial advice. AI-generated explanations can be incorrect and should be reviewed.

## Repository contents

- `app/` — FastAPI application, authentication, learning features, simulation logic, consent workflow, and API routes.
- `frontend/` — browser interface and static assets.
- `lesson_videos/` and `adult_lesson_videos/` — lesson video content.
- `finny_training/` — Finny-related training and setup code. Model weights and private adapters are not included.
- `tests/` and `tools/` — automated tests, verification utilities, and maintenance scripts.
- `render.yaml` — Render deployment configuration.

## Requirements

- Python 3.12 or newer (the dependency file documents the tested compatibility range).
- A supported operating system and a terminal.
- Internet access for the initial Python dependency installation.

Optional Finny features may require a separately installed local model runtime (such as Ollama), compatible model downloads, and additional configuration. The optional Apple Silicon training dependencies are listed separately in `requirements-finny-mac.txt`; they are not needed to run the standard web application.

## Run locally

For the packaged local setup, follow `README-FIRST.txt`. The standard launch script is:

```bash
python3 verify_standalone.py
python3 RUN-FINNVEST.py
```

Then open the local address printed by the launcher (the standalone guide documents `http://127.0.0.1:8001/`). Stop the server with Ctrl+C.

For a development setup using the FastAPI application directly:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
uvicorn app.main:app --reload
```

On Windows, activate the environment with `.venv\\Scripts\\activate` instead of the `source` command.

The application creates its default SQLite database locally. Do not commit databases, user records, environment files, credentials, or private model files.

## Configuration and deployment

Configuration is read from environment variables; see `app/config.py` and `LAUNCH-GUIDE.md` for the current settings. In production:

- Set `FINNVEST_ENV=prod`.
- Supply a unique, randomly generated `FINNVEST_SECRET` of at least 32 characters.
- Configure `FINNVEST_DB` to use a persistent database/storage location and maintain backups.
- Configure the public HTTPS URL and SMTP credentials through the hosting provider's secret/environment settings.
- Restrict CORS origins to the actual frontend origins.
- Keep credentials out of source code, commit history, logs, screenshots, and issue reports.

The included `render.yaml` is a deployment starting point, not a guarantee that a deployment is secure or production-ready. The current configuration sets `FINNVEST_CHAT=off`; the chat feature remains disabled on that deployment unless deliberately reconfigured and supported by the required local model infrastructure.

## Privacy, accounts, and child safety

Finnvest includes an account and guardian-email approval workflow. **An email confirmation alone does not establish legal verifiable parental consent under COPPA or satisfy every applicable child-privacy law.** Do not interpret the presence of the workflow as a compliance certification.

Before operating the service with children or real users, the operator must obtain qualified legal/privacy review, assess applicable consent requirements, review the privacy policy and terms, establish retention/deletion and incident-response procedures, and verify the production configuration. Do not put real personal information into test accounts or public issue reports.

## Tests and release notes

See `RELEASE-VALIDATION.md`, `BETA-TEST-PLAN.md`, and `LAUNCH-GUIDE.md` for the existing validation results, known limitations, and deployment notes. Automated checks do not replace end-to-end testing, accessibility review, security testing, or a supervised pilot.

## Ownership and permissions

Finnvest's original application code, original lesson materials, and original media are proprietary and all rights are reserved by their respective rights holders. **This repository does not grant permission to copy, modify, redistribute, host, or commercially use Finnvest.** See [COPYRIGHT.md](COPYRIGHT.md).

Third-party libraries, services, fonts, and any separately downloaded models remain subject to their own licenses and terms. Their inclusion or mention does not transfer ownership to Finnvest.

## Support

For project support, contact: support.finnvest@gmail.com
