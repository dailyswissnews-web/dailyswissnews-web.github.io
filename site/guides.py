"""Ratgeber: permanent guide pages (/ratgeber/<slug>/), Lana 22.12.2026. News are forgotten after a day; people search
for health insurance, rent, tax, fines and citizenship every month. One JSON file per guide in content/ratgeber/, every
figure from the official page named under "Quellen". A guide without a photo is not built (no page without a picture).
"""
from __future__ import annotations

import json
from datetime import date
from html import escape
from pathlib import Path

MONTHS = ("Januar", "Februar", "März", "April", "Mai", "Juni", "Juli", "August", "September", "Oktober", "November",
          "Dezember")


def e(s) -> str:
    return escape(str(s if s is not None else ""), quote=True)


def load(folder: Path) -> list[dict]:
    """All guides with a title, a source and a photo with credit; newest first, then by title."""
    out = []
    for f in sorted(folder.glob("*.json")) if folder.is_dir() else []:
        g = json.loads(f.read_text(encoding="utf-8"))
        img = g.get("image") or {}
        if g.get("title") and g.get("sources") and img.get("url") and img.get("credit"):
            out.append({**g, "slug": f.stem, "path": f"/ratgeber/{f.stem}/"})
    return sorted(out, key=lambda g: (g.get("updated", ""), g["title"]), reverse=True)


def _date(iso: str) -> str:
    d = date.fromisoformat(iso)
    return f"{d.day}. {MONTHS[d.month - 1]} {d.year}"


def _small(url: str) -> str:
    """500 px rendition of a Wikimedia thumbnail for the overview."""
    return url.replace("/1280px-", "/500px-") if "wikimedia.org/" in url else url


def _block(b: dict) -> str:
    if "p" in b:
        return f"<p>{e(b['p'])}</p>"
    for tag in ("ul", "ol"):
        if tag in b:
            return f"<{tag}>" + "".join(f"<li>{e(x)}</li>" for x in b[tag]) + f"</{tag}>"
    t = b["table"]
    head = "".join(f'<th scope="col">{e(h)}</th>' for h in t["head"])
    rows = "".join("<tr>" + f'<th scope="row">{e(r[0])}</th>' + "".join(f"<td>{e(c)}</td>" for c in r[1:]) + "</tr>"
                   for r in t["rows"])
    return f'<div class="tbl"><table><thead><tr>{head}</tr></thead><tbody>{rows}</tbody></table></div>'


def _ld(*objs: dict) -> str:
    return "".join('<script type="application/ld+json">' + json.dumps(o, ensure_ascii=False).replace("</", "<\\/")
                   + "</script>\n" for o in objs)


def page(site, g: dict, others: list[dict]) -> str:
    anchors = [f"abschnitt-{i}" for i in range(1, len(g["sections"]) + 1)]
    toc = "".join(f'<li><a href="#{a}">{e(s["h"])}</a></li>' for a, s in zip(anchors, g["sections"]))
    text, every = [], max(2, len(g["sections"]) // 3)
    for i, (a, s) in enumerate(zip(anchors, g["sections"]), 1):
        text.append(f'<h2 id="{a}">{e(s["h"])}</h2>' + "".join(_block(b) for b in s["blocks"]))
        if i % every == 0 and i < len(g["sections"]):
            text.append(site.ads.slot("in_article"))
    faq = "".join(f"<h3>{e(q['q'])}</h3><p>{e(q['a'])}</p>" for q in g.get("faq") or [])
    faq = f'<h2 id="fragen">Häufige Fragen</h2>{faq}' if faq else ""
    src = "".join(f'<li><a href="{e(s["url"])}" rel="nofollow noopener" target="_blank">{e(s["name"])}</a></li>'
                  for s in g["sources"])
    more = "".join(f'<li><a href="{o["path"]}">{e(o["title"])}</a></li>' for o in others[:6])
    more = f'<section class="related"><h2>Weitere Ratgeber</h2><ul>{more}</ul></section>' if more else ""
    img, name = g["image"], site.cfg["site_name"]
    credit = e(img["credit"])
    if img.get("page"):               # Creative Commons asks for a link to the original
        credit = f'<a href="{e(img["page"])}" rel="nofollow noopener" target="_blank">{credit}</a>'
    org = {"@type": "Organization", "name": name, "url": site.url("/ueber-uns/")}
    ld = [{"@context": "https://schema.org", "@type": "Article", "headline": g["title"][:110], "description": g["summary"],
           "datePublished": g.get("published", g["updated"]), "dateModified": g["updated"], "inLanguage": "de-CH",
           "mainEntityOfPage": site.url(g["path"]), "image": [img["url"]], "author": org,
           "publisher": {**org, "logo": {"@type": "ImageObject", "url": site.url("/static/dsn-logo.png")}},
           "isBasedOn": [s["url"] for s in g["sources"]]},
          {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
              {"@type": "ListItem", "position": i, "name": n, "item": site.url(u)}
              for i, (n, u) in enumerate((("Startseite", "/"), ("Ratgeber", "/ratgeber/"), (g["title"], g["path"])), 1)]}]
    if g.get("faq"):
        ld.append({"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
            {"@type": "Question", "name": q["q"], "acceptedAnswer": {"@type": "Answer", "text": q["a"]}} for q in g["faq"]]})
    body = f"""<div class="cols">
<article class="story guide">
<p class="crumbs"><a href="/">Startseite</a> › <a href="/ratgeber/">Ratgeber</a></p>
<h1>{e(g["title"])}</h1>
<p class="meta">Von <a href="/ueber-uns/" rel="author">Redaktion {e(name)}</a> · Stand: <time datetime="{e(g["updated"])}">{_date(g["updated"])}</time></p>
<p class="lede">{e(g["summary"])}</p>
<figure class="hero{" contain" if img.get("contain") else ""}"><img src="{e(img["url"])}" alt="{e(img.get("alt") or g["title"])}" width="1600" height="900"><figcaption>{e(img.get("alt") or "Symbolbild")} · {credit}</figcaption></figure>
<aside class="keypoints"><h2>Das Wichtigste in Kürze</h2><ul>{"".join(f"<li>{e(k)}</li>" for k in g["key_points"])}</ul></aside>
<nav class="toc" aria-label="Inhalt"><h2>Inhalt</h2><ol>{toc}</ol></nav>
<div class="text">{"".join(text)}{faq}</div>
<section class="sources"><h2>Quellen</h2><ul>{src}</ul></section>
<p class="note">Dieser Ratgeber fasst offizielle Angaben zusammen und ersetzt keine persönliche Beratung. Er wurde mit Unterstützung automatisierter Werkzeuge erstellt. Etwas stimmt nicht mehr? <a href="/kontakt/">Schreib uns</a>.</p>
{site.follow_box()}
{site.app_box()}
{site.ads.slot("bottom")}
{site.newsletter_box()}
{more}
</article>
<aside class="side">{site.ads.slot("sidebar")}{site.side_latest()}</aside>
</div>"""
    return site.page(title=g["title"], description=g["summary"][:160], path=g["path"], body=body, active="ratgeber",
                     og_type="article", image=img["url"], extra_head=_ld(*ld))


def index(site, guides: list[dict]) -> str:
    cards = "".join(
        f'<li><a href="{g["path"]}"><img{' class="contain"' if g["image"].get("contain") else ""} src="{e(_small(g["image"]["url"]))}" alt="" loading="lazy" width="480" height="270">'
        f'<strong>{e(g["title"])}</strong><span>{e(g["summary"])}</span></a></li>' for g in guides)
    return site.page(title="Ratgeber: Geld, Wohnen und Alltag in der Schweiz", path="/ratgeber/", active="ratgeber",
                     description="Krankenkasse, Miete, Bussen, Einbürgerung, AHV und Strom: die Regeln und Preise in der "
                                 "Schweiz, einfach erklärt und mit offiziellen Quellen.",
                     body='<h1>Ratgeber</h1><p class="lede">Regeln, Preise und Fristen in der Schweiz. Einfach erklärt, '
                          f'mit offiziellen Quellen.</p><ul class="guides">{cards}</ul>')


def box(guides: list[dict], n: int = 5) -> str:
    """Small list for the side column of the front page and of the articles."""
    if not guides:
        return ""
    lis = "".join(f'<li><a href="{g["path"]}">{e(g["title"])}</a></li>' for g in guides[:n])
    return (f'<section class="related guidebox"><h2>Ratgeber</h2><ul>{lis}</ul>'
            '<p><a href="/ratgeber/">Alle Ratgeber</a></p></section>')
