import fs from "node:fs/promises";
import path from "node:path";
import {fileURLToPath} from "node:url";
import {gunzipSync} from "node:zlib";

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const OUTPUT = path.join(ROOT, "data", "awin-products.json");
const STATUS_OUTPUT = path.join(ROOT, "data", "awin-sync-status.json");
const TOKEN = process.env.AWIN_API_TOKEN || "";
const PUBLISHER_ID = process.env.AWIN_PUBLISHER_ID || "3137386";
const LOCALE = process.env.AWIN_FEED_LOCALE || "fr_FR";
// Annonceurs qui ne vendent pas au public français (boutique et livraison hors de France) :
// Sportdirect.ca (Canada) = 25243, SODEAL CH (Suisse) = 48021. Liste remplaçable par
// AWIN_EXCLUDED_ADVERTISERS (identifiants séparés par des virgules).
const EXCLUDED_ADVERTISERS = new Set([
  ...String(process.env.AWIN_EXCLUDED_ADVERTISERS ?? "25243,48021")
    .split(",").map(value => value.trim()).filter(Boolean),
  // Magic Farmers FR (131963) : Awin a annoncé une suspension avec retrait temporaire des liens le 01/12/2026.
  "131963",
]);
const MAX_PROGRAMMES = 100;
const MAX_PRODUCTS = 25000;
const MAX_PER_ADVERTISER = 3000;
const CONCURRENCY = 1; // Les flux CSV volumineux sont traités un par un pour limiter le pic mémoire.
const ENHANCED_FEED_INTERVAL_MS = 12000; // Awin: maximum 5 téléchargements Enhanced par minute.
const TIMEOUT_MS = 45000;

function log(message) { console.log("[Awin catalogue] " + message); }
function norm(value) {
  return String(value || "").normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase();
}
function httpsUrl(value) {
  try {
    const url = new URL(String(value || ""));
    return url.protocol === "https:" ? url.href : "";
  } catch { return ""; }
}
function parseMoney(value) {
  if (value == null) return null;
  const match = String(value).trim().match(/^([0-9]+(?:[.,][0-9]{1,2})?)\s*([A-Z]{3})$/i);
  if (!match || match[2].toUpperCase() !== "EUR") return null;
  const amount = Number(match[1].replace(",", "."));
  return Number.isFinite(amount) && amount > 0 ? Math.round(amount * 100) / 100 : null;
}
function currentSalePrice(row, now) {
  const sale = parseMoney(row.sale_price);
  if (!sale) return null;
  const range = String(row.sale_price_effective_date || "").trim();
  if (!range) return sale;
  const [from, to] = range.split("/");
  const start = from ? Date.parse(from) : NaN;
  const end = to ? Date.parse(to) : NaN;
  if (Number.isFinite(start) && now < start) return null;
  if (Number.isFinite(end) && now > end) return null;
  return sale;
}
function imageValues(value) {
  const items = Array.isArray(value) ? value : [value];
  return items.flatMap(item => String(item || "").split(/(?:[|;]|\s*,\s*(?=https?:\/\/))/i))
    .map(item => item.trim()).filter(Boolean);
}
function imageList(row) {
  const extra = row.additional_image_link ?? row.additional_image_links ?? [];
  const alternate = [row.alternate_image,row.alternate_image_two,row.alternate_image_three];
  return [...new Set([
    ...imageValues(row.image_link),
    ...imageValues(row.merchant_image_url),
    ...imageValues(row.large_image),
    ...imageValues(row.aw_image_url),
    ...imageValues(extra),
    ...alternate.flatMap(imageValues)
  ].map(httpsUrl).filter(Boolean))].slice(0, 6);
}
function classifyCategory(text) {
  // Les familles explicites priment sur les mots du titre, souvent ambigus.
  if (/sport.*(sock|chaussette)|(sock|chaussette).*sport/.test(text)) return "sport";
  if (/gants? de boxe|boxing gloves|gants? de sport/.test(text)) return "sport";
  if (/baby|toys|toy|toys games|children|bebe|enfant|jouet|puericulture|nursery|kids/.test(text)) return "kids";
  if (/vehicle|automotive|auto|moto|car parts|car accessories|automobile|alcootest|breathalyzer|alcohol tester/.test(text)) return "auto";
  if (/sock|chaussette|hosiery|collant|culotte|lingerie|underwear|tights|bas de |chausson|vetement|apparel|clothing|shoes|footwear|mode|chaussure|chemise|shirt|sweat|sweatshirt|blouse|veste|jupe|pantalon|robe|t[- ]?shirt|tshirt|polo|fashion|backpack|back pack|rucksack|luggage|travel bag|sac de voyage|sac banane|tote bag|waist bag|fanny pack|valise|bagage|bijou|jewelry|jewellery|earrings?|boucles? d.?oreilles|bague|collier|bracelet|pendentif|gants?|gloves|mittens|fleece|polaire/.test(text)) return "fashion";
  if (/beauty|cosmetic|personal care|health|beaute|soin|parfum|perfume|fragrance|maquillage|makeup|skincare|cosmetique|eau de parfum|eau de toilette|shampoo|shampoing|conditioner|haircare|hair care|cheveux|capillaire|parapharmacie|supplement|nutrition|complement alimentaire|vitamin|vitamine|glucose|glycemie|ketone|cetone|bandelette|lancette|blood sugar|blood glucose|test strips|uric acid|acide urique|massage|masseur|massager|phototherapie|phototherapy|thermotherapy|vibrotherapy|anti[- ]?age|raffermissant|soin visage|eye care/.test(text)) return "beauty";
  if (/home|garden|furniture|kitchen|household|maison|jardin|cuisine|bathroom|bath|salle de bain|soap|lotion dispenser|bathroom accessory|bedding|literie|decoration|deco|home decor|candle|bougie|diffuser|diffuseur|home fragrance|parfum d.?ambiance|wax melt|tool|outil|bricolage|scie|saw|drill|perceuse|encens|incense|sauge|palo santo|fondue|raclette|sandwich.?maker|presse legumes|food processor|appareil de cuisine|kitchen appliance|aide au sommeil|sleep aid|relaxation|aspirateur|vacuum|ventilateur|robinet|faucet|armoire|cave a vin|wine cooler|refrigerateur|frigo|congelateur|chauffage|radiateur|convecteur|heater|convector|heating|climatiseur|humidificateur|dehumidificateur|purificateur|air purifier|attrape.?soleil|feng shui|cristal|ornement|amulette|objet decoratif|porte bonheur|suspension|barbecue|bbq|grill|plancha|balai brosse|broom|dust removal|cleaning brush|pese.?personne|balance pese.?personne|bathroom scale|personal scale|bidet|toilettes?|toilet seat|toilet bowl|accroche.?porte|chevalet de table|produit d.?entretien|lave.?verres|flute|carafe|coupelle|vaisselle|tableware|glassware|porcelaine|hotel supplies|hotel equipment|horeca|restaurant supplies|catering equipment|art de la table|linge de table|sac a linge|service a table|cuillere|fourchette|couteau|couverts|cutlery|set de table|porte.?gobelets|couvercle|planchette|ardoise|accumulateur de froid|gobelet|bocaux|deebot/.test(text)) return "home";
  if (/electronics|electronic|computer|phone|mobile|esim|sim card|data plan|mobile data|roaming|telecom|audio|camera|television|informatique|electronique|video|gaming|laptop|smartphone|casque|ecouteur|smartwatch|smart watch|montre connectee|montre intelligente|wearable/.test(text)) return "tech";
  if (/sport|fitness|outdoor|sports equipment|running|cycling|training|gym|musculation|hiking|trekking|randonnee|batons? de randonnee|walking poles|boxe|boxing|punching|entrainement/.test(text)) return "sport";
  if (/accessories|accessoire/.test(text)) return "fashion";
  return "other";
}
function categoryFor(row, merchantName = "") {
  const merchant = norm([merchantName, row.merchant, row.merchant_name, row.advertiser_name].join(" "));
  const metadata = norm([row.google_product_category, row.product_type, row.product_category, row.merchant_category].join(" "));
  const metadataCategory = classifyCategory(metadata);
  // Ces marchands sont spécialisés : leur nom sert uniquement de secours quand
  // la catégorie source est absente ou générique, jamais pour remplacer une catégorie explicite différente.
  if (/milk bar babystore/.test(merchant) && ["other", "fashion"].includes(metadataCategory)) return "kids";
  if (/bodycross/.test(merchant) && ["other", "fashion"].includes(metadataCategory)) return "sport";
  if (/mibro|akko/.test(merchant) && ["other", "fashion"].includes(metadataCategory)) return "tech";
  if (/deluxehomeart/.test(merchant) && ["other", "fashion"].includes(metadataCategory)) return "home";
  if (/perfumeria comas|boucleme/.test(merchant) && ["other", "fashion"].includes(metadataCategory)) return "beauty";
  // Jowissa est une maison horlogère : ses montres, bijoux et bracelets relèvent de la mode.
  if (/jowissa/.test(merchant) && metadataCategory === "other") return "fashion";
  // House-of-Sneakers est un marchand spécialisé dans les chaussures/sneakers.
  // Son flux standard ne fournit pas de catégorie ; ne classer en mode que si la source
  // est absente/générique, sans écraser une catégorie explicite.
  if (/house-of-sneakers/.test(merchant) && metadataCategory === "other") return "fashion";
  // Goodwheel FR fournit des roues et pneus automobiles ; sa catégorie source est absente.
  if (/goodwheel/.test(merchant) && metadataCategory === "other") return "auto";
  // Le flux Imou FR peut classer les prises connectées dans une famille générique « Accessories ».
  // Le titre « Smart Plug » est plus précis : ne corriger que cette famille, sans toucher aux autres catégories.
  // Pour les autres références sans catégorie source, ne classer que les familles identifiables dans le catalogue officiel.
  if (/imou/.test(merchant)) {
    const title = norm([row.product_name, row.title, row.name].join(" "));
    if (/\bsmart plug\b/.test(title)) return "tech";
    if (metadataCategory === "other") {
      if (/\b(?:rv\d+|robot vacuum|vacuum|aspirateur)\b/.test(title)) return "home";
      if (/\b(?:aov|ranger|cruiser|bullet|cell|cue|doorbell|sonnette|camera|cam|ptz|license key|protect service|pet feeder|smart pet feeder|smart lock|smart doorbell|smart sensor|sensor|capteur|smart hub|nvr|micro sd|sd card|memory card|carte memoire|carte micro sd)\b/.test(title)) return "tech";
    }
  }
  // Le catalogue officiel Fiido est consacré aux vélos électriques et à leurs pièces/accessoires.
  if (/fiido technology development/.test(merchant) && metadataCategory === "other") return "sport";
  if (/prm coupons couture/.test(merchant) && metadataCategory === "other") {
    const title = norm([row.product_name, row.title, row.name].join(" "));
    if (/\b(?:ameublement|rideau|coussin|linge de maison|nappe|decoration|tissu d ameublement|ouate de rembourrage|rembourrage)\b/.test(title)) return "home";
    if (/\b(?:jersey|denim|doublure|popeline|maille|viscose|molleton|drap de laine|mousseline|tulle|lycra|elastane|patron|blouse|veste|robe|pantalon|chemise|jupe|couture|agrafe|agrafes|crochet|crochets|aiguille|aiguilles|fil|fils|fermeture|fermetures|bouton|boutons|ciseaux|canette|canettes|bobine|bobines|mercerie|broderie|machine a coudre|pied presseur|tirette|zip|rivet|oeillet|biais|ruban|passepoil|epingle|epingles|aimant en acier|baleine(?:s)? de col|bouclette de laine|craie|tailleur|de a coudre|brosse.*tissus?|brosse.*laine|colle textile|feutre.*marquage|feutre.*effacable|papier carbone|papier de soie|regle.*ourlet|reglet(?: en metal)?|renforts? (?:coudes?|genoux)|stretchfix|tissu de protection|ourlet parfait|regle japonaise|regles courbes|regle metallique|confection|porte-mine|marquage sur etiquettes|gommes? de rechange)\b/.test(title)) return "fashion";
  }
  if (metadataCategory !== "other") return metadataCategory;
  // Certains flux Awin placent le nom dans "title" après normalisation CSV.
  const titleCategory = classifyCategory(norm([row.product_name, row.title, row.name].join(" ")));
  if (titleCategory !== "other") return titleCategory;
  if (/chaussettes-en-ligne/.test(merchant)) return "fashion";
  // LUSINI est un fournisseur hôtel-restauration et Ecovacs un fabricant d'entretien domestique.
  // Ce fallback n'intervient qu'après l'analyse du titre : les familles explicites restent prioritaires.
  if (/lusini|ecovacs/.test(merchant)) return "home";
  return "other";
}
function offerTimestampCoverage(offers, now = Date.now()) {
  const coverage = { fresh: 0, missing: 0, stale: 0, invalidOrFuture: 0 };
  for (const offer of offers || []) {
    const value = String(offer.merchant_updated_at || "").trim();
    if (!value) { coverage.missing++; continue; }
    const timestamp = Date.parse(value);
    if (!Number.isFinite(timestamp) || timestamp > now + 5 * 60 * 1000) {
      coverage.invalidOrFuture++;
    } else if (now - timestamp <= 48 * 60 * 60 * 1000) {
      coverage.fresh++;
    } else {
      coverage.stale++;
    }
  }
  return coverage;
}

function temporalFieldCoverage(rows) {
  const sample = Array.isArray(rows) ? rows : [];
  const fields = [...new Set(sample.flatMap(row => Object.keys(row || {})))]
    .filter(field => /(date|time|updated|modified|last)/i.test(field))
    .sort();
  return fields.map(field => ({
    field,
    populated: sample.filter(row => String(row?.[field] ?? "").trim()).length,
    total: sample.length
  }));
}

function parseJsonl(body) {
  const rows = [];
  for (const [index, line] of body.split(/\r?\n/).entries()) {
    const value = line.trim();
    if (!value) continue;
    try {
      const row = JSON.parse(value);
      if (row && typeof row === "object" && !Array.isArray(row)) rows.push(row);
    } catch {
      log("Ligne JSON ignorée dans un flux (ligne " + (index + 1) + ").");
    }
  }
  return rows;
}
function safeAwinErrorDetail(value) {
  return String(value || "")
    .replace(/Bearer\s+\S+/gi, "Bearer [redacted]")
    .replace(/((?:api[_-]?)?key|token|password)\s*[:=]\s*[^,\s]+/gi, "$1=[redacted]")
    .replace(/(["']?(?:api[_-]?)?key["']?\s*:\s*["']?)[^"',\s}]+/gi, "$1[redacted]")
    .replace(/(["']?(?:token|password)["']?\s*:\s*["']?)[^"',\s}]+/gi, "$1[redacted]")
    .replace(/\s+/g, " ")
    .slice(0, 180);
}
function parseEnhancedJsonl(body) {
  const lines = String(body || "").split(/\r?\n/).map(line => line.trim()).filter(Boolean);
  const rows = lines.map((line, index) => {
    let row;
    try { row = JSON.parse(line); }
    catch { throw new Error("Flux Enhanced Awin JSONL invalide (ligne " + (index + 1) + ")."); }
    if (!row || typeof row !== "object" || Array.isArray(row)) {
      throw new Error("Flux Enhanced Awin JSONL invalide (objet attendu ligne " + (index + 1) + ").");
    }
    return row;
  });
  const last = rows.at(-1);
  if (last && !firstField(last, ["id", "title", "product_name", "product_details"]) &&
      (last.error || last.errors || last.message || last.status === "error")) {
    throw new Error("Flux Enhanced Awin incomplet : " + safeAwinErrorDetail(last.error || last.errors || last.message || last.status));
  }
  return rows;
}
function flattenEnhancedProduct(row) {
  const flat = { ...(row || {}) };
  for (const [section, value] of Object.entries(row || {})) {
    if (!section.startsWith("product_") || !value || typeof value !== "object" || Array.isArray(value)) continue;
    Object.assign(flat, value);
  }
  return flat;
}
async function downloadEnhancedFeed(url, token) {
  const response = await fetch(url, {
    // L'exemple officiel Awin n'envoie pas d'Accept ; ne pas négocier application/json pour un flux JSONL.
    headers: { Authorization: "Bearer " + token },
    signal: AbortSignal.timeout(TIMEOUT_MS)
  });
  const body = await response.text();
  if (!response.ok) {
    const contentType = response.headers?.get?.("content-type") || "inconnu";
    const error = new Error("Awin HTTP " + response.status + " (" + contentType + ")" +
      (body ? " : " + safeAwinErrorDetail(body) : ""));
    error.status = response.status;
    throw error;
  }
  return parseEnhancedJsonl(body);
}
async function request(url, label, token = TOKEN) {
  let lastError;
  for (let attempt = 1; attempt <= 3; attempt++) {
    try {
      const response = await fetch(url, {
        headers: { Authorization: "Bearer " + token, Accept: "application/json, application/x-ndjson" },
        signal: AbortSignal.timeout(TIMEOUT_MS)
      });
      if (response.status === 429 || response.status >= 500) {
        if (attempt < 3) {
          await new Promise(resolve => setTimeout(resolve, 1200 * attempt));
          continue;
        }
      }
      return response;
    } catch (error) {
      lastError = error;
      if (attempt < 3) await new Promise(resolve => setTimeout(resolve, 1000 * attempt));
    }
  }
  throw new Error(label + " : " + (lastError?.name || "réseau"));
}
const GTIN_FIELDS = [
  "gtin","ean","product_ean","product_gtin","upc","barcode","global_trade_item_number",
  "ean_8","ean_12","ean_13","ean_14","gtin_8","gtin_12","gtin_13","gtin_14",
  "product_ean_13","product_gtin_13","barcode_number"
];
const MPN_FIELDS = [
  "mpn","model_number","manufacturer_part_number","product_mpn",
  "manufacturer_sku","manufacturer_model_number","part_number",
  "manufacturer_part_no","mpn_number","product_model_number"
];
const BRAND_FIELDS = [
  "brand","brand_name","product_brand","product_brand_name",
  "manufacturer_name","manufacturer","manufacturer_brand"
];
function firstField(row, fields) {
  for (const field of fields) {
    const value = row?.[field];
    if (value != null && String(value).trim()) return String(value).trim();
  }
  return "";
}
function normalizedGtin(row) {
  const value = firstField(row, GTIN_FIELDS).replace(/[^0-9]/g, "");
  return isValidGtin(value) ? value : "";
}
function normalizedMpn(row) {
  return firstField(row, MPN_FIELDS).replace(/\s+/g, " ").trim();
}
function explicitPriceTaxStatus(row) {
  const status = norm(row?.price_tax_status || row?.priceTaxStatus || row?.tax_status || row?.taxStatus || row?.vat_status || row?.vatStatus || "");
  if (["included", "inclusive", "tax included", "vat included", "ttc"].includes(status)) return "included";
  const flag = row?.price_includes_tax ?? row?.priceIncludesTax ?? row?.vat_included ?? row?.vatIncluded ?? row?.tax_included ?? row?.taxIncluded;
  if (flag === true || /^(yes|true)$/i.test(String(flag ?? "").trim())) return "included";
  return "unspecified";
}
function parseCsv(text) {
  const rows = [];
  let row = [], field = "", quoted = false;
  for (let i = 0; i < text.length; i++) {
    const char = text[i];
    if (quoted) {
      if (char === '"' && text[i + 1] === '"') { field += '"'; i++; }
      else if (char === '"') quoted = false;
      else field += char;
    } else if (char === '"') quoted = true;
    else if (char === ",") { row.push(field); field = ""; }
    else if (char === "\n") { row.push(field.replace(/\r$/, "")); rows.push(row); row = []; field = ""; }
    else field += char;
  }
  if (quoted) throw new Error("CSV Awin invalide : guillemet non refermé.");
  if (field.length || row.length) { row.push(field.replace(/\r$/, "")); rows.push(row); }
  return rows.filter(item => item.some(cell => String(cell).trim() !== ""));
}
function* iterateCsvRows(text) {
  let row = [], field = "", quoted = false;
  for (let i = 0; i < text.length; i++) {
    const char = text[i];
    if (quoted) {
      if (char === '"' && text[i + 1] === '"') { field += '"'; i++; }
      else if (char === '"') quoted = false;
      else field += char;
    } else if (char === '"') quoted = true;
    else if (char === ",") { row.push(field); field = ""; }
    else if (char === "\n") {
      row.push(field.replace(/\r$/, ""));
      if (row.some(cell => String(cell).trim() !== "")) yield row;
      row = [];
      field = "";
    } else field += char;
  }
  if (quoted) throw new Error("CSV Awin invalide : guillemet non refermé.");
  if (field.length || row.length) {
    row.push(field.replace(/\r$/, ""));
    if (row.some(cell => String(cell).trim() !== "")) yield row;
  }
}

function objectRowsFromCsv(text) {
  const rows = parseCsv(text);
  if (rows.length < 2) return [];
  const headers = rows[0].map(value => norm(value.replace(/^\uFEFF/, "")).replace(/[^a-z0-9]+/g, "_").replace(/^_|_$/g, ""));
  return rows.slice(1).map(cells => Object.fromEntries(headers.map((header,index) => [header,String(cells[index] ?? "").trim()])));
}

const DIRECT_FEED_HOSTS = new Set(["productdata.awin.com", "datafeed.api.productserve.com"]);

function validateDirectFeedUrl(value) {
  let url;
  try { url = new URL(String(value || "")); } catch { throw new Error("AWIN_PRODUCT_DATA_FEED_URL n'est pas une URL valide."); }
  if (url.protocol !== "https:" || !DIRECT_FEED_HOSTS.has(url.hostname.toLowerCase()) ||
      url.username || url.password || (url.port && url.port !== "443")) {
    throw new Error("Le flux Awin direct doit être une URL HTTPS officielle Awin.");
  }
  return url;
}

function parseFeedMoney(value, currency = "EUR", allowZero = false) {
  const raw = String(value ?? "").trim();
  if (!raw) return null;
  if (allowZero && /^(0+(?:[.,]0+)?)(?:\s*(?:EUR|€))?$/i.test(raw)) return 0;
  if (allowZero && /^(free|gratuit|offert)$/i.test(raw)) return 0;
  let normalized = raw.replace(/€/g, " EUR").trim();
  if (!/[A-Z]{3}\s*$/i.test(normalized)) normalized += " " + String(currency || "").toUpperCase();
  const amount = parseMoney(normalized);
  return amount !== null && (allowZero || amount > 0) ? amount : null;
}

function stockValues(values) {
  return values
    .filter(value => value !== null && value !== undefined && String(value).trim() !== "")
    .map(value => String(value))
    .join(" ");
}

function stockState(value) {
  const stock = norm(value).replace(/[_-]+/g, " ").replace(/\s+/g, " ").trim();
  if (/\b(?:0|out of stock|outofstock|no stock|sold out|discontinued|rupture|indisponible|unavailable|not available|not in stock|non disponible|non en stock|pas en stock|epuise|false|no)\b/.test(stock)) return "out_of_stock";
  if (/\b(?:1|in stock|instock|available|disponible|yes|true)\b/.test(stock)) return "in_stock";
  return "unknown";
}

function parseDirectFeedRow(row) {
  const currency = String(row.currency || "EUR").trim().toUpperCase();
  const price = parseFeedMoney(row.search_price || row.display_price || row.store_price || row.price || "", currency);
  const shippingPrice = parseFeedMoney(row.delivery_cost || row.shipping_cost || row.shipping || "", currency, true);
  const stock = stockState(stockValues([row.stock_status, row.availability, row.in_stock]));
  if (/^(?:0|false|no)$/i.test(String(row.is_for_sale ?? "").trim())) return null;
  const adultFlag = norm([row.adult, row.adult_content, row.is_adult].filter(Boolean).join(" "));
  const categoryText = norm([row.merchant_category, row.category_name, row.product_type, row.product_name, row.title, row.name].filter(Boolean).join(" "));
  if (/^(1|yes|true|adult)$/.test(adultFlag) || /adult products?|sex toys?|erotic|erotique/.test(categoryText)) return null;
  if (!price || currency !== "EUR" || stock === "out_of_stock") return null;
  const advertiser = String(row.merchant_id || row.advertiser_id || row.data_feed_id || "awin-standard").trim();
  const program = { name: String(row.merchant_name || ("Annonceur Awin " + advertiser)).trim() };
  const normalized = {
    id: row.aw_product_id || row.merchant_product_id || row.product_id || row.ean || row.gtin || "",
    title: row.product_name || row.title || "",
    description: row.description || row.product_short_description || "",
    brand: firstField(row, BRAND_FIELDS),
    product_type: row.merchant_category || row.category_name || row.google_product_category || row.product_type || "",
    google_product_category: row.google_product_category || row.category_name || row.merchant_category || "",
    color: row.colour || row.color || "",
    size: row.size || "",
    gtin: firstField(row, GTIN_FIELDS),
    mpn: firstField(row, MPN_FIELDS),
    image_link: row.merchant_image_url || row.aw_image_url || row.image_link || row.aw_thumb_url || "",
    additional_image_link: [row.alternate_image, row.alternate_image_two, row.alternate_image_three].filter(Boolean),
    price: price.toFixed(2) + " EUR",
    availability: stock,
    aw_deep_link: row.aw_deep_link || "",
    shipping_price_eur: shippingPrice,
    price_tax_status: explicitPriceTaxStatus(row),
    last_updated: row.last_updated || "",
    feed_last_imported: row.feed_last_imported || ""
  };
  return offerFromRow(normalized, program, advertiser, { allowUnknownAvailability: true });
}

async function loadDirectAwinFeed(rawOffers) {
  const initialUrl = validateDirectFeedUrl(process.env.AWIN_PRODUCT_DATA_FEED_URL);
  let lastError;
  for (let attempt = 1; attempt <= 3; attempt++) {
    try {
      let currentUrl = initialUrl;
      let response;
      for (let redirects = 0; redirects <= 3; redirects++) {
        response = await fetch(currentUrl.href, {
          headers: { Accept: "text/csv, application/gzip, application/octet-stream" },
          redirect: "manual",
          signal: AbortSignal.timeout(TIMEOUT_MS)
        });
        if (![301, 302, 303, 307, 308].includes(response.status)) break;
        const location = response.headers.get("location");
        if (!location) throw new Error("Redirection du flux Awin sans destination.");
        currentUrl = validateDirectFeedUrl(new URL(location, currentUrl).href);
      }
      if ([301, 302, 303, 307, 308].includes(response.status)) throw new Error("Trop de redirections du flux Awin.");
      if (response.status === 429 || response.status >= 500) {
        if (attempt < 3) { await new Promise(resolve => setTimeout(resolve, 1200 * attempt)); continue; }
      }
      if (!response.ok) throw new Error("Téléchargement du flux Awin refusé (HTTP " + response.status + ").");
      let bytes = Buffer.from(await response.arrayBuffer());
      if (bytes.length >= 2 && bytes[0] === 0x1f && bytes[1] === 0x8b) bytes = gunzipSync(bytes);
      let csv = bytes.toString("utf8");
      bytes = null;
      if (/^\s*<(!doctype|html)/i.test(csv)) throw new Error("Awin a renvoyé une page HTML au lieu du fichier produits.");

      let iterator = iterateCsvRows(csv);
      const headerResult = iterator.next();
      if (headerResult.done) throw new Error("Le flux Awin est vide ou son CSV est illisible.");
      const headerNames = headerResult.value.map(value => norm(value.replace(/^\uFEFF/, "")).replace(/[^a-z0-9]+/g, "_").replace(/^_|_$/g, ""));
      const headers = new Set(headerNames);
      log("En-têtes CSV Awin observés : " + [...headers].sort().join(", ") + ".");
      if (!headers.has("product_name") || !(headers.has("search_price") || headers.has("store_price") || headers.has("display_price"))) {
        throw new Error("Les colonnes produit/prix attendues sont absentes du flux Awin.");
      }
      const identityFields = {
        marque: BRAND_FIELDS,
        gtin: GTIN_FIELDS,
        mpn: MPN_FIELDS
      };
      const identityStats = Object.entries(identityFields).map(([label, fields]) => ({
        label,
        fields,
        present: fields.filter(field => headers.has(field)),
        populated: 0
      }));
      const temporalHeaders = [...headers].filter(field => /(date|time|updated|modified|last)/i.test(field)).sort();
      const timestampNow = Date.now();
      const timestampCoverage = { fresh: 0, missing: 0, stale: 0, invalidOrFuture: 0 };
      const perAdvertiser = new Map();
      let imported = 0;
      let rowCount = 0;
      for (const cells of iterator) {
        const row = Object.fromEntries(headerNames.map((header, index) => [header, String(cells[index] ?? "").trim()]));
        rowCount++;
        for (const item of identityStats) {
          if (item.fields.some(field => String(row[field] || "").trim())) item.populated++;
        }
        const value = String(row.last_updated || "").trim();
        if (!value) timestampCoverage.missing++;
        else {
          const timestamp = Date.parse(value);
          if (!Number.isFinite(timestamp) || timestamp > timestampNow + 5 * 60 * 1000) timestampCoverage.invalidOrFuture++;
          else if (timestampNow - timestamp <= 48 * 60 * 60 * 1000) timestampCoverage.fresh++;
          else timestampCoverage.stale++;
        }

        if (row.language && !/^(fr|french|fr_fr)$/i.test(String(row.language).trim())) continue;
        const advertiser = String(row.merchant_id || row.advertiser_id || row.data_feed_id || "awin-standard");
        const currentCount = perAdvertiser.get(advertiser) || 0;
        if (currentCount >= MAX_PER_ADVERTISER || rawOffers.length >= MAX_PRODUCTS) continue;
        const offer = parseDirectFeedRow(row);
        if (!offer) continue;
        rawOffers.push(offer);
        perAdvertiser.set(advertiser, currentCount + 1);
        imported++;
      }
      iterator = null;
      csv = "";
      if (!rowCount) throw new Error("Le flux Awin est vide ou son CSV ne contient aucune ligne produit.");
      const identityCoverage = identityStats.map(item =>
        item.label + " " + item.populated + "/" + rowCount + " (colonnes : " + (item.present.join(", ") || "absentes") + ")"
      );
      log("Couverture des identifiants du flux Awin : " + identityCoverage.join(" ; ") + ".");
      log("Colonnes temporelles présentes dans le CSV Awin : " + (temporalHeaders.join(", ") || "aucune") + ".");
      log("last_updated : colonne " + (headers.has("last_updated") ? "présente" : "absente") + " ; couverture des lignes source : " + JSON.stringify(timestampCoverage) + " (fraîches = moins de 48 h).");
      if (!imported) throw new Error("Aucune offre exploitable dans le flux Awin (prix EUR, image, lien HTTPS et données produit requis).");
      log(imported + " offre(s) importée(s) depuis le flux produits Awin direct.");
      return imported;
    } catch (error) {
      lastError = error;
      if (attempt < 3 && /réseau|timeout|fetch failed|HTTP 429|HTTP 5/i.test(String(error.message || error))) {
        await new Promise(resolve => setTimeout(resolve, 1200 * attempt));
        continue;
      }
      throw error;
    }
  }
  throw new Error("Téléchargement du flux Awin impossible : " + String(lastError?.message || "erreur réseau"));
}


function parseFeedRow(row, program, advertiser) {
  const currency = row.currency || "EUR";
  const price = parseFeedMoney(row.search_price || row.display_price || row.store_price || row.price || "", currency);
  const stock = stockState(stockValues([row.stock_status,row.availability,row.in_stock]));
  if (/^(?:0|false|no)$/i.test(String(row.is_for_sale ?? "").trim())) return null;
  if (!price || String(currency).toUpperCase() !== "EUR" || stock === "out_of_stock") return null;
  const extra = [row.alternate_image,row.alternate_image_two,row.alternate_image_three].filter(Boolean);
  const normalized = {
    id: row.aw_product_id || row.merchant_product_id || row.product_id || row.ean || row.product_gtin,
    title: row.product_name || row.title,
    description: row.description || row.product_short_description,
    brand: firstField(row, BRAND_FIELDS),
    product_type: row.merchant_category || row.category_name || row.product_type,
    google_product_category: row.category_name || row.merchant_category,
    color: row.colour || row.color,
    size: row.size,
    gtin: firstField(row, GTIN_FIELDS),
    mpn: firstField(row, MPN_FIELDS),
    image_link: row.merchant_image_url || row.image_url || row.image_link || row.large_image || row.aw_image_url || row.aw_thumb_url,
    additional_image_link: extra,
    price: price.toFixed(2) + " EUR",
    availability: stock,
    aw_deep_link: row.aw_deep_link || row.deep_link || row.merchant_deep_link || row.purl,
    shipping_price_eur: parseFeedMoney(row.delivery_cost || row.shipping, currency, true),
    price_tax_status: explicitPriceTaxStatus(row),
    last_updated: row.last_updated || "",
    feed_last_imported: row.feed_last_imported || ""
  };
  return offerFromRow(normalized,program,advertiser,{ allowUnknownAvailability: true });
}

function extractAwinDataFeedKey(rawUrl) {
  let parsed;
  try { parsed = new URL(String(rawUrl || "")); } catch { return ""; }
  if (parsed.protocol !== "https:" || !["productdata.awin.com", "ui.awin.com"].includes(parsed.hostname.toLowerCase())) return "";
  const parts = parsed.pathname.split("/").filter(Boolean);
  const apiKeyIndex = parts.findIndex(part => part.toLowerCase() === "apikey");
  if (apiKeyIndex >= 0 && parts[apiKeyIndex + 1]) {
    try { return decodeURIComponent(parts[apiKeyIndex + 1]).replace(/\.csv$/i, ""); } catch { return ""; }
  }
  const publisherIndex = parts.findIndex(part => part.toLowerCase() === "publisher");
  if (publisherIndex >= 0 && parts[publisherIndex + 1] === String(PUBLISHER_ID) &&
      parts[publisherIndex + 2] && parts[publisherIndex + 3] === "1" && parts[publisherIndex + 4] === "feedList") {
    try { return decodeURIComponent(parts[publisherIndex + 2]); } catch { return ""; }
  }
  return "";
}

async function loadStandardAwinFeeds(rawOffers) {
  const explicitKey = String(process.env.AWIN_PRODUCT_DATA_API_KEY || "").trim();
  const derivedKey = explicitKey ? "" : extractAwinDataFeedKey(process.env.AWIN_PRODUCT_DATA_FEED_URL);
  const key = explicitKey || derivedKey;
  if (!key) {
    log("Clé de flux Awin standard absente : secret dédié absent et URL directe non exploitable.");
    return 0;
  }
  if (!explicitKey && derivedKey) {
    log("Clé de flux standard extraite de l'URL directe Awin (valeur masquée).");
  }
  const listUrl = "https://ui.awin.com/productdata-darwin-download/publisher/" +
    encodeURIComponent(PUBLISHER_ID) + "/" + encodeURIComponent(key) + "/1/feedList";
  let response = await fetch(listUrl,{headers:{Accept:"text/csv"},signal:AbortSignal.timeout(TIMEOUT_MS)});
  if (!response.ok) {
    const legacyUrl = "https://productdata.awin.com/datafeed/list/apikey/" + encodeURIComponent(key);
    response = await fetch(legacyUrl,{headers:{Accept:"text/csv"},signal:AbortSignal.timeout(TIMEOUT_MS)});
  }
  if (!response.ok) {
    log("Liste des flux standards Awin indisponible (HTTP "+response.status+").");
    return 0;
  }
  const listText = await response.text();
  const feedRows = objectRowsFromCsv(listText);
  const joined = feedRows.filter(row => {
    const membership = norm(row.membership_status || row.membership);
    const language = norm(row.language || row.feed_language);
    const region = norm(row.primary_region || row.region);
    const format = norm(row.datafeed_format || row.feed_format || "");
    const accessible = /^(active|joined|soft member|soft_member|auto.?join)$/.test(membership) ||
      /joined|soft member|auto.?join/.test(membership);
    const french = /^(fr|french|fr_fr)$/.test(language) || region === "fr";
    return accessible && french && (!format || format === "awin");
  });
  log(joined.length+" flux standard(s) français accessibles dans la liste Awin.");
  // Diagnostic : flux de programmes acceptés écartés uniquement pour leur langue/région.
  // Permet de voir quels partenaires (ex. OutIn, EINSTAR) ont un catalogue non français.
  const skippedLanguage = feedRows.filter(row => {
    const membership = norm(row.membership_status || row.membership);
    const accessible = /joined|soft member|soft_member|auto.?join|^active$/.test(membership);
    const language = norm(row.language || row.feed_language);
    const region = norm(row.primary_region || row.region);
    return accessible && !(/^(fr|french|fr_fr)$/.test(language) || region === "fr");
  });
  for (const row of skippedLanguage.slice(0, 40)) {
    log("Flux accepté mais non français (non importé) : " + (row.advertiser_name || row.advertiser || "?") +
      " · langue " + (row.language || row.feed_language || "?") + " · région " + (row.primary_region || row.region || "?") +
      " · " + (row.no_of_products || row.products || "?") + " produits");
  }
  let cursor = 0;
  let imported = 0;
  async function standardWorker() {
    while (cursor < joined.length && rawOffers.length < MAX_PRODUCTS) {
      const row = joined[cursor++];
      let feedUrl;
      try { feedUrl = new URL(row.url || row.download_url || row.feed_url); } catch { continue; }
      if (!["productdata.awin.com","datafeed.api.productserve.com"].includes(feedUrl.hostname) || !/^https?:$/.test(feedUrl.protocol)) continue;
      feedUrl.protocol = "https:";
      try {
        const feedResponse = await fetch(feedUrl.href,{headers:{Accept:"text/csv,application/gzip,application/octet-stream"},signal:AbortSignal.timeout(TIMEOUT_MS)});
        if (!feedResponse.ok) { log("Flux standard ignoré (HTTP "+feedResponse.status+")."); continue; }
        let bytes = Buffer.from(await feedResponse.arrayBuffer());
        if (bytes[0]===0x1f && bytes[1]===0x8b) bytes=gunzipSync(bytes);
        let csv = bytes.toString("utf8");
        bytes = null;
        let iterator = iterateCsvRows(csv);
        const headerResult = iterator.next();
        if (headerResult.done) continue;
        const headers = headerResult.value.map(value => norm(value.replace(/^\uFEFF/, "")).replace(/[^a-z0-9]+/g, "_").replace(/^_|_$/g, ""));
        const temporalFields = headers.filter(field => /(date|time|updated|modified|last)/i.test(field)).sort();
        const temporalCounts = new Map(temporalFields.map(field => [field, 0]));
        const advertiser = String(row.advertiser_id || row.advertiserid || row.id || row.feed_id || "standard");
        const program = {name:row.advertiser_name || row.advertiser || ("Annonceur Awin "+advertiser)};
        const lastUpdatedColumn = headers.includes("last_updated") ? "présente" : "absente";
        const feedLastImported = String(row.last_imported || row.last_imported_at || row.last_imported_date || "").trim();
        let totalRows = 0;
        let count = 0;
        for (const cells of iterator) {
          const productRow = Object.fromEntries(headers.map((header,index) => [header,String(cells[index] ?? "").trim()]));
          totalRows++;
          for (const field of temporalFields) {
            if (String(productRow[field] ?? "").trim()) temporalCounts.set(field, (temporalCounts.get(field) || 0) + 1);
          }
          if (count >= MAX_PER_ADVERTISER || rawOffers.length >= MAX_PRODUCTS) continue;
          const offer = parseFeedRow({ ...productRow, feed_last_imported: feedLastImported },program,advertiser);
          if (!offer) continue;
          rawOffers.push(offer);
          imported++;
          count++;
        }
        iterator = null;
        csv = "";
        const temporalSummary = temporalFields.length
          ? temporalFields.map(field => field + "=" + (temporalCounts.get(field) || 0) + "/" + totalRows).join(", ")
          : "aucune colonne temporelle";
        log(program.name + " (flux standard) : champs temporels : " + temporalSummary + " ; last_updated produit " + lastUpdatedColumn + " ; dernier import du flux " + (feedLastImported || "non fourni") + ".");
        if (count) log(program.name+" (flux standard) : "+count+" offre(s) importée(s).");
      } catch (error) {
        log("Flux standard ignoré ("+String(error.message||"erreur").slice(0,100)+").");
      }
    }
  }
  await Promise.all(Array.from({length:Math.min(CONCURRENCY,joined.length)},standardWorker));
  return imported;
}

function advertiserId(program) {
  const value = program?.advertiserId ?? program?.advertiser_id ?? program?.advertiser?.id ?? program?.id;
  return String(value ?? "").trim();
}
function isValidGtin(value) {
  const digits = String(value || "").replace(/[^0-9]/g, "");
  if (![8, 12, 13, 14].includes(digits.length)) return false;
  let sum = 0;
  let weight = 3;
  for (let index = digits.length - 2; index >= 0; index--) {
    sum += Number(digits[index]) * weight;
    weight = weight === 3 ? 1 : 3;
  }
  return (10 - (sum % 10)) % 10 === Number(digits[digits.length - 1]);
}

function identityPart(value) {
  return norm(value).replace(/[^a-z0-9]+/g, " ").replace(/\s+/g, " ").trim();
}

function groupKey(row, advertiser) {
  const gtin = normalizedGtin(row);
  if (isValidGtin(gtin)) return "gtin:" + gtin;
  const brand = identityPart(firstField(row, BRAND_FIELDS));
  const mpn = identityPart(normalizedMpn(row));
  if (brand && mpn) {
    const color = identityPart(row.color || row.colour || "");
    const size = identityPart(row.size || "");
    const variant = identityPart(firstField(row, ["variant","product_variant","product_variant_name","variant_name","model_variant"]));
    if (color || size || variant) return "mpn:" + brand + ":" + mpn + ":" + color + ":" + size + ":" + variant;
  }
  // Secours de déduplication dans un même annonceur uniquement ; jamais de comparaison inter-marchands sans GTIN ou MPN + variante.
  const title = identityPart(row.title || row.product_name || row.name || "");
  const titleTokens = title.split(" ").filter(token => token.length > 1);
  if (brand && title.length >= 20 && titleTokens.length >= 3) {
    const color = identityPart(row.color || row.colour || "");
    const size = identityPart(row.size || "");
    const variant = identityPart(firstField(row, ["variant","product_variant","product_variant_name","variant_name","model_variant"]));
    return "awin:" + advertiser + ":brand-name:" + brand + ":" + title + ":" + color + ":" + size + ":" + variant;
  }
  return "awin:" + advertiser + ":" + String(row.id || row.product_id || "");
}

function offerFromRow(row, program, advertiser, { allowUnknownAvailability = false } = {}) {
  if (EXCLUDED_ADVERTISERS.has(String(advertiser))) return null;
  const name = String(row.title || row.product_name || "").trim().replace(/\s+/g, " ");
  const brand = firstField(row, BRAND_FIELDS);
  const description = String(row.description || row.product_short_description || "").trim();
  if (norm(brand) === "seel" && /worry[- ]free (?:purchase|protection)/.test(norm([name, description].join(" ")))) return null;
  const gtin = normalizedGtin(row);
  const mpn = normalizedMpn(row);
  const images = imageList(row);
  const link = httpsUrl(row.aw_deep_link || row.link || row.mobile_link);
  const availability = stockState(stockValues([row.availability,row.stock_status,row.in_stock]));
  const currency = String(row.currency || "EUR").trim().toUpperCase();
  const regular = parseMoney(row.price || row.search_price);
  const sale = currentSalePrice(row, Date.now());
  const price = sale || regular;
  if (!name || !images.length || !link || !price || currency !== "EUR" || availability === "out_of_stock" ||
      (availability !== "in_stock" && !allowUnknownAvailability)) return null;
  if (/^(yes|true|1|adult)$/i.test(String(row.adult || row.adult_content || ""))) return null;
  const merchant = String(program?.name || program?.displayName || program?.advertiserName || ("Annonceur Awin " + advertiser)).trim();
  return {
    id: String(row.id || row.product_id || row.gtin || ""),
    identity: groupKey({ ...row, brand, gtin, mpn }, advertiser),
    advertiser_id: advertiser,
    merchant,
    name,
    brand,
    description,
    category: categoryFor(row, program?.name || row.merchant || row.merchant_name || ""),
    product_type: String(row.product_type || row.google_product_category || "").trim(),
    color: String(row.color || row.colour || "").trim(),
    size: String(row.size || "").trim(),
    gtin,
    mpn,
    images,
    price_eur: price,
    regular_price_eur: regular && sale && regular > sale ? regular : null,
    availability,
    shipping: row.shipping || row.delivery_cost || null,
    shipping_price_eur: Number.isFinite(row.shipping_price_eur) ? row.shipping_price_eur : null,
    price_tax_status: explicitPriceTaxStatus(row),
    merchant_updated_at: row.last_updated || null,
    feed_updated_at: row.feed_last_imported || null,
    url: link
  };
}

function compareOfferCosts(a, b) {
  const aShippingKnown = Number.isFinite(a.shipping_price_eur) && a.shipping_price_eur >= 0;
  const bShippingKnown = Number.isFinite(b.shipping_price_eur) && b.shipping_price_eur >= 0;
  if (aShippingKnown !== bShippingKnown) return aShippingKnown ? -1 : 1;
  const aTotal = a.price_eur + (aShippingKnown ? a.shipping_price_eur : 0);
  const bTotal = b.price_eur + (bShippingKnown ? b.shipping_price_eur : 0);
  return aTotal - bTotal || a.price_eur - b.price_eur || String(a.merchant).localeCompare(String(b.merchant), "fr");
}

function aggregateOffers(rawOffers, fetchedAt) {
  const groups = new Map();
  for (const offer of rawOffers) {
    let group = groups.get(offer.identity);
    if (!group) {
      group = { identity: offer.identity, offers: [], first: offer };
      groups.set(offer.identity, group);
    }
    if (!group.offers.some(item => item.advertiser_id === offer.advertiser_id && item.id === offer.id)) {
      group.offers.push(offer);
    }
  }
  const result = [];
  for (const group of groups.values()) {
    // Une comparaison n'a de sens qu'entre marchands distincts : un même marchand
    // qui publie plusieurs fiches pour le même GTIN ne compte qu'une fois (la moins chère).
    const seenMerchants = new Set();
    const offers = group.offers.sort(compareOfferCosts).filter(item => {
      const merchantKey = String(item.advertiser_id || "") + "|" + norm(item.merchant);
      if (seenMerchants.has(merchantKey)) return false;
      seenMerchants.add(merchantKey);
      return true;
    });
    const best = offers[0];
    const first = group.first;
    result.push({
      id: "awin-" + group.identity.replace(/[^a-z0-9-]/gi, "-"),
      name: first.name,
      desc: [first.brand, first.color, first.size, first.product_type].filter(Boolean).join(" • "),
      query: [first.name, first.brand, first.color, first.size].filter(Boolean).join(" "),
      category: first.category,
      brand: first.brand,
      color: first.color,
      size: first.size,
      availability: best.availability,
      priceTaxStatus: best.price_tax_status || "unspecified",
      shippingPriceValue: best.shipping_price_eur,
      merchantUpdatedAt: best.merchant_updated_at,
      feedUpdatedAt: best.feed_updated_at,
      gtin: first.gtin,
      mpn: first.mpn,
      identityType: group.identity.startsWith("gtin:") ? "gtin" : group.identity.startsWith("mpn:") ? "brand_mpn" : "merchant_product",
      image: best.images[0] || first.images[0],
      images: [...new Set(group.offers.flatMap(item => item.images))].slice(0, 6),
      imageSource: best.url,
      imageSourceName: best.merchant,
      imageKind: "merchant_feed",
      imageStatus: "authorized_feed_image",
      merchant: best.merchant,
      priceValue: best.price_eur,
      price: new Intl.NumberFormat("fr-FR", { style: "currency", currency: "EUR" }).format(best.price_eur),
      regularPriceValue: best.regular_price_eur,
      sourceUrl: best.url,
      offers: offers.slice(0, 12).map(item => ({
        merchant: item.merchant,
        priceValue: item.price_eur,
        price: new Intl.NumberFormat("fr-FR", { style: "currency", currency: "EUR" }).format(item.price_eur),
        url: item.url,
        images: item.images,
        shipping: item.shipping,
        shippingPriceValue: item.shipping_price_eur,
        availability: item.availability,
        priceTaxStatus: item.price_tax_status || "unspecified",
        merchantUpdatedAt: item.merchant_updated_at,
        feedUpdatedAt: item.feed_updated_at
      })),
      isAwinProduct: true,
      priceSource: "Awin — flux marchand autorisé",
      fetchedAt
    });
  }
  return result.sort((a, b) => a.name.localeCompare(b.name, "fr"));
}


async function fetchProgrammes(relationship, token) {
  const response = await request(
    "https://api.awin.com/publishers/" + encodeURIComponent(PUBLISHER_ID) +
      "/programmes?relationship=" + encodeURIComponent(relationship),
    "Programmes " + relationship,
    token
  );
  if (!response.ok) {
    const error = new Error("API Awin programmes " + relationship + " HTTP " + response.status);
    error.status = response.status;
    throw error;
  }
  const payload = await response.json();
  const programmes = Array.isArray(payload)
    ? payload
    : (payload.programmes || payload.programs || payload.data || []);
  return Array.isArray(programmes) ? programmes : [];
}

async function loadEnhancedAwinFeeds(rawOffers, {
  optional = false,
  token = TOKEN,
  minIntervalMs = ENHANCED_FEED_INTERVAL_MS
} = {}) {
  const initialCount = rawOffers.length;
  let joinedCount = null;
  let pendingCount = null;
  let joinedAdvertisers = null;
  let joinedError = null;

  if (token) {
    const [joinedResult, pendingResult] = await Promise.allSettled([
      fetchProgrammes("joined", token),
      fetchProgrammes("pending", token)
    ]);

    if (pendingResult.status === "fulfilled") {
      pendingCount = pendingResult.value.length;
      log(pendingCount + " demande(s) de partenariat en attente selon l’API Awin.");
    } else {
      log("Statut des demandes Awin en attente non vérifié (" + String(pendingResult.reason?.message || "erreur API").slice(0, 100) + ").");
    }

    if (joinedResult.status === "fulfilled") {
      const eligible = joinedResult.value
        .map(program => ({ program, id: advertiserId(program) }))
        .filter(item => /^\d+$/.test(item.id))
        .slice(0, MAX_PROGRAMMES);
      joinedCount = eligible.length;
      joinedAdvertisers = eligible.map(item => ({
        id: item.id,
        name: String(item.program?.name || item.program?.advertiser?.name || "").trim()
      }));
      log(joinedCount + " partenariat(s) Awin rejoint(s) à examiner.");

      const statusCounts = {};
      let lastRequestAt = 0;
      for (const item of eligible) {
        if (rawOffers.length >= MAX_PRODUCTS) break;
        const waitMs = lastRequestAt ? Math.max(0, minIntervalMs - (Date.now() - lastRequestAt)) : 0;
        if (waitMs) await new Promise(resolve => setTimeout(resolve, waitMs));
        lastRequestAt = Date.now();

        const url = "https://api.awin.com/publishers/" + encodeURIComponent(PUBLISHER_ID) +
          "/awinfeeds/download/" + encodeURIComponent(item.id + "-retail-" + LOCALE + ".jsonl");
        try {
          const rows = await downloadEnhancedFeed(url, token);
          statusCounts[200] = (statusCounts[200] || 0) + 1;
          let accepted = 0;
          for (const row of rows) {
            const offer = offerFromRow(flattenEnhancedProduct(row), item.program, item.id);
            if (!offer) continue;
            rawOffers.push(offer);
            accepted++;
            if (accepted >= MAX_PER_ADVERTISER || rawOffers.length >= MAX_PRODUCTS) break;
          }
          if (accepted) log((item.program?.name || "Annonceur " + item.id) + " : " + accepted + " offre(s) Enhanced avec image, prix EUR et lien.");
        } catch (error) {
          if (error.status) statusCounts[error.status] = (statusCounts[error.status] || 0) + 1;
          log("Flux Enhanced " + item.id + " ignoré (" + String(error.message || "erreur").slice(0, 240) + ").");
        }
      }
      if (Object.keys(statusCounts).length) log("Codes HTTP des flux Enhanced Awin : " + JSON.stringify(statusCounts));
      if (!eligible.length) log("Aucun programme rejoint : les demandes en attente ne sont pas utilisées comme autorisation.");
    } else {
      joinedError = joinedResult.reason;
      log("Statut des partenariats Awin rejoints non vérifié (" + String(joinedError?.message || "erreur API").slice(0, 120) + ").");
      if ([401, 403].includes(joinedError?.status)) {
        log("Authentification Awin refusée (HTTP " + joinedError.status + "). Le flux direct existant n’est pas modifié par cet échec.");
      }
    }
  } else {
    log("AWIN_API_TOKEN absent : les relations joined/pending ne peuvent pas être vérifiées ce cycle.");
  }

  let standardImported = 0;
  let standardError = null;
  try {
    standardImported = await loadStandardAwinFeeds(rawOffers);
    if (standardImported) log(standardImported + " offre(s) supplémentaire(s) depuis les flux standards autorisés (joined/soft member/auto-join). ");
  } catch (error) {
    standardError = error;
    log("Liste des flux standards Awin indisponible (" + String(error.message || "erreur").slice(0, 120) + ").");
  }

  const importedOffers = rawOffers.length - initialCount;
  if (!importedOffers && !optional) {
    if (joinedError && !standardError) throw joinedError;
    if (standardError) throw standardError;
    throw new Error("Aucune offre Awin exploitable dans les programmes rejoints ou les flux standards autorisés.");
  }
  if (!importedOffers && optional) {
    log("Aucune offre Enhanced/standard supplémentaire ; les offres du flux direct sont conservées sans remplacement.");
  }
  return { joinedCount, pendingCount, joinedAdvertisers, importedOffers };
}
function buildSyncStatus({ fetchedAt, source, joinedCount, pendingCount, joinedAdvertisers, additionalOffers, counts }) {
  const programmesCheckStatus = joinedCount === null && pendingCount === null
    ? "not_verified"
    : joinedCount === null || pendingCount === null
      ? "partial"
      : "verified";
  return {
    schema_version: 1,
    status: "ok",
    fetched_at: fetchedAt,
    source,
    publisher_id: PUBLISHER_ID,
    locale: LOCALE,
    programmes_check_status: programmesCheckStatus,
    joined_advertisers_checked: joinedCount,
    pending_advertisers_detected: pendingCount,
    joined_advertisers: Array.isArray(joinedAdvertisers)
      ? joinedAdvertisers.filter(item => item && /^\d+$/.test(String(item.id || ""))).map(item => ({
          id: String(item.id), name: String(item.name || "").trim().slice(0, 120)
        }))
      : null,
    additional_authorized_offers_imported: additionalOffers,
    counts
  };
}

async function runSelfTests() {
  const sampleStatus = buildSyncStatus({
    fetchedAt: "2026-11-06T00:00:00.000Z",
    source: "Awin Direct Product Data Feed",
    joinedCount: 1,
    pendingCount: 6,
    joinedAdvertisers: [{ id: "123", name: "Annonceur test" }],
    additionalOffers: 0,
    counts: { products: 7, merchant_offers: 7 }
  });
  if (sampleStatus.programmes_check_status !== "verified" ||
      sampleStatus.joined_advertisers_checked !== 1 ||
      sampleStatus.pending_advertisers_detected !== 6 ||
      sampleStatus.joined_advertisers?.[0]?.id !== "123" ||
      sampleStatus.additional_authorized_offers_imported !== 0) {
    throw new Error("TEST ÉCHEC : le rapport Awin doit distinguer joined, pending et offres supplémentaires.");
  }
  const unavailableStatus = buildSyncStatus({
    fetchedAt: "2026-11-06T00:00:00.000Z",
    source: "Awin Direct Product Data Feed",
    joinedCount: null,
    pendingCount: null,
    additionalOffers: 0,
    counts: {}
  });
  if (unavailableStatus.programmes_check_status !== "not_verified") {
    throw new Error("TEST ÉCHEC : un statut Awin non vérifié ne doit pas être présenté comme zéro programme.");
  }
  const sampleCsv = 'aw_deep_link,product_name,aw_product_id,merchant_product_id,merchant_image_url,merchant_category,search_price,merchant_name,merchant_id,currency,delivery_cost,language,last_updated,brand_name,gtin,manufacturer_part_number\n' +
    '"https://www.awin1.com/cread.php?awinmid=123&id=1","Casque Audio X","501","SKU-1","https://cdn.example/image.jpg","Audio","49.90","Boutique Test","123","EUR","4.99","fr","2026-11-04T10:00:00Z","AudioBrand","4006381333931","AB-X1"';
  const freshnessNow = Date.parse("2026-11-09T00:00:00Z");
  const freshnessCheck = offerTimestampCoverage([
    { merchant_updated_at: "2026-11-08T23:00:00Z" },
    { merchant_updated_at: "2026-11-06T23:00:00Z" },
    { merchant_updated_at: "" },
    { merchant_updated_at: "date-invalide" },
    { merchant_updated_at: "2026-11-09T00:10:00Z" }
  ], freshnessNow);
  if (freshnessCheck.fresh !== 1 || freshnessCheck.stale !== 1 ||
      freshnessCheck.missing !== 1 || freshnessCheck.invalidOrFuture !== 2) {
    throw new Error("TEST ÉCHEC : la fraîcheur combinée des offres doit distinguer fraîches, périmées, absentes et invalides.");
  }
  const streamingCsv = 'id,description\r\n1,"ligne 1\nligne 2, ""citation"""\r\n2,texte\r\n\r\n';
  const streamingExpected = [
    ["id", "description"],
    ["1", 'ligne 1\nligne 2, "citation"'],
    ["2", "texte"]
  ];
  if (JSON.stringify([...iterateCsvRows(streamingCsv)]) !== JSON.stringify(streamingExpected) ||
      JSON.stringify(parseCsv(streamingCsv)) !== JSON.stringify(streamingExpected)) {
    throw new Error("TEST ÉCHEC : le parseur CSV en flux doit conserver les guillemets échappés, les virgules et les retours à la ligne.");
  }
  let rejectedStreamingCsv = false;
  try { [...iterateCsvRows('id,name\n1,"guillemet ouvert')]; }
  catch { rejectedStreamingCsv = true; }
  if (!rejectedStreamingCsv) throw new Error("TEST ÉCHEC : un CSV tronqué doit être rejeté par le parseur en flux.");
  const rows = objectRowsFromCsv(sampleCsv);
  const temporalDiagnostics = temporalFieldCoverage([
    { last_updated: "2026-11-04T10:00:00Z", updated_at: "" },
    { last_updated: "", updated_at: "2026-11-04T11:00:00Z" }
  ]);
  if (JSON.stringify(temporalDiagnostics) !== JSON.stringify([
    { field: "last_updated", populated: 1, total: 2 },
    { field: "updated_at", populated: 1, total: 2 }
  ])) throw new Error("TEST ÉCHEC : les colonnes temporelles des flux standards doivent être diagnostiquées sans utiliser leur valeur comme prix actuel.");
  for (const value of ["not in stock","unavailable","not available","non disponible","indisponible","out_of_stock","no stock","pas en stock","epuise","0"]) {
    if (stockState(value) !== "out_of_stock") throw new Error("TEST ÉCHEC : statut indisponible mal reconnu : " + value);
  }
  for (const value of ["in stock","instock","available","disponible","in_stock","yes","true","1"]) {
    if (stockState(value) !== "in_stock") throw new Error("TEST ÉCHEC : statut disponible mal reconnu : " + value);
  }
  if (stockState("for sale") !== "unknown") throw new Error("TEST ÉCHEC : « for sale » ne prouve pas la disponibilité en stock.");
  const offer = parseDirectFeedRow(rows[0]);
  if (!offer) throw new Error("TEST ÉCHEC : un flux direct valide doit produire une offre.");
  if (offer.price_eur !== 49.9 || offer.shipping_price_eur !== 4.99 || offer.availability !== "unknown" ||
      offer.brand !== "AudioBrand" || offer.gtin !== "4006381333931" || offer.mpn !== "AB-X1" ||
      offer.price_tax_status !== "unspecified") {
    throw new Error("TEST ÉCHEC : prix, livraison, marque, GTIN, MPN ou disponibilité mal traités.");
  }
  const explicitOutOfStock = parseDirectFeedRow({ ...rows[0], is_for_sale: false });
  if (explicitOutOfStock) throw new Error("TEST ÉCHEC : un booléen is_for_sale=false ne doit jamais devenir une disponibilité inconnue.");
  const saleFlagOnly = parseDirectFeedRow({ ...rows[0], stock_status: "", availability: "", in_stock: "", is_for_sale: true });
  if (!saleFlagOnly || saleFlagOnly.availability !== "unknown") throw new Error("TEST ÉCHEC : is_for_sale=true ne prouve pas le stock.");
  const ttcOffer = parseDirectFeedRow({ ...rows[0], price_tax_status: "included" });
  if (!ttcOffer || ttcOffer.price_tax_status !== "included") {
    throw new Error("TEST ÉCHEC : seul un statut TVA explicitement inclus peut être reconnu.");
  }
  const aliasRow = {
    title: "Casque alias",
    brand_name: "AudioBrand",
    ean_13: "4006381333931",
    manufacturer_part_no: "AB-X1",
    image_link: "https://cdn.example/alias.jpg",
    aw_deep_link: "https://shop.example/alias",
    price: "49.90 EUR",
    availability: "in stock"
  };
  const aliasOffer = offerFromRow(aliasRow, {name:"Boutique Alias"}, "999");
  if (!aliasOffer || aliasOffer.gtin !== "4006381333931" || aliasOffer.mpn !== "AB-X1" ||
      aliasOffer.identity !== "gtin:4006381333931") {
    throw new Error("TEST ÉCHEC : les alias EAN-13/GTIN et manufacturer_part_no doivent être reconnus.");
  }
  const seelProtectionOffer = offerFromRow({
    title: "Worry-Free Purchase, EUR0.98 / This purchase is backed by Seel’s worry-free protection.",
    brand: "Seel",
    description: "This purchase is backed by Seel's worry-free protection.",
    image_link: "https://cdn.example/seel.png",
    aw_deep_link: "https://shop.example/seel",
    price: "0.98 EUR",
    availability: "in_stock"
  }, {name:"Imou FR"}, "122426");
  if (seelProtectionOffer) throw new Error("TEST ÉCHEC : les options de protection Seel ne sont pas des produits comparables.");
  const multiImageOffer = offerFromRow({
    ...aliasRow,
    image_link:"https://cdn.example/one.jpg, https://cdn.example/two.jpg",
    merchant_image_url:"",
    large_image:"",
    aw_image_url:"",
    additional_image_link:"https://cdn.example/three.jpg|https://cdn.example/four.jpg"
  }, {name:"Boutique Alias"}, "999");
  const expectedImages = [
    "https://cdn.example/one.jpg",
    "https://cdn.example/two.jpg",
    "https://cdn.example/three.jpg",
    "https://cdn.example/four.jpg"
  ];
  const aggregatedImageProduct = multiImageOffer
    ? aggregateOffers([multiImageOffer], "2026-12-02T08:54:27Z")[0]
    : null;
  if (!multiImageOffer || JSON.stringify(multiImageOffer.images) !== JSON.stringify(expectedImages) ||
      !aggregatedImageProduct || aggregatedImageProduct.image !== expectedImages[0] ||
      JSON.stringify(aggregatedImageProduct.images) !== JSON.stringify(expectedImages)) {
    throw new Error("TEST ÉCHEC : les listes d'images dans image_link doivent être séparées et la première URL doit devenir l'image principale.");
  }
  const commaQueryOffer = offerFromRow({
    ...aliasRow,
    image_link:"https://cdn.example/one.jpg?variant=red,blue",
    merchant_image_url:"",
    large_image:"",
    aw_image_url:"",
    additional_image_link:""
  }, {name:"Boutique Alias"}, "999");
  if (!commaQueryOffer || commaQueryOffer.images.length !== 1 ||
      commaQueryOffer.images[0] !== "https://cdn.example/one.jpg?variant=red,blue") {
    throw new Error("TEST ÉCHEC : une virgule dans les paramètres d'une URL image ne doit pas être interprétée comme séparateur.");
  }
  const booleanOutOfStock = offerFromRow({...aliasRow,availability:false,stock_status:""}, {name:"Boutique Alias"}, "999", {allowUnknownAvailability:true});
  if (booleanOutOfStock) throw new Error("TEST ÉCHEC : availability=false ne doit pas être accepté comme stock inconnu.");
  if (offerFromRow(aliasRow, {name:"Sportdirect.ca (Canada)"}, "25243") !== null ||
      offerFromRow(aliasRow, {name:"SODEAL CH"}, "48021") !== null ||
      offerFromRow(aliasRow, {name:"Magic Farmers FR"}, "131963") !== null) {
    throw new Error("Les annonceurs explicitement exclus doivent être écartés du catalogue.");
  }
  const wrongCurrency = offerFromRow({...aliasRow,currency:"USD"}, {name:"Boutique Alias"}, "999", {allowUnknownAvailability:true});
  if (wrongCurrency) throw new Error("TEST ÉCHEC : une devise USD ne doit pas être convertie en offre EUR.");
  const standardAlias = parseFeedRow({
    product_name:"Casque alias",brand_name:"AudioBrand",ean_13:"4006381333931",
    manufacturer_part_no:"AB-X1",merchant_image_url:"https://cdn.example/alias.jpg",
    aw_deep_link:"https://shop.example/alias",search_price:"49.90",currency:"EUR",
    availability:"in stock"
  }, {name:"Boutique standard"}, "998");
  if (!standardAlias || standardAlias.gtin !== "4006381333931" || standardAlias.mpn !== "AB-X1") {
    throw new Error("TEST ÉCHEC : les alias GTIN/MPN doivent aussi être lus dans les flux CSV standards.");
  }
  const standardSaleFlagOnly = parseFeedRow({
    product_name:"Casque sans stock déclaré",brand_name:"AudioBrand",ean_13:"4006381333931",
    merchant_image_url:"https://cdn.example/unknown.jpg",aw_deep_link:"https://shop.example/unknown",
    search_price:"49.90",currency:"EUR",is_for_sale:true
  }, {name:"Boutique standard"}, "997");
  if (!standardSaleFlagOnly || standardSaleFlagOnly.availability !== "unknown") {
    throw new Error("TEST ÉCHEC : is_for_sale=true ne doit pas être transformé en stock confirmé.");
  }
  const standardNotForSale = parseFeedRow({
    product_name:"Casque non commercialisé",brand_name:"AudioBrand",ean_13:"4006381333931",
    merchant_image_url:"https://cdn.example/not-for-sale.jpg",aw_deep_link:"https://shop.example/not-for-sale",
    search_price:"49.90",currency:"EUR",is_for_sale:false
  }, {name:"Boutique standard"}, "996");
  if (standardNotForSale) throw new Error("TEST ÉCHEC : is_for_sale=false doit exclure l'offre.");
  const categoryCases = [
    [{ product_type: "Home & Garden, Bathroom Accessories, Soap & Lotion Dispensers" }, "home"],
    [{ product_type: "Parfums > Parfums pour Femme > Eau de Parfum Femme" }, "beauty"],
    [{ product_type: "Chaussettes de sport" }, "sport"],
    [{ product_type: "Chaussettes de maison" }, "fashion"],
    [{ product_type: "Kids Clothing > Children" }, "kids"],
    [{ product_type: "Home & Garden > Outdoor Furniture" }, "home"],
    [{ product_type: "Electronics > Audio > Headphones" }, "tech"],
    [{ product_type: "Sports & Fitness > Running" }, "sport"],
    [{ product_type: "Toys & Games > Children" }, "kids"],
    [{ product_type: "Cadeaux", title: "Shampoing hydratant cheveux 250 ml" }, "beauty"],
    [{ product_type: "Cadeaux", title: "Chaussettes à paillettes pour filles — 2 paires" }, "fashion"],
    [{ product_type: "Bougies", title: "Roses of the Pays de Grasse Scented Candle" }, "home"],
    [{ google_product_category: "Health & Beauty > Personal Care > Cosmetics > Perfume & Cologne", title: "ANDALUSIAN GARDEN" }, "beauty"],
    [{ title: "Wooden Cot" }, "kids", "Milk Bar Babystore"],
    [{ title: "Adventure BackPack" }, "sport", "Bodycross (FR)"],
    [{ title: "Mibro GS Pro2" }, "tech", "Mibro FR"],
    [{ title: "AOV PT 3K 5MP 4G LTE & 2.4GHz Wi-Fi" }, "tech", "Imou FR"],
    [{ title: "Doorbell 3 Kit" }, "tech", "Imou FR"],
    [{ title: "RV3 Ultra" }, "home", "Imou FR"],
    [{ title: "Imou ZXQ-123" }, "other", "Imou FR"],
    [{ title: "Jersey coton & élasthanne - Noir" }, "fashion", "PRM Coupons Couture FR"],
    [{ title: "Tissu d'ameublement - Velours" }, "home", "PRM Coupons Couture FR"],
    [{ title: "PRM référence inconnue 123" }, "other", "PRM Coupons Couture FR"],
    [{ title: "Aiguilles à coudre Bohin longues A1F" }, "fashion", "PRM Coupons Couture FR"],
    [{ title: "Agrafes métalliques de fermeture pour maillot de bain" }, "fashion", "PRM Coupons Couture FR"],
    [{ title: "Aimant en acier BOHIN" }, "fashion", "PRM Coupons Couture FR"],
    [{ title: "Assortiment d'épingles de sûreté à ressort Nina BOHIN" }, "fashion", "PRM Coupons Couture FR"],
    [{ title: "Baleines de col BOHIN" }, "fashion", "PRM Coupons Couture FR"],
    [{ title: "_Gift_ 32GB Micro SD Memory Card-UK - 32GB" }, "tech", "Imou FR"],
    [{ title: "Accélérateur de pouce Fiido-Q1/Q1S" }, "sport", "Fiido Technology Development Co., Ltd"],
    [{ title: "Lot de chaussettes unisexes" }, "fashion", "Chaussettes-en-ligne.fr/ (FR)"],
    [{ title: "2 Bâtons de randonnée pliables AlpineFlex" }, "sport", "SODEAL CH"],
    [{ title: "Adaptateur de Scie Sauteuse pour Perceuse" }, "home", "SODEAL CH"],
    [{ title: "AeroFlex Sac de Voyage Cabine EasyJet" }, "fashion", "SODEAL CH"],
    [{ title: "Alcootest Numérique DriveCheck" }, "auto", "SODEAL CH"],
    [{ title: "Bague Cube de Métatron" }, "fashion", "Bonheur de lune"],
    [{ title: "Encens Sauge Blanche" }, "home", "Bonheur de lune"],
    [{ title: "Boucles d’Oreilles Agate Blanche 8 mm – Sérénité & Équilibre – Acier Inoxydable" }, "fashion", "Bonheur de lune"],
    [{ title: "12 Bouteilles Villa Sintesi 2024 Sicilia DOC" }, "other", "SODEAL CH"],
    [{ title: "AlpaTouch Gants chauds en polaire d'alpaga" }, "fashion", "SODEAL CH"],
    [{ title: "Masseur de cheville chauffant et vibrant USB" }, "beauty", "SODEAL CH"],
    [{ title: "Appareil à fondue électrique Fiesta Russell Hobbs" }, "home", "SODEAL CH"],
    [{ title: "Appareil à Raclette 8 Personnes 3 en 1 Ohmex" }, "home", "SODEAL CH"],
    [{ title: "Jowissa Facet Oval Petite Montre Femme Suisse" }, "fashion", "Jowissa"],
    [{ title: "A Ma Maniére x Air Jordan 4 Retro Fossil Stone" }, "fashion", "House-of-Sneakers DE"],
    [{ product_type: "Electronics > Audio", title: "Air Jordan 4" }, "tech", "House-of-Sneakers DE"],
    [{ title: "10x PULSIVA Accroche-porte Presto ovale" }, "home", "LUSINI FR"],
    [{ title: "10x PULSIVA Chevalet de table non fumeur" }, "home", "LUSINI FR"],
    [{ title: "120x VEGA Produit d'entretien pour lave-verres" }, "home", "LUSINI FR"],
    [{ title: "12x Bormioli Rocco Carafe Ypsilon" }, "home", "LUSINI FR"],
    [{ title: "10x PULSIVA Sac à linge" }, "home", "LUSINI FR"],
    [{ title: "VEGA Mini cuillère Papillon" }, "home", "LUSINI FR"],
    [{ title: "VEGA Mini fourchette Madrid" }, "home", "LUSINI FR"],
    [{ title: "First FFC Porte-gobelets" }, "home", "LUSINI FR"],
    [{ title: "Bormioli Rocco Couvercle de remplacement pour bocaux" }, "home", "LUSINI FR"],
    [{ title: "ERWIN M. Set de table Cornus" }, "home", "LUSINI FR"],
    [{ title: "VEGA Accumulateur de froid" }, "home", "LUSINI FR"],
    [{ title: "VEGA Planchette en ardoise naturelle Patara" }, "home", "LUSINI FR"],
    [{ title: "DEEBOT T50 PRO OMNI Gen3" }, "home", "Ecovacs FR"],
    [{ title: "Chaussures de service professionnel" }, "fashion", "LUSINI FR"],
    [{ title: "Article professionnel sans catégorie descriptive" }, "home", "LUSINI FR"],
    [{ title: "Ecovacs référence générique" }, "home", "Ecovacs FR"],
    [{ title: "Simbye Albania 10GB 30Days eSIM" }, "tech", "Simbye"],
    [{ title: "AEZ black polished 9.5x22 5x108 ET36" }, "auto", "Goodwheel FR"],
    [{ product_type: "Accessories", title: "[Matter-Certified] Smart Plug-Smartly Manage Your Devices - 1 Piece" }, "tech", "Imou FR"],
    [{ title: "IMOU 360° Energy-saving PTZ 3MP" }, "tech", "Imou FR"],
    [{ title: "IMOU Protect Service License Key - Basic / 1 Month" }, "tech", "Imou FR"],
    [{ title: "Kit Sonnette 2S Vue Panoramique 180° 2K 3MP" }, "tech", "Imou FR"],
    [{ title: "Smart Pet Feeder PF1 | 360° View & AI Feeding" }, "tech", "Imou FR"],
    [{ title: "Worry-Free Purchase, EUR0.98" }, "other", "Imou FR"],
    [{ title: "Chemise en coton coupe droite" }, "fashion", "Erverte Paris"],
    [{ title: "Sweat blanc Made in France" }, "fashion", "Erverte Paris"],
    [{ title: "Sac banane L’Essentiel — Bleu" }, "fashion", "Erverte Paris"],
    [{ title: "Tote bag blanc Made in France" }, "fashion", "Erverte Paris"],
    [{ title: "Brosse double face pour tissus BOHIN" }, "fashion", "PRM Coupons Couture FR"],
    [{ title: "Crayon porte-mine 0,9 mm Bohin avec recharge blanche" }, "fashion", "PRM Coupons Couture FR"],
    [{ title: "Papier carbone Burda rouge et bleu" }, "fashion", "PRM Coupons Couture FR"],
    [{ title: "Dé à coudre classique en laiton nickelé BOHIN" }, "fashion", "PRM Coupons Couture FR"],
    [{ title: "Feutre effaçable à l’eau BOHIN" }, "fashion", "PRM Coupons Couture FR"],
    [{ title: "Ouate de rembourrage Vlieseline Dekowatte - 1kg" }, "home", "PRM Coupons Couture FR"],
    [{ title: "Ourlet Parfait Vlieseline T40 - Blanc" }, "fashion", "PRM Coupons Couture FR"],
    [{ title: "Papier de soie Burda" }, "fashion", "PRM Coupons Couture FR"],
    [{ title: "Règle pour ourlet en plastique Bohin" }, "fashion", "PRM Coupons Couture FR"],
    [{ title: "Réglet en métal 30 cm BOHIN" }, "fashion", "PRM Coupons Couture FR"],
    [{ title: "Renforts coudes et genoux imitation daim" }, "fashion", "PRM Coupons Couture FR"],
    [{ title: "Stretchfix Vlieseline" }, "fashion", "PRM Coupons Couture FR"],
    [{ title: "Tissu de protection Vlieseline Iron-On" }, "fashion", "PRM Coupons Couture FR"],
    [{ title: "Chauffage Atom 316" }, "home", "DREO FR"],
    [{ title: "Bandelettes de test KUG-12 pour la glycemie, l'acide urique et les cetones" }, "beauty", "Sinocare"],
    [{ title: "Article générique sans catégorie" }, "other", "Bonheur de lune"],
    [{ title: "Appareil d'aide au sommeil et relaxation" }, "home", "SODEAL CH"],
    [{ title: "Appareil d'Entraînement de Boxe" }, "sport", "SODEAL CH"],
    [{ title: "Appareil Oculaire Anti-âge avec Photothérapie, Thermothérapie et Vibrothérapie" }, "beauty", "SODEAL CH"],
    [{ title: "Appareil Presse Légumes Passi Ariete" }, "home", "SODEAL CH"],
    [{ title: "Appareil raffermissant pour le visage et Cou" }, "beauty", "SODEAL CH"],
    [{ title: "Appareil Sandwich-Maker Multifonction 3en1 Russell Hobbs" }, "home", "SODEAL CH"],
    [{ title: "Gants de boxe" }, "sport", "SODEAL CH"],
    [{ title: "AquaGlide Tête de Robinet Rotative" }, "home", "SODEAL CH"],
    [{ title: "ArcticCool Ventilateur de Cou" }, "home", "SODEAL CH"],
    [{ title: "Armoire à vin climatisée Kibernetik WKH168F01 en acier chromé" }, "home", "SODEAL CH"],
    [{ title: "Aspirateur balai sans fil 2 en 1" }, "home", "SODEAL CH"],
    [{ title: "Balai Brosse Ajustable Élimination Poussière Fentes" }, "home", "SODEAL CH"],
    [{ title: "Balai d'essuie-glace de rechange" }, "other", "SODEAL CH"],
    [{ title: "Balance Pèse-personne One Umi 160kg" }, "home", "SODEAL CH"],
    [{ title: "Barbecue à gaz 3 brûleurs" }, "home", "SODEAL CH"],
    [{ title: "Bidet Pliable pour Toilettes" }, "home", "SODEAL CH"],
    [{ title: "Eau de Toilette fraîche" }, "beauty", "SODEAL CH"],
    [{ title: "Attrape-Soleil Ailes d'Ange Lumière protection élégance spirituelle" }, "home", "Bonheur de lune"],
    [{ title: "Attrape-soleil Arbre de Vie Cristal Violet Suspension Feng Shui" }, "home", "Bonheur de lune"],
    [{ title: "12 Bouteilles Villa Sintesi 2024 Sicilia DOC" }, "other", "SODEAL CH"],
    [{ title: "2 piles x C" }, "home", "Deluxehomeartshop FR"],
    [{ title: "2.4G Wireless Receiver" }, "tech", "AKKO FR"],
    [{ title: "Produit sans catégorie" }, "beauty", "Perfumeria Comas FR"],
    [{ title: "Produit sans catégorie" }, "beauty", "Bouclème"]
  ];
  for (const [row, expected, merchantName] of categoryCases) {
    if (categoryFor(row, merchantName) !== expected) {
      throw new Error("TEST ÉCHEC : catégorie attendue " + expected + " pour " + JSON.stringify({ row, merchantName }));
    }
  }
  const normalizedMpnValue = normalizedMpn({ manufacturer_part_number: "  AB-X1   Pro  " });
  if (normalizedMpnValue !== "AB-X1 Pro") {
    throw new Error("TEST ÉCHEC : les espaces du MPN doivent être normalisés.");
  }
  if (!isValidGtin("4006381333931") || isValidGtin("4006381333932")) {
    throw new Error("TEST ÉCHEC : la validation du chiffre de contrôle GTIN est incorrecte.");
  }
  const gtinKeyA = groupKey({ gtin: "4006381333931", brand: "Marque A", mpn: "MODELE-A" }, "annonceur-1");
  const gtinKeyB = groupKey({ gtin: "4006381333931", brand: "Marque B", mpn: "MODELE-B" }, "annonceur-2");
  if (gtinKeyA !== gtinKeyB || !gtinKeyA.startsWith("gtin:")) {
    throw new Error("TEST ÉCHEC : le GTIN valide doit primer sur l'annonceur et le MPN.");
  }
  const mpnKeyA = groupKey({ brand: "AudioBrand", mpn: "AB-X1", color: "Noir", size: "" }, "annonceur-1");
  const mpnKeyB = groupKey({ brand: "AudioBrand", mpn: "AB-X1", color: "Noir", size: "" }, "annonceur-2");
  const mpnKeyDifferentVariant = groupKey({ brand: "AudioBrand", mpn: "AB-X1", color: "Blanc", size: "" }, "annonceur-3");
  const mpnKeyVariantA = groupKey({ brand: "AudioBrand", mpn: "AB-X1", variant: "Noir 128 Go" }, "annonceur-1");
  const mpnKeyVariantB = groupKey({ brand: "AudioBrand", mpn: "AB-X1", variant: "Noir 128 Go" }, "annonceur-2");
  const mpnKeyVariantDifferent = groupKey({ brand: "AudioBrand", mpn: "AB-X1", variant: "Blanc 128 Go" }, "annonceur-3");
  const mpnKeyMissingVariantA = groupKey({ brand: "AudioBrand", mpn: "AB-X1" }, "annonceur-1");
  const mpnKeyMissingVariantB = groupKey({ brand: "AudioBrand", mpn: "AB-X1" }, "annonceur-2");
  const titleKeyA = groupKey({ brand: "AudioBrand", title: "Casque audio bluetooth premium noir" }, "annonceur-1");
  const titleKeyB = groupKey({ brand: "AudioBrand", product_name: "Casque audio bluetooth premium noir" }, "annonceur-2");
  const titleKeyDifferent = groupKey({ brand: "AudioBrand", title: "Casque audio bluetooth premium blanc" }, "annonceur-1");
  const titleKeyTooShort = groupKey({ brand: "AudioBrand", title: "Casque audio" }, "annonceur-4");
  if (mpnKeyA !== mpnKeyB || mpnKeyA === mpnKeyDifferentVariant ||
      mpnKeyVariantA !== mpnKeyVariantB || mpnKeyVariantA === mpnKeyVariantDifferent ||
      mpnKeyMissingVariantA === mpnKeyMissingVariantB ||
      groupKey({ mpn: "AB-X1" }, "annonceur-1") === groupKey({ mpn: "AB-X1" }, "annonceur-2") ||
      titleKeyA === titleKeyB || titleKeyA === titleKeyDifferent ||
      !titleKeyA.startsWith("awin:annonceur-1:brand-name:") || titleKeyTooShort === groupKey({ brand: "AudioBrand", title: "Casque audio" }, "annonceur-5")) {
    throw new Error("TEST ÉCHEC : les identifiants et le rapprochement de secours doivent rester stricts.");
  }
  const grouped = aggregateOffers([
    { identity: mpnKeyA, advertiser_id: "1", id: "1", merchant: "Boutique A", name: "Casque Audio X", brand: "AudioBrand", category: "tech", color: "Noir", size: "", gtin: "", mpn: "AB-X1", images: ["https://cdn.example/a.jpg"], price_eur: 45, shipping_price_eur: null, availability: "unknown", merchant_updated_at: null, url: "https://example.com/a" },
    { identity: mpnKeyA, advertiser_id: "2", id: "2", merchant: "Boutique B", name: "Casque Audio X", brand: "AudioBrand", category: "tech", color: "Noir", size: "", gtin: "", mpn: "AB-X1", images: ["https://cdn.example/b.jpg"], price_eur: 48, shipping_price_eur: 0, availability: "in_stock", merchant_updated_at: null, url: "https://example.com/b" }
  ], "2026-11-05T06:00:00.000Z")[0];
  if (!grouped || grouped.identityType !== "brand_mpn" || grouped.offers[0].merchant !== "Boutique B" ||
      grouped.imageKind !== "merchant_feed" || grouped.imageSourceName !== "Boutique B") {
    throw new Error("TEST ÉCHEC : comparaison MPN, priorité au total connu ou provenance image.");
  }
  const sameMerchant = aggregateOffers([
    { identity: "gtin:4006381333931", advertiser_id: "7", id: "a", merchant: "Boutique Unique", name: "Produit Y", brand: "", category: "tech", color: "", size: "", gtin: "4006381333931", mpn: "", images: [], price_eur: 20, shipping_price_eur: null, availability: "in_stock", merchant_updated_at: null, url: "https://example.com/a" },
    { identity: "gtin:4006381333931", advertiser_id: "7", id: "b", merchant: "Boutique Unique", name: "Produit Y", brand: "", category: "tech", color: "", size: "", gtin: "4006381333931", mpn: "", images: [], price_eur: 18, shipping_price_eur: null, availability: "in_stock", merchant_updated_at: null, url: "https://example.com/b" }
  ], "2026-11-09T06:00:00.000Z")[0];
  if (!sameMerchant || sameMerchant.offers.length !== 1 || sameMerchant.offers[0].priceValue !== 18) {
    throw new Error("TEST ÉCHEC : plusieurs fiches d'un même marchand ne doivent pas simuler une comparaison.");
  }
  if (parseDirectFeedRow({ ...rows[0], stock_status: "out_of_stock" }) !== null) {
    throw new Error("TEST ÉCHEC : une offre explicitement en rupture doit être rejetée.");
  }
  if (parseDirectFeedRow({ ...rows[0], currency: "USD" }) !== null) {
    throw new Error("TEST ÉCHEC : une offre non EUR doit être rejetée.");
  }
  let rejectsHttp = false;
  try { validateDirectFeedUrl("http://productdata.awin.com/feed.csv"); } catch { rejectsHttp = true; }
  if (!rejectsHttp) throw new Error("TEST ÉCHEC : une URL HTTP doit être rejetée.");

  const feedListUrl = "https://ui.awin.com/productdata-darwin-download/publisher/" + PUBLISHER_ID + "/test-key/1/feedList";
  if (extractAwinDataFeedKey(feedListUrl) !== "test-key") {
    throw new Error("TEST ÉCHEC : l'URL feedList Awin doit être reconnue comme une clé de flux standard, pas comme un flux CSV direct.");
  }
  const validEnhancedLine = JSON.stringify({
    meta: { advertiser_id: "123", advertiser_name: "Imou" },
    product_basic: { id: "enhanced-1", title: "AOV PT camera", description: "Camera", link: "https://shop.example/aov", brand: "Imou" },
    product_identifiers: { gtin: "4006381333931", mpn: "AOV-1" },
    product_price: { price: "99.90 EUR" },
    product_images: { image_link: "https://cdn.example/aov.jpg" },
    product_availability: { availability: "in_stock" },
    product_shipping: { shipping: [{ country: "FR", price: "4.99 EUR" }] }
  });
  const parsedEnhanced = parseEnhancedJsonl(validEnhancedLine + "\n");
  const flattenedEnhanced = parsedEnhanced.length === 1 ? flattenEnhancedProduct(parsedEnhanced[0]) : {};
  if (parsedEnhanced.length !== 1 || flattenedEnhanced.id !== "enhanced-1" || flattenedEnhanced.title !== "AOV PT camera") {
    throw new Error("TEST ÉCHEC : un flux Enhanced JSONL imbriqué doit être parsé et aplati.");
  }
  let incompleteEnhancedRejected = false;
  try { parseEnhancedJsonl(validEnhancedLine + "\n" + JSON.stringify({ error: "download incomplete" })); }
  catch { incompleteEnhancedRejected = true; }
  if (!incompleteEnhancedRejected) throw new Error("TEST ÉCHEC : une dernière ligne d'erreur doit invalider le flux Enhanced.");
  let invalidEnhancedRejected = false;
  try { parseEnhancedJsonl(validEnhancedLine + "\nnot-json"); }
  catch { invalidEnhancedRejected = true; }
  if (!invalidEnhancedRejected) throw new Error("TEST ÉCHEC : une ligne JSONL invalide ne doit pas être ignorée.");
  const originalFetch = globalThis.fetch;
  const originalStandardKey = process.env.AWIN_PRODUCT_DATA_API_KEY;
  const originalDirectFeedUrl = process.env.AWIN_PRODUCT_DATA_FEED_URL;
  const derivedLegacyKey = extractAwinDataFeedKey("https://productdata.awin.com/datafeed/download/apikey/test-key.csv");
  const derivedListKey = extractAwinDataFeedKey("https://ui.awin.com/productdata-darwin-download/publisher/" + PUBLISHER_ID + "/test-key/1/feedList");
  const rejectedForeignKey = extractAwinDataFeedKey("https://evil.example/datafeed/download/apikey/not-a-key.csv");
  if (derivedLegacyKey !== "test-key" || derivedListKey !== "test-key" || rejectedForeignKey) {
    throw new Error("TEST ÉCHEC : extraction de clé Awin uniquement depuis les chemins et domaines officiels.");
  }
  try {
    delete process.env.AWIN_PRODUCT_DATA_API_KEY;
    delete process.env.AWIN_PRODUCT_DATA_FEED_URL;
    let enhancedHeaders = null;
    globalThis.fetch = async (url, options = {}) => {
      const value = String(url);
      if (value.includes("relationship=joined")) return new Response('[{"id":123,"name":"Imou"}]', { status: 200 });
      if (value.includes("relationship=pending")) return new Response("[]", { status: 200 });
      if (value.includes("/awinfeeds/download/123-retail-" + LOCALE + ".jsonl")) {
        enhancedHeaders = options.headers || {};
        return new Response(validEnhancedLine + "\n", { status: 200, headers: { "content-type": "application/x-ndjson" } });
      }
      throw new Error("URL inattendue dans le test Enhanced Awin : " + value);
    };
    const enhancedOffers = [{ id: "direct-feed-enhanced" }];
    const enhancedStatus = await loadEnhancedAwinFeeds(enhancedOffers, { optional: true, token: "test-token", minIntervalMs: 0 });
    if (enhancedStatus.joinedCount !== 1 || enhancedStatus.pendingCount !== 0 || enhancedStatus.importedOffers !== 1 ||
        enhancedOffers.length !== 2 || enhancedOffers[1].gtin !== "4006381333931" ||
        enhancedHeaders?.Authorization !== "Bearer test-token" || Object.keys(enhancedHeaders).length !== 1) {
      throw new Error("TEST ÉCHEC : téléchargement Enhanced doit utiliser Bearer seul et parser JSONL sans négociation JSON.");
    }
    globalThis.fetch = async () => new Response('{"message":"Not acceptable","token":"secret-test-value"}', {
      status: 406, headers: { "content-type": "application/json" }
    });
    let enhanced406 = "";
    try { await downloadEnhancedFeed("https://api.awin.com/test.jsonl", "test-token"); }
    catch (error) { enhanced406 = String(error.message || error); }
    if (!enhanced406.includes("HTTP 406") || enhanced406.includes("secret-test-value")) {
      throw new Error("TEST ÉCHEC : le diagnostic HTTP 406 doit être utile sans exposer de valeur sensible.");
    }

    const requested = [];
    globalThis.fetch = async (url, options = {}) => {
      requested.push({ url: String(url), authorization: options.headers?.Authorization });
      if (String(url).includes("relationship=joined")) return new Response("[]", { status: 200 });
      if (String(url).includes("relationship=pending")) return new Response('[{"id":123,"name":"Pending test"}]', { status: 200 });
      throw new Error("URL inattendue dans le test Awin : " + url);
    };
    const directOnly = [{ id: "direct-feed-offer" }];
    const status = await loadEnhancedAwinFeeds(directOnly, { optional: true, token: "test-token" });
    if (status.joinedCount !== 0 || status.pendingCount !== 1 || status.importedOffers !== 0 ||
        directOnly.length !== 1 || requested.length !== 2 || requested.some(item => item.authorization !== "Bearer test-token")) {
      throw new Error("TEST ÉCHEC : le contrôle joined/pending doit conserver le flux direct sans fusionner les demandes en attente.");
    }

    globalThis.fetch = async (url, options = {}) => {
      if (String(url).includes("relationship=joined")) return new Response("refusé", { status: 403 });
      if (String(url).includes("relationship=pending")) return new Response("[]", { status: 200 });
      throw new Error("URL inattendue dans le test Awin 403 : " + url);
    };
    const preserved = [{ id: "direct-feed-preserved" }];
    const denied = await loadEnhancedAwinFeeds(preserved, { optional: true, token: "test-token" });
    if (denied.joinedCount !== null || denied.pendingCount !== 0 || preserved.length !== 1) {
      throw new Error("TEST ÉCHEC : un 403 API ne doit pas effacer le flux direct.");
    }

    delete process.env.AWIN_PRODUCT_DATA_API_KEY;
    process.env.AWIN_PRODUCT_DATA_FEED_URL = "https://productdata.awin.com/datafeed/download/apikey/test-standard-key.csv";
    let standardListRequested = false;
    globalThis.fetch = async (url, options = {}) => {
      const value = String(url);
      if (value.includes("/publisher/3137386/test-standard-key/1/feedList")) {
        standardListRequested = true;
        return new Response(
          "Advertiser ID,Advertiser Name,Primary Region,Membership Status,Datafeed Format,Feed ID,Feed Name,Language,Vertical,Last Imported,Last Checked,No of products,URL\n" +
          "1234,Boutique Test,FR,active,Awin,5678,Catalogue FR,French,Retail,2026-11-08 10:00:00,2026-11-08 10:00:00,1,https://productdata.awin.com/datafeed/download/apikey/test.csv\n",
          { status: 200 }
        );
      }
      if (value === "https://productdata.awin.com/datafeed/download/apikey/test.csv") {
        return new Response(
          "product_id,product_name,price,currency,brand_name,ean,mpn,deep_link,image_url,in_stock,delivery_cost\n" +
          "sku-1,Casque test,49.90,EUR,AudioBrand,4006381333931,AB-1,https://shop.example/casque,https://cdn.example/casque.jpg,1,4.99\n",
          { status: 200 }
        );
      }
      throw new Error("URL inattendue dans le test du flux standard : " + value);
    };
    const standardOnly = [{ id: "direct-feed-standard-fallback" }];
    const standardStatus = await loadEnhancedAwinFeeds(standardOnly, { optional: true, token: "" });
    if (!standardListRequested || standardStatus.joinedCount !== null || standardStatus.importedOffers !== 1 ||
        standardOnly.length !== 2 || standardOnly[1].gtin !== "4006381333931" ||
        standardOnly[1].brand !== "AudioBrand" || standardOnly[1].mpn !== "AB-1" ||
        standardOnly[1].price_eur !== 49.9 || standardOnly[1].shipping_price_eur !== 4.99 ||
        standardOnly[1].price_tax_status !== "unspecified" || standardOnly[1].merchant_updated_at !== null ||
        standardOnly[1].feed_updated_at !== "2026-11-08 10:00:00") {
      throw new Error("TEST ÉCHEC : le flux Awin doit conserver séparément la date d'import du flux et la date produit absente, sans inventer le TTC.");
    }
  } finally {
    globalThis.fetch = originalFetch;
    if (originalStandardKey === undefined) delete process.env.AWIN_PRODUCT_DATA_API_KEY;
    else process.env.AWIN_PRODUCT_DATA_API_KEY = originalStandardKey;
    if (originalDirectFeedUrl === undefined) delete process.env.AWIN_PRODUCT_DATA_FEED_URL;
    else process.env.AWIN_PRODUCT_DATA_FEED_URL = originalDirectFeedUrl;
  }
  log("Autotests réussis : CSV, un seul prix par marchand, prix EUR, TVA explicite, livraison, GTIN valide, MPN+marque, variantes, catégories, liens, rupture, API joined/pending, clé Awin dérivée sans exposition, conservation du flux direct après 403 et URL sécurisée.");
}

if (process.argv.includes("--self-test")) {
  await runSelfTests();
} else {
  const rawOffers = [];
  const configuredFeedUrl = process.env.AWIN_PRODUCT_DATA_FEED_URL || "";
  const feedListKey = extractAwinDataFeedKey(configuredFeedUrl);
  const directFeedConfigured = Boolean(configuredFeedUrl) && !feedListKey;
  let joinedAdvertisersChecked = null;
  let pendingAdvertisersDetected = null;
  let joinedAdvertisers = null;
  let additionalAwinOffers = 0;
  if (directFeedConfigured) {
    await loadDirectAwinFeed(rawOffers);
    const programmeStatus = await loadEnhancedAwinFeeds(rawOffers, { optional: true });
    joinedAdvertisersChecked = programmeStatus.joinedCount;
    pendingAdvertisersDetected = programmeStatus.pendingCount;
    joinedAdvertisers = programmeStatus.joinedAdvertisers;
    additionalAwinOffers = programmeStatus.importedOffers;
  } else {
    if (feedListKey) {
      log("URL Awin feedList reconnue : utilisation de la clé pour récupérer les flux standards, sans traiter feedList comme un CSV produit direct.");
    }
    const programmeStatus = await loadEnhancedAwinFeeds(rawOffers);
    joinedAdvertisersChecked = programmeStatus.joinedCount;
    pendingAdvertisersDetected = programmeStatus.pendingCount;
    joinedAdvertisers = programmeStatus.joinedAdvertisers;
    additionalAwinOffers = programmeStatus.importedOffers;
  }
  if (!rawOffers.length) throw new Error("Aucune offre Awin exploitable : le catalogue précédent est conservé.");
const fetchedAt = new Date().toISOString();
const products = aggregateOffers(rawOffers, fetchedAt).slice(0, MAX_PRODUCTS);
const freshnessCoverage = offerTimestampCoverage(rawOffers);
log("Fraîcheur des offres importées (moins de 48 h) : " + JSON.stringify(freshnessCoverage) + ".");
const output = {
  schema_version: 1,
  source: directFeedConfigured
    ? (additionalAwinOffers ? "Awin Direct + flux programmes/standards autorisés" : "Awin Direct Product Data Feed")
    : "Awin Publisher Enhanced/standard feeds autorisés",
  publisher_id: PUBLISHER_ID,
  locale: LOCALE,
  fetched_at: fetchedAt,
  status: "ok",
  counts: {
    joined_advertisers_checked: joinedAdvertisersChecked,
    pending_advertisers_detected: pendingAdvertisersDetected,
    additional_authorized_offers_imported: additionalAwinOffers,
    products: products.length,
    merchant_offers: rawOffers.length,
    merchants: new Set(rawOffers.map(offer => norm(offer.merchant)).filter(Boolean)).size,
    brands: new Set(products.map(product => norm(product.brand)).filter(Boolean)).size,
    products_with_gtin: products.filter(product => isValidGtin(product.gtin)).length,
    products_with_mpn: products.filter(product => Boolean(String(product.mpn || "").trim())).length,
    products_with_brand_mpn: products.filter(product => Boolean(String(product.brand || "").trim() && String(product.mpn || "").trim())).length,
    multi_merchant_products: products.filter(product => new Set((product.offers || []).map(offer => norm(offer.merchant)).filter(Boolean)).size > 1).length,
    offers_with_shipping: rawOffers.filter(offer => Number.isFinite(offer.shipping_price_eur) && offer.shipping_price_eur >= 0).length,
    offers_with_availability: rawOffers.filter(offer => offer.availability && offer.availability !== "unknown").length,
    offers_with_tax_included: rawOffers.filter(offer => offer.price_tax_status === "included").length,
    products_other_category: products.filter(product => product.category === "other").length,
    offers_fresh_last_48h: freshnessCoverage.fresh,
    offers_missing_timestamp: freshnessCoverage.missing,
    offers_stale: freshnessCoverage.stale,
    offers_invalid_or_future_timestamp: freshnessCoverage.invalidOrFuture
  },
  products,
  attribution: "Données produits, prix, images et liens provenant des flux marchands Awin accessibles au compte éditeur Prix Malin. Prix et disponibilité à reconfirmer sur la fiche marchande."
};

const otherCategoryCounts = new Map();
const otherCategoryExamples = [];
for (const product of products) {
  if (product.category !== "other") continue;
  const merchants = [...new Set((product.offers || []).map(offer => String(offer.merchant || "").trim()).filter(Boolean))];
  const merchant = merchants.join(", ") || "(marchand inconnu)";
  const sourceCategory = String(product.product_type || "").trim() || "(catégorie source absente)";
  const key = merchant + " | " + sourceCategory;
  otherCategoryCounts.set(key, (otherCategoryCounts.get(key) || 0) + 1);
  if (otherCategoryExamples.length < 12) {
    otherCategoryExamples.push({ merchant, source_category: sourceCategory, product: String(product.name || "").slice(0, 100) });
  }
}
log("Principales valeurs source encore classées other : " + JSON.stringify([...otherCategoryCounts].sort((a, b) => b[1] - a[1]).slice(0, 20)));
log("Exemples de fiches other (sans prix ni URL) : " + JSON.stringify(otherCategoryExamples));

await fs.mkdir(path.dirname(OUTPUT), { recursive: true });
const statusReport = buildSyncStatus({
  fetchedAt,
  source: output.source,
  joinedCount: joinedAdvertisersChecked,
  pendingCount: pendingAdvertisersDetected,
  joinedAdvertisers,
  additionalOffers: additionalAwinOffers,
  counts: output.counts
});
await fs.writeFile(OUTPUT, JSON.stringify(output) + "\n", "utf8");
await fs.writeFile(STATUS_OUTPUT, JSON.stringify(statusReport, null, 2) + "\n", "utf8");
log(products.length + " fiche(s) produits, " + rawOffers.length + " offre(s), " + output.counts.brands + " marque(s).");
log("Qualité du flux Awin : " + JSON.stringify(output.counts));
log("Statut partenariats Awin : joined=" + (joinedAdvertisersChecked === null ? "non vérifié" : joinedAdvertisersChecked) +
  " ; pending=" + (pendingAdvertisersDetected === null ? "non vérifié" : pendingAdvertisersDetected) + ".");
log("Catalogue autorisé mis à jour : data/awin-products.json");
}
