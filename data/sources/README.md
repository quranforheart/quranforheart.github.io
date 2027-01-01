# Verse source texts

These files are bundled so the homepage update can look up a verse without
calling a translation website at runtime.

## English — The Clear Quran, Allah edition

- Translator: Talal Itani
- File: `clearquran-allah-edition.txt`
- Source: https://d.clearquran.com/text/clearquran-txt-allah-edition.zip
- License: CC BY-ND 4.0 (https://creativecommons.org/licenses/by-nd/4.0/)
- The verse text is reproduced unmodified. Credit is shown under the homepage verse.

## Urdu — Bayan-ul-Quran

- Translator: Maulana Ashraf Ali Thanwi
- File: `bayanulquran-thanvi.json`
- Source cited by the channel: https://equranlibrary.com/tafseer/bayanulquranthanvi/
- The same text is available from IslamOne, which serves eQuran Library.
- License: public domain (the translator died in 1943)

## Arabic — Tanzil Uthmani text

- File: `quran-uthmani-tanzil.txt`
- Source: https://tanzil.net
- License: Creative Commons Attribution 3.0
- The Arabic text is reproduced verbatim, including the Tanzil copyright notice in the source file.

Rebuild `data/verses.json` after replacing a source file:

```
python3 scripts/build_verse_data.py
```

To refresh the Urdu cache from IslamOne:

```
python3 scripts/build_verse_data.py --refresh-urdu
```
