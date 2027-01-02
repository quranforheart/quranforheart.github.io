#!/usr/bin/env python3
"""Write sitemap.xml for every public HTML page on quranforheart.com.

lastmod is the latest git commit date for that file (YYYY-MM-DD). If the file
has uncommitted changes, today's UTC date is used so a local run stays current.
"""
from __future__ import annotations

import datetime as dt
import os
import subprocess
import sys
import xml.etree.ElementTree as ET

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = "https://quranforheart.com"
NS = "http://www.sitemaps.org/schemas/sitemap/0.9"
OUTPUT = os.path.join(ROOT, "sitemap.xml")

# Intended public pages. Backup drafts, numbered homepage copies, and the
# leftover surah-list fragment are served by GitHub Pages but are not part of
# the public site map.
PUBLIC_PAGES = [
    ("index.html", SITE + "/"),
    ("surahs_full.html", SITE + "/surahs_full.html"),
    ("Allah_time_poem.html", SITE + "/Allah_time_poem.html"),
] + [(f"surah{n}.html", f"{SITE}/surah{n}.html") for n in range(1, 71)]


def git(*args):
    result = subprocess.run(
        ["git", *args],
        cwd=ROOT,
        check=False,
        capture_output=True,
        text=True,
    )
    return result.stdout.strip()


def lastmod_for(path):
    dirty = git("status", "--porcelain", "--", path)
    if dirty:
        return dt.datetime.now(dt.timezone.utc).date().isoformat()
    date = git("log", "-1", "--format=%cs", "--", path)
    if date:
        return date
    full = os.path.join(ROOT, path)
    stamp = dt.datetime.fromtimestamp(os.path.getmtime(full), dt.timezone.utc)
    return stamp.date().isoformat()


def build_sitemap():
    ET.register_namespace("", NS)
    urlset = ET.Element("{%s}urlset" % NS)
    missing = []
    for filename, loc in PUBLIC_PAGES:
        full = os.path.join(ROOT, filename)
        if not os.path.isfile(full):
            missing.append(filename)
            continue
        url = ET.SubElement(urlset, "{%s}url" % NS)
        ET.SubElement(url, "{%s}loc" % NS).text = loc
        ET.SubElement(url, "{%s}lastmod" % NS).text = lastmod_for(filename)
    if missing:
        raise SystemExit("Missing public pages: " + ", ".join(missing))
    tree = ET.ElementTree(urlset)
    ET.indent(tree, space="  ")
    return tree


def main():
    tree = build_sitemap()
    tree.write(OUTPUT, encoding="UTF-8", xml_declaration=True)
    # ElementTree writes the declaration without a trailing newline after it
    # in some versions; keep a POSIX newline at EOF.
    with open(OUTPUT, "rb") as fh:
        data = fh.read()
    if not data.endswith(b"\n"):
        with open(OUTPUT, "ab") as fh:
            fh.write(b"\n")
    print(f"Wrote {OUTPUT} with {len(PUBLIC_PAGES)} URLs")


if __name__ == "__main__":
    sys.exit(main())
