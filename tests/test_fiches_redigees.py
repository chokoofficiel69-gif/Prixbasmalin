"""Fiches rédigées : contenu complet, sans prix, liens internes valides, mention honnête."""
import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SHEETS = {p["id"]: p for p in json.loads((ROOT / "data" / "fiches-produits.json").read_text(encoding="utf-8"))["products"]}
FICHES = json.loads((ROOT / "data" / "fiches-redigees.json").read_text(encoding="utf-8"))["products"]


class FichesRedigeesTests(unittest.TestCase):
    def test_no_price_and_complete(self):
        for pid, g in FICHES.items():
            with self.subTest(fiche=pid):
                self.assertIsNone(re.search(r"€|\d\s*euros?", json.dumps(g, ensure_ascii=False)))
                for key in ("resume", "pour", "contre", "forts", "limites", "verifier", "faq"):
                    self.assertTrue(g[key], key)

    def test_links_and_disclosure(self):
        for pid, g in FICHES.items():
            if pid not in SHEETS:
                continue
            page = (ROOT / "prix" / f"{pid}.html").read_text(encoding="utf-8")
            with self.subTest(fiche=pid):
                self.assertIn("Nous n’avons pas testé ce produit", page)
                self.assertNotIn("noindex", page)
                for c in g["comparer"]:
                    self.assertIn(c["id"], SHEETS)

    def test_texts_are_unique(self):
        texts = [g["resume"] for g in FICHES.values()]
        self.assertEqual(len(texts), len(set(texts)))


if __name__ == "__main__":
    unittest.main()
