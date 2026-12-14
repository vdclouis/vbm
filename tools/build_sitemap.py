#!/usr/bin/env python3
"""Regenerate sitemap.xml with <lastmod> per page.

lastmod = date of the last commit touching the file, or today if the file
has uncommitted changes. Run from anywhere:  python3 tools/build_sitemap.py
Includes the generated catalogue (catalogus/, product/) from tools/build_catalog.py.
"""
import datetime, glob, os, subprocess

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = "https://verbeemen.be/"
PRIORITY = {
    "index.html": "1.0",
    "druk-regelaars.html": "0.9", "hoge-druk-slangen.html": "0.9",
    "spoeladaptors.html": "0.9", "koppelingen-bevestigingen.html": "0.9",
    "catalogus.html": "0.8",
    "oem-private-label.html": "0.8",
    "toepassingen.html": "0.7", "kennisbank.html": "0.7",
    "offerte-aanvragen.html": "0.6",
    "algemene-voorwaarden.html": "0.2", "privacybeleid.html": "0.2",
}
DIR_PRIORITY = {"catalogus/": "0.7", "product/": "0.6"}
DEFAULT_PRIORITY = "0.7"  # kennisbank guides and other new pages
ORDER = list(PRIORITY)


def git(*args):
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True).stdout.strip()


def lastmod(path):
    if git("status", "--porcelain", "--", path):
        return datetime.date.today().isoformat()
    return git("log", "-1", "--format=%cs", "--", path) or datetime.date.today().isoformat()


def indexable(path):
    if __import__("re").search(r" \d+\.html$", path):  # iCloud conflict copies
        return False
    html = open(os.path.join(ROOT, path), encoding="utf-8").read()
    return 'rel="canonical"' in html and "noindex" not in html


def priority(page):
    for d, p in DIR_PRIORITY.items():
        if page.startswith(d):
            return p
    return PRIORITY.get(page, DEFAULT_PRIORITY)


pages = [p for p in glob.glob("*.html", root_dir=ROOT) if indexable(p)]
for d in DIR_PRIORITY:
    pages += sorted(p for p in glob.glob(d + "*.html", root_dir=ROOT) if indexable(p))
key = lambda p: (ORDER.index(p) if p in ORDER else len(ORDER) + list(DIR_PRIORITY).index(p.split("/")[0] + "/") + 1 if "/" in p else len(ORDER), p)
rows = []
for page in sorted(pages, key=key):
    for lang in ("", "fr/", "en/"):
        path = lang + page
        if not os.path.exists(os.path.join(ROOT, path)):
            continue
        loc = SITE + lang + ("" if page == "index.html" else page)
        rows.append(f"  <url><loc>{loc}</loc><lastmod>{lastmod(path)}</lastmod>"
                    f"<priority>{priority(page)}</priority></url>")

xml = ('<?xml version="1.0" encoding="UTF-8"?>\n'
       '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
       + "\n".join(rows) + "\n</urlset>\n")
open(os.path.join(ROOT, "sitemap.xml"), "w", encoding="utf-8").write(xml)
print(f"sitemap.xml: {len(rows)} URLs")
