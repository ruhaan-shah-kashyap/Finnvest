"""Response privacy policy, independent of database and account state."""
from pathlib import PurePosixPath

VERSION = "4.1.0"
PUBLIC_PATHS = frozenset(("/", "/learn/kids", "/learn/adults", "/educators"))
PUBLIC_CSP = "default-src 'none'; img-src 'self'; style-src 'self' 'unsafe-inline'; base-uri 'self'; frame-ancestors 'none'; form-action 'self'"
GUARDIAN_CSP = "default-src 'none'; style-src 'unsafe-inline'; img-src 'self'; form-action 'self'; frame-ancestors 'none'; base-uri 'none'"
BASE_CSP = "base-uri 'self'; object-src 'none'; frame-ancestors 'none'; form-action 'self'"
# Keep report-only until all original base scripts can be browser-tested. Inline
# handlers are required by the legacy app; do not claim nonce-based XSS protection.
PRIVATE_CSP_REPORT_ONLY = (
    "default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; "
    "img-src 'self' data: blob:; media-src 'self' blob:; font-src 'self' data:; "
    "connect-src 'self'; worker-src 'self' blob:; object-src 'none'; "
    "base-uri 'self'; frame-ancestors 'none'; form-action 'self'"
)
ANALYTICS_CSP = PUBLIC_CSP.replace("img-src 'self'", "img-src 'self' https://*.google-analytics.com https://*.googletagmanager.com") + (
    "; script-src 'self' https://www.googletagmanager.com"
    "; connect-src https://*.google-analytics.com https://*.analytics.google.com https://*.googletagmanager.com")
CACHEABLE_EXTENSIONS = frozenset((".js", ".css", ".svg", ".webp", ".png", ".jpg", ".jpeg"))

def response_policy(path: str, authorization: bool, version: str | None, method: str, status: int):
    headers = {
        "X-Content-Type-Options": "nosniff",
        "X-Frame-Options": "DENY",
        "Referrer-Policy": "strict-origin-when-cross-origin" if path in PUBLIC_PATHS else "no-referrer",
        "Cross-Origin-Resource-Policy": "same-origin",
        "Permissions-Policy": "camera=(), geolocation=(), payment=(), microphone=(self)",
        "Content-Security-Policy": PUBLIC_CSP if path in PUBLIC_PATHS else GUARDIAN_CSP if path == "/auth/guardian/confirm" else BASE_CSP,
    }
    from .public_site import ANALYTICS_PAGES, analytics_id
    if path in ANALYTICS_PAGES and analytics_id():
        headers["Content-Security-Policy"] = ANALYTICS_CSP
    if path == "/play":
        headers["Content-Security-Policy-Report-Only"] = PRIVATE_CSP_REPORT_ONLY
    # Only static frontend assets with the exact release version may be cached.
    # Never cache authenticated, account, preview, media or mutation responses.
    cacheable = (
        not authorization and method in ("GET", "HEAD") and status in (200, 304)
        and path.startswith("/app-ui/") and version == VERSION
        and PurePosixPath(path).suffix.lower() in CACHEABLE_EXTENSIONS
        and ".." not in PurePosixPath(path).parts
    )
    headers["Cache-Control"] = "private, max-age=3600" if cacheable else "no-store"
    if path not in PUBLIC_PATHS and path not in ("/robots.txt", "/sitemap.xml") and not path.startswith("/app-ui/assets/"):
        headers["X-Robots-Tag"] = "noindex, nofollow"
    return headers
