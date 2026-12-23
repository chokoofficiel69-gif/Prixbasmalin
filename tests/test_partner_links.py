"""Fiches prix : liens partenaires rémunérés d'abord, plus aucun renvoi vers Google."""
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import build_seo_pages as b  # noqa: E402

SHEETS = json.loads(b.SHEETS.read_text(encoding="utf-8"))["products"]


class PartnerLinksTests(unittest.TestCase):
    def test_no_google_search_link(self):
        for page in (ROOT / "prix").glob("*.html"):
            self.assertNotIn("google.com/search", page.read_text(encoding="utf-8"), page.name)

    def test_topbiz_ids_exist_and_partner_comes_first(self):
        ids = {p["id"] for p in SHEETS}
        self.assertLessEqual(set(b.TOPBIZ_SEARCHES) | set(b.TOPBIZ_GTINS), ids)
        for p in SHEETS:
            rows = b.shop_links(p)
            self.assertTrue(rows, p["id"])
            if b.topbiz_link(p):
                self.assertEqual(rows[0][0], "topbizfr")
                self.assertTrue(rows[0][3])

    def test_topbiz_disappears_if_programme_is_left(self):
        old, b.TOPBIZ_JOINED = b.TOPBIZ_JOINED, False
        try:
            self.assertFalse(any(b.topbiz_link(p) for p in SHEETS))
        finally:
            b.TOPBIZ_JOINED = old


if __name__ == "__main__":
    unittest.main()
