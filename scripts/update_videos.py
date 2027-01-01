#!/usr/bin/env python3
"""Update the homepage videos and featured verse from the @quran4heart RSS feed.

Standard library only. Reads the channel feed, rewrites the Latest Videos grid
between the VIDEOS markers, and rewrites the hero between the HERO markers.

The featured video is the most-viewed upload among the latest feed entries
(currently the 15 items YouTube publishes). A video is eligible only when its
verse can be identified from the manual mapping file, the title, or the
description, and when that verse exists in data/verses.json. If none qualify,
the hero falls back to the static verse 13:28.

If the feed cannot be fetched or parsed, the script exits with an error and
leaves index.html untouched.

Usage: python3 scripts/update_videos.py [path/to/index.html]
"""
import html
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET

CHANNEL_ID = "UCNLQpbla9GFwcrNRtngjPng"  # YouTube channel @quran4heart
FEED_URL = "https://www.youtube.com/feeds/videos.xml?channel_id=" + CHANNEL_ID
CHANNEL_URL = "https://www.youtube.com/@quran4heart"
MAX_VIDEOS = 6
# YouTube's public channel RSS currently returns the 15 newest uploads.
# "Recent" means that whole feed window: it is long enough to include a
# breakout short from the past few days, and short enough that an old viral
# upload does not stay pinned forever.
RECENT_FEED_LIMIT = 15
FALLBACK_VERSE = "13:28"
START = "<!-- VIDEOS:START -->"
END = "<!-- VIDEOS:END -->"
HERO_START = "<!-- HERO:START -->"
HERO_END = "<!-- HERO:END -->"

NS = {
    "atom": "http://www.w3.org/2005/Atom",
    "yt": "http://www.youtube.com/xml/schemas/2015",
    "media": "http://search.yahoo.com/mrss/",
}

# Transient YouTube / network failures. Keep retrying long enough to ride out a
# short outage; a 30-second window was not enough for the 503 on 2027-01-01.
FETCH_ATTEMPTS = 6
RETRYABLE_HTTP = {408, 425, 429, 500, 502, 503, 504}

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
INDEX = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "index.html")
VERSES_PATH = os.path.join(ROOT, "data", "verses.json")
MAPPING_PATH = os.path.join(ROOT, "data", "video-verses.json")
OVERRIDE_PATH = os.path.join(ROOT, "data", "hero-override.json")

VERSE_PATTERNS = (
    re.compile(
        r"(?:surah|sura|quran|chapter)?[^\d\n]{0,48}?(\d{1,3})\s*:\s*(\d{1,3})",
        re.I,
    ),
    re.compile(r"chapter\s+(\d{1,3})\s*[,:]?\s*verse\s+(\d{1,3})", re.I),
    re.compile(r"\b(\d{1,3})\s*:\s*(\d{1,3})\b"),
)
FOOTNOTE_RE = re.compile(r"\s*\((?:ف\s*)?\d+\)")
VIDEO_ID_RE = re.compile(r"^[A-Za-z0-9_-]{11}$")
VERSE_KEY_RE = re.compile(r"^(\d{1,3}):(\d{1,3})$")


def _looks_like_feed(data):
    head = data.lstrip()[:200].lower()
    return head.startswith(b"<?xml") or head.startswith(b"<feed")


def fetch_feed_once():
    req = urllib.request.Request(
        FEED_URL,
        headers={"User-Agent": "quranforheart.com video updater"},
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        data = resp.read()
    if not data or not _looks_like_feed(data):
        raise ValueError("YouTube feed did not return XML")
    return data


def parse_feed(data):
    root = ET.fromstring(data)
    videos = []
    for entry in root.findall("atom:entry", NS):
        vid_el = entry.find("yt:videoId", NS)
        title_el = entry.find("atom:title", NS)
        link_el = entry.find("atom:link[@rel='alternate']", NS)
        published_el = entry.find("atom:published", NS)
        desc_el = entry.find("media:group/media:description", NS)
        stats_el = entry.find("media:group/media:community/media:statistics", NS)
        if vid_el is None or not (vid_el.text or "").strip():
            continue
        vid = vid_el.text.strip()
        if not VIDEO_ID_RE.match(vid):
            continue
        title = " ".join((title_el.text or "").split()) if title_el is not None else ""
        if not title:
            title = "Quran For Heart video"
        href = link_el.get("href") if link_el is not None else ""
        if "/shorts/" in (href or ""):
            url = "https://www.youtube.com/shorts/" + vid
        else:
            url = "https://www.youtube.com/watch?v=" + vid
        views = 0
        if stats_el is not None:
            try:
                views = int(stats_el.get("views") or 0)
            except ValueError:
                views = 0
        videos.append(
            {
                "id": vid,
                "title": title,
                "url": url,
                "published": (published_el.text or "") if published_el is not None else "",
                "description": desc_el.text or "" if desc_el is not None else "",
                "views": views,
            }
        )
    return videos


def load_videos():
    last_error = None
    for attempt in range(FETCH_ATTEMPTS):
        try:
            videos = parse_feed(fetch_feed_once())
            if not videos:
                raise ValueError("YouTube feed contained no videos")
            return videos
        except urllib.error.HTTPError as exc:
            last_error = exc
            if exc.code not in RETRYABLE_HTTP:
                break
        except Exception as exc:  # network error, timeout, bad XML, empty feed
            last_error = exc
        if attempt < FETCH_ATTEMPTS - 1:
            delay = min(60, 5 * (2 ** attempt))
            print(
                "YouTube feed failed (%s); retrying in %ss (%d/%d)"
                % (last_error, delay, attempt + 1, FETCH_ATTEMPTS),
                file=sys.stderr,
            )
            time.sleep(delay)
    raise SystemExit("Could not fetch YouTube feed: %s" % last_error)


def load_json(path, default):
    if not os.path.exists(path):
        return default
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def load_catalog():
    data = load_json(VERSES_PATH, None)
    if not data or "verses" not in data or "surahs" not in data:
        raise SystemExit("Missing or invalid %s" % VERSES_PATH)
    return data


def normalize_verse_key(value, catalog):
    if not value:
        return None
    text = str(value).strip()
    match = VERSE_KEY_RE.match(text)
    if not match:
        return None
    key = "%d:%d" % (int(match.group(1)), int(match.group(2)))
    if key not in catalog["verses"]:
        return None
    return key


def verse_from_text(text, catalog):
    if not text:
        return None
    for pattern in VERSE_PATTERNS:
        for match in pattern.finditer(text):
            key = normalize_verse_key("%s:%s" % (match.group(1), match.group(2)), catalog)
            if key:
                return key
    return None


def identify_verse(video, mapping, catalog):
    mapped = mapping.get(video["id"])
    key = normalize_verse_key(mapped, catalog)
    if key:
        return key, "mapping"
    key = verse_from_text(video.get("title"), catalog)
    if key:
        return key, "title"
    key = verse_from_text(video.get("description"), catalog)
    if key:
        return key, "description"
    return None, None


def clean_urdu(text):
    cleaned = FOOTNOTE_RE.sub("", text or "")
    cleaned = cleaned.replace("\xa0", " ")
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    cleaned = re.sub(r"\s+([۔.،,])", r"\1", cleaned)
    return cleaned


def video_by_id(videos, video_id):
    for video in videos:
        if video["id"] == video_id:
            return video
    return None


def choose_feature(videos, mapping, override, catalog):
    recent = videos[:RECENT_FEED_LIMIT]
    pin_video_id = (override.get("pin_video_id") or "").strip()
    pin_verse = normalize_verse_key(override.get("pin_verse"), catalog)

    if pin_video_id:
        if not VIDEO_ID_RE.match(pin_video_id):
            raise SystemExit("pin_video_id is not a valid YouTube video id")
        pinned = video_by_id(recent, pin_video_id) or video_by_id(videos, pin_video_id)
        if pinned is None:
            pinned = {
                "id": pin_video_id,
                "title": "Quran For Heart video",
                "url": "https://www.youtube.com/shorts/" + pin_video_id,
                "published": "",
                "description": "",
                "views": 0,
            }
        verse_key = pin_verse
        source = "pin_verse" if pin_verse else None
        if not verse_key:
            verse_key, source = identify_verse(pinned, mapping, catalog)
        if verse_key:
            return {
                "video": pinned,
                "verse_key": verse_key,
                "reason": "pinned video %s (%s)" % (pin_video_id, source),
            }

    if pin_verse:
        return {
            "video": None,
            "verse_key": pin_verse,
            "reason": "pinned verse %s" % pin_verse,
        }

    ranked = sorted(
        recent,
        key=lambda item: (item.get("views") or 0, item.get("published") or ""),
        reverse=True,
    )
    for video in ranked:
        verse_key, source = identify_verse(video, mapping, catalog)
        if verse_key:
            return {
                "video": video,
                "verse_key": verse_key,
                "reason": (
                    "most-viewed identifiable video among the latest %d feed entries "
                    "(%s views, verse from %s)"
                    % (len(recent), video.get("views") or 0, source)
                ),
            }

    return {
        "video": None,
        "verse_key": FALLBACK_VERSE,
        "reason": "fallback to the static verse %s" % FALLBACK_VERSE,
    }


def render_videos(videos):
    indent = "        "
    if not videos:
        return (
            indent + '<p class="videos-empty">New videos are coming soon. '
            '<a href="' + CHANNEL_URL + '" target="_blank" rel="noopener noreferrer">'
            "Visit our YouTube channel</a>.</p>"
        )
    lines = [indent + '<ul class="video-grid">']
    for v in videos:
        vid = html.escape(v["id"], quote=True)
        title = html.escape(v["title"], quote=True)
        url = html.escape(v["url"], quote=True)
        lines += [
            indent + '  <li class="video-card">',
            indent + '    <a class="video-link" href="' + url + '" data-video-id="' + vid
            + '" target="_blank" rel="noopener noreferrer" aria-label="Play video: ' + title + '">',
            indent + '      <img class="video-thumb" src="https://i.ytimg.com/vi/' + vid
            + '/hqdefault.jpg" alt="" width="480" height="360" loading="lazy" decoding="async">',
            indent + '      <span class="video-play" aria-hidden="true"></span>',
            indent + '      <span class="video-title"><span class="video-title-text">'
            + title + "</span></span>",
            indent + "    </a>",
            indent + "  </li>",
        ]
    lines.append(indent + "</ul>")
    return "\n".join(lines)


def render_hero(feature, catalog):
    verse_key = feature["verse_key"]
    verse = catalog["verses"][verse_key]
    surah_no, ayah_no = verse_key.split(":")
    surah_name = catalog["surahs"][surah_no]
    video = feature.get("video")
    indent = "        "
    lines = [indent + '<div class="hero-feature%s">' % (" has-video" if video else "")]

    if video:
        vid = html.escape(video["id"], quote=True)
        title = html.escape(video["title"], quote=True)
        url = html.escape(video["url"], quote=True)
        lines += [
            indent + '  <figure class="hero-video video-card">',
            indent + '    <a class="video-link" href="' + url + '" data-video-id="' + vid
            + '" target="_blank" rel="noopener noreferrer" aria-label="Play video: ' + title + '">',
            indent + '      <img class="video-thumb" src="https://i.ytimg.com/vi/' + vid
            + '/hqdefault.jpg" alt="" width="480" height="360" decoding="async">',
            indent + '      <span class="video-play" aria-hidden="true"></span>',
            indent + '      <span class="hero-video-caption">Today\'s featured reminder</span>',
            indent + "    </a>",
            indent + "  </figure>",
        ]

    lines += [
        indent + '  <figure class="hero-verse">',
        indent + '    <p class="hero-ar" lang="ar" dir="rtl">'
        + html.escape(verse["ar"], quote=False) + "</p>",
        indent + '    <p class="hero-en" lang="en">'
        + html.escape(verse["en"], quote=False) + "</p>",
        indent + '    <p class="hero-ur" lang="ur" dir="rtl">'
        + html.escape(clean_urdu(verse["ur"]), quote=False) + "</p>",
        indent + "    <figcaption>Surah " + html.escape(surah_name, quote=False)
        + ' <span dir="ltr">' + html.escape(verse_key, quote=False) + "</span></figcaption>",
        indent + '    <p class="hero-credit">English: Talal Itani, The Clear Quran '
        "(Allah edition), reproduced unmodified, "
        '<a href="https://creativecommons.org/licenses/by-nd/4.0/" target="_blank" '
        'rel="noopener noreferrer">CC BY-ND 4.0</a>. '
        "Urdu: Maulana Ashraf Ali Thanwi, Bayan-ul-Quran. "
        'Arabic: Tanzil Project Uthmani text, reproduced verbatim, '
        '<a href="https://tanzil.net" target="_blank" rel="noopener noreferrer">tanzil.net</a>, '
        '<a href="https://creativecommons.org/licenses/by/3.0/" target="_blank" '
        'rel="noopener noreferrer">CC BY 3.0</a>.</p>',
        indent + "  </figure>",
        indent + "</div>",
    ]
    return "\n".join(lines)


def replace_block(page, start_marker, end_marker, block, label):
    if page.count(start_marker) != 1 or page.count(end_marker) != 1:
        raise SystemExit(
            "Expected exactly one %s and one %s marker in the page" % (start_marker, end_marker)
        )
    start = page.index(start_marker) + len(start_marker)
    end = page.index(end_marker)
    if end < start:
        raise SystemExit("%s markers are in the wrong order" % label)
    return page[:start] + "\n" + block + "\n" + "      " + page[end:]


def main():
    with open(INDEX, encoding="utf-8") as f:
        page = f.read()

    catalog = load_catalog()
    mapping_file = load_json(MAPPING_PATH, {"videos": {}})
    mapping = mapping_file.get("videos") or {}
    override = load_json(OVERRIDE_PATH, {})

    videos = load_videos()
    latest = videos[:MAX_VIDEOS]
    feature = choose_feature(videos, mapping, override, catalog)

    updated = replace_block(page, START, END, render_videos(latest), "VIDEOS")
    updated = replace_block(updated, HERO_START, HERO_END, render_hero(feature, catalog), "HERO")

    video = feature.get("video")
    print("Featured verse: %s" % feature["verse_key"])
    if video:
        print("Featured video: %s  %s  (%s views)" % (video["id"], video["title"], video.get("views") or 0))
    else:
        print("Featured video: none")
    print("Selection: %s" % feature["reason"])

    if updated == page:
        print("Homepage videos and featured verse already up to date (%d videos)." % len(latest))
        return
    with open(INDEX, "w", encoding="utf-8") as f:
        f.write(updated)
    print("Updated Latest Videos with %d videos:" % len(latest))
    for v in latest:
        print("  %s  %s" % (v["id"], v["title"]))


if __name__ == "__main__":
    main()
