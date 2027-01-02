import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "site"))
import build  # noqa: E402


def make(tmp_path, monkeypatch, ads_on=False):
    monkeypatch.setattr(build, "OUT_DIR", tmp_path / "_site")
    cfg = json.loads((ROOT / "site" / "config.json").read_text())
    cfg["ads"]["adsense_client"] = ""
    cfg["ads"]["enabled"] = False
    if ads_on:
        cfg["ads"].update(adsense_client="ca-pub-123", enabled=True,
                          slots={k: "999" for k in cfg["ads"]["slots"]})
    arts = build.load_articles(ROOT / "tests" / "fixtures")
    build.build(cfg, arts)
    return tmp_path / "_site"


def test_pages_exist(tmp_path, monkeypatch):
    out = make(tmp_path, monkeypatch)
    for p in ["index.html", "impressum/index.html", "datenschutz.html", "datenloeschung.html",
              "kategorie/verkehr/index.html", "sitemap.xml", "feed.xml", "robots.txt", "404.html",
              "news/2026/12/01/testmeldung-neue-fahrplanregel-ab-dezember/index.html", "CNAME"]:
        assert (out / p).exists(), p
    assert not (out / "ads.txt").exists()


def test_no_ads_before_enabled(tmp_path, monkeypatch):
    out = make(tmp_path, monkeypatch)
    html = (out / "news/2026/12/01/testmeldung-neue-fahrplanregel-ab-dezember/index.html").read_text()
    assert "adsbygoogle" not in html
    assert "Symbolbild" in html and "Quellen" in html and "NewsArticle" in html
    assert "Das Wichtigste in Kürze" in html and "Punkt zwei." in html


def test_review_code_without_units(tmp_path, monkeypatch):
    """Publisher id set, ads not enabled: AdSense script + ads.txt present, no ad units."""
    monkeypatch.setattr(build, "OUT_DIR", tmp_path / "_site")
    cfg = json.loads((ROOT / "site" / "config.json").read_text())
    cfg["ads"].update(adsense_client="ca-pub-1", enabled=False)
    build.build(cfg, build.load_articles(ROOT / "tests" / "fixtures"))
    html = (tmp_path / "_site" / "index.html").read_text()
    assert "pagead2.googlesyndication.com" in html and 'class="adsbygoogle"' not in html
    assert (tmp_path / "_site" / "ads.txt").exists()


def test_ads_when_enabled(tmp_path, monkeypatch):
    out = make(tmp_path, monkeypatch, ads_on=True)
    html = (out / "news/2026/12/01/testmeldung-neue-fahrplanregel-ab-dezember/index.html").read_text()
    assert html.count('class="adsbygoogle"') >= 5  # top, 2 in-article, bottom, sidebar
    assert (out / "ads.txt").read_text().startswith("google.com, pub-123, DIRECT")


def test_slugify():
    assert build.slugify("Zürich: Grösse & Strasse") == "zuerich-groesse-strasse"


def test_short_articles_noindex(tmp_path, monkeypatch):
    out = make(tmp_path, monkeypatch)       # fixture body is ~10 words
    html = (out / "news/2026/12/01/testmeldung-neue-fahrplanregel-ab-dezember/index.html").read_text()
    assert '<meta name="robots" content="noindex">' in html
    assert "testmeldung" not in (out / "sitemap.xml").read_text()


def test_empty_category_noindex(tmp_path, monkeypatch):
    out = make(tmp_path, monkeypatch)
    sm = (out / "sitemap.xml").read_text()
    empty = [p for p in (out / "kategorie").iterdir()
             if 'class="empty"' in (p / "index.html").read_text()]
    assert empty
    for p in empty:
        assert 'content="noindex"' in (p / "index.html").read_text()
        assert f"/kategorie/{p.name}/" not in sm
    assert 'content="noindex"' not in (out / "index.html").read_text()


def test_kontakt_newsletter_and_menu(tmp_path, monkeypatch):
    out = make(tmp_path, monkeypatch)
    home = (out / "index.html").read_text()
    assert (out / "kontakt" / "index.html").exists() and 'href="/kontakt/"' in home
    assert "startet in Kürze" not in home and 'href="/newsletter/"' not in home   # no form yet
    assert "/newsletter/" not in (out / "sitemap.xml").read_text()
    assert 'href="/kategorie/verkehr/"' in home and 'href="/kategorie/wetter/"' not in home   # Sport: always_in_menu
    assert '<meta name="google-site-verification" content="lWcQakJCf1vj5NQHa_LxfgfLW2HE9uFqrdurahZiCQM">' in home


def test_follow_box_org_jsonld_and_note(tmp_path, monkeypatch):
    import re
    out = make(tmp_path, monkeypatch)
    art = (out / "news/2026/12/01/testmeldung-neue-fahrplanregel-ab-dezember/index.html").read_text()
    home = (out / "index.html").read_text()
    assert "Folge uns auf" in art and "Schreib uns" in art and 'href="https://x.com/DailySwissNews"' in art
    assert "aus mehreren Quellen" in art                                   # fixture has 2 sources
    blocks = re.findall(r'<script type="application/ld\+json">(.*?)</script>', home, re.S)
    types = {json.loads(b)["@type"] for b in blocks}
    assert {"NewsMediaOrganization", "WebSite"} <= types
    org = next(json.loads(b) for b in blocks if json.loads(b)["@type"] == "NewsMediaOrganization")
    assert org["sameAs"] and all(u.startswith("https://") for u in org["sameAs"])
    for b in re.findall(r'<script type="application/ld\+json">(.*?)</script>', art, re.S):
        json.loads(b)                                                      # every block is valid JSON
    assert 'href="https://t.me/dailyswissnews"' in art and ">Instagram</a>, <a href=\"https://t.me/dailyswissnews\"" in art
    assert 'href="https://www.youtube.com/@DailySwissNewsCH"' in art   # YouTube channel linked (audit 3.12.2026)


def test_every_card_has_a_picture_and_art_is_valid_svg(tmp_path, monkeypatch):
    import re
    import xml.dom.minidom
    out = make(tmp_path, monkeypatch)
    for svg in (out / "static" / "cat").glob("*.svg"):
        xml.dom.minidom.parseString(svg.read_text())                     # well-formed
    home = (out / "index.html").read_text()
    cards = re.findall(r'<article class="card[^"]*">(.*?)</article>', home, re.S)
    assert cards and all("<img " in c for c in cards)
    for src in re.findall(r'<img src="(/static/cat/[^"]+)"', home):
        assert (out / src.lstrip("/")).exists(), src


def test_social_card_from_the_bot_is_used_for_link_previews(tmp_path, monkeypatch):
    """X/Facebook link previews show the bot's card (cards/<id>.jpg next to the article JSON)."""
    content = tmp_path / "content"
    (content / "cards").mkdir(parents=True)
    (content / "cards" / "20261203-1355-w7.jpg").write_bytes(b"\xff\xd8jpg")
    (content / "photos").mkdir()
    (content / "photos" / "pixabay-123.jpg").write_bytes(b"\xff\xd8pix")
    raw = {"id": "20261203-1355-w7", "title": "Nationalrat lehnt Bundesbudget ab", "summary": "Kurz.",
           "body": ["Absatz eins.", "Absatz zwei."], "category": "Politik", "published": "2026-12-03T13:55:00+01:00",
           "sources": [{"name": "SRF", "url": "https://www.srf.ch/a"}], "og_image": "cards/20261203-1355-w7.jpg"}
    (content / "a.json").write_text(json.dumps(raw))
    bad = dict(raw, id="x2", title="Zweite Meldung", og_image="https://evil.example/x.jpg")
    (content / "b.json").write_text(json.dumps(bad))
    monkeypatch.setattr(build, "CONTENT_DIR", content)
    monkeypatch.setattr(build, "OUT_DIR", tmp_path / "_site")
    cfg = json.loads((ROOT / "site" / "config.json").read_text())
    cfg["ads"]["enabled"] = False
    build.build(cfg, build.load_articles(content))
    out = tmp_path / "_site"
    assert (out / "cards" / "20261203-1355-w7.jpg").read_bytes() == b"\xff\xd8jpg"
    assert (out / "photos" / "pixabay-123.jpg").read_bytes() == b"\xff\xd8pix"   # self-hosted free photo
    html = (out / "news/2026/12/03/nationalrat-lehnt-bundesbudget-ab/index.html").read_text()
    card = "https://dailyswissnews.ch/cards/20261203-1355-w7.jpg"
    assert f'<meta property="og:image" content="{card}">' in html
    assert f'<meta name="twitter:image" content="{card}">' in html
    assert 'name="twitter:card" content="summary_large_image"' in html
    other = (out / "news/2026/12/03/zweite-meldung/index.html").read_text()
    assert "evil.example" not in other and "og-default.png" in other   # only our own card files


def test_follow_box_readable_in_dark_mode():
    """Audit 3.12.2026: the follow box had a fixed light background, so in dark mode its light text was unreadable."""
    import re
    from pathlib import Path
    css = (Path(__file__).resolve().parents[1] / "site" / "static" / "style.css").read_text()
    rule = re.search(r"\.follow\{[^}]*\}", css).group(0)
    assert "background:var(--soft)" in rule


def test_static_texts_have_no_spelling_slips():
    """Swiss German: no 'ß', no written-out umlauts ('fuer', 'ueber') in our own page texts."""
    import re
    cfg = json.loads((ROOT / "site" / "config.json").read_text(encoding="utf-8"))
    texts = [build.about_html(cfg), build.kontakt_html(cfg), build.impressum_html(cfg), build.REDAKTION_HTML,
             *(p.read_text(encoding="utf-8") for p in (ROOT / "site" / "pages").glob("*.html"))]
    bad = re.compile(r"ß|\b(?:fuer|ueber\w*|koenn\w*|moeglich\w*|waehrend|zusaetzlich\w*|naechst\w*|"
                     r"aender\w*|oeffentlich\w*|veroeffentlich\w*|pruef\w*|gepruef\w*|erklaer\w*|"
                     r"zurueck\w*|hoeher\w*|spaeter|frueher|taeglich|jaehrlich|Zuerich|Loesung\w*|Behoerde\w*)\b")
    for t in texts:
        plain = re.sub(r"<[^>]+>", " ", t)
        assert not bad.search(plain), bad.search(plain).group(0)
        assert "  ," not in plain and " ." not in plain.replace(" . ", "")


def test_news_sitemap_is_never_empty_when_an_indexable_article_exists():
    from datetime import timedelta
    cfg = json.loads((ROOT / "site" / "config.json").read_text(encoding="utf-8"))
    arts = build.load_articles(ROOT / "content" / "articles")
    site = build.Site(cfg, arts)
    site.now = max(a.published for a in arts) + timedelta(days=30)     # nothing from the last 48 hours
    assert any(a.indexable for a in arts)
    assert build.news_sitemap(site).count("<url>") == 1


def test_article_tags_become_keywords(tmp_path, monkeypatch):
    cfg = json.loads((ROOT / "site" / "config.json").read_text(encoding="utf-8"))
    arts = build.load_articles(ROOT / "content" / "articles")
    a = next(x for x in arts if x.indexable)
    a.tags = ["Bundesrat Visa Russland", "Schengen <b>"]
    html = build.Site(cfg, arts).article_page(a, [])
    assert '"keywords": "Bundesrat Visa Russland, Schengen <b>"' in html.replace("<\\/", "</") or "Bundesrat Visa Russland, Schengen" in html
    assert 'name="news_keywords" content="Bundesrat Visa Russland, Schengen &lt;b&gt;, ' + a.category in html
    assert f"{a.category} Schweiz" in html
    assert "Themen:" in html and "<span class='tag'>Schengen &lt;b&gt;</span>" in html
    a.tags = []
    assert "Themen:" not in build.Site(cfg, arts).article_page(a, [])


def test_app_ads_txt_for_the_app_account(tmp_path, monkeypatch):
    """app-ads.txt and ads.txt both name the Odin Azula publisher (AdSense + AdMob, one account per person; Lana 12.12.2026)."""
    monkeypatch.setattr(build, "OUT_DIR", tmp_path / "_site")
    cfg = json.loads((ROOT / "site" / "config.json").read_text())
    build.build(cfg, build.load_articles(ROOT / "tests" / "fixtures"))
    out = tmp_path / "_site"
    assert (out / "app-ads.txt").read_text() == "google.com, pub-1187254754388148, DIRECT, f08c47fec0942fa0\n"
    assert (out / "ads.txt").read_text() == "google.com, pub-1187254754388148, DIRECT, f08c47fec0942fa0\n"


def test_article_video_from_side_file(tmp_path, monkeypatch):
    """The bot adds 'videos/<article id>.video.json'; the article page then offers the video below the photo.
    Nothing is loaded from YouTube before the click, and the side file is never taken for an article."""
    import shutil
    fx = tmp_path / "content"
    shutil.copytree(ROOT / "tests" / "fixtures", fx)
    aid = json.loads((fx / "sample.json").read_text())["id"]
    (fx / "videos").mkdir()
    (fx / "videos" / f"{aid}.video.json").write_text('{"youtube": "lnDJWpcMuCA"}')
    (fx / "videos" / "other.video.json").write_text('{"youtube": "x\\"><script>"}')       # invalid id: ignored
    monkeypatch.setattr(build, "OUT_DIR", tmp_path / "_site")
    cfg = json.loads((ROOT / "site" / "config.json").read_text())
    arts = build.load_articles(fx)
    assert len(arts) == len(build.load_articles(ROOT / "tests" / "fixtures"))
    assert [a.youtube for a in arts if a.id == aid] == ["lnDJWpcMuCA"]
    build.build(cfg, arts)
    page = (tmp_path / "_site" / "news/2026/12/01/testmeldung-neue-fahrplanregel-ab-dezember/index.html").read_text()
    assert 'data-yt="lnDJWpcMuCA"' in page and "Video mit Ton abspielen" in page
    assert "<iframe" not in page and "youtube-nocookie" not in page and "ytimg" not in page
    assert page.index('class="hero') < page.index('class="video"')                      # the photo stays, video below
    assert 'id="video"' in (tmp_path / "_site" / "datenschutz.html").read_text()
    assert "youtube-nocookie.com/embed/" in (tmp_path / "_site" / "static" / "site.js").read_text()


def test_article_without_video_has_no_video_block(tmp_path, monkeypatch):
    out = make(tmp_path, monkeypatch)
    page = (out / "news/2026/12/01/testmeldung-neue-fahrplanregel-ab-dezember/index.html").read_text()
    assert 'class="video"' not in page


def test_further_photos_inside_the_text(tmp_path, monkeypatch):
    """Optional 'images': up to 3 further licensed photos between the paragraphs, each with its credit;
    entries without https address or without credit are never shown. The hero photo is untouched."""
    import shutil
    fx = tmp_path / "content"
    shutil.copytree(ROOT / "tests" / "fixtures", fx)
    rec = json.loads((fx / "sample.json").read_text())
    rec["body"] = [f"Absatz {i} mit etwas Text." for i in range(1, 6)]
    rec["images"] = [{"url": "https://upload.wikimedia.org/a.jpg", "credit": "Foto: A / Wikimedia Commons, CC BY-SA 4.0"},
                     {"url": "http://insecure.example/b.jpg", "credit": "x"},
                     {"url": "https://upload.wikimedia.org/c.jpg"},
                     {"url": "https://upload.wikimedia.org/d.jpg", "credit": "Foto: D / Pexels", "symbolbild": False}]
    (fx / "sample.json").write_text(json.dumps(rec, ensure_ascii=False))
    monkeypatch.setattr(build, "OUT_DIR", tmp_path / "_site")
    cfg = json.loads((ROOT / "site" / "config.json").read_text())
    build.build(cfg, build.load_articles(fx))
    page = (tmp_path / "_site" / "news/2026/12/01/testmeldung-neue-fahrplanregel-ab-dezember/index.html").read_text()
    assert page.count('<figure class="inline">') == 2
    assert "Symbolbild · Foto: A / Wikimedia Commons, CC BY-SA 4.0" in page and ">Foto: D / Pexels<" in page
    assert "insecure.example" not in page and "c.jpg" not in page
    assert page.index("Absatz 2") < page.index("a.jpg") < page.index("Absatz 3")
    assert page.index("Absatz 4") < page.index("d.jpg") < page.index("Absatz 5")


def test_official_video_block(tmp_path, monkeypatch):
    import shutil
    fx = tmp_path / "content"
    shutil.copytree(ROOT / "tests" / "fixtures", fx)
    aid = json.loads((fx / "sample.json").read_text())["id"]
    (fx / "videos").mkdir()
    (fx / "videos" / f"{aid}.official.json").write_text(
        '{"youtube": "BBBBBBBBBBB", "channel": "ETH Zürich", "title": "Arbosat"}')
    (fx / "videos" / "x.official.json").write_text('{"youtube": "BBBBBBBBBBB"}')          # no channel: ignored
    monkeypatch.setattr(build, "OUT_DIR", tmp_path / "_site")
    cfg = json.loads((ROOT / "site" / "config.json").read_text())
    arts = build.load_articles(fx)
    assert len(arts) == 1
    build.build(cfg, arts)
    page = (tmp_path / "_site" / "news/2026/12/01/testmeldung-neue-fahrplanregel-ab-dezember/index.html").read_text()
    assert "Video: ETH Zürich" in page and 'data-yt="BBBBBBBBBBB"' in page and "<iframe" not in page


def test_no_region_pages(tmp_path, monkeypatch):
    """Lana 5.12.2026: no region pages (Zürich, Tessin …) – only the categories."""
    out = make(tmp_path, monkeypatch)
    assert not (out / "region").exists()
    assert "/region/" not in (out / "sitemap.xml").read_text() and "/region/" not in (out / "index.html").read_text()


def test_sport_always_in_menu(tmp_path, monkeypatch):
    out = make(tmp_path, monkeypatch)
    assert 'href="/kategorie/sport/"' in (out / "index.html").read_text()
    assert (out / "kategorie/sport/index.html").exists()


def test_region_category_is_shown_under_gesellschaft(tmp_path, monkeypatch):
    import shutil
    fx = tmp_path / "content"
    shutil.copytree(ROOT / "tests" / "fixtures", fx)
    rec = json.loads((fx / "sample.json").read_text())
    (fx / "sample.json").write_text(json.dumps(dict(rec, category="Region"), ensure_ascii=False))
    monkeypatch.setattr(build, "OUT_DIR", tmp_path / "_site")
    cfg = json.loads((ROOT / "site" / "config.json").read_text())
    arts = build.load_articles(fx)
    assert [a.category for a in arts] == ["Gesellschaft"]
    build.build(cfg, arts)
    assert not (tmp_path / "_site" / "kategorie" / "region").exists()
    assert ">Region<" not in (tmp_path / "_site" / "index.html").read_text()


def test_article_marked_noindex_stays_out_of_google_even_when_long(tmp_path):
    """Lana 8.12.2026: shorter articles that keep an hour from staying empty are for readers, not for Google."""
    import shutil
    src = next((ROOT / "tests" / "fixtures").rglob("*.json"))
    d = tmp_path / "c"
    d.mkdir()
    raw = json.loads(src.read_text())
    raw["body"] = [" ".join(["Wort"] * 80)] * 3          # 240 words: long enough to be indexed
    (d / "a.json").write_text(json.dumps(raw))
    assert build.load_articles(d)[0].indexable
    raw["noindex"] = True
    (d / "a.json").write_text(json.dumps(raw))
    assert not build.load_articles(d)[0].indexable
    shutil.rmtree(d)


def test_visitor_counter(tmp_path, monkeypatch):
    """Lana 15.12.2026: cookieless GoatCounter on every page once the account code is set; none without it."""
    monkeypatch.setattr(build, "OUT_DIR", tmp_path / "_site")
    cfg = json.loads((ROOT / "site" / "config.json").read_text())
    cfg["analytics"] = {"goatcounter": "dailyswissnews"}
    build.build(cfg, build.load_articles(ROOT / "tests" / "fixtures"))
    tag = ('<script data-goatcounter="https://dailyswissnews.goatcounter.com/count" '
           'async src="https://gc.zgo.at/count.js"></script>')
    for p in ["index.html", "news/2026/12/01/testmeldung-neue-fahrplanregel-ab-dezember/index.html",
              "datenschutz.html", "kategorie/verkehr/index.html"]:
        assert (tmp_path / "_site" / p).read_text().count(tag) == 1, p
    assert "GoatCounter" in (tmp_path / "_site" / "datenschutz.html").read_text()
    for bad in ("", "x\" onload=\"alert(1)", "../evil"):
        cfg["analytics"] = {"goatcounter": bad}
        assert build.counter_head(cfg) == ""
    assert build.counter_head({}) == ""


def _story(d, name, words, published, tags=(), category="Politik"):
    raw = json.loads(next((ROOT / "tests" / "fixtures").rglob("*.json")).read_text())
    raw.update(id=name, title=f"Meldung {name}", published=published, tags=list(tags), category=category,
               body=[" ".join(["Wort"] * words)])
    (d / f"{name}.json").write_text(json.dumps(raw))


def test_new_short_article_keeps_its_page_but_is_in_no_list(tmp_path, monkeypatch):
    """28.12.2026: the website lists only full articles; a short one still has its page for the social posts, the
    Shorts and the app. Articles from before the date stay in the lists, and an empty date switches the rule off."""
    d = tmp_path / "c"
    d.mkdir()
    _story(d, "lang", 210, "2026-12-29T08:30:00+01:00")
    _story(d, "kurz", 199, "2026-12-29T11:00:00+01:00")
    _story(d, "altkurz", 150, "2026-12-20T11:00:00+01:00")
    out = tmp_path / "_site"
    monkeypatch.setattr(build, "OUT_DIR", out)
    cfg = json.loads((ROOT / "site" / "config.json").read_text())
    build.build(cfg, build.load_articles(d))
    page = (out / "news/2026/12/29/meldung-kurz/index.html").read_text()
    assert "Meldung kurz" in page and '<meta name="robots" content="noindex">' in page
    assert json.loads((out / "api/v1/news/kurz.json").read_text())["title"] == "Meldung kurz"
    assert "Kurzmeldung" not in page
    raw = json.loads(next(f for f in d.rglob("*.json") if json.loads(f.read_text())["id"] == "kurz").read_text())
    (tmp_path / "f").mkdir()
    (tmp_path / "f" / "kurz.json").write_text(json.dumps({**raw, "flash": True}))
    flash = build.load_articles(tmp_path / "f")[0]       # the bot's flash news carry a label
    assert "Kurzmeldung · " in build.Site(cfg, [flash]).article_page(flash, [])
    others = [p for p in out.rglob("*") if p.suffix in (".html", ".xml", ".json") and "kurz" not in str(p.parent.name)
              and p.name != "kurz.json" and p.is_file()]
    assert len(others) > 10
    reels = out / "instagram" / "index.html"             # the one exception: the link in the Instagram profile
    assert [p for p in others if "meldung-kurz" in p.read_text()] == [reels]
    html = reels.read_text()
    assert html.index("meldung-kurz") < html.index("meldung-lang") < html.index("meldung-altkurz")
    assert '<meta name="robots" content="noindex">' in html
    assert "/instagram/" not in (out / "sitemap.xml").read_text() + (out / "index.html").read_text()
    home, sm = (out / "index.html").read_text(), (out / "sitemap.xml").read_text()
    assert "Meldung lang" in home and "Meldung altkurz" in home
    assert "meldung-lang" in sm and "meldung-altkurz" not in sm
    cfg["short_news"]["unlisted_since"] = ""
    build.build(cfg, build.load_articles(d))
    assert "Meldung kurz" in (out / "index.html").read_text()


def test_the_reels_page_shows_no_story_without_a_photo(tmp_path, monkeypatch):
    d = tmp_path / "c"
    d.mkdir()
    _story(d, "mit", 60, "2027-01-02T08:30:00+01:00")
    _story(d, "ohne", 60, "2027-01-02T09:30:00+01:00")
    f = d / "ohne.json"
    f.write_text(json.dumps({**json.loads(f.read_text()), "image": None}))
    monkeypatch.setattr(build, "OUT_DIR", tmp_path / "_site")
    build.build(json.loads((ROOT / "site" / "config.json").read_text()), build.load_articles(d))
    html = (tmp_path / "_site/instagram/index.html").read_text()
    assert "Meldung mit" in html and "Meldung ohne" not in html


def test_more_on_the_subject_comes_before_the_category(tmp_path):
    d = tmp_path / "c"
    d.mkdir()
    _story(d, "a", 210, "2026-12-29T08:30:00+01:00", ["Schweiz", "Krankenkasse"])
    _story(d, "b", 210, "2026-12-29T07:30:00+01:00", ["Schweiz"])
    _story(d, "c", 210, "2026-12-20T07:30:00+01:00", ["Krankenkasse"], category="Gesundheit")
    _story(d, "e", 210, "2026-12-29T09:30:00+01:00", ["Schweiz"], category="Sport")
    arts = build.load_articles(d)
    a = next(x for x in arts if x.id == "a")
    assert [x.id for x in build.related_articles(a, arts)] == ["c", "b"]


def test_a_dense_text_of_150_words_counts_as_full(tmp_path):
    """30.12.2026: 150 words are enough only with 9 verified facts; the bot's noindex mark still wins."""
    from dataclasses import replace
    d = tmp_path / "c"
    d.mkdir()
    _story(d, "a", 150, "2026-12-30T21:00:00+01:00")
    a = build.load_articles(d)[0]
    assert a.facts == 0 and not a.indexable                      # no field: the old rule
    f = d / "a.json"
    f.write_text(json.dumps({**json.loads(f.read_text()), "facts": 9}))
    a = build.load_articles(d)[0]
    assert a.indexable and not a.unlisted(a.published)
    assert not replace(a, facts=8).indexable and not replace(a, noindex=True).indexable
    assert not replace(a, body=[" ".join(["Wort"] * 149)]).indexable


def test_the_daily_overview_shows_its_items_as_they_are_now(tmp_path, monkeypatch):
    """2.1.2027: short articles with their text, a full one with summary and link; a correction of an item counts."""
    d = tmp_path / "c"
    d.mkdir()
    _story(d, "kurz", 130, "2027-01-02T10:00:00+01:00")
    _story(d, "zwei", 90, "2027-01-02T12:00:00+01:00")
    _story(d, "lang", 210, "2027-01-02T11:00:00+01:00")
    _story(d, "tag", 5, "2027-01-02T19:31:00+01:00")
    f = d / "tag.json"
    f.write_text(json.dumps({**json.loads(f.read_text()), "body": ["Einleitung.", "ALTER FEHLER"],
                             "digest": ["kurz", "lang", "zwei", "fehlt"]}))
    g = d / "kurz.json"
    g.write_text(json.dumps({**json.loads(g.read_text()), "updated": "2027-01-02T13:00:00+01:00",
                             "body": ["Korrigiert <b> " + "Wort " * 130, "Korrektur vom 2. Januar 2027: X."]}))
    monkeypatch.setattr(build, "OUT_DIR", tmp_path / "_site")
    cfg = json.loads((ROOT / "site" / "config.json").read_text())
    arts = build.load_articles(d)
    build.build(cfg, arts)
    day = next(a for a in arts if a.id == "tag")
    lang = next(a for a in arts if a.id == "lang")
    page = (tmp_path / "_site" / day.path.strip("/") / "index.html").read_text()
    assert "Korrigiert &lt;b&gt;" in page and "ALTER FEHLER" not in page and "Tagesrückblick · " in page
    assert page.count('class="digest-item"') == 3 and page.count("Ganzer Artikel: ") == 1
    assert build.e(lang.summary) in page and "Wort " * 140 not in page       # never the text of a listed article
    assert day.indexable and "index,follow" in page and day.path in (tmp_path / "_site" / "sitemap.xml").read_text()
    assert "Korrektur vom" not in page
    g.write_text(g.read_text().replace("T13:00:00", "T21:00:00"))             # corrected later: readers must see it
    day = next(a for a in build.load_articles(d) if a.id == "tag")
    assert "Korrektur vom 2. Januar 2027: X." in day.body
    assert "ALTER FEHLER" not in (tmp_path / "_site/api/v1/news/tag.json").read_text()
