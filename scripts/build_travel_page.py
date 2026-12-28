#!/usr/bin/env python3
"""Page /voyage.html : eSIM par destination (flux Awin Simbye), codes promo eSIM et pass Go City.

Photos : visuels de destination du flux marchand Simbye. Prix : plus petit prix du flux pour chaque pays,
daté et « à confirmer », masqué après 7 jours. Si le flux est inexploitable, la page précédente est conservée.
"""
import html
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_seo_pages as seo  # noqa: E402
from build_partners_page import awin_url  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "voyage.html"
SIMBYE, SUNSY, GOCITY = "107814", "131739", "132345"
REL = 'target="_blank" rel="sponsored nofollow noopener"'
e = lambda s: html.escape(str(s), quote=True)
DESTINATIONS = [
    ("Algeria", "Algérie"), ("Morocco", "Maroc"), ("Tunisia", "Tunisie"), ("Spain", "Espagne"),
    ("Italy", "Italie"), ("Portugal", "Portugal"), ("Greece", "Grèce"), ("Croatia", "Croatie"),
    ("Malta", "Malte"), ("United States", "États-Unis"), ("Mexico", "Mexique"), ("Thailand", "Thaïlande"),
    ("Indonesia", "Indonésie"), ("Vietnam", "Vietnam"), ("Japan", "Japon"), ("Europe Data", "Europe"),
]
OTHERS = [("Turkey", "Turquie"), ("Egypt", "Égypte"), ("United Arab Emirates", "Émirats arabes unis"), ("Senegal", "Sénégal"),
          ("Switzerland", "Suisse"), ("Canada", "Canada"), ("Brazil", "Brésil"), ("South Korea", "Corée du Sud"),
          ("Mauritius", "Île Maurice"), ("Saudi Arabia", "Arabie saoudite")]
CITIES = [("paris", "Paris"), ("london", "Londres"), ("new-york", "New York"), ("barcelona", "Barcelone"), ("rome", "Rome"),
          ("madrid", "Madrid"), ("dublin", "Dublin"), ("dubai", "Dubaï")]
FAQ = [
    ("C’est quoi une eSIM ?", "Une carte SIM sans plastique : vous scannez un QR code et votre téléphone se connecte au réseau du pays visité. Votre numéro habituel peut rester actif."),
    ("Mon téléphone est-il compatible ?", "Pas tous. Vérifiez dans les réglages réseau de votre téléphone si « Ajouter une eSIM » est proposé. Le téléphone doit aussi être débloqué de tout opérateur."),
    ("En ai-je besoin en Europe ?", "Souvent non : la plupart des forfaits français incluent des gigas dans l’Union européenne. Regardez votre forfait avant d’acheter. Hors Union européenne, l’eSIM évite en général les frais hors forfait."),
]
CSS = """<style>
.vy h3{margin:14px 0 4px}.vy-grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(200px,1fr));gap:12px}
.vy-card{position:relative;display:block;aspect-ratio:1/1;border-radius:14px;overflow:hidden;background:#101722;color:#fff;text-decoration:none}
.vy-card img{width:100%;height:100%;object-fit:cover;object-position:72% 50%;display:block}
.vy-card div{position:absolute;left:0;right:0;bottom:0;padding:44px 12px 12px;display:flex;flex-direction:column;background:linear-gradient(transparent,rgba(0,0,0,.88))}
.vy-card b{font-size:19px;line-height:1.2}.vy-card strong{color:#ffb15d;font-size:17px}.vy-card small{color:#e5e9f0}
.vy-codes{display:grid;grid-template-columns:repeat(auto-fit,minmax(230px,1fr));gap:12px}
.vy-code{padding:14px;border:2px dashed #ffb27a;border-radius:14px;background:#fffaf6}.vy-code p{margin:4px 0 10px}.vy-code code{font-size:20px;font-weight:900;letter-spacing:1px}
.vy-go{display:flex;align-items:center;justify-content:center;min-height:44px;border-radius:10px;background:#c94700;color:#fff!important;font-weight:850;text-decoration:none}
.vy-list{display:flex;flex-wrap:wrap;gap:8px}.vy-list a{display:flex;align-items:center;min-height:44px;padding:0 14px;border:1px solid #cfd6e0;border-radius:10px;color:#111827;font-weight:750;text-decoration:none;background:#fff}
@media(max-width:560px){.vy-grid{grid-template-columns:1fr 1fr}}
</style>
"""


def plan_label(name):
    m = re.search(r"(\d+)\s*GB\s+(\d+)\s*Days", name)
    return f"{m[1]} Go, {m[2]} jours" if m else ""


def offers(feed):
    """{pays: (prix, forfait, photo, lien)} à partir des forfaits « data » simples."""
    found = {}
    for p in feed.get("products", []):
        m = re.match(r"Simbye (.+?) \d+GB \d+ ?Days eSIM$", p["name"]) if p.get("merchant") == "Simbye" else None
        any_m = re.match(r"Simbye (.+?) (?:\d+GB|Unlimited)", p["name"]) if p.get("merchant") == "Simbye" else None
        if any_m:
            slot = found.setdefault(any_m[1], {"photo": "", "best": None})
            image = str(p.get("image") or "")
            if "/hero-" in image and image.startswith("https://cdn.shopify.com/"):
                slot["photo"] = image.replace("width=1200", "width=600")
            if m and p.get("priceValue") and p.get("availability") == "in_stock":
                candidate = (float(p["priceValue"]), plan_label(p["name"]), p["sourceUrl"])
                if slot["best"] is None or candidate < slot["best"]:
                    slot["best"] = candidate
    return found


def build(feed, joined, codes):
    found = offers(feed) if SIMBYE in joined else {}
    cards = "".join(
        f'<a class="vy-card" href="{e(o["best"][2])}" {REL}><img src="{e(o["photo"])}" alt="{e(fr)}" width="600" height="600" loading="{"eager" if i < 2 else "lazy"}" decoding="async">'
        f'<div><b>{e(fr)}</b><span data-prix><strong>dès {seo.euro(o["best"][0])}</strong><br><small>{e(o["best"][1])}</small></span></div></a>'
        for i, (en, fr) in enumerate(DESTINATIONS) if (o := found.get(en)) and o["photo"] and o["best"])
    if not cards:
        return None
    others = "".join(f'<a href="{e(found[en]["best"][2])}" {REL}>{e(fr)}</a>' for en, fr in OTHERS if en in found and found[en]["best"])
    code_html = "".join(
        f'<div class="vy-code" data-fin="{e(c["end"])}"><b>{e(c["merchant"])}</b><p>{e(c["discount"])}{" sur votre première eSIM" if c["merchant"] == "Sunsy" else ""} avec le code <code>{e(c["code"])}</code></p><a class="vy-go" href="{e(c["url"])}" {REL}>Aller chez {e(c["merchant"])} ↗</a></div>'
        for c in codes if (c["merchant"] == "Simbye" or (c["merchant"] == "Sunsy" and SUNSY in joined)))
    cities = "".join(f'<a href="{e(awin_url(GOCITY, "https://gocity.com/fr/" + slug))}" {REL}>{e(fr)}</a>' for slug, fr in CITIES) if GOCITY in joined else ""
    city_html = (f'<section class="panel" id="visites"><h2>Pass visites Go City</h2><p>Un seul pass pour plusieurs visites et activités. Comparez avec le prix des billets séparés : le pass vaut le coup surtout si vous visitez beaucoup en peu de jours.</p><div class="vy-list">{cities}</div></section>') if cities else ""
    day = feed["fetched_at"]
    faq = "".join(f"<h3>{e(q)}</h3><p>{e(a)}</p>" for q, a in FAQ)
    body = f"""<div class="vy"><section class="panel"><h1>Voyage malin : Internet et visites moins chers</h1>
<p>Choisissez votre destination pour rester connecté avec une eSIM, puis repérez les pass de visite. Les liens de cette page sont affiliés : Prix Bas Malin touche une commission si vous achetez, sans surcoût pour vous.</p></section>
<section class="panel" id="destinations"><h2>Où partez-vous ?</h2><div class="vy-grid">{cards}</div>
<h3>Autres destinations</h3><div class="vy-list">{others}</div>
<p class="notice" data-prix>Prix Simbye relevés dans le flux marchand du {seo.date_fr(day[:10])}, avant code promo, à confirmer sur le site.</p></section>
<section class="panel" id="codes"><h2>Codes promo eSIM</h2><div class="vy-codes">{code_html}</div></section>
{city_html}
<section class="panel"><h2>Questions fréquentes</h2>{faq}</section></div>
<p class="source">Photos des destinations : Simbye. Autres réductions : <a href="/boutiques-partenaires.html">boutiques partenaires et codes promo</a>.</p>
<script>(function(){{var n=Date.now();if(n>Date.parse("{e(day)}")+7*864e5)document.querySelectorAll("[data-prix]").forEach(function(x){{x.remove();}});
document.querySelectorAll("[data-fin]").forEach(function(x){{if(n>Date.parse(x.dataset.fin+"T23:59:59+01:00"))x.remove();}});}})();</script>"""
    return seo.layout("eSIM voyage et pass visites | Prix Bas Malin",
                      seo.fit_description("eSIM pour l’Algérie, le Maroc, l’Espagne, la Thaïlande et d’autres pays : prix relevés, codes promo et pass visites Go City."),
                      "/voyage.html", body, [("Accueil", "/"), ("Voyage", "/voyage.html")], CSS)


def current():
    load = lambda name: json.loads((ROOT / "data" / name).read_text(encoding="utf-8"))
    status = load("awin-sync-status.json")
    if status.get("status") != "ok" or status.get("programmes_check_status") != "verified":
        return None
    return build(load("awin-products.json"), {str(x["id"]) for x in status["joined_advertisers"]}, load("partner-codes.json")["codes"])


def main():
    text = current()
    if not text:
        print("Flux Simbye ou statuts Awin inexploitables : page Voyage précédente conservée.")
        return 0
    OUT.write_text(text, encoding="utf-8")
    print("voyage.html écrite")
    return 0


if __name__ == "__main__":
    sys.exit(main())
