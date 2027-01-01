#!/usr/bin/env python3
"""Update the "Latest Videos" grid in index.html from the @quran4heart YouTube RSS feed.

Standard library only. Reads the channel feed, takes the newest uploads and
rewrites the HTML between the <!-- VIDEOS:START --> and <!-- VIDEOS:END -->
markers in index.html. If the feed cannot be fetched or parsed, the script
exits with an error and leaves index.html untouched.

Usage: python3 scripts/update_videos.py [path/to/index.html]
"""
import html
import os
import sys
import time
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET

CHANNEL_ID = "UCNLQpbla9GFwcrNRtngjPng"  # YouTube channel @quran4heart
FEED_URL = "https://www.youtube.com/feeds/videos.xml?channel_id=" + CHANNEL_ID
CHANNEL_URL = "https://www.youtube.com/@quran4heart"
MAX_VIDEOS = 6
START = "<!-- VIDEOS:START -->"
END = "<!-- VIDEOS:END -->"

NS = {
    "atom": "http://www.w3.org/2005/Atom",
    "yt": "http://www.youtube.com/xml/schemas/2015",
}

# Transient YouTube / network failures. Keep retrying long enough to ride out a
# short outage; a 30-second window was not enough for the 503 on 2027-01-01.
FETCH_ATTEMPTS = 6
RETRYABLE_HTTP = {408, 425, 429, 500, 502, 503, 504}

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
INDEX = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "index.html")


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
        if vid_el is None or not (vid_el.text or "").strip():
            continue
        vid = vid_el.text.strip()
        if not all(c.isalnum() or c in "-_" for c in vid):
            continue
        title = " ".join((title_el.text or "").split()) if title_el is not None else ""
        if not title:
            title = "Quran For Heart video"
        href = link_el.get("href") if link_el is not None else ""
        if "/shorts/" in (href or ""):
            url = "https://www.youtube.com/shorts/" + vid
        else:
            url = "https://www.youtube.com/watch?v=" + vid
        videos.append({"id": vid, "title": title, "url": url})
    return videos[:MAX_VIDEOS]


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


def render(videos):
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
            indent + '      <span class="video-title">' + title + "</span>",
            indent + "    </a>",
            indent + "  </li>",
        ]
    lines.append(indent + "</ul>")
    return "\n".join(lines)


def main():
    with open(INDEX, encoding="utf-8") as f:
        page = f.read()
    if page.count(START) != 1 or page.count(END) != 1:
        raise SystemExit("Expected exactly one %s and one %s marker in %s" % (START, END, INDEX))
    start = page.index(START) + len(START)
    end = page.index(END)
    if end < start:
        raise SystemExit("VIDEOS markers are in the wrong order")

    videos = load_videos()
    block = "\n" + render(videos) + "\n" + "      "
    updated = page[:start] + block + page[end:]

    if updated == page:
        print("Latest Videos already up to date (%d videos)." % len(videos))
        return
    with open(INDEX, "w", encoding="utf-8") as f:
        f.write(updated)
    print("Updated Latest Videos with %d videos:" % len(videos))
    for v in videos:
        print("  %s  %s" % (v["id"], v["title"]))


if __name__ == "__main__":
    main()
