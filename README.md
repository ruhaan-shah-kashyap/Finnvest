# Finnvest

Finnvest is an educational app I developed in collaboration with Soren Rezvani to help people learn about money through topics like budgeting, saving, borrowing, and markets. It uses simulated money, so the balances and transactions are fictional.

This repository contains the FastAPI backend, frontend, lessons, assessments, videos, and the Finny learning assistant. Model runtimes and model weights are not included here. [Finnvest AI](https://huggingface.co/ruhaan-shah-kashyap/Finnvest-AI) is my independent project to train a language model from scratch for a future Finnvest release. I am developing it separately on my own, and it is not part of this repository yet.

> **For educational use only.** Finnvest uses fictional balances and simulated transactions. It is not a bank, broker, lender, payment system, or source of personalized financial advice. AI explanations can be wrong.

## What's in this repository?

- `app/` — FastAPI backend, authentication, learning features, simulation logic, consent workflow, and API endpoints.
- `frontend/` — Browser interface and static assets.
- `lesson_videos/` and `adult_lesson_videos/` — Video lessons.
- `finny_training/` — Finny training code. Model weights and private adapters are not included.
- `tests/` and `tools/` — Automated tests, checks, and maintenance scripts.
- `render.yaml` — Render deployment configuration.

## Requirements

- Python 3.12 or newer (the dependency files specify the supported range).
- A supported operating system and terminal.
- Internet access to install the initial Python dependencies.

Some Finny features may need an additional local model runtime, such as Ollama, compatible model downloads, and extra configuration. Apple Silicon-specific dependencies are listed separately in `requirements-finny-mac.txt`; they are not needed to run the main app.

## Run locally

For the packaged setup, start with `README-FIRST.txt`. The standard startup commands are:

```bash
python3 verify_standalone.py
python3 RUN-FINNVEST.py
```

Open the local URL printed by the script (the standalone instructions use `http://127.0.0.1:8001/`). Press Ctrl+C to stop the server.

For direct FastAPI development, you can use:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
uvicorn app.main:app --reload
```

On Windows, activate the environment with `.venv\\Scripts\\activate` instead of the `source` command.

The app creates a local SQLite database by default. Please do not commit databases, user data, environment files, credentials, or private models.

## Configuration and deployment

Settings are read from environment variables. See `app/config.py` and `LAUNCH-GUIDE.md` for the current options.

For a production deployment:

- Set `FINNVEST_ENV=prod`.
- Set a unique, randomly generated `FINNVEST_SECRET` of at least 32 characters.
- Configure `FINNVEST_DB` with persistent storage and database backups.
- Set the public HTTPS URL and SMTP credentials using your hosting provider's secrets.
- Restrict CORS origins to the actual frontend origins.
- Keep credentials out of source code, commit history, logs, screenshots, and bug reports.

The included `render.yaml` is a starting point, not a guarantee that a deployment is secure or production-ready. The current configuration sets `FINNVEST_CHAT=off`, so chat stays disabled until it is deliberately configured and the required local model infrastructure is available.

## Privacy, accounts, and child safety

Finnvest includes an account workflow with guardian email approval. **An email confirmation is not the same as legally verifiable parental consent under COPPA or other child-protection laws.** Including this workflow does not mean the app is certified as legally compliant.

Before using the service with real users or children, the operator should review applicable consent requirements, privacy policies and terms, data-retention and deletion procedures, incident response, and the production configuration. Do not use real personal information in test accounts or public bug reports.

## Testing and release notes

See `RELEASE-VALIDATION.md`, `BETA-TEST-PLAN.md`, and `LAUNCH-GUIDE.md` for validation results, known limitations, and deployment instructions. Automated checks do not replace end-to-end, accessibility, security, or pilot testing.

## Ownership and rights

The original Finnvest application code, lesson materials, and media are proprietary, with rights reserved by their respective owners. **This repository does not grant permission to copy, modify, redistribute, host, or commercially use Finnvest.** See [COPYRIGHT.md](COPYRIGHT.md).

Third-party libraries, services, fonts, and downloaded models remain under their own licenses and terms. Mentioning or including them does not transfer their ownership to Finnvest.

## Support

For help with this project, contact: support.finnvest@gmail.com
