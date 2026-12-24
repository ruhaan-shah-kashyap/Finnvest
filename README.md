# Finnvest

Finnvest is an educational app designed to teach people how to use money in a variety of ways including but not limited to budgeting, saving, borrowing, and using markets. This application is based on a simulated version of money.

This repository contains the backend written with FastAPI, frontend, lessons and assessments, videos, and a learning AI Finny.

Model runtimes and weights of models are not included in this repository.

A self-trained AI model built from scratch is in development and is planned for a future Finnvest release. It is not included in this repository yet.

> **Use for educational purposes only.** Finnvest uses fictional balances and simulates financial transactions. Finnvest is not a bank, a broker, lender, payment system, or a source of personalized financial advice. Explanations provided by AI are not guaranteed to be correct.

## Contents of repository

- `app/` — FastAPI backend, authentication, learning features, simulations logic, consent workflow and API endpoints.
- `frontend/` — browser interface and static assets.
- `lesson_videos/` and `adult_lesson_videos/` — video lessons.
- `finny_training/` — Finny training. Model weights and private adapters are not included.
- `tests/` and `tools/` — automated tests, checks and maintenance scripts.
- `render.yaml` — configuration for Render deployments.

## Requirements

- Python 3.12 or newer (dependency file states compatibility range).
- Supported operating system and terminal.
- Internet access to install initial Python dependencies.

Finny features might require installation of additional local model runtimes (for example, Ollama), downloads of compatible models and additional configuration. Separate list of additional dependencies for Apple Silicon is contained in `requirements-finny-mac.txt`; these are not necessary to run the application.

## Running locally

For the standard packaged local setup follow `README-FIRST.txt`. The standard startup procedure is:

```bash
python3 verify_standalone.py
python3 RUN-FINNVEST.py
```

Open the printed local URL (standalone instructions contain `http://127.0.0.1:8001/`) After running the above commands you can stop the server with Ctrl+C.

Alternatively, if you want to develop in a way which allows direct FastAPI manipulation:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
uvicorn app.main:app --reload
```

On Windows activate the virtual environment using `.venv\\Scripts\\activate` instead of `source` command.

Application will create default SQLite database locally. Do not commit databases, user data, environment files, credentials and private models.

## Configuration and deployment

Configuration is read from environment variables; please see `app/config.py` and `LAUNCH-GUIDE.md` for the details about currently used settings. For the production environment:

- set `FINNVEST_ENV=prod`.
- provide unique random `FINNVEST_SECRET` of at least 32 characters length.
- configure `FINNVEST_DB` with persistent storage and database backups.
- configure public HTTPS URL and SMTP credentials through your hosting provider's secrets.
- restrict CORS origins to your actual frontend origins.
- keep credentials out of source code, commit history, logs, screenshots and bug reports.

The included `render.yaml` is a starting point for deployments and it is not a guarantee that deployment will be secure or production ready. Current configuration sets `FINNVEST_CHAT=off` so that chat feature will be disabled on the deployment until deliberate configuration and availability of the necessary local model infrastructure.

## Privacy, accounts, and child safety

Finnvest includes an account and guardian email approval workflow. **Email confirmation does not constitute legal verifiable parental consent under COPPA or other child protection laws.** Do not take the inclusion of workflow as compliance certification.

Before deploying service with real users or children, the operator should perform a legal/privacy assessment, find out applicable consent requirements, review the privacy policy and terms, establish retention/deletion and incident response procedures and validate the production configuration. Do not use real personal information in test accounts or public bug reports.

## Testing and release notes

Please refer to `RELEASE-VALIDATION.md`, `BETA-TEST-PLAN.md` and `LAUNCH-GUIDE.md` for validation results, limitations, and deployment instructions. Automated checks are not substitutes for end-to-end testing, accessibility testing, security testing, and pilot run.

## Ownership and rights

Original Finnvest application code, original lesson materials and original media is proprietary and all rights are reserved by the respective right owners. **This repository does not grant rights to copy, modify, redistribute, host or commercially use Finnvest.** See [COPYRIGHT.md](COPYRIGHT.md).

Third-party libraries, services, fonts and any downloaded models independently remain under their own licenses and terms. Their inclusion or mentioning does not transfer the ownership to Finnvest.

## Support

For any help with this project, contact: support.finnvest@gmail.com