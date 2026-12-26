# Finnvest launch guide

## Server settings (set on the host, never in code)
FINNVEST_ENV=prod
FINNVEST_SECRET=<output of: openssl rand -hex 32>
FINNVEST_DB=sqlite:////data/finnvest.db      (on a persistent disk; back it up daily)
FINNVEST_PUBLIC_URL=https://www.yourdomain.com
FINNVEST_SMTP_PASSWORD=<Gmail App Password for support.finnvest@gmail.com>
FINNVEST_GA_ID=G-HN6QD08ZXT

## Run (Python 3.12+, one server process only)
pip install -r requirements.txt
uvicorn app.main:app --host 0.0.0.0 --port $PORT --workers 1

## Hosting
Use a Python host with a persistent disk and HTTPS (for example Render or Railway paid plans, or a small VPS).
Wix cannot run this app. Upload the videos with it.
Finny needs Ollama and three large models on the same machine. Ordinary small hosts cannot run them.

## Wix domain
1. Add www.yourdomain.com as a custom domain at your host and copy its DNS values.
2. Wix > Domains > your domain > Manage DNS records: add the CNAME for www (and A record if given). Keep MX records.
3. Wait for HTTPS to activate, then test sign-up and a parent email.

## Before going public
- Test a real parent approval email end to end.
- Lawyer review of COPPA/privacy. Add analytics to the privacy policy. In GA4, turn off Google signals.
- Test Finny's answers with the real models.
