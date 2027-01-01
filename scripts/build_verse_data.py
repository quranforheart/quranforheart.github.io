#!/usr/bin/env python3
"""Build data/verses.json from the bundled source texts.

English is copied unmodified from Talal Itani's ClearQuran Allah edition.
Arabic is copied unmodified from the Tanzil Uthmani text.
Urdu is Maulana Ashraf Ali Thanwi's Bayan-ul-Quran, fetched once from the
same IslamOne / eQuran Library source the channel cites, then stored in the
repo so the site update never scrapes at runtime.

Usage:
  python3 scripts/build_verse_data.py
  python3 scripts/build_verse_data.py --refresh-urdu
"""
import argparse
import json
import os
import time
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SOURCES = os.path.join(ROOT, "data", "sources")
CLEARQURAN = os.path.join(SOURCES, "clearquran-allah-edition.txt")
TANZIL = os.path.join(SOURCES, "quran-uthmani-tanzil.txt")
URDU_CACHE = os.path.join(SOURCES, "bayanulquran-thanvi.json")
OUT = os.path.join(ROOT, "data", "verses.json")

URDU_API = (
    "https://api.islamone.app/v1/tafseers/bayanulquranthanvi/"
    "surahs/{surah}/ayahs?from_ayah=1&to_ayah={n}"
)

SURAHS = [
    "Al-Fatihah", "Al-Baqarah", "Aal-e-Imran", "An-Nisa", "Al-Ma'idah",
    "Al-An'am", "Al-A'raf", "Al-Anfal", "At-Tawbah", "Yunus",
    "Hud", "Yusuf", "Ar-Ra'd", "Ibrahim", "Al-Hijr",
    "An-Nahl", "Al-Isra", "Al-Kahf", "Maryam", "Ta-Ha",
    "Al-Anbiya", "Al-Hajj", "Al-Mu'minun", "An-Nur", "Al-Furqan",
    "Ash-Shu'ara", "An-Naml", "Al-Qasas", "Al-Ankabut", "Ar-Rum",
    "Luqman", "As-Sajdah", "Al-Ahzab", "Saba", "Fatir",
    "Ya-Sin", "As-Saffat", "Sad", "Az-Zumar", "Ghafir",
    "Fussilat", "Ash-Shura", "Az-Zukhruf", "Ad-Dukhan", "Al-Jathiyah",
    "Al-Ahqaf", "Muhammad", "Al-Fath", "Al-Hujurat", "Qaf",
    "Adh-Dhariyat", "At-Tur", "An-Najm", "Al-Qamar", "Ar-Rahman",
    "Al-Waqi'ah", "Al-Hadid", "Al-Mujadila", "Al-Hashr", "Al-Mumtahanah",
    "As-Saff", "Al-Jumu'ah", "Al-Munafiqun", "At-Taghabun", "At-Talaq",
    "At-Tahrim", "Al-Mulk", "Al-Qalam", "Al-Haqqah", "Al-Ma'arij",
    "Nuh", "Al-Jinn", "Al-Muzzammil", "Al-Muddaththir", "Al-Qiyamah",
    "Al-Insan", "Al-Mursalat", "An-Naba", "An-Nazi'at", "Abasa",
    "At-Takwir", "Al-Infitar", "Al-Mutaffifin", "Al-Inshiqaq", "Al-Buruj",
    "At-Tariq", "Al-A'la", "Al-Ghashiyah", "Al-Fajr", "Al-Balad",
    "Ash-Shams", "Al-Layl", "Ad-Duha", "Ash-Sharh", "At-Tin",
    "Al-Alaq", "Al-Qadr", "Al-Bayyinah", "Az-Zalzalah", "Al-Adiyat",
    "Al-Qari'ah", "At-Takathur", "Al-Asr", "Al-Humazah", "Al-Fil",
    "Quraysh", "Al-Ma'un", "Al-Kawthar", "Al-Kafirun", "An-Nasr",
    "Al-Masad", "Al-Ikhlas", "Al-Falaq", "An-Nas",
]


def parse_pipe_file(path):
    verses = {}
    with open(path, encoding="utf-8") as f:
        for raw in f:
            line = raw.strip()
            if not line or line.startswith("#") or "|" not in line:
                continue
            surah, ayah, text = line.split("|", 2)
            if not (surah.isdigit() and ayah.isdigit()):
                continue
            verses[(int(surah), int(ayah))] = text
    return verses


def ayah_counts(verses):
    counts = {}
    for surah, ayah in verses:
        counts[surah] = max(counts.get(surah, 0), ayah)
    return counts


def fetch_urdu(counts):
    rows = []
    for surah in range(1, 115):
        n = counts[surah]
        url = URDU_API.format(surah=surah, n=n)
        last_error = None
        data = None
        for attempt in range(5):
            try:
                req = urllib.request.Request(
                    url,
                    headers={
                        "User-Agent": "quranforheart.com verse bundler",
                        "Accept": "application/json",
                    },
                )
                with urllib.request.urlopen(req, timeout=60) as resp:
                    data = json.load(resp)
                if not isinstance(data, list) or len(data) != n:
                    raise ValueError(
                        "surah %d: expected %d ayahs, got %s"
                        % (surah, n, len(data) if isinstance(data, list) else type(data))
                    )
                break
            except Exception as exc:
                last_error = exc
                time.sleep(1.5 * (attempt + 1))
        if data is None:
            raise SystemExit("Could not fetch Urdu surah %d: %s" % (surah, last_error))
        rows.extend(data)
        time.sleep(0.12)
        print("fetched Urdu surah %d (%d ayahs)" % (surah, n))
    return rows


def load_urdu(counts, refresh):
    if refresh or not os.path.exists(URDU_CACHE):
        rows = fetch_urdu(counts)
        with open(URDU_CACHE, "w", encoding="utf-8") as f:
            json.dump(rows, f, ensure_ascii=False, indent=0)
            f.write("\n")
    with open(URDU_CACHE, encoding="utf-8") as f:
        rows = json.load(f)
    urdu = {}
    for row in rows:
        urdu[(int(row["surah"]), int(row["ayah"]))] = row["translation"]
    return urdu


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--refresh-urdu",
        action="store_true",
        help="Re-download Thanvi Urdu text from api.islamone.app",
    )
    args = parser.parse_args()

    english = parse_pipe_file(CLEARQURAN)
    arabic = parse_pipe_file(TANZIL)
    if len(english) != 6236 or len(arabic) != 6236:
        raise SystemExit(
            "Expected 6236 verses, got English %d and Arabic %d"
            % (len(english), len(arabic))
        )
    counts = ayah_counts(english)
    urdu = load_urdu(counts, args.refresh_urdu)
    if len(urdu) != 6236:
        raise SystemExit("Expected 6236 Urdu verses, got %d" % len(urdu))

    verses = {}
    for key in sorted(english, key=lambda item: (item[0], item[1])):
        if key not in arabic or key not in urdu:
            raise SystemExit("Missing translation for %d:%d" % key)
        verses["%d:%d" % key] = {
            "ar": arabic[key],
            "en": english[key],
            "ur": urdu[key],
        }

    payload = {
        "surahs": {str(i): name for i, name in enumerate(SURAHS, 1)},
        "verses": verses,
    }
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, separators=(",", ":"))
        f.write("\n")
    print("Wrote %s (%d verses)" % (OUT, len(verses)))


if __name__ == "__main__":
    main()
