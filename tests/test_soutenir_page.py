"""Page « Nous soutenir » : image de remerciement, lien Tipeee, aucun montant minimum affiché."""
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class SoutenirPageTest(unittest.TestCase):
    def test_page_links_tipeee_without_minimum_amount(self):
        html = (ROOT / "soutenir.html").read_text(encoding="utf-8")
        self.assertIn('href="https://fr.tipeee.com/prix-bas-malin"', html)
        self.assertIn("/assets/merci-soutien-prix-bas-malin.webp", html)
        self.assertNotRegex(html.lower(), r"minimum|\b1\s?€")
        self.assertTrue((ROOT / "assets" / "merci-soutien-prix-bas-malin.webp").exists())

    def test_footer_partial_and_home_link_to_support_page(self):
        self.assertIn('href="/soutenir.html"', (ROOT / "scripts/partials/site-footer.html").read_text(encoding="utf-8"))
        home = (ROOT / "index.html").read_text(encoding="utf-8")
        self.assertEqual(len(re.findall(r'class="pm-soutien"', home)), 1)


    def test_floating_support_button_on_every_public_page(self):
        skip = {"stats.html", "verification.html", "maquette-noire.html", "design-accueil-v2.html"}
        missing = [
            str(p.relative_to(ROOT)) for p in ROOT.rglob("*.html")
            if "node_modules" not in p.parts and not p.name.startswith("google") and p.name not in skip
            and "pm-tip-fab" not in p.read_text(encoding="utf-8")
        ]
        self.assertEqual(missing, [])
        self.assertIn("pm-tip-fab", (ROOT / "scripts/partials/site-footer.html").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
