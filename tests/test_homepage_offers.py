import re
import unittest
from pathlib import Path

INDEX = Path(__file__).resolve().parents[1] / "index.html"
WORKFLOW = Path(__file__).resolve().parents[1] / ".github" / "workflows" / "monitor-production.yml"


class HomepageOffersTests(unittest.TestCase):
    def setUp(self):
        self.source = INDEX.read_text(encoding="utf-8")

    def test_static_history_fallback_has_no_unverified_product_photos(self):
        match = re.search(r'<div id="pm-history-list"[^>]*>(.*?)</div>', self.source, re.S)
        self.assertIsNotNone(match)
        self.assertNotIn("<img", match.group(1))
        self.assertIn("provenance est vérifiée", match.group(1))

    def test_historical_comparison_images_require_verifiable_credit(self):
        self.assertIn("const imageUrl=safeUrl(sheet.image);", self.source)
        self.assertIn("const imageCredit=sheet.image_credit;", self.source)
        self.assertIn('["gtin_icecat","verifie_visuellement"].includes(String(imageCredit.match||""))', self.source)
        self.assertIn('img.addEventListener("error"', self.source)
        self.assertIn('media.insertAdjacentHTML("beforeend",pmProductArt(sheet.category,sheet.brand));', self.source)

    def test_loader_in_head_waits_for_the_product_list(self):
        loader = self.source.index('<script id="pm-history-comparisons-loader">')
        wait = self.source.index('document.addEventListener("DOMContentLoaded",resolve,{once:true})', loader)
        lookup = self.source.index('document.getElementById("pm-history-list")', loader)
        self.assertLess(wait, lookup)

    def test_each_price_comparison_has_an_affiliate_link(self):
        self.assertIn('buy.textContent="Voir sur Amazon ↗";', self.source)
        self.assertIn('more.textContent="Comparer les "+sheet.offer_count+" prix →";', self.source)
        self.assertIn('"&tag=prixbasmalin2-21"', self.source)
        self.assertIn('buy.rel="sponsored nofollow noopener noreferrer";', self.source)

    def test_merchant_ids_are_shown_with_readable_names(self):
        self.assertIn('shop.textContent=pmMerchantLabel(offer.merchant);', self.source)
        self.assertIn('bestShop.textContent="chez "+pmMerchantLabel(best.merchant);', self.source)

    def test_homepage_live_prices_require_fresh_merchant_dates_and_explicit_ttc(self):
        self.assertIn("fresh(p.merchantUpdatedAt)", self.source)
        self.assertIn('p.priceTaxStatus==="included"||p.price_tax_status==="included"', self.source)
        self.assertIn('p.priceTaxStatus==="included"', self.source)
        self.assertIn("liveCheckedAt:p.merchantUpdatedAt", self.source)
        self.assertNotIn("liveCheckedAt:p.merchantUpdatedAt||awin.fetched_at", self.source)
        self.assertNotIn("liveDateFromFeed", self.source)
        self.assertIn("Aucun prix TTC frais et confirmé n'est actuellement disponible", self.source)

        rakuten_live_start = self.source.index("const liveRakuten=")
        rakuten_live_end = self.source.index("const live=[", rakuten_live_start)
        rakuten_live = self.source[rakuten_live_start:rakuten_live_end]
        self.assertIn("fresh(p.merchantUpdatedAt||p.priceUpdatedAt)", rakuten_live)
        self.assertIn("liveCheckedAt:p.merchantUpdatedAt||p.priceUpdatedAt", rakuten_live)
        self.assertNotIn("sourceCreatedAt", rakuten_live)

    def test_rakuten_file_timestamp_only_gates_discovery_not_live_price(self):
        discovery_start = self.source.index("const rakutenDiscovery=")
        discovery_end = self.source.index("const discoveryFallback", discovery_start)
        discovery = self.source[discovery_start:discovery_end]
        self.assertIn("fresh(p.sourceCreatedAt)", discovery)

    def test_rakuten_source_prices_are_visible_with_observation_status_not_live_claims(self):
        discovery_start = self.source.index("const rakutenDiscovery=")
        discovery_end = self.source.index("const discoveryFallback", discovery_start)
        discovery = self.source[discovery_start:discovery_end]
        self.assertIn("feedPriceValue:Number(p.priceValue)", discovery)
        self.assertIn("feedPriceObservedAt:p.sourceCreatedAt||rakuten.generated_at", discovery)
        self.assertIn("feedPriceTaxVerified:rakuten.priceTaxStatusVerified===true", discovery)
        self.assertIn("const feedPricePool=fallbackPool.filter(p=>Number(p.feedPriceValue)>0&&p.feedPriceObservedAt);", self.source)
        self.assertIn("date individuelle du prix non fournie", self.source)
        self.assertIn("TVA non confirmée", self.source)
        self.assertIn("Livraison ", self.source)
        self.assertIn("Stock indiqué", self.source)
        self.assertIn('Number(product.feedPriceValue)>0?"Vérifier le prix chez "', self.source)
        self.assertIn('link.href=safeUrl(product.liveUrl||product.sourceUrl)', self.source)

    def test_rakuten_partner_deals_require_product_level_price_timestamp(self):
        loader_start = self.source.index('<script id="pm-partner-deals-loader">')
        loader_end = self.source.index("</script>", loader_start)
        loader = self.source[loader_start:loader_end]
        self.assertIn("feed.priceTaxStatusVerified!==true", loader)
        self.assertIn("fresh(feed.generated_at)", loader)
        self.assertIn("fresh(p.merchantUpdatedAt||p.priceUpdatedAt)", loader)
        self.assertNotIn("fresh(p.sourceCreatedAt)", loader)

    def test_prixtracker_history_is_never_rendered_as_a_current_offer(self):
        self.assertIn('data.status!=="historical_reference"', self.source)
        self.assertIn('note.textContent=sheet.last_date?"Historique · dernier relevé le "+day(sheet.last_date):"Historique des prix";', self.source)
        self.assertIn('cta.textContent="Voir l’historique →";', self.source)
        self.assertNotIn('sheet.offer_count+\' offres à partir de\'', self.source)
        self.assertNotIn('euro.format(sheet.min_price_eur)', self.source)
        self.assertNotIn('cta.textContent="Comparer les "+sheet.offer_count+" prix →";', self.source)

    def test_homepage_fallback_rotation_uses_only_unique_verified_photos(self):
        self.assertIn("const seenFallbackImages=new Set();", self.source)
        self.assertIn("!seenFallbackImages.has(p.image)", self.source)
        self.assertIn("const rotationSlot=Math.floor(now/maxAge);", self.source)
        self.assertIn("const feedPricePool=fallbackPool.filter(p=>Number(p.feedPriceValue)>0&&p.feedPriceObservedAt);", self.source)
        self.assertIn("const selectedPool=feedPricePool.length?feedPricePool:fallbackPool;", self.source)
        self.assertIn("const fallbackBatchSize=Math.min(6,selectedPool.length);", self.source)
        self.assertIn('list.dataset.pmRotationProductIds=chosen.map(p=>p.id).join(",");', self.source)

    def test_all_seasonal_campaigns_share_the_paris_calendar_and_requested_ranges(self):
        self.assertIn('timeZone:"Europe/Paris"', self.source)
        self.assertIn('month===11||(month===12&&day<=26)', self.source)
        self.assertIn('(month===12&&day>=27)||(month===1&&day<=7)', self.source)
        self.assertIn('(month===1&&day>=8)||month===2', self.source)
        self.assertIn('month===6||month===7||(month===8&&day<=15)', self.source)
        self.assertIn('(month===8&&day>=16)||month===9', self.source)
        self.assertIn('season="rentree";label="La rentrée maline"', self.source)
        self.assertIn('const season=document.documentElement.dataset.pmSeason||"hiver";', self.source)
        self.assertNotIn('const now=new Date(), month=now.getMonth()+1, day=now.getDate();', self.source)

    def test_no_literal_backslash_n_is_rendered_in_the_page(self):
        self.assertNotIn("</script>\\n</head>", self.source)

    def test_post_publish_monitor_checks_new_home_and_catalogue_safeguards(self):
        workflow = WORKFLOW.read_text(encoding="utf-8")
        self.assertIn("Vérifier les garde-fous prix et le rail mobile après publication", workflow)
        self.assertIn("if: github.event_name != 'pull_request'", workflow)
        self.assertIn("pm-mobile-new-arrivals-rail", workflow)
        self.assertIn('const priceStatus=!hasPrice?"unavailable":!priceFresh?"dated":!priceTaxIncluded?"tax_unconfirmed":"fresh";', workflow)
        self.assertIn('priceValue:priceStatus==="fresh"?Number(product.priceValue):null', workflow)
        self.assertIn('age<=maxAgeHours*60*60*1000', workflow)
        self.assertIn("fresh(p.merchantUpdatedAt||p.priceUpdatedAt)", workflow)
        self.assertIn("Publication GitHub Pages encore en propagation", workflow)

    def test_seasonal_theme_is_applied_to_the_hero_container(self):
        self.assertIn('document.body.classList.add("pm-season-"+season);', self.source)
        self.assertIn('const hero=document.querySelector(".pmx");', self.source)
        self.assertIn('if(hero)hero.classList.add("pm-season-"+season);', self.source)
        self.assertIn(".pmx.pm-season-noel .pmx-hero::before", self.source)


if __name__ == "__main__":
    unittest.main()
