from __future__ import annotations

from urllib.parse import urlparse

from bs4 import BeautifulSoup


def _clean(text: str | None) -> str:
    if not text:
        return ""
    return " ".join(text.split()).strip()


def _first_text(node, selectors: list[str]) -> str:
    if node is None:
        return ""
    for sel in selectors:
        found = node.select_one(sel)
        if found:
            return _clean(found.get_text(" ", strip=True))
    return ""


def _first_href(node, selectors: list[str]) -> str:
    if node is None:
        return ""
    for sel in selectors:
        found = node.select_one(sel)
        if found and found.get("href"):
            return str(found["href"]).strip()
    return ""


def parse_html(html: str) -> list[dict]:
    """
    Extract search result cards from a SearXNG HTML page.
    """
    soup = BeautifulSoup(html, "html.parser")
    parsed_results: list[dict] = []

    # SearXNG result cards are usually inside <article class="result">,
    # but we keep the selector simple and robust.
    results = soup.find_all("article", class_="result")

    for result in results:
        title = _first_text(
            result,
            [
                "h3",
                "h4",
                ".result-title",
                ".title",
            ],
        )

        url = _first_href(
            result,
            [
                "a.result_title",
                "a.result-title",
                "a[href]",
            ],
        )

        # Prefer visible result snippet / content.
        content = _first_text(
            result,
            [
                "p.content",
                ".content",
                ".result-content",
                ".snippet",
            ],
        )

        # Engine / source label if present.
        engine = _first_text(
            result,
            [
                ".engines",
                ".engine",
                ".result-engines",
            ],
        )

        if not (title or url or content):
            continue

        domain = ""
        try:
            domain = urlparse(url).netloc.lower()
        except Exception:
            domain = ""

        combined_text = f"{title} {content}".strip()

        parsed_results.append(
            {
                "title": title,
                "url": url,
                "domain": domain,
                "engine": engine,
                "content": content,
                "combined_text": combined_text,
                "combined_text_lower": combined_text.lower(),
                "title_lower": title.lower(),
                "content_lower": content.lower(),
            }
        )

    return parsed_results


def parse_query_response(query: str, html: str) -> dict:
    """
    Parse one SearXNG search page.
    """
    results = parse_html(html)
    return {
        "query": query,
        "number_of_results": len(results),
        "results": results,
    }