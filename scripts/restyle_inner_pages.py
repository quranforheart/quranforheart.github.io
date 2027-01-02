#!/usr/bin/env python3
"""Restyle surah background pages and the poem page to match the homepage."""
import html
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from site_chrome import (  # noqa: E402
    GOATCOUNTER,
    SITE,
    footer_html,
    header_html,
    seo_head,
)

SURAH_LIST_RE = re.compile(
    r'<li><a href="(surah\d+\.html)">(.*?)</a></li>',
    re.S,
)
BODY_RE = re.compile(r"<body>(.*)</body>", re.S | re.I)
TITLE_RE = re.compile(r"<title>(.*?)</title>", re.S | re.I)
DESC_RE = re.compile(
    r'<meta\s+name="description"\s+content="(.*?)"\s*/?>',
    re.S | re.I,
)
GOAT_RE = re.compile(
    r'<script data-goatcounter=.*?</script>',
    re.S | re.I,
)


def read(path):
    with open(os.path.join(ROOT, path), encoding="utf-8") as fh:
        return fh.read()


def write(path, text):
    with open(os.path.join(ROOT, path), "w", encoding="utf-8") as fh:
        fh.write(text)


def jsonld(data):
    payload = json.dumps(data, ensure_ascii=False, indent=2)
    return '  <script type="application/ld+json">\n' + payload + "\n  </script>\n"


def page_shell(title, description, canonical, body, og_type="website", extra_jsonld="", current=""):
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
{seo_head(title, description, canonical, og_type=og_type, extra_jsonld=extra_jsonld)}</head>
<body>
{header_html(current)}
{body}
{footer_html()}
{GOATCOUNTER}
</body>
</html>
"""


def restyle_surahs_full():
    source = read("surahs_full.html")
    items = SURAH_LIST_RE.findall(source)
    if len(items) != 114:
        raise SystemExit(f"Expected 114 surah links, found {len(items)}")

    welcome_match = re.search(
        r"<section>\s*<p>(.*?)</p>\s*</section>",
        source,
        re.S,
    )
    if not welcome_match:
        raise SystemExit("Could not find the welcome paragraph on surahs_full.html")
    welcome = welcome_match.group(1).strip()

    jump = "\n".join(
        f'        <a href="#surah{n}">{n}</a>' for n in range(1, 115)
    )
    lis = []
    item_list = []
    for href, label in items:
        num = int(re.search(r"surah(\d+)\.html", href).group(1))
        text = re.sub(r"\s+", " ", label).strip()
        lis.append(
            f'        <li id="surah{num}"><a href="{href}">{text}</a></li>'
        )
        item_list.append(
            {
                "@type": "ListItem",
                "position": num,
                "name": html.unescape(text),
                "url": f"{SITE}/{href}",
            }
        )

    title = "All Surahs – Quran For Heart"
    description = (
        "Explore the complete list of Surahs in the Quran with summaries, "
        "backgrounds, and easy English translations. Start your journey of "
        "understanding today."
    )
    canonical = SITE + "/surahs_full.html"
    extra = jsonld(
        {
            "@context": "https://schema.org",
            "@type": "CollectionPage",
            "name": title,
            "description": description,
            "url": canonical,
            "isPartOf": {"@type": "WebSite", "name": "Quran For Heart", "url": SITE + "/"},
            "mainEntity": {
                "@type": "ItemList",
                "numberOfItems": 114,
                "itemListElement": item_list,
            },
        }
    )
    body = f"""  <main>
    <section class="page-hero">
      <div class="ornament" aria-hidden="true"><span></span></div>
      <h1>All Surahs – Quran For Heart</h1>
      <p class="lede">{welcome}</p>
    </section>

    <section class="content-section" aria-labelledby="jump-title">
      <div class="card toolbar">
        <div>
          <label class="search-label" for="surah-search">Search surahs</label>
          <input class="search-input" id="surah-search" type="search" placeholder="Search by number or name, e.g. 36 or Ya-Sin" autocomplete="off">
          <p class="search-status" id="search-status" role="status"></p>
        </div>
        <div>
          <h2 id="jump-title">Jump to a surah</h2>
          <div class="jump-grid">
{jump}
          </div>
        </div>
      </div>
    </section>

    <section id="surah-list" class="content-section" aria-labelledby="list-title">
      <h2 id="list-title">Complete Surah List</h2>
      <ul class="surah-list">
{chr(10).join(lis)}
      </ul>
    </section>
  </main>
  <script>
    (function () {{
      var input = document.getElementById('surah-search');
      var status = document.getElementById('search-status');
      var items = Array.prototype.slice.call(document.querySelectorAll('.surah-list li'));
      function filter() {{
        var q = (input.value || '').trim().toLowerCase();
        var shown = 0;
        items.forEach(function (item) {{
          var match = !q || item.textContent.toLowerCase().indexOf(q) !== -1;
          item.classList.toggle('is-hidden', !match);
          if (match) shown += 1;
        }});
        status.textContent = q ? shown + ' of 114 surahs match' : '';
      }}
      input.addEventListener('input', filter);
    }})();
  </script>"""
    write(
        "surahs_full.html",
        page_shell(title, description, canonical, body, extra_jsonld=extra, current="surahs"),
    )


def extract_surah_body(source):
    match = BODY_RE.search(source)
    if not match:
        raise ValueError("missing body")
    body = GOAT_RE.sub("", match.group(1)).strip()
    return body


def restyle_surah_pages():
    for n in range(1, 71):
        path = f"surah{n}.html"
        source = read(path)
        title_match = TITLE_RE.search(source)
        desc_match = DESC_RE.search(source)
        if not title_match or not desc_match:
            raise SystemExit(f"Missing title or description in {path}")
        raw_title = html.unescape(title_match.group(1).strip())
        description = html.unescape(desc_match.group(1).strip())
        title = raw_title if "Quran For Heart" in raw_title else raw_title + " | Quran For Heart"
        inner = extract_surah_body(source)
        prev_link = (
            f'<a href="surah{n - 1}.html">Previous surah</a>' if n > 1 else "<span></span>"
        )
        next_link = (
            f'<a href="surah{n + 1}.html">Next surah</a>' if n < 70 else "<span></span>"
        )
        canonical = f"{SITE}/{path}"
        extra = jsonld(
            {
                "@context": "https://schema.org",
                "@graph": [
                    {
                        "@type": "Article",
                        "headline": raw_title,
                        "description": description,
                        "url": canonical,
                        "inLanguage": "en",
                        "isPartOf": {
                            "@type": "WebSite",
                            "name": "Quran For Heart",
                            "url": SITE + "/",
                        },
                        "publisher": {
                            "@type": "Organization",
                            "name": "Quran For Heart",
                            "url": SITE + "/",
                        },
                    },
                    {
                        "@type": "BreadcrumbList",
                        "itemListElement": [
                            {
                                "@type": "ListItem",
                                "position": 1,
                                "name": "Home",
                                "item": SITE + "/",
                            },
                            {
                                "@type": "ListItem",
                                "position": 2,
                                "name": "Surah Backgrounds",
                                "item": SITE + "/surahs_full.html",
                            },
                            {
                                "@type": "ListItem",
                                "position": 3,
                                "name": raw_title,
                                "item": canonical,
                            },
                        ],
                    },
                ],
            }
        )
        body = f"""  <main>
    <article class="content-section">
      <div class="card surah-article">
{inner}
      </div>
      <nav class="pager" aria-label="Surah navigation">
        {prev_link}
        <a href="surahs_full.html">All surahs</a>
        {next_link}
      </nav>
    </article>
  </main>"""
        write(
            path,
            page_shell(
                title,
                description,
                canonical,
                body,
                og_type="article",
                extra_jsonld=extra,
                current="surahs",
            ),
        )


def restyle_poem():
    source = read("Allah_time_poem.html")
    title = "Allah Sees All Time – Poem | Quran For Heart"
    description = (
        "A heartfelt poem on Allah's timeless knowledge and wisdom, reminding us "
        "to trust His plan through all moments of life."
    )
    canonical = SITE + "/Allah_time_poem.html"
    paragraphs = re.findall(r"<p>(.*?)</p>", source, re.S)
    if len(paragraphs) < 4:
        raise SystemExit("Poem paragraphs missing")
    poem_html = "\n".join(f"      <p>{p.strip()}</p>" for p in paragraphs[:4])
    extra = jsonld(
        {
            "@context": "https://schema.org",
            "@type": "Poem",
            "name": "Allah Sees All Time",
            "description": description,
            "url": canonical,
            "author": {"@type": "Organization", "name": "Quran For Heart"},
            "datePublished": "2025-08-14",
            "publisher": {"@type": "Organization", "name": "Quran For Heart"},
        }
    )
    body = f"""  <main>
    <section class="page-hero">
      <div class="ornament" aria-hidden="true"><span></span></div>
      <h1>Allah Sees All Time</h1>
    </section>
    <article class="content-section">
      <div class="card poem-body">
{poem_html}
      </div>
      <nav class="pager" aria-label="Poem navigation">
        <a href="/">Back to Quran For Heart</a>
      </nav>
    </article>
  </main>"""
    write(
        "Allah_time_poem.html",
        page_shell(
            title,
            description,
            canonical,
            body,
            og_type="article",
            extra_jsonld=extra,
        ),
    )


def main():
    restyle_surahs_full()
    restyle_surah_pages()
    restyle_poem()
    print("Restyled surahs_full.html, surah1.html–surah70.html, and Allah_time_poem.html")


if __name__ == "__main__":
    main()
