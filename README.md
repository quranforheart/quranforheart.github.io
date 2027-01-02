# Quran For Heart

Homepage for [quranforheart.com](https://quranforheart.com).

## Automatic homepage updates

A scheduled GitHub Action runs `scripts/update_videos.py` every 6 hours. It reads the public YouTube RSS feed for channel `UCNLQpbla9GFwcrNRtngjPng` and updates two parts of `index.html`:

- **Latest Videos** — the six newest uploads
- **Hero** — the most-viewed recent upload, with that video’s verse in Arabic, English, and Urdu

YouTube’s public feed currently lists the 15 newest uploads and includes view counts. “Recent” means that 15-video window. The updater features the highest-viewed video in that window whose verse can be identified.

A verse is identified in this order:

1. `data/video-verses.json`, a manual mapping of video id to verse
2. The video title, for example `Surah At-Tin 95:6`
3. The video description, which often includes the reference when the title is only a date

If no recent video has an identifiable verse, the hero falls back to Surah Ar-Ra’d 13:28.

## Pin or override the featured verse

Edit `data/hero-override.json`:

- `pin_video_id`: feature a specific YouTube video id
- `pin_verse`: force a verse such as `13:28`

Leave both fields empty to return to automatic selection. If a title does not include the verse, add the video id to `data/video-verses.json`.

Then run the workflow **Update Latest Videos** from the Actions tab, or wait for the next scheduled run.

## Translation sources

- English: Talal Itani, The Clear Quran (Allah edition), CC BY-ND 4.0, reproduced unmodified
- Urdu: Maulana Ashraf Ali Thanwi, Bayan-ul-Quran, public domain
- Arabic: Tanzil Project Uthmani text, CC BY 3.0, reproduced verbatim, with a link to https://tanzil.net

The verse texts are stored in `data/verses.json`. See `data/sources/README.md` for provenance.

## Sitemap

`scripts/generate_sitemap.py` writes `sitemap.xml` for the public pages: the homepage, the surah list, surah summaries 1–70, and the poem page. Each `<lastmod>` is the latest git commit date for that file.

The sitemap is regenerated:

- on every push to `main` (`.github/workflows/update-sitemap.yml`)
- when the Latest Videos workflow updates the homepage

`robots.txt` allows all crawlers and points to `https://quranforheart.com/sitemap.xml`.
