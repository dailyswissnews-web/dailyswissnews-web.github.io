# dailyswissnews.ch

Static news website for Daily Swiss News, built by `site/build.py` from the
JSON records in `content/articles/` (format: `content/README.md`) and deployed
to GitHub Pages by `.github/workflows/build.yml`.

* Settings: `site/config.json` (Impressum, AdSense ids, newsletter form, sponsor)
* Ads stay invisible until `ads.enabled` is `true` and slot ids are filled in.
* `/datenschutz.html` and `/datenloeschung.html` must keep their URLs (Meta app).
* Local preview: `python site/build.py && python -m http.server -d _site`
* Tests: `python -m pytest -q tests`
