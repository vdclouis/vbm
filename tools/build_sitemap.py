#!/usr/bin/env python3
"""Regenerate sitemap.xml with <lastmod> per page.

lastmod = date of the last commit touching the file, or today if the file
has uncommitted changes. Run from anywhere:  python3 tools/build_sitemap.py
"""
import datetime, glob, os, re, subprocess

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = "https://verbeemen.be/"
PRIORITY = {
    "index.html": "1.0",
    "druk-regelaars.html": "0.9", "hoge-druk-slangen.html": "0.9",
    "spoeladaptors.html": "0.9", "koppelingen-bevestigingen.html": "0.9",
    "oem-private-label.html": "0.8",
    "toepassingen.html": "0.7", "kennisbank.html": "0.7",
    "offerte-aanvragen.html": "0.6",
    "algemene-voorwaarden.html": "0.2", "privacybeleid.html": "0.2",
}
DEFAULT_PRIORITY = "0.7"  # kennisbank guides and other new pages
ORDER = list(PRIORITY)


def git(*args):
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True).stdout.strip()


def lastmod(path):
    if git("status", "--porcelain", "--", path):
        return datetime.date.today().isoformat()
    return git("log", "-1", "--format=%cs", "--", path) or datetime.date.today().isoformat()


def indexable(path):
    html = open(os.path.join(ROOT, path), encoding="utf-8").read()
    return 'rel="canonical"' in html and "noindex" not in html


pages = [p for p in glob.glob("*.html", root_dir=ROOT) if indexable(p)]
key = lambda p: (ORDER.index(p) if p in ORDER else len(ORDER), p)
rows = []
for page in sorted(pages, key=key):
    for lang in ("", "fr/", "en/"):
        path = lang + page
        if not os.path.exists(os.path.join(ROOT, path)):
            continue
        loc = SITE + lang + ("" if page == "index.html" else page)
        rows.append(f"  <url><loc>{loc}</loc><lastmod>{lastmod(path)}</lastmod>"
                    f"<priority>{PRIORITY.get(page, DEFAULT_PRIORITY)}</priority></url>")

xml = ('<?xml version="1.0" encoding="UTF-8"?>\n'
       '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
       + "\n".join(rows) + "\n</urlset>\n")
open(os.path.join(ROOT, "sitemap.xml"), "w", encoding="utf-8").write(xml)
print(f"sitemap.xml: {len(rows)} URLs")
