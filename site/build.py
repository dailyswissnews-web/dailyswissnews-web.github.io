#!/usr/bin/env python3
"""Static site generator for Daily Swiss News.

Reads news records from content/articles/**/*.json (written by the news bot)
and writes a complete static website to _site/:

  /                              latest news
  /seite/N/                      older news (pagination)
  /kategorie/<slug>/             category pages (+ /seite/N/)
  /news/YYYY/MM/DD/<slug>/       one SEO page per news item
  /impressum/ /ueber-uns/ /redaktion/ /newsletter/
  /datenschutz.html /datenloeschung.html   (old URLs kept, used by the Meta app)
  sitemap.xml, news-sitemap.xml, feed.xml, robots.txt, ads.txt, 404.html

Standard library only, so it runs in seconds on GitHub Actions.
"""
from __future__ import annotations

import json
import re
import shutil
import sys
import unicodedata
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from html import escape
from pathlib import Path
from zoneinfo import ZoneInfo

sys.path.insert(0, str(Path(__file__).resolve().parent))
import app  # noqa: E402  (site/app.py)
import guides  # noqa: E402  (site/guides.py)

ROOT = Path(__file__).resolve().parent.parent
SITE_DIR = ROOT / "site"
CONTENT_DIR = ROOT / "content" / "articles"
STATIC_DIR = SITE_DIR / "static"
OUT_DIR = ROOT / "_site"
ZURICH = ZoneInfo("Europe/Zurich")

# Body words below this: noindex + not in sitemaps. 28.12.2026: 200 (was 120). Google has shown the site less every
# day since its spam update of 8./9.12. and not at all since 17.12.; half of the pages open to Google were short.
MIN_INDEX_WORDS = 200
# 30.12.2026: a text of 150 to 199 words counts as full too when it holds at least 9 verified facts (field "facts",
# written by the bot). Without the field the 200 words apply, so no older article changes.
DENSE_WORDS, DENSE_FACTS = 150, 9

MONTHS_DE = ["Januar", "Februar", "März", "April", "Mai", "Juni", "Juli",
             "August", "September", "Oktober", "November", "Dezember"]


# ---------------------------------------------------------------- helpers

def slugify(text: str, max_len: int = 80) -> str:
    text = (text.replace("ä", "ae").replace("ö", "oe").replace("ü", "ue")
                .replace("Ä", "Ae").replace("Ö", "Oe").replace("Ü", "Ue")
                .replace("ß", "ss"))
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    text = re.sub(r"[^a-zA-Z0-9]+", "-", text).strip("-").lower()
    return text[:max_len].rstrip("-") or "news"


def _card_path(value) -> str:
    """Only our own card files: 'cards/<name>.jpg' (no folders, no other sites)."""
    v = str(value or "").strip()
    return v if re.fullmatch(r"cards/[A-Za-z0-9_-]+\.(jpg|png)", v) else ""


def e(value) -> str:
    return escape(str(value or ""), quote=True)


def fmt_date(dt: datetime) -> str:
    local = dt.astimezone(ZURICH)
    return f"{local.day}. {MONTHS_DE[local.month - 1]} {local.year}, {local:%H:%M}"


def parse_dt(value: str) -> datetime:
    dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=ZURICH)
    return dt


# ---------------------------------------------------------------- model

@dataclass
class Article:
    id: str
    title: str
    summary: str
    body: list[str]
    category: str
    published: datetime
    sources: list[dict]
    what_it_means: str = ""
    region: str = ""
    updated: datetime | None = None
    image: dict | None = None
    og_image: str = ""       # social card (cards/<id>.jpg under content/articles), shown by X/Facebook link previews
    sponsored: bool = False
    slug: str = ""
    key_points: list[str] = field(default_factory=list)
    tags: list[str] = field(default_factory=list)
    images: list[dict] = field(default_factory=list)   # further licensed photos, shown inside the text
    official_video: dict | None = None   # an authority's own video from the official release (YouTube player)
    youtube: str = ""        # YouTube id of the article's own short video (spoken), shown below the photo
    flash: bool = False      # growth plan 28.12.2026: big fresh news as a short text, shown as «Kurzmeldung»
    digest: list[str] = field(default_factory=list)      # 2.1.2027: ids of the articles this daily overview gathers
    items: list["Article"] = field(default_factory=list)  # the same as articles (load_articles)
    facts: int = 0           # number of verified facts behind the text (bot, since 30.12.2026)
    noindex: bool = False    # Lana 8.12.2026: a shorter article that keeps an hour from staying empty: readers yes, Google no

    @property
    def path(self) -> str:
        d = self.published.astimezone(ZURICH)
        return f"/news/{d:%Y/%m/%d}/{self.slug}/"

    @property
    def words(self) -> int:
        return sum(len(p.split()) for p in self.body)

    @property
    def indexable(self) -> bool:
        """Short articles are shown to readers but kept out of Google's index (thin content)."""
        full = self.words >= MIN_INDEX_WORDS or (self.words >= DENSE_WORDS and self.facts >= DENSE_FACTS)
        return full and not self.noindex

    def unlisted(self, since: datetime | None) -> bool:
        """28.12.2026: a new short article keeps its own page (social posts, Shorts and the app link to it) but is
        not shown in any list of the website. Older articles stay where they are; nothing is ever deleted."""
        return since is not None and self.published >= since and not self.indexable

    @property
    def cat_slug(self) -> str:
        return slugify(self.category)


def related_articles(a: Article, articles: list[Article], n: int = 5) -> list[Article]:
    """Articles on the same subject first (shared topic words, the rarer the better), then the newest of the
    category. Full articles come before short ones."""
    count: dict[str, int] = {}
    for x in articles:
        for t in {str(t).strip().lower() for t in x.tags}:
            count[t] = count.get(t, 0) + 1
    mine = {str(t).strip().lower() for t in a.tags} - {"schweiz", a.category.lower()}

    def same_subject(x: Article) -> float:
        return sum(1 / count[t] for t in mine & {str(t).strip().lower() for t in x.tags})
    others = [(same_subject(x), x) for x in articles if x is not a and x.id != a.id]
    subject = sorted((p for p in others if p[0] >= 0.1), key=lambda p: (p[1].indexable, p[0]), reverse=True)
    rest = sorted((p for p in others if p[0] < 0.1 and p[1].category == a.category),
                  key=lambda p: p[1].indexable, reverse=True)     # stable: the newest first
    return [x for _, x in subject + rest][:n]


def asset_version(name: str) -> str:
    """Short content hash for /static/<name>?v=…: a changed stylesheet or script reaches readers at once instead
    of after the 10-minute browser cache (4.12.2026: new HTML was shown with the old CSS/JS)."""
    import hashlib
    try:
        return hashlib.sha1((STATIC_DIR / name).read_bytes()).hexdigest()[:8]
    except OSError:
        return "0"


# Lana 5.12.2026: no region split – an article filed under "Region" is shown under Gesellschaft
CATEGORY_ALIAS = {"Region": "Gesellschaft"}


REQUIRED = ("id", "title", "summary", "body", "category", "published", "sources")


YOUTUBE_ID = re.compile(r"[A-Za-z0-9_-]{11}")


def load_official_videos(content_dir: Path = CONTENT_DIR) -> dict[str, dict]:
    """Article id -> {"youtube", "channel", "title"}: an official institution's own video, linked from the
    story's official release (the bot checked the channel against an approved list). Side file
    'videos/<article id>.official.json'."""
    out: dict[str, dict] = {}
    for f in sorted(content_dir.rglob("*.official.json")):
        try:
            d = json.loads(f.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            continue
        if isinstance(d, dict) and YOUTUBE_ID.fullmatch(str(d.get("youtube") or "")) and d.get("channel"):
            out[f.name[:-len(".official.json")]] = {"youtube": d["youtube"], "channel": str(d["channel"])[:80],
                                                    "title": str(d.get("title") or "")[:150]}
    return out


def load_videos(content_dir: Path = CONTENT_DIR) -> dict[str, str]:
    """Article id -> YouTube video id. The bot writes 'videos/<article id>.video.json' ({"youtube": "<id>"}) after
    the video of an article is online. A side file, so the article JSON (and its photo) is never rewritten."""
    out: dict[str, str] = {}
    for f in sorted(content_dir.rglob("*.video.json")):
        try:
            vid = str(json.loads(f.read_text(encoding="utf-8")).get("youtube") or "")
        except (json.JSONDecodeError, AttributeError):
            continue
        if YOUTUBE_ID.fullmatch(vid):
            out[f.name[:-len(".video.json")]] = vid
    return out


def load_articles(content_dir: Path = CONTENT_DIR) -> list[Article]:
    articles: list[Article] = []
    seen_paths: set[str] = set()
    videos = load_videos(content_dir)
    official = load_official_videos(content_dir)
    for f in sorted(content_dir.rglob("*.json")):
        if f.name.endswith((".video.json", ".official.json")):
            continue        # side file of an article (see load_videos), not an article
        try:
            raw = json.loads(f.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            print(f"WARN skip {f}: invalid JSON ({exc})", file=sys.stderr)
            continue
        missing = [k for k in REQUIRED if not raw.get(k)]
        if missing:
            print(f"WARN skip {f}: missing {missing}", file=sys.stderr)
            continue
        body = raw["body"]
        if isinstance(body, str):
            body = [p.strip() for p in body.split("\n\n") if p.strip()]
        a = Article(
            id=str(raw["id"]),
            title=raw["title"].strip(),
            summary=raw["summary"].strip(),
            body=body,
            category=CATEGORY_ALIAS.get(raw["category"].strip(), raw["category"].strip()),
            published=parse_dt(raw["published"]),
            updated=parse_dt(raw["updated"]) if raw.get("updated") else None,
            sources=raw["sources"],
            what_it_means=(raw.get("what_it_means") or "").strip(),
            region=(raw.get("region") or "").strip(),
            image=raw.get("image") or None,
            og_image=_card_path(raw.get("og_image")),
            sponsored=bool(raw.get("sponsored")),
            noindex=bool(raw.get("noindex")),
            digest=[str(x) for x in raw.get("digest") or []],
            facts=raw["facts"] if isinstance(raw.get("facts"), int) else 0,
            flash=bool(raw.get("flash")),
            slug=slugify(raw.get("slug") or raw["title"]),
            tags=raw.get("tags") or [],
            key_points=[str(x).strip() for x in raw.get("key_points") or [] if str(x).strip()],
            youtube=videos.get(str(raw["id"]), ""),
            official_video=official.get(str(raw["id"])),
            images=[x for x in (raw.get("images") or []) if isinstance(x, dict)
                    and str(x.get("url") or "").startswith("https://") and x.get("credit")][:3],
        )
        if a.path in seen_paths:
            a.slug = f"{a.slug}-{slugify(a.id)[-8:]}"
        seen_paths.add(a.path)
        articles.append(a)
    articles.sort(key=lambda a: a.published, reverse=True)
    by_id = {a.id: a for a in articles}
    for a in articles:       # a daily overview always shows its items as they are now: a correction reaches it too
        a.items = [by_id[i] for i in a.digest if i in by_id and not by_id[i].digest]
        if a.items:
            a.body = a.body[:1] + [p for x in a.items for p in (x.title, *digest_text(x, a))]
    return articles


def digest_text(x: Article, day: Article) -> list[str]:
    """An article with a place of its own in the lists comes with its summary and a link, a short one with its text.
    A note about a mistake that was corrected before the overview came out is left out: it never stood here."""
    old = x.updated is not None and x.updated <= day.published
    return [x.summary] if x.indexable else [p for p in x.body if not (old and p.startswith("Korrektur vom "))]


# ---------------------------------------------------------------- ads

class Ads:
    def __init__(self, cfg: dict):
        self.cfg = cfg
        self.client = cfg.get("adsense_client", "").strip()
        self.on = bool(cfg.get("enabled")) and bool(self.client)

    def head(self) -> str:
        """Head script. Included as soon as a client id exists, because
        AdSense review needs it on the site; real units only when enabled."""
        if not self.client:
            return ""
        return (f'<script async src="https://pagead2.googlesyndication.com/pagead/js/'
                f'adsbygoogle.js?client={e(self.client)}" crossorigin="anonymous"></script>')

    def slot(self, name: str) -> str:
        """Reserved ad space. Empty placeholder until ads are switched on."""
        slot_id = self.cfg.get("slots", {}).get(name, "")
        if not self.on or not slot_id:
            return f'<div class="ad ad-{name}" data-ad-slot-name="{name}" aria-hidden="true"></div>'
        fmt = 'data-ad-format="fluid" data-ad-layout="in-article"' if name == "in_article" \
            else 'data-ad-format="auto" data-full-width-responsive="true"'
        return (f'<div class="ad ad-{name} ad-on"><span class="ad-label">Anzeige</span>'
                f'<ins class="adsbygoogle" style="display:block" data-ad-client="{e(self.client)}" '
                f'data-ad-slot="{e(slot_id)}" {fmt}></ins>'
                f'<script>(adsbygoogle=window.adsbygoogle||[]).push({{}});</script></div>')


def counter_head(cfg: dict) -> str:
    """Visitor counter (Lana 15.12.2026: real visit numbers). GoatCounter: no cookies, no IP stored,
    hosted in the EU (Hetzner, DE/FI); stays empty until config 'analytics.goatcounter' holds the
    account code."""
    code = str((cfg.get("analytics") or {}).get("goatcounter") or "").strip().lower()
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]{1,48}", code):
        return ""
    return (f'<script data-goatcounter="https://{code}.goatcounter.com/count" '
            'async src="https://gc.zgo.at/count.js"></script>')


# ---------------------------------------------------------------- layout

class Site:
    def __init__(self, cfg: dict, articles: list[Article]):
        self.cfg = cfg
        self.articles = articles          # shown in the lists, newest first
        self.unlisted: list[Article] = []  # new short articles: own page only (set by build())
        self.guides: list[dict] = []      # content/ratgeber (site/guides.py), set by build()
        self.ads = Ads(cfg.get("ads", {}))
        self.base = cfg["base_url"].rstrip("/")
        self.now = datetime.now(timezone.utc)
        cats = list(cfg.get("categories", []))
        for a in articles:
            if a.category not in cats:
                cats.append(a.category)
        self.categories = cats

    def url(self, path: str) -> str:
        return self.base + path

    # -- shared pieces
    def nav(self, active: str = "") -> str:
        links = ['<a href="/"%s>Aktuell</a>' % (' aria-current="page"' if active == "home" else "")]
        used = {a.category for a in self.articles}
        for c in self.categories:
            if c not in used and active != slugify(c) and c not in self.cfg.get("always_in_menu", []):
                continue   # empty categories are not shown in the menu
            s = slugify(c)
            cur = ' aria-current="page"' if active == s else ""
            links.append(f'<a href="/kategorie/{s}/"{cur}>{e(c)}</a>')
        if self.guides:
            links.append('<a href="/ratgeber/"%s>Ratgeber</a>' % (' aria-current="page"' if active == "ratgeber" else ""))
        return '<nav class="cats" aria-label="Kategorien">' + "".join(links) + "</nav>"

    SOCIAL_NAMES = (("x", "X"), ("facebook", "Facebook"), ("instagram", "Instagram"),
                    ("telegram", "Telegram"), ("youtube", "YouTube"))

    def socials(self) -> list[tuple[str, str]]:
        social = self.cfg.get("social", {})
        return [(name, social[k]) for k, name in self.SOCIAL_NAMES if social.get(k)]

    def follow_box(self) -> str:
        """Small, natural follow line (German) under each article: no pushy calls, no 'like and share'."""
        links = [f'<a href="{e(u)}" rel="noopener" target="_blank">{n}</a>' for n, u in self.socials()]
        if not links:
            return ""
        joined = ", ".join(links[:-1]) + " und " + links[-1] if len(links) > 1 else links[0]
        mail = e(self.cfg["contact_email"])
        return (f'<aside class="follow"><p>Keine wichtige Schweizer News mehr verpassen: Folge uns auf {joined}.</p>'
                f'<p>Hast du einen Hinweis oder eine Meinung dazu? <a href="mailto:{mail}">Schreib uns</a>.</p></aside>')

    # -- iPhone app (live in the Swiss App Store since 15.12.2026)
    @property
    def ios_url(self) -> str:
        return str(self.cfg.get("app", {}).get("ios_url") or "").strip()

    @property
    def ios_app_id(self) -> str:
        return re.sub(r"\D", "", str(self.cfg.get("app", {}).get("ios_app_id") or ""))

    def app_meta(self) -> str:
        """Safari's official Smart App Banner: iPhone readers see 'Öffnen/Laden' for the App Store app."""
        if not self.ios_app_id:
            return ""
        return f'\n<meta name="apple-itunes-app" content="app-id={self.ios_app_id}">'

    def app_box(self) -> str:
        """Small promo for the free iPhone app (sidebar and under each article)."""
        if not self.ios_url:
            return ""
        return ('<aside class="app-promo"><p><strong>Die Daily Swiss News App für iPhone</strong><br>'
                'Kostenlos: Push-Nachrichten, «Für dich» nach Thema und Kanton, Merkliste und Offline-Lesen.</p>'
                f'<p><a class="app-btn" href="{e(self.ios_url)}" rel="noopener" target="_blank">'
                'Gratis im App Store laden</a></p></aside>')

    def short_time(self, dt: datetime) -> str:
        """'10:25' for today's articles, '2.12.' for older ones (pages are rebuilt with every new article)."""
        local, today = dt.astimezone(ZURICH), self.now.astimezone(ZURICH)
        return f"{local:%H:%M}" if local.date() == today.date() else f"{local.day}.{local.month}."

    def rubriken(self) -> str:
        used = [c for c in self.categories if any(a.category == c for a in self.articles)]
        if not used:
            return ""
        lis = "".join(f'<li><a class="cat-{slugify(c)}" href="/kategorie/{slugify(c)}/">{e(c)}</a></li>' for c in used)
        return f'<section class="rubriken"><h2>Rubriken</h2><ul>{lis}</ul></section>'

    def org_ld(self) -> str:
        org = {"@context": "https://schema.org", "@type": "NewsMediaOrganization", "name": self.cfg["site_name"],
               "url": self.url("/"), "logo": self.url("/static/dsn-logo.png"), "email": self.cfg["contact_email"],
               "sameAs": [u for _, u in self.socials()],
               "publishingPrinciples": self.url("/redaktion/"), "correctionsPolicy": self.url("/redaktion/"),
               "ethicsPolicy": self.url("/redaktion/")}
        site = {"@context": "https://schema.org", "@type": "WebSite", "name": self.cfg["site_name"],
                "url": self.url("/"), "inLanguage": "de-CH"}
        return "".join('<script type="application/ld+json">' + json.dumps(x, ensure_ascii=False).replace("</", "<\\/")
                       + "</script>\n" for x in (org, site))

    @property
    def newsletter_on(self) -> bool:
        return bool(self.cfg.get("newsletter", {}).get("form_action", "").strip())

    def newsletter_box(self) -> str:
        nl = self.cfg.get("newsletter", {})
        action = nl.get("form_action", "").strip()
        field_name = nl.get("email_field") or "email"
        if action:
            form = (f'<form class="nl-form" action="{e(action)}" method="post" target="_blank">'
                    f'<label for="nl-email" class="sr">E-Mail-Adresse</label>'
                    f'<input id="nl-email" type="email" name="{e(field_name)}" required '
                    f'placeholder="deine@email.ch" autocomplete="email">'
                    f'<button type="submit">Abonnieren</button></form>'
                    f'<p class="nl-small">Kostenlos, jederzeit abbestellbar. '
                    f'<a href="/datenschutz.html#newsletter">Datenschutz</a></p>')
        else:
            return ""   # no "coming soon" boxes: they look unfinished to readers and to AdSense reviewers
        return ('<aside class="newsletter"><h2>Der Tag in 5 Punkten</h2>'
                '<p>Jeden Abend die wichtigsten Schweizer News per E-Mail.</p>'
                f'{form}</aside>')

    def page(self, *, title: str, description: str, path: str, body: str,
             active: str = "", og_type: str = "website", image: str = "",
             extra_head: str = "", noindex: bool = False) -> str:
        site = self.cfg["site_name"]
        full_title = title if title == site else f"{title} – {site}"
        canonical = self.url(path)
        img = image or self.url("/static/og-default.png?v=3")
        card = img.startswith(self.url("/cards/"))
        robots = '<meta name="robots" content="noindex">' if noindex else \
            '<meta name="robots" content="index,follow,max-image-preview:large">'
        social = self.cfg.get("social", {})
        social_links = " · ".join(f'<a href="{e(u)}" rel="noopener">{n}</a>' for n, u in self.socials())
        social_links = f"Folge uns: {social_links}" if social_links else ""
        year = self.now.astimezone(ZURICH).year
        gsv = str(self.cfg.get("google_site_verification") or "").strip()
        verify = f'\n<meta name="google-site-verification" content="{e(gsv)}">' if gsv else ""
        return f"""<!doctype html>
<html lang="{e(self.cfg.get('language', 'de-CH'))}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(full_title)}</title>
<meta name="description" content="{e(description)}">
{robots}
<link rel="canonical" href="{e(canonical)}">{verify}{self.app_meta()}
<link rel="alternate" type="application/rss+xml" title="{e(site)}" href="/feed.xml">
<link rel="stylesheet" href="/static/style.css?v={asset_version("style.css")}">
<link rel="icon" href="/static/dsn-icon-48.png" type="image/png" sizes="48x48">
<link rel="icon" href="/static/dsn-icon-32.png" type="image/png" sizes="32x32">
{app.head_tags()}
<meta property="og:site_name" content="{e(site)}">
<meta property="og:locale" content="de_CH">
<meta property="og:type" content="{og_type}">
<meta property="og:title" content="{e(title)}">
<meta property="og:description" content="{e(description)}">
<meta property="og:url" content="{e(canonical)}">
<meta property="og:image" content="{e(img)}">{'<meta property="og:image:width" content="1600"><meta property="og:image:height" content="900">' if card else ''}
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{e(title)}">
<meta name="twitter:image" content="{e(img)}">
{extra_head}
{self.ads.head()}
{counter_head(self.cfg)}
<script src="/static/site.js?v={asset_version("site.js")}" defer></script>
</head>
<body>
<a class="skip" href="#main">Zum Inhalt</a>
<header class="top">
  <div class="wrap">
    <a class="brand" href="/"><img class="brand-logo" src="/static/dsn-logo.png" width="32" height="32" alt="" style="margin-right:.4em;border-radius:5px;vertical-align:middle">{e(site)}</a>
    <p class="tagline">{e(self.cfg.get('tagline', ''))}</p>
    <p class="today" data-today></p>
  </div>
  <div class="wrap">{self.nav(active)}</div>
</header>
<div class="wrap">{self.ads.slot("top")}</div>
<main id="main" class="wrap">
{body}
</main>
<footer class="foot">
  <div class="wrap">
    <p><a href="/ueber-uns/">Über uns</a> · <a href="/redaktion/">Redaktionelle Grundsätze</a> ·{' <a href="/ratgeber/">Ratgeber</a> ·' if self.guides else ''}
    {'<a href="/newsletter/">Newsletter</a> · ' if self.newsletter_on else ''}<a href="/kontakt/">Kontakt</a> · <a href="/impressum/">Impressum</a> ·
    <a href="/datenschutz.html">Datenschutz</a> · <a href="#" class="cmp-open">Cookie-Einstellungen</a> ·
    <a href="/feed.xml">RSS</a> · <a href="/app/">App</a>{(' · <a href="' + e(self.ios_url) + '" rel="noopener">iPhone-App im App Store</a>') if self.ios_url else ''}</p>
    <p>{social_links}</p>
    <p class="small">© {year} {e(site)}</p>
  </div>
</footer>
</body>
</html>
"""

    # -- article teaser
    @staticmethod
    def sized(url: str, px: int) -> str:
        """Smaller Wikimedia rendition for teasers (standard sizes only: 330, 500, 960, 1280, 1920)."""
        if "wikimedia.org/" in url and "/1920px-" in url:
            return url.replace("/1920px-", f"/{px}px-")
        return url

    def thumb_src(self, a: Article) -> tuple[str, str, bool]:
        """(url, alt, is_photo): the licensed photo, else the category artwork."""
        if a.image and a.image.get("url"):
            return a.image["url"], a.image.get("alt") or a.title, True
        return f"/static/cat/{a.cat_slug}.svg", a.category, False

    def card(self, a: Article, lead: bool = False, compact: bool = False) -> str:
        src, alt, _ = self.thumb_src(a)
        src = self.sized(src, 1280 if lead else 500)
        img = (f'<a href="{a.path}" class="thumb" tabindex="-1" aria-hidden="true">'
               f'<img src="{e(src)}" alt="{e(alt)}" loading="{"eager" if lead else "lazy"}" '
               f'width="800" height="450"></a>')
        sponsored = '<span class="badge-ad">Werbung</span> ' if a.sponsored else ""
        cls = "card lead" if lead else ("card compact" if compact else "card")
        summary = "" if compact else f'<p>{e(a.summary)}</p>'
        return (f'<article class="{cls}">{img}<div class="card-body">'
                f'<p class="meta"><a class="cat cat-{a.cat_slug}" href="/kategorie/{a.cat_slug}/">{e(a.category)}</a>'
                f'{" · " + e(a.region) if a.region else ""} · '
                f'<time datetime="{a.published.isoformat()}">{fmt_date(a.published)}</time></p>'
                f'<h2>{sponsored}<a href="{a.path}">{e(a.title)}</a></h2>'
                f'{summary}</div></article>')

    def listing(self, items: list[Article], first_lead: bool) -> str:
        """Home/category: big lead story, then a 2-column grid of picture cards (1 column on phones)."""
        parts, grid = [], []
        rest = items
        if first_lead and items:
            parts.append(self.card(items[0], lead=True))
            rest = items[1:]
        for i, a in enumerate(rest):
            grid.append(self.card(a))
            if i in (3, 9, 19):          # ad spaces between teasers (only once ads are switched on)
                grid.append(self.ads.slot("list"))
            if i == 5:
                grid.append(self.newsletter_box())
        if grid:
            parts.append('<div class="grid">' + "".join(grid) + "</div>")
        return '<div class="list">' + "".join(parts) + "</div>"

    @staticmethod
    def pager(prefix: str, page_no: int, pages: int) -> str:
        if pages <= 1:
            return ""
        def href(n: int) -> str:
            return prefix if n == 1 else f"{prefix}seite/{n}/"
        out = ['<nav class="pager" aria-label="Seiten">']
        if page_no > 1:
            out.append(f'<a rel="prev" href="{href(page_no - 1)}">← Neuer</a>')
        out.append(f"<span>Seite {page_no} von {pages}</span>")
        if page_no < pages:
            out.append(f'<a rel="next" href="{href(page_no + 1)}">Älter →</a>')
        out.append("</nav>")
        return "".join(out)

    @staticmethod
    def digest_item(x: Article, day: Article) -> str:
        src = ", ".join(f'<a href="{e(s["url"])}" rel="nofollow noopener" target="_blank">{e(s.get("name") or s["url"])}</a>'
                        for s in x.sources if s.get("url"))
        more = f'<p><a href="{x.path}">Ganzer Artikel: {e(x.title)}</a></p>' if x.indexable else ""
        return (f'<section class="digest-item"><h2>{e(x.title)}</h2><p class="meta">{e(x.category)} · '
                f'<time datetime="{x.published.isoformat()}">{fmt_date(x.published)}</time></p>'
                + "".join(f"<p>{e(p)}</p>" for p in digest_text(x, day)) + more
                + f'<p class="meta">Quellen: {src}</p></section>')

    # -- article page
    def article_page(self, a: Article, related: list[Article]) -> str:
        cfg_ads = self.cfg.get("ads", {})
        every = max(1, int(cfg_ads.get("in_article_every_n_paragraphs", 2)))
        max_in = int(cfg_ads.get("max_in_article", 3))
        paras, placed = [], 0
        # further photos (licensed, with credit) after every second paragraph, never after the last one
        extra = list(a.images) if len(a.body) >= 3 else []
        for i, p in enumerate(a.body, start=1):
            paras.append(f"<p>{e(p)}</p>")
            if extra and i % 2 == 0 and i < len(a.body):
                x = extra.pop(0)
                label = "Symbolbild · " if x.get("symbolbild", True) else ""
                paras.append(f'<figure class="inline"><img src="{e(x["url"])}" alt="{e(x.get("alt") or a.title)}" '
                             f'width="1600" height="900" loading="lazy">'
                             f'<figcaption>{label}{e(x["credit"])}</figcaption></figure>')
            if i % every == 0 and i < len(a.body) and placed < max_in:
                paras.append(self.ads.slot("in_article"))
                placed += 1

        if a.items:
            paras = [f"<p>{e(a.body[0])}</p>"]
            for i, x in enumerate(a.items, start=1):
                paras.append(self.digest_item(x, a))
                if i % 3 == 0 and i < len(a.items) and i // 3 <= max_in:
                    paras.append(self.ads.slot("in_article"))

        img = ""
        if a.image and a.image.get("url"):
            label = "Symbolbild · " if a.image.get("symbolbild", True) else ""
            credit = e(a.image.get("credit", ""))
            img = (f'<figure class="hero"><img src="{e(a.image["url"])}" '
                   f'alt="{e(a.image.get("alt") or a.title)}" width="1600" height="900">'
                   f'<figcaption>{label}{credit}</figcaption></figure>')
        else:
            img = (f'<figure class="hero art"><img src="/static/cat/{a.cat_slug}.svg" alt="{e(a.category)}" '
                   f'width="1600" height="900"></figure>')

        video = ""
        if a.youtube:
            # No request to YouTube before the click (privacy): a button, the player loads on demand (site.js).
            video = (f'<section class="video"><h2>Video zum Artikel</h2>'
                     f'<div class="yt" data-yt="{e(a.youtube)}"><a class="yt-play" rel="noopener" target="_blank" '
                     f'href="https://www.youtube.com/watch?v={e(a.youtube)}">▶ Video mit Ton abspielen</a></div>'
                     f'<p class="yt-note">Mit dem Klick wird das Video von YouTube geladen. Dabei werden Daten an '
                     f'YouTube (Google) übertragen. <a href="/datenschutz.html#video">Mehr dazu</a> · '
                     f'<a href="https://www.youtube.com/watch?v={e(a.youtube)}" rel="noopener" target="_blank">'
                     f'Auf YouTube ansehen</a></p></section>')

        if a.official_video:
            ov = a.official_video
            video += (f'<section class="video"><h2>Video: {e(ov["channel"])}</h2>'
                      f'<div class="yt yt-wide" data-yt="{e(ov["youtube"])}"><a class="yt-play" rel="noopener" '
                      f'target="_blank" href="https://www.youtube.com/watch?v={e(ov["youtube"])}">▶ Video abspielen</a></div>'
                      f'<p class="yt-note">{e(ov["title"])} – Video von {e(ov["channel"])} auf YouTube, verlinkt in der '
                      f'offiziellen Mitteilung. Mit dem Klick wird es von YouTube geladen. '
                      f'<a href="/datenschutz.html#video">Mehr dazu</a></p></section>')

        keypts = ('<aside class="keypoints"><h2>Das Wichtigste in Kürze</h2><ul>'
                  + "".join(f"<li>{e(k)}</li>" for k in a.key_points) + "</ul></aside>") if a.key_points else ""
        meaning = (f'<aside class="meaning"><h2>Was bedeutet das für dich?</h2>'
                   f'<p>{e(a.what_it_means)}</p></aside>') if a.what_it_means else ""

        src_items = "".join(
            f'<li><a href="{e(s["url"])}" rel="nofollow noopener" target="_blank">{e(s.get("name") or s["url"])}</a></li>'
            if s.get("url") else f"<li>{e(s.get('name'))}</li>"
            for s in a.sources)
        sources = f'<section class="sources"><h2>Quellen</h2><ul>{src_items}</ul></section>' if not a.items else ""   # named at every item

        sponsor_note = '<p class="badge-ad">Werbung – bezahlter Inhalt</p>' if a.sponsored else ""
        upd = (f' · aktualisiert <time datetime="{a.updated.isoformat()}">{fmt_date(a.updated)}</time>'
               if a.updated else "")
        rel = "".join(f'<li><a href="{r.path}">{e(r.title)}</a></li>' for r in related)
        related_html = f'<section class="related"><h2>Mehr zum Thema</h2><ul>{rel}</ul></section>' if rel else ""

        ld = {
            "@context": "https://schema.org",
            "@type": "NewsArticle",
            "headline": a.title[:110],
            "description": a.summary,
            "datePublished": a.published.isoformat(),
            "dateModified": (a.updated or a.published).isoformat(),
            "inLanguage": "de-CH",
            "articleSection": a.category,
            "mainEntityOfPage": self.url(a.path),
            "author": {"@type": "Organization", "name": self.cfg["site_name"], "url": self.url("/ueber-uns/")},
            "publisher": {"@type": "Organization", "name": self.cfg["site_name"],
                          "logo": {"@type": "ImageObject", "url": self.url("/static/dsn-logo.png")}},
            "isBasedOn": [s["url"] for s in a.sources if s.get("url")],
        }
        tags = [t for t in (str(x).strip() for x in a.tags) if t][:8]
        # same set as the YouTube uploads: story terms, category, "<Kategorie> Schweiz", region
        meta_kw = list(tags)
        for extra in (a.category, f"{a.category} Schweiz", a.region, f"{a.region} News" if a.region else ""):
            if extra and extra.lower() not in {k.lower() for k in meta_kw}:
                meta_kw.append(extra)
        ld["keywords"] = ", ".join(meta_kw)
        if a.image and a.image.get("url"):
            ld["image"] = [a.image["url"]]
        crumbs = {
            "@context": "https://schema.org", "@type": "BreadcrumbList",
            "itemListElement": [
                {"@type": "ListItem", "position": 1, "name": "Startseite", "item": self.url("/")},
                {"@type": "ListItem", "position": 2, "name": a.category, "item": self.url(f"/kategorie/{a.cat_slug}/")},
                {"@type": "ListItem", "position": 3, "name": a.title, "item": self.url(a.path)},
            ]}
        head = ("<script type=\"application/ld+json\">" + json.dumps(ld, ensure_ascii=False).replace("</", "<\\/")
                + "</script>\n<script type=\"application/ld+json\">"
                + json.dumps(crumbs, ensure_ascii=False).replace("</", "<\\/") + "</script>\n"
                + f'<meta property="article:published_time" content="{a.published.isoformat()}">\n'
                + f'<meta property="article:section" content="{e(a.category)}">'
                + f'\n<meta name="news_keywords" content="{e(", ".join(meta_kw))}">'
                + "".join(f'\n<meta property="article:tag" content="{e(t)}">' for t in tags))

        body = f"""<div class="cols">
<article class="story">
<p class="crumbs"><a href="/">Startseite</a> › <a href="/kategorie/{a.cat_slug}/">{e(a.category)}</a></p>
{sponsor_note}
<h1>{e(a.title)}</h1>
<p class="meta">Von <a href="/ueber-uns/" rel="author">Redaktion {e(self.cfg["site_name"])}</a> · {"Kurzmeldung · " if a.flash else "Tagesrückblick · " if a.items else ""}{e(a.region) + " · " if a.region else ""}<time datetime="{a.published.isoformat()}">{fmt_date(a.published)}</time>{upd}</p>
<p class="lede">{e(a.summary)}</p>
{img}
{video}
{keypts}
<div class="text">{"".join(paras)}</div>
{meaning}
{sources}
{('<p class="tags"><span>Themen:</span> ' + " ".join(f"<span class='tag'>{e(t)}</span>" for t in tags) + "</p>") if tags else ""}
<p class="note">Dieser Beitrag wurde mit Unterstützung automatisierter Werkzeuge {"aus mehreren Quellen" if len(a.sources) > 1 else "aus einer offiziellen Quelle"} zusammengefasst und geprüft. <a href="/redaktion/">So arbeiten wir</a>.</p>
{self.follow_box()}
{self.app_box()}
{self.ads.slot("bottom")}
{self.newsletter_box()}
{related_html}
</article>
<aside class="side">{self.ads.slot("sidebar")}{self.side_latest(exclude=a)}{guides.box(self.guides)}</aside>
</div>"""
        return self.page(title=a.title, description=a.summary[:160], path=a.path, body=body,
                         active=a.cat_slug, og_type="article",
                         image=self.url("/" + a.og_image) if a.og_image else (a.image or {}).get("url", ""),
                         extra_head=head, noindex=not a.indexable)

    def side_latest(self, exclude: Article | None = None, n: int = 8) -> str:
        items = [a for a in self.articles if a is not exclude][:n]
        if not items:
            return ""
        lis = "".join(
            f'<li><a href="{a.path}"><img src="{e(self.sized(self.thumb_src(a)[0], 330))}" alt="" loading="lazy" width="96" height="54">'
            f'<span><time datetime="{a.published.isoformat()}">{self.short_time(a.published)}</time> {e(a.title)}</span></a></li>'
            for a in items)
        return f'<section class="latest"><h2>Neueste News</h2><ol>{lis}</ol></section>'

    # -- static info pages
    def info_page(self, slug: str, title: str, desc: str, html: str, noindex: bool = False) -> tuple[str, str]:
        path = f"/{slug}/"
        return path, self.page(title=title, description=desc, path=path, noindex=noindex,
                               body=f'<article class="story prose"><h1>{e(title)}</h1>{html}</article>')


# ---------------------------------------------------------------- pages content

def impressum_html(cfg: dict) -> str:
    imp = cfg.get("impressum", {})
    name = imp.get("name", "").strip()
    addr = "<br>".join(e(x) for x in imp.get("address_lines", []))
    who = f"{e(name)}<br>{addr}" if name else "<em>Angaben folgen.</em>"
    mail = e(cfg["contact_email"])
    return f"""
<h2>Verantwortlich für den Inhalt</h2>
<p>{e(cfg['site_name'])}<br>{who}</p>
<h2>Kontakt</h2>
<p>E-Mail: <a href="mailto:{mail}">{mail}</a></p>
<h2>Haftungsausschluss</h2>
<p>Wir prüfen unsere Inhalte sorgfältig und stützen uns auf mehrere unabhängige oder offizielle Quellen. Für die Richtigkeit, Vollständigkeit und Aktualität übernehmen wir dennoch keine Gewähr. Für Inhalte verlinkter externer Websites sind ausschliesslich deren Betreiber verantwortlich.</p>
<h2>Urheberrechte</h2>
<p>Texte auf dieser Website sind eigene Inhalte von {e(cfg['site_name'])}. Bilder stammen aus lizenzfreien Bilddatenbanken oder unter offenen Lizenzen; die Quelle wird jeweils beim Bild genannt. Stockfotos sind als «Symbolbild» gekennzeichnet.</p>
<h2>Fehler melden</h2>
<p>Haben Sie einen Fehler entdeckt? Schreiben Sie uns an <a href="mailto:{mail}">{mail}</a>. Wir korrigieren Fehler rasch und transparent.</p>
"""


def about_html(cfg: dict) -> str:
    return f"""
<p>{e(cfg['site_name'])} bringt die wichtigsten Nachrichten aus der Schweiz kurz und verständlich auf den Punkt – mehrmals täglich, auf dieser Website und auf Social Media.</p>
<h2>Was wir machen</h2>
<ul>
<li>Wir fassen Schweizer News in einfachem Hochdeutsch zusammen.</li>
<li>Jeder Beitrag nennt seine Quellen.</li>
<li>Zu jedem Thema erklären wir kurz: <strong>Was bedeutet das für dich?</strong></li>
</ul>
<h2>Wie wir arbeiten</h2>
<p>Jede Meldung stützt sich auf mindestens zwei unabhängige Medien oder auf eine offizielle Stelle. Automatisierte Werkzeuge helfen beim Sammeln und Abgleichen der Fakten; was sich nicht belegen lässt, veröffentlichen wir nicht. Details stehen in unseren <a href="/redaktion/">redaktionellen Grundsätzen</a>.</p>
<h2>Unser eigener Ansatz</h2>
<p>Wir schreiben nicht ab. Für jeden Beitrag lesen wir die Originalquellen – Mitteilungen von Bund, Nationalbank, Behörden und Hochschulen sowie Berichte mehrerer Medien –, gleichen die Fakten ab und schreiben den Text neu: mit den wichtigsten Punkten auf einen Blick, den Zahlen aus der Quelle und einer kurzen Einordnung für den Alltag. Eigene Beiträge aus offiziellen Mitteilungen und Daten sind ein fester Teil unseres Angebots.</p>
<h2>Wer dahinter steht</h2>
<p>{e(cfg['site_name'])} ist ein unabhängiges Projekt aus der Schweiz{(', verantwortlich: ' + e(cfg.get('impressum', {}).get('name', ''))) if cfg.get('impressum', {}).get('name') else ''}. Wir gehören zu keinem Verlag und keiner Partei.</p>
<h2>Kontakt</h2>
<p>Fragen, Hinweise oder Korrekturen: <a href="mailto:{e(cfg['contact_email'])}">{e(cfg['contact_email'])}</a>. Werbung und Sponsoring: gleiche Adresse.</p>
"""


def kontakt_html(cfg: dict) -> str:
    mail = e(cfg["contact_email"])
    name = e(cfg.get("impressum", {}).get("name", "").strip())
    who = f"<p>Verantwortlich: {name}</p>" if name else ""
    return f"""
<p>Wir freuen uns über Fragen, Hinweise und Rückmeldungen.</p>
<h2>E-Mail</h2>
<p><a href="mailto:{mail}">{mail}</a></p>
{who}
<h2>Fehler gefunden?</h2>
<p>Schreiben Sie uns mit dem Link zum Beitrag. Wir prüfen jede Meldung und korrigieren Fehler sofort; die Korrektur wird im Beitrag vermerkt.</p>
<h2>Werbung und Zusammenarbeit</h2>
<p>Anfragen zu Werbung und Sponsoring bitte an dieselbe Adresse. Bezahlte Inhalte kennzeichnen wir immer als «Werbung».</p>
<h2>Datenschutz</h2>
<p>Wie wir mit Daten umgehen, steht in der <a href="/datenschutz.html">Datenschutzerklärung</a>.</p>
"""


REDAKTION_HTML = """
<p>Vertrauen ist unser wichtigstes Gut. Deshalb gelten für jeden Beitrag diese Regeln:</p>
<ol>
<li><strong>Nur geprüfte Fakten.</strong> Jede Aussage stützt sich auf mindestens zwei unabhängige seriöse Quellen oder auf eine offizielle Stelle (z. B. Bund, Kanton, Polizei, SBB, MeteoSchweiz).</li>
<li><strong>Eigene Texte.</strong> Wir übernehmen nur Fakten, nie Formulierungen. Jeder Text wird neu geschrieben.</li>
<li><strong>Quellen immer sichtbar.</strong> Unter jedem Beitrag stehen die Quellen mit Link.</li>
<li><strong>Keine Spekulation.</strong> Keine Gerüchte, keine Vermutungen, keine Meinungen in Nachrichten.</li>
<li><strong>Bilder.</strong> Wir verwenden keine Bilder von Nachrichtenmedien und keine KI-generierten Fotos. Stockfotos sind als «Symbolbild» gekennzeichnet. Bei Unfällen und Verbrechen zeigen wir keine erkennbaren Personen.</li>
<li><strong>Schutz von Betroffenen.</strong> Namen von Verdächtigen nur, wenn Behörden sie veröffentlicht haben. Keine Angaben zu Minderjährigen.</li>
<li><strong>Transparenz bei Automatisierung.</strong> Wir setzen automatisierte Werkzeuge (inkl. KI) ein, um Quellen zu sammeln, Fakten abzugleichen und Texte zu entwerfen. Automatische Prüfungen kontrollieren Zahlen, Namen und Daten gegen die Quellen. Im Zweifel veröffentlichen wir nicht.</li>
<li><strong>Werbung ist gekennzeichnet.</strong> Anzeigen tragen den Hinweis «Anzeige», bezahlte Inhalte den Hinweis «Werbung».</li>
<li><strong>Korrekturen.</strong> Fehler korrigieren wir sofort und vermerken die Aktualisierung im Beitrag.</li>
</ol>
"""


def newsletter_page(site: Site) -> str:
    if not site.newsletter_on:
        return "<p>Unser Newsletter ist noch nicht verfügbar. Aktuelle Meldungen finden Sie auf der <a href=\"/\">Startseite</a> und im <a href=\"/feed.xml\">RSS-Feed</a>.</p>"
    return ("<p>Jeden Abend die wichtigsten Schweizer News in 5 Punkten – kostenlos per E-Mail.</p>"
            + site.newsletter_box())


# ---------------------------------------------------------------- feeds

def sitemap(site: Site, extra_paths: list[str]) -> str:
    urls = []
    for p in extra_paths:
        urls.append(f"<url><loc>{e(site.url(p))}</loc></url>")
    for a in site.articles:
        if not a.indexable:
            continue
        lastmod = (a.updated or a.published).isoformat()
        urls.append(f"<url><loc>{e(site.url(a.path))}</loc><lastmod>{lastmod}</lastmod></url>")
    return ('<?xml version="1.0" encoding="UTF-8"?>\n'
            '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
            + "".join(urls) + "</urlset>\n")


def news_sitemap(site: Site) -> str:
    cutoff = site.now - timedelta(days=2)
    items = []
    recent = [a for a in site.articles if a.indexable and a.published >= cutoff]
    if not recent:      # never an empty <urlset> (Search Console reports it as an error): keep the newest article
        recent = sorted((a for a in site.articles if a.indexable), key=lambda a: a.published, reverse=True)[:1]
    for a in recent:
        items.append(
            f"<url><loc>{e(site.url(a.path))}</loc><news:news><news:publication>"
            f"<news:name>{e(site.cfg['site_name'])}</news:name><news:language>de</news:language>"
            f"</news:publication><news:publication_date>{a.published.isoformat()}</news:publication_date>"
            f"<news:title>{e(a.title)}</news:title></news:news></url>")
    return ('<?xml version="1.0" encoding="UTF-8"?>\n'
            '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" '
            'xmlns:news="http://www.google.com/schemas/sitemap-news/0.9">'
            + "".join(items) + "</urlset>\n")


def rss(site: Site, n: int = 50) -> str:
    from email.utils import format_datetime
    items = "".join(
        f"<item><title>{e(a.title)}</title><link>{e(site.url(a.path))}</link>"
        f"<guid isPermaLink=\"true\">{e(site.url(a.path))}</guid>"
        f"<pubDate>{format_datetime(a.published)}</pubDate>"
        f"<category>{e(a.category)}</category><description>{e(a.summary)}</description></item>"
        for a in site.articles[:n])
    return ('<?xml version="1.0" encoding="UTF-8"?>\n<rss version="2.0"><channel>'
            f"<title>{e(site.cfg['site_name'])}</title><link>{e(site.base)}/</link>"
            f"<description>{e(site.cfg.get('tagline', ''))}</description><language>de-ch</language>"
            f"{items}</channel></rss>\n")


# ---------------------------------------------------------------- build

def write(path: str, html: str) -> None:
    target = OUT_DIR / path.lstrip("/")
    if path.endswith("/"):
        target = target / "index.html"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(html, encoding="utf-8")


def build(cfg: dict | None = None, articles: list[Article] | None = None) -> Site:
    cfg = cfg or json.loads((SITE_DIR / "config.json").read_text(encoding="utf-8"))
    articles = load_articles() if articles is None else articles
    since = str((cfg.get("short_news") or {}).get("unlisted_since") or "")     # empty = short articles are listed too
    since_dt = parse_dt(since) if since else None
    unlisted = [a for a in articles if a.unlisted(since_dt)]
    articles = [a for a in articles if not a.unlisted(since_dt)]
    site = Site(cfg, articles)
    site.unlisted = unlisted
    site.guides = guides.load(ROOT / "content" / "ratgeber")

    if OUT_DIR.exists():
        shutil.rmtree(OUT_DIR)
    OUT_DIR.mkdir(parents=True)
    shutil.copytree(STATIC_DIR, OUT_DIR / "static")
    import catart
    (OUT_DIR / "static" / "cat").mkdir(exist_ok=True)
    for c in site.categories:
        (OUT_DIR / "static" / "cat" / f"{slugify(c)}.svg").write_text(catart.svg(c, slugify(c)), encoding="utf-8")
    (OUT_DIR / ".nojekyll").write_text("", encoding="utf-8")
    for folder in ("cards", "photos"):   # social cards and self-hosted free photos (Pixabay) from the bot
        src = CONTENT_DIR / folder
        if src.is_dir():
            shutil.copytree(src, OUT_DIR / folder, dirs_exist_ok=True)

    per_page = int(cfg.get("per_page", 30))

    def paginate(items, prefix, title, desc, active, intro=""):
        pages = max(1, -(-len(items) // per_page))
        for n in range(1, pages + 1):
            chunk = items[(n - 1) * per_page: n * per_page]
            path = prefix if n == 1 else f"{prefix}seite/{n}/"
            if chunk:
                content = site.listing(chunk, first_lead=(n == 1))
            else:
                content = '<p class="empty">Hier erscheinen bald die ersten Beiträge.</p>' + site.newsletter_box()
            body = (f'<div class="cols"><section class="main-col">{intro}'
                    f'<h1 class="{"sr" if prefix == "/" else ""}">{e(title)}</h1>'
                    f'{content}{site.pager(prefix, n, pages)}</section>'
                    f'<aside class="side">{site.ads.slot("sidebar")}{site.app_box()}{site.newsletter_box() if chunk else ""}'
                    f'{site.rubriken()}{guides.box(site.guides)}{site.follow_box() if chunk else ""}</aside></div>')
            t = title if n == 1 else f"{title} – Seite {n}"
            # thin pages (empty category, page beyond the end) stay out of Google (AdSense quality)
            thin = prefix != "/" and not any(a.indexable for a in items)
            write(path, site.page(title=t, description=desc, path=path, body=body, active=active,
                                  noindex=(n > 1 and not chunk) or thin,
                                  extra_head=site.org_ld() if (prefix == "/" and n == 1) else ""))

    paginate(articles, "/", cfg["site_name"],
             cfg.get("tagline", ""), "home")
    for c in site.categories:
        s = slugify(c)
        items = [a for a in articles if a.category == c]
        paginate(items, f"/kategorie/{s}/", f"{c}: Schweizer News",
                 f"Aktuelle Schweizer News aus dem Bereich {c} – kurz erklärt, mit Quellen.", s)

    # Link in the Instagram profile (2.1.2027): every new story with its photo, the short ones of the Reels too,
    # which no other list shows. noindex, not in the sitemap, no menu entry: only for people who come from there.
    reels = sorted((a for a in articles + unlisted if a.image), key=lambda a: a.published, reverse=True)[:per_page]
    write("/instagram/", site.page(
        title="Alle News aus unseren Reels", description="Die Artikel zu unseren neusten Reels.", path="/instagram/",
        body=f'<div class="cols"><section class="main-col"><h1>Alle News aus unseren Reels</h1>'
             f'{site.listing(reels, first_lead=True)}</section></div>', noindex=True))

    for a in articles + unlisted:
        write(a.path, site.article_page(a, related_articles(a, articles)))

    info = [
        site.info_page("impressum", "Impressum", "Impressum und Kontakt von Daily Swiss News.", impressum_html(cfg)),
        site.info_page("ueber-uns", "Über uns", "Wer hinter Daily Swiss News steht und wie wir arbeiten.", about_html(cfg)),
        site.info_page("redaktion", "Redaktionelle Grundsätze", "Wie Daily Swiss News Nachrichten prüft und schreibt.", REDAKTION_HTML),
        site.info_page("kontakt", "Kontakt", "So erreichen Sie Daily Swiss News.", kontakt_html(cfg)),
        site.info_page("newsletter", "Newsletter", "Der Tag in 5 Punkten – kostenloser Newsletter.", newsletter_page(site),
                       noindex=not site.newsletter_on),
    ]
    for path, html in info:
        write(path, html)
    for g in site.guides:
        write(g["path"], guides.page(site, g, [o for o in site.guides if o is not g]))
    if site.guides:
        write("/ratgeber/", guides.index(site, site.guides))

    # legacy URLs that must keep working (linked from the Meta app settings)
    pages_dir = SITE_DIR / "pages"
    for path, title, desc, frag in (
        ("/datenschutz.html", "Datenschutzerklärung", "Datenschutzerklärung von Daily Swiss News.", "datenschutz.fragment.html"),
        ("/datenloeschung.html", "Anleitung zur Datenlöschung", "So beantragen Sie die Löschung Ihrer Daten.", "datenloeschung.fragment.html"),
    ):
        html = (pages_dir / frag).read_text(encoding="utf-8")
        write(path, site.page(title=title, description=desc, path=path,
                              body=f'<article class="story prose"><h1>{e(title)}</h1>{html}</article>'))

    write("/404.html", site.page(title="Seite nicht gefunden", description="Diese Seite existiert nicht.",
                                 path="/404.html", noindex=True,
                                 body='<article class="story"><h1>Seite nicht gefunden</h1>'
                                      '<p><a href="/">Zur Startseite</a></p></article>'))

    static_paths = ["/", "/impressum/", "/kontakt/", "/ueber-uns/", "/redaktion/", "/datenschutz.html"]
    if site.newsletter_on:
        static_paths.append("/newsletter/")
    if site.guides:
        static_paths += ["/ratgeber/"] + [g["path"] for g in site.guides]
    static_paths += [f"/kategorie/{slugify(c)}/" for c in site.categories
                     if any(a.indexable and a.category == c for a in articles)]
    (OUT_DIR / "sitemap.xml").write_text(sitemap(site, static_paths), encoding="utf-8")
    (OUT_DIR / "news-sitemap.xml").write_text(news_sitemap(site), encoding="utf-8")
    (OUT_DIR / "feed.xml").write_text(rss(site), encoding="utf-8")
    (OUT_DIR / "robots.txt").write_text(
        f"User-agent: *\nAllow: /\n\nSitemap: {site.url('/sitemap.xml')}\nSitemap: {site.url('/news-sitemap.xml')}\n",
        encoding="utf-8")
    client = cfg.get("ads", {}).get("adsense_client", "")
    if client.startswith("ca-pub-"):
        (OUT_DIR / "ads.txt").write_text(
            f"google.com, {client.removeprefix('ca-')}, DIRECT, f08c47fec0942fa0\n", encoding="utf-8")
    # app-ads.txt: the AdMob account of the iOS app (Lana 4.12.2026: a different Google account than the
    # website's AdSense, so it has its own publisher id). ads.txt above stays the website's file.
    app_pub = str(cfg.get("ads", {}).get("admob_publisher", ""))
    if re.fullmatch(r"pub-\d{10,20}", app_pub):
        (OUT_DIR / "app-ads.txt").write_text(f"google.com, {app_pub}, DIRECT, f08c47fec0942fa0\n", encoding="utf-8")
    app.write_app(site, OUT_DIR, write)   # installable app (PWA) + JSON API for apps and push
    cname = cfg["base_url"].split("://", 1)[-1].strip("/")
    if not cname.endswith("github.io"):
        (OUT_DIR / "CNAME").write_text(cname + "\n", encoding="utf-8")
    print(f"Built {len(articles)} articles (+{len(unlisted)} short ones without a list entry), {len(site.categories)} categories -> {OUT_DIR}")
    return site


if __name__ == "__main__":
    build()
