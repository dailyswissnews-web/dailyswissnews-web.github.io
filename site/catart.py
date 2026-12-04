"""Branded category artwork (SVG), used when an article has no licensed photo.

A clear graphic, never a fake photo: gradient in the category colour, a simple white icon and the
category name. Generated at build time, so no binary files in the repository.
"""
from __future__ import annotations

from html import escape

# category -> (colour 1, colour 2, icon paths in a 100x100 box)
ART = {
    "Politik": ("#b3121b", "#5c0a0f",
                '<path d="M20 78h60v6H20zM26 46h8v28h-8zM46 46h8v28h-8zM66 46h8v28h-8zM18 38l32-20 32 20v6H18z"/>'),
    "Wirtschaft": ("#0b5d8c", "#062f4a",
                   '<path d="M14 80h72v5H14z"/><path d="M18 70l18-20 14 12 22-28 10 8V20H62l8 6-20 26-14-12-24 26z"/>'),
    "Verkehr": ("#d6001c", "#7a0010",
                '<path d="M30 14h40a10 10 0 0 1 10 10v40a8 8 0 0 1-8 8H28a8 8 0 0 1-8-8V24a10 10 0 0 1 10-10zm-2 14v18h44V28zm6 32a5 5 0 1 0 0 .1zm32 0a5 5 0 1 0 0 .1zM30 76l-8 10h8l6-8zm40 0l8 10h-8l-6-8z"/>'),
    "Wetter": ("#2b7bd6", "#123c6e",
               '<circle cx="38" cy="38" r="14"/><path d="M34 82a16 16 0 0 1 2-32 20 20 0 0 1 38 4 14 14 0 0 1-2 28z"/>'),
    "Gesellschaft": ("#7b3fa0", "#3a1a4f",
                     '<circle cx="34" cy="36" r="11"/><circle cx="66" cy="36" r="11"/><path d="M14 78a20 20 0 0 1 40 0zM46 78a20 20 0 0 1 40 0z"/>'),
    "Sport": ("#1f8a4c", "#0d4224",
              '<circle cx="50" cy="50" r="32" fill="none" stroke="#fff" stroke-width="6"/><path d="M50 30l14 10-5 17H41l-5-17z"/>'),
    "Region": ("#c46a00", "#5e3200",
               '<path d="M50 12a24 24 0 0 0-24 24c0 18 24 48 24 48s24-30 24-48a24 24 0 0 0-24-24zm0 34a10 10 0 1 1 0-20 10 10 0 0 1 0 20z"/>'),
    "Gesundheit": ("#0a8f8f", "#044848",
                   '<path d="M40 16h20v24h24v20H60v24H40V60H16V40h24z"/>'),
}
# default = the Daily Swiss News logo (mountains + signal arcs), not the Swiss cross (Lana, 4.12.2026)
DEFAULT = ("#d52b1e", "#6b0309", '<g transform="translate(2 6) scale(.88)"><path d="M10 80 37 40 51 58 62 45 89 80z"/><circle cx="67.5" cy="38" r="3.75"/>'
           '<path d="M66 28.5a11 11 0 0 1 11 11M66.5 15a24 24 0 0 1 24 24" fill="none" stroke="#fff" '
           'stroke-width="5.4" stroke-linecap="round"/></g>')


def svg(category: str, slug: str) -> str:
    c1, c2, icon = ART.get(category, DEFAULT)
    name = escape(category.upper())
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1600 900" role="img" aria-label="{escape(category)}">
<defs><linearGradient id="g-{slug}" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{c1}"/><stop offset="1" stop-color="{c2}"/></linearGradient></defs>
<rect width="1600" height="900" fill="url(#g-{slug})"/>
<g fill="#fff" opacity=".08" transform="translate(980 220) scale(7)">{icon}</g>
<g fill="#fff" transform="translate(110 250) scale(2.6)">{icon}</g>
<text x="110" y="660" fill="#fff" font-family="Helvetica,Arial,sans-serif" font-size="96" font-weight="800" letter-spacing="4">{name}</text>
<rect x="110" y="700" width="140" height="12" fill="#fff"/>
<text x="110" y="800" fill="#fff" opacity=".85" font-family="Helvetica,Arial,sans-serif" font-size="44" font-weight="600">Daily Swiss News</text>
</svg>
"""
