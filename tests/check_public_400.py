"""Static public markup/asset and privacy invariant checks, not visual rendering."""
from html.parser import HTMLParser
import importlib.util
import pathlib
from urllib.parse import urlsplit

root=pathlib.Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location("policy",root/"app/privacy_policy.py")
policy=importlib.util.module_from_spec(spec);spec.loader.exec_module(policy)
pages={"/":"home","/learn/kids":"kids","/learn/adults":"adults","/educators":"educators"}
class Page(HTMLParser):
    def __init__(self):
        super().__init__();self.counts={};self.links=[];self.assets=[];self.ids=set();self.imgs=[]
    def handle_starttag(self,tag,attrs):
        attrs=dict(attrs);self.counts[tag]=self.counts.get(tag,0)+1
        if "id" in attrs:
            assert attrs["id"] not in self.ids
            self.ids.add(attrs["id"])
        if tag=="a" and "href" in attrs:self.links.append(attrs["href"])
        if tag=="img":self.imgs.append(attrs);self.assets.append(attrs["src"])
        if tag=="link" and "href" in attrs:self.assets.append(attrs["href"])
for route,filename in pages.items():
    source=(root/"frontend/public"/(filename+".html")).read_text(encoding="utf-8")
    parsed=Page();parsed.feed(source)
    assert parsed.counts.get("h1")==1 and parsed.counts.get("main")==1
    assert parsed.counts.get("script",0)==0 and parsed.counts.get("form",0)==0
    assert "content" in parsed.ids and "#content" in parsed.links
    assert all("alt" in attrs for attrs in parsed.imgs)
    assert "/educators" in parsed.links
    for asset in parsed.assets:
        uri=urlsplit(asset)
        assert not uri.scheme and not uri.netloc and uri.path.startswith("/app-ui/")
        assert (root/"frontend"/uri.path.removeprefix("/app-ui/")).is_file(),asset
        assert uri.query=="v="+policy.VERSION,asset
    for href in parsed.links:
        uri=urlsplit(href)
        if href.startswith("#"):assert href[1:] in parsed.ids
        else:assert uri.scheme=="mailto" or (not uri.scheme and not uri.netloc and uri.path in (*pages,"/play")),href
    headers=policy.response_policy(route,False,None,"GET",200)
    assert headers["cache-control" if "cache-control" in headers else "Cache-Control"]=="no-store"
    assert headers["Content-Security-Policy"]==policy.PUBLIC_CSP
    assert "X-Robots-Tag" not in headers
assert policy.VERSION=="4.1.0"
print("3.9: all 4 public pages: headings, landmarks, local versioned assets, valid internal links, no tracking scripts/forms, strict public CSP.")
