# Finnvest

Finnvest is an educational app that helps people learn about budgeting, saving, borrowing, and markets. It uses simulated money, so users can learn without making real financial transactions.

This repository contains the FastAPI backend, frontend, lessons and assessments, videos, and the Finny learning assistant. Model runtimes and model weights are not included.

A separate AI model trained from scratch is being developed for a future Finnvest release. It is not part of this repository.

> **Educational use only.** Finnvest uses fictional balances and simulated transactions. It is not a bank, broker, lender, payment system, or source of personalized financial advice. AI explanations may be wrong.

## What's in this repository

- `app/` — FastAPI backend, authentication, learning features, simulation logic, consent workflow, and API endpoints.
- `frontend/` — Browser interface and static assets.
- `lesson_videos/` and `adult_lesson_videos/` — Video lessons.
- `finny_training/` — Finny training files. Model weights and private adapters are not included.
- `tests/` and `tools/` — Automated tests, checks, and maintenance scripts.
- `render.yaml` — Starting configuration for Render deployments.

## Requirements

- Python 3.12 or newer.
- A supported operating system and terminal.
- Internet access to install the initial Python dependencies.

Some Finny features may need a local model runtime such as Ollama, a compatible model download, and extra configuration. Apple Silicon dependencies are listed separately in `requirements-finny-mac.txt`; they are not required to run the main app.

## Run locally

For the standard packaged setup, start with `README-FIRST.txt`. The usual commands are:

```bash
python3 verify_standalone.py
python3 RUN-FINNVEST.py
```

Open the local URL printed in the terminal (the standalone instructions use `http://127.0.0.1:8001/`). Press Ctrl+C to stop the server.

For direct FastAPI development, you can create a virtual environment and run:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
uvicorn app.main:app --reload
```

On Windows, activate the environment with `.venv\\Scripts\\activate`.

The app creates a local SQLite database. Do not commit databases, user data, environment files, credentials, or private models.

## Configuration and deployment

Settings are read from environment variables. Check `app/config.py` and `LAUNCH-GUIDE.md` for the current configuration details.

For a production deployment:

- Set `FINNVEST_ENV=prod`.
- Use a unique, randomly generated `FINNVEST_SECRET` of at least 32 characters.
- Configure `FINNVEST_DB` with persistent storage and database backups.
- Set up a public HTTPS URL and SMTP credentials through your hosting provider's secret manager.
- Limit CORS to your actual frontend origins.
- Keep credentials out of source code, commit history, logs, screenshots, and bug reports.

The included `render.yaml` is only a starting point; it does not guarantee a secure or production-ready deployment. The current configuration sets `FINNVEST_CHAT=off`, so chat stays disabled until it is deliberately configured and the required local model infrastructure is available.

## Privacy, accounts, and child safety

Finnvest has an account system and a guardian email approval workflow. **Email confirmation is not legally verifiable parental consent under COPPA or other child-protection laws.** Having this workflow does not mean the app is certified as legally compliant.

Before using the service with real users or children, the operator needs to review applicable laws and consent requirements, the privacy policy and terms, data retention and deletion, incident response, and the production configuration. Do not use real personal information in test accounts or public bug reports.

## Testing and release notes

See `RELEASE-VALIDATION.md`, `BETA-TEST-PLAN.md`, and `LAUNCH-GUIDE.md` for test results, known limitations, and deployment instructions. Automated checks do not replace end-to-end, accessibility, and security testing or a supervised pilot.

## Ownership and rights

The original Finnvest application code, lesson materials, and media are proprietary. All rights are reserved by their respective rights holders. **This repository does not grant permission to copy, modify, redistribute, host, or commercially use Finnvest.** See [COPYRIGHT.md](COPYRIGHT.md).

Third-party libraries, services, fonts, and downloaded models remain subject to their own licenses and terms. Mentioning or including them does not transfer ownership to Finnvest.

## Support

For help with the project, contact support.finnvest@gmail.com