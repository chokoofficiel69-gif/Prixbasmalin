"""Page Voyage : prix datés du flux, liens affiliés, aucun lien si le programme n'est plus accepté."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import build_travel_page as tp  # noqa: E402

LINK = "https://www.awin1.com/cread.php?awinmid=107814&awinaffid=3137386&ued=x"


def product(name, price, image="https://cdn.shopify.com/a/hero-algeria-1536.webp?width=1200"):
    return {"merchant": "Simbye", "name": name, "priceValue": price, "image": image, "availability": "in_stock", "sourceUrl": LINK}


FEED = {"fetched_at": "2026-12-27T11:00:00Z", "products": [
    product("Simbye Algeria 10GB 30Days eSIM", 11.95), product("Simbye Algeria 1GB 7Days eSIM", 2.95)]}


class TravelPageTests(unittest.TestCase):
    def test_lowest_dated_price_and_affiliate_rel(self):
        page = tp.build(FEED, {tp.SIMBYE, tp.GOCITY}, [])
        self.assertIn("dès " + tp.seo.euro(2.95), page)
        self.assertIn("1 Go, 7 jours", page)
        self.assertIn("à confirmer", page)
        self.assertIn('rel="sponsored nofollow noopener"', page)
        self.assertIn("gocity.com%2Ffr%2Fparis", page)

    def test_programme_left_is_not_linked(self):
        self.assertIsNone(tp.build(FEED, {tp.GOCITY}, []))
        self.assertNotIn("gocity.com%2F", tp.build(FEED, {tp.SIMBYE}, []))

    def test_published_page_is_linked_from_home(self):
        self.assertIn('href="/voyage.html"', (ROOT / "index.html").read_text(encoding="utf-8"))
        self.assertIn("Où partez-vous", (ROOT / "voyage.html").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
