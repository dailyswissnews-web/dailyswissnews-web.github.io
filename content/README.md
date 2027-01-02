# News records for the website

The news bot (swiss-news-bot) writes one JSON file per published item to
`content/articles/YYYY/MM/DD/<id>.json` and pushes to `main`. Every push
rebuilds and redeploys the site (GitHub Actions, public repo = free minutes).

```json
{
  "id": "2026-12-01-1400-zh-tram",           // unique, stable
  "title": "Kurzer, klarer Titel (max ~90 Zeichen)",
  "summary": "1–2 Sätze, wird Lead + Meta-Description",
  "body": ["Absatz 1", "Absatz 2", "Absatz 3", "..."],   // or one string with blank lines
  "what_it_means": "Was bedeutet das für dich? – 1–2 Sätze",
  "category": "Politik | Wirtschaft | Verkehr | Wetter | Gesellschaft | Sport | Region | Gesundheit",
  "region": "Zürich",                         // optional
  "published": "2026-12-01T14:00:00+01:00",
  "updated": null,                            // optional ISO time after a correction
  "sources": [{"name": "SRF", "url": "https://..."}, {"name": "NZZ", "url": "https://..."}],
  "image": {"url": "https://...", "alt": "…", "credit": "Foto: Name / Pexels", "symbolbild": true},
  "images": [{"url": "https://...", "alt": "…", "credit": "Foto: Name / Wikimedia Commons, CC BY-SA 4.0", "symbolbild": true}],  // optional, up to 3 further licensed photos shown inside the text (credit required)
  "digest": ["20270102-1231-w346"],           // optional: daily overview of these articles; the build takes their current text
  "sponsored": false                          // true adds the «Werbung» label
}
```

Required: `id, title, summary, body, category, published, sources`.
Files with errors are skipped with a warning; the build never fails because of one bad record.
For SEO and AdSense the web text should be longer than the social post: aim for 4–6 paragraphs.
