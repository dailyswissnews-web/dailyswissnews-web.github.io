"""Mobile app layer for Daily Swiss News (installable PWA + JSON API).

Called at the end of build.build(). Writes, next to the normal website:

  /manifest.webmanifest      makes the site installable ("Zum Home-Bildschirm")
  /sw.js                     service worker: offline reading, push notifications
  /offline/                  page shown when there is no connection
  /app/                      short page explaining how to install the app
  /api/v1/latest.json        newest items (feed for apps and push)
  /api/v1/categories.json    category list with counts
  /api/v1/kategorie/<slug>.json
  /api/v1/news/<id>.json     one full item (for a native app later)

The app is the website itself, so every page view in the app is a normal page
view with the same AdSense ads. Nothing here changes how the website looks in a
normal browser tab; the app bar (site.js) only appears in the installed app.
Standard library only.
"""
from __future__ import annotations

import hashlib
import html
import json
import re
from pathlib import Path

API = "/api/v1"
LATEST_N = 100
THEME = "#d52b1e"

PRECACHE = ["/", "/offline/", "/static/style.css", "/static/site.js", "/static/dsn-icon-48.png",
            "/static/dsn-logo.png", "/static/app/dsn-192.png", "/manifest.webmanifest"]


def safe_id(value: str) -> str:
    """Item id as a file name: letters, digits, '-' and '_' only."""
    return re.sub(r"[^A-Za-z0-9_-]+", "-", str(value)).strip("-") or "item"


def head_tags() -> str:
    """Tags for every page <head>: manifest, theme colour, iOS home-screen icon."""
    return (f'<link rel="manifest" href="/manifest.webmanifest">\n'
            f'<meta name="theme-color" content="{THEME}">\n'
            '<link rel="apple-touch-icon" href="/static/app/dsn-touch-180.png">\n'
            '<meta name="apple-mobile-web-app-capable" content="yes">\n'
            '<meta name="mobile-web-app-capable" content="yes">\n'
            '<meta name="apple-mobile-web-app-title" content="Swiss News">\n'
            '<meta name="apple-mobile-web-app-status-bar-style" content="default">')


def manifest(site) -> dict:
    cfg = site.cfg
    shortcuts = []
    used = {a.category for a in site.articles}
    for c in site.categories:
        if c in used and len(shortcuts) < 4:
            from build import slugify
            shortcuts.append({"name": c, "short_name": c, "url": f"/kategorie/{slugify(c)}/?source=app",
                              "icons": [{"src": "/static/app/dsn-192.png", "sizes": "192x192"}]})
    return {
        "id": "/?source=app",
        "name": cfg["site_name"],
        "short_name": "Swiss News",
        "description": cfg.get("tagline", ""),
        "lang": cfg.get("language", "de-CH"),
        "dir": "ltr",
        "start_url": "/?source=app",
        "scope": "/",
        "display": "standalone",
        "orientation": "portrait",
        "background_color": "#ffffff",
        "theme_color": THEME,
        "categories": ["news"],
        "icons": [
            {"src": "/static/app/dsn-192.png", "sizes": "192x192", "type": "image/png", "purpose": "any"},
            {"src": "/static/app/dsn-512.png", "sizes": "512x512", "type": "image/png", "purpose": "any"},
            {"src": "/static/app/dsn-maskable-512.png", "sizes": "512x512", "type": "image/png",
             "purpose": "maskable"},
        ],
        "shortcuts": shortcuts,
    }


def item(site, a, full: bool = False) -> dict:
    src, alt, is_photo = site.thumb_src(a)
    d = {
        "id": a.id,
        "title": a.title,
        "summary": a.summary,
        "category": a.category,
        "category_slug": a.cat_slug,
        "region": a.region,
        "published": a.published.isoformat(),
        "updated": a.updated.isoformat() if a.updated else None,
        "url": site.url(a.path),
        "path": a.path,
        "image": {"url": site.sized(src, 500) if is_photo else site.url(src), "alt": alt,
                  "credit": (a.image or {}).get("credit", "") if is_photo else "",
                  "symbolbild": bool((a.image or {}).get("symbolbild", True)) if is_photo else False,
                  "is_photo": is_photo},
        "sponsored": a.sponsored,
        "api": f"{API}/news/{safe_id(a.id)}.json",
    }
    if full:
        d.update(body=a.body, key_points=a.key_points, what_it_means=a.what_it_means,
                 sources=[{"name": s.get("name", ""), "url": s.get("url", "")} for s in a.sources],
                 image_full=(a.image or {}).get("url", "") if is_photo else site.url(src),
                 tags=a.tags)
    return d


def _dump(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")


def write_api(site, out: Path) -> None:
    from build import slugify
    gen = site.now.isoformat()
    base = out / API.lstrip("/")
    arts = site.articles
    _dump(base / "latest.json", {"generated": gen, "site": site.cfg["site_name"],
                                 "items": [item(site, a) for a in arts[:LATEST_N]]})
    cats = []
    for c in site.categories:
        s = slugify(c)
        items = [a for a in arts if a.category == c]
        if not items:
            continue
        cats.append({"name": c, "slug": s, "count": len(items), "url": site.url(f"/kategorie/{s}/"),
                     "api": f"{API}/kategorie/{s}.json"})
        _dump(base / "kategorie" / f"{s}.json",
              {"generated": gen, "category": c, "items": [item(site, a) for a in items[:LATEST_N]]})
    _dump(base / "categories.json", {"generated": gen, "categories": cats})
    for a in arts + site.unlisted:     # a short article is in no list, but a push or a link can open it
        _dump(base / "news" / f"{safe_id(a.id)}.json", item(site, a, full=True))


SW_TEMPLATE = r"""/* Daily Swiss News service worker (generated by site/app.py). */
"use strict";
const VERSION = "__VERSION__";
const CACHE = "dsn-" + VERSION;
const PRECACHE = __PRECACHE__;
const MAX_PAGES = 60;

self.addEventListener("install", (ev) => {
  ev.waitUntil(caches.open(CACHE).then((c) => c.addAll(PRECACHE)).then(() => self.skipWaiting()));
});

self.addEventListener("activate", (ev) => {
  ev.waitUntil(caches.keys()
    .then((keys) => Promise.all(keys.filter((k) => k.startsWith("dsn-") && k !== CACHE).map((k) => caches.delete(k))))
    .then(() => self.clients.claim()));
});

async function trim(cache) {
  const keys = await cache.keys();
  const keep = new Set(PRECACHE.map((p) => new URL(p, self.location.origin).href));
  const pages = keys.filter((r) => !keep.has(r.url) && /(\/|\.html)$/.test(new URL(r.url).pathname));
  for (let i = 0; i < pages.length - MAX_PAGES; i++) await cache.delete(pages[i]);
}

self.addEventListener("fetch", (ev) => {
  const req = ev.request;
  if (req.method !== "GET") return;
  const url = new URL(req.url);
  // Only our own site. Ads, analytics and consent (Google) are never touched or cached.
  if (url.origin !== self.location.origin) return;

  if (req.mode === "navigate") {
    // News must be fresh: network first, cached copy only when offline.
    ev.respondWith((async () => {
      try {
        const res = await fetch(req);
        if (res.ok) {
          const cache = await caches.open(CACHE);
          const key = new Request(url.origin + url.pathname);
          cache.put(key, res.clone()).then(() => trim(cache));
        }
        return res;
      } catch (e) {
        const cache = await caches.open(CACHE);
        return (await cache.match(new Request(url.origin + url.pathname)))
          || (await cache.match("/offline/"));
      }
    })());
    return;
  }

  if (url.pathname.startsWith("/api/")) {
    // Feed data: network first, cache as fallback.
    ev.respondWith(fetch(req).then((res) => {
      if (res.ok) { const copy = res.clone(); caches.open(CACHE).then((c) => c.put(req, copy)); }
      return res;
    }).catch(() => caches.match(req)));
    return;
  }

  if (url.pathname.startsWith("/static/") || url.pathname.startsWith("/cards/")) {
    // Styles, icons, artwork: cached copy at once, refreshed in the background.
    ev.respondWith(caches.open(CACHE).then(async (cache) => {
      const hit = await cache.match(req);
      const net = fetch(req).then((res) => { if (res.ok) cache.put(req, res.clone()); return res; });
      if (hit) { ev.waitUntil(net.catch(() => {})); return hit; }
      // "/static/style.css?v=<hash>" offline: fall back to the precached copy without the version
      return net.catch(async () => (await cache.match(req, { ignoreSearch: true })) || Response.error());
    }));
  }
});

// Push notifications: payload {"title": "...", "body": "...", "url": "/news/...", "image": "..."}
self.addEventListener("push", (ev) => {
  let d = {};
  try { d = ev.data ? ev.data.json() : {}; } catch (e) { d = { body: ev.data ? ev.data.text() : "" }; }
  const title = d.title || "Daily Swiss News";
  const opts = {
    body: d.body || "",
    icon: "/static/app/dsn-192.png",
    badge: "/static/app/dsn-192.png",
    data: { url: d.url || "/" },
    tag: d.tag || undefined,
  };
  if (d.image) opts.image = d.image;
  ev.waitUntil(self.registration.showNotification(title, opts));
});

self.addEventListener("notificationclick", (ev) => {
  ev.notification.close();
  const target = new URL((ev.notification.data && ev.notification.data.url) || "/", self.location.origin);
  if (target.origin !== self.location.origin) return;
  target.searchParams.set("source", "push");
  ev.waitUntil(self.clients.matchAll({ type: "window", includeUncontrolled: true }).then((list) => {
    for (const c of list) {
      if ("focus" in c && "navigate" in c) return c.navigate(target.href).then((w) => (w || c).focus());
    }
    return self.clients.openWindow(target.href);
  }));
});
"""


def service_worker(site) -> str:
    newest = site.articles[0].id if site.articles else ""
    stamp = hashlib.sha1(f"{site.now.isoformat()}|{newest}|{len(site.articles)}".encode()).hexdigest()[:10]
    return (SW_TEMPLATE.replace("__VERSION__", stamp)
            .replace("__PRECACHE__", json.dumps(PRECACHE)))


OFFLINE_HTML = """<article class="story"><h1>Keine Verbindung</h1>
<p>Du bist gerade offline. Beiträge, die du schon geöffnet hast, kannst du weiterhin lesen.</p>
<p><a href="/" class="app-btn">Erneut versuchen</a></p></article>"""

IOS_HTML = """<h2>iPhone und iPad: im App Store</h2>
<p>Die App bringt die wichtigsten Schweizer News mit Push-Nachrichten, «Für dich» nach Thema und Kanton, Merkliste, Suche und Offline-Lesen.</p>
<p><a class="app-btn" href="__IOS_URL__" rel="noopener" target="_blank">Gratis im App Store laden</a></p>
"""

APP_HTML = """<p>Daily Swiss News gibt es als kostenlose App für dein Handy, ohne Anmeldung.</p>
__IOS__<p class="app-install-wrap" hidden><button type="button" class="app-btn" data-app-install>App installieren</button></p>
<h2>Android: als Web-App (Chrome)</h2>
<ol><li>Öffne <strong>dailyswissnews.ch</strong> in Chrome.</li>
<li>Tippe oben rechts auf die drei Punkte.</li>
<li>Wähle <strong>«App installieren»</strong> oder <strong>«Zum Startbildschirm hinzufügen»</strong>.</li></ol>
<h2>Was die Web-App mit deinen Daten macht</h2>
<p>Die Web-App ist unsere Website. Sie speichert nur die zuletzt geöffneten Seiten auf deinem Gerät, damit du sie offline lesen kannst. Es gibt kein Konto und keine zusätzlichen Daten. Mehr dazu in der <a href="/datenschutz.html">Datenschutzerklärung</a>.</p>"""


def app_html(site) -> str:
    """Install page: App Store link for iPhone (if configured), web-app steps for Android."""
    ios = IOS_HTML.replace("__IOS_URL__", html.escape(site.ios_url, quote=True)) if site.ios_url else ""
    return APP_HTML.replace("__IOS__", ios)


def write_app(site, out: Path, write) -> None:
    """Write manifest, service worker, offline + install page and the JSON API."""
    (out / "manifest.webmanifest").write_text(json.dumps(manifest(site), ensure_ascii=False, indent=1),
                                              encoding="utf-8")
    (out / "sw.js").write_text(service_worker(site), encoding="utf-8")
    write("/offline/", site.page(title="Offline", description="Keine Internetverbindung.",
                                 path="/offline/", noindex=True, body=OFFLINE_HTML))
    write("/app/", site.page(title="Die App", path="/app/", noindex=True,
                             description=f"{site.cfg['site_name']} als kostenlose App für iPhone und Android.",
                             body=f'<article class="story prose"><h1>Daily Swiss News als App</h1>{app_html(site)}</article>'))
    write_api(site, out)
