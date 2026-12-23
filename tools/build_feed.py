"""Erzeugt feed.xml (RSS 2.0) aus dem Liveticker in index.html.

Aufruf im Repo-Ordner:  python tools/build_feed.py
Nach jedem Ticker-Update ausführen und feed.xml mit committen.
"""
import hashlib, html, re
from email.utils import format_datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SITE = "https://leonida-news.de/"
YEAR = 2026
MAX_ITEMS = 40
MONTHS = {m: i for i, m in enumerate(
    "Januar Februar März April Mai Juni Juli August September Oktober November Dezember".split(), 1)}

src = (ROOT / "index.html").read_text(encoding="utf-8")
a, b = src.index('id="live"'), src.index('<aside class="side">')
live = src[a:b]

# Jede Ticker-Meldung bekommt eine feste Adresse (#m-JJMMTT-HHMM, bei gleicher Minute -2, -3 ...).
# Vorhandene IDs bleiben unverändert, damit geteilte Links gültig bleiben.
used = set(re.findall(r'<li[^>]*\bid="(m-[^"]+)"', live))
def add_ids(live):
    out, pos, day = [], 0, None
    for m in re.finditer(r"<li([^>]*)>(.*?)</li>", live, flags=re.S):
        attrs, body = m.groups()
        if 'class="day"' in attrs:
            d = re.search(r"(\d{1,2})\.\s*(\w+)", re.sub(r"<[^>]+>", "", body))
            day = (int(d.group(1)), MONTHS[d.group(2)])
            continue
        t = re.search(r"<time>(\d{1,2}):(\d{2})</time>", body)
        if not t or not day or "id=" in attrs:
            continue
        base = f"m-{YEAR % 100:02d}{day[1]:02d}{day[0]:02d}-{int(t.group(1)):02d}{t.group(2)}"
        nid, k = base, 2
        while nid in used:
            nid, k = f"{base}-{k}", k + 1
        used.add(nid)
        out += [live[pos:m.start()], f'<li id="{nid}"{attrs}>']
        pos = m.start() + len(f"<li{attrs}>")
    return "".join(out) + live[pos:]
live = add_ids(live)
if live != src[a:b]:
    src = src[:a] + live + src[b:]
    (ROOT / "index.html").write_text(src, encoding="utf-8", newline="")

# Eigene Seite pro Meldung (n/<id>.html) und Sitemap mit allen Seiten
import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_pages import build as build_pages
from zeit import MESZ, ortszeit
pages = build_pages()

def text(s):
    s = re.sub(r"<s>.*?</s>", "", s, flags=re.S)  # gestrichene Meldungen nicht in den Feed-Text
    s = re.sub(r"<[^>]+>", " ", s)
    return re.sub(r"\s+", " ", html.unescape(s)).strip()

items, day = [], None
for li in re.finditer(r"<li([^>]*)>(.*?)</li>", live, flags=re.S):
    attrs, body = li.groups()
    if 'class="day"' in attrs:
        m = re.search(r"(\d{1,2})\.\s*(\w+)", text(body))
        day = (int(m.group(1)), MONTHS[m.group(2)])
        continue
    t = re.search(r"<time>(\d{1,2}):(\d{2})</time>", body)
    if not t or not day:
        continue
    div = re.search(r"<div>(.*)</div>", body, flags=re.S).group(1)
    tag = re.search(r'class="tag[^"]*">([^<]+)<', div)
    bold = re.search(r"<b>(.*?)</b>", div, flags=re.S)
    div = re.sub(r'<span class="srcs">.*?</span>|<a class="tpic".*?</a>', "", div, flags=re.S)  # Quellen-Zeile und Bild nicht in den Feed-Text
    full = text(re.sub(r'<span class="tag[^"]*">[^<]+</span>', "", div))
    full = re.sub(r"\s+(Mehr|Ansehen|Quelle)$", "", full)
    title = text(bold.group(1)).rstrip(":.") if bold else (full[:90] + ("…" if len(full) > 90 else ""))
    if tag:
        title = f"[{tag.group(1)}] {title}"
    when = ortszeit(YEAR, day[1], day[0], int(t.group(1)), int(t.group(2)))
    # Die Kennung rechnet absichtlich immer mit +02:00 (wie bis 23.12.2026). Ändert sie sich, postet autopost.py alte Meldungen erneut.
    guid = hashlib.sha1(f"{when.replace(tzinfo=MESZ).isoformat()}|{full}".encode()).hexdigest()[:16]
    lid = re.search(r'\bid="([^"]+)"', attrs)
    items.append((when, title, full, guid, lid.group(1) if lid else "live"))

items = items[:MAX_ITEMS]
esc = lambda s: html.escape(s, quote=False)
out = [
    '<?xml version="1.0" encoding="utf-8"?>',
    '<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom">',
    "<channel>",
    "<title>GTA 6 Infoboard | Leonida News Network</title>",
    f"<link>{SITE}</link>",
    f'<atom:link href="{SITE}feed.xml" rel="self" type="application/rss+xml"/>',
    "<description>Liveticker zu GTA 6, jede Meldung mit Quellenstempel: offiziell, berichtet, Gerücht oder Leak.</description>",
    "<language>de-de</language>",
    f"<lastBuildDate>{format_datetime(items[0][0])}</lastBuildDate>",
]
for when, title, full, guid, lid in items:
    out += [
        "<item>",
        f"<title>{esc(title)}</title>",
        f"<link>{SITE}n/{lid}.html</link>" if (ROOT / "n" / f"{lid}.html").exists() else f"<link>{SITE}#{lid}</link>",
        f'<guid isPermaLink="false">lnn-{guid}</guid>',
        f"<pubDate>{format_datetime(when)}</pubDate>",
        f"<description>{esc(full)}</description>",
        "</item>",
    ]
out += ["</channel>", "</rss>", ""]
(ROOT / "feed.xml").write_text("\n".join(out), encoding="utf-8", newline="\n")

print(f"feed.xml: {len(items)} Meldungen, neueste {items[0][0]:%d.%m. %H:%M} · {len(pages)} Meldungsseiten")
