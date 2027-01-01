#!/usr/bin/env python3
"""Unit tests for verse identification and featured-video selection."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import update_videos as uv


CATALOG = {
    "surahs": {"13": "Ar-Ra'd", "42": "Ash-Shura", "95": "At-Tin"},
    "verses": {
        "13:28": {"ar": "a", "en": "e", "ur": "u"},
        "42:19": {"ar": "a", "en": "e", "ur": "u"},
        "95:6": {"ar": "a", "en": "e", "ur": "u"},
        "2:186": {"ar": "a", "en": "e", "ur": "u"},
    },
}


def video(vid, title, views, description="", published="2027-01-01"):
    return {
        "id": vid,
        "title": title,
        "url": "https://www.youtube.com/shorts/" + vid,
        "published": published,
        "description": description,
        "views": views,
    }


class HeroUpdateTests(unittest.TestCase):
    def test_title_reference(self):
        key, source = uv.identify_verse(
            video("aaaaaaaaaaa", "Surah At-Tin 95:6 — Never Tire", 10),
            {},
            CATALOG,
        )
        self.assertEqual(key, "95:6")
        self.assertEqual(source, "title")

    def test_description_reference_when_title_is_a_date(self):
        key, source = uv.identify_verse(
            video(
                "bbbbbbbbbbb",
                "December 31, 2026",
                10,
                "Surah Al-Baqarah 2:186 #Shorts",
            ),
            {},
            CATALOG,
        )
        self.assertEqual(key, "2:186")
        self.assertEqual(source, "description")

    def test_mapping_overrides_title(self):
        key, source = uv.identify_verse(
            video("ccccccccccc", "Surah At-Tin 95:6", 10),
            {"ccccccccccc": "42:19"},
            CATALOG,
        )
        self.assertEqual(key, "42:19")
        self.assertEqual(source, "mapping")

    def test_picks_highest_views_among_identifiable(self):
        videos = [
            video("ddddddddddd", "December 28, 2026", 5000),
            video("eeeeeeeeeee", "Surah At-Tin 95:6", 1007),
            video("fffffffffff", "Surah Al-Baqarah 2:186", 179),
        ]
        feature = uv.choose_feature(videos, {}, {}, CATALOG)
        self.assertEqual(feature["video"]["id"], "eeeeeeeeeee")
        self.assertEqual(feature["verse_key"], "95:6")

    def test_mapping_makes_top_video_eligible(self):
        videos = [
            video("ggggggggggg", "December 28, 2026", 1178),
            video("hhhhhhhhhhh", "Surah At-Tin 95:6", 1007),
        ]
        feature = uv.choose_feature(videos, {"ggggggggggg": "42:19"}, {}, CATALOG)
        self.assertEqual(feature["video"]["id"], "ggggggggggg")
        self.assertEqual(feature["verse_key"], "42:19")

    def test_pin_verse_without_video(self):
        videos = [video("iiiiiiiiiii", "Surah At-Tin 95:6", 1007)]
        feature = uv.choose_feature(videos, {}, {"pin_verse": "13:28"}, CATALOG)
        self.assertIsNone(feature["video"])
        self.assertEqual(feature["verse_key"], "13:28")

    def test_fallback_when_nothing_identifiable(self):
        videos = [video("jjjjjjjjjjj", "December 28, 2026", 1178)]
        feature = uv.choose_feature(videos, {}, {}, CATALOG)
        self.assertIsNone(feature["video"])
        self.assertEqual(feature["verse_key"], "13:28")

    def test_clean_urdu_strips_footnote_markers(self):
        text = "الم (1) (ف 1)"
        self.assertEqual(uv.clean_urdu(text), "الم")


if __name__ == "__main__":
    unittest.main()
