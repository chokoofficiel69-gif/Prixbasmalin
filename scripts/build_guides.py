#!/usr/bin/env python3
"""Génère les guides d'achat Prix Bas Malin (même gabarit que guide-choisir-smartphone.html)
et la page sommaire /guides.html.

Contenu éditorial rédigé à la main dans GUIDES. Aucun prix n'est cité : les guides renvoient
vers le comparateur (/prix/), le catalogue et les liens partenaires existants.
"""
import argparse
import json
import re
import sys
from html import escape as e
from pathlib import Path
from urllib.parse import quote, urlencode

sys.path.insert(0, str(Path(__file__).resolve().parent))
import amazon_links  # noqa: E402
from site_chrome import CONSENT_SCRIPT, CSS_LINK, header_html  # noqa: E402  (en-tête commun)

ROOT = Path(__file__).resolve().parents[1]
SITE = "https://prixbasmalin.fr"
TAG = "prixbasmalin3-21"


def amazon(q):
    return "https://www.amazon.fr/s?" + urlencode({"k": q, "tag": TAG})


AWIN_PUBLISHER = "3137386"


def awin(mid):
    """Lien Awin vers la page d'accueil d'un marchand dont le programme est accepté (lien standard Awin)."""
    return f"https://www.awin1.com/cread.php?awinmid={mid}&awinaffid={AWIN_PUBLISHER}"


def decathlon(q):
    """Lien Rakuten Advertising vers la recherche Decathlon (programme 44806, accepté)."""
    target = "https://www.decathlon.fr/search?" + urlencode({"Ntt": q}, quote_via=quote)
    return "https://click.linksynergy.com/deeplink?" + urlencode({"id": "GnFjGr9kD3Y", "mid": "44806", "murl": target})


def out(label, url):
    return f'<a href="{e(url)}" target="_blank" rel="sponsored nofollow noopener">{e(label)}</a>'


def amazon_dp(pid):
    """Fiche Amazon directe (référence copiée par le propriétaire dans data/amazon-asins.json)."""
    return amazon_links.product_url(amazon_links.load()[pid])


def amazon_soldes(products, searches):
    """Bloc Amazon des guides soldes : fiches directes puis rayons, sans prix ni promesse de remise."""
    direct = "".join(f"<li><strong>{e(why)}</strong>\u00a0: {out(name + chr(160) + '↗', amazon_dp(pid))}</li>" for why, name, pid in products)
    buttons = " ".join(f'<a class="cta" href="{e(amazon(q))}" target="_blank" rel="sponsored nofollow noopener">{e(label)}\u00a0↗</a>' for label, q in searches)
    return (f"<p>Ouvrez la fiche, notez le prix d'aujourd'hui, puis comparez-le le jour des soldes. Liens affiliés\u00a0: "
            f"nous touchons une commission si vous achetez, sans surcoût pour vous.</p>\n<ul class=\"checklist\">{direct}</ul>\n<p>{buttons}</p>")


GUIDES = [
    {
        "slug": "guide-soldes-hiver-2027",
        "title": "Soldes d'hiver 2027 : dates et bons plans | Prix Bas Malin",
        "h1": "Soldes d'hiver 2027 : dates, démarques et méthode pour acheter au bon prix",
        "description": "Soldes d'hiver 2027 du 6 janvier au 9 février : dates par département, démarques, prix de référence, retours et méthode pour repérer les vraies réductions.",
        "eyebrow": "Guide pratique · Soldes",
        "crumb": ("Offres du moment", "/offres.html"),
        "lead": "Les soldes d'hiver 2027 commencent le mercredi 6 janvier 2027 à 8 h dans la plupart des départements et se terminent le mardi 9 février 2027, une semaine plus tard que prévu. En ligne comme en boutique, voici comment préparer vos achats, suivre les démarques et éviter les fausses bonnes affaires.",
        "sections": [
            ("1. Les dates des soldes d'hiver 2027", """<p>Dans la grande majorité de la France métropolitaine, les soldes d'hiver 2027 se déroulent <strong>du mercredi 6 janvier 2027 à 8 h au mardi 9 février 2027</strong>. Elles durent exceptionnellement <strong>cinq semaines au lieu de quatre</strong>, d'après l'arrêté du 22 décembre 2026. Les mêmes dates s'appliquent aux sites marchands qui vendent en France.</p>
<p>Quelques territoires ont un calendrier décalé : en <strong>Meurthe-et-Moselle, Meuse, Moselle et Vosges</strong>, les soldes commencent plus tôt, le samedi 2 janvier 2027. La durée y est aussi portée à cinq semaines. Plusieurs territoires d'outre-mer ont leurs propres dates :</p>
<div class="tablewrap"><table><thead><tr><th>Territoire</th><th>Début des soldes d'hiver 2027</th></tr></thead><tbody>
<tr><td>Cas général en métropole</td><td>Mercredi 6 janvier, 8 h</td></tr>
<tr><td>Meurthe-et-Moselle, Meuse, Moselle, Vosges</td><td>Samedi 2 janvier</td></tr>
<tr><td>Guadeloupe</td><td>Samedi 2 janvier</td></tr>
<tr><td>Saint-Pierre-et-Miquelon</td><td>Mercredi 20 janvier</td></tr>
<tr><td>Saint-Barthélemy et Saint-Martin</td><td>Samedi 1er mai</td></tr>
<tr><td>La Réunion</td><td>Samedi 4 septembre (soldes d'été dès le 6 février)</td></tr>
</tbody></table></div>
<p class="muted">Source : <a href="https://www.entreprises.gouv.fr/espace-entreprises/s-informer-sur-la-reglementation/les-dates-des-soldes" target="_blank" rel="noopener">entreprises.gouv.fr</a>, consulté le 24 décembre 2026.</p>"""),
            ("À surveiller sur Amazon", amazon_soldes(
                [("Écouteurs", "AirPods Pro 3", "airpods-pro-3"), ("Enceinte portable", "JBL Flip 7", "jbl-flip-7"),
                 ("Montre connectée", "Apple Watch SE 3", "apple-watch-se-3"), ("Console", "Nintendo Switch 2", "switch-2")],
                [("Aspirateurs", "aspirateur balai sans fil"), ("Air fryers", "air fryer"), ("Machines à café", "machine à café grain"), ("Manteaux", "manteau hiver")])),
            ("Où regarder pendant les soldes : nos boutiques partenaires", f"""<p>Ces partenaires vendent en ligne en France. Vérifiez sur leur site quels articles sont soldés : toutes ne participent pas forcément. Liens affiliés : nous touchons une commission si vous achetez, sans surcoût pour vous.</p>
<ul class="checklist">
<li><strong>Sport, manteaux, chaussures</strong> : {out("Voir Decathlon ↗", decathlon("soldes"))}</li>
<li><strong>Lingerie gainante, bodys, leggings</strong> : {out("Voir BESHAP ↗", awin("132460"))}<br>Code <strong>SHAPE10</strong> : -10 %</li>
<li><strong>Robot aspirateur laveur</strong> : {out("Voir Narwal ↗", awin("114674"))}</li>
<li><strong>High-tech</strong> : {out("Voir Topbiz ↗", awin("22812"))}</li>
<li><strong>Caméra de surveillance</strong> : {out("Voir Imou ↗", awin("122426"))}<br>Code <strong>IMOUAFF5</strong> : -5 % jusqu'au 14 janvier</li>
</ul>
<p>Pour la lingerie, voyez aussi <a href="/beshap.html">notre sélection BESHAP</a>.</p>"""),
            ("2. Préparez votre liste dès maintenant", """<p>Les meilleures affaires partent dans les premières heures. Notez dès aujourd'hui les produits que vous voulez vraiment, leur référence exacte (taille, couleur, capacité) et le prix maximal que vous êtes prêt à payer.</p>
<p>Ajoutez-les à vos favoris chez les marchands et comparez les boutiques sur <a href="/prix/">nos fiches « Où acheter »</a> avant de valider.</p>
<div class="tip"><strong>Le réflexe Prix Bas Malin :</strong> le prix que vous voyez en décembre est votre point de comparaison. Si l'article soldé coûte à peine moins cher, ce n'est pas une vraie affaire.</div>"""),
            ("3. Comment vérifier qu'une réduction est réelle", """<p>Une annonce de réduction doit se calculer à partir du <strong>prix le plus bas pratiqué par le vendeur au cours des 30 jours précédents</strong> (article L112-1-1 du Code de la consommation). Méfiez-vous des pourcentages spectaculaires sur des prix de départ que vous n'avez jamais vus.</p>
<p>Pendant les soldes, les articles soldés doivent avoir été proposés à la vente depuis au moins un mois avant le début des soldes. Un produit « spécial soldes » arrivé la veille ne peut donc pas être soldé.</p>"""),
            ("4. Démarques : quand acheter ?", """<p>La plupart des enseignes appliquent une première remise dès l'ouverture, puis une <strong>deuxième et une troisième démarque</strong> au fil des semaines. Plus vous attendez, plus le prix baisse, mais plus le choix de tailles et de couleurs diminue.</p>
<ol class="checklist">
<li><strong>Le premier jour</strong> : pour les articles très demandés (tailles courantes, high-tech, nouveautés).</li>
<li><strong>Les 2e et 3e semaines</strong> : pour la mode et la maison, quand les démarques s'accumulent.</li>
<li><strong>La dernière semaine</strong> : pour les fins de séries, si la taille ou le modèle vous importe peu.</li>
</ol>"""),
            ("5. Retours, garantie et achats en ligne", """<p>Un article soldé reste couvert par la <strong>garantie légale de conformité</strong> : en cas de défaut, le vendeur doit réparer, remplacer ou rembourser, même pendant les soldes.</p>
<p>En ligne, auprès d'un professionnel, vous disposez en principe de <strong>14 jours de rétractation</strong> après réception, soldes compris. En magasin, l'échange d'un article sans défaut dépend de la politique de l'enseigne : demandez-la avant de payer.</p>"""),
            ("6. Les rayons à surveiller", f"""<p>Les soldes d'hiver sont particulièrement intéressants pour la <a href="/mode.html">mode</a> (manteaux, baskets, pulls), la <a href="/maison-deco.html">maison et la déco</a> (linge, petit électroménager), le {out("sport chez Decathlon", decathlon("soldes"))} et le <a href="/high-tech.html">high-tech</a> de la génération précédente.</p>
<p>Avant de payer, regardez <a href="/boutiques-partenaires.html">les codes promo officiels de nos partenaires</a> : certains se cumulent avec les soldes. Pour préparer vos achats : <a href="/guide-soldes-high-tech.html">que choisir en high-tech pendant les soldes</a>, <a href="/guide-chaussures-running-choisir.html">quelles chaussures de running</a> et <a href="/guide-lingerie-gainante-choisir.html">comment choisir une lingerie gainante</a>. Retrouvez aussi les produits de nos marchands partenaires dans <a href="/catalogue.html">le catalogue</a> : chaque fiche indique la date du prix affiché, à confirmer chez le marchand.</p>"""),
        ],
        "faq": [
            ("Quand commencent les soldes d'hiver 2027 ?", "Le mercredi 6 janvier 2027 à 8 h dans la plupart des départements, jusqu'au mardi 9 février 2027. Quatre départements de l'Est (54, 55, 57, 88) commencent le samedi 2 janvier."),
            ("Les soldes en ligne ont-elles les mêmes dates ?", "Oui, dans le cas général. Les sites de vente en ligne suivent le calendrier national, du 6 janvier au 9 février 2027, quel que soit le lieu du siège de l'entreprise."),
            ("Peut-on retourner un article soldé ?", "En ligne, vous avez en principe 14 jours de rétractation. En magasin, l'échange d'un article sans défaut n'est pas obligatoire, sauf si l'enseigne le propose. La garantie légale s'applique toujours en cas de défaut."),
        ],
        "links": [("Voir le catalogue", "/catalogue.html"), ("Où acheter", "/prix/"), ("Guide : payer moins cher en ligne", "/guide-payer-moins-cher-en-ligne.html")],
    },
    {
        "slug": "guide-soldes-high-tech",
        "title": "Soldes high-tech 2027 : quoi acheter ? | Prix Bas Malin",
        "h1": "Soldes high-tech 2027 : que faut-il acheter, et que faut-il éviter ?",
        "description": "Smartphone, console, écouteurs, tablette : ce qui vaut le coup pendant les soldes d'hiver 2027, les pièges à éviter et la méthode pour vérifier une remise.",
        "eyebrow": "Guide soldes · High-tech",
        "crumb": ("High-tech", "/high-tech.html"),
        "lead": "Les soldes d'hiver 2027 commencent le 6 janvier dans la plupart des départements. En high-tech, tout n'est pas soldé et toutes les remises ne se valent pas. Voici où regarder en premier, quoi laisser de côté et comment contrôler une promotion en deux minutes.",
        "sections": [
            ("1. Pourquoi le high-tech n'est pas soldé comme la mode", """<p>Un magasin de vêtements doit vider ses rayons avant la saison suivante. Un vendeur de high-tech, lui, déstocke surtout quand <strong>un nouveau modèle remplace l'ancien</strong>. Les produits qui viennent de sortir et qui se vendent bien sont donc rarement les plus remisés.</p>
<p>Autre différence : beaucoup d'offres de janvier sont de simples <strong>promotions</strong>, pas des soldes au sens de la loi. Ce n'est pas un problème si le prix est bon, mais ne vous fiez pas au mot affiché : fiez-vous au prix final.</p>"""),
            ("2. Ce qui mérite votre attention", """<ul class="checklist">
<li><strong>Le smartphone de la génération précédente</strong> : il garde de bonnes performances et reste mis à jour plusieurs années. Vérifiez la date de fin des mises à jour avant d'acheter. Notre guide <a href="/guide-choisir-smartphone.html">choisir un smartphone</a> détaille les critères.</li>
<li><strong>Les écouteurs et casques</strong> : les gammes se renouvellent souvent, et l'écart entre deux générations est parfois faible. Voir <a href="/guide-ecouteurs-sans-fil-petit-prix.html">bien choisir ses écouteurs à petit prix</a>.</li>
<li><strong>Les enceintes portables</strong> : le modèle précédent suffit à la plupart des usages. Comparez dans <a href="/prix/enceintes.html">nos fiches enceintes</a>.</li>
<li><strong>Les aspirateurs robots</strong> : les modèles changent vite, ce qui pousse les anciens vers la sortie. Notre <a href="/guide-choisir-aspirateur-robot.html">guide aspirateur robot</a> aide à trier les fonctions utiles.</li>
<li><strong>Les accessoires</strong> : coques, chargeurs, câbles. Utile seulement si vous en avez besoin : trois accessoires inutiles coûtent plus cher qu'une petite remise.</li>
</ul>"""),
            ("À surveiller sur Amazon", amazon_soldes(
                [("Écouteurs", "AirPods 4", "airpods-4"), ("Écouteurs avec réduction de bruit", "AirPods Pro 3", "airpods-pro-3"),
                 ("Petite enceinte", "JBL Go 4", "jbl-go-4"), ("Enceinte plus puissante", "JBL Flip 7", "jbl-flip-7"),
                 ("Montre connectée", "Apple Watch SE 3", "apple-watch-se-3"), ("Manette PS5", "DualSense", "dualsense")],
                [("Smartphones", "smartphone"), ("Casques", "casque bluetooth réduction de bruit"), ("Tablettes", "tablette tactile"), ("Robots aspirateurs", "robot aspirateur")])),
            ("3. Ce qu'il vaut mieux laisser de côté", """<ul class="checklist">
<li><strong>Un appareil qui ne reçoit plus de mises à jour de sécurité</strong>, même à très bas prix.</li>
<li><strong>Une référence inconnue</strong> créée pour une opération commerciale : si vous ne trouvez aucun test ni aucune fiche complète, passez votre chemin.</li>
<li><strong>Un pack</strong> dont vous n'utiliserez qu'un élément. Additionnez le prix des articles vendus seuls avant de conclure que le lot est avantageux.</li>
<li><strong>Une capacité trop juste</strong> : un stockage insuffisant et non extensible se regrette vite.</li>
</ul>
<div class="tip"><strong>Le réflexe Prix Bas Malin :</strong> demandez-vous si vous achèteriez cet appareil à ce prix sans l'étiquette « soldes ». Si la réponse est non, attendez.</div>"""),
            ("4. Vérifier une remise en deux minutes", """<ol class="checklist">
<li><strong>Relevez la référence exacte</strong> : modèle, capacité, couleur, année. Deux versions proches peuvent avoir des prix très différents.</li>
<li><strong>Cherchez cette référence chez deux ou trois autres marchands</strong>. Si tout le monde vend au même prix « soldé », la remise n'a rien d'exceptionnel.</li>
<li><strong>Lisez le prix de référence</strong> : pour une annonce de réduction, il doit correspondre au prix le plus bas pratiqué par le vendeur au cours des 30 jours précédents.</li>
<li><strong>Ajoutez la livraison</strong> et regardez qui vend : le site lui-même ou un vendeur tiers hébergé sur sa place de marché.</li>
<li><strong>Vérifiez l'état</strong> : neuf, reconditionné ou reprise de démonstration. Un reconditionné peut être une bonne affaire, à condition que ce soit écrit clairement.</li>
</ol>"""),
            ("5. Le calendrier à retenir", """<p>Dans la plupart des départements, les soldes vont du <strong>mercredi 6 janvier à 8 h au mardi 9 février 2027</strong>, soit cinq semaines cette année au lieu de quatre. Les dates par territoire sont dans notre <a href="/guide-soldes-hiver-2027.html">guide des soldes d'hiver 2027</a>.</p>
<p>Pour un produit très demandé, décidez de votre prix maximum <strong>avant</strong> le 6 janvier et regardez dès l'ouverture. Pour un modèle courant, vous pouvez attendre les semaines suivantes, en acceptant le risque de rupture.</p>"""),
            ("6. Garantie et droit de retour", """<p>Un appareil neuf acheté en soldes à un professionnel garde la <strong>garantie légale de conformité de deux ans</strong>. Une remise ne supprime pas ce droit.</p>
<p>Pour un achat en ligne à un professionnel, vous avez en principe <strong>14 jours pour changer d'avis</strong> après la réception. Conservez l'emballage et la facture, et lisez qui paie les frais de retour.</p>"""),
        ],
        "faq": [
            ("Les consoles sont-elles soldées en janvier ?", "Pas toujours. Les consoles récentes font plutôt l'objet de promotions ponctuelles ou de packs avec un jeu. Comparez le prix du pack à celui de la console et du jeu vendus séparément."),
            ("Vaut-il mieux acheter pendant les soldes ou au Black Friday ?", "Cela dépend du produit et du stock. Le bon moment est celui où le modèle voulu passe sous votre prix maximum, chez un vendeur fiable. Fixez ce montant à l'avance."),
            ("Un produit reconditionné peut-il être en soldes ?", "Oui, les soldes peuvent aussi concerner des marchandises d'occasion. L'état doit être indiqué clairement. Vérifiez la durée de garantie et l'état de la batterie."),
        ],
        "links": [("Comparer les produits high-tech", "/prix/"), ("Voir le catalogue", "/catalogue.html"), ("Codes promo partenaires", "/boutiques-partenaires.html#codes")],
    },
    {
        "slug": "guide-chaussures-running-choisir",
        "title": "Quelles chaussures de running choisir ? | Prix Bas Malin",
        "h1": "Quelles chaussures de running choisir pour débuter ou reprendre ?",
        "description": "Pointure, amorti, terrain, poids, usure : les critères simples pour choisir ses chaussures de running sans surpayer, surtout pendant les soldes.",
        "eyebrow": "Guide d'achat · Sport",
        "crumb": ("Sport", "/produits/sport.html"),
        "lead": "Nouvelle année, bonne résolution : vous vous mettez à courir ? La chaussure est le seul achat vraiment important. Pas besoin du modèle le plus cher : il faut une paire à votre pied, adaptée à votre terrain. Voici comment la choisir.",
        "sections": [
            ("1. Le confort passe avant tout", """<p>La meilleure chaussure est celle que vous oubliez en courant. Aucune fiche technique ne remplace un essai : si la paire gêne en magasin, elle gênera davantage après plusieurs kilomètres.</p>
<p>Essayez-les <strong>en fin de journée</strong>, quand le pied est légèrement gonflé, avec vos chaussettes de sport. Marchez, puis trottinez quelques mètres si le magasin le permet.</p>"""),
            ("2. Bien choisir sa pointure", """<p>En courant, le pied avance un peu dans la chaussure. Gardez environ <strong>un centimètre devant le gros orteil</strong>, soit souvent une demi-pointure à une pointure de plus que vos chaussures de ville.</p>
<ul class="checklist">
<li>Le talon ne doit pas glisser quand vous marchez.</li>
<li>L'avant du pied doit pouvoir s'étaler, sans être comprimé sur les côtés.</li>
<li>Les pointures varient d'une marque à l'autre : comparez la longueur en centimètres, pas seulement le numéro.</li>
</ul>"""),
            ("3. Route, chemin ou les deux ?", """<div class="tablewrap"><table><thead><tr><th>Où courez-vous ?</th><th>Type de chaussure</th><th>À vérifier</th></tr></thead><tbody>
<tr><td>Route, trottoir, tapis</td><td>Running route</td><td>Amorti confortable, semelle assez lisse</td></tr>
<tr><td>Forêt, sentier, boue</td><td>Trail</td><td>Crampons, protection à l'avant du pied</td></tr>
<tr><td>Parc et chemins faciles</td><td>Route polyvalente ou modèle mixte</td><td>Accroche correcte sur sol humide</td></tr>
<tr><td>Salle et cours collectifs</td><td>Chaussure de training</td><td>Stabilité sur les côtés</td></tr>
</tbody></table></div>
<p>Une chaussure de trail sur le bitume s'use plus vite. À l'inverse, une chaussure de route glisse dans la boue. Choisissez selon le terrain que vous fréquentez <strong>le plus souvent</strong>.</p>"""),
            ("4. Amorti, poids, plaque : ce qui compte vraiment", """<ul class="checklist">
<li><strong>L'amorti</strong> : plus il est épais, plus la sensation est douce. C'est surtout une affaire de goût. Pour débuter, un amorti moyen convient à beaucoup de coureurs.</li>
<li><strong>Le poids</strong> : une paire légère est agréable pour aller vite, mais ce n'est pas une priorité quand on commence.</li>
<li><strong>La plaque carbone</strong> : pensée pour la compétition, souvent chère. Inutile pour deux sorties par semaine.</li>
<li><strong>L'imperméabilité</strong> : pratique sous la pluie, mais la chaussure respire moins et sèche plus lentement une fois l'eau entrée.</li>
</ul>
<div class="tip"><strong>Le réflexe Prix Bas Malin :</strong> pour débuter, prenez un modèle simple de la saison précédente. Une nouvelle couleur ou un numéro de version de plus ne vous fera pas courir plus vite.</div>"""),
            ("5. Payer moins cher sans se tromper", f"""<p>Les soldes d'hiver sont un bon moment, car les anciennes couleurs laissent leur place. Les pointures courantes partent vite : repérez votre modèle et votre taille avant le <a href="/guide-soldes-hiver-2027.html">début des soldes</a>.</p>
<ul class="checklist">
<li>Regardez les marques de distributeur, souvent suffisantes pour courir une à deux fois par semaine : {out("chaussures de running chez Decathlon", decathlon("chaussures running"))}.</li>
<li>Pour les sentiers, comparez aussi {out("les modèles de trail chez Decathlon", decathlon("chaussures trail"))}.</li>
<li>Vérifiez la politique de retour : beaucoup d'enseignes demandent une paire propre, essayée à l'intérieur seulement.</li>
</ul>"""),
            ("6. Quand faut-il les remplacer ?", """<p>On cite souvent un repère de <strong>500 à 800 kilomètres</strong>, mais il dépend de votre poids, du terrain et du modèle. Fiez-vous surtout aux signes visibles : semelle lisse, mousse tassée, talon qui penche, inconfort nouveau.</p>
<p>Laissez sécher vos chaussures à l'air libre, loin d'un radiateur, et évitez la machine à laver : elles dureront plus longtemps. En cas de douleur qui persiste, demandez conseil à un médecin ou à un kinésithérapeute avant de changer de modèle.</p>"""),
        ],
        "faq": [
            ("Faut-il dépenser beaucoup pour bien débuter ?", "Non. Pour une ou deux sorties par semaine, un modèle simple et confortable suffit. Gardez votre budget pour une paire bien ajustée plutôt que pour des technologies de compétition."),
            ("Peut-on courir avec des baskets de ville ?", "Pour un essai très court, oui, mais elles amortissent peu et tiennent moins bien le pied. Si vous courez chaque semaine, prenez une vraie chaussure de running."),
            ("Faut-il une analyse de foulée avant d'acheter ?", "Ce n'est pas indispensable. Elle peut donner des indications, mais le confort ressenti à l'essai reste un très bon guide. Si vous avez des douleurs, voyez un professionnel de santé."),
        ],
        "links": [("Chaussures de running chez Decathlon", decathlon("chaussures running")), ("Voir les produits sport", "/produits/sport.html"), ("Guide des soldes", "/guide-soldes-hiver-2027.html")],
    },
    {
        "slug": "guide-lingerie-gainante-choisir",
        "title": "Lingerie gainante : comment bien choisir ? | Prix Bas Malin",
        "h1": "Lingerie gainante : comment choisir la bonne taille et le bon modèle ?",
        "description": "Culotte haute, body, panty ou short : quel modèle gainant choisir selon la tenue, comment prendre ses mesures et éviter l'erreur de la taille trop petite.",
        "eyebrow": "Guide d'achat · Mode",
        "crumb": ("Mode", "/mode.html"),
        "lead": "Sous une robe de fête, un pantalon ajusté ou une tenue de mariage, la lingerie gainante lisse la silhouette. Encore faut-il qu'elle soit confortable. Le secret tient en deux points : la bonne taille et le bon modèle pour la tenue.",
        "sections": [
            ("1. Ce qu'elle fait, et ce qu'elle ne fait pas", """<p>Une pièce gainante <strong>lisse et maintient</strong> pendant que vous la portez. Elle évite les marques sous un tissu fin et aide un vêtement à mieux tomber. Elle ne fait pas maigrir et ne change rien une fois retirée : méfiez-vous des publicités qui promettent le contraire.</p>
<p>Vous n'en avez jamais « besoin » pour porter une tenue. C'est un choix de confort et de style, rien de plus.</p>"""),
            ("2. Quel modèle pour quelle tenue ?", """<div class="tablewrap"><table><thead><tr><th>Tenue</th><th>Modèle adapté</th><th>Pourquoi</th></tr></thead><tbody>
<tr><td>Robe moulante</td><td>Body ou combinaison</td><td>Pas de démarcation à la taille</td></tr>
<tr><td>Jupe ou robe fluide</td><td>Short ou panty</td><td>Limite aussi les frottements entre les cuisses</td></tr>
<tr><td>Pantalon taille haute</td><td>Culotte haute</td><td>Maintient le ventre sans épaisseur sur la jambe</td></tr>
<tr><td>Dos nu ou grand décolleté</td><td>Culotte haute ou body à dos échancré</td><td>Reste invisible</td></tr>
<tr><td>Tous les jours</td><td>Culotte à maintien léger</td><td>Plus facile à garder longtemps</td></tr>
</tbody></table></div>"""),
            ("3. Prendre ses mesures correctement", """<ol class="checklist">
<li><strong>La taille</strong> : passez le mètre à l'endroit le plus étroit du buste, sans serrer.</li>
<li><strong>Les hanches</strong> : mesurez à l'endroit le plus large, pieds joints.</li>
<li><strong>La poitrine</strong>, pour un body : mesurez au point le plus fort, bras le long du corps.</li>
<li>Reportez-vous au <strong>tableau de la marque</strong>, pas à votre taille habituelle : il change d'un fabricant à l'autre.</li>
</ol>
<div class="tip"><strong>L'erreur classique :</strong> prendre une taille en dessous « pour que ça gaine plus ». Le tissu roule, crée des bourrelets et devient vite désagréable. Entre deux tailles, prenez en général la plus grande.</div>"""),
            ("4. Maintien léger, moyen ou fort", """<ul class="checklist">
<li><strong>Léger</strong> : lisse sous les vêtements, pour la journée entière.</li>
<li><strong>Moyen</strong> : bon compromis pour un repas, un mariage ou une soirée.</li>
<li><strong>Fort</strong> : pour quelques heures et une tenue précise.</li>
</ul>
<p>Dans tous les cas, vous devez pouvoir respirer, vous asseoir et manger normalement. Fourmillements, douleur ou gêne pour respirer : retirez la pièce. En cas de grossesse, de suite d'opération ou de problème de circulation, demandez d'abord l'avis d'un professionnel de santé.</p>"""),
            ("5. Matière, couleur et finitions", """<ul class="checklist">
<li><strong>La couleur</strong> : sous du blanc ou un tissu clair, une teinte proche de votre peau se voit moins que le blanc.</li>
<li><strong>Le gousset en coton</strong> : plus agréable au quotidien.</li>
<li><strong>Les bords plats ou sans couture</strong> : moins de marques sous le tissu.</li>
<li><strong>Les bandes antiglisse</strong> : utiles pour une culotte haute qui a tendance à rouler. Vérifiez la composition si vous êtes allergique au latex ou au silicone.</li>
</ul>
<p>Pour l'entretien, suivez l'étiquette : un lavage doux, sans sèche-linge ni adoucissant, préserve l'élasticité.</p>"""),
            ("6. Acheter au bon prix", f"""<p>Mieux vaut une pièce que vous porterez vraiment qu'un lot de trois oublié dans un tiroir. Avant de commander en ligne, lisez les <strong>conditions de retour</strong> : pour des raisons d'hygiène, certains sous-vêtements ne sont pas repris une fois descellés ou portés.</p>
<p>Parmi nos partenaires, {out("la marque française BESHAP", awin("132460"))} est spécialisée dans la lingerie gainante. Le code <strong>SHAPE10</strong> y est annoncé pour 10 % de réduction : vérifiez qu'il est toujours actif dans <a href="/boutiques-partenaires.html#codes">notre liste de codes promo</a> avant de payer. Pensez aussi aux <a href="/guide-soldes-hiver-2027.html">soldes d'hiver</a>, qui durent cinq semaines en 2027.</p>"""),
        ],
        "faq": [
            ("Faut-il prendre une taille en dessous ?", "Non. Prenez la taille indiquée par le tableau de la marque d'après vos mesures. Une pièce trop petite roule, marque la peau et se voit davantage sous les vêtements."),
            ("Peut-on porter une gaine toute la journée ?", "Un maintien léger se porte plus facilement longtemps. Gardez les maintiens forts pour quelques heures. Retirez la pièce si vous avez mal, des fourmillements ou du mal à respirer."),
            ("Quel modèle ne se voit pas sous une robe moulante ?", "Un body ou une combinaison sans couture, d'une teinte proche de votre peau, évite la démarcation à la taille."),
        ],
        "links": [("Notre sélection BESHAP", "/beshap.html"), ("Découvrir BESHAP", awin("132460")), ("Codes promo partenaires", "/boutiques-partenaires.html#codes"), ("Voir la mode", "/mode.html")],
    },
    {
        "slug": "guide-ordinateur-portable-choisir",
        "title": "Quel ordinateur portable choisir ? | Prix Bas Malin",
        "h1": "Quel ordinateur portable choisir selon votre usage ?",
        "description": "Mémoire, stockage, processeur, écran, autonomie : les critères qui comptent pour choisir un PC portable ou un MacBook, et les pièges des petits prix.",
        "eyebrow": "Guide d'achat · Informatique",
        "crumb": ("Ordinateurs portables", "/prix/ordinateurs-portables.html"),
        "lead": "Études, bureautique, retouche photo ou jeux : on n'a pas tous besoin du même ordinateur. Ce guide vous aide à payer pour ce qui compte et à repérer les modèles trop limités, même quand leur prix fait envie.",
        "sections": [
            ("1. Partez de votre usage", """<div class="tablewrap"><table><thead><tr><th>Usage</th><th>Mémoire vive</th><th>Stockage SSD</th><th>Priorité</th></tr></thead><tbody>
<tr><td>Internet, mails, vidéos</td><td>8 Go au minimum</td><td>256 Go</td><td>Écran et autonomie</td></tr>
<tr><td>Études, télétravail</td><td>16 Go conseillés</td><td>512 Go</td><td>Clavier, poids, webcam</td></tr>
<tr><td>Photo, création</td><td>16 Go ou plus</td><td>512 Go à 1 To</td><td>Qualité de l'écran, processeur</td></tr>
<tr><td>Jeux, montage vidéo</td><td>16 à 32 Go</td><td>1 To</td><td>Carte graphique, refroidissement</td></tr>
</tbody></table></div>
<p>Ces repères sont volontairement simples. Si vous gardez vos ordinateurs longtemps, prenez un cran au-dessus en mémoire : sur beaucoup de portables fins, elle est <strong>soudée et ne pourra pas être augmentée</strong>.</p>"""),
            ("2. Les pièges des ordinateurs très bon marché", """<ul class="checklist">
<li><strong>4 Go de mémoire</strong> : suffisant pour très peu de choses aujourd'hui. L'appareil ralentit dès que plusieurs onglets sont ouverts.</li>
<li><strong>64 ou 128 Go de stockage</strong> : le système et ses mises à jour en occupent déjà une bonne partie.</li>
<li><strong>Un stockage eMMC</strong> à la place d'un SSD : c'est nettement plus lent.</li>
<li><strong>Un écran de basse définition</strong> : visez au moins 1920 × 1080 pixels.</li>
<li><strong>Un modèle de reprise vendu sous Windows 10</strong> : son support standard s'est arrêté en octobre 2025. Vérifiez qu'il est compatible avec Windows 11.</li>
</ul>"""),
            ("3. Windows, Mac ou Chromebook ?", """<p><strong>Windows</strong> offre le plus grand choix et la meilleure compatibilité avec les logiciels et les jeux. Un <strong>MacBook</strong> est apprécié pour son autonomie, sa finition et sa valeur de revente, mais sa mémoire et son stockage se choisissent définitivement à l'achat. Un <strong>Chromebook</strong> convient à un usage presque entièrement en ligne : contrôlez sa date de fin de mises à jour.</p>
<p>Avant de changer de système, faites la liste des logiciels dont vous avez vraiment besoin et vérifiez qu'ils existent dessus. Vous pouvez parcourir les modèles dans <a href="/prix/ordinateurs-portables.html">nos fiches ordinateurs portables</a>.</p>"""),
            ("4. Écran, clavier, poids : le confort de tous les jours", """<ul class="checklist">
<li><strong>13 à 14 pouces</strong> : le bon format pour se déplacer chaque jour.</li>
<li><strong>15 à 16 pouces</strong> : plus confortable à la maison, mais plus lourd.</li>
<li><strong>La luminosité</strong> : importante si vous travaillez près d'une fenêtre. Un écran mat limite les reflets.</li>
<li><strong>Le clavier</strong> : vérifiez qu'il est bien en AZERTY et, si vous voyagez, rétroéclairé.</li>
<li><strong>Les prises</strong> : comptez vos besoins en USB classique, USB-C et HDMI. Un adaptateur oublié peut gâcher une présentation.</li>
</ul>"""),
            ("5. Autonomie, recharge et réparation", """<p>L'autonomie annoncée est mesurée dans des conditions favorables. En usage réel, attendez-vous à moins, et cherchez des tests indépendants. La recharge en <strong>USB-C</strong> est un vrai plus : un même chargeur peut servir à plusieurs appareils.</p>
<p>Regardez aussi l'<strong>indice de réparabilité</strong> affiché en France sur les ordinateurs portables. Une batterie et un SSD remplaçables prolongent la vie de la machine.</p>
<div class="tip"><strong>Le réflexe Prix Bas Malin :</strong> un modèle professionnel reconditionné par un vendeur sérieux peut être mieux construit qu'un ordinateur neuf d'entrée de gamme. Comparez l'état, la garantie et l'âge de la batterie.</div>"""),
            ("6. Quand et comment acheter", """<p>Les bonnes périodes sont les <a href="/guide-soldes-hiver-2027.html">soldes de janvier</a>, la rentrée et la fin novembre. Notez la <strong>référence complète</strong> du modèle : un même nom commercial peut cacher plusieurs processeurs et plusieurs quantités de mémoire.</p>
<p>Méfiez-vous des lots avec sacoche et souris : comparez d'abord l'ordinateur seul. Et si vous êtes étudiant, regardez les tarifs éducation des fabricants avant de payer le prix public. D'autres astuces sont dans notre guide <a href="/guide-payer-moins-cher-en-ligne.html">payer moins cher en ligne</a>.</p>"""),
        ],
        "faq": [
            ("8 Go de mémoire suffisent-ils ?", "Pour internet, les mails et la vidéo, oui dans la plupart des cas. Pour travailler avec de nombreux onglets ou garder l'ordinateur plusieurs années, 16 Go sont plus confortables."),
            ("Faut-il acheter un ordinateur reconditionné ?", "C'est une bonne option si le vendeur est identifié, l'état clairement décrit et la garantie écrite. Demandez l'état de la batterie et vérifiez la compatibilité avec le système actuel."),
            ("Un ordinateur portable peut-il remplacer une tablette ?", "Oui pour écrire et travailler. Pour lire, regarder des vidéos dans le canapé ou dessiner, une tablette est souvent plus pratique. Notre guide des tablettes détaille la différence."),
        ],
        "links": [("Voir les ordinateurs portables", "/prix/ordinateurs-portables.html"), ("Guide : quelle tablette choisir ?", "/guide-tablette-choisir.html"), ("Rechercher sur Amazon", amazon("ordinateur portable 16 Go"))],
    },
    {
        "slug": "guide-tablette-choisir",
        "title": "Quelle tablette choisir ? Le guide simple | Prix Bas Malin",
        "h1": "Quelle tablette choisir pour la famille, les études ou les films ?",
        "description": "iPad ou Android, taille d'écran, stockage, mises à jour, stylet et contrôle parental : le guide simple pour choisir une tablette sans payer pour rien.",
        "eyebrow": "Guide d'achat · Tablettes",
        "crumb": ("Tablettes", "/prix/tablettes.html"),
        "lead": "Regarder un film, lire, dessiner, occuper les enfants en voiture : une tablette rend service si elle correspond à l'usage. Voici comment choisir la taille, le système et le stockage, et quels accessoires prévoir dans le budget.",
        "sections": [
            ("1. À quoi va-t-elle servir ?", """<div class="tablewrap"><table><thead><tr><th>Usage</th><th>Taille conseillée</th><th>À privilégier</th></tr></thead><tbody>
<tr><td>Lecture, voyage</td><td>8 à 9 pouces</td><td>Poids léger</td></tr>
<tr><td>Films, internet, famille</td><td>10 à 11 pouces</td><td>Bon écran, haut-parleurs corrects</td></tr>
<tr><td>Prise de notes, dessin</td><td>11 à 13 pouces</td><td>Stylet compatible, réactivité</td></tr>
<tr><td>Enfants</td><td>8 à 10 pouces</td><td>Coque renforcée, contrôle parental</td></tr>
</tbody></table></div>
<p>Pour écrire de longs documents ou utiliser des logiciels complets, un ordinateur reste plus adapté : voyez notre guide <a href="/guide-ordinateur-portable-choisir.html">quel ordinateur portable choisir</a>.</p>"""),
            ("2. iPad ou Android ?", """<p>L'<strong>iPad</strong> dispose d'un large choix d'applications conçues pour les grands écrans et d'un bon suivi des mises à jour. Son stockage ne s'agrandit pas : il faut bien le choisir au départ.</p>
<p>Les tablettes <strong>Android</strong> couvrent plus de prix et de formats. Certaines acceptent une carte microSD. La durée des mises à jour varie beaucoup selon la marque et la gamme : c'est le premier point à vérifier.</p>
<p>Le plus simple est souvent de rester dans le même univers que votre téléphone : photos, applications déjà achetées et partages fonctionnent plus facilement. Comparez les modèles dans <a href="/prix/tablettes.html">nos fiches tablettes</a>, par exemple l'<a href="/prix/ipad-a16.html">iPad A16</a>.</p>"""),
            ("3. Stockage et mémoire : ne prenez pas trop juste", """<ul class="checklist">
<li><strong>64 Go</strong> : pour le streaming et quelques applications, à condition de peu télécharger.</li>
<li><strong>128 Go</strong> : un choix équilibré pour une famille.</li>
<li><strong>256 Go et plus</strong> : pour les films hors connexion, les gros jeux, la photo ou le dessin.</li>
</ul>
<p>Sur Android, regardez aussi la mémoire vive. En dessous de 4 Go, l'usage devient vite lent ; 6 Go ou plus apportent un vrai confort.</p>"""),
            ("4. Écran, son et connexion", """<ul class="checklist">
<li><strong>La définition</strong> : sur 10 pouces et plus, évitez les écrans dont la largeur est inférieure à 1920 pixels si vous regardez des films.</li>
<li><strong>Les services vidéo</strong> : certaines tablettes peu connues ne lisent pas les plateformes de streaming en haute définition. Vérifiez la certification Widevine L1 sur Android.</li>
<li><strong>Le son</strong> : deux haut-parleurs placés de chaque côté sont préférables.</li>
<li><strong>Wi-Fi ou 5G</strong> : le Wi-Fi suffit presque toujours, car votre téléphone peut partager sa connexion.</li>
</ul>"""),
            ("5. Pour un enfant : les bons réglages", """<p>Créez un <strong>compte enfant</strong> dès la première utilisation, fixez un temps d'écran et bloquez les achats par un code. Apple et Google proposent gratuitement ces réglages.</p>
<p>Une tablette ordinaire avec une bonne coque dure souvent plus longtemps qu'un modèle « jouet » : l'enfant grandit, et la tablette pourra servir à toute la famille.</p>
<div class="tip"><strong>Le réflexe Prix Bas Malin :</strong> ajoutez la coque, le film de protection, le stylet et le clavier au total <strong>avant</strong> de comparer. Les accessoires peuvent changer complètement le classement.</div>"""),
            ("6. Bien acheter pendant les soldes", """<p>La génération précédente est souvent le meilleur compromis, tant qu'elle reçoit encore des mises à jour. Notez la référence, la capacité et la version (Wi-Fi ou 5G), puis comparez-les chez plusieurs vendeurs avant le <a href="/guide-soldes-hiver-2027.html">6 janvier 2027</a>.</p>
<p>Écartez les tablettes sans marque aux caractéristiques spectaculaires : une quantité de mémoire annoncée comme « extensible » ou « virtuelle » n'est pas de la vraie mémoire vive. Pour contrôler une remise, suivez la méthode de notre <a href="/guide-soldes-high-tech.html">guide des soldes high-tech</a>.</p>"""),
        ],
        "faq": [
            ("Quelle taille de tablette choisir ?", "10 à 11 pouces conviennent à la plupart des familles. Prenez 8 à 9 pouces pour lire et voyager, et 12 à 13 pouces pour dessiner ou travailler avec un clavier."),
            ("Une tablette peut-elle remplacer un ordinateur ?", "Pour naviguer, lire et répondre à des mails, oui. Pour de longs documents, certains logiciels ou plusieurs fenêtres ouvertes, un ordinateur portable reste plus pratique."),
            ("Faut-il une version 5G ?", "Seulement si vous l'utilisez souvent hors de chez vous sans pouvoir partager la connexion de votre téléphone. Elle coûte plus cher et demande un forfait."),
        ],
        "links": [("Voir les tablettes", "/prix/tablettes.html"), ("Guide : quel ordinateur portable ?", "/guide-ordinateur-portable-choisir.html"), ("Rechercher sur Amazon", amazon("tablette tactile"))],
    },
    {
        "slug": "guide-cadeaux-derniere-minute",
        "title": "Cadeaux de Noël de dernière minute | Prix Bas Malin",
        "h1": "Cadeaux de Noël de dernière minute : nos idées pour être à l'heure",
        "description": "Plus que quelques jours avant Noël ? Livraison rapide, retrait en magasin, idées par budget et pièges à éviter : trouvez un vrai cadeau à temps.",
        "eyebrow": "Guide cadeaux · Dernière minute",
        "crumb": ("Idées cadeaux", "/idees-cadeaux/"),
        "lead": "Noël approche et il manque encore un cadeau ? Pas de panique : avec les bons réflexes, on trouve encore un cadeau utile et bien choisi, livré à temps. Voici la méthode, des idées par budget et les pièges à éviter quand on achète dans l'urgence.",
        "sections": [
            ("1. Le bon réflexe : vérifier la date de livraison d'abord", """<p>Avant de regarder le prix, regardez la <strong>date de livraison garantie</strong> affichée sur la fiche produit. Elle change selon le vendeur, l'adresse et le mode de livraison. Trois options pour gagner du temps :</p>
<ul class="checklist">
<li><strong>La livraison express</strong> : souvent payante, mais elle peut sauver un cadeau. Comparez son coût au prix du produit.</li>
<li><strong>Le retrait en magasin ou en point relais</strong> : beaucoup d'enseignes proposent de commander en ligne et de récupérer le jour même ou le lendemain.</li>
<li><strong>Le vendeur expédiant depuis la France</strong> : un produit envoyé de l'étranger peut arriver après les fêtes, même s'il est moins cher.</li>
</ul>
<div class="tip"><strong>L'astuce :</strong> si la livraison n'est pas garantie avant le 24 décembre, imprimez une photo du cadeau à glisser sous le sapin : le vrai cadeau arrivera quelques jours plus tard.</div>"""),
            ("2. Petit budget : les cadeaux qui font plaisir", f"""<p>Un petit prix n'empêche pas de faire plaisir, à condition de viser l'utile ou le gourmand : un <strong>plaid</strong> tout doux, une <strong>bougie parfumée</strong>, un <strong>coffret de thés ou de chocolats</strong>, une <strong>batterie externe</strong>, des <strong>écouteurs</strong> sans fil d'entrée de gamme (voir notre <a href="/guide-ecouteurs-sans-fil-petit-prix.html">guide écouteurs</a>).</p>
<p>À comparer : {out("plaids", amazon("plaid"))} · {out("coffrets gourmands", amazon("coffret cadeau gourmand"))} · {out("batteries externes", amazon("batterie externe"))}.</p>"""),
            ("3. Budget moyen : les valeurs sûres", f"""<p>Pour un cadeau plus marquant : un <strong>bijou</strong> simple (voir <a href="/guide-quel-bijou-offrir.html">quel bijou offrir</a>), une <strong>montre</strong> (voir <a href="/guide-quelle-montre-offrir.html">quelle montre offrir</a>), un <strong>air fryer</strong> (voir <a href="/guide-air-fryer-pas-cher.html">notre guide</a>) ou une <strong>machine à café</strong> (voir <a href="/guide-quelle-machine-a-cafe-choisir.html">notre guide</a>).</p>
<p>À comparer : {out("bijoux", amazon("bijoux femme"))} · {out("montres", amazon("montre"))} · {out("air fryers", amazon("air fryer"))}.</p>"""),
            ("4. Gros cadeau à plusieurs", """<p>Une console (voir <a href="/guide-quelle-ps5-choisir.html">quelle PS5 choisir</a>), un <a href="/guide-velo-electrique-choisir.html">vélo électrique</a> ou un <a href="/guide-choisir-aspirateur-robot.html">aspirateur robot</a> : en dernière minute, vérifiez surtout le <strong>stock</strong> et la <strong>date de livraison</strong>, car les modèles les plus demandés partent vite en décembre. Consultez aussi <a href="/prix/">les boutiques</a> pour éviter de payer une « fausse promo ».</p>"""),
            ("5. Les cadeaux sans livraison", """<p>Quand il est vraiment trop tard pour une livraison, il reste les cadeaux <strong>dématérialisés</strong> : carte cadeau d'une enseigne que la personne aime, abonnement (musique, vidéo, magazine), place de concert ou de spectacle, bon pour une activité ou un restaurant. Ajoutez un petit mot écrit à la main : c'est ce qui fait la différence.</p>"""),
            ("6. Les pièges de l'achat en urgence", """<ol class="checklist">
<li><strong>Payer plus cher sans le voir</strong> : ajoutez les frais de livraison express avant de comparer.</li>
<li><strong>Les vendeurs inconnus</strong> : sur une marketplace, vérifiez qui vend réellement et ses avis.</li>
<li><strong>Les fausses réductions</strong> : un prix barré n'est pas une preuve, comparez chez plusieurs marchands.</li>
<li><strong>Oublier le ticket cadeau</strong> : demandez-le pour permettre un échange après les fêtes.</li>
</ol>"""),
        ],
        "faq": [
            ("Jusqu'à quand peut-on commander pour Noël ?", "Chaque boutique annonce sa propre date limite selon le mode de livraison. Fiez-vous à la date de livraison garantie affichée sur la fiche produit, et privilégiez le retrait en magasin si elle est trop juste."),
            ("Quel cadeau offrir quand il est trop tard pour la livraison ?", "Une carte cadeau, un abonnement, une place de spectacle ou un bon pour une activité. Vous pouvez aussi offrir une photo imprimée du cadeau commandé, qui arrivera après les fêtes."),
            ("Peut-on échanger un cadeau acheté en dernière minute ?", "Pour un achat en ligne auprès d'un professionnel, vous disposez en principe de 14 jours de rétractation après réception, et beaucoup de boutiques allongent ce délai pour les fêtes. Vérifiez leurs conditions."),
        ],
        "links": [("Guide cadeaux de Noël", "/guide-cadeaux-noel-2026.html"), ("Toutes nos idées cadeaux", "/idees-cadeaux/"), ("Idées cadeaux sur Amazon", amazon("idée cadeau noël"))],
    },
    {
        "slug": "guide-quel-bijou-offrir",
        "title": "Quel bijou offrir à Noël : bien choisir | Prix Bas Malin",
        "h1": "Quel bijou offrir à Noël ? Le guide pour ne pas se tromper",
        "description": "Or, argent ou acier, taille de bague, longueur de collier, allergies : les critères simples pour offrir le bon bijou à Noël, sans se tromper.",
        "eyebrow": "Guide cadeaux · Bijoux",
        "crumb": ("Idées cadeaux", "/idees-cadeaux/"),
        "lead": "Un bijou est un cadeau qui se garde toute une vie, à condition de choisir le bon métal, la bonne taille et un style que la personne portera vraiment. Voici les repères simples pour bien choisir, même sans s'y connaître.",
        "sections": [
            ("1. Le métal : or, argent, plaqué ou acier ?", """<p>Le métal décide du prix, de la durée de vie et du confort :</p>
<ul class="checklist">
<li><strong>Or 18 carats (poinçon 750)</strong> : 75 % d'or pur, ne s'oxyde pas, se garde toute une vie. C'est le choix des grandes occasions.</li>
<li><strong>Or 9 carats (375)</strong> : moins cher et plus résistant aux rayures, mais moins riche en or.</li>
<li><strong>Argent 925</strong> : bon rapport qualité-prix, mais il noircit avec le temps ; un chiffon spécial suffit à le raviver.</li>
<li><strong>Plaqué or</strong> : une fine couche d'or sur un autre métal ; joli et abordable, mais la couche finit par s'user.</li>
<li><strong>Acier inoxydable</strong> : très solide, ne noircit pas, idéal pour un usage quotidien et un petit budget.</li>
</ul>
<div class="tip"><strong>L'astuce :</strong> regardez la couleur des bijoux que la personne porte déjà (doré, argenté, rosé) et restez dans la même teinte.</div>"""),
            ("2. Attention aux allergies", """<p>Certaines personnes réagissent au <strong>nickel</strong>, souvent présent dans les bijoux fantaisie. Si vous avez un doute, choisissez de l'or, de l'argent 925, de l'acier inoxydable chirurgical ou du titane, et cherchez la mention <strong>« sans nickel »</strong> ou « hypoallergénique ». C'est particulièrement important pour les boucles d'oreilles.</p>"""),
            ("3. La bonne taille : bague, collier, bracelet", """<p><strong>Bague</strong> : en France, la taille correspond au tour de doigt en millimètres (par exemple taille 52 = 52 mm). Empruntez discrètement une bague déjà portée et mesurez son diamètre intérieur, ou choisissez un modèle <strong>ajustable</strong>.</p>
<p><strong>Collier</strong> : 40 à 45 cm tombent à la base du cou (le plus courant pour une femme), 50 à 60 cm tombent sur le torse (plus courant pour un homme ou pour porter sur un pull).</p>
<p><strong>Bracelet</strong> : comptez le tour de poignet plus 1 à 2 cm pour être à l'aise. Les modèles avec chaînette d'extension évitent les erreurs.</p>"""),
            ("4. Quel bijou pour qui ?", f"""<p><strong>Pour une femme</strong> : les boucles d'oreilles puces, le collier fin avec pendentif ou le bracelet jonc sont des valeurs sûres, faciles à porter tous les jours.</p>
<p><strong>Pour un homme</strong> : chaîne en acier ou en argent, gourmette, bracelet en cuir ou chevalière. Une belle <a href="/guide-quelle-montre-offrir.html">montre</a> reste aussi un grand classique.</p>
<p><strong>Pour un enfant ou un ado</strong> : privilégiez l'argent ou l'acier, résistants et sans risque d'allergie, et un fermoir solide.</p>
<p>Pour comparer : {out("bijoux femme sur Amazon", amazon("bijoux femme"))} · {out("bijoux homme sur Amazon", amazon("bijoux homme"))} · {out("colliers en argent 925", amazon("collier argent 925"))}.</p>"""),
            ("5. Gravure, écrin et présentation", """<p>Une <strong>gravure</strong> (initiales, date, petit mot) rend le bijou unique, mais un bijou gravé n'est en général <strong>ni repris ni échangé</strong> : soyez sûr de la taille avant. Vérifiez aussi que le bijou est livré dans un <strong>écrin</strong> : la présentation fait partie du cadeau.</p>"""),
            ("6. Les pièges à éviter", """<ol class="checklist">
<li><strong>Confondre « doré » et « or »</strong> : seul le poinçon (750, 585, 375) garantit de l'or massif.</li>
<li><strong>Les fausses réductions</strong> : une « remise de 70 % » sur un bijou est rarement réelle. Comparez chez plusieurs vendeurs.</li>
<li><strong>Oublier le ticket cadeau</strong> : demandez si l'échange de taille est possible après les fêtes.</li>
<li><strong>Commander trop tard</strong> : vérifiez la date de livraison garantie avant le 24 décembre.</li>
</ol>"""),
        ],
        "faq": [
            ("Comment connaître la taille de bague sans demander ?", "Empruntez une bague qu'elle porte au même doigt et mesurez son diamètre intérieur, ou posez-la sur un baguier en bijouterie. À défaut, choisissez un modèle ajustable."),
            ("L'argent 925 noircit-il ?", "Oui, l'argent s'oxyde au contact de l'air et de la peau. Un simple chiffon de nettoyage pour argent lui rend son éclat. L'acier inoxydable, lui, ne noircit pas."),
            ("Un bijou plaqué or est-il un bon cadeau ?", "Oui pour un petit budget ou un bijou de mode, mais la couche d'or s'use avec le temps. Pour un bijou qu'on garde toute une vie, préférez l'or massif (poinçon 750 ou 375)."),
        ],
        "links": [("Quelle montre offrir", "/guide-quelle-montre-offrir.html"), ("Guide cadeaux de Noël", "/guide-cadeaux-noel-2026.html"), ("Bijoux sur Amazon", amazon("bijoux"))],
    },
    {
        "slug": "guide-velo-electrique-choisir",
        "title": "Quel vélo électrique choisir ? | Prix Bas Malin",
        "h1": "Quel vélo électrique choisir ? Pliant, urbain ou VTT",
        "description": "Vélo électrique pliant, urbain ou VTT : autonomie réelle, batterie, moteur, poids, freins et règles en France. Le guide pour bien choisir son VAE.",
        "eyebrow": "Guide d'achat · Mobilité",
        "crumb": ("Idées cadeaux", "/idees-cadeaux/"),
        "lead": "Un vélo électrique peut remplacer la voiture ou les transports pour la plupart des trajets du quotidien. Mais entre un modèle pliant pour le train, un vélo urbain et un VTT électrique, les besoins n'ont rien à voir. Voici les critères qui comptent vraiment avant d'acheter.",
        "sections": [
            ("1. Quel type de vélo pour quel usage ?", """<ul class="checklist">
<li><strong>Pliant</strong> : idéal si vous prenez le train ou le métro, ou si vous rangez le vélo dans un petit appartement. Petites roues, moins confortable sur les longues distances.</li>
<li><strong>Urbain (VTC)</strong> : le plus polyvalent pour aller au travail, avec garde-boue, porte-bagages et éclairage.</li>
<li><strong>VTT électrique</strong> : pour les chemins et les fortes pentes, avec suspensions et pneus larges, mais plus lourd.</li>
<li><strong>Cargo</strong> : pour transporter des enfants ou des courses, encombrant mais très pratique.</li>
</ul>"""),
            ("2. Batterie et autonomie : lisez entre les lignes", """<p>L'autonomie annoncée est mesurée dans des conditions idéales. En réalité, elle baisse avec le froid, les côtes, le poids du cycliste et le niveau d'assistance utilisé. Comptez souvent 30 à 50 % de moins que le chiffre annoncé en usage hivernal ou vallonné.</p>
<p>Regardez la capacité de la batterie en <strong>Wh</strong> (wattheures) : c'est le vrai réservoir. Vérifiez aussi qu'elle est <strong>amovible</strong> pour la recharger chez vous, et que la marque vend des batteries de rechange.</p>"""),
            ("3. Moteur, freins et poids", """<p>Le <strong>moteur dans la roue arrière</strong> est simple et abordable, idéal en ville. Le <strong>moteur pédalier</strong> (au centre) donne une assistance plus naturelle et grimpe mieux les côtes, mais coûte plus cher. Préférez les <strong>freins à disque</strong>, plus efficaces sous la pluie, surtout hydrauliques. Enfin, vérifiez le <strong>poids</strong> si vous devez porter le vélo dans des escaliers : beaucoup de modèles dépassent 20 kg.</p>"""),
            ("4. Ce que dit la loi en France", """<p>Un vélo à assistance électrique (VAE) doit respecter trois règles : un moteur de <strong>250 W</strong> de puissance nominale maximum, une assistance qui <strong>se coupe à 25 km/h</strong>, et une assistance qui ne fonctionne <strong>que si l'on pédale</strong>. Au-delà, c'est un cyclomoteur, avec immatriculation, assurance et casque homologué obligatoires.</p>
<div class="tip"><strong>Bon à savoir :</strong> des aides à l'achat existent parfois au niveau de l'État, de la région ou de la commune. Renseignez-vous avant d'acheter, certaines doivent être demandées dans un délai précis après l'achat.</div>"""),
            ("5. Où acheter et comparer", f"""<p>Privilégiez une marque qui assure le <strong>service après-vente</strong> et vend des <strong>pièces détachées</strong> en France. Notre partenaire {out("Fiido", awin("85523"))} propose notamment des vélos électriques pliants et urbains. {out("Decathlon", decathlon("vélo électrique"))}, également partenaire, a un large rayon vélo. Vous pouvez aussi comparer les {out("vélos électriques pliants", amazon("vélo électrique pliant"))} et les {out("vélos électriques urbains", amazon("vélo électrique ville"))}.</p>"""),
            ("6. Les pièges à éviter", """<ol class="checklist">
<li><strong>Se fier à l'autonomie annoncée</strong> sans regarder les Wh de la batterie.</li>
<li><strong>Acheter un modèle non conforme</strong> (plus de 25 km/h ou accélérateur sans pédaler) : il n'est pas autorisé sur la voie publique comme un vélo.</li>
<li><strong>Oublier l'antivol</strong> : prévoyez un bon antivol en U ou une chaîne homologuée.</li>
<li><strong>Négliger le SAV</strong> : une batterie ou un moteur introuvable, et le vélo devient inutilisable.</li>
</ol>"""),
        ],
        "faq": [
            ("Quelle autonomie pour un vélo électrique ?", "Elle dépend de la batterie (en Wh), du terrain, de la météo et du niveau d'assistance. En pratique, prévoyez une marge de 30 à 50 % sous l'autonomie annoncée."),
            ("Faut-il une assurance pour un vélo électrique ?", "Pour un VAE conforme (250 W, 25 km/h, assistance au pédalage), l'assurance n'est pas obligatoire, mais une responsabilité civile et une assurance vol sont recommandées."),
            ("Vélo pliant ou vélo urbain ?", "Pliant si vous combinez avec le train ou le métro, ou si la place manque. Urbain pour les trajets plus longs et plus de confort."),
        ],
        "links": [("Guide cadeaux de Noël", "/guide-cadeaux-noel-2026.html"), ("Vélos électriques sur Amazon", amazon("vélo électrique")), ("Boutique Fiido", awin("85523")), ("Vélos électriques chez Decathlon", decathlon("vélo électrique"))],
    },
    {
        "slug": "guide-camera-surveillance-choisir",
        "title": "Quelle caméra de surveillance choisir ? | Prix Bas Malin",
        "h1": "Quelle caméra de surveillance Wi-Fi choisir pour la maison ?",
        "description": "Caméra intérieure ou extérieure, résolution, vision nocturne, détection, stockage local ou cloud, vie privée : le guide pour choisir sa caméra Wi-Fi.",
        "eyebrow": "Guide d'achat · Maison connectée",
        "crumb": ("Maison & déco", "/maison-deco.html"),
        "lead": "Une caméra Wi-Fi permet de surveiller son logement, un animal ou l'entrée depuis son téléphone. Mais entre la résolution, le stockage des vidéos et le respect de la vie privée, il y a quelques pièges à éviter. Voici l'essentiel pour bien choisir.",
        "sections": [
            ("1. Intérieur ou extérieur ?", """<p>Une caméra <strong>intérieure</strong> est souvent motorisée (elle pivote pour suivre un mouvement) et se branche sur une prise. Une caméra <strong>extérieure</strong> doit résister à la pluie et à la poussière : vérifiez l'indice <strong>IP65 ou plus</strong>. Pour l'extérieur sans prise à proximité, il existe des modèles sur batterie ou avec panneau solaire.</p>"""),
            ("2. Image : résolution et vision nocturne", """<p>La <strong>résolution 2K</strong> (ou plus) permet de mieux distinguer un visage ou un détail qu'une caméra Full HD. La <strong>vision nocturne</strong> infrarouge filme en noir et blanc dans le noir ; certains modèles proposent la vision nocturne en couleur grâce à un projecteur intégré. Un <strong>grand angle</strong> couvre plus de surface avec une seule caméra.</p>"""),
            ("3. Détection intelligente et alertes", """<p>Une simple détection de mouvement déclenche des alertes pour un rideau qui bouge ou un chat qui passe. La <strong>détection de personnes</strong> (voire de véhicules ou d'animaux) réduit fortement les fausses alertes. Vérifiez aussi la présence d'un <strong>micro et d'un haut-parleur</strong> pour parler à distance, et d'une <strong>sirène</strong> pour dissuader.</p>"""),
            ("4. Où sont stockées les vidéos ?", """<p>Deux possibilités : le <strong>stockage local</strong> sur carte microSD, sans abonnement, ou le <strong>cloud</strong>, pratique si la caméra est volée mais souvent payant chaque mois. Le meilleur choix : un modèle qui accepte une carte microSD, avec le cloud en option.</p>
<div class="tip"><strong>Le réflexe Prix Bas Malin :</strong> avant d'acheter, regardez le prix de l'abonnement cloud sur un an. Une caméra bon marché peut finir par coûter cher.</div>"""),
            ("5. Vie privée : les règles à connaître", """<p>Vous pouvez filmer l'intérieur de votre logement et votre propriété, mais <strong>pas la voie publique ni le terrain de vos voisins</strong>. Si une personne travaille chez vous (nounou, aide à domicile), elle doit en être informée. Protégez enfin l'accès à la caméra avec un <strong>mot de passe solide</strong> et la double authentification quand elle existe.</p>"""),
            ("6. Où acheter et comparer", f"""<p>Notre partenaire {out("Imou", awin("122426"))} propose des caméras intérieures et extérieures, avec stockage sur carte microSD possible sans abonnement. Vous pouvez aussi comparer les {out("caméras de surveillance intérieures", amazon("caméra surveillance intérieure wifi"))} et {out("extérieures", amazon("caméra surveillance extérieure wifi"))}.</p>"""),
        ],
        "faq": [
            ("Faut-il un abonnement pour une caméra de surveillance ?", "Pas forcément : de nombreuses caméras enregistrent sur une carte microSD sans abonnement. Le cloud payant est une option pour garder les vidéos en cas de vol de la caméra."),
            ("Ai-je le droit de filmer devant chez moi ?", "Vous pouvez filmer votre propriété, mais pas la voie publique ni le terrain des voisins. Orientez la caméra en conséquence."),
            ("Quelle résolution choisir ?", "La 2K offre un bon compromis entre netteté et espace de stockage. La Full HD suffit pour surveiller une pièce ou un animal."),
        ],
        "links": [("Guide cadeaux de Noël", "/guide-cadeaux-noel-2026.html"), ("Caméras sur Amazon", amazon("caméra surveillance wifi")), ("Boutique Imou", awin("122426"))],
    },
    {
        "slug": "guide-quelle-machine-a-cafe-choisir",
        "title": "Quelle machine à café choisir ? | Prix Bas Malin",
        "h1": "Quelle machine à café choisir ? Dosettes, capsules, broyeur ou expresso",
        "description": "Machine à dosettes, à capsules, à grain avec broyeur ou expresso manuelle : coût par tasse, entretien, goût. Le guide pour choisir la bonne machine à café.",
        "eyebrow": "Guide d'achat · Cuisine",
        "crumb": ("Maison & déco", "/maison-deco.html"),
        "lead": "Le prix d'une machine à café se joue surtout après l'achat : une machine bon marché peut coûter très cher en capsules, et une machine plus chère peut faire économiser chaque année. Voici comment choisir selon votre consommation, votre goût et le temps que vous voulez y passer.",
        "sections": [
            ("Les 4 grandes familles en un coup d'œil", """<div class="tablewrap"><table><thead><tr><th>Type</th><th>Pour qui ?</th><th>Coût par tasse</th></tr></thead><tbody>
<tr><td>Capsules</td><td>Une à deux tasses par jour, sans effort ni nettoyage.</td><td>Le plus élevé</td></tr>
<tr><td>Dosettes souples</td><td>Café long, budget serré à l'achat.</td><td>Moyen</td></tr>
<tr><td>Expresso broyeur (automatique)</td><td>Gros buveurs, amateurs de café en grain fraîchement moulu.</td><td>Le plus bas</td></tr>
<tr><td>Expresso manuelle (bras)</td><td>Passionnés qui aiment préparer et ajuster leur café.</td><td>Bas</td></tr>
</tbody></table></div>"""),
            ("1. Comptez le coût par tasse, pas seulement le prix de la machine", """<p>Le café en grain revient nettement moins cher à la tasse que les capsules. Pour quelqu'un qui boit trois ou quatre cafés par jour, l'écart sur une année peut dépasser le prix d'une machine à broyeur. À l'inverse, pour une tasse de temps en temps, une machine à capsules reste simple et raisonnable.</p>
<div class="tip"><strong>Le réflexe Prix Bas Malin :</strong> multipliez votre nombre de tasses par jour par 365, puis comparez le coût annuel des capsules et du café en grain avant de choisir la machine.</div>"""),
            ("2. Le goût : ce qui fait vraiment la différence", """<p>Un café moulu juste avant l'extraction garde beaucoup plus d'arômes. C'est le grand avantage des machines à broyeur intégré. Les capsules offrent un résultat régulier, mais le choix dépend de la marque compatible. Regardez aussi la <strong>pression</strong> (15 bars suffisent largement pour un expresso), la possibilité de régler la <strong>mouture</strong> et la <strong>température</strong>.</p>"""),
            ("3. Lait, cappuccino et latte", """<p>Si vous aimez les boissons lactées, deux options : une <strong>buse vapeur</strong>, qui demande un peu de pratique mais donne une mousse onctueuse, ou un <strong>système automatique</strong> (carafe ou tuyau) qui prépare cappuccino et latte en un bouton, mais qui doit être nettoyé après chaque utilisation.</p>"""),
            ("4. Entretien et place disponible", """<p>Toutes les machines doivent être <strong>détartrées</strong> régulièrement, surtout dans les régions où l'eau est calcaire. Les machines à broyeur demandent aussi de vider le bac à marc et de rincer le groupe café. Mesurez la place sous les meubles hauts : certaines machines automatiques sont hautes et profondes.</p>"""),
            ("5. Notre conseil selon votre profil", f"""<ul class="checklist">
<li><strong>Un café le matin, pas de temps à perdre</strong> : machine à capsules compacte.</li>
<li><strong>Plusieurs cafés par jour à la maison</strong> : expresso automatique avec broyeur, rentabilisé en quelques années.</li>
<li><strong>Amateur qui aime préparer son café</strong> : expresso manuelle avec un bon moulin.</li>
<li><strong>Café nomade (voiture, camping, bureau)</strong> : une machine à expresso portable fait l'affaire.</li>
</ul>
<p>Pour comparer : {out("machines à café à grain", amazon("machine à café grain broyeur"))} · {out("machines à capsules", amazon("machine à café capsules"))} · {out("machines expresso manuelles", amazon("machine expresso manuelle"))}.</p>"""),
            ("6. Les pièges à éviter", """<ol class="checklist">
<li><strong>Acheter la machine la moins chère sans regarder le prix des capsules</strong>.</li>
<li><strong>Oublier le détartrage</strong> : une machine entartrée fait un café tiède et s'use plus vite.</li>
<li><strong>Choisir une machine trop grande</strong> pour le plan de travail.</li>
<li><strong>Croire qu'une pression très élevée fait un meilleur café</strong> : au-delà de 15 bars, c'est surtout un argument marketing.</li>
</ol>"""),
        ],
        "faq": [
            ("Quelle machine à café est la plus économique à l'usage ?", "Les machines à grain (avec broyeur ou expresso manuelle avec moulin) ont le coût par tasse le plus bas. Les capsules sont les plus chères à l'usage."),
            ("Faut-il détartrer une machine à café ?", "Oui, régulièrement : en général toutes les quelques semaines à quelques mois selon la dureté de l'eau et l'usage. Suivez les indications du fabricant."),
            ("Une machine à grain fait-elle un meilleur café ?", "En général oui, car le café est moulu juste avant l'extraction et garde ses arômes. Le résultat dépend aussi du café choisi et des réglages."),
        ],
        "links": [("Guide air fryer", "/guide-air-fryer-pas-cher.html"), ("Guide cadeaux de Noël", "/guide-cadeaux-noel-2026.html"), ("Machines à café sur Amazon", amazon("machine à café"))],
    },
    {
        "slug": "guide-quelle-montre-offrir",
        "title": "Quelle montre offrir à Noël : bien choisir | Prix Bas Malin",
        "h1": "Quelle montre offrir à Noël ? Le guide pour bien choisir",
        "description": "Montre pour homme ou femme : taille du boîtier, quartz ou automatique, verre saphir, étanchéité, bracelet. Le guide pour offrir la bonne montre à Noël.",
        "eyebrow": "Guide cadeaux · Montres",
        "crumb": ("Idées cadeaux", "/idees-cadeaux/"),
        "lead": "Une montre se porte tous les jours pendant des années : c'est l'un des cadeaux les plus durables qui soient. Encore faut-il choisir la bonne taille, le bon mouvement et un bracelet adapté. Voici les critères simples pour ne pas se tromper, même sans connaître l'horlogerie.",
        "sections": [
            ("1. La taille du boîtier : le critère n°1", """<p>Une montre trop grande ou trop petite ne sera pas portée. Le diamètre du boîtier se mesure en millimètres :</p>
<ul class="checklist">
<li><strong>28 à 34 mm</strong> : petits poignets, style discret et élégant.</li>
<li><strong>35 à 39 mm</strong> : la taille polyvalente, qui convient à la plupart des poignets.</li>
<li><strong>40 à 44 mm</strong> : poignets larges, style sport ou plus affirmé.</li>
</ul>
<div class="tip"><strong>L'astuce :</strong> empruntez discrètement une montre que la personne porte déjà et regardez son diamètre (souvent gravé au dos ou indiqué sur le site de la marque). C'est le meilleur repère.</div>"""),
            ("2. Quartz, automatique ou connectée ?", f"""<p><strong>La montre à quartz</strong> fonctionne avec une pile : elle est très précise, ne demande presque aucun entretien et reste la plus abordable. C'est le choix idéal pour un premier beau cadeau.</p>
<p><strong>La montre automatique</strong> se remonte avec les mouvements du poignet. Elle plaît aux amateurs d'horlogerie pour son mécanisme, mais elle est moins précise et doit être révisée régulièrement.</p>
<p><strong>La montre connectée</strong> suit l'activité, les notifications et le sommeil, mais elle doit être rechargée souvent et se démode plus vite. Pour ce type de cadeau, voyez notre <a href="/high-tech.html">rubrique high-tech</a>.</p>"""),
            ("3. Le verre et l'étanchéité", """<p>Le <strong>verre saphir</strong> résiste beaucoup mieux aux rayures que le verre minéral : c'est un vrai plus pour une montre portée au quotidien. Côté <strong>étanchéité</strong>, retenez trois repères :</p>
<ul class="checklist">
<li><strong>3 ATM (30 m)</strong> : supporte les éclaboussures et la pluie, pas la douche.</li>
<li><strong>5 ATM (50 m)</strong> : supporte la douche et une baignade courte.</li>
<li><strong>10 ATM (100 m) et plus</strong> : pour nager régulièrement.</li>
</ul>"""),
            ("4. Le bracelet : confort et style", f"""<p>Le <strong>bracelet en métal</strong> est solide et élégant, mais il faut souvent le raccourcir chez un horloger. Le <strong>cuir</strong> est confortable et chic, mais craint l'eau. Le <strong>silicone</strong> ou le tissu conviennent au sport. Les montres à <strong>bracelets interchangeables</strong> permettent de changer de style en quelques secondes : un bon choix quand on hésite.</p>
<p>Notre partenaire {out("Jowissa", awin("59933"))}, horloger suisse, propose des montres à quartz pour femme et homme, dont des modèles à bracelets interchangeables.</p>"""),
            ("5. Où acheter et comment comparer", f"""<p>Achetez de préférence chez la marque ou un revendeur officiel : vous profitez de la <strong>garantie constructeur</strong> et d'un service après-vente. Sur les marketplaces, vérifiez toujours qui est le vendeur réel et méfiez-vous des réductions spectaculaires sur des marques de luxe.</p>
<p>Pour comparer : {out("montres homme sur Amazon", amazon("montre homme"))} · {out("montres femme sur Amazon", amazon("montre femme"))} · {out("la boutique Jowissa", awin("59933"))}.</p>"""),
            ("6. Les pièges à éviter", """<ol class="checklist">
<li><strong>Oublier la taille du poignet</strong> : demandez si le bracelet peut être raccourci ou échangé après les fêtes.</li>
<li><strong>Croire qu'automatique veut dire meilleur</strong> : pour un usage quotidien sans contrainte, le quartz est souvent plus pratique.</li>
<li><strong>Négliger l'écrin et le ticket cadeau</strong> : une présentation soignée et un échange possible font partie du cadeau.</li>
<li><strong>Les fausses promotions</strong> : comparez chez plusieurs vendeurs avant de craquer.</li>
</ol>"""),
        ],
        "faq": [
            ("Quelle taille de montre choisir pour une femme ?", "La plupart des montres femme mesurent entre 28 et 36 mm. Une taille autour de 32 à 34 mm convient à un poignet moyen ; au-delà de 36 mm, le style devient plus affirmé."),
            ("Une montre à quartz est-elle de moins bonne qualité qu'une automatique ?", "Non. Le quartz est même plus précis. L'automatique séduit par son mécanisme et son savoir-faire, mais demande plus d'entretien. Pour un cadeau porté tous les jours, le quartz est un excellent choix."),
            ("Peut-on se doucher avec une montre étanche 3 ATM ?", "Non. 3 ATM protège des éclaboussures et de la pluie. Pour la douche, choisissez au moins 5 ATM, et 10 ATM pour nager."),
        ],
        "links": [("Guide cadeaux de Noël", "/guide-cadeaux-noel-2026.html"), ("Toutes nos idées cadeaux", "/idees-cadeaux/"), ("Montres sur Amazon", amazon("montre"))],
    },
    {
        "slug": "guide-cadeaux-noel-2026",
        "title": "Idées cadeaux de Noël 2026 qui font plaisir | Prix Bas Malin",
        "h1": "Idées cadeaux de Noël 2026 : montres, cuisine, maison et mobilité",
        "description": "Montre suisse, robot de cuisine, déco, vélo électrique, caméra : des idées de cadeaux de Noël 2026 utiles, avec les critères pour bien choisir.",
        "eyebrow": "Guide cadeaux · Noël 2026",
        "crumb": ("Idées cadeaux", "/idees-cadeaux/"),
        "lead": "Un bon cadeau de Noël, c'est un objet qu'on utilise vraiment après les fêtes. Voici nos familles de cadeaux qui plaisent à coup sûr, avec pour chacune les critères qui évitent la déception et les boutiques partenaires où comparer.",
        "sections": [
            ("1. Une montre : le cadeau qui se garde des années", f"""<p>Une montre reste l'un des rares cadeaux qu'on porte tous les jours pendant des années. Pour bien choisir, regardez d'abord le <strong>diamètre du boîtier</strong> (autour de 36 mm pour un poignet fin, 40 mm et plus pour un poignet large), puis le <strong>verre</strong> : le verre saphir résiste bien mieux aux rayures que le verre minéral. Vérifiez enfin l'<strong>étanchéité</strong> : 3 ATM supporte les éclaboussures, 10 ATM permet de nager.</p>
<p>Les montres suisses à quartz offrent un excellent compromis : précises, sans entretien et faciles à offrir. Notre partenaire {out("Jowissa", awin("59933"))}, horloger suisse, propose des modèles femme et homme, dont des bracelets interchangeables pratiques pour varier les styles.</p>
<p>Tous nos conseils détaillés sont dans le guide <a href="/guide-quelle-montre-offrir.html">quelle montre offrir à Noël</a>. Vous hésitez avec un bijou ? Voyez notre guide <a href="/guide-quel-bijou-offrir.html">quel bijou offrir à Noël</a>.</p>
<div class="tip"><strong>Le réflexe Prix Bas Malin :</strong> notez la taille du poignet (ou empruntez discrètement une montre déjà portée) et vérifiez que le bracelet se raccourcit facilement, ou qu'un échange est possible après les fêtes.</div>"""),
            ("2. Cuisine : les appareils qu'on utilise vraiment", f"""<p>Les appareils de cuisine les plus appréciés sont ceux qui font gagner du temps au quotidien : <strong>air fryer</strong> (friteuse sans huile), <strong>multicuiseur</strong>, <strong>robot pâtissier</strong> ou <strong>machine à café</strong>. Avant d'acheter, mesurez la place disponible sur le plan de travail et vérifiez que les pièces passent au lave-vaisselle : un appareil difficile à nettoyer finit au placard.</p>
<p>Pour la machine à café, voyez notre <a href="/guide-quelle-machine-a-cafe-choisir.html">guide machine à café</a> ; pour l'air fryer, notre <a href="/guide-air-fryer-pas-cher.html">guide complet</a> détaille les bonnes capacités selon la taille du foyer. Vous pouvez aussi comparer les {out("air fryers", amazon("air fryer"))}, les {out("multicuiseurs", amazon("multicuiseur"))} et les {out("robots pâtissiers", amazon("robot pâtissier"))} sur Amazon.</p>"""),
            ("3. Maison et déco : faire plaisir sans se tromper", f"""<p>Linge de lit de qualité, plaid, bougies parfumées, petits meubles ou objets de décoration : ces cadeaux plaisent à presque tout le monde, à condition de rester sobre dans les couleurs. Préférez les matières naturelles (coton, lin, laine) et les tons neutres, faciles à intégrer dans n'importe quel intérieur.</p>
<p>Idées à comparer : {out("plaids", amazon("plaid"))}, {out("linge de lit", amazon("parure de lit coton"))}, {out("bougies parfumées", amazon("bougie parfumée"))}, {out("lampes d'ambiance", amazon("lampe d'ambiance"))}.</p>"""),
            ("4. Sécurité de la maison : la caméra connectée", f"""<p>Une caméra Wi-Fi permet de surveiller son logement, un animal ou l'entrée depuis son téléphone. Les critères qui comptent : la <strong>résolution</strong> (2K ou plus pour lire une plaque ou un visage), la <strong>vision nocturne</strong>, la <strong>détection de personnes</strong> (qui évite les alertes inutiles) et le <strong>stockage</strong> : carte microSD locale ou abonnement cloud. Pour l'extérieur, vérifiez l'indice d'étanchéité (IP65 ou plus).</p>
<p>Notre partenaire {out("Imou", awin("122426"))} propose des caméras intérieures et extérieures, avec stockage local possible sans abonnement. Tous les critères sont dans notre <a href="/guide-camera-surveillance-choisir.html">guide caméra de surveillance</a>.</p>"""),
            ("5. Mobilité : le vélo électrique, gros cadeau à plusieurs", f"""<p>Pour un cadeau commun, le vélo électrique change vraiment le quotidien. Regardez l'<strong>autonomie réelle</strong> (souvent inférieure à l'annonce en hiver ou en côte), le <strong>poids</strong> si le vélo doit monter des escaliers, le type de <strong>cadre</strong> (pliant pour le train ou l'appartement) et la disponibilité des <strong>pièces détachées</strong>. En France, un vélo à assistance électrique doit couper l'assistance à 25 km/h.</p>
<p>Notre partenaire {out("Fiido", awin("85523"))} propose notamment des modèles pliants et urbains, et {out("Decathlon", decathlon("vélo électrique"))} a aussi un rayon vélo électrique. Voir aussi notre <a href="/guide-velo-electrique-choisir.html">guide vélo électrique</a>.</p>"""),
            ("6. Quel cadeau pour qui ? Nos idées par profil", f"""<p><strong>Pour un ado</strong> : des <a href="/guide-ecouteurs-sans-fil-petit-prix.html">écouteurs sans fil</a>, une manette ou un jeu vidéo (vérifiez l'âge indiqué par le logo PEGI sur la boîte), une enceinte Bluetooth ou une carte cadeau de sa boutique préférée. À cet âge, mieux vaut un objet qu'il a demandé qu'une surprise risquée.</p>
<p><strong>Pour un couple ou des parents</strong> : un appareil qui simplifie le quotidien (<a href="/guide-air-fryer-pas-cher.html">air fryer</a>, <a href="/guide-quelle-machine-a-cafe-choisir.html">machine à café</a>, <a href="/guide-choisir-aspirateur-robot.html">aspirateur robot</a>) ou un beau linge de maison. Un cadeau commun pour le foyer évite les doublons.</p>
<p><strong>Pour des grands-parents</strong> : des objets simples à utiliser et chaleureux : plaid, cadre photo numérique, bijou ou montre avec un grand cadran lisible. Évitez les appareils qui demandent une application compliquée à installer.</p>
<p><strong>Pour un petit budget ou un collègue</strong> : bougie parfumée, accessoire de cuisine, jeu de société ou gourmandise de qualité. Un petit cadeau bien choisi et joliment emballé fait souvent plus plaisir qu'un gadget plus cher.</p>
<div class="tip"><strong>Le réflexe Prix Bas Malin :</strong> fixez un budget par personne avant de commencer vos achats, puis comparez au moins deux marchands pour chaque cadeau. C'est souvent là que se font les vraies économies de Noël.</div>"""),
            ("7. Les pièges à éviter à Noël", """<ol class="checklist">
<li><strong>Commander trop tard</strong> : vérifiez la date de livraison garantie avant le 24 décembre (et voyez nos <a href="/guide-cadeaux-derniere-minute.html">idées de dernière minute</a>).</li>
<li><strong>Oublier le ticket cadeau</strong> : beaucoup de boutiques prolongent le délai de retour pour les achats de fin d'année, mais pas toutes.</li>
<li><strong>Se fier à une fausse promotion</strong> : comparez avec <a href="/prix/">les boutiques</a> et chez plusieurs marchands.</li>
<li><strong>Négliger les frais de port</strong> : sur un petit cadeau, ils peuvent changer le meilleur choix.</li>
</ol>"""),
        ],
        "faq": [
            ("Quel cadeau de Noël offrir à quelqu'un qui a déjà tout ?", "Un objet de qualité qui remplace un objet du quotidien (montre, linge de lit, appareil de cuisine plus pratique) ou une expérience. Mieux vaut un seul bel objet utile que plusieurs gadgets."),
            ("Jusqu'à quand commander pour être livré avant Noël ?", "Cela dépend de chaque boutique : la plupart annoncent une date limite de commande pour une livraison avant le 24 décembre. Vérifiez-la sur la fiche produit avant de valider."),
            ("Peut-on retourner un cadeau de Noël ?", "Pour un achat en ligne auprès d'un professionnel, vous disposez en principe de 14 jours de rétractation après réception. Beaucoup de boutiques allongent ce délai pour les achats de fin d'année : vérifiez leurs conditions."),
        ],
        "links": [("Toutes nos idées cadeaux", "/idees-cadeaux/"), ("Guide air fryer", "/guide-air-fryer-pas-cher.html"), ("Idées cadeaux sur Amazon", amazon("idée cadeau noël"))],
    },
    {
        "slug": "guide-quelle-ps5-choisir",
        "title": "Quelle PS5 choisir : Slim, Digital ou Pro | Prix Bas Malin",
        "h1": "Quelle PS5 choisir en 2026 : Slim, Digital ou Pro ?",
        "description": "PS5 Slim avec lecteur, PS5 Digital ou PS5 Pro : lecteur de disque, puissance, téléviseur, stockage et accessoires pour choisir la bonne console.",
        "eyebrow": "Guide d'achat · Consoles",
        "crumb": ("High-Tech", "/high-tech.html"),
        "lead": "Trois PS5 sont vendues aujourd'hui : la PS5 Slim avec lecteur, la PS5 Slim Digital et la PS5 Pro. Elles lancent toutes les mêmes jeux, GTA 6 compris. Ce qui change, c'est le lecteur de disque, la puissance et le prix. Voici comment choisir selon votre façon de jouer et votre téléviseur.",
        "sections": [
            ("Les trois PS5 en un coup d'œil", """<div class="tablewrap"><table><thead><tr><th>Modèle</th><th>Lecteur de disque</th><th>Pour qui ?</th></tr></thead><tbody>
<tr><td><a href="/prix/ps5-slim.html">PS5 Slim (standard)</a></td><td>Oui, intégré</td><td>Ceux qui achètent, revendent ou prêtent des jeux en boîte.</td></tr>
<tr><td><a href="/prix/ps5-slim-digital.html">PS5 Slim Digital</a></td><td>Non (lecteur détachable vendu à part)</td><td>Ceux qui achètent tous leurs jeux sur le PlayStation Store ou jouent surtout avec un abonnement.</td></tr>
<tr><td><a href="/prix/ps5-pro.html">PS5 Pro</a></td><td>Non (même lecteur détachable)</td><td>Joueurs exigeants avec un téléviseur 4K récent, qui veulent l'image la plus fine et la plus fluide.</td></tr>
</tbody></table></div>"""),
            ("1. Avec ou sans lecteur de disque ?", """<p>C'est la première question, et elle pèse plus sur votre budget que le prix de la console. Un jeu en boîte se revend, se prête et se trouve souvent moins cher d'occasion ou en promotion quelques mois après sa sortie. Un jeu dématérialisé ne se revend pas : vous dépendez des promotions du PlayStation Store.</p>
<p>Si vous hésitez, la PS5 Slim standard est le choix le plus sûr. Choisir la Digital pour économiser à l'achat, puis acheter le lecteur détachable plus tard, revient généralement plus cher que de prendre directement le modèle avec lecteur.</p>
<div class="tip"><strong>Le réflexe Prix Bas Malin :</strong> comptez le coût total sur deux ou trois ans (console + jeux), pas seulement le prix de la console. Pour quelqu'un qui achète cinq ou six jeux par an, la possibilité de revendre ses disques change vraiment la note.</div>"""),
            ("2. PS5 Slim ou PS5 Pro : la puissance, ça sert à quoi ?", """<p>La PS5 Pro dispose d'un processeur graphique plus puissant, d'un ray tracing amélioré et d'une technique d'agrandissement d'image par IA (PSSR). Concrètement, dans les jeux optimisés « PS5 Pro Enhanced », vous obtenez une image plus nette en conservant une meilleure fluidité, là où la PS5 Slim impose souvent de choisir entre mode qualité et mode performance.</p>
<p>Ce gain ne se voit vraiment que sur un <strong>téléviseur 4K</strong>, idéalement compatible <strong>120 Hz</strong> (HDMI 2.1). Sur un téléviseur Full HD ou un petit écran, la différence est faible, et l'écart de prix sera mieux investi dans des jeux, une deuxième manette ou du stockage.</p>"""),
            ("3. Le stockage : vérifiez avant d'acheter", """<p>Les jeux récents dépassent souvent 100 Go. La PS5 Slim offre 1 To et la PS5 Pro 2 To, mais une partie est occupée par le système. Toutes les PS5 acceptent un SSD M.2 NVMe compatible en interne : c'est l'extension la plus utile si vous gardez plusieurs gros jeux installés. Un disque dur USB suffit pour archiver vos jeux PS5 et lancer vos jeux PS4.</p>"""),
            ("4. Les accessoires qui comptent vraiment", """<ul class="checklist">
<li><strong>Une deuxième <a href="/prix/dualsense.html">manette DualSense</a></strong> si vous jouez à deux sur le même canapé.</li>
<li><strong>La <a href="/prix/dualsense-edge.html">DualSense Edge</a></strong> seulement pour les joueurs compétitifs : boutons arrière et réglages fins, mais une autonomie plus courte.</li>
<li><strong>Le <a href="/prix/playstation-vr2.html">PlayStation VR2</a></strong> fonctionne sur toutes les PS5 ; c'est un achat à part entière, pas un indispensable.</li>
<li><strong>Le <a href="/prix/playstation-portal.html">PlayStation Portal</a></strong> permet de jouer à distance à sa PS5 sur un écran portable, à condition d'avoir une bonne connexion Wi-Fi à la maison.</li>
</ul>"""),
            ("5. Notre conseil selon votre profil", """<ul class="checklist">
<li><strong>Première console, budget serré, jeux en famille</strong> : PS5 Slim standard.</li>
<li><strong>Tout en dématérialisé, abonnement PlayStation Plus</strong> : PS5 Slim Digital.</li>
<li><strong>Téléviseur 4K 120 Hz, gros joueur qui attend <a href="/prix/gta-6-ps5.html">GTA 6</a> et les grosses sorties</strong> : PS5 Pro, en prévoyant le lecteur si vous voulez des disques.</li>
</ul>"""),
            ("6. Acheter une PS5 d'occasion ou reconditionnée ?", """<p>Une PS5 d'occasion ou reconditionnée peut faire économiser, à condition de vérifier quelques points : la <strong>garantie</strong> (au moins 12 mois chez un reconditionneur professionnel), la présence de la <strong>manette d'origine</strong> et des câbles, l'<strong>édition exacte</strong> (avec ou sans lecteur) et l'état du ventilateur, qui ne doit pas être bruyant au démarrage.</p>
<p>Entre particuliers, demandez à voir la console allumée, vérifiez qu'elle a bien été <strong>dissociée du compte PlayStation</strong> de l'ancien propriétaire et méfiez-vous des prix très en dessous du marché. Comparez toujours avec le prix du neuf : si l'écart est faible, le neuf avec sa garantie complète reste le meilleur choix.</p>"""),
            ("7. Offrir une PS5 à un enfant : le contrôle parental", """<p>Toutes les PS5 intègrent un <strong>contrôle parental</strong> gratuit, réglable depuis la console ou depuis l'application PlayStation sur votre téléphone. Vous pouvez limiter les jeux selon leur classification <strong>PEGI</strong>, fixer un temps de jeu quotidien, bloquer les achats sur le PlayStation Store et restreindre les échanges avec des inconnus en ligne.</p>
<p>Pensez à créer un <strong>compte enfant</strong> rattaché à votre compte avant de lui donner la console : les réglages s'appliquent dès la première partie. Vérifiez aussi la classification des jeux offerts : les jeux classés PEGI 18, comme ceux de la série GTA, sont réservés aux adultes.</p>"""),
            ("8. Les pièges à éviter", """<ol class="checklist">
<li><strong>Confondre les éditions</strong> : vérifiez la mention « Digital » ou « Pro » et la présence du lecteur dans le titre de l'annonce.</li>
<li><strong>Les packs qui gonflent le prix</strong> : un pack avec un jeu déjà possédé ou un accessoire inutile n'est pas une bonne affaire.</li>
<li><strong>Les vendeurs tiers des marketplaces</strong> : regardez qui vend et qui expédie, la garantie et les frais de port.</li>
<li><strong>Les « promotions » non vérifiables</strong> : comparez avec <a href="/prix/ps5-slim.html">les boutiques qui vendent la PS5</a> avant de craquer.</li>
</ol>"""),
        ],
        "faq": [
            ("La PS5 Digital peut-elle lire des disques ?", "Pas telle quelle. Sony vend un lecteur de disque détachable compatible avec la PS5 Slim Digital et la PS5 Pro ; une fois installé, la console lit les jeux sur disque."),
            ("GTA 6 fonctionne-t-il sur toutes les PS5 ?", "Oui, GTA 6 est un jeu PS5 : il tourne sur la PS5 Slim, la PS5 Digital et la PS5 Pro. La Pro peut offrir une image plus fine ou plus fluide selon les réglages proposés par le jeu."),
            ("La PS5 Pro vaut-elle le coup sans téléviseur 4K ?", "Rarement. Ses gains se voient surtout sur un téléviseur 4K, idéalement compatible 120 Hz. Sur un écran Full HD, une PS5 Slim offre l'essentiel pour bien moins cher."),
            ("Peut-on ajouter du stockage à une PS5 ?", "Oui. Toutes les PS5 acceptent un SSD M.2 NVMe compatible dans un emplacement interne, et un disque USB pour stocker et lancer les jeux PS4 ou archiver les jeux PS5."),
        ],
        "links": [("Où acheter la PS5 Slim", "/prix/ps5-slim.html"), ("Où acheter la PS5 Pro", "/prix/ps5-pro.html"), ("Voir les PS5 sur Amazon", amazon("console ps5"))],
    },
    {
        "slug": "guide-air-fryer-pas-cher",
        "title": "Meilleur air fryer pas cher : bien choisir | Prix Bas Malin",
        "h1": "Meilleur air fryer pas cher : comment bien le choisir ?",
        "description": "Capacité, puissance, panier ou double tiroir, revêtement, nettoyage : les critères pour choisir un air fryer pas cher sans regretter son achat.",
        "eyebrow": "Guide d'achat · Maison & cuisine",
        "crumb": ("Maison & Déco", "/maison-deco.html"),
        "lead": "La friteuse sans huile (ou air fryer) est devenue l'appareil de cuisine le plus offert. Mais entre un modèle d'entrée de gamme et un appareil à double tiroir, les écarts de capacité, de confort et de durée de vie sont réels. Voici comment choisir sans payer pour des fonctions inutiles.",
        "sections": [
            ("Comment fonctionne un air fryer ?", """<p>Un air fryer est un petit four à convection très puissant : une résistance chauffe l'air, et un ventilateur le fait circuler à grande vitesse autour des aliments. Résultat : une surface dorée et croustillante avec peu ou pas de matière grasse. Comme la cavité est petite, il chauffe vite et se contente souvent de cuissons plus courtes qu'un grand four, ce qui en fait un appareil pratique au quotidien.</p>
<p>Il ne remplace pas tout : les grosses pièces, les gratins familiaux ou plusieurs plaques de biscuits restent plus simples au four. Pensez-le comme un complément, idéal pour les frites, les légumes rôtis, les nuggets, le poisson pané ou le réchauffage.</p>"""),
            ("1. La capacité : le critère numéro un", """<p>La capacité s'exprime en litres et conditionne le nombre de portions. Un panier trop petit oblige à cuire en plusieurs fois, ce qui annule le gain de temps. Repères courants :</p>
<div class="tablewrap"><table><thead><tr><th>Foyer</th><th>Capacité conseillée</th><th>Format</th></tr></thead><tbody>
<tr><td>1 à 2 personnes</td><td>2 à 4 litres</td><td>Panier unique compact</td></tr>
<tr><td>3 à 4 personnes</td><td>4,5 à 6 litres</td><td>Grand panier</td></tr>
<tr><td>Famille de 5 et plus</td><td>7 litres et plus</td><td>Double tiroir ou modèle « four »</td></tr>
</tbody></table></div>
<p>Attention : la capacité annoncée correspond au volume du panier, pas à la quantité de frites cuites de façon homogène. Pour un résultat croustillant, il faut laisser l'air circuler et ne pas remplir le panier à ras bord.</p>"""),
            ("2. Panier unique, double tiroir ou modèle four ?", """<h3>Le panier unique</h3><p>C'est le format le moins cher et le plus simple. Il suffit largement pour une ou deux personnes ou pour un accompagnement.</p>
<h3>Le double tiroir</h3><p>Deux zones indépendantes permettent de cuire deux aliments à des températures différentes et de les faire finir en même temps (par exemple du poulet d'un côté, des légumes de l'autre). Très pratique pour les familles, mais plus encombrant et plus cher.</p>
<h3>Le modèle « four » avec porte</h3><p>Il ressemble à un mini-four avec des grilles et parfois une broche. Polyvalent, mais plus long à nettoyer et souvent moins croustillant qu'un panier.</p>"""),
            ("3. Puissance, réglages et programmes", """<p>La puissance des modèles courants se situe généralement entre 1 400 et 2 400 watts : plus le panier est grand, plus il faut de puissance pour chauffer vite. Un modèle peu puissant avec un gros panier risque de cuire de façon inégale.</p>
<p>Vérifiez la plage de température (souvent jusqu'à 200 °C environ) et la minuterie. Les programmes préréglés sont pratiques mais pas indispensables : la température et le temps suffisent dans la plupart des recettes. Une fenêtre de contrôle ou une lumière intérieure évite d'ouvrir le tiroir pendant la cuisson.</p>"""),
            ("4. Nettoyage et revêtement", """<p>Un air fryer s'utilise souvent : un panier difficile à laver finit au placard. Privilégiez un panier et une grille compatibles lave-vaisselle, avec un revêtement antiadhésif de bonne qualité. Les revêtements céramiques sont une alternative aux revêtements classiques. Dans tous les cas, évitez les ustensiles métalliques qui rayent la surface et ne faites pas chauffer l'appareil à vide plus que nécessaire.</p>
<div class="tip"><strong>Le réflexe Prix Bas Malin :</strong> regardez si le panier et la grille sont vendus en pièces détachées. Un appareil réparable dure plus longtemps et revient moins cher sur la durée.</div>"""),
            ("5. Les pièges à éviter", """<ol class="checklist">
<li><strong>Acheter trop petit</strong> pour gagner quelques euros, puis cuire en plusieurs fournées.</li>
<li><strong>Ignorer l'encombrement</strong> : mesurez votre plan de travail et la place sous les placards, l'air chaud sort par l'arrière.</li>
<li><strong>Se fier à une « remise » non vérifiable</strong> : comparez le prix chez plusieurs marchands et la livraison.</li>
<li><strong>Oublier le bruit</strong> : le ventilateur est audible ; les avis d'utilisateurs renseignent sur ce point.</li>
<li><strong>Négliger la garantie</strong> : la garantie légale de conformité de 2 ans s'applique aux produits neufs achetés auprès d'un professionnel.</li>
</ol>"""),
        ],
        "faq": [
            ("Quelle taille d'air fryer pour 4 personnes ?", "Comptez environ 4,5 à 6 litres pour 3 à 4 personnes, ou un modèle à double tiroir si vous cuisinez souvent un plat et un accompagnement en même temps."),
            ("Un air fryer consomme-t-il beaucoup d'électricité ?", "Sa puissance est élevée, mais il chauffe une petite cavité et les cuissons sont souvent courtes. Pour de petites quantités, il est généralement plus économe qu'un grand four ; pour un plat familial, le four reste adapté."),
            ("Faut-il ajouter de l'huile ?", "Ce n'est pas obligatoire. Une cuillère d'huile ou un spray léger améliore toutefois le doré des légumes et des frites maison."),
        ],
        "links": [("Voir les air fryers sur Amazon", amazon("air fryer friteuse sans huile")), ("Chercher dans le catalogue", "/catalogue.html?q=air%20fryer"), ("Idées cadeaux maison", "/idees-cadeaux/")],
    },
    {
        "slug": "guide-ecouteurs-sans-fil-petit-prix",
        "title": "Écouteurs sans fil à petit prix : le guide | Prix Bas Malin",
        "h1": "Les meilleurs écouteurs sans fil à petit prix : comment choisir ?",
        "description": "Autonomie, réduction de bruit, compatibilité iPhone ou Android, étanchéité, micro : les critères pour choisir des écouteurs sans fil sans trop dépenser.",
        "eyebrow": "Guide d'achat · Audio",
        "crumb": ("High-tech", "/high-tech.html"),
        "lead": "On trouve aujourd'hui des écouteurs sans fil corrects à petit prix, mais les écarts de confort, d'autonomie et de qualité d'appel sont importants. Le bon choix dépend surtout de votre téléphone et de vos usages : transports, sport, télétravail ou simple musique à la maison.",
        "sections": [
            ("1. Commencez par votre téléphone", """<p>Les écouteurs Bluetooth fonctionnent avec tous les smartphones, mais certaines fonctions sont réservées à un écosystème. Les AirPods s'appairent instantanément à un iPhone et profitent du codec AAC ; sur Android, de nombreux modèles proposent des codecs comme aptX ou LDAC, utiles si vous écoutez de la musique en haute qualité. Si vous avez un iPhone, un modèle compatible AAC suffit ; sur Android, vérifiez les codecs pris en charge par votre téléphone.</p>
<p>Le <strong>multipoint</strong> (connexion simultanée à deux appareils, par exemple téléphone et ordinateur) est très pratique en télétravail : vérifiez qu'il figure bien dans la fiche technique.</p>"""),
            ("2. Réduction de bruit : utile ou gadget ?", """<p>La réduction de bruit active (ANC) atténue les bruits graves et continus : moteur, métro, avion, ventilation. Dans les transports, elle permet d'écouter moins fort, ce qui protège l'audition. À petit prix, son efficacité varie beaucoup d'un modèle à l'autre : fiez-vous à des tests indépendants plutôt qu'à la mention « ANC » sur la boîte.</p>
<p>Le <strong>mode transparence</strong> fait l'inverse : il laisse entrer les sons extérieurs pour rester attentif dans la rue. C'est un vrai plus pour la sécurité.</p>"""),
            ("3. Autonomie : lisez bien les chiffres", """<p>Les fabricants annoncent souvent deux valeurs : l'autonomie des écouteurs seuls (une écoute continue) et l'autonomie totale avec les recharges du boîtier. Pour un usage quotidien, plusieurs heures d'écoute continue suffisent si le boîtier recharge rapidement. L'autonomie baisse avec la réduction de bruit activée et un volume élevé.</p>
<p>La recharge sans fil du boîtier est un confort, pas une nécessité. Un connecteur USB-C est en revanche devenu la norme.</p>"""),
            ("4. Confort, maintien et étanchéité", """<p>Des écouteurs mal ajustés sonnent moins bien et tombent. Les modèles intra-auriculaires avec embouts de plusieurs tailles isolent mieux ; les modèles ouverts sont plus légers mais laissent passer le bruit. Pour le sport, cherchez un indice d'étanchéité (IPX4 au minimum contre la sueur et la pluie légère) et éventuellement des ailettes de maintien.</p>"""),
            ("5. Le micro et les appels", """<p>Si vous téléphonez souvent, la qualité des micros compte autant que le son. Les modèles d'entrée de gamme captent parfois beaucoup de vent et de bruit ambiant. Cherchez la mention de plusieurs micros et d'une réduction du bruit en appel, puis vérifiez les avis sur ce point précis.</p>"""),
            ("6. Comment payer moins cher", """<ol class="checklist">
<li><strong>Visez la génération précédente</strong> : à la sortie d'un nouveau modèle, l'ancien baisse souvent sans être dépassé pour un usage courant.</li>
<li><strong>Comparez le même modèle chez plusieurs marchands</strong> : l'écart peut être important pour un produit identique.</li>
<li><strong>Regardez l'évolution du prix</strong> avant d'acheter, surtout à l'approche des grandes promotions.</li>
<li><strong>Méfiez-vous des copies</strong> vendues par des vendeurs inconnus : achetez auprès d'un marchand identifiable.</li>
</ol>
<div class="tip"><strong>Le réflexe Prix Bas Malin :</strong> sur nos fiches AirPods, JBL ou Bose, vous voyez le prix relevé chez chaque marchand et son évolution, pour acheter au bon moment.</div>"""),
        ],
        "faq": [
            ("Les AirPods fonctionnent-ils avec Android ?", "Oui, en Bluetooth classique, mais certaines fonctions (appairage automatique, réglages avancés) sont réservées aux appareils Apple."),
            ("La réduction de bruit est-elle indispensable ?", "Non. Elle est très utile dans les transports et les open spaces ; pour écouter à la maison ou faire du sport, un bon maintien et une bonne autonomie comptent davantage."),
            ("Quelle autonomie viser ?", "Plusieurs heures d'écoute continue et un boîtier capable de recharger les écouteurs plusieurs fois couvrent la plupart des usages quotidiens."),
        ],
        "links": [("Comparer les écouteurs et casques", "/prix/ecouteurs-casques.html"), ("Prix des AirPods 4", "/prix/airpods-4.html"), ("Voir les écouteurs sur Amazon", amazon("écouteurs sans fil bluetooth"))],
    },
    {
        "slug": "guide-choisir-aspirateur-robot",
        "title": "Comment choisir un aspirateur robot ? | Prix Bas Malin",
        "h1": "Comment choisir un aspirateur robot sans se tromper ?",
        "description": "Navigation laser, station, serpillière, poils d'animaux, entretien : les critères pour choisir un aspirateur robot adapté à votre logement.",
        "eyebrow": "Guide d'achat · Maison",
        "crumb": ("Maison & Déco", "/maison-deco.html"),
        "lead": "Un aspirateur robot fait gagner du temps chaque semaine, à condition de choisir un modèle adapté à votre logement. Surface, type de sol, animaux, meubles bas : ce sont ces critères, plus que la fiche technique la plus impressionnante, qui font la différence.",
        "sections": [
            ("1. La navigation : le critère qui change tout", """<p>Un robot qui se repère mal oublie des zones, se bloque et vide sa batterie inutilement. Trois grandes familles existent :</p>
<div class="tablewrap"><table><thead><tr><th>Navigation</th><th>Points forts</th><th>Limites</th></tr></thead><tbody>
<tr><td>Laser (LiDAR)</td><td>Cartographie précise, fonctionne dans le noir, nettoyage méthodique</td><td>Tourelle qui augmente la hauteur du robot</td></tr>
<tr><td>Caméra</td><td>Reconnaissance des obstacles, robot souvent plus bas</td><td>Dépend de la lumière ; vérifiez les réglages de confidentialité</td></tr>
<tr><td>Gyroscope / aléatoire</td><td>Modèles les moins chers</td><td>Pas de vraie carte, nettoyage moins régulier</td></tr>
</tbody></table></div>
<p>Pour un logement de plusieurs pièces, une navigation avec cartographie permet de définir des zones interdites et de nettoyer pièce par pièce depuis l'application.</p>"""),
            ("2. Aspiration, brosses et poils d'animaux", """<p>La puissance d'aspiration est souvent exprimée en pascals (Pa). C'est un indicateur, mais la conception de la brosse et de la bouche d'aspiration compte autant. Avec des animaux ou des cheveux longs, privilégiez une brosse principale en caoutchouc ou anti-enchevêtrement, beaucoup plus facile à entretenir. Sur les tapis, une fonction d'augmentation automatique de puissance est utile.</p>"""),
            ("3. Serpillière : simple lingette ou vrai lavage ?", """<p>Beaucoup de robots combinent aspiration et lavage. Les systèmes basiques traînent une lingette humide ; les plus avancés utilisent des mops rotatifs avec pression. Si vous avez des tapis, choisissez un modèle capable de <strong>relever la serpillière</strong> ou de détecter les tapis pour ne pas les mouiller.</p>"""),
            ("4. La station : confort ou dépense inutile ?", """<p>La station d'auto-vidage aspire le contenu du bac du robot dans un sac, pour plusieurs semaines sans intervention. Les stations « tout-en-un » lavent et sèchent aussi les serpillières et remplissent le réservoir d'eau. C'est un vrai confort, mais aussi un encombrement important et des consommables supplémentaires (sacs, filtres). Mesurez la place disponible avant d'acheter.</p>"""),
            ("5. Les détails qui comptent au quotidien", """<ol class="checklist">
<li><strong>La hauteur</strong> : mesurez l'espace sous le canapé et les lits.</li>
<li><strong>Le franchissement</strong> : seuils de porte et bords de tapis peuvent bloquer certains robots.</li>
<li><strong>Le bruit</strong> : programmez le nettoyage quand vous êtes absent.</li>
<li><strong>Les consommables</strong> : brosses, filtres, sacs et serpillières se remplacent ; vérifiez qu'ils sont faciles à trouver.</li>
<li><strong>L'application</strong> : zones interdites, nettoyage par pièce et programmation sont plus utiles que la commande vocale.</li>
</ol>
<div class="tip"><strong>Le réflexe Prix Bas Malin :</strong> les robots haut de gamme changent souvent de prix. Sur nos fiches Roborock, Dreame, Ecovacs ou iRobot, comparez les marchands et l'évolution du prix avant de vous décider.</div>"""),
            ("6. Quel robot pour quel logement ?", """<p><strong>Studio ou petit appartement :</strong> un modèle simple avec cartographie suffit souvent ; la station est un luxe.</p>
<p><strong>Appartement familial ou maison :</strong> navigation laser, carte multi-niveaux si vous avez un étage, et station d'auto-vidage pour limiter l'entretien.</p>
<p><strong>Avec animaux :</strong> brosse anti-enchevêtrement, bon filtre et bac ou station de grande capacité.</p>
<p><strong>Beaucoup de carrelage :</strong> un modèle avec serpillière rotative et station de lavage prend tout son sens.</p>"""),
        ],
        "faq": [
            ("Un aspirateur robot remplace-t-il un aspirateur classique ?", "Pour l'entretien régulier, souvent oui. Les escaliers, les recoins et le nettoyage en profondeur demandent encore un aspirateur balai ou traîneau de temps en temps."),
            ("Faut-il une station d'auto-vidage ?", "Elle n'est pas indispensable mais réduit fortement l'entretien, surtout avec des animaux. Elle prend de la place et utilise des sacs à racheter."),
            ("Un robot avec caméra pose-t-il un problème de vie privée ?", "Vérifiez dans l'application les réglages de confidentialité, la possibilité de désactiver l'envoi d'images et la politique du fabricant."),
        ],
        "links": [("Comparer les aspirateurs", "/prix/aspirateurs.html"), ("Prix du Roborock Qrevo Curv", "/prix/roborock-qrevo-curv.html"), ("Voir les robots sur Amazon", amazon("aspirateur robot laveur"))],
    },
    {
        "slug": "guide-black-friday-2026",
        "og_image": "/assets/og-black-friday.jpg",
        "title": "Black Friday 2026 : vrais bons plans | Prix Bas Malin",
        "h1": "Black Friday 2026 : comment repérer les vraies bonnes affaires ?",
        "description": "Dates du Black Friday 2026, prix de référence, droit de rétractation : la méthode pour éviter les fausses promotions.",
        "eyebrow": "Guide pratique · Bons plans",
        "crumb": ("Offres du moment", "/offres.html"),
        "lead": "Le Black Friday 2026 tombe le vendredi 27 novembre, suivi du Cyber Monday le lundi 30 novembre. Beaucoup d'enseignes lancent leurs offres dès le début du mois. Entre vraies baisses et remises gonflées, voici une méthode simple pour acheter au bon prix.",
        "sections": [
            ("1. Préparez votre liste avant les promotions", """<p>Les meilleures affaires profitent à ceux qui savent déjà ce qu'ils veulent. Notez les produits dont vous avez réellement besoin, la référence exacte (capacité, couleur, version) et un prix maximal. Sans liste, on achète surtout ce qui est mis en avant.</p>
<p>C'est aussi le bon moment pour préparer les cadeaux de Noël : les offres de fin novembre peuvent couvrir une bonne partie de la liste.</p>"""),
            ("2. Vérifiez le prix de référence", """<p>En France, depuis 2022, une annonce de réduction doit se calculer à partir du <strong>prix le plus bas pratiqué par le vendeur au cours des 30 jours précédents</strong> (article L112-1-1 du Code de la consommation). Cette règle limite les hausses de prix juste avant une promotion, mais elle ne garantit pas que l'offre soit la moins chère du marché : un autre marchand peut vendre moins cher sans afficher de « remise ».</p>
<div class="tip"><strong>Le réflexe Prix Bas Malin :</strong> consultez l'évolution du prix sur nos fiches produits. Si le prix « remisé » est proche du prix habituel, ce n'est pas une affaire exceptionnelle.</div>"""),
            ("3. Préparez votre liste dès maintenant", """<p>Plus vous connaissez le prix habituel d'un produit, plus il est facile de repérer une vraie baisse. Comparez les boutiques pour chaque produit de votre liste avant d'acheter.</p>
<p>Les produits high-tech très demandés (consoles, écouteurs, smartphones, aspirateurs robots) sont souvent ceux dont le prix varie le plus d'un marchand à l'autre.</p>"""),
            ("4. Comparez le coût total, pas seulement l'étiquette", """<ol class="checklist">
<li><strong>Les frais de livraison</strong>, parfois plus élevés en période de forte demande.</li>
<li><strong>Le vendeur réel</strong> : sur une place de marché, le produit peut être vendu par un tiers avec d'autres conditions.</li>
<li><strong>La garantie</strong> : la garantie légale de conformité de 2 ans s'applique aux produits neufs ; les extensions payantes sont rarement indispensables.</li>
<li><strong>Le paiement en plusieurs fois</strong>, qui peut entraîner des frais.</li>
<li><strong>Les accessoires</strong> indispensables non inclus (chargeur, câble, sacs pour une station…).</li>
</ol>"""),
            ("5. Achetez sereinement en ligne", """<p>Pour un achat à distance auprès d'un professionnel, vous disposez en principe d'un <strong>droit de rétractation de 14 jours</strong> après la réception, avec quelques exceptions. Vérifiez qui paie les frais de retour. Méfiez-vous des sites inconnus aux prix très inférieurs au marché, des paiements par virement à l'étranger et des offres reçues par SMS ou message privé.</p>"""),
            ("6. Nos raccourcis pour le Black Friday", """<p>Notre <a href="/black-friday.html">sélection Black Friday par budget</a> réunit les produits les plus recherchés avec leur plus bas prix relevé. Pour gagner du temps : le comparateur Prix Bas Malin classe les offres du moins cher au plus cher pour des dizaines de produits high-tech, et nos pages d'idées cadeaux sont organisées par budget. Les offres du jour Amazon regroupent aussi des promotions limitées dans le temps.</p>"""),
        ],
        "faq": [
            ("Quand a lieu le Black Friday 2026 ?", "Le vendredi 27 novembre 2026. Le Cyber Monday suit le lundi 30 novembre, et de nombreuses enseignes proposent des offres sur plusieurs jours, voire tout le mois."),
            ("Les prix sont-ils vraiment plus bas pendant le Black Friday ?", "Parfois, mais pas toujours. Comparez avec le prix habituel et avec les autres marchands avant d'acheter."),
            ("Peut-on retourner un produit acheté pendant le Black Friday ?", "Les règles habituelles s'appliquent : en ligne, le droit de rétractation de 14 jours vaut en principe pour les achats auprès d'un professionnel, sauf exceptions prévues par la loi."),
        ],
        "links": [("Notre sélection Black Friday par budget", "/black-friday.html"), ("Comparer les prix high-tech", "/prix/"), ("Idées cadeaux par budget", "/idees-cadeaux/"), ("Offres du jour Amazon", "https://www.amazon.fr/gp/goldbox?tag=" + TAG)],
    },
    {
        "slug": "guide-payer-moins-cher-en-ligne",
        "title": "Payer moins cher en ligne : 10 astuces | Prix Bas Malin",
        "h1": "10 astuces pour payer moins cher en ligne",
        "description": "Prix total, reconditionné, frais cachés : 10 astuces simples pour payer moins cher en ligne sans perdre de temps.",
        "eyebrow": "Guide pratique · Économies",
        "crumb": ("Offres du moment", "/offres.html"),
        "lead": "Payer moins cher en ligne ne demande ni coupons introuvables ni heures de recherche. Quelques réflexes suffisent pour éviter de payer un produit plus cher qu'ailleurs ou de tomber dans une fausse promotion.",
        "sections": [
            ("1. Comparez toujours le même produit", """<p>Deux références proches peuvent cacher des différences de capacité, de version ou d'accessoires. Comparez le modèle exact, puis le prix chez plusieurs marchands : pour un produit identique, l'écart peut être de plusieurs dizaines d'euros.</p>"""),
            ("2. Calculez le prix total", """<p>Le prix affiché n'est pas le prix payé. Ajoutez la livraison, les éventuels frais de paiement et les accessoires indispensables. Un produit un peu plus cher mais livré gratuitement peut revenir moins cher.</p>"""),
            ("3. Regardez l'historique du prix", """<p>Un prix « barré » ne dit pas si l'offre est exceptionnelle. L'évolution du prix sur plusieurs semaines montre si le tarif actuel est bas, normal ou élevé.</p>"""),
            ("4. Comparez plusieurs boutiques", """<p>Le même produit peut être vendu à des prix très différents selon le marchand. Ouvrez deux ou trois boutiques avant d'acheter, surtout pour les achats non urgents.</p>"""),
            ("5. Pensez à la génération précédente", """<p>À la sortie d'un nouveau modèle, l'ancien baisse souvent. Pour un smartphone, des écouteurs ou une tablette, l'écart de performance est parfois faible au regard de l'économie.</p>"""),
            ("6. Envisagez le reconditionné garanti", """<p>Un produit reconditionné vendu par un professionnel bénéficie d'une garantie légale de conformité (au moins 12 mois pour un bien d'occasion). Vérifiez l'état annoncé, la batterie pour un téléphone, la garantie et la politique de retour.</p>"""),
            ("7. Achetez au bon moment", """<p>Les soldes d'hiver et d'été, le Black Friday, les ventes de fin de série et la sortie de nouveaux modèles sont des périodes favorables. Préparez votre liste en avance pour ne pas acheter sur un coup de tête.</p>"""),
            ("8. Vérifiez le vendeur", """<p>Sur une place de marché, le vendeur peut être un tiers. Regardez qui expédie, les conditions de retour et les avis. Fuyez les sites inconnus aux prix anormalement bas.</p>"""),
            ("9. Ne payez pas les options inutiles", """<p>Extensions de garantie, assurances et services ajoutés au panier augmentent la facture. La garantie légale de 2 ans couvre déjà les produits neufs achetés auprès d'un professionnel.</p>"""),
            ("10. Gardez vos droits en tête", """<p>Pour un achat à distance auprès d'un professionnel, le droit de rétractation de 14 jours permet en principe de renvoyer un produit, sauf exceptions. Conservez les confirmations de commande et les factures.</p>
<div class="tip"><strong>Le réflexe Prix Bas Malin :</strong> le comparateur classe les offres du moins cher au plus cher, affiche la date de chaque prix et son évolution. Le prix final reste celui du marchand au moment de l'achat.</div>"""),
        ],
        "faq": [
            ("Les prix barrés sont-ils fiables ?", "En France, une réduction doit être calculée par rapport au prix le plus bas pratiqué par le vendeur sur les 30 jours précédents. Comparez tout de même avec les autres marchands."),
            ("Le reconditionné est-il une bonne affaire ?", "Souvent, s'il est vendu par un professionnel avec garantie, un état clairement décrit et une politique de retour."),
            ("Faut-il prendre une extension de garantie ?", "Rarement. La garantie légale de conformité couvre déjà 2 ans pour un produit neuf acheté auprès d'un professionnel."),
        ],
        "links": [("Ouvrir le comparateur", "/prix/"), ("Voir le catalogue", "/catalogue.html"), ("Offres du jour Amazon", "https://www.amazon.fr/gp/goldbox?tag=" + TAG)],
    },
]

EXISTING = [
    ("guide-choisir-smartphone", "Comment choisir un smartphone sans payer trop cher ?", "Autonomie, stockage, écran, photo et durée des mises à jour : les critères qui comptent selon votre usage, et comment vérifier une promotion."),
    ("guide-cadeaux", "Idées cadeaux : comment choisir selon la personne et le budget", "Anniversaire, Noël, naissance : une méthode simple pour trouver un cadeau utile selon la personne et votre budget, sans se tromper."),
]


def all_guides():
    return [(g["slug"], g["h1"], g["description"]) for g in GUIDES] + EXISTING


def template_head():
    src = (ROOT / "guide-choisir-smartphone.html").read_text(encoding="utf-8")
    return re.search(r"<style>.*?</style>", src, re.S).group(0)


def related(current):
    items = [(s, h, d) for s, h, d in all_guides() if s != current][:4]
    lis = "".join(f'<li><a href="/{s}.html">{e(h)}</a> — <span class="muted">{e(d)}</span></li>' for s, h, d in items)
    return f'<h2>À lire aussi</h2><ul class="checklist">{lis}</ul><p><a href="/guides.html">Tous les guides d’achat →</a></p>'


def render(g, style, footer):
    url = f"{SITE}/{g['slug']}.html"
    body = "".join(f"<h2>{e(t)}</h2>\n{h}\n" for t, h in g["sections"])
    faq = "".join(f'<section class="faq"><h3>{e(q)}</h3><p>{e(a)}</p></section>' for q, a in g["faq"])
    links = " ".join(
        f'<a class="cta" href="{e(u)}"' + (' target="_blank" rel="sponsored nofollow noopener"' if u.startswith("http") else "") + f">{e(t)}</a>"
        for t, u in g["links"])
    ld = [
        {"@context": "https://schema.org", "@type": "Article", "headline": g["h1"], "description": g["description"], "inLanguage": "fr-FR",
         "mainEntityOfPage": {"@type": "WebPage", "@id": url}, "publisher": {"@type": "Organization", "name": "Prix Bas Malin", "url": SITE + "/"}},
        {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
            {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in g["faq"]]},
        {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Accueil", "item": SITE + "/"},
            {"@type": "ListItem", "position": 2, "name": "Guides d’achat", "item": SITE + "/guides.html"},
            {"@type": "ListItem", "position": 3, "name": g["h1"], "item": url}]},
    ]
    ld_html = "\n".join(f'<script type="application/ld+json">{json.dumps(x, ensure_ascii=False)}</script>' for x in ld)
    return f"""<!doctype html>
<html lang="fr">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="theme-color" content="#ff650b">
  <title>{e(g['title'])}</title>
  <meta name="description" content="{e(g['description'])}">
  <link rel="canonical" href="{url}">
  <meta property="og:type" content="article">
  <meta property="og:site_name" content="Prix Bas Malin">
  <meta property="og:locale" content="fr_FR">
  <meta property="og:title" content="{e(g['h1'])}">
  <meta property="og:description" content="{e(g['description'])}">
  <meta property="og:url" content="{url}">
  <meta property="og:image" content="{SITE}{g.get('og_image', '/assets/og-prix-malin.jpg')}">
  <meta property="og:image:width" content="1200">
  <meta property="og:image:height" content="630">
  <meta name="twitter:card" content="summary_large_image">
  <link rel="icon" href="/favicon.ico" sizes="any">
  {style}
{ld_html}
<link rel="stylesheet" href="/css/prix-malin-theme.css?v=3">
<link rel="stylesheet" href="/css/pm-site-footer.css">
{CSS_LINK}
{CONSENT_SCRIPT}
</head>
<body>
{header_html("guide")}
<main>
  <div class="crumb"><a href="/">Accueil</a> › <a href="/guides.html">Guides d’achat</a> › <a href="{g['crumb'][1]}">{e(g['crumb'][0])}</a></div>
  <article>
    <section class="hero">
      <div class="eyebrow">{e(g['eyebrow'])}</div>
      <h1>{e(g['h1'])}</h1>
      <p class="lead">{e(g['lead'])}</p>
    </section>
{body}
    <h2>Questions fréquentes</h2>
    {faq}
    <h2>Passer à la comparaison</h2>
    <p>Une fois vos critères définis, comparez les offres. Les prix et les stocks doivent être revérifiés chez le vendeur avant l’achat.</p>
    {links}
    {related(g['slug'])}
    <p class="disclaimer">Prix Bas Malin fournit des repères pour comparer les offres. Les tarifs, disponibilités, garanties et conditions finales sont ceux affichés par chaque vendeur au moment de l’achat. Certains liens sont des liens d’affiliation : Prix Bas Malin peut percevoir une commission, sans surcoût pour vous.</p>
  </article>
</main>
{footer}</body>
</html>
"""


def render_index(style, footer):
    footer = footer.replace(
        '  <a href="/a-propos.html">À propos</a>',
        '  <a href="/a-propos.html">À propos</a>\n  <a href="/methodologie-prix.html">Méthode de comparaison</a>',
        1,
    )
    cards = "".join(f'<section class="faq"><h3><a href="/{s}.html">{e(h)}</a></h3><p>{e(d)}</p></section>' for s, h, d in all_guides())
    ld = {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": 1, "name": "Accueil", "item": SITE + "/"},
        {"@type": "ListItem", "position": 2, "name": "Guides d’achat", "item": SITE + "/guides.html"}]}
    desc = "Guides d’achat Prix Bas Malin : soldes, ordinateur portable, tablette, running, smartphone, maison et astuces pour payer moins cher en ligne."
    return f"""<!doctype html>
<html lang="fr">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="theme-color" content="#ff650b">
  <title>Guides d’achat pour payer moins cher | Prix Bas Malin</title>
  <meta name="description" content="{e(desc)}">
  <link rel="canonical" href="{SITE}/guides.html">
  <meta property="og:type" content="website"><meta property="og:site_name" content="Prix Bas Malin"><meta property="og:locale" content="fr_FR">
  <meta property="og:title" content="Guides d’achat Prix Bas Malin"><meta property="og:description" content="{e(desc)}">
  <meta property="og:url" content="{SITE}/guides.html"><meta property="og:image" content="{SITE}/assets/og-prix-malin.jpg">
  <meta name="twitter:card" content="summary_large_image">
  <link rel="icon" href="/favicon.ico" sizes="any">
  {style}
<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>
<link rel="stylesheet" href="/css/prix-malin-theme.css?v=3">
<link rel="stylesheet" href="/css/pm-site-footer.css">
{CSS_LINK}
{CONSENT_SCRIPT}
</head>
<body>
{header_html("guide")}
<main>
  <div class="crumb"><a href="/">Accueil</a> › Guides d’achat</div>
  <section class="hero"><div class="eyebrow">Guides d’achat</div><h1>Bien choisir et payer moins cher</h1>
  <p class="lead">Nos guides pratiques pour comprendre les critères qui comptent vraiment, éviter les options inutiles et repérer les vraies bonnes affaires.</p></section>
  {cards}
  <section class="faq"><h2>Comment lire les prix affichés ?</h2><p>Avant de comparer deux produits, vérifiez leur référence exacte, la date du relevé et la différence entre un relevé daté, une offre marchande et un lien de recherche.</p><p><a class="cta" href="/methodologie-prix.html">Comprendre notre méthode de comparaison</a></p></section>
  <h2>Comparer les prix</h2>
  <p><a class="cta" href="/prix/">Comparateur high-tech</a> <a class="cta" href="/idees-cadeaux/">Idées cadeaux par budget</a> <a class="cta" href="/catalogue.html">Catalogue</a></p>
</main>
{footer}</body>
</html>
"""


def build():
    style = template_head()
    footer = (ROOT / "scripts" / "partials" / "site-footer.html").read_text(encoding="utf-8")
    files = {f"{g['slug']}.html": render(g, style, footer) for g in GUIDES}
    files["guides.html"] = render_index(style, footer)
    return files


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args()
    files = build()
    if args.check:
        stale = [r for r, t in files.items() if not (ROOT / r).exists() or (ROOT / r).read_text(encoding="utf-8") != t]
        if stale:
            print("Guides à régénérer : " + ", ".join(stale), file=sys.stderr)
            return 1
        return 0
    for rel, text in files.items():
        (ROOT / rel).write_text(text, encoding="utf-8")
    print(f"{len(files)} pages guides écrites")
    return 0


if __name__ == "__main__":
    sys.exit(main())
