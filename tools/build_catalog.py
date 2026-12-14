#!/usr/bin/env python3
"""Generate the product catalogue (NL/FR/EN) from tools/catalog/*.json.

Creates, per language (root = NL, fr/, en/):
  catalogus.html                 hub with all categories
  catalogus/<category>.html      one page per category
  product/<code>.html            one page per item

Header, footer and cookie banner are copied from the existing
druk-regelaars.html of each language, so nav changes there carry over.
Run from anywhere:  python3 tools/build_catalog.py   (then tools/build_sitemap.py)
"""
import html, json, os, re, shutil

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = "https://verbeemen.be/"
LANGS = {"nl": "", "fr": "fr/", "en": "en/"}
OG_LOCALE = {"nl": "nl_BE", "fr": "fr_BE", "en": "en_GB"}

UI = {
    "nl": dict(popular_h="Populaire artikels", popular_e="Uit de catalogus", popular_all="Bekijk de volledige catalogus", view_products="Bekijk producten", home="Home", catalog="Catalogus", catalog_title="Productcatalogus",
               catalog_lede="Het volledige gamma van Verbeemen DS voor bier- en drankinstallaties: regelaars, hogedrukslangen, spoelkoppelingen, koppelingen en onderdelen. Zoek een artikel of kies een categorie.",
               items="artikels", item="artikel", code="Artikelnummer", specs="Kenmerken", related="Andere artikels in deze categorie",
               quote="Offerte aanvragen", see_cat="Bekijk categorie", all_cats="Alle categorieën", group="Productgroep",
               lede="{name}. Uit het gamma {cat} van Verbeemen DS voor bier- en drankinstallaties. Vraag prijs en levertermijn aan via een offerte.",
               callout_h="Prijs of levertermijn nodig?", callout_p="Vermeld het artikelnummer {code} en het gewenste aantal in uw aanvraag.",
               cat_meta="{cat}: {n} artikels van Verbeemen DS voor bier- en drankinstallaties. {intro}",
               hub_meta="Productcatalogus van Verbeemen DS: drukregelaars, hogedrukslangen, spoelkoppelingen, koppelingen, dichtingen en onderdelen voor tapinstallaties.",
               no_photo="Geen foto beschikbaar", desc_tail="Prijs en levertermijn op aanvraag bij Verbeemen DS.", more_info="Meer weten", prod_about="{name} (artikelnummer {code}) hoort bij {cat} in de catalogus van Verbeemen DS. {intro}", more_group="Meer over {g}",
               search_label="Zoek op artikelnummer, naam of kenmerk", search_ph="bv. 092A0137, W21,8 of spoeladaptor Sankey", search_btn="Zoeken", search_none="Geen artikels gevonden. Stuur ons gerust een foto of omschrijving via een", search_none_link="offerteaanvraag", search_count="{n} resultaten", search_more="Toon alle {n} resultaten"),
    "fr": dict(popular_h="Articles populaires", popular_e="Extrait du catalogue", popular_all="Voir le catalogue complet", view_products="Voir les produits", home="Accueil", catalog="Catalogue", catalog_title="Catalogue de produits",
               catalog_lede="La gamme complète de Verbeemen DS pour installations de bière et de boissons : détendeurs, flexibles haute pression, raccords de rinçage, raccords et pièces. Recherchez un article ou choisissez une catégorie.",
               items="articles", item="article", code="Référence", specs="Caractéristiques", related="Autres articles de cette catégorie",
               quote="Demander un devis", see_cat="Voir la catégorie", all_cats="Toutes les catégories", group="Groupe de produits",
               lede="{name}. Issu de la gamme {cat} de Verbeemen DS pour installations de bière et de boissons. Demandez prix et délai de livraison via un devis.",
               callout_h="Besoin d'un prix ou d'un délai ?", callout_p="Mentionnez la référence {code} et la quantité souhaitée dans votre demande.",
               cat_meta="{cat} : {n} articles de Verbeemen DS pour installations de bière et de boissons. {intro}",
               hub_meta="Catalogue Verbeemen DS : détendeurs, flexibles haute pression, raccords de rinçage, raccords, joints et pièces pour installations de tirage.",
               no_photo="Pas de photo disponible", desc_tail="Prix et délai sur demande chez Verbeemen DS.", more_info="En savoir plus", prod_about="{name} (référence {code}) fait partie de la catégorie {cat} du catalogue Verbeemen DS. {intro}", more_group="En savoir plus : {g}",
               search_label="Rechercher par référence, nom ou caractéristique", search_ph="p. ex. 092A0137, W21,8 ou adaptateur Sankey", search_btn="Rechercher", search_none="Aucun article trouvé. Envoyez-nous une photo ou une description via une", search_none_link="demande de devis", search_count="{n} résultats", search_more="Afficher les {n} résultats"),
    "en": dict(popular_h="Popular items", popular_e="From the catalogue", popular_all="View the full catalogue", view_products="View products", home="Home", catalog="Catalogue", catalog_title="Product catalogue",
               catalog_lede="The full Verbeemen DS range for beer and beverage dispense: regulators, high-pressure hoses, rinse couplings, couplings and parts. Search for an item or choose a category.",
               items="items", item="item", code="Item number", specs="Specifications", related="Other items in this category",
               quote="Request a quote", see_cat="View category", all_cats="All categories", group="Product group",
               lede="{name}. Part of the Verbeemen DS {cat} range for beer and beverage dispense. Request price and lead time with a quote.",
               callout_h="Need a price or lead time?", callout_p="Mention item number {code} and the quantity you need in your request.",
               cat_meta="{cat}: {n} items from Verbeemen DS for beer and beverage dispense. {intro}",
               hub_meta="Verbeemen DS product catalogue: pressure regulators, high-pressure hoses, rinse couplings, couplings, seals and parts for dispense systems.",
               no_photo="No photo available", desc_tail="Price and lead time on request from Verbeemen DS.", more_info="Learn more", prod_about="{name} (item number {code}) belongs to {cat} in the Verbeemen DS catalogue. {intro}", more_group="More about {g}",
               search_label="Search by item number, name or feature", search_ph="e.g. 092A0137, W21.8 or Sankey rinse adapter", search_btn="Search", search_none="No items found. Feel free to send us a photo or description through a", search_none_link="quote request", search_count="{n} results", search_more="Show all {n} results"),
}
LABELS = {
    "type": ("Type", "Type", "Type"), "system": ("Systeem", "Système", "System"),
    "connection": ("Aansluiting", "Raccord", "Connection"), "inlet": ("Ingang", "Entrée", "Inlet"),
    "outlet": ("Uitgang", "Sortie", "Outlet"), "thread": ("Draad", "Filetage", "Thread"),
    "size": ("Afmetingen", "Dimensions", "Dimensions"), "diameter": ("Diameter", "Diamètre", "Diameter"),
    "length": ("Lengte", "Longueur", "Length"), "material": ("Materiaal", "Matériau", "Material"),
    "finish": ("Afwerking", "Finition", "Finish"), "color": ("Kleur", "Couleur", "Colour"),
    "hardness": ("Hardheid", "Dureté", "Hardness"), "pack": ("Verpakking", "Conditionnement", "Pack"),
    "pressure": ("Druk", "Pression", "Pressure"), "working_pressure": ("Werkdruk", "Pression de service", "Working pressure"), "reinforcement": ("Versterking", "Renfort", "Reinforcement"), "suitable_gas": ("Geschikt voor", "Convient pour", "Suitable for"), "range": ("Drukbereik", "Plage de pression", "Pressure range"),
    "safety_valve": ("Veiligheidsventiel", "Soupape de sécurité", "Safety valve"),
    "bodies": ("Aantal regelaars", "Nombre de corps", "Number of bodies"),
    "voltage": ("Spanning", "Tension", "Voltage"), "power": ("Vermogen", "Puissance", "Power"),
    "flow": ("Debiet", "Débit", "Flow"), "head": ("Opvoerhoogte", "Hauteur manométrique", "Head"),
    "brand": ("Merk", "Marque", "Brand"), "model": ("Model", "Modèle", "Model"),
    "mounting": ("Montage", "Montage", "Mounting"), "includes": ("Inclusief", "Inclus", "Includes"),
    "suitable_for": ("Geschikt voor", "Convient pour", "Suitable for"), "version": ("Uitvoering", "Version", "Version"),
    "end_a": ("Aansluiting 1", "Raccord 1", "End 1"), "end_b": ("Aansluiting 2", "Raccord 2", "End 2"),
    "safety": ("Veiligheid", "Sécurité", "Safety"), "compliance": ("Conformiteit", "Conformité", "Compliance"),
}
LI = {"nl": 0, "fr": 1, "en": 2}
GROUP_NAMES = {  # existing hand-written product group pages
    "druk-regelaars": {"nl": "drukregelaars", "fr": "les détendeurs", "en": "pressure regulators"},
    "hoge-druk-slangen": {"nl": "hogedrukslangen", "fr": "les flexibles haute pression", "en": "high-pressure hoses"},
    "spoeladaptors": {"nl": "spoeladaptors", "fr": "les adaptateurs de rinçage", "en": "rinse adapters"},
    "koppelingen-bevestigingen": {"nl": "koppelingen & bevestigingen", "fr": "les raccords et fixations", "en": "couplings & fittings"},
}

e = html.escape


def dec(s, lang, protect=False):
    """Decimal comma for nl/fr (21.8 -> 21,8), but not inside model codes like ESP-12.6."""
    if lang == "en" or protect:
        return s
    return re.sub(r"(?<![-\d.])(\d+)\.(\d+)", r"\1,\2", s)


def tr(v, lang, key=""):
    if isinstance(v, dict):
        return dec(v[lang], lang, key in ("brand", "model"))
    return dec(v, lang, key in ("brand", "model"))


def load(name):
    return json.load(open(os.path.join(ROOT, "tools", "catalog", name), encoding="utf-8"))


# ---------- templates from existing pages ----------
TPL = {}


def template(lang):
    if lang not in TPL:
        src = open(os.path.join(ROOT, LANGS[lang] + "druk-regelaars.html"), encoding="utf-8").read()
        header = re.search(r'<header class="site-header">.*?</header>', src, re.S).group(0)
        header = header.replace('<div class="nav-item active">', '<div class="nav-item">')
        header = re.sub(r'(<a href="[^"]+") class="active">', r"\1>", header)
        tail = src[src.index('<footer class="site-footer">'):]
        TPL[lang] = (header, tail)
    return TPL[lang]


def rebase(fragment, depth):
    """Make relative links in a fragment copied from a top-level page work `depth` folders deeper."""
    if depth == 0:
        return fragment
    up = "../" * depth

    def fix(m):
        attr, url = m.group(1), m.group(2)
        if re.match(r"(https?:|mailto:|tel:|#|/|data:)", url):
            return m.group(0)
        if url == "./":
            url = ""
        return f'{attr}="{up}{url}"'
    return re.sub(r'\b(href|src)="([^"]*)"', fix, fragment)


def rel(from_path, to_path):
    """Relative URL between two site paths (both relative to the site root)."""
    r = os.path.relpath(to_path, os.path.dirname(from_path) or ".")
    if r.endswith("index.html"):
        r = r[: -len("index.html")] or "./"
    return r


def lang_switch(path_by_lang, here_lang):
    here = path_by_lang[here_lang]
    links = []
    for lg in ("nl", "fr", "en"):
        cls = ' class="active"' if lg == here_lang else ""
        links.append(f'<a href="{rel(here, path_by_lang[lg])}"{cls}>{lg.upper()}</a>')
    return '<div class="lang-switch">\n        ' + '<span class="sep" aria-hidden="true">·</span>\n        '.join(links) + "\n      </div>"


def page(lang, path_by_lang, title, desc, body, jsonld, og_image=None, og_alt=""):
    path = path_by_lang[lang]
    depth = path.count("/") - LANGS[lang].count("/")
    header, tail = template(lang)
    header, tail = rebase(header, depth), rebase(tail, depth)
    switch = lang_switch(path_by_lang, lang)
    header = re.sub(r'<div class="lang-switch">.*?</div>', lambda m: switch, header, flags=re.S)
    up = "../" * path.count("/")
    canon = SITE + path
    alts = "\n".join(f'<link rel="alternate" hreflang="{lg}" href="{SITE + p}">' for lg, p in path_by_lang.items())
    alts += f'\n<link rel="alternate" hreflang="x-default" href="{SITE + path_by_lang["nl"]}">'
    og_img = og_image or SITE + "assets/og/og-default.jpg"
    ld = "\n".join(f'<script type="application/ld+json">\n{json.dumps(j, ensure_ascii=False, indent=1)}\n</script>' for j in jsonld)
    return f"""<!DOCTYPE html>
<html lang="{lang}">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<link rel="icon" type="image/svg+xml" href="{up}assets/favicon.svg">
<link rel="icon" type="image/png" sizes="32x32" href="{up}assets/favicon-32.png">
<link rel="apple-touch-icon" href="{up}assets/apple-touch-icon.png">

<title>{e(title)}</title>
<meta name="description" content="{e(desc)}">
<link rel="canonical" href="{canon}">
{alts}
<meta name="robots" content="index, follow">
<meta property="og:type" content="website">
<meta property="og:site_name" content="Verbeemen DS">
<meta property="og:locale" content="{OG_LOCALE[lang]}">
<meta property="og:title" content="{e(title)}">
<meta property="og:description" content="{e(desc)}">
<meta property="og:url" content="{canon}">
<meta property="og:image" content="{og_img}">
<meta property="og:image:alt" content="{e(og_alt)}">
<meta name="twitter:card" content="summary_large_image">
<link rel="stylesheet" href="{up}assets/style.css">
<link rel="stylesheet" href="{up}assets/catalog.css">
<script src="{up}assets/catalog.js" defer></script>
{ld}
</head>
<body>

{header}

<main id="main">
{body}
</main>

{tail}"""


def short(s, n=155):
    s = re.sub(r"\s+", " ", s).strip()
    return s if len(s) <= n else s[: n - 1].rsplit(" ", 1)[0] + "…"


FACET_LABELS = {
    "conn": {"nl": "Aansluiting / draad", "fr": "Raccord / filetage", "en": "Connection / thread"},
    "in": {"nl": "Ingang", "fr": "Entrée", "en": "Inlet"},
    "out": {"nl": "Uitgang", "fr": "Sortie", "en": "Outlet"},
    "pos": {"nl": "Positie ingang", "fr": "Position de l'entrée", "en": "Inlet position"},
    "cable": {"nl": "Slangbreukkabel", "fr": "Câble anti-fouettement", "en": "Safety cable"},
    "range": {"nl": "Drukbereik", "fr": "Plage de pression", "en": "Pressure range"},
    "length": {"nl": "Lengte", "fr": "Longueur", "en": "Length"},
    "system": {"nl": "Systeem", "fr": "Système", "en": "System"},
}
FILTER_UI = {"nl": ("Filter", "Alles tonen", "artikels"), "fr": ("Filtrer", "Tout afficher", "articles"),
             "en": ("Filter", "Show all", "items")}
CONN_PATTERNS = [  # (id, regex on English feature text, label per language)
    ("w218", r"W ?21[.,]8", {"nl": "W21,8", "fr": "W21,8", "en": "W21.8"}),
    ("si217", r"SI ?21[.,]7", {"nl": "SI 21,7", "fr": "SI 21,7", "en": "SI 21.7"}),
    ("w2432", r"W ?24[.,]32", {"nl": "W24,32", "fr": "W24,32", "en": "W24.32"}),
    ("w22", r"W22\b", {"nl": "W22", "fr": "W22", "en": "W22"}),
    ("jg", r"John Guest|\bJG", {"nl": "John Guest", "fr": "John Guest", "en": "John Guest"}),
    ("flare", r"flare", {"nl": "Flare", "fr": "Flare", "en": "Flare"}),
    ("nipple", r"hose nipple|hose barb|hose connection|hose nozzle", {"nl": "Slangpilaar", "fr": "Embout cannelé", "en": "Hose nipple"}),
    ("bicone", r"bicone", {"nl": "Bicone", "fr": "Bicône", "en": "Bicone"}),
    ("npt", r"NPT", {"nl": "NPT", "fr": "NPT", "en": "NPT"}),
    ("bspt", r"BSPT|\bRc", {"nl": "BSPT / Rc", "fr": "BSPT / Rc", "en": "BSPT / Rc"}),
    ("g18", r"G ?1/8", {"nl": 'G1/8"', "fr": 'G1/8"', "en": 'G1/8"'}),
    ("g14", r"(?:G ?|BSP )1/4|(?<![\d/])1/4\"? (?:female|male)", {"nl": 'G1/4"', "fr": 'G1/4"', "en": 'G1/4"'}),
    ("g38", r"G ?3/8|BSP 3/8", {"nl": 'G3/8"', "fr": 'G3/8"', "en": 'G3/8"'}),
    ("g12", r"G ?1/2|BSP 1/2|(?<![\d/])1/2\"? (?:female|male|×)", {"nl": 'G1/2"', "fr": 'G1/2"', "en": 'G1/2"'}),
    ("g58", r"G ?5/8|(?<![\d/])5/8\"? ?(?:male|female)?\b", {"nl": 'G5/8"', "fr": 'G5/8"', "en": 'G5/8"'}),
    ("g34", r"G ?3/4", {"nl": 'G3/4"', "fr": 'G3/4"', "en": 'G3/4"'}),
    ("g1", r"G ?1\"? ?1/2|1\"1/2", {"nl": 'G1 1/2"', "fr": 'G1 1/2"', "en": 'G1 1/2"'}),
    ("nw25", r"NW ?25", {"nl": "NW25", "fr": "NW25", "en": "NW25"}),
    ("m10", r"\bM10\b", {"nl": "M10", "fr": "M10", "en": "M10"}),
]
SYSTEMS = ["Sankey", "Alumasc", "Grundy", "KeyKeg", "UEC"]
CONN_KEYS = {"connection", "thread", "inlet", "outlet", "end_a", "end_b", "size", "includes"}


def en_text(v):
    return v["en"] if isinstance(v, dict) else v


def facets_of(i, cat):
    """facet -> list of (value id, {lang: label}) for one item; only values read from its own data."""
    out = {}
    if cat["gs"] in ("high-pressure-regulators", "low-pressure-regulators"):
        for key, fac in (("inlet", "in"), ("outlet", "out")):
            txt = " | ".join(en_text(v) for k, v in i["feats"] if k == key)
            vals = [(fid, lab) for fid, rx, lab in CONN_PATTERNS if txt and re.search(rx, txt, re.I)]
            if key == "outlet" and re.search(r"ball valve", txt, re.I):
                vals.append(("bv", {"nl": "Kogelkraan", "fr": "Robinet à bille", "en": "Ball valve"}))
            if vals:
                out[fac] = vals
        inl = " ".join(en_text(v) for k, v in i["feats"] if k == "inlet")
        pos = None
        if re.search(r"\bright\b", inl):
            pos = ("right", {"nl": "Zijkant rechts", "fr": "Latérale droite", "en": "Side, right"})
        elif re.search(r"\bleft\b", inl):
            pos = ("left", {"nl": "Zijkant links", "fr": "Latérale gauche", "en": "Side, left"})
        # 'side' without left/right in BC: not filterable until BC says which side
        elif "rear" in inl:
            pos = ("rear", {"nl": "Achteraan", "fr": "Arrière", "en": "Rear"})
        if pos:
            out["pos"] = [pos]
        for k, v in i["feats"]:
            if k == "range":
                out["range"] = [(re.sub(r"\W", "", v), {lg: dec(v, lg) for lg in LANGS})]
        return out
    conn_txt = " | ".join(en_text(v) for k, v in i["feats"] if k in CONN_KEYS) + " | " + i["name"]["en"]
    conn = [(fid, lab) for fid, rx, lab in CONN_PATTERNS if re.search(rx, conn_txt, re.I)]
    if conn:
        out["conn"] = conn
    for k, v in i["feats"]:
        if k == "range":
            out["range"] = [(re.sub(r"\W", "", v), {lg: dec(v, lg) for lg in LANGS})]
        if k == "length" and cat["gs"] == "high-pressure-gas-hoses":
            out["length"] = [(re.sub(r"\W", "", v), {lg: v for lg in LANGS})]
    if cat["gs"] == "high-pressure-gas-hoses":
        has = any(k == "safety" and "cable" in en_text(v) for k, v in i["feats"])
        out["cable"] = [("yes", {"nl": "Met kabel", "fr": "Avec câble", "en": "With cable"}) if has else
                        ("no", {"nl": "Zonder kabel", "fr": "Sans câble", "en": "Without cable"})]
    if cat["gs"] in ("cleaning-equipment", "cleaning-rinsing-accessories"):
        sys_ = [(x.lower(), {lg: x for lg in LANGS}) for x in SYSTEMS if re.search(x, i["name"]["en"] + " " + i.get("bc", ""), re.I)]
        if sys_:
            out["system"] = sys_
    return out


def numkey(label):
    m = re.match(r"[^\d]*(\d+(?:[.,]\d+)?)", label)
    return (0, float(m.group(1).replace(",", "."))) if m else (1, label)


_G_PRIM = ("gids-primaire-secundaire-co2-regelaar.html", {"nl": "Primaire vs. secundaire CO2-regelaar", "fr": "Détendeur CO2 primaire ou secondaire ?", "en": "Primary vs. secondary CO2 regulator"})
_G_FLASK = ("gids-gasflesaansluiting-w218-si217-w2432.html", {"nl": "W21,8, SI 21,7 of W24,32?", "fr": "W21,8, SI 21,7 ou W24,32 ?", "en": "W21.8, SI 21.7 or W24.32?"})
_G_HOSE = ("gids-hogedrukslang-kiezen.html", {"nl": "Een hogedrukslang kiezen", "fr": "Choisir un flexible haute pression", "en": "Choosing a high-pressure hose"})
_G_RINSE = ("gids-spoeladaptor-kiezen.html", {"nl": "Welke spoeladaptor past?", "fr": "Quel adaptateur de rinçage choisir ?", "en": "Which rinse adapter fits?"})
GUIDES_FOR = {"hogedrukregelaars": [_G_PRIM, _G_FLASK], "lagedrukregelaars": [_G_PRIM], "manometers": [_G_PRIM],
              "hogedruk-gasslangen": [_G_HOSE, _G_FLASK], "reinigingsmateriaal": [_G_RINSE]}


def _norm(t):
    return re.sub(r"[^a-z0-9]", "", t.lower())


FULL = {}
# own assemblies (confirmed 14-12): regulators and HP hoses with an A-code
OWN_CATS = {"hogedrukregelaars", "lagedrukregelaars", "hogedruk-gasslangen"}


def main():
    cats = load("categories.json")
    items = load("items.json")
    by_gs = {c["gs"]: c for c in cats}
    for c in cats:
        c["items"] = sorted([i for i in items if i["cat"] == c["gs"]],
                            key=lambda i: (i["top"] if i["top"] is not None else 10**6, i["code"]))
    cats = [c for c in cats if c["items"]]
    hidden = set(load("hide_photos.json")["codes"])
    has_img = lambda i: i["code"] not in hidden and os.path.exists(os.path.join(ROOT, "assets", "products", i["code"] + ".jpg"))
    for c in cats:
        c["items"].sort(key=lambda i: (not has_img(i), i["top"] if i["top"] is not None else 10**6, i["code"]))
    for i in items:  # decimal comma in nl/fr names (21.8 -> 21,8)
        i["name"] = {lg: dec(i["name"][lg], lg) for lg in i["name"]}

    # write in place (no folder delete: avoids iCloud "folder 2" conflict copies); stale files removed at the end
    for lg in LANGS.values():
        for d in ("catalogus", "product"):
            os.makedirs(os.path.join(ROOT, lg + d), exist_ok=True)
    produced = set()

    hub = {lg: LANGS[lg] + "catalogus.html" for lg in LANGS}
    cat_path = lambda c: {lg: f"{LANGS[lg]}catalogus/{c['slug']}.html" for lg in LANGS}
    prod_path = lambda i: {lg: f"{LANGS[lg]}product/{i['code'].lower()}.html" for lg in LANGS}
    written = 0

    def write(path, content):
        nonlocal written
        full = os.path.join(ROOT, path)
        produced.add(os.path.normpath(full))
        written += 1
        if os.path.exists(full):
            with open(full, encoding="utf-8") as f:
                if f.read() == content:
                    return
        with open(full, "w", encoding="utf-8") as f:
            f.write(content)

    def img_tag(i, here, lang, thumb=False):
        if not has_img(i):
            return f'<div class="prod-noimg"><span>{e(i["code"])}</span></div>'
        src = rel(here, f"assets/products/{'thumb/' if thumb else ''}{i['code']}.jpg")
        size = 'width="320" height="320"' if thumb else 'width="800" height="800"'
        return f'<img src="{src}" alt="{e(i["name"][lang])}" {size} loading="{"lazy" if thumb else "eager"}">'

    def card(i, here, lang, data="", top=False):
        # top: card directly under the h1 (no h2 in between), so it gets an h2 styled as h3
        h = ('<h2 class="h3">', "</h2>") if top else ("<h3>", "</h3>")
        return (f'<a class="prod-card" href="{rel(here, prod_path(i)[lang])}"{data}>'
                f'<div class="prod-card-img">{img_tag(i, here, lang, True)}</div>'
                f'<span class="prod-code">{e(i["code"])}</span>{h[0]}{e(i["name"][lang])}{h[1]}</a>')

    def crumbs(here, lang, trail):
        u = UI[lang]
        parts = [f'<a href="{rel(here, LANGS[lang] + "index.html")}">{u["home"]}</a>']
        for label, target in trail:
            parts.append(f'<a href="{rel(here, target)}">{e(label)}</a>' if target else e(label))
        return '<div class="breadcrumb"><div class="wrap">' + '<span class="sep" aria-hidden="true">/</span>'.join(parts) + "</div></div>"

    def crumbs_ld(lang, trail):
        u = UI[lang]
        lst = [(u["home"], SITE + LANGS[lang])] + [(l, SITE + t) for l, t in trail]
        return {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": n + 1, "name": l, "item": t} for n, (l, t) in enumerate(lst)]}

    for lang in LANGS:
        u = UI[lang]
        # ---- hub ----
        here = hub[lang]
        tiles = []
        for c in cats:
            first = next((i for i in c["items"] if i["code"] == c.get("cover") and has_img(i)), None) or \
                next((i for i in c["items"] if has_img(i)), c["items"][0])
            n = len(c["items"])
            tiles.append(f'<a class="prod-card cat-card" href="{rel(here, cat_path(c)[lang])}">'
                         f'<div class="prod-card-img">{img_tag(first, here, lang, True)}</div>'
                         f'<span class="prod-code">{n} {u["items"] if n != 1 else u["item"]}</span><h2 class="h3">{e(c["name"][lang])}</h2></a>')
        cat_name = {c["gs"]: c["name"][lang] for c in cats}
        index = []
        for i in items:
            feats = " ".join((v[lang] if isinstance(v, dict) else v) for k, v in i["feats"])
            index.append([i["code"], i["name"][lang], cat_name.get(i["cat"], ""),
                          rel(here, prod_path(i)[lang]),
                          rel(here, f"assets/products/thumb/{i['code']}.jpg") if has_img(i) else "",
                          dec(feats, lang) + " " + i.get("bc", "")])
        index_json = json.dumps(index, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
        body = f"""{crumbs(here, lang, [(u["catalog"], None)])}

<section class="hero cat-hero">
  <div class="wrap">
    <div>
      <span class="eyebrow">{u["catalog"]}</span>
      <h1>{u["catalog_title"]}</h1>
      <p class="lede">{u["catalog_lede"]}</p>
      <form class="cat-search" role="search" action="" onsubmit="return false">
        <label for="cat-q" class="sr-only">{u["search_label"]}</label>
        <input id="cat-q" name="q" type="search" autocomplete="off" placeholder="{e(u["search_ph"])}" aria-label="{e(u["search_label"])}">
      </form>
    </div>
  </div>
</section>

<section class="section on-blueprint" id="zoekresultaten" hidden>
  <div class="wrap">
    <p class="f-count" id="cat-q-count" aria-live="polite"></p>
    <div class="prod-grid" id="cat-q-results"></div>
    <p class="cat-q-none" id="cat-q-none" hidden>{u["search_none"]} <a href="{rel(here, LANGS[lang] + 'offerte-aanvragen.html')}">{u["search_none_link"]}</a>.</p>
  </div>
</section>

<section class="section on-blueprint" id="categorieen">
  <div class="wrap">
    <div class="prod-grid">
      {"".join(tiles)}
    </div>
  </div>
</section>
<script type="application/json" id="cat-index" data-count="{e(u["search_count"])}" data-code="{u["code"]}">{index_json}</script>"""
        ld = [crumbs_ld(lang, [(u["catalog"], hub[lang])]),
              {"@context": "https://schema.org", "@type": "CollectionPage", "name": u["catalog_title"], "url": SITE + hub[lang],
               "hasPart": [{"@type": "CollectionPage", "name": c["name"][lang], "url": SITE + cat_path(c)[lang]} for c in cats]}]
        write(here, page(lang, hub, f'{u["catalog_title"]} | Verbeemen DS', u["hub_meta"], body, ld))

        # ---- categories ----
        for c in cats:
            cp = cat_path(c)
            here = cp[lang]
            fx = {i["code"]: facets_of(i, c) for i in c["items"]}
            def dcard(i, top=False):
                vals = " ".join(f"{f}:{vid}" for f, lst in fx[i["code"]].items() for vid, _ in lst)
                return card(i, here, lang, f' data-f="{vals}"' if vals else "", top)
            filt = ""
            if len(c["items"]) >= 6:
                groups = []
                for f in ("system", "pos", "in", "out", "conn", "cable", "range", "length"):
                    seen = {}
                    for i in c["items"]:
                        for vid, lab in fx[i["code"]].get(f, []):
                            seen.setdefault(vid, [lab, 0])[1] += 1
                    if len(seen) >= 2:
                        opts = sorted(seen.items(), key=lambda kv: numkey(kv[1][0][lang]) if f in ("range", "length") else (-kv[1][1], kv[1][0][lang]))
                        btns = "".join(f'<button type="button" class="f-opt" data-v="{f}:{vid}" aria-pressed="false">{e(lab[lang])} <span>{n}</span></button>'
                                       for vid, (lab, n) in opts)
                        groups.append(f'<div class="f-group"><span class="f-label">{FACET_LABELS[f][lang]}</span><div class="f-opts">{btns}</div></div>')
                if groups:
                    fu = FILTER_UI[lang]
                    filt = (f'<div class="cat-filter" data-label-items="{fu[2]}">{"".join(groups)}'
                            f'<div class="f-foot"><span class="f-count">{len(c["items"])} {fu[2]}</span>'
                            f'<button type="button" class="f-reset" hidden>{fu[1]}</button></div></div>')
            if c["gs"] == "high-pressure-gas-hoses":
                def conn_of(i):
                    v = next((v for k, v in i["feats"] if k == "end_a"), {"en": ""})["en"]
                    return next((p for p in ("W21.8", "SI 21.7", "W24.32") if v.startswith(p)), "other")
                other = {"nl": "Overige aansluitingen", "fr": "Autres raccords", "en": "Other connections"}[lang]
                parts = []
                for key in ("W21.8", "SI 21.7", "W24.32", "other"):
                    grp = [i for i in c["items"] if conn_of(i) == key]
                    if grp:
                        title = other if key == "other" else (key if lang == "en" else key.replace(".", ","))
                        parts.append(f'<div class="cat-block"><h2 class="cat-sub">{e(title)} <span>{len(grp)}</span></h2><div class="prod-grid">' + "".join(dcard(i) for i in grp) + "</div></div>")
                cards = None
                grid_html = "\n".join(parts)
            else:
                cards = "".join(dcard(i, True) for i in c["items"])
                grid_html = f'<div class="prod-grid">{cards}</div>'
            group = ""
            if c.get("group"):
                g = c["group"]
                group = (f'<p class="mt-0"><a class="card-link" href="{rel(here, LANGS[lang] + g + ".html")}">'
                         f'{u["more_group"].format(g=GROUP_NAMES[g][lang])} →</a></p>')
            body = f"""{crumbs(here, lang, [(u["catalog"], hub[lang]), (c["name"][lang], None)])}

<section class="hero cat-hero">
  <div class="wrap">
    <div>
      <span class="eyebrow">{u["catalog"]}</span>
      <h1>{e(c["name"][lang])}</h1>
      <p class="lede">{e(dec(c["intro"][lang], lang))}</p>
      {group}
      <form class="cat-search cat-search-sm" role="search" action="{rel(here, hub[lang])}" method="get">
        <input name="q" type="search" placeholder="{e(u["search_ph"])}" aria-label="{e(u["search_label"])}">
        <button type="submit" class="btn btn-primary">{u["search_btn"]}</button>
      </form>
    </div>
  </div>
</section>

<section class="section on-blueprint">
  <div class="wrap">
    {filt}
    {grid_html}
    <p class="cat-back"><a href="{rel(here, hub[lang])}">← {u["all_cats"]}</a></p>
  </div>
</section>"""
            ld = [crumbs_ld(lang, [(u["catalog"], hub[lang]), (c["name"][lang], cp[lang])]),
                  {"@context": "https://schema.org", "@type": "ItemList", "name": c["name"][lang], "numberOfItems": len(c["items"]),
                   "itemListElement": [{"@type": "ListItem", "position": n + 1, "url": SITE + prod_path(i)[lang], "name": i["name"][lang]}
                                       for n, i in enumerate(c["items"])]}]
            desc = short(u["cat_meta"].format(cat=c["name"][lang], n=len(c["items"]), intro=dec(c["intro"][lang], lang)))
            write(here, page(lang, cp, f'{c["name"][lang]} | Verbeemen DS', desc, body, ld))

            # ---- products ----
            full = FULL
            for i in c["items"]:
                pp = prod_path(i)
                here = pp[lang]
                name = i["name"][lang]
                rows = [f'<div class="kv-row"><dt>{u["code"]}</dt><dd>{e(i["code"])}</dd></div>']
                feat_txt = []
                for k, v in i["feats"]:
                    val = tr(v, lang, k)
                    rows.append(f'<div class="kv-row"><dt>{LABELS[k][LI[lang]]}</dt><dd>{e(val)}</dd></div>')
                    if k != "type":
                        feat_txt.append(val)
                related = [x for x in c["items"] if x is not i][:6]
                rel_html = ""
                if related:
                    rel_html = f"""
<section class="section on-blueprint">
  <div class="wrap">
    <div class="section-head"><span class="eyebrow">{e(c["name"][lang])}</span><h2>{u["related"]}</h2></div>
    <div class="prod-grid">
      {"".join(card(x, here, lang) for x in related)}
    </div>
    <p class="cat-back"><a href="{rel(here, cp[lang])}">{u["see_cat"]}: {e(c["name"][lang])} →</a></p>
  </div>
</section>"""
                quote = rel(here, LANGS[lang] + "offerte-aanvragen.html")
                gl = GUIDES_FOR.get(c["slug"], [])
                guide_html = ("\n      <p class=\"prod-guides\"><span>" + u["more_info"] + ":</span> " + " · ".join(
                    f'<a href="{rel(here, LANGS[lang] + f)}">{e(t[lang])} →</a>' for f, t in gl) + "</p>") if gl else ""
                colon = " : " if lang == "fr" else ": "
                spec_txt = [f'{LABELS[k][LI[lang]].lower()}{colon}{tr(v, lang, k)}' for k, v in i["feats"]
                            if k != "type" and _norm(tr(v, lang, k)) not in _norm(name)]
                body = f"""{crumbs(here, lang, [(u["catalog"], hub[lang]), (c["name"][lang], cp[lang]), (i["code"], None)])}

<section class="section prod-main">
  <div class="wrap prod-layout">
    <div class="prod-photo">{img_tag(i, here, lang)}</div>
    <div class="prod-info">
      <a class="eyebrow" href="{rel(here, cp[lang])}">{e(c["name"][lang])}</a>
      <h1>{e(name)}</h1>
      <p class="prod-code-lg">{u["code"]}: <strong>{e(i["code"])}</strong></p>
      <dl class="kv-list prod-specs">
        {"".join(rows[1:])}
      </dl>
      <div class="hero-actions">
        <a href="{quote}" class="btn btn-primary">{u["quote"]}</a>
        <a href="{rel(here, cp[lang])}" class="btn btn-ghost">{u["see_cat"]}</a>
      </div>
      <p class="prod-note">{u["callout_p"].format(code=e(i["code"]))}</p>
      <p class="prod-about">{e(u["prod_about"].format(name=name, code=i["code"], cat=c["name"][lang], intro=dec(c["intro"][lang], lang)))}</p>{guide_html}
    </div>
  </div>
</section>
{rel_html}"""
                img_url = SITE + f"assets/products/{i['code']}.jpg" if has_img(i) else None
                prod = {"@context": "https://schema.org", "@type": "Product", "name": name, "sku": i["code"], "mpn": i["code"],
                        "category": c["name"][lang], "url": SITE + here,
                        "@id": SITE + here + "#product",
                        "description": short(name + ". " + "; ".join(f'{LABELS[k][LI[lang]]}{colon}{tr(v, lang, k)}' for k, v in i["feats"]) + ". " + dec(c["intro"][lang], lang), 500)}
                if gl:
                    prod["subjectOf"] = [{"@type": "TechArticle", "name": t[lang], "url": SITE + LANGS[lang] + f} for f, t in gl]
                if img_url:
                    prod["image"] = [img_url]
                brand = next((v for k, v in i["feats"] if k == "brand"), None)
                if brand:
                    prod["brand"] = {"@type": "Brand", "name": tr(brand, lang, "brand")}
                elif c["slug"] in OWN_CATS and re.match(r"^\d{3}A", i["code"]):
                    prod["brand"] = {"@type": "Brand", "name": "Verbeemen DS"}
                    prod["manufacturer"] = {"@type": "Organization", "@id": SITE + "#organization", "name": "Verbeemen DS", "url": SITE}
                prod["additionalProperty"] = [{"@type": "PropertyValue", "name": LABELS[k][LI[lang]], "value": tr(v, lang, k)}
                                              for k, v in i["feats"]]
                ld = [crumbs_ld(lang, [(u["catalog"], hub[lang]), (c["name"][lang], cp[lang]), (name, pp[lang])]), prod]
                title = f'{name} | {i["code"]} | Verbeemen DS'
                if len(title) > 68:
                    title = f'{name} | {i["code"]}'
                extra = "; ".join(spec_txt)
                desc = f'{name} ({i["code"]}). ' + (extra[0].upper() + extra[1:] + ". " if extra else "")
                desc = short(desc + u["desc_tail"], 160) if len(desc + u["desc_tail"]) <= 160 else short(desc, 160)
                if lang == "en":
                    full.setdefault(c["slug"], []).append(f'- [{i["code"]}]({SITE + here}): {name}' + (f' ({"; ".join(f"{LABELS[k][LI[lang]]}: {tr(v, lang, k)}" for k, v in i["feats"] if k != "type")})' if len(i["feats"]) > 1 else ""))
                write(here, page(lang, pp, title, desc, body, ld, img_url, name))
    # ---- "popular items" block on the hand-written product group pages ----
    for g in GROUP_NAMES:
        pool = sorted([i for c in cats if c.get("group") == g for i in c["items"] if i["top"] is not None], key=lambda i: (not has_img(i), i["top"]))[:8]
        for lang in LANGS:
            u = UI[lang]
            here = LANGS[lang] + g + ".html"
            fpath = os.path.join(ROOT, here)
            if not os.path.exists(fpath) or not pool:
                continue
            src = open(fpath, encoding="utf-8").read()
            gcats = [c for c in cats if c.get("group") == g]
            chips = "".join(f'<a class="cat-chip" href="{rel(here, cat_path(c)[lang])}">{e(c["name"][lang])} <span>{len(c["items"])}</span></a>' for c in gcats)
            block = f"""<!-- catalog:start (generated by tools/build_catalog.py) -->
<section class="section on-blueprint" id="producten">
  <div class="wrap">
    <div class="section-head"><span class="eyebrow">{u["catalog"]}</span><h2>{u["popular_h"]}</h2></div>
    <div class="cat-chips">{chips}</div>
    <div class="prod-grid">
      {"".join(card(i, here, lang) for i in pool)}
    </div>
    <p class="cat-back"><a href="{rel(here, hub[lang])}">{u["popular_all"]} →</a></p>
  </div>
</section>
<!-- catalog:end -->"""
            src = re.sub(r"\n*<!-- catalog:start.*?<!-- catalog:end -->\n*", "\n\n", src, flags=re.S)
            hero = src.index('<section class="hero"')
            k = src.index("</section>", hero) + len("</section>")
            src = src[:k] + "\n\n" + block + src[k:]
            css = f'<link rel="stylesheet" href="{rel(here, "assets/catalog.css")}">'
            if css not in src:
                src = src.replace('assets/style.css">', 'assets/style.css">\n' + css, 1)
            src = src.replace('href="#specs" class="btn btn-ghost"', 'href="#producten" class="btn btn-ghost"')
            src = re.sub(r'(href="#producten" class="btn btn-ghost">)[^<]*<', lambda m: m.group(1) + u["view_products"] + "<", src)
            with open(fpath, "w", encoding="utf-8") as f:
                f.write(src)
            written += 1
    lines = ["# Verbeemen DS", "",
             "> Belgian B2B manufacturer and assembler of CO2/N2 pressure regulators, high-pressure gas hoses, rinse/cleaning couplings and couplings for beer and beverage dispense (Heist-op-den-Berg, Belgium). Pages are available in Dutch (root), French (/fr/) and English (/en/).",
             "", "## Product groups"]
    for g in GROUP_NAMES:
        lines.append(f"- [{GROUP_NAMES[g]['en']}]({SITE}en/{g}.html)")
    lines += ["", f"## Product catalogue ({len(items)} items)", f"- [Catalogue overview]({SITE}en/catalogus.html)"]
    for c in cats:
        lines.append(f"- [{c['name']['en']}]({SITE}en/catalogus/{c['slug']}.html): {len(c['items'])} items. {c['intro']['en']}")
    lines += ["", "## Contact", f"- [Request a quote]({SITE}en/offerte-aanvragen.html)", ""]
    for lg in LANGS.values():
        for d in ("catalogus", "product"):
            folder = os.path.join(ROOT, lg + d)
            for fn in os.listdir(folder):
                fp = os.path.normpath(os.path.join(folder, fn))
                if fn.endswith(".html") and fp not in produced:
                    os.remove(fp)
    lines.insert(lines.index("## Contact") - 1, f"- [Full item list with specifications]({SITE}llms-full.txt)")
    with open(os.path.join(ROOT, "llms.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    fl = ["# Verbeemen DS – full product catalogue", "",
          f"> All {len(items)} catalogue items of Verbeemen DS (Heist-op-den-Berg, Belgium) with item number, English name and specifications. Each item also has a Dutch page (/product/) and a French page (/fr/product/). Prices and lead times on request: {SITE}en/offerte-aanvragen.html", ""]
    for c in cats:
        if c["slug"] in FULL:
            fl += [f"## {c['name']['en']}", c["intro"]["en"], ""] + FULL[c["slug"]] + [""]
    with open(os.path.join(ROOT, "llms-full.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(fl))
    print(f"catalogue: {written} pages, {len(cats)} categories, {len(items)} items")


if __name__ == "__main__":
    main()
