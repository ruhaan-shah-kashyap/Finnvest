"""Public marketing pages; no account information or request Host in metadata."""
import json
import os
import re
from html import escape
from pathlib import Path
from urllib.parse import urlsplit
from fastapi import APIRouter, HTTPException
from fastapi.responses import HTMLResponse, PlainTextResponse, Response

router = APIRouter(include_in_schema=False)
PAGES = {'/': 'home', '/learn/kids': 'kids', '/learn/adults': 'adults', '/educators': 'educators'}
PUBLIC_DIR = Path(__file__).resolve().parent.parent / 'frontend' / 'public'


def site_origin():
    raw = os.environ.get('FINNVEST_PUBLIC_URL', '').strip().rstrip('/')
    if not raw:
        return None
    try:
        url = urlsplit(raw)
        _ = url.port  # Reject malformed port values before building canonical metadata.
        if (url.scheme != 'https' or not url.hostname or url.username or url.password
                or url.path or url.query or url.fragment or url.hostname in ('localhost', '127.0.0.1', '::1')
                or any(c.isspace() or c in '<>"\'' for c in raw)):
            return None
        return raw
    except ValueError:
        return None


# Never add the children's page or the app (/play) here.
ANALYTICS_PAGES = frozenset(('/', '/learn/adults', '/educators'))


def analytics_id():
    raw = os.environ.get('FINNVEST_GA_ID', '').strip()
    return raw if re.fullmatch(r'G-[A-Z0-9]{6,12}', raw) else None


def public_page(path):
    content = (PUBLIC_DIR / (PAGES[path] + '.html')).read_text(encoding='utf-8')
    origin = site_origin()
    tags = ''
    if origin:
        canonical = escape(origin + path, quote=True)
        image = escape(origin + '/app-ui/assets/social-preview.jpg', quote=True)
        tags = (f'<link rel="canonical" href="{canonical}">'
                f'<meta property="og:url" content="{canonical}">'
                f'<meta property="og:image" content="{image}">'
                '<meta property="og:image:width" content="1200"><meta property="og:image:height" content="630">'
                '<meta property="og:image:alt" content="Finnvest: Personal finance for kids and adults.">'
                f'<meta name="twitter:image" content="{image}">')
        data = json.dumps({'@context': 'https://schema.org', '@type': 'WebSite',
                           'name': 'Finnvest', 'url': origin + '/'})
        tags += f'<script type="application/ld+json">{data}</script>'
    ga = analytics_id()
    if ga and path in ANALYTICS_PAGES:
        content = content.replace('</body>', f'<script src="/app-ui/public/analytics.js?v=4.1.0" data-ga="{ga}" defer></script></body>')
    return HTMLResponse(content.replace('<!-- SEO_URLS -->', tags))


@router.get('/')
def home():
    return public_page('/')


@router.get('/learn/kids')
def kids():
    return public_page('/learn/kids')


@router.get('/learn/adults')
def adults():
    return public_page('/learn/adults')


@router.get('/educators')
def educators():
    return public_page('/educators')


@router.get('/robots.txt')
def robots():
    origin = site_origin()
    # Keep noindex URLs crawlable so search engines can see the noindex response header.
    return PlainTextResponse('User-agent: *\nAllow: /\n' + (f'Sitemap: {origin}/sitemap.xml\n' if origin else ''))


@router.get('/sitemap.xml')
def sitemap():
    origin = site_origin()
    if not origin:
        raise HTTPException(status_code=404, detail='Set FINNVEST_PUBLIC_URL to the public HTTPS origin before publishing a sitemap.')
    urls = ''.join(f'<url><loc>{escape(origin + path)}</loc></url>' for path in PAGES)
    return Response('<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">' + urls + '</urlset>', media_type='application/xml')
