"""
sync_site.py - keep the twin up to date with your own website.

Reads the "site:" lines in sources.txt, fetches those pages (every page in the
site's sitemap.xml when there is one), and writes the readable text to
knowledge/website.md. The twin loads that file like any other note.

Run it yourself:        python sync_site.py
Runs by itself:         every Monday, through .github/workflows/sync-site.yml,
                        which commits website.md only when something changed.

Run report: it prints how many pages it tried, read and skipped, with the links.
"""

import re
import sys
import time
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

HERE = Path(__file__).parent
OUT = HERE / "knowledge" / "website.md"
MAX_PAGES = 40           # per site, so a big site can't flood the notes
MAX_CHARS_PER_PAGE = 4000
RETRIES = 2              # each page gets at most 3 tries
HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; my-twin-sync/1.0)"}

# Never copy these into the notes: the twin should send people to email, not
# hand out phone numbers it found on a page.
PHONE = re.compile(r"\+?\d[\d\s().-]{8,}\d")


def read_sources(kind):
    lines = (HERE / "sources.txt").read_text(encoding="utf-8").splitlines()
    return [l.split(":", 1)[1].strip() for l in lines
            if l.strip().lower().startswith(kind + ":") and l.split(":", 1)[1].strip()]


def fetch(url):
    for attempt in range(RETRIES + 1):
        try:
            r = requests.get(url, headers=HEADERS, timeout=20)
            if r.status_code == 200:
                return r.text
            if r.status_code in (403, 404, 410):
                return None  # no point retrying
        except requests.RequestException:
            pass
        time.sleep(2 * (attempt + 1))
    return None


def sitemap_pages(site):
    """Pages listed in the site's sitemap.xml (follows one level of sitemap index)."""
    root = f"{urlparse(site).scheme}://{urlparse(site).netloc}"
    xml = fetch(urljoin(root, "/sitemap.xml"))
    if not xml or "<urlset" not in xml and "<sitemapindex" not in xml:
        return []
    try:
        tree = ET.fromstring(xml.encode())
    except ET.ParseError:
        return []
    ns = "{http://www.sitemaps.org/schemas/sitemap/0.9}"
    pages = [e.text.strip() for e in tree.iter(ns + "loc") if e.text]
    if tree.tag.endswith("sitemapindex"):
        inner = []
        for sub in pages[:5]:
            sub_xml = fetch(sub)
            try:
                inner += [e.text.strip() for e in ET.fromstring(sub_xml.encode()).iter(ns + "loc") if e.text]
            except (ET.ParseError, AttributeError):
                continue
        pages = inner
    same_site = [p for p in pages if urlparse(p).netloc == urlparse(root).netloc]
    return same_site[:MAX_PAGES]


def page_text(html):
    """Title, description and the readable words of a page, without menus and code."""
    soup = BeautifulSoup(html, "html.parser")
    title = (soup.title.string or "").strip() if soup.title else ""
    desc = ""
    for attrs in ({"name": "description"}, {"property": "og:description"}):
        tag = soup.find("meta", attrs=attrs)
        if tag and tag.get("content"):
            desc = tag["content"].strip()
            break
    for tag in soup(["script", "style", "noscript", "svg", "nav", "footer", "header", "form", "iframe", "aside"]):
        tag.decompose()
    root = soup.find("main") or soup.find("article") or soup.body or soup
    blocks = ["h1", "h2", "h3", "p", "li", "blockquote"]
    parts, seen = [], set()
    for el in root.find_all(blocks):
        if el.find(blocks):
            continue  # take the innermost block only, so nothing is said twice
        line = " ".join(el.get_text(" ", strip=True).split())
        link_words = sum(len(a.get_text(" ", strip=True)) for a in el.find_all("a"))
        if len(line) < 25 or line in seen or link_words > 0.6 * len(line):
            continue  # skip buttons, labels, repeats and menus of links
        seen.add(line)
        parts.append(line)
    body = "\n\n".join(parts)
    if desc and desc not in body:
        body = desc + ("\n\n" + body if body else "")
    body = PHONE.sub("[number removed]", body)[:MAX_CHARS_PER_PAGE]
    return title, body


def main():
    sites = read_sources("site")
    if not sites:
        print("No 'site:' lines in sources.txt. Nothing to do.")
        return 0
    sections, read, skipped = [], [], []
    for site in sites:
        pages = sitemap_pages(site) or [site]
        for url in pages:
            html = fetch(url)
            title, body = page_text(html) if html else ("", "")
            if not body:
                skipped.append(url)
                continue
            read.append(url)
            # One heading per page, so each page becomes its own note chunk.
            sections.append(f"# Website: {title or url}\n\nSource: {url}\n\n{body}")

    stamp = datetime.now(timezone.utc).strftime("%d %b %Y")
    header = ("<!-- Made by sync_site.py from the pages in sources.txt. Don't edit by hand:\n"
              f"     the next sync overwrites it. Last synced {stamp}. -->\n\n")
    new = header + "\n\n".join(sections) + "\n"
    old = OUT.read_text(encoding="utf-8") if OUT.exists() else ""
    # Ignore the date line when deciding whether anything changed.
    changed = re.sub(r"Last synced [^.]*\.", "", new) != re.sub(r"Last synced [^.]*\.", "", old)
    if sections and changed:
        OUT.write_text(new, encoding="utf-8")

    print(f"Run report ({stamp}): {len(sites)} source(s), {len(read) + len(skipped)} page(s) tried, "
          f"{len(read)} read, {len(skipped)} skipped. "
          f"{'website.md updated' if sections and changed else 'no change to website.md'}.")
    for u in read:
        print(f"  read     {u}")
    for u in skipped:
        print(f"  skipped  {u}")
    # Fail the scheduled run if every page failed, so you hear about it.
    return 1 if not read else 0


if __name__ == "__main__":
    sys.exit(main())
