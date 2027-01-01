#!/usr/bin/env python3
"""Vitrine du haut de la page d'accueil (style de la maquette du propriétaire), générée à partir
des vraies données du site.

- Aucun prix ni remise inventés : chaque montant vient d'un relevé PrixTracker daté
  (data/fiches-produits.json) et est affiché avec sa date et son marchand.
- Photos : uniquement des images déjà autorisées sur le site (photos libres de droits créditées,
  photos des flux marchands autorisés, mascotte du propriétaire).
- Le bloc est inséré dans index.html entre les marqueurs <!-- pm-showcase --> et
  <!-- /pm-showcase --> ; --check vérifie qu'il est à jour.
"""
import re
import argparse
import datetime as dt
import html
import json
import sys
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_seo_pages as seo  # noqa: E402  (noms de marchands, liens Amazon, formats)

ROOT = Path(__file__).resolve().parents[1]
INDEX = ROOT / "index.html"
START, END = "<!-- pm-showcase -->", "<!-- /pm-showcase -->"
ANCHOR = '<main class="wrap" id="main-content" tabindex="-1">'
e = lambda s: html.escape(str(s), quote=True)

TOP_IDS = ["airpods-4", "manette-switch-pro", "macbook-air-13-m5", "playstation-vr2", "iphone-17"]
TOP_COUNT = 6
COMPARE_ID = "airpods-4"
# Rubrique « s'arrache » : sélections éditoriales qui tournent chaque semaine pour que l'accueil ne se fige pas.
# Demande du propriétaire (01/01/2027) : ne plus laisser en permanence PS5 Slim, PlayStation Portal et Switch.
POPULAR_ROTATION = [
    ["iphone-fold", "ecovacs-deebot-t90-pro-omni", "jbl-xtreme-5", "dualsense-edge", "rowenta-x-force-flex-16-60", "galaxy-s26"],
    ["galaxy-s26-plus", "joy-con-2", "jbl-clip-5", "switch-2-mario-kart", "ecovacs-deebot-t90-pro-omni", "rowenta-silence-force-ro7457ea"],
    ["galaxy-s26-ultra", "jbl-go-5", "manette-switch-2-pro", "iphone-fold", "rowenta-x-force-flex-16-60", "dualsense"],
]
# iPhone 15 : photos amateur, écartées de l’accueil (consigne du propriétaire du 23/11/2026).
RESTED_IDS = {"ps5-slim", "playstation-portal", "switch", "iphone-15", "iphone-15-pro", "iphone-15-pro-max"}


def popular_ids(ref_date):
    """Sélection de la semaine, calée sur la date du dernier relevé (résultat reproductible)."""
    monday = dt.date.fromisoformat(ref_date).toordinal() - 1
    first = dt.date(2026, 12, 28).toordinal() - 1
    return POPULAR_ROTATION[((monday // 7) - (first // 7)) % len(POPULAR_ROTATION)]
# Écarts et « plus bas prix » calculés uniquement sur des relevés récents : un prix vieux de
# plusieurs semaines ou un produit reconditionné fausserait la comparaison avec le neuf.
FRESH_DAYS = 3
REFURBISHED = seo.REFURBISHED


def fresh_view(p, ref_date):
    """Copie de la fiche limitée aux relevés neufs des FRESH_DAYS derniers jours."""
    cutoff = (dt.date.fromisoformat(ref_date) - dt.timedelta(days=FRESH_DAYS)).isoformat()
    offers = sorted((o for o in p.get("offers") or []
                     if o.get("date", "") >= cutoff and o.get("merchant") not in REFURBISHED),
                    key=lambda o: (o["price_eur"], o["merchant"]))
    if len(offers) < 2:
        return None
    prices = [o["price_eur"] for o in offers]
    return {**p, "offers": offers, "offer_count": len(offers),
            "min_price_eur": min(prices), "max_price_eur": max(prices),
            "last_date": max(o["date"] for o in offers)}


def first_image(items, category, prefix=("https://",)):
    for p in sorted(items, key=lambda x: str(x.get("id"))):
        img = str(p.get("image") or "")
        if p.get("category") == category and img.startswith(prefix):
            return img
    return ""


def categories():
    return [
        ("Idées<br>cadeaux", "/idees-cadeaux/", "idees-cadeaux"),
        ("High-Tech<br>& Multimédia", "/high-tech.html", "high-tech"),
        ("Maison<br>& Déco", "/maison-deco.html", "maison-deco"),
        ("Beauté<br>& Santé", "/catalogue.html?cat=beauty", "beaute-sante"),
        ("Mode<br>& Accessoires", "/mode.html", "mode"),
        ("Sport<br>& Loisirs", "/catalogue.html?cat=sport", "sport-loisirs"),
        ("Bébé<br>& Enfant", "/catalogue.html?cat=kids", "bebe-enfant"),
        ("Auto<br>& Moto", "/catalogue.html?cat=auto", "auto-moto"),
        ("Bricolage<br>& Jardin", "/catalogue.html?q=bricolage", "bricolage-jardin"),
        ("Électroménager", "/catalogue.html?q=%C3%A9lectrom%C3%A9nager", "electromenager"),
    ]


ICONS = {
    "idees-cadeaux": '<rect x="3" y="9" width="18" height="12" rx="1.5"/><path d="M12 9v12M3 13h18M12 9C10 4 6 5 7 7.5 8 9 12 9 12 9Zm0 0c2-5 6-4 5-1.5C16 9 12 9 12 9Z"/>',
    "high-tech": '<path d="M4 14v-2a8 8 0 0 1 16 0v2"/><rect x="3" y="14" width="4" height="6" rx="1.5"/><rect x="17" y="14" width="4" height="6" rx="1.5"/>',
    "maison-deco": '<path d="M4 11V8a3 3 0 0 1 3-3h10a3 3 0 0 1 3 3v3"/><path d="M2 12a2 2 0 0 1 4 0v3h12v-3a2 2 0 0 1 4 0v6H2z"/><path d="M5 18v2M19 18v2"/>',
    "beaute-sante": '<rect x="6" y="9" width="12" height="12" rx="3"/><path d="M10 9V6h4v3M9 3h6v3H9z"/>',
    "mode": '<path d="M8 3 3 6l2 5 3-1v11h8V10l3 1 2-5-5-3a4 4 0 0 1-8 0Z"/>',
    "sport-loisirs": '<path d="M7 7v10M17 7v10M4 9v6M20 9v6M7 12h10"/>',
    "bebe-enfant": '<circle cx="12" cy="13" r="6"/><circle cx="6.5" cy="7" r="2.5"/><circle cx="17.5" cy="7" r="2.5"/><path d="M10 12h.01M14 12h.01M10.5 15.5c.9.7 2.1.7 3 0"/>',
    "auto-moto": '<path d="M3 16v-3l2-5a2 2 0 0 1 2-1h10a2 2 0 0 1 2 1l2 5v3"/><path d="M3 13h18M3 16h18"/><circle cx="7" cy="17.5" r="1.8"/><circle cx="17" cy="17.5" r="1.8"/>',
    "bricolage-jardin": '<path d="M3 7h12l2 3h4v3h-4l-2 3H9v5H6v-5H3z"/>',
    "electromenager": '<rect x="5" y="3" width="14" height="18" rx="2"/><path d="M5 9h14M9 6h.01M12 6h.01"/><circle cx="12" cy="15" r="3"/>',
}


def icon(slug, cls):
    return f'<svg class="{cls}" viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round">{ICONS[slug]}</svg>'


def offer_card(p):
    offers = p["offers"]
    best = offers[0]
    rows = "".join(
        f'<li class="{"b" if i == 0 else ""}"><span>{e(seo.merchant_name(o["merchant"]))}</span><b>{seo.euro(o["price_eur"])}</b></li>'
        for i, o in enumerate(offers[:3]))
    return (f'<article class="pmx-card"><span class="pmx-badge">{p["offer_count"]} marchands relevés</span>'
            f'<a class="pmx-ph" href="/prix/{e(p["id"])}.html"><img src="{e(p["image"])}" alt="{e(p["name"])}" loading="lazy" decoding="async"></a>'
            f'<h3>{e(p["name"])}</h3><small>Plus bas prix relevé</small><strong>{seo.euro(best["price_eur"])}</strong>'
            f'<small>chez {e(seo.merchant_name(best["merchant"]))} · le {seo.date_fr(best["date"])}</small>'
            f'<ul>{rows}</ul><a class="pmx-go" href="/prix/{e(p["id"])}.html">Voir les boutiques →</a></article>')


def compare_block(p):
    best = p["offers"][0]
    rows = "".join(
        f'<li><span class="m">{e(seo.merchant_name(o["merchant"]))}</span>'
        f'{"<em>Plus bas relevé</em>" if i == 0 else "<em class=\"x\"></em>"}'
        f'<b>{seo.euro(o["price_eur"])}</b><small>{seo.date_fr(o["date"])}</small>'
        f'<a href="/prix/{e(p["id"])}.html">Boutiques →</a></li>'
        for i, o in enumerate(p["offers"][:4]))
    gap = p["max_price_eur"] - p["min_price_eur"]
    return f"""<section class="pmx-sec pmx-compare" aria-labelledby="pmx-compare-t">
<div class="pmx-head"><h2 id="pmx-compare-t">📊 Comparatif de prix <span>relevés</span></h2><small>Un exemple réel : prix communiqués par les marchands et datés</small></div>
<div class="pmx-cmp"><div class="pmx-cmp-p"><img src="{e(p["image"])}" alt="{e(p["name"])}" loading="lazy"><div><h3>{e(p["name"])}</h3><small>{p["offer_count"]} marchands relevés ces {FRESH_DAYS} derniers jours</small><a class="pmx-btn" href="/prix/{e(p["id"])}.html">Voir les boutiques</a></div></div>
<ul class="pmx-cmp-l">{rows}</ul>
<div class="pmx-cmp-g"><small>Écart entre marchands</small><strong>{seo.euro(gap)}</strong><small>entre le plus bas et le plus haut relevé ces {FRESH_DAYS} derniers jours</small><small>Plus bas relevé : {seo.euro(best["price_eur"])} le {seo.date_fr(best["date"])}</small></div></div>
</section>"""


CSS = """<style id="pm-showcase-style">
.hero-reference{display:none!important}
.pmx{--o:#ff650b;--o2:#ff8a2b;--card:#121a26;--line:#263142;--mut:#9aa6b8;color:#fff;margin:6px 0 4px}
.pmx-hero{position:relative;min-height:330px;border-radius:18px;overflow:hidden;background:#0b0e14;border:1px solid var(--line);display:flex;flex-direction:column;justify-content:space-between}
.pmx-hero-img{position:absolute;right:0;top:0;height:100%;width:68%;object-fit:cover;-webkit-mask-image:linear-gradient(90deg,transparent 0,#000 30%);mask-image:linear-gradient(90deg,transparent 0,#000 30%)}
.pmx-hero-txt{position:relative;padding:30px 28px 10px;max-width:560px}
.pmx-hero .t{font:900 clamp(30px,4.4vw,50px)/1.04 Inter,system-ui,sans-serif;letter-spacing:-1.5px;margin:0;text-shadow:0 2px 18px #000a}
.pmx-hero .t span{color:var(--o)}
.pmx-hero-txt p:not(.t){color:#e5e9f0;font-size:clamp(14px,1.5vw,17px);margin:12px 0 18px;line-height:1.45;text-shadow:0 1px 10px #000}
.pmx-cta{display:flex;gap:10px;flex-wrap:wrap}
.pmx-btn{display:inline-flex;align-items:center;min-height:46px;padding:0 20px;border-radius:10px;background:linear-gradient(100deg,var(--o2),var(--o));color:#fff!important;font-weight:850;text-decoration:none}
.pmx-btn.ghost{background:#000a;border:1px solid #ffffff44}
.pmx-trust{position:relative;display:flex;flex-wrap:wrap;gap:10px 26px;padding:12px 28px 18px;color:#e5e9f0;font-size:12.5px;font-weight:700;line-height:1.2}
.pmx-trust span{display:flex;align-items:center;gap:8px;text-shadow:0 1px 8px #000}
.pmx-trust i{display:grid;place-items:center;width:30px;height:30px;border-radius:50%;border:2px solid #fff;font-style:normal;font-size:15px}
.pmx-sec{margin:22px 0 6px}
.pmx-promo-card h3{margin:6px 0;font-size:15px;line-height:1.3}.pmx-promo-code{margin:4px 0 10px;font-size:14px}.pmx-promo-code b{display:inline-block;padding:3px 8px;border:2px dashed #ff7a1a;border-radius:7px;color:#ff7a1a;letter-spacing:.04em}
.pmx-hero+.pmx-sec{margin-top:8px}
.pmx-head{display:flex;justify-content:space-between;align-items:baseline;gap:10px;flex-wrap:wrap;margin-bottom:10px}
.pmx-head h2{margin:0;font:900 clamp(21px,2.4vw,28px)/1.15 Inter,system-ui,sans-serif;letter-spacing:-.6px;color:#fff}
.pmx-head h2 span{color:var(--o)}.pmx-head small{color:var(--mut);font-size:13px;width:100%}
.pmx-head a{color:var(--o2);font-weight:800;text-decoration:none;font-size:14px}
.pmx-rail{display:grid;grid-auto-flow:column;gap:12px;overflow-x:auto;scroll-snap-type:x mandatory;padding-bottom:6px;-webkit-overflow-scrolling:touch}
.pmx-cats{grid-auto-columns:minmax(96px,1fr);gap:8px}
.pmx-cat{display:flex;flex-direction:column;border-radius:12px;overflow:hidden;scroll-snap-align:start;border:1px solid var(--line);background:#141b27;text-decoration:none}
.pmx-cat img{width:100%;aspect-ratio:4/5;object-fit:cover;transition:transform .3s}
.pmx-cat:hover img{transform:scale(1.05)}
.pmx-cat b{display:flex;align-items:center;justify-content:center;min-height:38px;padding:5px 4px;color:#fff;font-size:12.5px;line-height:1.15;text-align:center;font-weight:700}
.pmx-offers{grid-auto-columns:minmax(200px,1fr)}
.pmx-card{position:relative;display:flex;flex-direction:column;gap:3px;padding:10px;border-radius:16px;background:var(--card);border:1px solid var(--line);scroll-snap-align:start}
.pmx-badge{position:absolute;top:16px;left:16px;z-index:1;padding:4px 9px;border-radius:8px;background:#e5261e;font-size:12px;font-weight:900}
.pmx-gap{align-self:stretch;margin:4px 0 2px;padding:5px 8px;border-radius:8px;background:#16a34a;color:#fff;font-size:12px;font-weight:850;text-align:center}
.pmx-ph{display:block;aspect-ratio:1;border-radius:12px;overflow:hidden;background:#fff;margin-bottom:6px}
.pmx-ph img{width:100%;height:100%;object-fit:contain;padding:8px;box-sizing:border-box}
.pmx-pick .pmx-ph{background:#fff}.pmx-pick .pmx-ph img{object-fit:contain}.pmx-pick h3{display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}
.pmx-card h3{margin:0;font-size:15px;line-height:1.25;color:#fff}
.pmx-card small{color:var(--mut);font-size:12px}
.pmx-card strong{color:#ff3b30;font-size:26px;font-weight:900;line-height:1.05}
.pmx-card ul,.pmx-cmp-l{list-style:none;margin:6px 0;padding:0}
.pmx-card li{display:flex;justify-content:space-between;gap:8px;padding:5px 2px;border-top:1px solid var(--line);font-size:13px;color:#dbe3ee}
.pmx-card li.b b{color:#ff3b30}
.pmx-gta{display:grid;grid-template-columns:1.2fr .8fr;align-items:center;gap:24px;padding:24px;border:1px solid #ff7b32;border-radius:20px;overflow:hidden;background:radial-gradient(ellipse at 82% 50%,#ff6a1a33,transparent 58%),linear-gradient(120deg,#10131b,#1b1010);box-shadow:0 12px 30px #0005}
.pmx-gta-copy{position:relative;z-index:1}.pmx-gta-kicker{display:inline-flex;align-items:center;gap:7px;padding:6px 10px;border:1px solid #ff8a45;border-radius:999px;color:#ffb36c;font-size:12px;font-weight:900;text-transform:uppercase;letter-spacing:.07em}
.pmx-gta h2{margin:12px 0 8px;color:#fff;font-size:clamp(25px,3vw,38px);line-height:1.06;letter-spacing:-.7px}.pmx-gta h2 span{color:#ff741d}.pmx-gta p{max-width:620px;margin:0 0 16px;color:#e0e5ed;line-height:1.5}.pmx-gta-price{display:flex;align-items:baseline;gap:9px;margin:0 0 16px;color:#c5ceda;font-size:13px}.pmx-gta-price strong{color:#fff;font-size:26px;font-weight:900}.pmx-gta-actions{display:flex;flex-wrap:wrap;gap:9px}.pmx-gta-actions a{display:inline-flex;align-items:center;justify-content:center;min-height:42px;padding:0 15px;border-radius:10px;background:#ff741d;color:#fff;text-decoration:none;font-weight:900}.pmx-gta-actions a.secondary{border:1px solid #626875;background:#11141b}.pmx-gta-console{display:flex;justify-content:center;align-items:center;min-height:210px;border-radius:16px;background:radial-gradient(ellipse at 50% 70%,#fff2,transparent 65%)}.pmx-gta-console img{display:block;width:min(100%,360px);max-height:230px;object-fit:contain;filter:drop-shadow(0 18px 22px #000b)}.pmx-gta-art{position:relative;flex-direction:column;gap:6px;text-decoration:none}.pmx-gta-art img{width:100%;max-height:none;height:auto;aspect-ratio:16/9;object-fit:cover;border-radius:14px;filter:none;box-shadow:0 14px 28px #000a}.pmx-gta-art small{align-self:flex-end;color:#9aa3b2;font-size:11px}
@media(max-width:680px){.pmx-gta{grid-template-columns:1fr;gap:4px;padding:18px}.pmx-gta h2{font-size:27px}.pmx-gta-console{grid-row:1;min-height:145px}.pmx-gta-console img{max-height:160px;width:min(85%,300px)}.pmx-gta-actions a{flex:1 1 150px}}
.pmx-go{margin-top:auto;display:flex;justify-content:center;align-items:center;min-height:40px;border-radius:10px;background:linear-gradient(100deg,var(--o2),var(--o));color:#fff!important;font-weight:850;text-decoration:none;font-size:14px}
.pmx-ban{display:grid;grid-template-columns:repeat(3,1fr);gap:12px}
.pmx-noel{display:grid;grid-template-columns:repeat(6,minmax(0,1fr));gap:10px}.pmx-noel a{display:flex;flex-direction:column;gap:4px;padding:14px;border-radius:14px;background:linear-gradient(140deg,#1a2230,#2a1a10);border:1px solid #5a3412;color:#fff;text-decoration:none}.pmx-noel b{font-size:15px}.pmx-noel small{color:#c9d3e0;font-size:12px}.pmx-noel a:hover{border-color:#ff7a1a}
@media(max-width:1000px){.pmx-noel{grid-template-columns:repeat(3,minmax(0,1fr))}}@media(max-width:560px){.pmx-noel{grid-template-columns:repeat(2,minmax(0,1fr))}}
.pmx-b{position:relative;display:flex;flex-direction:column;justify-content:center;min-height:150px;padding:16px 18px;border-radius:14px;overflow:hidden;text-decoration:none;color:#fff;border:1px solid var(--line)}
.pmx-b.c1{background:linear-gradient(110deg,#5a1030,#2a0a18)}.pmx-b.c2{background:linear-gradient(110deg,#0f2550,#0a1430)}.pmx-b.c3{background:linear-gradient(110deg,#4a2a12,#24140a)}
.pmx-b img{position:absolute;right:0;top:0;width:52%;height:100%;object-fit:cover;-webkit-mask-image:linear-gradient(90deg,transparent,#000 35%);mask-image:linear-gradient(90deg,transparent,#000 35%)}
.pmx-b b,.pmx-b small,.pmx-b span{position:relative}
.pmx-b b{font-size:21px;font-weight:900}.pmx-b small{color:#e5e9f0;max-width:58%;margin:3px 0 12px;font-size:13px}
.pmx-b span{align-self:flex-start;padding:9px 14px;border-radius:9px;background:var(--o);font-weight:850;font-size:13px}
.pmx-cmp{display:grid;grid-template-columns:1fr 1.5fr .9fr;gap:12px;align-items:stretch}
.pmx-cmp>*{border-radius:16px;background:var(--card);border:1px solid var(--line);padding:14px}
.pmx-cmp-p{display:flex;gap:12px;align-items:center}.pmx-cmp-p img{width:120px;height:120px;border-radius:12px;object-fit:cover;background:#fff}
.pmx-cmp-p h3{margin:0 0 4px;font-size:17px}.pmx-cmp-p small{color:var(--mut);display:block;margin-bottom:10px}
.pmx-cmp-l li{display:grid;grid-template-columns:1fr auto auto auto auto;align-items:center;gap:10px;padding:8px 0;border-top:1px solid var(--line);font-size:14px}
.pmx-cmp-l li:first-child{border-top:0}.pmx-cmp-l .m{font-weight:800}.pmx-cmp-l em{font-style:normal;font-size:11px;font-weight:900;padding:3px 8px;border-radius:7px;background:#16a34a}
.pmx-cmp-l em.x{background:none;padding:0}.pmx-cmp-l b{color:#ff7a1a}.pmx-cmp-l small{color:var(--mut)}
.pmx-cmp-l a{padding:7px 10px;border-radius:9px;background:var(--o);color:#fff;font-weight:800;font-size:12px;text-decoration:none}
.pmx-cmp-g{display:flex;flex-direction:column;gap:4px}.pmx-cmp-g strong{font-size:30px;color:#22c55e;font-weight:900}.pmx-cmp-g small{color:var(--mut);font-size:12px}
.pmx-promo{display:flex;flex-wrap:wrap;gap:4px 14px;align-items:center;justify-content:space-between;margin:14px 0 0;padding:14px 18px;border-radius:14px;border:2px dashed #ffb02e;background:#1a1410;color:#fff!important;text-decoration:none}.pmx-promo b{font-size:18px}.pmx-promo span{color:#ffcf99;font-size:13.5px;font-weight:700}
.pmx-note{color:var(--mut);font-size:12px;margin:8px 2px 0}
.pmx-hero-art,.pmx-ci,.pmx-bi{display:none}
@media(min-width:1024px){html body nav.pm-old-bottom{display:none!important}}
@media(min-width:761px) and (max-width:1279px){.pmx-hero-art{width:36%!important}.pmx-hero-art .p1,.pmx-hero-art .p3{display:none!important}.pmx-hero-art .p2{left:auto!important;right:0!important;top:10%!important;bottom:auto!important;width:96px!important;height:96px!important}.pmx-hero-art .m{right:12%!important;max-height:290px!important}.pmx-hero-txt{max-width:62%}.pmx-trust{max-width:64%}}
@media(min-width:761px){
 .pmx-hero-img{display:block;position:absolute;right:0;top:0;height:100%;width:68%;object-fit:cover}
 .pmx-hero-art .p{display:none!important}
 .pmx-hero{min-height:360px;background:radial-gradient(520px 340px at 76% 52%,#ff650b40,transparent 70%),linear-gradient(120deg,#0b0f17,#141010)}
 .pmx-hero-art{display:block;position:absolute;right:1%;top:0;bottom:0;width:30%!important;z-index:2}
 .pmx-hero-art .m{position:absolute;right:6%;bottom:6px;height:88%;max-height:330px;filter:drop-shadow(0 18px 30px #000a)}
 .pmx-hero-art .p{position:absolute;width:150px;height:150px;object-fit:cover;border-radius:18px;background:#fff;border:3px solid #fff;box-shadow:0 18px 40px #000b}
 .pmx-hero-art .p1{left:4%;top:14%;transform:rotate(-7deg)}.pmx-hero-art .p2{left:22%;bottom:10%;transform:rotate(5deg)}.pmx-hero-art .p3{left:38%;top:6%;width:128px;height:128px;transform:rotate(4deg)}
 .pmx-cat img,.pmx-b img{display:none}
 .pmx-cat{background:radial-gradient(circle at 50% 38%,#ff650b33,#141b27 72%)}
 .pmx-ci{display:block;width:46%;margin:22px auto 6px;color:#ffb27a;filter:drop-shadow(0 0 10px #ff650b88)}
 .pmx-cat:hover .pmx-ci{color:#fff}
 .pmx-bi{display:block;position:absolute;right:18px;top:50%;width:96px;height:96px;transform:translateY(-50%);color:#ffffffd9;filter:drop-shadow(0 0 16px #ff650baa)}
}
@media(max-width:860px){.pmx-hero{min-height:0}.pmx-hero-img{position:relative;width:100%;height:auto;aspect-ratio:987/541;order:2;-webkit-mask-image:linear-gradient(180deg,transparent 0,#000 28%);mask-image:linear-gradient(180deg,transparent 0,#000 28%);margin-top:-30px}
 .pmx-hero-txt{order:1;padding:20px 16px 0}.pmx-trust{order:3;padding:10px 16px 14px;gap:8px 14px;font-size:11.5px}.pmx-trust i{width:26px;height:26px;font-size:13px}
 .pmx-ban{grid-template-columns:1fr;gap:8px}.pmx-b{min-height:112px;padding:14px}.pmx-b b{font-size:18px}
 .pmx-cmp{grid-template-columns:1fr}.pmx-cmp-p img{width:84px;height:84px}
 .pmx-cmp-l li{grid-template-columns:1fr auto auto;gap:8px}.pmx-cmp-l small,.pmx-cmp-l em{display:none}
 .pmx-offers{grid-auto-columns:47%;gap:8px}.pmx-card{padding:8px}.pmx-badge{top:12px;left:12px;font-size:11px}
 .pmx-card h3{font-size:13.5px}.pmx-card strong{font-size:21px}.pmx-card li{font-size:12px;padding:4px 1px}.pmx-gap{font-size:11px;padding:4px 6px}.pmx-go{min-height:36px;font-size:13px}
 .pmx-cats{grid-auto-columns:23%;gap:6px}.pmx-cat b{font-size:11px;min-height:34px}}
@media(max-width:760px){.pmx-hero-art{display:block!important;position:absolute;right:6px;bottom:44px;width:38%;max-width:170px;height:auto;z-index:2;pointer-events:none}.pmx-hero-art .p{display:none!important}.pmx-hero-art .m{display:block;width:100%;height:auto;filter:drop-shadow(0 10px 18px #000c)}}
@media(max-width:860px) and (min-width:520px){.pmx-offers{grid-auto-columns:31%}.pmx-cats{grid-auto-columns:18%}}
/* Bannière nette (23/11/2026, choix du propriétaire) : fond graphique + mascotte seule, sans photo de décor ni vignettes produits. */
.pmx-hero-img,.pmx-hero-art .p{display:none!important}
.pmx-hero-art .ph{display:none}
@media(min-width:761px){.pmx-hero-art .ph{display:flex;align-items:center;justify-content:center;position:absolute;width:190px;height:190px;padding:14px;box-sizing:border-box;background:#fff;border-radius:22px;box-shadow:0 22px 48px #000c;z-index:1}
 .pmx-hero-art .ph img{width:100%;height:100%;object-fit:contain;image-rendering:auto}
 .pmx-hero-art .ph1{left:2%;top:8%;transform:rotate(-6deg)}.pmx-hero-art .ph2{left:18%;bottom:8%;transform:rotate(4deg)}.pmx-hero-art .ph3{left:34%;top:4%;width:160px;height:160px;transform:rotate(5deg)}
 .pmx-hero-art .m{z-index:2}}
@media(min-width:761px) and (max-width:1279px){.pmx-hero-art .ph1,.pmx-hero-art .ph3{display:none}.pmx-hero-art .ph2{left:0;bottom:auto;top:10%;width:130px;height:130px}}
.pmx-hero{background:radial-gradient(520px 340px at 78% 55%,#ff650b55,transparent 70%),radial-gradient(300px 220px at 20% 120%,#ff650b22,transparent 70%),linear-gradient(120deg,#0b0f17,#151012)!important}
@media(min-width:1280px){.pmx-hero-art{width:52%!important;right:2%!important}}
@media(min-width:761px) and (max-width:1279px){.pmx-hero-art{width:44%!important}}
@media(max-width:760px){.pmx-hero{min-height:0!important}
 .pmx-hero-art{display:block!important;position:relative!important;order:2;right:auto!important;bottom:auto!important;width:100%!important;max-width:none!important;height:210px!important;margin:4px 0 0}
 .pmx-hero-art .m{position:absolute!important;right:4%;bottom:0;height:100%!important;width:auto!important}}
.pmx-hero-banner{position:relative;display:block;min-height:0;aspect-ratio:3/1;border:0;line-height:0;background:#080b10}
.pmx-hero-media{position:absolute;inset:0;display:block;overflow:hidden}
.pmx-hero-media img{display:block;width:100%;height:100%;object-fit:cover;object-position:center}
.pmx-hero-mobile-copy{position:absolute!important;width:1px;height:1px;padding:0!important;margin:-1px!important;overflow:hidden!important;clip:rect(0,0,0,0)!important;white-space:nowrap!important;border:0!important}
.pmx-hero-banner .pmx-cta{position:absolute;z-index:3;left:50%;bottom:3.5%;transform:translateX(-50%);flex-wrap:nowrap;white-space:nowrap;line-height:1}
.pmx-hero-banner .pmx-btn{min-height:42px;padding:0 16px;font-size:13px}
/* L'image de la bannière contient déjà ces atouts : sur grand écran, le bloc se superposait au titre. */
@media(min-width:561px){.pmx-hero-banner .pmx-trust{display:none}}
@media(min-width:561px) and (max-width:860px){.pmx-hero-banner .pmx-cta{bottom:2.5%}.pmx-hero-banner .pmx-btn{min-height:38px;padding:0 13px;font-size:12px}}
@media(max-width:560px){
 .pmx-hero-banner{display:grid;grid-template-columns:minmax(0,1.08fr) minmax(108px,.92fr);grid-template-areas:"copy art" "cta cta" "trust trust";align-items:center;gap:0 9px;padding:14px;border:1px solid var(--line);border-radius:16px;background:radial-gradient(ellipse at 82% 28%,#4a210f 0,transparent 58%),linear-gradient(125deg,#0b1018,#111014)}
 .pmx-hero-media{grid-area:art;position:relative;inset:auto;align-self:center;width:100%;height:176px;border-radius:12px}
 .pmx-hero-media img{object-fit:cover;object-position:left center}
 .pmx-hero-mobile-copy{grid-area:copy;position:relative!important;z-index:1;display:flex;width:auto;height:auto;padding:0!important;margin:0!important;overflow:visible!important;clip:auto!important;clip-path:none!important;white-space:normal!important;flex-direction:column;gap:7px}
 .pmx-hero-kicker{margin:0;color:#ffad69;font-size:10px;font-weight:900;letter-spacing:.13em;text-transform:uppercase}
 .pmx-hero-mobile-copy h1{margin:0;color:#fff;font-size:clamp(21px,6.1vw,27px);font-weight:950;line-height:1;letter-spacing:-.8px}
 .pmx-hero-mobile-copy h1 span{color:#ff8127}
 .pmx-hero-mobile-copy p:last-child{margin:0;color:#e3e7ed;font-size:11px;line-height:1.4}
 .pmx-hero-banner .pmx-cta{position:static;grid-area:cta;left:auto;bottom:auto;transform:none;display:grid;grid-template-columns:repeat(2,minmax(0,1fr));width:100%;max-width:none;gap:8px;margin:12px 0 0}
 .pmx-hero-banner .pmx-cta .pmx-btn{justify-content:center;min-height:42px;padding:7px 9px;font-size:12px;line-height:1.2;text-align:center;white-space:normal}
 .pmx-hero-banner .pmx-trust{grid-area:trust;display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:8px 10px;margin:12px 0 0;padding:0;color:#e5e9f0;font-size:10px;line-height:1.15}
 .pmx-hero-banner .pmx-trust span{gap:6px;text-shadow:none}
 .pmx-hero-banner .pmx-trust i{flex:none;width:24px;height:24px;border:1px solid #ff8a2b;color:#ffb347;font-size:12px}
}
@media(max-width:380px){.pmx-hero-banner{grid-template-columns:minmax(0,1.08fr) minmax(102px,.92fr);gap:0 7px;padding:12px}.pmx-hero-media{height:160px}.pmx-hero-mobile-copy h1{font-size:20px}.pmx-hero-mobile-copy p:last-child{font-size:10px}.pmx-hero-banner .pmx-cta .pmx-btn{padding:7px 6px;font-size:11px}.pmx-hero-banner .pmx-trust{font-size:9px}}
/* Photos harmonisées : même fond doux et mêmes marges dans toutes les rubriques. */
.pmx .pmx-card .pmx-ph{background:radial-gradient(circle at 50% 38%,#fff 0,#f4f6fa 52%,#dbe2ec 100%)}
.pmx .pmx-card .pmx-ph img{padding:7%;background:transparent!important;mix-blend-mode:multiply!important}
#new-arrivals .new-arrival{background:#121a26!important;border-color:#263142!important;color:#fff!important}
#new-arrivals .new-arrival h3{color:#fff!important}#new-arrivals .new-arrival p{color:#9aa6b8!important}
#new-arrivals .new-arrival-media{background:radial-gradient(circle at 50% 38%,#fff 0,#f4f6fa 52%,#dbe2ec 100%)!important}
#new-arrivals .new-arrival-media img{background:transparent!important;mix-blend-mode:multiply!important}
</style>"""


# Coups de cœur partenaires : photos de studio fournies par les marchands dans leurs flux autorisés
# (image vérifiée par data/home-deals.json) et prix du flux marchand, daté et « à confirmer ».
# Ordre commercial : gros paniers des partenaires rejoints en premier, puis les autres sélections marchandes.
PARTNER_PRIORITY = ["Fiido Technology Development Co., Ltd", "Goodwheel FR", "Jowissa", "Imou FR", "Ecovacs FR", "Mibro FR",
                    "Perfumeria Comas FR", "Al Jazeera Perfumes EU", "BlazeVideo FR"]
PARTNER_MAX_AGE_DAYS = 7
PARTNER_AUTH_MAX_AGE_HOURS = 72


def advertiser_id(url):
    """Extract the Awin advertiser MID from a feed deep-link, without guessing."""
    try:
        query = parse_qs(urlsplit(str(url or "")).query)
    except (TypeError, ValueError):
        return None
    for key in ("m", "awinmid"):
        value = query.get(key) or []
        if value and re.fullmatch(r"\d+", str(value[0])):
            return str(value[0])
    return None


def joined_ids_from_status(status, now=None):
    """Return joined MIDs only from a recent, verified status snapshot; fail closed."""
    if not isinstance(status, dict):
        return None
    try:
        fetched_at = dt.datetime.fromisoformat(str(status.get("fetched_at") or "").replace("Z", "+00:00"))
        now = now or dt.datetime.now(dt.timezone.utc)
        if now.tzinfo is None:
            now = now.replace(tzinfo=dt.timezone.utc)
        if fetched_at.tzinfo is None:
            fetched_at = fetched_at.replace(tzinfo=dt.timezone.utc)
        age = now - fetched_at
        items = status.get("joined_advertisers")
        if (status.get("status") != "ok" or status.get("programmes_check_status") != "verified"
                or not isinstance(items, list) or age < dt.timedelta(0)
                or age > dt.timedelta(hours=PARTNER_AUTH_MAX_AGE_HOURS)):
            return None
        return {str(item.get("id")) for item in items
                if isinstance(item, dict) and re.fullmatch(r"\d+", str(item.get("id") or ""))}
    except (OSError, ValueError, TypeError):
        return None


def joined_advertisers(now=None):
    try:
        status = json.loads((ROOT / "data" / "awin-sync-status.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return joined_ids_from_status(status, now)


def _sharp(url):
    """Version pleine résolution d'une image Shopify (retire _small, _medium…)."""
    url = re.sub(r"_(?:pico|icon|thumb|small|compact|medium|large|grande)(\.(?:jpe?g|png|webp)\?)", r"\1", url)
    if "cdn.shopify.com" in url and "width=" not in url:
        url += ("&" if "?" in url else "?") + "width=440"
    return url


def partner_picks(now=None):
    try:
        gifts = json.loads((ROOT / "data" / "home-deals.json").read_text(encoding="utf-8")).get("gifts") or []
        cat = json.loads((ROOT / "data" / "awin-catalogue.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return [], None
    fetched = str(cat.get("fetched_at") or "")
    try:
        fetched_at = dt.datetime.fromisoformat(fetched.replace("Z", "+00:00"))
    except ValueError:
        return [], None
    if fetched_at.tzinfo is None:
        fetched_at = fetched_at.replace(tzinfo=dt.timezone.utc)
    now = now or dt.datetime.now(dt.timezone.utc)
    if now.tzinfo is None:
        now = now.replace(tzinfo=dt.timezone.utc)
    fresh = dt.timedelta(0) <= now - fetched_at <= dt.timedelta(days=PARTNER_MAX_AGE_DAYS)
    joined = joined_advertisers(now)
    if not fresh:
        return [], fetched_at.date().isoformat()
    prices = {p.get("id"): p for p in cat.get("products") or []}
    best = {}

    # Conserver les cartes déjà validées par le contrôle d'images existant.
    for g in gifts:
        p = prices.get(g.get("id")) or {}
        try:
            price = float(p.get("priceValue"))
        except (TypeError, ValueError):
            continue
        mid = advertiser_id(g.get("url"))
        program_joined = joined is not None and mid is not None and mid in joined
        if not (g.get("image_verified") is True and g.get("image_check_status") == "ok"
                and str(g.get("image", "")).startswith("https://") and str(g.get("url", "")).startswith("https://")
                and g.get("merchant") in PARTNER_PRIORITY and price > 0):
            continue
        cur = best.get(g["merchant"])
        if cur is None or price > cur["price"]:
            best[g["merchant"]] = {**g, "price": price, "program_joined": program_joined}

    # Compléter avec les produits à fort panier du flux Awin autorisé.
    # Les liens ne sont retenus que si le MID figure dans le dernier statut joined vérifié.
    if joined is not None and cat.get("image_policy") == "authorized_feed_images_only":
        for product in cat.get("products") or []:
            merchant = product.get("merchant")
            if merchant not in PARTNER_PRIORITY:
                continue
            image = str(product.get("image") or "")
            url = str(product.get("sourceUrl") or "")
            try:
                price = float(product.get("priceValue"))
            except (TypeError, ValueError):
                continue
            mid = advertiser_id(url)
            if not (mid is not None and mid in joined and image.startswith("https://")
                    and url.startswith("https://") and product.get("availability") == "in_stock"
                    and price > 0):
                continue
            cur = best.get(merchant)
            if cur is None or price > cur["price"]:
                # Image du catalogue Awin autorisé (image_policy authorized_feed_images_only).
                best[merchant] = {**product, "url": url, "price": price, "program_joined": True,
                                  "image_verified": True, "image_check_status": "authorized_feed"}

    picks = [best[m] for m in PARTNER_PRIORITY if m in best]
    return picks[:8], fetched_at.date().isoformat()


def partner_card(p, day):
    merchant = p["merchant"].replace(" Technology Development Co., Ltd", "").replace(" FR", "").replace(" EU", "")
    image = f'<img src="{e(p["image"])}" alt="{e(p["name"])}" loading="lazy" decoding="async">'
    if p.get("program_joined") is True:
        media = f'<a class="pmx-ph" href="{e(p["url"])}" target="_blank" rel="sponsored nofollow noopener">{image}</a>'
        action = f'<a class="pmx-go" href="{e(p["url"])}" target="_blank" rel="sponsored nofollow noopener">Voir l’offre ↗</a>'
        badge = "Partenaire"
    else:
        media = f'<div class="pmx-ph">{image}</div>'
        action = '<small>À retrouver sur le site du marchand</small>'
        badge = "Flux · à confirmer"
    return (f'<article class="pmx-card pmx-pick"><span class="pmx-badge">{badge}</span>{media}'
            f'<h3>{e(p["name"])}</h3><small>{e(merchant)}</small><strong>{seo.euro(p["price"])}</strong>'
            f'<small>Prix du flux marchand du {seo.date_fr(day)} · à confirmer</small>{action}</article>')


# Partenaires Awin les mieux rémunérés d'abord (taux Awin relevés le 15/12/2026) ; un code n'apparaît
# que pour un programme rejoint et pendant sa période de validité.
PROMO_PRIORITY = ["132460", "87255", "59933", "107814", "115393", "36144", "131739", "122426"]


def promo_codes_section(today=None):
    path = ROOT / "data" / "partner-codes.json"
    if not path.exists():
        return ""
    today = today or dt.date.today().isoformat()
    joined = joined_advertisers()
    codes = []
    for c in json.loads(path.read_text(encoding="utf-8")).get("codes", []):
        mid = advertiser_id(c.get("url", ""))
        if not c.get("code") or not str(c.get("url", "")).startswith("https://") or mid not in joined:
            continue
        if not (str(c.get("start", "")) <= today <= str(c.get("end", ""))):
            continue
        codes.append((PROMO_PRIORITY.index(mid) if mid in PROMO_PRIORITY else 99, c))
    codes.sort(key=lambda x: x[0])
    if len(codes) < 2:
        return ""
    cards = "".join(
        f'<article class="pmx-card pmx-promo-card" data-end="{e(c["end"])}"><small>{e(c["merchant"])} · {"sans date de fin annoncée" if c.get("end_unannounced") else "jusqu’au " + seo.date_fr(c["end"])}</small>'
        f'<h3>{e(c["description"])}</h3><p class="pmx-promo-code">Code <b>{e(c["code"])}</b> · {e(c["discount"])}</p>'
        f'<a class="pmx-go" href="{e(c["url"])}" target="_blank" rel="sponsored nofollow noopener">J’en profite →</a></article>'
        for _, c in codes[:8])
    heading = "🎁 Codes promo de Noël" if "-11-15" <= today[4:] <= "-12-25" else "🏷️ Codes promo du moment"
    return (f'<section class="pmx-sec" id="pm-promo-codes" aria-labelledby="pmx-codes-t"><div class="pmx-head"><h2 id="pmx-codes-t">{heading} <span>chez nos partenaires</span></h2>'
            '<a href="/boutiques-partenaires.html">Toutes les boutiques →</a><small>Codes officiels fournis par les marchands · liens partenaires, sans surcoût pour vous</small></div>'
            f'<div class="pmx-rail pmx-offers">{cards}</div></section>'
            '<script>(function(){var d=new Date().toISOString().slice(0,10);document.querySelectorAll(".pmx-promo-card").forEach(function(el){if(d>el.dataset.end)el.remove();});})();</script>')


def partner_section():
    picks, day = partner_picks()
    if len(picks) < 3:
        return ""
    return (f'<section class="pmx-sec" aria-labelledby="pmx-picks-t"><div class="pmx-head"><h2 id="pmx-picks-t">⭐ Coups de cœur <span>marchands</span></h2>'
            f'<a href="/boutiques-partenaires.html">Nos boutiques partenaires →</a><small>Photos et prix issus des flux marchands (mis à jour le {seo.date_fr(day)} ; prix à confirmer). Les boutons « Voir l’offre » sont des liens partenaires, sans surcoût pour vous.</small></div>'
            f'<div class="pmx-rail pmx-offers">{"".join(partner_card(p, day) for p in picks)}</div></section>')



AMAZON_TAG = "prixbasmalin3-21"
# Sélection Amazon mise en avant en tête d'accueil, classée par commission estimée en euros
# (prix × taux de la catégorie Amazon.fr : maison 6 %, mode 8 %, high-tech 3 %, consoles 1 %).
# Aucun prix Amazon n'est stocké ni affiché (règles du Programme Partenaires d'Amazon).
AMAZON_PICKS = [
    ("Dreame X50 Ultra (aspirateur robot)", "/assets/produits/dreame-x50-ultra.jpg", "s?k=Dreame+X50+Ultra"),
    ("Samsung Galaxy S26 Ultra", "/assets/produits/galaxy-s26-ultra.jpg", "s?k=Samsung+Galaxy+S26+Ultra"),
    ("Apple iPhone 18 Pro", "https://www.apple.com/newsroom/images/2026/09/get-ready-to-experience-iphone-18-pro-the-new-apple-watch-lineup-and-airpods-5/article/Apple-iPhone-18-Pro-Max-black-iPhone-18-Pro-black_inline.jpg.large.jpg", "s?k=Apple+iPhone+18+Pro"),
    ("Apple MacBook Air M5", "https://www.apple.com/v/macbook-air/z/images/overview/design/color/design_top_skyblue__eepkvlvjzcia_large.jpg", "s?k=Apple+MacBook+Air+M5"),
    ("Station électrique EcoFlow DELTA 3 Classic", "https://fr.ecoflow.com/cdn/shop/files/station-electrique-portable-ecoflow-delta-3-classic-1024wh-1218688795_1500x.png", "dp/B0GMCHYHQR"),
    ("Casque Sony 1000X The ColleXion", "https://cdn.uc.assets.prezly.com/f5442a12-58b4-4188-a97d-64b1caa2eb85/1000X_THE_COLLEXION_In-situation_Color_Variation-Large.jpg", "s?k=Sony+1000X+The+ColleXion"),
    ("Apple Watch Series 12", "https://www.apple.com/newsroom/images/2026/09/get-ready-to-experience-iphone-18-pro-the-new-apple-watch-lineup-and-airpods-5/article/Apple-Watch-Series-12-black-aluminum-with-burgundy-plaid-Sport-Loop_inline.jpg.large.jpg", "s?k=Apple+Watch+Series+12"),
    ("Jean Levi’s 501 Original", "https://lsco.scene7.com/is/image/lsco/005013220-front-pdp?fit=crop%2C1&fmt=jpeg&hei=700&op_usm=0.6%2C0.6%2C8&qlt=85&resMode=sharp2&wid=700", "s?k=Levi%27s+501+Original+homme"),
    ("Polo Lacoste L.12.12 Original", "https://image1.lacoste.com/dw/image/v2/AAQM_PRD/on/demandware.static/Sites-FR-Site/Sites-master/fr/dwda797075/L1212_166_24.jpg?impolicy=zoom&imwidth=700", "s?k=polo+Lacoste+L.12.12+homme"),
    ("JBL Boombox 3", "/assets/produits/jbl-boombox-3.jpg", "s?k=JBL+Boombox+3"),
    ("PS5 Pro", "/assets/produits/ps5-pro.jpg", "s?k=PS5+Pro+console"),
    ("Apple Watch SE 3", "https://www.apple.com/newsroom/images/2025/09/apple-introduces-apple-watch-se-3/article/Apple-Watch-SE-3-hero-250909_big.jpg.large.jpg", "dp/B0HJB6FZ3V"),
    ("AirPods Pro 3", "https://www.apple.com/newsroom/images/2025/09/introducing-airpods-pro-3-the-ultimate-audio-experience/article/Apple-AirPods-Pro-3-hero-250909_inline.jpg.large.jpg", "dp/B0FQF32239"),
    ("PS5 Slim (édition disque)", "/assets/produits/ps5-slim.jpg", "s?k=PS5+Slim+standard"),
    ("Nintendo Switch 2 + Mario Kart World", "/assets/produits/switch-2-mario-kart.jpg", "s?k=Nintendo+Switch+2+Mario+Kart+World"),
    ("Nintendo Switch 2", "/assets/produits/switch-2.jpg", "dp/B0HCPTNRZJ"),
    ("JBL Flip 7", "/assets/produits/jbl-flip-7.jpg", "dp/B0DXKMXPXW"),
]


def amazon_section():
    def url(path):
        return f"https://www.amazon.fr/{path}{'&' if '?' in path else '?'}tag={AMAZON_TAG}"
    cards = "".join(
        f'<article class="pmx-card pmx-amazon-card"><span class="pmx-badge">Amazon</span>'
        f'<a class="pmx-ph" href="{e(url(path))}" target="_blank" rel="sponsored nofollow noopener noreferrer"><img src="{e(img)}" alt="{e(name)}" loading="lazy" decoding="async"></a>'
        f'<h3>{e(name)}</h3><small>Prix et disponibilité affichés sur Amazon</small>'
        f'<a class="pmx-go" href="{e(url(path))}" target="_blank" rel="sponsored nofollow noopener noreferrer">Voir sur Amazon ↗</a></article>'
        for name, img, path in AMAZON_PICKS)
    return (f'<section class="pmx-sec" id="pm-amazon-picks" aria-labelledby="pmx-amazon-t"><div class="pmx-head"><h2 id="pmx-amazon-t">🟠 Les incontournables <span>sur Amazon</span></h2>'
            f'<a href="{e(url("gp/goldbox"))}" target="_blank" rel="sponsored nofollow noopener noreferrer">Offres du jour Amazon →</a>'
            f'<small>Liens affiliés : en tant que Partenaire Amazon, Prix Bas Malin réalise un bénéfice sur les achats remplissant les conditions requises, sans surcoût pour vous.</small></div>'
            f'<div class="pmx-rail pmx-offers">{cards}</div></section>')

# Sélection « Pépites originales » : produits peu courants des partenaires rejoints, photos des flux autorisés.
# (fragment stable de l'identifiant du flux, nom court, accroche tirée du titre marchand). Prix, photo et
# lien viennent toujours du flux du jour ; un produit disparu, en rupture ou non rejoint est masqué.
ORIGINAL_PICKS = [
    ("awin-gtin-6972075738970", "Narwal U50 Pro", "L’aspirateur sans fil pour matelas"),
    ("velo-longtail-electrique-fiido-t2-200-kg-de-charge-utile-136-26-km-d-autonomie-maximale-vert-foret", "Fiido T2 longtail", "Le vélo cargo électrique qui porte 200 kg"),
    ("awin-gtin-7630055904935", "Jowissa Safira 12 dorée", "La montre automatique suisse"),
    ("awin-gtin-810142852760", "DREO 712S", "Le ventilateur de plafond lumineux"),
    ("awin-awin-85523-brand-name-fiido-fr-fiido-x-velo-electrique-pliant", "Fiido X", "Le vélo électrique qui se plie"),
    ("2-4ghz-wi-fi-aov-pt-pro-ultra-low-light-night-vision-5mp-3k-with-solar-panel-none", "Imou AOV PT solaire", "La caméra 4G avec panneau solaire"),
    ("awin-gtin-7630055909169", "Jowissa Facet Brilliant", "La montre suisse au cadran rose"),
    ("awin-gtin-810225959225", "DREO 706S", "Chauffage et ventilateur en une colonne"),
    ("fiido-air-velo-electrique-ultraleger-en-fibre-de-carbon-l-", "Fiido Air carbone", "Le vélo électrique ultraléger"),
    ("awin-gtin-6972075738536", "Narwal Flow 2", "Le robot qui aspire et lave"),
]


def original_picks(now=None):
    try:
        cat = json.loads((ROOT / "data" / "awin-catalogue.json").read_text(encoding="utf-8"))
        fetched_at = dt.datetime.fromisoformat(str(cat.get("fetched_at") or "").replace("Z", "+00:00"))
    except (OSError, ValueError):
        return [], None
    if fetched_at.tzinfo is None:
        fetched_at = fetched_at.replace(tzinfo=dt.timezone.utc)
    now = now or dt.datetime.now(dt.timezone.utc)
    day = fetched_at.date().isoformat()
    joined = joined_advertisers(now)
    if (joined is None or cat.get("image_policy") != "authorized_feed_images_only"
            or not dt.timedelta(0) <= now - fetched_at <= dt.timedelta(days=PARTNER_MAX_AGE_DAYS)):
        return [], day
    picks = []
    for key, name, pitch in ORIGINAL_PICKS:
        for product in cat.get("products") or []:
            if key not in str(product.get("id") or ""):
                continue
            url, image = str(product.get("sourceUrl") or ""), str(product.get("image") or "")
            try:
                price = float(product.get("priceValue"))
            except (TypeError, ValueError):
                continue
            if (advertiser_id(url) in joined and url.startswith("https://") and image.startswith("https://")
                    and price > 0 and product.get("availability") in ("in_stock", "unknown")):
                picks.append({"name": name, "pitch": pitch, "price": price, "url": url, "image": _sharp(image),
                              "merchant": str(product.get("merchant") or "")})
                break
    return picks, day


def original_section():
    picks, day = original_picks()
    if len(picks) < 4:
        return ""
    link = 'target="_blank" rel="sponsored nofollow noopener"'
    cards = "".join(
        f'<article class="pmx-card pmx-original"><a class="pmx-ph" href="{e(p["url"])}" {link}>'
        f'<img src="{e(p["image"])}" alt="{e(p["name"])} : {e(p["pitch"])}" loading="lazy" decoding="async"></a>'
        f'<h3>{e(p["name"])}</h3><small>{e(p["pitch"])}</small><strong>{seo.euro(p["price"])}</strong>'
        f'<small>Flux marchand du {seo.date_fr(day)} · à confirmer</small>'
        f'<a class="pmx-go" href="{e(p["url"])}" {link}>Je le veux ↗</a></article>' for p in picks)
    return (f'<section class="pmx-sec" id="pm-originals" aria-labelledby="pmx-originals-t"><div class="pmx-head">'
            f'<h2 id="pmx-originals-t">💎 Les pépites <span>qui sortent de l’ordinaire</span></h2>'
            f'<a href="/boutiques-partenaires.html">Nos boutiques partenaires →</a>'
            f'<small>Des produits originaux choisis chez nos partenaires · liens affiliés, sans surcoût pour vous</small></div>'
            f'<div class="pmx-rail pmx-offers">{cards}</div></section>')


def popular_views(sheets, ref_date):
    """Produits de la semaine avec photo locale et au moins deux relevés neufs récents."""
    return [sheets[i] for i in popular_ids(ref_date) if i in sheets
            and str(sheets[i].get("image") or "").startswith("/assets/produits/")
            and (ROOT / sheets[i]["image"].lstrip("/")).is_file()]


def popular_section(views):
    if len(views) < 3:
        return ""

    def card(p):
        pid, name = e(p["id"]), e(p["name"])
        best = p["offers"][0]
        return (f'<article class="pmx-card pmx-popular-card" data-product-id="{pid}">'
                f'<a class="pmx-ph" href="/prix/{pid}.html"><img src="{e(p["image"])}" alt="{name}" loading="lazy" decoding="async"></a>'
                f'<h3>{name}</h3><small>Plus bas prix relevé</small><strong>{seo.euro(best["price_eur"])}</strong>'
                f'<small>{p["offer_count"]} marchands · le {seo.date_fr(best["date"])}</small>'
                f'<a class="pmx-go" href="/prix/{pid}.html">Comparer les prix →</a></article>')
    return (f'<section class="pmx-sec" id="pm-popular" aria-labelledby="pmx-popular-t"><div class="pmx-head"><h2 id="pmx-popular-t">👀 Les produits que tout le monde <span>s’arrache</span></h2>'
            f'<a href="/prix/">Tous les produits →</a><small>Notre sélection de la semaine, avec le plus bas prix relevé</small></div>'
            f'<div class="pmx-rail pmx-offers">{"".join(card(p) for p in views)}</div></section>')


def gta_feature_section():
    return '''<section class="pmx-sec pmx-gta" aria-labelledby="pmx-gta-title">
<div class="pmx-gta-copy"><span class="pmx-gta-kicker">🎮 À la une · GTA VI</span><h2 id="pmx-gta-title">GTA VI est disponible<br><span>sur PlayStation 5</span></h2>
<p>Le jeu est disponible sur PS5 et optimisé pour PS5 Pro. Retrouvez l’édition Standard sur le PlayStation Store et choisissez la console qui vous convient.</p>
<div class="pmx-gta-price"><span>Édition Standard · PlayStation Store</span><strong>79,99 €</strong></div>
<div class="pmx-gta-actions"><a href="https://store.playstation.com/fr-fr/product/EP1004-PPSA01547_00-GTAVISTANDARD001" target="_blank" rel="noopener noreferrer">Voir GTA VI chez PlayStation ↗</a><a class="secondary" href="/prix/ps5-slim.html">Comparer les PS5 →</a></div></div>
<a class="pmx-gta-console pmx-gta-art" href="https://store.playstation.com/fr-fr/product/EP1004-PPSA01547_00-GTAVISTANDARD001" target="_blank" rel="noopener noreferrer" aria-label="Voir GTA VI sur le PlayStation Store"><img src="/assets/produits/gta-6-illustration-officielle.jpg" alt="Illustration officielle de Grand Theft Auto VI" width="576" height="324" loading="lazy" decoding="async"><small>Illustration © Rockstar Games</small></a></section>'''


def seasonal_cta(today=None):
    """Bouton secondaire du bandeau : Noël, puis soldes d'hiver, sinon idées cadeaux toute l'année."""
    today = today or dt.date.today().isoformat()
    if "-11-15" <= today[4:] <= "-12-25":
        url, text = "/idees-cadeaux/", "🎄 Idées cadeaux de Noël"
    elif "2026-12-26" <= today <= "2027-02-09":
        url, text = "/guide-soldes-hiver-2027.html", "📅 Préparer les soldes d’hiver" if today < "2027-01-06" else "📅 Soldes d’hiver : le guide"
    else:
        url, text = "/idees-cadeaux/", "🎁 Idées cadeaux"
    return f'<a class="pmx-btn ghost" href="{url}">{text}</a>'


def build_block():
    all_sheets = json.loads((ROOT / "data" / "fiches-produits.json").read_text(encoding="utf-8"))["products"]
    ref_date = max(p["last_date"] for p in all_sheets if p.get("last_date"))
    sheets = {}
    for p in all_sheets:
        v = fresh_view(p, ref_date) if p.get("image") else None
        if v:
            sheets[p["id"]] = v
    top = [sheets[i] for i in TOP_IDS if i in sheets]
    popular = popular_views(sheets, ref_date)
    # Compléter avec un produit par catégorie, sans répéter la sélection de la semaine.
    shown = {p["id"] for p in popular} | RESTED_IDS
    for one_per_category in (True, False):
        for v in sorted(sheets.values(), key=lambda v: (-v["offer_count"], v["id"])):
            if len(top) >= TOP_COUNT:
                break
            if v in top or v["id"] in shown or (one_per_category and v.get("category") in {t.get("category") for t in top}):
                continue
            top.append(v)
    compare = sheets.get(COMPARE_ID) or top[0]
    cats = "".join(
        f'<a class="pmx-cat" href="{e(url)}"><img src="/assets/accueil/cat-{slug}.webp" alt="" loading="lazy" decoding="async">{icon(slug, "pmx-ci")}<b>{name}</b></a>'
        for name, url, slug in categories())
    latest = max(p["last_date"] for p in top)
    hero = """<section class="pmx-hero pmx-hero-banner" id="pm-home-hero" aria-label="Les meilleures offres au même endroit">
<picture class="pmx-hero-media"><img src="/assets/accueil/hero-prix-bas-malin.png" alt="Les meilleures offres au même endroit : la mascotte Prix Bas Malin présente plusieurs produits et les avantages du comparateur." width="2172" height="724" fetchpriority="high" decoding="async"></picture>
<div class="pmx-hero-mobile-copy"><p class="pmx-hero-kicker">Prix Bas Malin</p><h1>Les meilleures offres<br><span>au même endroit !</span></h1><p>Comparez, économisez et trouvez les meilleurs prix sur vos produits préférés, avec la date de chaque prix relevé.</p></div>
<div class="pmx-cta"><a class="pmx-btn" href="/prix/">Voir toutes les offres →</a>__CTA_SAISON__</div>
<div class="pmx-trust"><span><i>⌕</i>Comparateur<br>de prix</span><span><i>€</i>Prix datés<br>et sourcés</span><span><i>✓</i>Sources<br>vérifiables</span><span><i>♥</i>100 % gratuit<br>sans inscription</span></div>
</section>""".replace("__CTA_SAISON__", seasonal_cta())
    body = f"""{START}
{CSS}
<div class="pmx">
{hero}
{amazon_section()}
{original_section()}
{promo_codes_section()}
{gta_feature_section()}
{popular_section(popular)}
<section class="pmx-sec" aria-labelledby="pmx-top-t"><div class="pmx-head"><h2 id="pmx-top-t">🔥 Top offres <span>relevées</span></h2><a href="/prix/">Tous les produits →</a><small>Les produits les plus recherchés, avec le plus bas prix relevé et les marchands les moins chers (dernier relevé : {seo.date_fr(latest)})</small></div>
<div class="pmx-rail pmx-offers">{"".join(offer_card(p) for p in top)}</div></section>
<section class="pmx-sec" aria-labelledby="pmx-noel-t"><div class="pmx-head"><h2 id="pmx-noel-t">🏷️ Guides soldes <span>et achats</span></h2><a href="/guides.html">Tous les guides →</a><small>Soldes d’hiver du 6 janvier au 9 février 2027 : préparez vos achats</small></div>
<div class="pmx-noel"><a href="/guide-soldes-hiver-2027.html"><b>📅 Soldes d’hiver 2027</b><small>Dates et vraies réductions</small></a><a href="/guide-soldes-high-tech.html"><b>📱 Soldes high-tech</b><small>Quoi acheter, quoi éviter</small></a><a href="/guide-chaussures-running-choisir.html"><b>👟 Chaussures de running</b><small>Pointure, amorti, terrain</small></a><a href="/guide-lingerie-gainante-choisir.html"><b>👗 Lingerie gainante</b><small>Taille et modèle adaptés</small></a><a href="/guide-ordinateur-portable-choisir.html"><b>💻 Ordinateur portable</b><small>Mémoire, écran, autonomie</small></a><a href="/guide-tablette-choisir.html"><b>📖 Quelle tablette ?</b><small>Famille, études ou films</small></a></div></section>
<section class="pmx-sec" aria-labelledby="pmx-cats-t"><div class="pmx-head"><h2 id="pmx-cats-t">Nos grandes <span>catégories</span></h2><a href="/catalogue.html">Voir tout le catalogue →</a></div>
<div class="pmx-rail pmx-cats">{cats}</div></section>
{partner_section()}
<section class="pmx-sec pmx-ban" aria-label="Sélections">
<a class="pmx-b c1" href="/idees-cadeaux/"><img src="/assets/accueil/ban-cadeaux.webp" alt="" loading="lazy">{icon("idees-cadeaux", "pmx-bi")}<b>Idées cadeaux</b><small>Pour toutes les occasions</small><span>Découvrir la sélection →</span></a>
<a class="pmx-b c2" href="/high-tech.html"><img src="/assets/accueil/ban-high-tech.webp" alt="" loading="lazy">{icon("high-tech", "pmx-bi")}<b>High-Tech</b><small>Les dernières nouveautés, prix comparés</small><span>Voir les offres →</span></a>
<a class="pmx-b c3" href="/maison-deco.html"><img src="/assets/accueil/ban-maison.webp" alt="" loading="lazy">{icon("maison-deco", "pmx-bi")}<b>Maison &amp; Déco</b><small>Des idées pour un intérieur qui vous ressemble</small><span>Voir la sélection →</span></a>
</section>
<a class="pmx-promo" href="/boutiques-partenaires.html"><b>🎟️ Codes promo &amp; boutiques partenaires</b><span>Des réductions réservées aux visiteurs de Prix Bas Malin · Commerçants : devenez partenaire →</span></a>
{compare_block(compare)}
<p class="pmx-note">Prix relevés et datés (relevés PrixTracker, data.gouv.fr, Licence Ouverte 2.0), pas des offres en direct : vérifiez le prix final chez le marchand. Visuels Prix Bas Malin et photos libres créditées. Certains liens sont affiliés.</p>
</div>
{END}"""
    return body


def render(text, block):
    if START in text:
        a, b = text.index(START), text.index(END) + len(END)
        return text[:a] + block + text[b:]
    assert text.count(ANCHOR) == 1, "ancre <main> introuvable"
    return text.replace(ANCHOR, ANCHOR + "\n" + block, 1)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args()
    text = INDEX.read_text(encoding="utf-8")
    new = render(text, build_block())
    if args.check:
        if new != text:
            print("index.html : vitrine à régénérer (python3 scripts/build_home_showcase.py)", file=sys.stderr)
            return 1
        return 0
    INDEX.write_text(new, encoding="utf-8")
    print("vitrine écrite dans index.html")
    return 0


if __name__ == "__main__":
    sys.exit(main())

