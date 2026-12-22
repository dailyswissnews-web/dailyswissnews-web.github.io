"""Ratgeber pages (content/ratgeber): complete, sourced, always with a licensed photo."""
import json
import re

import build
import guides
import pytest
from test_build import ROOT, make

FILES = sorted((ROOT / "content" / "ratgeber").glob("*.json"))


@pytest.mark.parametrize("f", FILES, ids=lambda f: f.stem)
def test_guide_is_complete(f):
    g = json.loads(f.read_text(encoding="utf-8"))
    img = g["image"]
    assert img["url"].startswith("https://") and img["alt"] and img["credit"].startswith("Foto: ") and img["page"]
    assert g["sources"] and all(s["url"].startswith("https://") and s["name"] for s in g["sources"])
    assert len(g["key_points"]) >= 3 and len(g["sections"]) >= 3 and g["faq"]
    assert len(g["title"]) <= 80 and len(g["summary"]) <= 200
    assert "ß" not in f.read_text(encoding="utf-8")
    words = len(re.sub(r'[{}\[\]":,]', " ", json.dumps(g["sections"], ensure_ascii=False)).split())
    assert words >= 200, f"{f.stem} is too thin ({words} words)"


def test_guide_photos_differ():
    urls = [json.loads(f.read_text(encoding="utf-8"))["image"]["url"] for f in FILES]
    assert len(set(urls)) == len(urls)


def test_pages_nav_and_sitemap(tmp_path, monkeypatch):
    out = make(tmp_path, monkeypatch)
    home, sitemap = (out / "index.html").read_text(), (out / "sitemap.xml").read_text()
    assert 'href="/ratgeber/"' in home and "/ratgeber/</loc>" in sitemap
    listing = (out / "ratgeber" / "index.html").read_text()
    for f in FILES:
        html = (out / "ratgeber" / f.stem / "index.html").read_text()
        assert f"/ratgeber/{f.stem}/</loc>" in sitemap and f'href="/ratgeber/{f.stem}/"' in listing
        assert "<h1>" in html and "Quellen" in html and "Stand: " in html and "Foto: " in html
        assert "noindex" not in html
        for ld in re.findall(r'<script type="application/ld\+json">(.*?)</script>', html, re.S):
            json.loads(ld)


def test_no_page_without_photo(tmp_path):
    g = json.loads(FILES[0].read_text(encoding="utf-8"))
    (tmp_path / "ok.json").write_text(json.dumps(g))
    for name, img in (("none", None), ("nocredit", {"url": "https://x/y.jpg"})):
        (tmp_path / f"{name}.json").write_text(json.dumps({**g, "image": img}))
    assert [x["slug"] for x in guides.load(tmp_path)] == ["ok"]


def test_no_guides_no_links(tmp_path, monkeypatch):
    monkeypatch.setattr(build.guides, "load", lambda folder: [])
    out = make(tmp_path, monkeypatch)
    assert "/ratgeber/" not in (out / "index.html").read_text() and not (out / "ratgeber").exists()
