import xml.etree.ElementTree as ET
from html.parser import HTMLParser

class Headings(HTMLParser):
    def __init__(self):
        super().__init__(); self.h1=0
    def handle_starttag(self, tag, attrs):
        if tag=='h1': self.h1+=1

def test_public_pages(client, monkeypatch):
    monkeypatch.setenv('FINNVEST_PUBLIC_URL','https://example.org')
    for path, text in [('/', 'Learn about <em>personal finance.</em>'),('/learn/kids','What Is Money?'),('/learn/adults','Your financial balance sheet')]:
        r=client.get(path); assert r.status_code==200 and text in r.text
        assert 'noindex' not in r.headers.get('X-Robots-Tag','')
        assert f'href="https://example.org{path}"' in r.text
        assert 'og:image' in r.text and 'name="description"' in r.text
        parser=Headings();parser.feed(r.text);assert parser.h1==1
    assert 'Sitemap: https://example.org/sitemap.xml' in client.get('/robots.txt').text
    root=ET.fromstring(client.get('/sitemap.xml').text)
    assert [x.text for x in root.findall('.//{*}loc')]==['https://example.org/','https://example.org/learn/kids','https://example.org/learn/adults','https://example.org/educators']

def test_private_noindex(client, monkeypatch):
    monkeypatch.delenv('FINNVEST_PUBLIC_URL',raising=False)
    for path in ['/play','/app-ui/index.html','/auth/status','/docs','/api']:
        assert 'noindex' in client.get(path).headers['X-Robots-Tag']
    assert 'name="robots" content="noindex,nofollow"' in client.get('/play').text
    assert client.get('/api').json()['app']=='Finnvest'
    assert client.get('/sitemap.xml').status_code==404
    assert 'rel="canonical"' not in client.get('/').text
    assert client.get('/app-ui/assets/social-preview.jpg').status_code==200

def test_untrusted_origin(client, monkeypatch):
    monkeypatch.setenv('FINNVEST_PUBLIC_URL','https://bad.example/path')
    assert client.get('/sitemap.xml').status_code==404
    assert 'bad.example' not in client.get('/',headers={'host':'bad.example'}).text
