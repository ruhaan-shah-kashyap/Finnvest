"""All environment-driven settings in one place."""
import os
import warnings
from pathlib import Path
from dotenv import load_dotenv

# Anchor the default SQLite file to the project rather than the terminal's current directory.
# Existing finnovate.db files placed beside requirements.txt remain compatible.
_PROJECT_ROOT = Path(__file__).resolve().parent.parent
# Optional private local configuration. Keep this file OFF Git and out of shared ZIPs.
load_dotenv(_PROJECT_ROOT / "finny.local.env", override=False)
ENV = os.environ.get("FINNVEST_ENV", os.environ.get("FINNOVATE_ENV", "dev"))  # "dev" or "prod"
_DEFAULT_DATABASE = "sqlite:///" + (_PROJECT_ROOT / "finnovate.db").as_posix()
DATABASE_URL = os.environ.get("FINNVEST_DB") or os.environ.get("FINNOVATE_DB") or _DEFAULT_DATABASE

_DEV_SECRET = "dev-only-secret-do-not-use-in-production-0000"
SECRET_KEY = os.environ.get("FINNVEST_SECRET", os.environ.get("FINNOVATE_SECRET", ""))
if not SECRET_KEY:
    if ENV == "prod":
        raise RuntimeError("Set FINNVEST_SECRET (32+ random chars) when FINNVEST_ENV=prod")
    SECRET_KEY = _DEV_SECRET
    warnings.warn("Using the insecure dev JWT secret. Set FINNVEST_SECRET before deploying.")
elif ENV == "prod" and len(SECRET_KEY) < 32:
    raise RuntimeError("FINNVEST_SECRET must be at least 32 characters in prod")

# Comma-separated list of allowed browser origins for the frontend.
CORS_ORIGINS = [o.strip() for o in os.environ.get(
    "FINNVEST_CORS", os.environ.get("FINNOVATE_CORS", "http://localhost:5173,http://localhost:3000,http://127.0.0.1:5173")
).split(",") if o.strip()]

# Never silently pass a lesson without content. An opt-in dev stub is available for debugging.
ALLOW_EMPTY_LESSONS = os.environ.get("FINNVEST_ALLOW_EMPTY_LESSONS", os.environ.get("FINNOVATE_ALLOW_EMPTY_LESSONS", "0")) == "1"

# ---- Game economy (all money in integer cents) ----
STARTING_CHECKING_CENTS = 50_000        # $500
WEEKLY_ALLOWANCE_CENTS = 2_500          # $25 every 7 sim-days
LESSON_CASH_PER_XP_CENTS = 25           # 20 XP lesson -> $5.00 virtual cash
PASS_SCORE = 33                         # One of three answers correct (33% rounded)
SAVINGS_APY = 0.04
LOAN_APR = 0.09
LATE_FEE_CENTS = 3_500
MAX_SIM_DAY = 3_650                     # 10 simulated years
MARKET_HORIZON = MAX_SIM_DAY + 1


# ---- Finny: downloaded open-weight models only. NO external AI APIs. ----
# fusion: combine gpt-oss, DeepSeek-R1 and Qwen3 via local Ollama.
# auto: choose your trained Finny adapter first, then one local Ollama model.
FINNY_PROVIDER = os.environ.get("FINNVEST_FINNY_PROVIDER", "fusion").strip().lower()
FINNY_MODEL_IDS = {
    "ollama": os.environ.get("FINNVEST_OLLAMA_MODEL", "gpt-oss:20b").strip(),
    "trained": os.environ.get("FINNVEST_FINNY_BASE_MODEL", "mlx-community/DeepSeek-R1-Distill-Qwen-1.5B-4bit").strip(),
}
FINNY_FUSION_MODELS = {
    "openai": os.environ.get("FINNVEST_FUSION_OPENAI_MODEL", "gpt-oss:20b").strip(),
    "deepseek": os.environ.get("FINNVEST_FUSION_DEEPSEEK_MODEL", "deepseek-r1:8b").strip(),
    "qwen": os.environ.get("FINNVEST_FUSION_QWEN_MODEL", "qwen3:8b").strip(),
}
# Deliberately not environment-configurable: Finny can't make arbitrary network requests.
FINNY_OLLAMA_URL = "http://127.0.0.1:11434"

# Finny local fine-tuned model (adapter files created by TRAIN-FINNY-MAC.command).
# No model weights are bundled with the project.
FINNY_TRAINED_ADAPTER_DIR = Path(os.environ.get(
    "FINNVEST_FINNY_ADAPTER_DIR", str(_PROJECT_ROOT / "finny_training" / "adapters" / "finny")
)).expanduser().resolve()

# Finnvest support and parent-approval mail. Outgoing mail stays disabled without
# the Gmail App Password and public URL; never store credentials in app code.
FINNVEST_SUPPORT_EMAIL = 'support.finnvest@gmail.com'
# Use a publicly reachable HTTPS FINNVEST_PUBLIC_URL when deploying.
FINNVEST_PUBLIC_URL = os.environ.get("FINNVEST_PUBLIC_URL", "").rstrip("/")
FINNVEST_SMTP_HOST = os.environ.get("FINNVEST_SMTP_HOST", "smtp.gmail.com")
FINNVEST_SMTP_PORT = int(os.environ.get("FINNVEST_SMTP_PORT", "587"))
FINNVEST_SMTP_USER = os.environ.get("FINNVEST_SMTP_USER", FINNVEST_SUPPORT_EMAIL)
FINNVEST_SMTP_PASSWORD = os.environ.get("FINNVEST_SMTP_PASSWORD", "")
FINNVEST_SMTP_FROM = os.environ.get("FINNVEST_SMTP_FROM", f"Finnvest Support <{FINNVEST_SUPPORT_EMAIL}>")
FINNVEST_SMTP_TLS = os.environ.get("FINNVEST_SMTP_TLS", "1") == "1"
FINNVEST_TERMS_VERSION = "2026-11-21"
FINNVEST_TERMS_URL = "https://docs.google.com/document/d/1s2TnVTVD7OBOxpGPuUl5UUu6-bCxtxIGVU--PEXmkg0/edit?usp=sharing"
