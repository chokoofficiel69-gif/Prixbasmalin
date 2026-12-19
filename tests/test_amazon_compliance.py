"""Conformité Amazon Partenaires (mail du 14/12/2026, compte prixbasmalin2-21) :
aucun prix Amazon stocké au-delà de 24 h, aucune fonction de suivi ou d'alerte de prix."""
import json
import re
import unittest
from html import unescape
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def visible_text(path):
    s = path.read_text(encoding="utf-8")
    s = re.sub(r"<script.*?</script>|<style.*?</style>", " ", s, flags=re.S)
    return re.sub(r"\s+", " ", unescape(re.sub(r"<[^>]+>", " ", s)))


class AmazonComplianceTests(unittest.TestCase):
    def test_no_amazon_price_is_stored(self):
        prices = json.loads((ROOT / "data" / "prixtracker-prices.json").read_text(encoding="utf-8"))
        self.assertFalse([o for o in prices["offers"] if "amazon" in o["merchant"].lower()])
        best = json.loads((ROOT / "data" / "prixtracker-best-daily.json").read_text(encoding="utf-8"))
        self.assertFalse([r for r in best["records"] if "amazon" in r["lowest_observed_merchant"].lower()])
        sheets = json.loads((ROOT / "data" / "fiches-produits.json").read_text(encoding="utf-8"))
        for p in sheets["products"]:
            self.assertFalse([o for o in p.get("offers", []) if "amazon" in o["merchant"].lower()], p["id"])

    def test_importers_drop_amazon_rows(self):
        for name in ("import-prixtracker.mjs", "import-prixtracker-best-daily.mjs"):
            self.assertIn("if (/amazon/i.test(merchant)) continue;", (ROOT / "price-engine" / name).read_text(encoding="utf-8"))

    def test_product_pages_have_no_price_tracking_or_alert(self):
        pages = sorted((ROOT / "prix").glob("*.html"))
        self.assertGreater(len(pages), 50)
        for page in pages + [ROOT / "black-friday.html", ROOT / "cyber-monday.html"]:
            text = visible_text(page).lower()
            with self.subTest(page=page.name):
                for word in ("historique", "alerte", "relevé", "évolution des prix"):
                    self.assertNotIn(word, text)

    def test_no_price_curve_or_tracking_promise_on_public_pages(self):
        for page in sorted(ROOT.glob("*.html")):
            raw = page.read_text(encoding="utf-8")
            text = visible_text(page).lower()
            with self.subTest(page=page.name):
                self.assertNotIn("Évolution du plus bas prix", raw)
                for word in ("évolution du prix", "évolution des prix", "historique du prix", "historique des prix", "et son évolution"):
                    self.assertNotIn(word, text)

    def test_history_and_alert_pages_are_gone(self):
        for name in ("produit.html", "historique-prix.html", "comparateur-historique.html"):
            self.assertFalse((ROOT / name).exists(), name)
        index = (ROOT / "index.html").read_text(encoding="utf-8")
        self.assertNotIn('data-nav="alerts"', index)
        self.assertIn("return; // alertes prix retirées", (ROOT / "js" / "prix-malin-auth.js").read_text(encoding="utf-8"))
        catalogue = (ROOT / "catalogue.html").read_text(encoding="utf-8")
        self.assertNotIn("card.append(alertButton", catalogue)
        self.assertNotIn("document.body.append(pmGlobalAlert)", catalogue)
        self.assertIn("const historyLink=null;", catalogue)
        for word in ("Mes alertes prix", "pmOpenAlert(", "Historique des prix", "alerte de prix"):
            self.assertNotIn(word, catalogue)
        for word in ("alertes de prix", "alertes pour suivre", "Historique des prix"):
            self.assertNotIn(word, index)


if __name__ == "__main__":
    unittest.main()
