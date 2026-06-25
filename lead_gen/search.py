# lead_gen/search.py

from __future__ import annotations

from typing import Any

import requests


class SearXNGSearch:
    def __init__(
        self,
        base_url: str = "http://search.devlooper.co.in",
        timeout: int = 30,
        user_agent: str = "Mozilla/5.0 (X11; Linux x86_64) lead_gen/1.0",
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout

        self.session = requests.Session()
        self.session.headers.update(
            {
                "User-Agent": user_agent,
            }
        )

    def search(self, query: str, page: int = 1) -> str:
        """
        Return the HTML of the SearXNG search results page.
        """
        response = self.session.get(
            f"{self.base_url}/search",
            params={
                "q": query,
                "pageno": page,
            },
            timeout=self.timeout,
        )
        response.raise_for_status()
        return response.text

    def search_dork(self, dork: dict[str, Any], page: int = 1) -> str:
        """
        Search one dork object and return raw HTML.
        """
        query = str(dork["query"]).strip()
        return self.search(query=query, page=page)