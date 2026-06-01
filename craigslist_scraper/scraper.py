"""Core scraper: fetch a Craigslist search page and parse the static results.

Craigslist serves a server-rendered list of results inside
``<li class="cl-static-search-result">`` elements. This module fetches that
HTML with a browser fingerprint and parses the title, price, location and
listing URL out of each result. It deliberately avoids Craigslist's
JavaScript/JSON search API (which encodes results in a packed, fragile format)
in favor of the stable static HTML.
"""

from __future__ import annotations

import time

import requests
from bs4 import BeautifulSoup

from .headers import browser_headers

# Common category codes (the {category} segment in /search/{category}).
CATEGORIES = {
    "apa": "apartments / housing for rent",
    "sss": "all for sale",
    "jjj": "jobs",
    "cta": "cars & trucks",
    "hhh": "housing (all)",
    "ggg": "gigs",
    "rrr": "resumes",
    "bbb": "services",
}


def _base_url(city: str) -> str:
    return f"https://{city}.craigslist.org"


def search_url(city: str, category: str) -> str:
    """Build the Craigslist search URL for a city subdomain and category code."""
    return f"{_base_url(city)}/search/{category}"


def scrape(
    city: str,
    category: str = "apa",
    *,
    limit: int | None = None,
    delay: float = 2.0,
    session: requests.Session | None = None,
    timeout: int = 20,
) -> list[dict]:
    """Scrape Craigslist listings for a city and category.

    Args:
        city: Craigslist city subdomain, e.g. ``"seattle"``, ``"newyork"``.
        category: Category code, e.g. ``"apa"`` (apartments), ``"sss"`` (for
            sale), ``"jjj"`` (jobs), ``"cta"`` (cars).
        limit: Max number of listings to return (``None`` = all on the page).
        delay: Seconds to sleep before the request (politeness / rate limiting).
        session: Optional ``requests.Session`` to reuse.
        timeout: Per-request timeout in seconds.

    Returns:
        A list of dicts with keys: ``title``, ``price``, ``location``, ``url``.

    Note:
        The static HTML search page does **not** include posting dates. See the
        README "Limitations" section.
    """
    url = search_url(city, category)
    if delay and delay > 0:
        time.sleep(delay)

    sess = session or requests.Session()
    resp = sess.get(
        url, headers=browser_headers(_base_url(city)), timeout=timeout
    )
    resp.raise_for_status()
    rows = parse_listings(resp.text)
    return rows[:limit] if limit else rows


def parse_listings(html: str) -> list[dict]:
    """Parse listing dicts out of a Craigslist search results HTML page."""
    soup = BeautifulSoup(html, "html.parser")
    results = []
    for li in soup.select("li.cl-static-search-result"):
        results.append(_parse_one(li))
    return results


def _parse_one(li) -> dict:
    # Title: prefer the inner .title div, fall back to the li's title attribute.
    title = None
    title_el = li.select_one(".title")
    if title_el and title_el.get_text(strip=True):
        title = title_el.get_text(strip=True)
    elif li.has_attr("title"):
        title = li["title"].strip()

    price_el = li.select_one(".price")
    price = price_el.get_text(strip=True) if price_el else None

    loc_el = li.select_one(".location")
    location = loc_el.get_text(strip=True) if loc_el else None

    a = li.select_one("a[href]")
    url = a["href"].strip() if a and a.has_attr("href") else None

    return {
        "title": title or None,
        "price": price or None,
        "location": location or None,
        "url": url,
    }
