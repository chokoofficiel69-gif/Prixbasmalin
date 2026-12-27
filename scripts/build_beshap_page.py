#!/usr/bin/env python3
"""Page partenaire /beshap.html : sélection BESHAP, code SHAPE10 et offre « la 3e offerte ».

Prix, stock et offre relevés à la main sur beshap.com à la date RELEVE. Aucun prix barré.
Les prix disparaissent de la page 7 jours après le relevé (règle AGENTS.md) et l'offre après FIN_AFFICHAGE.
"""
import argparse
import json
import sys
from html import escape as e
from pathlib import Path
from urllib.parse import quote

sys.path.insert(0, str(Path(__file__).resolve().parent))
from site_chrome import CONSENT_SCRIPT, CSS_LINK, header_html  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
SITE = "https://prixbasmalin.fr"
RELEVE = "2026-12-26"
FIN_AFFICHAGE = "2027-01-05"  # fin de « la 3e offerte » (prolongée : mail BESHAP du 27/12/2026, 12 h 15) ; SHAPE10 continue sans date de fin
CDN = "https://cdn.shopify.com/s/files/1/0896/9112/8173/files/"
TITLE = "BESHAP : lingerie sexy et code SHAPE10 | Prix Bas Malin"
H1 = "BESHAP : lingerie sexy, bodys et leggings gainants"
DESC = "Bodys en dentelle, dos nu, string et leggings BESHAP : 10 % de réduction avec le code SHAPE10. Photos officielles et conseils de taille."

# (nom, texte, prix relevé, fiche beshap.com, photo officielle)
LINGERIE = [
    ("Mystique", "Body en dentelle rouge foncé, décolleté plongeant", "34,99", "body-dentelle-grande-taille", "body-dentelle-grande-taille__Rouge_fonce__1.webp"),
    ("Hipnexa®", "Body dos nu effet push-up, empiècements en voile", "43,99", "body-gainant-dos-nu", "Hipnexa_Noir_01-face_bd5e8b84-464b-4cb1-ba56-e52fcb376d72.webp"),
    ("Olivara®", "Body dos nu à décolleté profond, pour robe de soirée", "39,99", "body-dos-nu-mariage", "body-dos-nu-mariage__Peau_claire__1.webp"),
    ("Divine®", "String gainant taille haute, invisible sous les vêtements", "19,99", "string-gainant-invisible", "string-gainant-invisible__Beige__1.webp"),
    ("Souka®", "Body shorty en dentelle, transparence sur le ventre", "39,99", "body-shorty-gainant", "body-shorty-gainant__Noir__1.webp"),
    ("Sublimateur®", "Body zippé devant, finition dentelle", "44,99", "body-gainant-zip-devant", "body-gainant-zip-devant__Noir__1.webp"),
    ("Bodynex®", "Body noir effet push-up", "44,99", "body-push-up-gainant", "body-push-up-gainant__Noir__1.webp"),
    ("LuxeLift®", "Culotte haute gainante bordée de dentelle", "39,99", "culotte-gainante-taille-haute", "culotte-gainante-taille-haute__Noir__1.webp"),
    ("Seduction®", "Soutien-gorge bandeau sans bretelles", "29,99", "soutien-gorge-bandeau", "soutien-gorge-bandeau__Beige__1.webp"),
]
LEGGINGS = [
    ("FlexUp", "Legging noir taille très haute", "44,99", "legging-gainant-amincissant", "legging-gainant-amincissant__Noir__1.webp"),
    ("Legging zippé", "Legging noir taille haute, fermeture zip", "44,99", "legging-taille-haute-gainant-avec-fermeture-zip", "legging-taille-haute-gainant-avec-fermeture-zip__Noir__1.webp"),
    ("Affinexa", "Legging sculptant gris foncé", "44,99", "legging-sculptant", "legging-sculptant__Gris_fonce__1.webp"),
]
# Questions sur « la 3e offerte » : masquées après FIN_AFFICHAGE, absentes des données structurées.
FAQ_OFFRE = [
    ("Le code SHAPE10 se cumule-t-il avec l'offre « la 3e offerte » ?", "Oui. Nous l'avons testé dans le panier de beshap.com le 26 décembre 2026 : la pièce la moins chère passe à 0 €, puis les 10 % s'appliquent sur le reste. SHAPE10 ne se cumule pas avec un autre code promo."),
    ("Peut-on mélanger les modèles ?", "Oui, l'offre a fonctionné avec trois modèles différents. Certains articles sont exclus : les packs et les produits déjà en « 1 acheté = 1 offert ». Vérifiez que la 3e pièce est bien à 0 € avant de payer."),
]
FAQ = [
    ("Jusqu'à quand le code SHAPE10 est-il valable ?", "BESHAP n'a prévu aucune date de fin pour SHAPE10 (-10 %). Il ne se cumule pas avec un autre code promo."),
    ("Quelle taille choisir ?", "Suivez le guide des tailles affiché sur chaque fiche BESHAP plutôt que votre taille habituelle. Entre deux tailles, prenez en général la plus grande."),
]
CSS = """<style>
body{margin:0}.bs{max-width:1080px;margin:0 auto;padding:22px 16px 60px;font-family:system-ui,-apple-system,"Segoe UI",sans-serif;line-height:1.6}
.bs .crumb,.bs .note{font-size:13px;color:#626a73}.bs h1{font-size:clamp(28px,5.5vw,44px);line-height:1.12;margin:10px 0}.bs h2{font-size:25px;margin:36px 0 12px;line-height:1.2}
.bs-offer{background:#2b0f1c;color:#fff;border-radius:18px;padding:22px;margin:18px 0}.bs-offer strong{display:block;font-size:clamp(22px,4.5vw,32px);line-height:1.2;color:#fff}.bs-offer p{color:#fff;margin:8px 0}
.bs-code{display:inline-block;border:2px dashed #ffb27d;border-radius:10px;padding:7px 14px;font-weight:800;letter-spacing:.06em;color:#fff}
.bs-go{display:inline-block;background:#c74600;color:#fff!important;text-decoration:none;font-weight:750;border-radius:10px;padding:11px 16px}
.bs-grid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:16px}.bs-card{display:flex;flex-direction:column;border:1px solid #e3e3e6;border-radius:14px;overflow:hidden;background:#fff;color:#252a32!important;text-decoration:none}
.bs-card img{display:block;width:100%;height:auto;aspect-ratio:3/4;object-fit:cover;background:#f3f3f4}.bs-card div{display:flex;flex-direction:column;flex:1;gap:4px;padding:12px}.bs-card b{font-size:17px}.bs-card span{font-size:14px;color:#4b525b}.bs-card strong{font-size:19px;margin-top:auto}.bs-card em{font-style:normal;font-weight:750;color:#b84700}
.bs-table{overflow-x:auto}.bs table{border-collapse:collapse;width:100%}.bs th,.bs td{text-align:left;padding:10px;border-bottom:1px solid #e3e3e6}
@media(max-width:700px){.bs-grid{grid-template-columns:repeat(2,minmax(0,1fr));gap:10px}.bs-card div{padding:10px}}
</style>"""


def awin(handle=""):
    base = "https://www.awin1.com/cread.php?awinmid=132460&awinaffid=3137386"
    return base + ("&ued=" + quote(f"https://www.beshap.com/products/{handle}", safe="") if handle else "")


REL = 'target="_blank" rel="sponsored nofollow noopener"'


def cards(items):
    return '<div class="bs-grid">' + "".join(
        f'<a class="bs-card" href="{e(awin(h))}" {REL}><img src="{CDN}{img}?width=600" alt="{e(n)} BESHAP : {e(t)}" width="600" height="800" loading="lazy">'
        f'<div><b>{e(n)}</b><span>{e(t)}</span><strong data-prix>{p} €</strong><em>Voir chez BESHAP ↗</em></div></a>'
        for n, t, p, h, img in items) + "</div>"


def build():
    head, rest = render().split("<main", 1)
    body, tail = rest.split("</main>", 1)
    for sign in "€?%↗":  # espace insécable : pas de signe seul en début de ligne
        body = body.replace(" " + sign, "\u00a0" + sign)
    return head + "<main" + body.replace("€ :", "€\u00a0:") + "</main>" + tail


def render():
    url = f"{SITE}/beshap.html"
    footer = (ROOT / "scripts" / "partials" / "site-footer.html").read_text(encoding="utf-8")
    ld = [
        {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in FAQ]},
        {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Accueil", "item": SITE + "/"},
            {"@type": "ListItem", "position": 2, "name": "Mode", "item": SITE + "/mode.html"},
            {"@type": "ListItem", "position": 3, "name": "BESHAP", "item": url}]},
    ]
    lds = "\n".join(f'<script type="application/ld+json">{json.dumps(x, ensure_ascii=False)}</script>' for x in ld)
    def questions(items):
        return "".join(f"<h3>{e(q)}</h3><p>{e(a)}</p>" for q, a in items)
    faq = f'<div data-fin="{FIN_AFFICHAGE}">{questions(FAQ_OFFRE)}</div>{questions(FAQ)}'
    return f"""<!doctype html>
<html lang="fr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="theme-color" content="#ff650b">
<title>{e(TITLE)}</title>
<meta name="description" content="{e(DESC)}">
<link rel="canonical" href="{url}">
<meta property="og:type" content="website">
<meta property="og:site_name" content="Prix Bas Malin">
<meta property="og:locale" content="fr_FR">
<meta property="og:title" content="{e(H1)}">
<meta property="og:description" content="{e(DESC)}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{SITE}/assets/og-prix-malin.jpg">
<meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="/favicon.ico" sizes="any">
{lds}
<link rel="stylesheet" href="/css/prix-malin-theme.css?v=3">
<link rel="stylesheet" href="/css/pm-site-footer.css">
{CSS}
{CSS_LINK}
{CONSENT_SCRIPT}
</head>
<body>
{header_html()}
<main class="bs">
<div class="crumb"><a href="/">Accueil</a> › <a href="/mode.html">Mode</a> › BESHAP</div>
<h1>{e(H1)}</h1>
<p>Dentelle, dos nu, transparence ou legging taille haute : notre sélection chez BESHAP, marque de lingerie gainante partenaire de Prix Bas Malin.</p>
<p class="note">Page partenaire : les liens sont affiliés. Prix Bas Malin touche une commission si vous achetez, sans surcoût pour vous.</p>
<section class="bs-offer"><div data-fin="{FIN_AFFICHAGE}"><strong>2 achetées = la 3<sup>e</sup> offerte</strong><p>Jusqu'au 5 janvier 2027 inclus. La moins chère des trois est offerte, et le code SHAPE10 s'ajoute. Hors packs et produits déjà en « 1 acheté = 1 offert ».</p></div><p>10 % de réduction avec le code :</p><p><span class="bs-code">SHAPE10</span></p><p><a class="bs-go" href="{e(awin())}" {REL}>Profiter du code ↗</a></p><p style="font-size:13px">Code testé le 26/12/2026, sans date de fin prévue.</p></section>
<h2>Lingerie et bodys sexy</h2>
{cards(LINGERIE)}
<h2>Leggings taille haute</h2>
{cards(LEGGINGS)}
<p class="note" data-prix>Prix à l'unité relevés sur beshap.com le 26/12/2026, à confirmer sur le site. Tailles et couleurs selon le stock.</p>
<section data-prix data-fin="{FIN_AFFICHAGE}"><h2>Combien paie-t-on vraiment ?</h2>
<p>Exemple avec trois pièces Hipnexa® à 43,99 € :</p>
<div class="bs-table"><table><tbody><tr><th>Trois pièces sans offre</th><td>131,97 €</td></tr><tr><th>Avec la 3<sup>e</sup> offerte</th><td>87,98 €</td></tr><tr><th>Avec la 3<sup>e</sup> offerte et SHAPE10</th><td><strong>79,18 €</strong></td></tr></tbody></table></div>
<p class="note">Hors frais de livraison. BESHAP annonce la livraison offerte dès 100 € d'achat.</p></section>
<h2>Questions fréquentes</h2>
{faq}
<p>Besoin d'aide pour choisir ? Lisez <a href="/guide-lingerie-gainante-choisir.html">notre guide de la lingerie gainante</a>, ou voyez <a href="/boutiques-partenaires.html#codes">tous nos codes promo partenaires</a>.</p>
</main>
<script>(function(){{var n=Date.now();if(n>Date.parse("{RELEVE}")+7*864e5)document.querySelectorAll("[data-prix]").forEach(function(x){{x.hidden=true;x.style.display="none"}});document.querySelectorAll("[data-fin]").forEach(function(x){{if(n>Date.parse(x.dataset.fin+"T23:59:59+01:00"))x.style.display="none"}})}})();</script>
{footer}</body>
</html>
"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    page, text = ROOT / "beshap.html", build()
    if ap.parse_args().check:
        return 0 if page.exists() and page.read_text(encoding="utf-8") == text else 1
    page.write_text(text, encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
