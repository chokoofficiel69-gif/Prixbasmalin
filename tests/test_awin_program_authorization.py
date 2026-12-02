import importlib.util
import unittest
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location(
    "awin_program_authorization", ROOT / "scripts" / "awin_program_authorization.py"
)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)
UTC = timezone.utc
NOW = datetime(2026, 12, 2, 20, 0, tzinfo=UTC)


def status(**overrides):
    value = {
        "status": "ok",
        "programmes_check_status": "verified",
        "fetched_at": "2026-12-02T18:34:33Z",
        "joined_advertisers": [{"id": "59933"}, {"id": "85523"}],
    }
    value.update(overrides)
    return value


class AwinProgramAuthorizationTests(unittest.TestCase):
    def test_extracts_only_official_awin_advertiser_ids(self):
        self.assertEqual(
            MODULE.advertiser_id("https://www.awin1.com/pclick.php?p=1&a=2&m=59933"),
            "59933",
        )
        self.assertEqual(
            MODULE.advertiser_id("https://www.awin1.com/cread.php?awinmid=85523&awinaffid=2"),
            "85523",
        )
        self.assertIsNone(MODULE.advertiser_id("https://merchant.example/product?m=59933"))
        self.assertIsNone(MODULE.advertiser_id("https://evil-awin1.com/pclick.php?m=59933"))
        self.assertIsNone(MODULE.advertiser_id("http://www.awin1.com/pclick.php?m=59933"))

    def test_recent_verified_status_returns_only_joined_ids(self):
        self.assertEqual(
            MODULE.joined_ids_from_status(status(), NOW),
            {"59933", "85523"},
        )

    def test_missing_partial_or_stale_status_fails_closed(self):
        self.assertIsNone(MODULE.joined_ids_from_status(None, NOW))
        self.assertIsNone(
            MODULE.joined_ids_from_status(status(programmes_check_status="partial"), NOW)
        )
        self.assertIsNone(
            MODULE.joined_ids_from_status(status(fetched_at="2026-11-29T19:00:00Z"), NOW)
        )
        self.assertIsNone(
            MODULE.joined_ids_from_status(status(fetched_at="not-a-date"), NOW)
        )

    def test_direct_https_merchant_links_remain_available(self):
        self.assertEqual(
            MODULE.affiliate_link_status("https://merchant.example/product", None),
            "direct",
        )
        self.assertTrue(MODULE.affiliate_link_enabled("https://merchant.example/product", None))
        self.assertFalse(MODULE.affiliate_link_enabled("http://merchant.example/product", None))

    def test_awin_tracking_link_requires_a_joined_program(self):
        url = "https://www.awin1.com/pclick.php?p=1&a=2&m=59933"
        self.assertTrue(MODULE.affiliate_link_enabled(url, {"59933"}))
        self.assertFalse(MODULE.affiliate_link_enabled(url, {"85523"}))
        self.assertFalse(MODULE.affiliate_link_enabled(url, None))
        self.assertEqual(
            MODULE.affiliate_link_status(url, None),
            "authorization_unverified",
        )
        self.assertEqual(
            MODULE.affiliate_link_status(url, {"85523"}),
            "program_not_joined",
        )

    def test_awin_link_without_advertiser_id_is_never_enabled(self):
        self.assertFalse(
            MODULE.affiliate_link_enabled("https://www.awin1.com/pclick.php?p=1", {"59933"})
        )


if __name__ == "__main__":
    unittest.main()
