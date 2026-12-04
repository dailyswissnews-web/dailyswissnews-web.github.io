"""Mobile app layer (PWA + JSON API): site/app.py."""
import json
import re

from test_build import ROOT, make


def test_manifest_and_icons(tmp_path, monkeypatch):
    out = make(tmp_path, monkeypatch)
    m = json.loads((out / "manifest.webmanifest").read_text())
    assert m["display"] == "standalone" and m["start_url"].startswith("/") and m["scope"] == "/"
    sizes = {i["sizes"] for i in m["icons"]}
    assert {"192x192", "512x512"} <= sizes
    assert any(i.get("purpose") == "maskable" for i in m["icons"])
    for i in m["icons"]:
        assert (out / i["src"].lstrip("/")).is_file(), i["src"]
    for s in m["shortcuts"]:
        assert (out / s["url"].split("?")[0].lstrip("/") / "index.html").is_file()
    assert (out / "static/app/apple-touch-icon.png").is_file()


def test_every_page_links_manifest(tmp_path, monkeypatch):
    out = make(tmp_path, monkeypatch)
    pages = list(out.rglob("*.html"))
    assert len(pages) > 10
    for p in pages:
        html = p.read_text()
        assert '<link rel="manifest" href="/manifest.webmanifest">' in html, p
        assert 'href="/app/"' in html, p


def test_service_worker_safe(tmp_path, monkeypatch):
    out = make(tmp_path, monkeypatch)
    sw = (out / "sw.js").read_text()
    assert "__VERSION__" not in sw and "__PRECACHE__" not in sw
    # third-party requests (AdSense, consent) are never intercepted
    assert "url.origin !== self.location.origin) return;" in sw
    assert "googlesyndication" not in sw
    # HTML is network first
    nav = sw.split('req.mode === "navigate"')[1]
    assert nav.index("await fetch(req)") < nav.index("cache.match")
    for path in json.loads(re.search(r"const PRECACHE = (\[.*?\]);", sw).group(1)):
        target = out / path.lstrip("/")
        assert target.is_file() or (target / "index.html").is_file(), path


def test_api(tmp_path, monkeypatch):
    out = make(tmp_path, monkeypatch)
    latest = json.loads((out / "api/v1/latest.json").read_text())
    assert latest["items"]
    first = latest["items"][0]
    for k in ("id", "title", "summary", "category", "published", "url", "path", "image", "api"):
        assert first.get(k) not in (None, ""), k
    assert first["image"]["url"]          # never an item without a picture
    full = json.loads((out / first["api"].lstrip("/")).read_text())
    assert full["body"] and full["sources"] and full["title"] == first["title"]
    cats = json.loads((out / "api/v1/categories.json").read_text())["categories"]
    assert cats and all((out / c["api"].lstrip("/")).is_file() for c in cats)
    assert sum(c["count"] for c in cats) == len(list((ROOT / "tests" / "fixtures").rglob("*.json")))


def test_app_pages_not_in_sitemaps(tmp_path, monkeypatch):
    out = make(tmp_path, monkeypatch)
    for f in ("sitemap.xml", "news-sitemap.xml"):
        xml = (out / f).read_text()
        assert "/api/" not in xml and "/offline/" not in xml and "/app/" not in xml
    for p in ("offline/index.html", "app/index.html"):
        assert '<meta name="robots" content="noindex">' in (out / p).read_text()


def test_legacy_pages_unchanged_urls(tmp_path, monkeypatch):
    out = make(tmp_path, monkeypatch)
    assert (out / "datenschutz.html").is_file() and (out / "datenloeschung.html").is_file()
