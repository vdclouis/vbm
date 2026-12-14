#!/usr/bin/env python3
"""Build the knowledge base, technical guides and applications page (nl root, fr/, en/).

Content lives in tools/guides_content.py. Header/footer are taken from the existing
kennisbank.html / toepassingen.html of each language, so the site chrome stays in one place.
Run after build_catalog.py (product cards and llms.txt) and before build_sitemap.py.
"""
import json, os, re, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_catalog import ROOT, SITE, LANGS, dec, e  # noqa: E402
from guides_content import GUIDES, EXISTING_GUIDES, KB, GLOSSARY, APPS, ABOUT  # noqa: E402

HOME = {"nl": "Home", "fr": "Accueil", "en": "Home"}
IN_LANG = {"nl": "nl-BE", "fr": "fr-BE", "en": "en-GB"}
TODAY = "2026-12-14"


def read(path):
    with open(os.path.join(ROOT, path), encoding="utf-8") as f:
        return f.read()


def write(path, content):
    full = os.path.join(ROOT, path)
    if os.path.exists(full) and read(path) == content:
        return
    with open(full, "w", encoding="utf-8") as f:
        f.write(content)


def ld(obj):
    return '<script type="application/ld+json">\n' + json.dumps(obj, ensure_ascii=False, indent=2) + "\n</script>\n"


def page(tpl_file, lang, fname, title, desc, og_type, body, lds, og_image=None, catalog_css=False):
    """Rebuild one page from a template page of the same language."""
    tpl = read(LANGS[lang] + tpl_file)
    head, rest = tpl.split("</head>", 1)
    url = SITE + LANGS[lang] + fname
    full_title = f"{title} | Verbeemen DS"
    head = re.sub(r"<title>.*?</title>", f"<title>{e(full_title)}</title>", head, flags=re.S)
    head = re.sub(r'(<meta name="description" content=")[^"]*', lambda m: m.group(1) + e(desc), head)
    head = re.sub(r'(<link rel="canonical" href=")[^"]*', lambda m: m.group(1) + url, head)
    for lg in LANGS:
        head = re.sub(rf'(hreflang="{lg}" href=")[^"]*', lambda m, lg=lg: m.group(1) + SITE + LANGS[lg] + fname, head)
    head = re.sub(r'(hreflang="x-default" href=")[^"]*', lambda m: m.group(1) + SITE + fname, head)
    head = re.sub(r'(<meta property="og:title" content=")[^"]*', lambda m: m.group(1) + e(full_title), head)
    head = re.sub(r'(<meta property="og:description" content=")[^"]*', lambda m: m.group(1) + e(desc), head)
    head = re.sub(r'(<meta property="og:url" content=")[^"]*', lambda m: m.group(1) + url, head)
    head = re.sub(r'(<meta property="og:type" content=")[^"]*', lambda m: m.group(1) + og_type, head)
    if og_image:
        head = re.sub(r'(<meta property="og:image" content=")[^"]*', lambda m: m.group(1) + SITE + "assets/og/" + og_image, head)
    head = re.sub(r'<script type="application/ld\+json">.*?</script>\n?', "", head, flags=re.S)
    up = "../" if LANGS[lang] else ""
    if catalog_css and "catalog.css" not in head:
        head = head.replace('assets/style.css">', f'assets/style.css">\n<link rel="stylesheet" href="{up}assets/catalog.css">', 1)
    head = head.rstrip() + "\n" + "".join(ld(x) for x in lds)

    top, tail = rest.split("</header>", 1)
    footer = tail[tail.index('<footer class="site-footer">'):]
    # language switch points to this page
    top = re.sub(r'(<div class="lang-switch">.*?</div>)',
                 lambda m: re.sub(r'href="((?:\.\./)?(?:fr/|en/)?)[^"/]+\.html"', rf'href="\g<1>{fname}"', m.group(1)),
                 top, flags=re.S)
    # active state in the main nav follows the page being built
    def _nav(m):
        nav = re.sub(r'(<a href="[^"]+") class="active">', r"\1>", m.group(0))
        return re.sub(rf'(<a href="{re.escape("kennisbank.html" if fname.startswith("gids-") else fname)}")>', r'\1 class="active">', nav, count=1)
    top = re.sub(r'<nav\b.*?</nav>', _nav, top, count=1, flags=re.S)
    if catalog_css and "catalog.js" not in footer:
        footer = footer.replace("</body>", f'<script src="{up}assets/catalog.js" defer></script>\n</body>', 1)
    return head + "\n</head>" + top + "</header>\n\n<main id=\"main\">\n" + body + "\n</main>\n\n" + footer


def crumbs(lang, trail):
    parts = [f'<a href="./">{HOME[lang]}</a>']
    for label, href in trail[:-1]:
        parts.append(f'<a href="{href}">{e(label)}</a>')
    parts.append(e(trail[-1][0]))
    return '<div class="breadcrumb"><div class="wrap">' + '<span class="sep" aria-hidden="true">/</span>'.join(parts) + "</div></div>\n"


def crumbs_ld(lang, trail):
    items = [{"@type": "ListItem", "position": 1, "name": HOME[lang], "item": SITE + LANGS[lang]}]
    for n, (label, href) in enumerate(trail, 2):
        items.append({"@type": "ListItem", "position": n, "name": label, "item": SITE + LANGS[lang] + href})
    return {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": items}


def render_blocks(blocks, lang, ctx):
    out = []
    for kind, val in blocks:
        if kind == "h2":
            out.append(f"<h2>{e(val)}</h2>")
        elif kind == "p":
            out.append(f"<p>{val.format(**ctx)}</p>")
        elif kind == "ul":
            out.append('<ul class="guide-list">' + "".join(f"<li>{x}</li>" for x in val) + "</ul>")
        elif kind == "links":
            out.append('<ul class="guide-links">' + "".join(f'<li><a href="{h}">{e(t)} →</a></li>' for t, h in val) + "</ul>")
    return "\n    ".join(out)


def main():
    items = json.load(open(os.path.join(ROOT, "tools/catalog/items.json"), encoding="utf-8"))
    cats = json.load(open(os.path.join(ROOT, "tools/catalog/categories.json"), encoding="utf-8"))
    hidden = set(json.load(open(os.path.join(ROOT, "tools/catalog/hide_photos.json"), encoding="utf-8"))["codes"])
    cat_by = {c["gs"]: c for c in cats}
    has_img = lambda i: i["code"] not in hidden and os.path.exists(os.path.join(ROOT, "assets/products", i["code"] + ".jpg"))
    lengths = sorted(int(re.sub(r"\D", "", v)) for i in items if i["cat"] == "high-pressure-gas-hoses"
                     for k, v in i["feats"] if k == "length")
    ctx = {"len_min": lengths[0], "len_max": lengths[-1]}
    all_guides = EXISTING_GUIDES + GUIDES
    n = 0

    for lang in LANGS:
        up = "../" if LANGS[lang] else ""
        kb_trail = (KB["crumb"][lang], "kennisbank.html")

        # ---- guides
        for g in GUIDES:
            title = g["title"][lang]
            trail = [kb_trail, (g["short"][lang], g["file"])]
            body = f"""{crumbs(lang, trail)}
<article>
<section class="section">
  <div class="wrap guide" style="max-width:760px;">
    <span class="eyebrow">{KB["guide_eyebrow"][lang]} · {e(g["topic"][lang])}</span>
    <h1>{e(title)}</h1>
    <p class="lede">{g["lede"][lang]}</p>
    {render_blocks(g["body"][lang], lang, ctx)}
    <p class="guide-doubt">{KB["doubt"][lang]}</p>
    <p><a href="kennisbank.html" class="guide-back">{KB["back"][lang]}</a></p>
  </div>
</section>
</article>
"""
            art = {"@context": "https://schema.org", "@type": "TechArticle", "headline": title,
                   "description": g["desc"][lang], "inLanguage": IN_LANG[lang],
                   "url": SITE + LANGS[lang] + g["file"], "mainEntityOfPage": SITE + LANGS[lang] + g["file"],
                   "image": SITE + "assets/og/" + g["og"], "datePublished": TODAY, "dateModified": TODAY,
                   "about": g["about"],
                   "author": {"@type": "Organization", "name": "Verbeemen DS", "url": SITE},
                   "publisher": {"@type": "Organization", "name": "Verbeemen DS", "url": SITE,
                                 "logo": {"@type": "ImageObject", "url": SITE + "assets/logo.png"}}}
            write(LANGS[lang] + g["file"], page("kennisbank.html", lang, g["file"], title, g["desc"][lang],
                                                "article", body, [crumbs_ld(lang, trail), art], og_image=g["og"]))
            n += 1

        # ---- knowledge base
        cards = "".join(f"""
      <a class="res-card guide-card" href="{g['file']}">
        <span class="eyebrow">{KB['guide_eyebrow'][lang]} · {e(g['topic'][lang])}</span>
        <h2 class="h3">{e(g['short'][lang])}</h2>
        <p>{e(g['teaser'][lang])}</p>
        <span class="card-link">{KB['read'][lang]}</span>
      </a>""" for g in all_guides)
        rows = "".join(
            f'\n      <div class="kv-row" id="term-{re.sub(r"[^a-z0-9]+", "-", t.lower()).strip("-")}"><dt>{e(t)}</dt>'
            f'<dd>{e(d)}{f" <a href={chr(34)}{l}{chr(34)}>→</a>" if l else ""}</dd></div>'
            for t, d, l in GLOSSARY[lang])
        body = f"""{crumbs(lang, [kb_trail])}
<section class="hero cat-hero" style="grid-template-columns:1fr;">
  <div class="wrap" style="display:block;">
    <span class="eyebrow">{KB['crumb'][lang]}</span>
    <h1>{e(KB['h1'][lang])}</h1>
    <p class="lede">{e(KB['lede'][lang])}</p>
  </div>
</section>

<section class="section on-blueprint">
  <div class="wrap">
    <span class="eyebrow">{KB['guides_h'][lang]}</span>
    <div class="grid-2 guide-grid">{cards}
    </div>
  </div>
</section>

<section class="section" id="begrippenlijst">
  <div class="wrap" style="max-width:860px;">
    <span class="eyebrow">{KB['gloss_eyebrow'][lang]}</span>
    <h2>{e(KB['gloss_h'][lang])}</h2>
    <dl class="kv-list glossary">{rows}
    </dl>
  </div>
</section>

<section class="section tight">
  <div class="wrap">
    <div class="callout">
      <div>
        <span class="eyebrow">{KB['cta_eyebrow'][lang]}</span>
        <h2 class="mt-0">{e(KB['cta_h'][lang])}</h2>
        <p>{e(KB['cta_p'][lang])}</p>
      </div>
      <a href="offerte-aanvragen.html" class="btn btn-primary">{KB['cta_btn'][lang]}</a>
    </div>
  </div>
</section>
"""
        terms = {"@context": "https://schema.org", "@type": "DefinedTermSet", "name": KB["gloss_h"][lang],
                 "inLanguage": IN_LANG[lang], "url": SITE + LANGS[lang] + "kennisbank.html#begrippenlijst",
                 "hasDefinedTerm": [{"@type": "DefinedTerm", "name": t, "description": d} for t, d, _ in GLOSSARY[lang]]}
        glist = {"@context": "https://schema.org", "@type": "ItemList", "name": KB["guides_h"][lang],
                 "itemListElement": [{"@type": "ListItem", "position": k, "url": SITE + LANGS[lang] + g["file"],
                                      "name": g["short"][lang]} for k, g in enumerate(all_guides, 1)]}
        write(LANGS[lang] + "kennisbank.html", page("kennisbank.html", lang, "kennisbank.html", KB["title"][lang],
                                                    KB["desc"][lang], "website", body,
                                                    [crumbs_ld(lang, [kb_trail]), glist, terms]))
        n += 1

        # ---- applications
        def card(i):
            name = dec(i["name"][lang], lang)
            img = (f'<img src="{up}assets/products/thumb/{i["code"]}.jpg" alt="{e(name)}" width="320" height="320" loading="lazy">'
                   if has_img(i) else f'<div class="prod-noimg"><span>{e(i["code"])}</span></div>')
            return (f'<a class="prod-card" href="product/{i["code"].lower()}.html"><div class="prod-card-img">{img}</div>'
                    f'<span class="prod-code">{e(i["code"])}</span><h3>{e(name)}</h3></a>')

        sections, used = [], set()
        for k, a in enumerate(APPS["audiences"]):
            acats = [cat_by[g] for g in a["cats"]]
            chips = "".join(f'<a class="cat-chip" href="catalogus/{c["slug"]}.html">{e(c["name"][lang])}</a>' for c in acats)
            # best sellers with a photo, one per category in turn
            pools = [sorted([i for i in items if i["cat"] == g and i["top"] and has_img(i) and i["code"] not in used],
                            key=lambda i: i["top"]) for g in a["cats"]]
            picks = []
            while len(picks) < 4 and any(pools):
                for p in pools:
                    if p and len(picks) < 4:
                        picks.append(p.pop(0))
            used.update(i["code"] for i in picks)
            guide = next(g for g in all_guides if g["file"] == a["guide"])
            bg = " on-blueprint" if k % 2 == 0 else ""
            sections.append(f"""
<section class="section{bg}" id="{a['id']}">
  <div class="wrap">
    <span class="eyebrow">{e(a['eyebrow'][lang])}</span>
    <h2>{e(a['h2'][lang])}</h2>
    <p class="app-intro">{e(a['p'][lang])}</p>
    <div class="cat-chips">{chips}</div>
    <p class="app-pop">{APPS['popular'][lang]}</p>
    <div class="prod-grid">{"".join(card(i) for i in picks)}</div>
    <p class="cat-back"><a href="{guide['file']}">{APPS['guide_link'][lang]}{e(guide['short'][lang])} →</a></p>
  </div>
</section>""")
        nav = "".join(f'<a class="cat-chip" href="#{a["id"]}">{e(a["eyebrow"][lang])}</a>' for a in APPS["audiences"] + [APPS["custom"]])
        body = f"""{crumbs(lang, [(APPS['crumb'][lang], 'toepassingen.html')])}
<section class="hero cat-hero" style="grid-template-columns:1fr;">
  <div class="wrap" style="display:block;">
    <span class="eyebrow">{APPS['crumb'][lang]}</span>
    <h1>{e(APPS['h1'][lang])}</h1>
    <p class="lede">{e(APPS['lede'][lang])}</p>
    <div class="cat-chips hero-chips">{nav}</div>
  </div>
</section>
{"".join(sections)}

<section class="section{' on-blueprint' if len(APPS['audiences']) % 2 == 0 else ''}" id="{APPS['custom']['id']}">
  <div class="wrap">
    <span class="eyebrow">{e(APPS['custom']['eyebrow'][lang])}</span>
    <h2>{e(APPS['custom']['h2'][lang])}</h2>
    <p class="app-intro">{e(APPS['custom']['p'][lang])}</p>
    <ul class="guide-list app-list">{"".join(f"<li>{e(b)}</li>" for b in APPS['custom']['bullets'][lang])}</ul>
    <p style="margin-top:20px;"><a href="offerte-aanvragen.html" class="btn btn-primary">{e(APPS['custom']['btn'][lang])}</a></p>
  </div>
</section>

<section class="section tight">
  <div class="wrap">
    <div class="callout">
      <div>
        <h2 class="mt-0">{e(APPS['cta_h'][lang])}</h2>
        <p>{e(APPS['cta_p'][lang])}</p>
      </div>
      <a href="offerte-aanvragen.html" class="btn btn-primary">{APPS['cta_btn'][lang]}</a>
    </div>
  </div>
</section>
"""
        webpage = {"@context": "https://schema.org", "@type": "CollectionPage", "name": APPS["title"][lang],
                   "description": APPS["desc"][lang], "inLanguage": IN_LANG[lang],
                   "url": SITE + LANGS[lang] + "toepassingen.html",
                   "audience": [{"@type": "BusinessAudience", "audienceType": a["eyebrow"][lang]} for a in APPS["audiences"] + [APPS["custom"]]]}
        write(LANGS[lang] + "toepassingen.html", page("toepassingen.html", lang, "toepassingen.html", APPS["title"][lang],
                                                      APPS["desc"][lang], "website", body,
                                                      [crumbs_ld(lang, [(APPS["crumb"][lang], "toepassingen.html")]), webpage],
                                                      catalog_css=True))
        n += 1

        # ---- about us
        A = ABOUT
        blocks = []
        for h, ps in A["sections"][lang]:
            if ps is None:
                blocks.append(f"<h2>{e(h)}</h2>\n    <dl class=\"kv-list about-how\">" + "".join(
                    f'<div class="kv-row"><dt>{e(t)}</dt><dd>{e(d)}</dd></div>' for t, d in A["how"][lang]) + "</dl>")
            else:
                blocks.append(f"<h2>{e(h)}</h2>\n    " + "".join(f"<p>{x}</p>" for x in ps))
        facts = "".join(f'<div class="kv-row"><dt>{e(t)}</dt><dd>{e(d)}</dd></div>' for t, d in A["facts"][lang])
        body = f"""{crumbs(lang, [(A['crumb'][lang], A['file'])])}
<section class="section">
  <div class="wrap guide about" style="max-width:860px;">
    <span class="eyebrow">{e(A['crumb'][lang])}</span>
    <h1>{e(A['h1'][lang])}</h1>
    <p class="lede">{e(A['lede'][lang])}</p>
    <figure class="about-photo"><img src="{up}assets/photos/atelier-heist-op-den-berg.jpg" alt="{e(A['photo_alt'][lang])}" width="1600" height="1200" loading="lazy"><figcaption>{e(A['photo_alt'][lang])}</figcaption></figure>
    {"\n    ".join(blocks)}
    <h2>{e(A['facts_h'][lang])}</h2>
    <dl class="kv-list about-facts">{facts}</dl>
  </div>
</section>

<section class="section tight">
  <div class="wrap">
    <div class="callout">
      <div>
        <h2 class="mt-0">{e(A['cta_h'][lang])}</h2>
        <p>{e(A['cta_p'][lang])}</p>
      </div>
      <a href="offerte-aanvragen.html" class="btn btn-primary">{A['cta_btn'][lang]}</a>
    </div>
  </div>
</section>
"""
        about = {"@context": "https://schema.org", "@type": "AboutPage", "name": A["title"][lang], "description": A["desc"][lang],
                 "inLanguage": IN_LANG[lang], "url": SITE + LANGS[lang] + A["file"],
                 "mainEntity": {"@id": SITE + "#organization"}}
        write(LANGS[lang] + A["file"], page("kennisbank.html", lang, A["file"], A["title"][lang], A["desc"][lang],
                                            "website", body, [crumbs_ld(lang, [(A["crumb"][lang], A["file"])]), about]))
        n += 1

    # ---- llms.txt: add the guides (build_catalog.py rewrites the file, so append each run)
    p = os.path.join(ROOT, "llms.txt")
    txt = read("llms.txt")
    txt = txt.split("\n## Technical guides")[0].rstrip() + "\n\n## Technical guides\n" + "".join(
        f"- [{g['title']['en'] if 'title' in g else g['short']['en']}]({SITE}en/{g['file']}): {g['teaser']['en']}\n"
        for g in all_guides) + f"- [Glossary]({SITE}en/kennisbank.html#begrippenlijst)\n" + (
        f"\n## About\n- [About Verbeemen DS]({SITE}en/over-ons.html): {ABOUT['desc']['en']} Owned since 2022 by Van de Calseyde (vandecalseyde.be).\n")
    with open(p, "w", encoding="utf-8") as f:
        f.write(txt)
    print(f"guides: {n} pages")


if __name__ == "__main__":
    main()
