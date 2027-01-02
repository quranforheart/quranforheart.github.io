"""Shared header, footer, and SEO helpers for inner pages."""

SITE = "https://quranforheart.com"
OG_IMAGE = SITE + "/images/quran-preview-v2.jpg"

SOCIAL_YT = (
    '<svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" '
    'stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" '
    'focusable="false"><rect x="2.5" y="5" width="19" height="14" rx="4"/>'
    '<path d="m10 9 5 3-5 3z"/></svg>'
)
SOCIAL_IG = (
    '<svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" '
    'stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" '
    'focusable="false"><rect x="3" y="3" width="18" height="18" rx="5"/>'
    '<circle cx="12" cy="12" r="4"/><circle cx="17.5" cy="6.5" r=".7" fill="currentColor" stroke="none"/></svg>'
)
SOCIAL_FB = (
    '<svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" '
    'stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" '
    'focusable="false"><path d="M14.5 21v-8h2.7l.4-3.2h-3.1V7.8c0-.9.3-1.5 1.6-1.5h1.6V3.4c-.3 0-1.3-.1-2.4-.1-2.4 0-4 1.4-4 4v2.5H8.5V13h2.8v8"/></svg>'
)

GOATCOUNTER = (
    '<script data-goatcounter="https://quranforheart.goatcounter.com/count" '
    'async src="//gc.zgo.at/count.js"></script>'
)


def header_html(current=""):
    surah_current = ' aria-current="page"' if current == "surahs" else ""
    return f"""  <header class="site-header">
    <div class="header-inner">
    <a class="brand-logo" href="/">
      <img src="images/logo.png" srcset="images/logo.png 512w, images/logo@2x.png 627w" sizes="42px" width="44" height="42" alt="Quran For Heart logo">
    </a>
    <nav>
      <a href="/#videos">Videos</a>
      <a href="/#start-reading">Start Reading</a>
      <a href="/#faq">FAQs</a>
      <a href="surahs_full.html"{surah_current}>Surah Backgrounds</a>
    </nav>
      <div class="social-links header-social">
        <a class="social-link" href="https://www.youtube.com/@quran4heart" target="_blank" rel="noopener noreferrer" aria-label="Quran For Heart on YouTube (opens in a new tab)">{SOCIAL_YT}</a>
        <a class="social-link" href="https://www.instagram.com/quran.4.heart/" target="_blank" rel="noopener noreferrer" aria-label="Quran For Heart on Instagram (opens in a new tab)">{SOCIAL_IG}</a>
        <a class="social-link" href="https://www.facebook.com/quranforheart.com" target="_blank" rel="noopener noreferrer" aria-label="Quran For Heart on Facebook (opens in a new tab)">{SOCIAL_FB}</a>
      </div>
    </div>
  </header>"""


def footer_html():
    return f"""  <footer>
    <div class="social-links footer-social">
        <a class="social-link" href="https://www.youtube.com/@quran4heart" target="_blank" rel="noopener noreferrer" aria-label="Quran For Heart on YouTube (opens in a new tab)">{SOCIAL_YT}<span>YouTube</span></a>
        <a class="social-link" href="https://www.instagram.com/quran.4.heart/" target="_blank" rel="noopener noreferrer" aria-label="Quran For Heart on Instagram (opens in a new tab)">{SOCIAL_IG}<span>Instagram</span></a>
        <a class="social-link" href="https://www.facebook.com/quranforheart.com" target="_blank" rel="noopener noreferrer" aria-label="Quran For Heart on Facebook (opens in a new tab)">{SOCIAL_FB}<span>Facebook</span></a>
    </div>
    <div class="footer-copy">Built with ❤️ • Quran For Heart • <a href="surahs_full.html">Explore All Surahs</a> • <a href="/">Home</a></div>
  </footer>"""


def seo_head(
    title,
    description,
    canonical,
    og_type="website",
    extra_jsonld="",
):
    import html as html_lib

    title_text = html_lib.escape(title, quote=False)
    title_attr = html_lib.escape(title, quote=True)
    desc_attr = html_lib.escape(description, quote=True)
    canon_attr = html_lib.escape(canonical, quote=True)
    return f"""  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>{title_text}</title>
  <meta name="description" content="{desc_attr}">
  <meta name="author" content="Quran For Heart">
  <meta name="robots" content="index, follow">
  <link rel="canonical" href="{canon_attr}" />

  <meta property="og:type" content="{og_type}">
  <meta property="og:site_name" content="Quran For Heart">
  <meta property="og:url" content="{canon_attr}">
  <meta property="og:title" content="{title_attr}">
  <meta property="og:description" content="{desc_attr}">
  <meta property="og:image" content="{OG_IMAGE}">

  <meta name="twitter:card" content="summary_large_image">
  <meta name="twitter:url" content="{canon_attr}">
  <meta name="twitter:title" content="{title_attr}">
  <meta name="twitter:description" content="{desc_attr}">
  <meta name="twitter:image" content="{OG_IMAGE}">

  <link rel="icon" href="favicon.ico" type="image/x-icon" sizes="16x16 32x32 48x48">
  <link rel="apple-touch-icon" sizes="180x180" href="apple-touch-icon.png">

  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Cormorant+Garamond:ital,wght@0,500;0,600;1,500&amp;family=Inter:wght@400;500;600&amp;display=swap">
  <link rel="stylesheet" href="css/inner.css">
{extra_jsonld}"""
