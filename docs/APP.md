# Daily Swiss News app

## Phase 1 (this PR): installable web app (PWA)

The app **is the website**: same pages, same AdSense ads, same URLs and SEO.
Readers install it from the browser ("Zum Home-Bildschirm" / "App installieren"),
no store needed. Built by `site/app.py` at the end of `site/build.py`.

| What | Where |
|---|---|
| App manifest (name, icons, colours, shortcuts per category) | `/manifest.webmanifest` |
| Service worker (offline reading, push handler) | `/sw.js` |
| Install guide page (noindex, linked in the footer) | `/app/` |
| Offline page (noindex) | `/offline/` |
| Icons | `site/static/app/` |
| App bar (Zurück · Aktuell · Teilen · Neu laden), only in the installed app | `site/static/site.js`, `style.css` |
| JSON API for apps and push | `/api/v1/latest.json`, `/api/v1/categories.json`, `/api/v1/kategorie/<slug>.json`, `/api/v1/news/<id>.json` |

Safety rules (AdSense):
* The service worker only handles requests to dailyswissnews.ch. Google ad,
  consent and analytics requests are never intercepted or cached.
* Pages are loaded network-first, so news is never stale; the cache is only used offline.
* `/app/`, `/offline/` and `/api/` are not in the sitemaps.

## Phase 2: push notifications (needs Lana)

`sw.js` already shows notifications (payload `{"title","body","url","image"}`) and
opens the article on tap. A static site cannot store subscriptions, so a push
service is needed. Plan: **OneSignal free plan** (supports Web Push incl. iPhone
home-screen apps from iOS 16.4) or a small own server later.
Lana: create the account (dailyswissnews@gmail.com). Then Claude adds the
"Benachrichtigungen" button, the bot sends a push for the 2–3 most important
items per day via the official REST API, and the Datenschutz page is updated.

## Phase 3: stores (needs Lana: accounts and fees)

* **Google Play**: wrap the PWA as a Trusted Web Activity (Bubblewrap / PWABuilder,
  needs `/.well-known/assetlinks.json`). Google Play developer account, one-off fee.
  Check the AdSense/AdMob rules for TWAs before release.
* **App Store**: Apple rejects plain website wrappers, so a native app
  (Expo / React Native) reads `/api/v1/` and shows **AdMob** ads.
  Apple Developer Program, yearly fee.
* Store listings need: privacy policy URL (`/datenschutz.html`), screenshots, icons (here).
