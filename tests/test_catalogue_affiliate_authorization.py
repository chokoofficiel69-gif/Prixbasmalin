import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CATALOGUE = ROOT / "catalogue.html"


class CatalogueAffiliateAuthorizationTests(unittest.TestCase):
    def setUp(self):
        self.text = CATALOGUE.read_text(encoding="utf-8")

    def test_awin_status_must_be_recent_and_verified(self):
        self.assertIn('fetch("/data/awin-sync-status.json",{cache:"no-store"})', self.text)
        self.assertIn('status.programmes_check_status!=="verified"', self.text)
        self.assertIn('age>72*60*60*1000', self.text)
        self.assertIn('["awin1.com","www.awin1.com"]', self.text)

    def test_awin_tracking_urls_are_gated_by_the_joined_mid(self):
        self.assertIn('pmAwinLinkAllowed(product.sourceUrl,joinedIds)', self.text)
        self.assertIn('affiliateLinkEnabled:pmAwinLinkAllowed(url,joinedIds)', self.text)
        self.assertIn('url:linkAllowed?url:""', self.text)
        self.assertIn('p.isAwinProduct!==true||pmAwinLinkAllowed(url,pmAwinJoinedIds)', self.text)

    def test_catalogue_ctas_are_disabled_for_unjoined_awin_programmes(self):
        start = self.text.index('const merchantLinkAllowed=p.isAwinProduct!==true||p.affiliateLinkEnabled===true;')
        end = self.text.index('// Seules les offres marchandes fraîches', start)
        block = self.text[start:end]
        self.assertIn('else if(merchantLinkAllowed)', block)
        self.assertIn('amazonButton.removeAttribute("href")', block)
        self.assertIn('amazonButton.setAttribute("aria-disabled","true")', block)
        # Libellés neutres (04/12/2026) : le bouton d'un programme non rejoint est masqué, sans lien.
        self.assertIn('amazonButton.hidden=true', block)

    def test_unjoined_listed_price_has_no_awin_anchor(self):
        start = self.text.index('if(p.isAwinProduct===true&&p.affiliateLinkEnabled!==true){')
        branch = self.text[start:self.text.index('}else{', start)]
        # Programme non rejoint : l'offre est affichée sans aucune ancre vers Awin.
        self.assertIn('offer.append(left,mid);', branch)
        self.assertNotIn('createElement("a")', branch)

    def test_rakuten_catalogue_requires_explicit_public_authorization(self):
        self.assertIn('p.comparison_authorized===true', self.text)


if __name__ == "__main__":
    unittest.main()
