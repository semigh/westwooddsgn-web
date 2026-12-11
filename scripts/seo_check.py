#!/usr/bin/env python3
"""Offline SEO regression checks; --live additionally runs read-only HTTP GETs."""
import argparse
import json
import sys
import xml.etree.ElementTree as ET
from html.parser import HTMLParser
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urljoin
from urllib.request import Request, HTTPRedirectHandler, build_opener
from urllib.robotparser import RobotFileParser

ROOT = Path(__file__).resolve().parents[1]
BASE = "https://www.westwooddsgn.com"
APEX = "https://westwooddsgn.com"
PAGES = {"index.html": "/", "about.html": "/about.html",
         "portfolio.html": "/portfolio.html", "quote.html": "/quote.html"}
REG = "WESTWWD747KQ"
AGENTS = ("WestWoodSEOCheck/1.0", "OAI-SearchBot", "Googlebot", "bingbot")
NS = {"s": "http://www.sitemaps.org/schemas/sitemap/0.9"}


class Page(HTMLParser):
    def __init__(self, html):
        super().__init__(convert_charrefs=True)
        self.canonicals = []
        self.descriptions = []
        self.robots = []
        self.jsonld = []
        self.links = []
        self.options = []
        self.text = []
        self.titles = []
        self._ld = None
        self._title = None
        self._hidden = 0
        self.feed(html)
        self.close()

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "link" and "canonical" in (a.get("rel") or "").lower().split():
            self.canonicals.append(a.get("href"))
        if tag == "meta":
            name = (a.get("name") or "").lower()
            if name == "description":
                self.descriptions.append(a.get("content", ""))
            if name in ("robots", "googlebot", "bingbot", "oai-searchbot"):
                self.robots.append(a.get("content", ""))
        if tag == "a":
            self.links.append(a.get("href"))
        if tag == "option":
            self.options.append(a.get("value"))
        if tag in ("script", "style"):
            self._hidden += 1
        if tag == "script" and a.get("type") == "application/ld+json":
            self._ld = []
        if tag == "title":
            self._title = []

    def handle_data(self, data):
        if self._ld is not None:
            self._ld.append(data)
        if self._title is not None:
            self._title.append(data)
        if not self._hidden:
            self.text.append(data)

    def handle_endtag(self, tag):
        if tag == "script" and self._ld is not None:
            self.jsonld.append(json.loads("".join(self._ld)))
            self._ld = None
        if tag in ("script", "style"):
            self._hidden = max(0, self._hidden - 1)
        if tag == "title" and self._title is not None:
            self.titles.append("".join(self._title).strip())
            self._title = None


def require(condition, message):
    if not condition:
        raise ValueError(message)


def check_page(path, html):
    p = Page(html)
    expected = BASE + PAGES[path]
    require(p.canonicals == [expected], f"{path}: expected one canonical {expected}")
    require(len(p.titles) == 1 and p.titles[0], f"{path}: missing or duplicate title")
    require(len(p.descriptions) == 1 and p.descriptions[0].strip(),
            f"{path}: missing or duplicate description")
    for directive in p.robots:
        require(not {"noindex", "none"} & set(directive.lower().replace(",", " ").split()),
                f"{path}: indexing blocked by meta robots")
    require("index.html" not in p.links and "index.html#services" not in p.links,
            f"{path}: noncanonical homepage links")
    if path == "index.html":
        orgs = [n for graph in p.jsonld for n in graph.get("@graph", [])
                if n.get("@type") == "Organization"]
        require(len(orgs) == 1, "Expected one Organization entity")
        org = orgs[0]
        require(org.get("url") == BASE + "/" and org.get("@id") == BASE + "/#organization"
                and org.get("legalName") == "West Wood Design LLC"
                and org.get("telephone") == "+1-949-529-4249"
                and org.get("email") == "info@westwooddsgn.com",
                "Organization identity mismatch")
        identifier = org.get("identifier", {})
        require(identifier.get("@type") == "PropertyValue" and identifier.get("value") == REG,
                "Contractor registration missing in structured data")
        sites = [n for graph in p.jsonld for n in graph.get("@graph", [])
                 if n.get("@type") == "WebSite"]
        require(len(sites) == 1 and sites[0].get("url") == BASE + "/"
                and sites[0].get("publisher", {}).get("@id") == org["@id"],
                "WebSite entity or publisher link missing")
    if path in ("index.html", "about.html"):
        require(REG in " ".join(p.text), f"{path}: contractor registration not visible")
    if path == "quote.html":
        require("chatgpt" in p.options, "ChatGPT Search referral option missing")
    return p


def check_robots(content):
    parser = RobotFileParser()
    parser.parse(content.splitlines())
    # This stdlib parser is a useful basic check, not a complete CDN policy audit.
    require(BASE + "/sitemap.xml" in (parser.site_maps() or []), "robots: sitemap missing")
    for agent in AGENTS:
        for path in PAGES.values():
            require(parser.can_fetch(agent, BASE + path), f"robots: {agent} blocked on {path}")


def check_sitemap(content):
    root = ET.fromstring(content)
    require(root.tag == "{" + NS["s"] + "}urlset", "sitemap: invalid root/namespace")
    urls = [loc.text for loc in root.findall("s:url/s:loc", NS)]
    require(len(urls) == len(set(urls)) and set(urls) == {BASE + p for p in PAGES.values()},
            "sitemap: missing, duplicate, or unexpected canonical URL")


def offline():
    metadata = [check_page(path, (ROOT / path).read_text(encoding="utf-8")) for path in PAGES]
    require(len({p.titles[0] for p in metadata}) == len(PAGES), "Duplicate page titles")
    require(len({p.descriptions[0] for p in metadata}) == len(PAGES), "Duplicate descriptions")
    check_robots((ROOT / "robots.txt").read_text(encoding="utf-8"))
    check_sitemap((ROOT / "sitemap.xml").read_text(encoding="utf-8"))
    print("PASS: four source pages, canonical URLs, metadata, business identity, referral option, robots and sitemap.")


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def get(url, agent=AGENTS[0]):
    opener = build_opener(NoRedirect())
    req = Request(url, headers={"User-Agent": agent, "Accept": "*/*"}, method="GET")
    try:
        response = opener.open(req, timeout=15)
    except HTTPError as e:
        response = e
    with response:
        return response.status, response.headers, response.read()


def checked_get(url, agent, mime):
    status, headers, body = get(url, agent)
    require(status == 200, f"{agent} {url}: HTTP {status}, expected 200")
    require(headers.get_content_type() in mime, f"{url}: unexpected Content-Type")
    for header in headers.get_all("X-Robots-Tag", []):
        require(not {"noindex", "none"} & set(header.lower().replace(",", " ").split()),
                f"{url}: indexing blocked by X-Robots-Tag")
    return body


def live():
    failures = []
    for agent in AGENTS:
        try:
            check_robots(checked_get(BASE + "/robots.txt", agent, ("text/plain",)).decode("utf-8-sig"))
            check_sitemap(checked_get(BASE + "/sitemap.xml", agent, ("application/xml", "text/xml")).decode("utf-8-sig"))
            for file, path in PAGES.items():
                check_page(file, checked_get(BASE + path, agent, ("text/html",)).decode("utf-8-sig"))
            print(f"PASS: {agent} canonical pages, robots and sitemap")
        except (ValueError, OSError, URLError, ET.ParseError) as e:
            failures.append(f"{agent}: {e}")
    try:
        for origin in (APEX, "http://westwooddsgn.com"):
            url = origin + "/quote.html?seo_check=1"
            status, headers, _ = get(url)
            require(status in (301, 308), f"{url}: expected permanent redirect, got {status}")
            require(urljoin(url, headers.get("Location", "")) == BASE + "/quote.html?seo_check=1",
                    f"{url}: redirect did not preserve path and query")
        status, _, _ = get(BASE + "/__westwood_seo_nonexistent__.html")
        require(status == 404, f"Nonexistent page returned {status}, expected 404")
        checked_get(BASE + "/images/logo.png", AGENTS[0], ("image/png",))
        checked_get(BASE + "/css/style.css", AGENTS[0], ("text/css",))
        print("PASS: permanent redirects, real 404 and static assets")
    except (ValueError, OSError, URLError, ET.ParseError) as e:
        failures.append(str(e))
    print("Note: simulated user agents do not verify real crawler IP access or search indexing.")
    for failure in failures:
        print("FAIL:", failure, file=sys.stderr)
    return not failures


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--live", action="store_true",
                        help="Also check production after deployment; GET only, no form submissions.")
    args = parser.parse_args()
    try:
        offline()
        sys.exit(0 if not args.live or live() else 1)
    except (ValueError, OSError, ET.ParseError) as error:
        print("FAIL:", error, file=sys.stderr)
        sys.exit(1)
