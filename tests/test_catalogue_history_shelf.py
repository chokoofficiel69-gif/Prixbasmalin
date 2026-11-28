import json
import re
import unittest
from pathlib import Path

CATALOGUE = Path(__file__).resolve().parents[1] / "catalogue.html"
ROOT = Path(__file__).resolve().parents[1]


class CatalogueHistoryShelfTests(unittest.TestCase):
    def test_history_shelf_is_separate_and_hidden_until_data_loads(self):
        source = CATALOGUE.read_text(encoding="utf-8")
        self.assertIn('id="pmHistoryComparisonShelf"', source)
        self.assertIn('aria-labelledby="pmHistoryComparisonTitle" hidden', source)
        self.assertIn('id="pmHistoryComparisonProducts"', source)
        self.assertIn('shelf.hidden=false;', source)

    def test_shelf_reads_existing_history_snapshot_not_live_feed(self):
        source = CATALOGUE.read_text(encoding="utf-8")
        self.assertIn('fetch("/data/home-deals.json",{cache:"no-cache"})', source)
        self.assertIn('product.price_kind==="historical"', source)
        self.assertIn('product.min_price_eur', source)
        self.assertIn('product.offer_count', source)
        self.assertIn('product.last_date', source)

    def test_cards_link_to_validated_internal_history_slugs(self):
        source = CATALOGUE.read_text(encoding="utf-8")
        self.assertIn('/prix/"+product.id+".html', source)
        self.assertIn('/^[a-z0-9-]+$/.test(String(product.id||""))', source)

    def test_cards_label_values_as_historical_and_dated(self):
        source = CATALOGUE.read_text(encoding="utf-8")
        self.assertIn('tag.textContent="Relevés historiques"', source)
        self.assertIn('date.textContent="Dernier relevé : "+dateLabel(product.last_date)', source)
        self.assertIn('note.textContent="Consulter les relevés ↗"', source)

    def test_history_cards_are_compact_and_horizontal(self):
        source = CATALOGUE.read_text(encoding="utf-8")
        self.assertIn('.pm-history-rail{display:flex;flex-flow:row nowrap;', source)
        self.assertIn('overflow-x:auto', source)
        self.assertIn('scroll-snap-type:x mandatory', source)
        self.assertIn('.pm-history-card{display:flex;flex:0 0 220px;', source)

    def test_real_snapshot_products_have_existing_detail_pages(self):
        feed = json.loads((ROOT / "data" / "home-deals.json").read_text(encoding="utf-8"))
        products = feed.get("top")
        self.assertIsInstance(products, list)
        self.assertTrue(products)
        for product in products:
            slug = product.get("id", "")
            self.assertRegex(slug, r"^[a-z0-9-]+$")
            self.assertTrue((ROOT / "prix" / f"{slug}.html").exists(), slug)
            self.assertGreater(int(product.get("offer_count", 0)), 1)

    def test_all_history_link_is_visible(self):
        source = CATALOGUE.read_text(encoding="utf-8")
        self.assertIn('class="pm-history-all" href="/prix/"', source)


if __name__ == "__main__":
    unittest.main()
