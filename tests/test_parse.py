"""Parser tests against a saved real-HTML fixture (no network required)."""

from pathlib import Path

import pytest

from craigslist_scraper import parse_listings, search_url
from craigslist_scraper.scraper import CATEGORIES

FIXTURE = Path(__file__).parent / "fixtures" / "seattle_apa.html"


@pytest.fixture(scope="module")
def listings():
    html = FIXTURE.read_text(encoding="utf-8")
    return parse_listings(html)


def test_parses_all_results(listings):
    assert len(listings) == 5


def test_first_listing_fields(listings):
    first = listings[0]
    assert first["title"] == "Your Affordable Everett Escape!!!"
    assert first["price"] == "$1,964"
    assert first["location"] == "1707 Merrill Creek Pkwy, Everett, WA"
    assert first["url"].startswith("https://seattle.craigslist.org/")
    assert first["url"].endswith(".html")


def test_all_listings_have_core_fields(listings):
    for row in listings:
        assert set(row.keys()) == {"title", "price", "location", "url"}
        assert row["title"]
        assert row["price"]
        assert row["url"]


def test_prices_parsed(listings):
    prices = [row["price"] for row in listings]
    assert prices == ["$1,964", "$1,899", "$1,375", "$1,895", "$2,661"]


def test_locations_parsed(listings):
    locations = [row["location"] for row in listings]
    assert locations == [
        "1707 Merrill Creek Pkwy, Everett, WA",
        "3509 South Orchard Street, Tacoma, WA",
        "Downtown Bellevue, Eastside, Microsoft, Overlake, Amazon",
        "Redmond",
        "18111 25th Ave NE, Marysville, WA",
    ]


def test_empty_html_returns_empty_list():
    assert parse_listings("<html><body>no results</body></html>") == []


def test_search_url_builds_correctly():
    assert search_url("seattle", "apa") == "https://seattle.craigslist.org/search/apa"
    assert search_url("newyork", "cta") == "https://newyork.craigslist.org/search/cta"


def test_category_codes_present():
    for code in ("apa", "sss", "jjj", "cta"):
        assert code in CATEGORIES
