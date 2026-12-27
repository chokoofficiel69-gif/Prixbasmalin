#!/usr/bin/env python3
"""Génère des pages statiques pensées pour Google à partir des données du site.

- /prix/<produit>.html : fiches d'historique PrixTracker, jamais présentées comme des offres en direct.
- /prix/<catégorie>.html et /prix/index.html : sommaires des relevés historiques.
- /idees-cadeaux/<budget>.html : uniquement des offres Awin avec date marchande de moins de
  48 h et statut TTC explicitement confirmé.
- Le plan du site est construit par scripts/build_sitemap.py.

Les prix historiques restent des observations passées. Les prix Awin non datés ou sans
confirmation TTC ne sont jamais publiés comme des prix actuels.
"""
import argparse
import html
import json
import re
import sys
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import quote, urlencode

sys.path.insert(0, str(Path(__file__).resolve().parent))
from site_chrome import CONSENT_SCRIPT, CSS_LINK, header_html  # noqa: E402  (en-tête commun)
import amazon_links  # noqa: E402  (liens Amazon directs, ASIN fournis par le propriétaire)
from awin_program_authorization import affiliate_link_enabled, load_joined_ids  # noqa: E402

AMAZON_ASINS = amazon_links.load()

ROOT = Path(__file__).resolve().parents[1]
SITE = "https://prixbasmalin.fr"
AMAZON_TAG = "prixbasmalin3-21"
SHEETS = ROOT / "data" / "fiches-produits.json"
DEALS = ROOT / "data" / "home-deals.json"
AI_GUIDES = ROOT / "data" / "ai-guides.json"
EDITORIAL = ROOT / "data" / "fiches-redigees.json"


def load_ai_guides():
    """Conseils rédigés par IA (sans chiffres), validés par scripts/generate_ai_guides.py."""
    if not AI_GUIDES.exists():
        return {}
    return json.loads(AI_GUIDES.read_text(encoding="utf-8")).get("products", {})


# Fiches qui ont reçu des clics Google (Search Console, 22/11 au 19/12/2026) : toujours indexables.
KEEP_INDEXED = {
    "galaxy-s26-ultra", "galaxy-s26", "dyson-v15-detect-absolute", "sony-wh-1000xm6", "xbox-series-x", "airpods-5",
    "switch-2-mario-kart", "dreame-x50-ultra", "apple-watch-series-12", "apple-watch-ultra-4", "marshall-emberton-3", "ipad-air-13-m4",
}


def load_editorial():
    """Fiches rédigées produit par produit (sans prix). Elles seules rendent une fiche indexable."""
    if not EDITORIAL.exists():
        return {}
    return json.loads(EDITORIAL.read_text(encoding="utf-8")).get("products", {})


def editorial_html(p, g, sheets):
    names = {s["id"]: s["name"] for s in sheets}
    ul = lambda items: "<ul>" + "".join(f"<li>{i}</li>" for i in items) + "</ul>"  # noqa: E731
    compare = [f'<a href="/prix/{e(c["id"])}.html">{e(names[c["id"]])}</a> : {e(c["texte"])}.' for c in g["comparer"] if c["id"] in names]
    return (f'<section class="panel" id="notre-fiche"><h2>{e(p["name"])} : l’essentiel</h2><p>{e(g["resume"])}</p>'
            f'<h3>Pour qui ?</h3><p>{e(g["pour"])}</p><h3>À éviter si…</h3><p>{e(g["contre"])}</p>'
            f'<h3>Points forts</h3>{ul(map(e, g["forts"]))}<h3>Points faibles</h3>{ul(map(e, g["limites"]))}'
            + (f'<h3>À comparer avec</h3>{ul(compare)}' if compare else "")
            + f'<h3>À vérifier avant d’acheter</h3>{ul(map(e, g["verifier"]))}'
            f'<p class="source" style="color:#6b7280">Fiche du {date_fr(g["redige_le"])}, rédigée avec l’aide d’une IA à partir des caractéristiques '
            'publiées par les fabricants. Nous n’avons pas testé ce produit nous-mêmes.</p></section>')


def ai_guide_html(g):
    if not g:
        return ""
    items = "".join(f"<li>{e(c)}</li>" for c in g["criteres"])
    return (f'<section class="panel"><h2>Conseils avant d’acheter</h2><p>{e(g["intro"])}</p><ul>{items}</ul>'
            '<p class="source" style="color:#6b7280">Conseils généraux rédigés automatiquement par une IA, sans prix ni caractéristique inventés : '
            'vérifiez la fiche technique chez le marchand.</p></section>')

MERCHANTS = {
    "amazon": ("Amazon", lambda q: "https://www.amazon.fr/s?" + urlencode({"k": q, "tag": AMAZON_TAG})),
    "cdiscount": ("Cdiscount", lambda q: "https://www.cdiscount.com/search/10/" + quote(q) + ".html"),
    "fnac": ("Fnac", lambda q: "https://www.fnac.com/SearchResult/ResultList.aspx?" + urlencode({"Search": q})),
    "darty": ("Darty", lambda q: "https://www.darty.com/nav/recherche?" + urlencode({"text": q})),
    "boulanger": ("Boulanger", lambda q: "https://www.boulanger.com/resultats?" + urlencode({"tr": q})),
    "ebay": ("eBay", lambda q: "https://www.ebay.fr/sch/i.html?" + urlencode({"_nkw": q})),
    "aliexpress": ("AliExpress", lambda q: "https://fr.aliexpress.com/wholesale?" + urlencode({"SearchText": q})),
    "galaxusfr": ("Galaxus", lambda q: "https://www.galaxus.fr/fr/search?" + urlencode({"q": q})),
    "kauflandfr": ("Kaufland", lambda q: "https://www.kaufland.fr/s/?" + urlencode({"search_value": q})),
    "manomanofr": ("ManoMano", lambda q: "https://www.manomano.fr/recherche/" + quote(q)),
    "carrefourfr": ("Carrefour", lambda q: "https://www.carrefour.fr/s?" + urlencode({"q": q})),
    "eleclerchightechfr": ("E.Leclerc High-Tech", lambda q: "https://www.e.leclerc/recherche?" + urlencode({"q": q})),
    "eleclercfrmarketplac": ("E.Leclerc Marketplace", lambda q: "https://www.e.leclerc/recherche?" + urlencode({"q": q})),
}
NAMES = {"carrefourfrmarketpla": "Carrefour (marketplace)", 
    "pixmaniafr": "Pixmania", "onbuycomfr": "OnBuy", "joybuyfr": "Joybuy", "alternatefr": "Alternate",
    "pccomponentesfr": "PcComponentes", "helloedgefr": "Hello Edge", "sonvideocom": "Son-Vidéo.com",
    "getgoodscomfr": "GetGoods", "inmacwstorecom": "Inmac wstore", "grouponfr": "Groupon", "topbizfr": "Topbiz",
    "xtremeinnfr": "Xtremeinn", "asgoodasnewfr": "asgoodasnew", "bixotocomfr": "Bixoto",
    "rueducommercefrmarke": "Rue du Commerce", "reicheltcomfr": "Reichelt", "maxiburofr": "Maxiburo",
    "cstechstorefr": "CS Tech Store", "photospecialistfr": "Photo Specialist", "mondofficefr": "Mondoffice",
    "ubaldimarketplace": "Ubaldi", "fibresetcablescomfr": "Fibres et Câbles", "cartouche24eu": "Cartouche24",
    "prindofr": "Prindo", "toner24fr": "Toner24", "hellorsefr": "Hellorse", "easyloungecom": "Easylounge",
}
CATEGORY_SLUGS = {
    "smartphone": "smartphones", "tablette": "tablettes", "laptop": "ordinateurs-portables",
    "audio": "ecouteurs-casques", "enceinte": "enceintes", "montre": "montres-connectees",
    "console": "consoles", "accessoire-ps5": "accessoires-ps5", "accessoire-switch": "accessoires-switch",
    "aspirateur": "aspirateurs",
}
GIFT_BUDGETS = [
    ("moins-de-30-euros", "Idées cadeaux à moins de 30 €", 0, 30),
    ("30-a-60-euros", "Idées cadeaux de 30 à 60 €", 30, 60),
    ("60-a-100-euros", "Idées cadeaux de 60 à 100 €", 60, 100),
    ("plus-de-100-euros", "Idées cadeaux à plus de 100 €", 100, 10_000),
]
GIFT_EXCLUDED = re.compile(r"bandelette|glyc[eé]mie|glucose|lancette|tensiom|culotte|gaine|spanx|collant|string|slip|support|fixation|boîtier|boitier|câble|cable|batterie", re.I)

e = html.escape


def fit_title(*candidates, limit=60):
    """Premier titre candidat qui tient dans la limite affichée par Google."""
    for c in candidates:
        if len(c) <= limit:
            return c
    return candidates[-1][: limit - 1].rstrip() + "…"


def fit_description(text, limit=155):
    if len(text) <= limit:
        return text
    cut = text[: limit - 1]
    return cut[: cut.rfind(" ")].rstrip(" ,;:—-") + "…"


def euro(value):
    text = f"{value:,.2f}".replace(",", " ").replace(".", ",")
    return text.replace(" ", " ") + " €"


def date_fr(value):
    y, m, d = str(value)[:10].split("-")
    return f"{d}/{m}/{y}"


def merchant_name(mid):
    if mid in MERCHANTS:
        return MERCHANTS[mid][0]
    if mid in NAMES:
        return NAMES[mid]
    return re.sub(r"(comfr|fr|com|eu)$", "", str(mid), flags=re.I).capitalize() or "Marchand"


def amazon_link(p):
    """(url, libellé, direct) : fiche produit Amazon si l'ASIN est connu, sinon recherche."""
    asin = AMAZON_ASINS.get(p["id"])
    if asin:
        return amazon_links.product_url(asin), "Voir sur Amazon ↗", True
    return MERCHANTS["amazon"][1](query_for(p)), "Rechercher sur Amazon ↗", False


def merchant_link(mid, query, p=None):
    """(url, libellé, affilié), ou None si le marchand n'a pas de lien direct (on ne renvoie plus vers Google)."""
    if mid == "amazon" and p is not None and AMAZON_ASINS.get(p["id"]):
        return amazon_links.product_url(AMAZON_ASINS[p["id"]]), "Voir le produit", True
    if mid in MERCHANTS:
        return MERCHANTS[mid][1](query), "Rechercher", mid == "amazon"
    return None


# Topbiz (Awin 22812, programme accepté le 21/12/2026) : lien rémunéré vers une recherche Topbiz contrôlée à la main,
# par code-barres quand c'est possible (le flux Awin importé est plafonné à 3 000 produits qui changent : on ne s'y fie pas).
TOPBIZ_AWIN_ID = "22812"
# Recherches ouvertes et vérifiées sur topbiz.fr le 23/12/2026 : n'ajouter une fiche qu'après avoir vu le bon produit en tête.
# Non vendus ce jour-là (ne pas ajouter) : iPhone 15, GTA 6, JBL Boombox 3, Roborock Saros 10R, manette Switch 2 Pro, Xbox Series S.
TOPBIZ_SEARCHES = {
    "airpods-4": "0195949688591",
    "airpods-4-anc": "0195949689673",
    "airpods-max": "0195949544583",
    "airpods-pro-3": "0195950543742",
    "apple-watch-series-12": "Apple Watch Series 12",
    "apple-watch-ultra-4": "Apple Watch Ultra 4",
    "dreame-x50-ultra": "Dreame X50 Ultra Complete",
    "dualsense": "0711719575894",
    "dualsense-edge": "0711719028918",
    "galaxy-s26-ultra": "Samsung Galaxy S26 Ultra",
    "galaxy-tab-s11": "8806097712046",
    "galaxy-watch-8": "Samsung Galaxy Watch8",
    "galaxy-z-flip-8": "Samsung Galaxy Z Flip8",
    "galaxy-z-fold-8": "8806099348847",
    "garmin-fenix-8": "Garmin fenix 8",
    "ipad-mini-a20-pro": "Apple iPad mini A20 Pro",
    "iphone-16": "Apple iPhone 16",
    "iphone-17-pro": "Apple iPhone 17 Pro",
    "iphone-18-pro-max": "Apple iPhone 18 Pro",
    "iphone-air": "Apple iPhone Air",
    "mac-mini-m6": "Apple Mac mini M6",
    "manette-switch-pro": "0045496430528",
    "ps5-pro": "0711719024040",
    "ps5-slim": "0711719021247",
    "ps5-slim-digital": "0711719020837",
    "switch-2": "0045496337414",
    "switch-lite": "0045496453404",
}
AWIN_STATUS = ROOT / "data" / "awin-sync-status.json"


def topbiz_joined():
    """Programme Topbiz toujours accepté d'après la dernière synchronisation Awin."""
    try:
        status = json.loads(AWIN_STATUS.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return False
    return any(str(a.get("id")) == TOPBIZ_AWIN_ID for a in status.get("joined_advertisers") or [])


TOPBIZ_JOINED = topbiz_joined()


def topbiz_link(p):
    """(url, libellé) du lien partenaire Topbiz pour cette fiche, ou None."""
    if not TOPBIZ_JOINED or p["id"] not in TOPBIZ_SEARCHES:
        return None
    target = "https://www.topbiz.fr/recherche-rapide?" + urlencode({"q": TOPBIZ_SEARCHES[p["id"]]}, quote_via=quote)
    return "https://www.awin1.com/cread.php?" + urlencode({"awinmid": TOPBIZ_AWIN_ID, "awinaffid": "3137386", "ued": target}), "Rechercher"


def shop_links(p):
    """Boutiques affichées sur la fiche (hors Amazon) : partenaires rémunérés d'abord, puis les autres par ordre alphabétique."""
    q, rows = query_for(p), []
    topbiz = topbiz_link(p)
    if topbiz:
        rows.append(("topbizfr", *topbiz, True))
    for mid in sorted({o["merchant"] for o in p.get("offers") or []} - {"amazon", "topbizfr"}, key=lambda m: merchant_name(m).lower()):
        link = merchant_link(mid, q, p)
        if link:
            rows.append((mid, *link))
    return rows


def query_for(p):
    brand = p.get("brand") or ""
    return (brand + " " if brand and brand.lower() not in p["name"].lower() else "") + p["name"]


HEAD_CSS = """*{box-sizing:border-box}html,body{margin:0;background:#080d14;color:#111827;font:16px/1.55 Inter,system-ui,-apple-system,"Segoe UI",Roboto,sans-serif}
a{color:#0b63ce}.top{display:flex;align-items:center;justify-content:space-between;gap:10px;padding:12px 16px;border-bottom:1px solid #1f2a3a;background:#080d14}
.logo{display:flex;align-items:center;gap:8px;color:#fff;text-decoration:none;font-weight:900;font-size:22px}.logo img{width:34px;height:34px}.logo span{color:#ff7a1a}
.top nav a{color:#dbe3ee;font-weight:700;text-decoration:none;margin-left:12px;font-size:14px}
main{max-width:980px;margin:0 auto;padding:12px 16px 30px}.crumbs{font-size:13px;color:#c9d3e0;margin:6px 0 10px}.crumbs a{color:#fff}
.panel{background:#fff;border-radius:16px;padding:16px;margin-bottom:12px}
h1{margin:0 0 6px;font-size:clamp(23px,5.5vw,32px);line-height:1.2}h2{margin:0 0 10px;font-size:20px}
.hero{display:grid;grid-template-columns:1fr 150px;gap:14px;align-items:center}.visual{aspect-ratio:1/1;border-radius:12px;background:#f3f4f6;overflow:hidden;display:flex;align-items:center;justify-content:center}
.visual img{width:100%;height:100%;object-fit:contain;padding:10px;mix-blend-mode:multiply}
.from{color:#5b6474;margin-top:6px}.from strong{display:block;font-size:34px;font-weight:900;color:#f05a00;line-height:1.1}
.cta{display:flex;align-items:center;justify-content:center;min-height:48px;margin-top:12px;border-radius:10px;background:#0b63ce;color:#fff;font-weight:800;text-decoration:none}
.notice{margin:12px 0 0;padding:10px 12px;border-radius:10px;background:#fff7ec;border:1px solid #ffd7ad;color:#7a4510;font-size:13px}
table{width:100%;border-collapse:collapse;font-size:14.5px}th{text-align:left;font-size:12px;text-transform:uppercase;letter-spacing:.04em;color:#5b6474;padding:6px 8px;border-bottom:2px solid #e3e7ee}
td{padding:10px 8px;border-bottom:1px solid #edf0f4;vertical-align:middle}td.p{font-weight:900;white-space:nowrap}tr.best td{background:#fff7f0}tr.best td.p{color:#f05a00}
td a.go{display:inline-flex;min-height:38px;align-items:center;padding:6px 12px;border-radius:8px;background:#22a861;color:#fff;font-weight:800;text-decoration:none;white-space:nowrap}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(160px,1fr));gap:10px}.card{display:flex;flex-direction:column;border:1px solid #e3e7ee;border-radius:12px;overflow:hidden;text-decoration:none;color:#111827;background:#fff}
.card .visual{border-radius:0;aspect-ratio:4/3}.card div.c{padding:8px 10px 10px;display:flex;flex-direction:column;gap:2px}.card small{color:#6b7280;font-size:12px}.card b{font-size:14.5px;line-height:1.3}.card strong{color:#f05a00;font-size:19px}
dl{margin:0}dt{font-weight:800;margin-top:10px}dd{margin:2px 0 0;color:#374151}.source{color:#9aa6b8;font-size:12.5px;line-height:1.5}.source a{color:#ffad66}
@media(max-width:560px){.hero{grid-template-columns:1fr 110px}th.h,td.h{display:none}}"""


def layout(title, description, canonical, body, breadcrumbs, extra_head="", og_image="/assets/og-prix-malin.jpg", noindex=False):
    crumbs_ld = {
        "@context": "https://schema.org", "@type": "BreadcrumbList",
        "itemListElement": [{"@type": "ListItem", "position": i + 1, "name": n, "item": SITE + u} for i, (n, u) in enumerate(breadcrumbs)],
    }
    crumbs_html = " › ".join(f'<a href="{e(u)}">{e(n)}</a>' for n, u in breadcrumbs[:-1]) + (" › " + e(breadcrumbs[-1][0]) if breadcrumbs else "")
    footer = (ROOT / "scripts" / "partials" / "site-footer.html").read_text(encoding="utf-8")
    return f"""<!doctype html>
<html lang="fr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">{'<meta name="robots" content="noindex, follow">' if noindex else ''}
<meta name="theme-color" content="#080d14">
<title>{e(title)}</title>
<meta name="description" content="{e(description)}">
<link rel="canonical" href="{SITE}{canonical}">
<meta property="og:type" content="website"><meta property="og:site_name" content="Prix Bas Malin"><meta property="og:locale" content="fr_FR">
<meta property="og:title" content="{e(title)}"><meta property="og:description" content="{e(description)}"><meta property="og:url" content="{SITE}{canonical}">
<meta property="og:image" content="{SITE}{og_image}"><meta property="og:image:width" content="1200"><meta property="og:image:height" content="630"><meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="/favicon.ico" sizes="any"><link rel="apple-touch-icon" href="/apple-touch-icon.png">
<link rel="stylesheet" href="/css/pm-product-art.css"><link rel="stylesheet" href="/css/pm-site-footer.css">
<style>{HEAD_CSS}</style>
{CSS_LINK}
{CONSENT_SCRIPT}
<script type="application/ld+json">{json.dumps(crumbs_ld, ensure_ascii=False)}</script>
{extra_head}<script src="/js/pm-product-art.js"></script>
</head>
<body>
{header_html("gift" if canonical.startswith("/idees-cadeaux/") else "compare")}
<main>
<nav class="crumbs" aria-label="Fil d’Ariane">{crumbs_html}</nav>
{body}
</main>
{footer}</body>
</html>
"""


def art(category, brand):
    return f'<div class="pm-art" role="img" aria-label="{e(brand)}"><b>{e(brand)}</b></div>'


def visual(p):
    if p.get("image"):
        return (f'<div class="visual"><img src="{e(p["image"])}" alt="{e(p["name"])}" loading="lazy" data-pm-art '
                f'data-category="{e(p["category"])}" data-brand="{e(p["brand"])}"></div>')
    return f'<div class="visual" data-art-category="{e(p["category"])}" data-art-brand="{e(p["brand"])}">{art(p["category"], p["brand"])}</div>'


ART_SCRIPT = """<script>document.querySelectorAll("[data-art-category]").forEach(function(el){if(window.pmProductArt)el.innerHTML=pmProductArt(el.dataset.artCategory,el.dataset.artBrand);});</script>"""


def recent_offers(p):
    """Relevés de moins de RECENT_OFFER_DAYS jours par rapport au dernier relevé du produit (triés par prix)."""
    offers = p.get("offers") or []
    if not offers:
        return []
    limit = (date.fromisoformat(max(o["date"] for o in offers)) - timedelta(days=RECENT_OFFER_DAYS)).isoformat()
    return sorted((o for o in offers if o["date"] >= limit and o["merchant"] not in REFURBISHED),
                  key=lambda o: (o["price_eur"], o["merchant"]))


def verified_current_offers(p, now=None):
    """Offres actuelles admissibles seulement si TTC, date marchande et fraîcheur sont prouvés."""
    reference_time = now or datetime.now(timezone.utc)
    eligible = []
    for offer in p.get("offers") or []:
        if offer.get("price_verified") is not True:
            continue
        if offer.get("price_tax_status") != "included" or offer.get("price_date_kind") != "merchant":
            continue
        if offer.get("currency") != "EUR" or offer.get("merchant") in REFURBISHED:
            continue
        raw_date = offer.get("price_date")
        if not offer.get("date") or not isinstance(raw_date, str) or "T" not in raw_date:
            continue
        updated_at = parse_utc(raw_date)
        if updated_at is None:
            continue
        age = reference_time - updated_at
        if age < timedelta(minutes=-5) or age > timedelta(hours=MAX_VERIFIED_PRICE_AGE_HOURS):
            continue
        price = offer.get("price_eur")
        if isinstance(price, bool) or not isinstance(price, (int, float)) or price <= 0:
            continue
        eligible.append(offer)
    return sorted(eligible, key=lambda o: (o["price_eur"], str(o.get("merchant") or "")))


def best_recent(p):
    """Meilleur relevé dans la fenêtre historique relative au dernier relevé du produit."""
    recent = recent_offers(p)
    if recent:
        return recent[0]
    new = [o for o in p["offers"] if o["merchant"] not in REFURBISHED]
    return new[0] if new else p["offers"][0]


def historical_lowest_offer(p):
    """Plus bas relevé historique disponible, hors vendeurs reconditionnés."""
    offers = [o for o in p.get("offers", []) if o.get("merchant") not in REFURBISHED]
    return min(offers or p["offers"], key=lambda o: (o["price_eur"], o.get("date", "")))


def product_card(p, now=None):
    """Carte produit sans prix : conformité Amazon Partenaires (aucun suivi ni historique de prix)."""
    merchants = 1 + len(shop_links(p))  # Amazon + boutiques réellement affichées sur la fiche
    return (f'<a class="card pm-card" href="/prix/{e(p["id"])}.html">{visual(p)}<div class="c"><small>{e(p["category_label"])} · {e(p["brand"])}</small>'
            f'<b>{e(p["name"])}</b><small>Où l’acheter : {merchants} boutique{"s" if merchants > 1 else ""}</small></div></a>')


def trend_sentence(p):
    hist = p.get("history") or []
    if len(hist) < 2:
        return ""
    first, last = hist[0]["min_price_eur"], hist[-1]["min_price_eur"]
    low = min(h["min_price_eur"] for h in hist)
    low_day = next(h["date"] for h in hist if h["min_price_eur"] == low)
    diff = last - first
    if abs(diff) < 0.5:
        move = "est resté stable"
    elif diff < 0:
        move = f"a baissé de {euro(-diff)}"
    else:
        move = f"a augmenté de {euro(diff)}"
    return (f"Entre le {date_fr(hist[0]['date'])} et le {date_fr(hist[-1]['date'])}, le prix le plus bas relevé {move} "
            f"(de {euro(first)} à {euro(last)}). Le plus bas observé sur la période : {euro(low)}, le {date_fr(low_day)}.")


def chart_svg(p):
    hist = p.get("history") or []
    if len(hist) < 2:
        return ""
    w, h, pad = 640, 180, 26
    ys = [x["min_price_eur"] for x in hist]
    lo, hi = min(ys), max(ys)
    span = hi - lo or 1
    pts = [(pad + i * (w - 2 * pad) / (len(hist) - 1), h - pad - (y - lo) * (h - 2 * pad) / span) for i, y in enumerate(ys)]
    line = " ".join(("M" if i == 0 else "L") + f"{x:.1f} {y:.1f}" for i, (x, y) in enumerate(pts))
    return (f'<svg viewBox="0 0 {w} {h}" role="img" aria-label="Évolution du prix le plus bas relevé" style="width:100%;height:auto">'
            f'<line x1="{pad}" y1="{h - pad}" x2="{w - pad}" y2="{h - pad}" stroke="#e3e7ee"/>'
            f'<text x="{pad}" y="15" font-size="13" fill="#5b6474">{e(euro(hi))}</text><text x="{pad}" y="{h - 6}" font-size="13" fill="#5b6474">{e(euro(lo))}</text>'
            f'<path d="{line}" fill="none" stroke="#f05a00" stroke-width="3" stroke-linejoin="round" stroke-linecap="round"/></svg>')


ICECAT_GTINS = ROOT / "data" / "icecat-gtins.json"
GTINS = (json.loads(ICECAT_GTINS.read_text(encoding="utf-8")).get("products") or {}) if ICECAT_GTINS.exists() else {}
RECENT_OFFER_DAYS = 7
MAX_VERIFIED_PRICE_AGE_HOURS = 48
# Vendeurs de reconditionné : affichés dans le tableau avec la mention, jamais comme « meilleur prix » du neuf.
REFURBISHED = {"asgoodasnewfr", "friphonerycom", "backmarket", "backmarketfr"}  # seuls les relevés de moins de 7 jours (par rapport au dernier relevé) vont dans le balisage


def product_ld(p, now=None):
    """Balisage Product ; AggregateOffer uniquement pour des offres TTC confirmées de moins de 48 h."""
    data = {"@context": "https://schema.org", "@type": "Product", "name": p["name"],
            "url": f"{SITE}/prix/{p['id']}.html", "sku": p["id"],
            "category": p.get("category_label") or ""}
    if p.get("brand"):
        data["brand"] = {"@type": "Brand", "name": p["brand"]}
    image = str(p.get("image") or "")
    if image:
        data["image"] = image if image.startswith("https://") else f"{SITE}{image}"
    gtin = GTINS.get(p["id"])
    if gtin:
        data["gtin"] = gtin.lstrip("0") if len(gtin) == 14 else gtin
    return data


def similar_products(p, sheets, limit=8):
    """Voisins circulaires dans la catégorie : chaque fiche reçoit des liens internes, pas seulement les 8 premières."""
    same = [s for s in sheets if s["category"] == p["category"]]
    if len(same) <= 1:
        return []
    i = next((k for k, s in enumerate(same) if s["id"] == p["id"]), 0)
    picks = []
    for step in range(1, len(same)):
        for k in (i + step, i - step):
            cand = same[k % len(same)]
            if cand["id"] != p["id"] and cand not in picks:
                picks.append(cand)
            if len(picks) >= limit:
                return picks
    return picks


# Fiches déjà vues dans Google sur des recherches « prix + produit » (Search Console, 27/12/2026) : titre aligné sur la recherche.
PRICE_TITLES = {"galaxy-s26", "galaxy-s26-ultra", "dyson-v15-detect-absolute", "sony-wh-1000xm6"}


def product_page(p, sheets, period, guide=None, now=None, editorial=None):
    """Fiche « où acheter » : aucun prix, aucun historique, aucune alerte (conformité Amazon Partenaires, 15/12/2026)."""
    merchants = shop_links(p)
    topbiz = next((m for m in merchants if m[0] == "topbizfr"), None)
    rows = []
    for mid, url, label, aff in merchants:
        rel = "sponsored nofollow noopener" if aff else "nofollow noopener"
        note = ' <small style="color:#6b7280;font-weight:600">· reconditionné</small>' if mid in REFURBISHED else ""
        if aff:
            note += ' <small style="color:#6b7280;font-weight:600">· partenaire</small>'
        rows.append(f'<tr><td><b>{e(merchant_name(mid))}</b>{note}</td><td><a class="go" href="{e(url)}" target="_blank" rel="{rel}">{label}</a></td></tr>')
    topbiz_cta = (f'<a class="cta pm-btn pm-btn-block" href="{e(topbiz[1])}" target="_blank" rel="sponsored nofollow noopener">Rechercher chez Topbiz ↗</a>\n'
                  if topbiz else "")
    similar = similar_products(p, sheets)
    cat_slug = CATEGORY_SLUGS.get(p["category"], p["category"])
    amz_url, amz_label, amz_direct = amazon_link(p)
    title = fit_title(f"Où acheter {p['name']} : boutiques en ligne | Prix Bas Malin",
                      f"Où acheter {p['name']} | Prix Bas Malin", f"{p['name']} : où l’acheter", p['name'])
    h1 = f"Où acheter {p['name']}"
    if p["id"] in PRICE_TITLES:
        title = fit_title(f"Prix {p['name']} : où comparer | Prix Bas Malin", f"Prix {p['name']} : où comparer", f"Prix {p['name']}")
        h1 = f"Prix {p['name']} : où comparer et acheter"
    description = fit_description(f"{p['name']} ({p['brand']}) : les boutiques en ligne où le trouver, avec des liens directs pour vérifier le prix et la disponibilité chez chaque marchand.")
    faq = [
        (f"Où acheter {p['name']} ?",
         f"Plusieurs boutiques en ligne proposent {p['name']} : Amazon et {len(merchants)} autre{'s' if len(merchants) > 1 else ''} marchand{'s' if len(merchants) > 1 else ''} sur cette page. Les liens ouvrent la recherche du produit chez chaque marchand."),
        ("Quel est le prix ?",
         "Le prix et la disponibilité sont ceux affichés par le marchand au moment de l’achat : ouvrez le lien de la boutique pour les voir."),
    ]
    if editorial:
        faq = [(f["q"], f["a"]) for f in editorial["faq"]]
        description = fit_description(f"{p['name']} : pour qui, points forts, points faibles, ce qu’il faut vérifier avant d’acheter et les boutiques où le trouver.")
        if p["id"] in PRICE_TITLES:
            description = fit_description(f"Prix {p['name']} : les boutiques où le comparer avant d’acheter, nos points forts et points faibles, et les modèles proches.")
    elif guide:
        faq += [(f["q"], f["a"]) for f in guide["faq"]]
    faq_html = "".join(f"<dt>{e(qq)}</dt><dd>{e(a)}</dd>" for qq, a in faq)
    faq_ld = {"@context": "https://schema.org", "@type": "FAQPage",
              "mainEntity": [{"@type": "Question", "name": qq, "acceptedAnswer": {"@type": "Answer", "text": a}} for qq, a in faq]}
    credit = ""
    if p.get("image_credit"):
        c = p["image_credit"]
        credit = f'<p class="source" style="color:#6b7280">Photo : {e(c.get("author") or "")} · {e(c.get("license") or "")} · <a style="color:#0b63ce" href="{e(c.get("file_page") or "")}">{"Wikimedia Commons" if "wikimedia.org" in (c.get("file_page") or "") else "Icecat"}</a></p>'
    body = f"""<article class="panel">
<div class="hero"><div><h1>{e(h1)}</h1><div style="color:#5b6474;font-weight:700">{e(p['brand'])} · {e(p['category_label'])}</div>
<p class="from">Comparez les boutiques : le prix et la disponibilité sont affichés par chaque marchand.</p></div>{visual(p)}</div>
{credit}<a class="cta pm-btn pm-btn-amazon pm-btn-block" href="{e(amz_url)}" target="_blank" rel="sponsored nofollow noopener">{amz_label}</a>
{topbiz_cta}<a class="cta pm-btn pm-btn-compare pm-btn-block" href="#boutiques">Voir les autres boutiques</a>
</article>
{editorial_html(p, editorial, sheets) if editorial else ""}<section class="panel" id="boutiques"><h2>Boutiques en ligne pour {e(p['name'])}</h2>
<table><thead><tr><th>Marchand</th><th><span style="position:absolute;left:-9999px">Lien</span></th></tr></thead><tbody>{''.join(rows)}</tbody></table>
<p class="source" style="color:#6b7280">Les liens ouvrent la recherche du produit chez le marchand ; vérifiez la référence exacte, le prix final, la disponibilité et la livraison sur son site.{' Les boutiques « partenaire » nous versent une commission et sont affichées en premier.' if topbiz else ''}</p>
</section>
{category_partners_html(p["category"])}{"" if editorial else ai_guide_html(guide)}<section class="panel"><h2>Questions fréquentes</h2><dl>{faq_html}</dl></section>
{f'<section class="panel"><h2>Autres {e(p["category_label"].lower())}</h2><div class="grid pm-cards">{"".join(product_card(s) for s in similar)}</div><p><a href="/prix/{cat_slug}.html">Tous les {e(p["category_label"].lower())} →</a></p></section>' if similar else f'<p class="source"><a href="/prix/{cat_slug}.html">{e(p["category_label"])} →</a> · <a href="/prix/#toutes-les-fiches">Toutes les fiches</a></p>'}
<p class="source">À lire : <a href="/guide-payer-moins-cher-en-ligne.html">10 astuces pour payer moins cher</a> · <a href="/guides.html">tous nos guides</a></p>
<p class="source">Prix Bas Malin peut percevoir une commission sur les liens affiliés, sans surcoût pour vous. En tant que Partenaire Amazon, Prix Bas Malin réalise un bénéfice sur les achats remplissant les conditions requises.</p>
{ART_SCRIPT}"""
    crumbs = [("Accueil", "/"), ("Où acheter", "/prix/"), (p["category_label"], f"/prix/{cat_slug}.html"), (p["name"], f"/prix/{p['id']}.html")]
    extra = (f'<meta name="pm-product-id" content="{e(p["id"])}">\n<script type="application/ld+json">{json.dumps(faq_ld, ensure_ascii=False)}</script>\n'
             f'<script type="application/ld+json">{json.dumps(product_ld(p, now=now), ensure_ascii=False)}</script>\n')
    # Fiche sans texte propre au produit = simple liste de liens : hors index Google (refus AdSense « contenu à faible valeur »,
    # accord du propriétaire le 21/12/2026). Elle redevient indexable dès que sa fiche existe dans data/fiches-redigees.json
    # (les conseils génériques de data/ai-guides.json ne suffisent pas).
    return layout(title, description, f"/prix/{p['id']}.html", body, crumbs, extra, noindex=not editorial and p["id"] not in KEEP_INDEXED)

# Boutiques partenaires par catégorie (programmes Awin rejoints) : lien affilié vers la boutique officielle, sans prix.
CATEGORY_PARTNERS = {
    "aspirateur": [("Narwal", "Boutique officielle des robots aspirateurs laveurs Narwal (livraison rapide, retour 30 jours, garantie 2 ans).",
                    "https://www.awin1.com/cread.php?awinmid=114674&awinaffid=3137386")],
}


def category_partners_html(cat):
    partners = CATEGORY_PARTNERS.get(cat)
    if not partners:
        return ""
    rows = "".join(f'<tr><td><b>{e(n)}</b><br><small style="color:#6b7280">{e(d)}</small></td>'
                   f'<td><a class="go" href="{e(u)}" target="_blank" rel="sponsored nofollow noopener">Voir la boutique ↗</a></td></tr>' for n, d, u in partners)
    return (f'<section class="panel" id="boutiques-officielles"><h2>Boutiques officielles partenaires</h2><table><tbody>{rows}</tbody></table>'
            '<p class="source" style="color:#6b7280">Lien partenaire : le prix et les offres sont ceux affichés par la boutique.</p></section>')


GENERIC_LABELS = {"cuisine": "Cuisine high-tech", "casque-vr": "Casques VR", "coiffure": "Appareils de coiffure",
                  "accessoire-ps5-jeu": "Jeux PS5", "casque": "Casques audio"}


MIN_INDEXABLE_CATEGORY_ITEMS = 8


def category_page(cat, label, items):
    slug = CATEGORY_SLUGS.get(cat, cat)
    if label == "High-Tech" and cat in GENERIC_LABELS:
        label = GENERIC_LABELS[cat]  # libellé générique partagé : titre unique par catégorie
    cheapest = min(items, key=lambda s: s["min_price_eur"])
    title = fit_title(f"{label} : où les acheter | Prix Bas Malin", f"{label} : où les acheter", label)
    description = fit_description(f"{len(items)} produits {label.lower()} et les boutiques en ligne où les trouver, avec des liens directs vers chaque marchand.")
    guide = {"smartphone": ("/guide-choisir-smartphone.html", "Comment choisir un smartphone sans payer trop cher"),
             "audio": ("/guide-ecouteurs-sans-fil-petit-prix.html", "Bien choisir des écouteurs sans fil à petit prix"),
             "enceinte": ("/guide-ecouteurs-sans-fil-petit-prix.html", "Guide audio : écouteurs et enceintes"),
             "aspirateur": ("/guide-choisir-aspirateur-robot.html", "Comment choisir un aspirateur robot"),
             "console": ("/guide-quelle-ps5-choisir.html", "Quelle PS5 choisir : Slim, Digital ou Pro ?")}.get(cat, ("/guide-black-friday-2026.html", "Black Friday 2026 : repérer les vraies bonnes affaires"))
    body = f"""<section class="panel"><p style="margin:0 0 10px">📘 Notre guide : <a href="{guide[0]}">{e(guide[1])}</a> · <a href="/guides.html">tous les guides</a></p><h1>{e(label)} : où les acheter</h1>
<p>{len(items)} produits, avec pour chacun les boutiques en ligne où le trouver. Le prix et la disponibilité sont affichés par chaque marchand.</p>
<div class="grid pm-cards">{''.join(product_card(s) for s in items)}</div></section>
{category_partners_html(cat)}<p class="source">Prix Bas Malin peut percevoir une commission sur les liens affiliés, sans surcoût pour vous.</p>{ART_SCRIPT}"""
    # Catégorie de moins de MIN_INDEXABLE_CATEGORY_ITEMS fiches : page trop mince pour l'index Google (refus AdSense « contenu à faible valeur »).
    # Elle reste accessible et suivie (follow).
    thin = len(items) < MIN_INDEXABLE_CATEGORY_ITEMS
    return slug, layout(title, description, f"/prix/{slug}.html", body, [("Accueil", "/"), ("Où acheter", "/prix/"), (label, f"/prix/{slug}.html")], noindex=thin)


def index_page(groups, total):
    every = sorted((s for _, _, items in groups for s in items), key=lambda s: s["name"].lower())
    all_links = ('<section class="panel" id="toutes-les-fiches"><h2>Toutes les fiches de A à Z</h2><p class="pm-az">'
                 + " · ".join(f'<a href="/prix/{e(s["id"])}.html">{e(s["name"])}</a>' for s in every) + "</p></section>")
    sections = "".join(
        f'<section class="panel"><h2><a href="/prix/{CATEGORY_SLUGS.get(cat, cat)}.html" style="color:inherit">{e(label)}</a></h2>'
        f'<div class="grid pm-cards">{"".join(product_card(s) for s in items[:8])}</div>'
        f'<p><a href="/prix/{CATEGORY_SLUGS.get(cat, cat)}.html">Voir les {len(items)} {e(label.lower())} →</a></p></section>'
        for cat, label, items in groups)
    body = f"""<section class="panel"><h1>High-tech : où acheter</h1>
<p>{total} produits high-tech (smartphones, consoles, écouteurs, tablettes, ordinateurs, montres connectées, enceintes, aspirateurs) avec les boutiques en ligne où les trouver.</p></section>{sections}{all_links}{ART_SCRIPT}"""
    return layout("High-tech : où acheter | Prix Bas Malin",
                  fit_description(f"{total} produits high-tech et les boutiques en ligne où les trouver, avec des liens directs vers chaque marchand."),
                  "/prix/", body, [("Accueil", "/"), ("Où acheter", "/prix/")])


def parse_utc(value):
    if not isinstance(value, str) or not value.strip():
        return None
    try:
        parsed = datetime.fromisoformat(value.strip().replace("Z", "+00:00"))
    except ValueError:
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


def gift_items(deals, lo, hi, limit=36, now=None):
    reference_time = now or datetime.now(timezone.utc)
    seen, by_merchant = set(), {}
    for p in deals.get("gifts", []):
        if p.get("price_verified") is not True or p.get("price_tax_status") != "included" or p.get("price_date_kind") != "merchant":
            continue
        price = p.get("price_eur")
        if isinstance(price, bool) or not isinstance(price, (int, float)) or not (lo <= price < hi) or price < 10:
            continue
        updated_at = parse_utc(p.get("price_date"))
        if updated_at is None:
            continue
        age = reference_time - updated_at
        if age < timedelta(minutes=-5) or age > timedelta(hours=48):
            continue
        image = str(p.get("image") or "")
        url = str(p.get("url") or "")
        if not image.startswith("https://") or not url.startswith("https://"):
            continue
        if GIFT_EXCLUDED.search(f"{p.get('name')} {p.get('family_label')}"):
            continue
        merchant = str(p.get("merchant") or "").strip()
        if not merchant:
            continue
        key = (merchant, re.sub(r"\s+[–-]\s+.*$", "", str(p.get("name"))).lower())
        if key in seen:
            continue
        seen.add(key)
        by_merchant.setdefault(merchant, []).append(p)
    out, queues = [], [
        sorted(v, key=lambda x: (
            x.get("shipping_eur") is None,
            x.get("price_eur") if x.get("price_eur") is not None else float("inf"),
            x.get("name") or "",
        ))
        for _, v in sorted(by_merchant.items())
    ]
    while len(out) < limit and any(queues):
        for queue in queues:
            if queue and len(out) < limit:
                out.append(queue.pop(0))
    return out


def gift_card(p, joined_ids=None):
    shipping = p.get("shipping_eur")
    shipping_label = "Livraison gratuite" if shipping == 0 else (
        f"Livraison {euro(shipping)}" if isinstance(shipping, (int, float)) and not isinstance(shipping, bool) else "Livraison à confirmer"
    )
    linked = affiliate_link_enabled(p.get("url"), joined_ids)
    wrapper = (f'<a class="card pm-card" href="{e(p["url"])}" target="_blank" rel="sponsored nofollow noopener">'
               if linked else '<article class="card pm-card pm-card-unlinked">')
    link_note = "" if linked else (
        '<small>Programme Awin non rejoint ou statut non vérifié · lien affilié désactivé</small>'
    )
    closing = "</a>" if linked else "</article>"
    return (wrapper
            + f'<div class="visual"><img src="{e(p["image"])}" alt="{e(p["name"])}" loading="lazy"></div>'
            + f'<div class="c"><small>{e(p.get("merchant") or "")}</small><b>{e(p["name"])}</b>'
            + f'<strong>Prix TTC confirmé : {euro(p["price_eur"])}</strong><small>Relevé marchand du {date_fr(p["price_date"])} · {e(shipping_label)}</small>{link_note}</div>{closing}')


def gift_page(slug, label, items, all_budgets, joined_ids=None):
    links = " · ".join(
        f'<a href="/idees-cadeaux/{s}.html">{e(l.replace("Idées cadeaux ", ""))}</a>'
        for s, l, _, _, other_items in all_budgets if s != slug and other_items
    )
    dates = [parse_utc(item.get("price_date")) for item in items]
    dates = [d for d in dates if d is not None]
    latest = max(dates).date().isoformat() if dates else ""
    body = f"""<section class="panel"><h1>{e(label)}</h1>
<p>{len(items)} produits avec prix TTC explicitement confirmé et date marchande de moins de 48 h. Dernière date marchande de la sélection : {date_fr(latest) if latest else 'non disponible'}. Les prix peuvent évoluer et la livraison doit être vérifiée chez le marchand.</p>
<p>Autres budgets : {links}</p>
<div class="grid pm-cards">{''.join(gift_card(p, joined_ids) for p in items)}</div></section>
<p class="source">Offres issues des flux marchands autorisés ; chaque prix affiché est daté et déclaré TTC. Liens affiliés : Prix Bas Malin peut percevoir une commission, sans surcoût pour vous.</p>"""
    return layout(fit_title(f"{label} : prix TTC vérifiés | Prix Bas Malin", f"{label} | Prix Bas Malin", label),
                  fit_description(f"{label} : {len(items)} produits avec prix TTC confirmé et date marchande de moins de 48 h. À vérifier chez le marchand."),
                  f"/idees-cadeaux/{slug}.html", body, [("Accueil", "/"), ("Idées cadeaux", "/idees-cadeaux/"), (label, f"/idees-cadeaux/{slug}.html")])


GIFT_ADVICE = """<section class="panel"><h2>Quel cadeau pour qui ?</h2><ul>
<li><strong>Pour un proche qui aime la technologie</strong> : des écouteurs, une enceinte ou une montre connectée. Vérifiez d’abord la marque de son téléphone. Voir <a href="/guide-ecouteurs-sans-fil-petit-prix.html">bien choisir des écouteurs</a>.</li>
<li><strong>Pour un adolescent</strong> : une manette, un jeu ou un accessoire compatible avec sa console. Demandez le modèle exact à la famille. Voir <a href="/prix/consoles.html">les consoles</a> et <a href="/guide-quelle-ps5-choisir.html">quelle PS5 choisir</a>.</li>
<li><strong>Pour un sportif</strong> : un accessoire utile plutôt qu’un vêtement à la taille incertaine. Pour des chaussures, lisez <a href="/guide-chaussures-running-choisir.html">notre guide running</a>.</li>
<li><strong>Pour un amateur de café</strong> : une machine adaptée à ses habitudes, ou un joli moulin. Voir <a href="/guide-quelle-machine-a-cafe-choisir.html">quelle machine à café choisir</a>.</li>
<li><strong>Pour un couple ou une occasion marquante</strong> : un bijou ou une montre, simple et facile à porter. Voir <a href="/guide-quel-bijou-offrir.html">quel bijou offrir</a> et <a href="/guide-quelle-montre-offrir.html">quelle montre offrir</a>.</li>
<li><strong>Pour toute la famille</strong> : une tablette partagée ou un appareil de cuisine. Voir <a href="/guide-tablette-choisir.html">quelle tablette choisir</a>.</li>
</ul></section>
<section class="panel"><h2>Fixer son budget en trois étapes</h2><ol>
<li><strong>Décidez du total avant de chercher</strong>, livraison et emballage compris.</li>
<li><strong>Pensez au cadeau à plusieurs</strong> : trois petites participations permettent souvent d’offrir un objet durable plutôt que trois gadgets.</li>
<li><strong>Comptez les accessoires indispensables</strong> : piles, carte mémoire, câble, jeu ou étui. Un cadeau inutilisable le jour même déçoit.</li>
</ol></section>
<section class="panel"><h2>Avant de commander</h2><ul>
<li>Contrôlez la date de livraison annoncée et le nom du vendeur.</li>
<li>Gardez la facture ou demandez un ticket cadeau.</li>
<li>Lisez le délai de retour : il peut être écoulé le jour où le cadeau est ouvert.</li>
<li>Regardez <a href="/boutiques-partenaires.html#codes">les codes promo de nos partenaires</a> avant de payer.</li>
</ul><p>Pour aller plus loin : <a href="/guide-cadeaux.html">notre méthode pour choisir un cadeau</a>, <a href="/guide-soldes-hiver-2027.html">les dates des soldes d’hiver 2027</a> et <a href="/guides.html">tous nos guides d’achat</a>.</p></section>"""


def gift_index(budgets_with_items, joined_ids=None):
    sections = "".join(
        f'<section class="panel"><h2><a style="color:inherit" href="/idees-cadeaux/{s}.html">{e(l)}</a></h2><div class="grid pm-cards">{"".join(gift_card(p, joined_ids) for p in items[:6])}</div>'
        f'<p><a href="/idees-cadeaux/{s}.html">Voir les {len(items)} idées →</a></p></section>'
        for s, l, _, _, items in budgets_with_items if items
    )
    # Mention gardée, mais en bas de page : en haut, la rubrique semblait vide.
    empty = "" if sections else (
        '<p class="source">Aucune offre avec prix TTC confirmé et date marchande de moins de 48 h n’est disponible actuellement. '
        'Les prix incomplets ou périmés sont masqués. Consultez le catalogue pour découvrir les produits.</p>'
    )
    body = f"""<section class="panel"><h1>Idées cadeaux par personne et par budget</h1>
<p>Un bon cadeau n’est pas forcément cher : il répond à un vrai besoin ou à un goût connu. Voici nos pistes pour un anniversaire, une naissance, la Saint-Valentin ou Noël, avec un guide pour chaque type de cadeau.</p></section>{sections}{GIFT_ADVICE}{empty}"""
    return layout("Idées cadeaux par personne et budget | Prix Bas Malin",
                  "Idées cadeaux pour un parent, un ado, un sportif ou un couple : pistes par personne, méthode pour fixer son budget et conseils pour pouvoir échanger.",
                  "/idees-cadeaux/", body, [("Accueil", "/"), ("Idées cadeaux", "/idees-cadeaux/")])



BF_BUDGETS = [
    ("moins-de-100", "Moins de 100 €", 0, 100),
    ("100-200", "De 100 à 200 €", 100, 200),
    ("200-500", "De 200 à 500 €", 200, 500),
    ("plus-de-500", "Plus de 500 €", 500, float("inf")),
]
BF_CSS = """<style>
.bf-gap{display:inline-block;margin:4px 0;padding:3px 8px;border-radius:8px;background:#e8f7ee;color:#0a7a3d;font-weight:800;font-size:12.5px}
.bf-hero{background:linear-gradient(120deg,#111827,#1f2937);color:#fff;border-radius:16px;padding:18px 16px;margin-bottom:12px}
.bf-hero h1{color:#fff}.bf-hero p{color:#dbe3ee;margin:6px 0 0}.bf-date{display:inline-block;margin-top:10px;padding:6px 10px;border-radius:999px;background:#ff650b;color:#fff;font-weight:900;font-size:14px}
.bf-jump{display:flex;flex-wrap:wrap;gap:8px;margin-top:12px}.bf-jump a{padding:8px 12px;border-radius:999px;background:#fff;color:#111827;font-weight:800;text-decoration:none;font-size:14px}
.bf-grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(145px,1fr));gap:10px}
.bf-card{display:flex;flex-direction:column;border:1px solid #e3e7ee;border-radius:12px;overflow:hidden;background:#fff}
.bf-card .visual{border-radius:0;aspect-ratio:4/3}.bf-card .c{padding:8px 10px 10px;display:flex;flex-direction:column;gap:3px;flex:1}
.bf-card small{color:#6b7280;font-size:12px}.bf-card b{font-size:14.5px;line-height:1.3}.bf-card strong{color:#f05a00;font-size:19px}
.bf-card .bf-actions{display:flex;flex-direction:column;gap:6px;margin-top:auto;padding-top:6px}.bf-card .bf-actions a{min-height:40px!important;font-size:13px!important;padding:8px 6px!important}
</style>"""
BF_SCRIPT = """<script>(function(){var el=document.getElementById("bf-countdown");if(!el)return;var start=Date.UTC(2026,10,26,23),end=Date.UTC(2026,11,1,23),now=Date.now();
if(now<start){var d=Math.ceil((start-now)/864e5);el.textContent="Black Friday dans "+d+" jour"+(d>1?"s":"")+" · vendredi 27 novembre";}
else if(now<end){el.textContent="C’est le Black Friday · jusqu’au Cyber Monday 30 novembre";}
else{el.textContent="Black Friday terminé · les prix relevés restent consultables";}})();</script>"""


def bf_recent_offers(p, today=None):
    """Relevés réellement datés des 7 derniers jours, par rapport au jour du rendu."""
    today = today or datetime.now(timezone.utc).date()
    if isinstance(today, str):
        today = date.fromisoformat(today)
    cutoff = (today - timedelta(days=RECENT_OFFER_DAYS)).isoformat()
    end = today.isoformat()
    return sorted(
        (o for o in (p.get("offers") or [])
         if cutoff <= str(o.get("date") or "")[:10] <= end and o.get("merchant") not in REFURBISHED),
        key=lambda o: (o["price_eur"], o["merchant"]),
    )


def bf_price_label(offer, today=None):
    """Évite d'appeler « récent » un relevé de plus de 7 jours au jour du rendu."""
    today = today or datetime.now(timezone.utc).date()
    if isinstance(today, str):
        today = date.fromisoformat(today)
    observed = date.fromisoformat(str(offer["date"])[:10])
    age_days = (today - observed).days
    if age_days < 0:
        return "Date de relevé à vérifier"
    if age_days <= RECENT_OFFER_DAYS:
        return "Prix relevé récemment · à confirmer"
    return "Prix historique · à confirmer chez le marchand"


def bf_card(p, today=None, best_override=None):
    """Carte sans prix ni relevé (conformité Amazon Partenaires)."""
    url, label, _ = amazon_link(p)
    return (f'<article class="bf-card">{visual(p)}<div class="c"><small>{e(p["category_label"])}</small><b>{e(p["name"])}</b>'
            f'<div class="bf-actions"><a class="pm-btn pm-btn-compare pm-btn-block" href="/prix/{e(p["id"])}.html">Où l’acheter</a>'
            f'<a class="pm-btn pm-btn-amazon pm-btn-block" href="{e(url)}" target="_blank" rel="sponsored nofollow noopener">{e(label)}</a></div></div></article>')


def bf_selection(sheets, lo, hi, limit=8):
    items = [p for p in sheets if p.get("offers") and lo <= best_recent(p)["price_eur"] < hi]
    # Les produits suivis chez le plus de marchands d'abord (les plus recherchés), photo réelle en priorité.
    items.sort(key=lambda p: (not p.get("image"), -p["offer_count"], best_recent(p)["price_eur"], p["id"]))
    return items[:limit]


def recent_gap(p, today=None):
    """Écart entre marchands calculé uniquement sur les 7 derniers jours calendaires."""
    recent = bf_recent_offers(p, today=today)
    if len(recent) < 3:
        return 0.0
    return round(recent[-1]["price_eur"] - recent[0]["price_eur"], 2)


def bf_gap_section(sheets, limit=8, today=None):
    """Les produits où choisir le bon marchand fait économiser le plus sur les 7 derniers jours."""
    today = today or datetime.now(timezone.utc).date()
    items = [
        p for p in sheets
        if recent_gap(p, today=today) >= 10
        and recent_gap(p, today=today) <= 0.5 * bf_recent_offers(p, today=today)[0]["price_eur"]
    ]
    items.sort(key=lambda p: (not p.get("image"), -recent_gap(p, today=today), p["id"]))
    items = items[:limit]
    if not items:
        return ""
    cards = "".join(
        bf_card(p, today=today, best_override=bf_recent_offers(p, today=today)[0]).replace('<small>Prix relevé récemment · à confirmer</small>',
                           f'<span class="bf-gap">Jusqu’à {euro(recent_gap(p, today=today))} d’écart entre marchands</span><small>Prix relevé récemment · à confirmer</small>', 1)
        for p in items)
    return ('<section class="panel" id="ecarts"><h2>Le bon marchand fait la différence</h2>'
            '<p>Même produit, prix très différents selon le vendeur : écarts entre le moins cher et le plus cher des relevés de la dernière semaine.</p>'
            f'<div class="bf-grid">{cards}</div></section>')


def partner_codes_section(today=None):
    """Codes promo officiels des campagnes partenaires, affichés seulement pendant leur période."""
    path = ROOT / "data" / "partner-codes.json"
    if not path.exists():
        return ""
    today = today or date.today().isoformat()
    codes = [c for c in json.loads(path.read_text(encoding="utf-8")).get("codes", [])
             if c.get("code") and c.get("url", "").startswith("https://") and c.get("end", "") >= today]
    if not codes:
        return ""
    cards = "".join(
        f'<div class="card pm-code" data-start="{e(c["start"])}" data-end="{e(c["end"])}"><div class="c">'
        f'<small>{e(c["merchant"])} · {"sans date de fin annoncée" if c.get("end_unannounced") else "du " + date_fr(c["start"]) + " au " + date_fr(c["end"])}</small>'
        f'<b>{e(c["description"])}</b><strong>Code : <code>{e(c["code"])}</code> ({e(c["discount"])})</strong>'
        f'<a class="buy" href="{e(c["url"])}" target="_blank" rel="sponsored nofollow noopener">Voir l’offre ↗</a></div></div>'
        for c in codes)
    script = ('<script>(function(){var d=new Date().toISOString().slice(0,10);'
              'document.querySelectorAll(".pm-code").forEach(function(el){'
              'if(d<el.dataset.start){el.querySelector("strong").textContent="Code disponible à partir du "+el.dataset.start.split("-").reverse().join("/");}'
              'if(d>el.dataset.end){el.remove();}});})();</script>')
    return (f'<section class="panel" id="codes-promo"><h2>Codes promo officiels de nos partenaires</h2>'
            f'<div class="grid pm-cards">{cards}</div>'
            f'<p class="source">Codes fournis par les marchands dans leurs campagnes officielles. Conditions et validité chez le marchand. Lien affilié.</p></section>{script}')


CYBER_MONDAY = {
    "path": "/cyber-monday.html",
    "crumb": "Cyber Monday 2026",
    "title": "Cyber Monday 2026 : high-tech par budget | Prix Bas Malin",
    "h1": "Cyber Monday 2026 : notre sélection high-tech par budget",
    "date": "Lundi 30 novembre 2026 · après le Black Friday du 27 novembre",
    "lead": "Cyber Monday 2026",
    "faq": [
        ("Quand a lieu le Cyber Monday 2026 ?", "Le lundi 30 novembre 2026, trois jours après le Black Friday du vendredi 27 novembre. Certaines offres durent tout le week-end."),
        ("Où voir le prix ?", "Le prix et la disponibilité sont affichés par chaque marchand : ouvrez le lien de la boutique."),
    ],
}


def cyber_monday_page(sheets, today=None):
    return black_friday_page(sheets, today=today, event=CYBER_MONDAY)


def black_friday_page(sheets, today=None, event=None):
    today = today or datetime.now(timezone.utc).date()
    groups = [(slug, label, bf_selection(sheets, lo, hi)) for slug, label, lo, hi in BF_BUDGETS]
    groups = [g for g in groups if g[2]]
    latest = max((p.get("last_date") or "") for p in sheets)
    jump = "".join(f'<a href="#{slug}">{e(label)}</a>' for slug, label, _ in groups)
    sections = "".join(
        f'<section class="panel" id="{slug}"><h2>{e(label)}</h2><div class="bf-grid">{"".join(bf_card(p, today=today) for p in items)}</div></section>'
        for slug, label, items in groups)
    count = sum(len(items) for _, _, items in groups)
    popular_products = [
        ("ps5-slim", "PS5 Slim (édition disque)"),
        ("ps5-pro", "PS5 Pro"),
        ("gta-6-ps5", "GTA 6 (PS5)"),
        ("switch-2", "Nintendo Switch 2"),
        ("airpods-pro-3", "AirPods Pro 3"),
        ("iphone-17", "iPhone 17"),
    ]
    available_ids = {p.get("id") for p in sheets}
    popular_links = "".join(
        f'<a href="/prix/{e(product_id)}.html">{e(label)}</a>'
        for product_id, label in popular_products if product_id in available_ids
    )
    popular_section = (
        '<section class="panel" id="references-a-suivre"><h2>Produits les plus demandés</h2>'
        '<p>Où acheter PS5, GTA 6, Nintendo Switch 2, AirPods Pro 3 et iPhone 17.</p>'
        f'<div class="bf-jump">{popular_links}</div>'
        '<p>Le <a href="/catalogue.html">catalogue marchand</a> présente aussi des références Decathlon issues du flux Rakuten ; '
        'les prix des flux sont datés et affichés « à confirmer ».</p></section>'
    )
    faq = [
        ("Quand a lieu le Black Friday 2026 ?", "Le vendredi 27 novembre 2026, suivi du Cyber Monday le lundi 30 novembre. Beaucoup de marchands lancent leurs offres plusieurs jours avant."),
        ("Comment savoir si une promotion est réelle ?", "En France, une réduction affichée doit être calculée à partir du prix le plus bas des 30 derniers jours chez ce vendeur. Comparez aussi chez plusieurs marchands."),
    ]
    if event:
        faq = event["faq"]
    faq_html = "".join(f"<dt>{e(q)}</dt><dd>{e(a)}</dd>" for q, a in faq)
    ld = [
        {"@context": "https://schema.org", "@type": "FAQPage",
         "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in faq]},
        {"@context": "https://schema.org", "@type": "ItemList", "name": "Sélection high-tech " + (event["lead"] if event else "Black Friday 2026"),
         "itemListElement": [{"@type": "ListItem", "position": i + 1, "url": f"{SITE}/prix/{p['id']}.html", "name": p["name"]}
                             for i, p in enumerate(p for _, _, items in groups for p in items)]},
    ]
    lead = event["lead"] if event else "Black Friday 2026"
    h1 = event["h1"] if event else "Black Friday 2026 : notre sélection high-tech par budget"
    date_line = event["date"] if event else "Vendredi 27 novembre 2026 · Cyber Monday le 30 novembre"
    sibling = ('<a href="/black-friday.html">Black Friday 2026</a>' if event
               else '<a href="/cyber-monday.html">Cyber Monday 2026</a>')
    extra = BF_CSS + "\n" + "\n".join(f'<script type="application/ld+json">{json.dumps(x, ensure_ascii=False)}</script>' for x in ld) + "\n"
    body = f"""<section class="bf-hero"><h1>{e(h1)}</h1>
<p>{count} produits très demandés, classés par budget. Le prix et la disponibilité sont ceux affichés par le marchand.</p>
<span class="bf-date"{"" if event else ' id="bf-countdown"'}>{e(date_line)}</span>
<div class="bf-jump">{jump}{sibling}</div></section>
{popular_section}{partner_codes_section()}{sections}
<section class="panel"><h2>Éviter les fausses promotions</h2><p>Préparez votre liste et comparez les boutiques depuis la fiche de chaque produit. Notre guide détaille la méthode : <a href="/guide-black-friday-2026.html">Black Friday 2026 : repérer les vraies bonnes affaires</a>.</p>
<p>Vous cherchez des idées cadeaux ? <a href="/idees-cadeaux/">Idées cadeaux par budget</a> · <a href="/prix/">Tout le comparateur</a></p></section>
<section class="panel"><h2>Questions fréquentes</h2><dl>{faq_html}</dl></section>
<p class="source">Liens affiliés : Prix Bas Malin peut percevoir une commission, sans surcoût pour vous.</p>
{ART_SCRIPT}{BF_SCRIPT}"""
    if event:
        return layout(event["title"],
                      fit_description(f"{lead} : où acheter PS5, GTA 6, Switch 2, AirPods Pro 3 et iPhone 17, plus {count} produits par budget."),
                      event["path"], body, [("Accueil", "/"), (event["crumb"], event["path"])], extra,
                      og_image="/assets/og-black-friday.jpg")
    return layout("Black Friday 2026 : high-tech par budget | Prix Bas Malin",
                  fit_description(f"Black Friday 2026 : où acheter PS5, GTA 6, Switch 2, AirPods Pro 3 et iPhone 17, plus {count} produits par budget."),
                  "/black-friday.html", body, [("Accueil", "/"), ("Black Friday 2026", "/black-friday.html")], extra,
                  og_image="/assets/og-black-friday.jpg")


def build():
    sheets_data = json.loads(SHEETS.read_text(encoding="utf-8"))
    sheets = sheets_data["products"]
    period = sheets_data["dataset_period"]
    deals = json.loads(DEALS.read_text(encoding="utf-8")) if DEALS.exists() else {"gifts": []}
    joined_ids = load_joined_ids()
    ai_guides = load_ai_guides()
    editorial = load_editorial()
    files = {}
    for p in sheets:
        files[f"prix/{p['id']}.html"] = product_page(p, sheets, period, ai_guides.get(p["id"]), editorial=editorial.get(p["id"]))
    groups = []
    for cat in dict.fromkeys(s["category"] for s in sheets):
        items = [s for s in sheets if s["category"] == cat]
        label = items[0]["category_label"]
        slug, page = category_page(cat, label, items)
        files[f"prix/{slug}.html"] = page
        groups.append((cat, label, items))
    files["prix/index.html"] = index_page(groups, len(sheets))
    files["black-friday.html"] = black_friday_page(sheets)
    files["cyber-monday.html"] = cyber_monday_page(sheets)
    budgets = []
    reference_time = datetime.now(timezone.utc)
    for slug, label, lo, hi in GIFT_BUDGETS:
        items = gift_items(deals, lo, hi, now=reference_time)
        budgets.append((slug, label, lo, hi, items))
    for slug, label, lo, hi, items in budgets:
        if items:
            files[f"idees-cadeaux/{slug}.html"] = gift_page(slug, label, items, budgets, joined_ids)
    files["idees-cadeaux/index.html"] = gift_index(budgets, joined_ids)
    return files


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    files = build()
    stale = []
    for rel, text in files.items():
        path = ROOT / rel
        if args.check:
            if not path.exists() or path.read_text(encoding="utf-8") != text:
                stale.append(rel)
            continue
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    if not args.check:
        # Supprimer les pages de produits qui n'existent plus dans les données.
        for folder in ("prix", "idees-cadeaux"):
            for old in (ROOT / folder).glob("*.html"):
                if f"{folder}/{old.name}" not in files:
                    old.unlink()
        print(f"{len(files)} fichiers générés (pages produits, catégories, idées cadeaux)")
        return 0
    if stale:
        print("Pages SEO à régénérer : " + ", ".join(stale[:5]), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
