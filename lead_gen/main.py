from pathlib import Path
import json
from typing import Any

from lead_gen.search import SearXNGSearch
from lead_gen.result_parser import parse_query_response
from lead_gen.dork_builder import build_dorks_from_parsed_data


INPUT_FILE = Path("data/parsed_data.json")
OUTPUT_FILE = Path("data/raw_search_results.json")


def load_parsed_data(path: Path) -> dict[str, Any]:
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


def main() -> None:

    parsed_data = load_parsed_data(INPUT_FILE)

    dorks = build_dorks_from_parsed_data(parsed_data)

    searcher = SearXNGSearch(
        base_url="http://search.devlooper.co.in"
    )

    all_results = []

    for idx, dork in enumerate(dorks, start=1):

        try:

            html = searcher.search_dork(dork)

            parsed = parse_query_response(
                query=dork["query"],
                html=html,
            )

            parsed["platform"] = dork.get("platform")
            parsed["query_family"] = dork.get("query_family")
            parsed["intent_type"] = dork.get("intent_type")
            parsed["expected_entities"] = dork.get("expected_entities", [])
            parsed["weight"] = dork.get("weight")
            parsed["score"] = dork.get("score")

            all_results.append(parsed)

            print(
                f"[{idx}/{len(dorks)}] "
                f"{parsed['number_of_results']:2d} results"
            )

        except Exception as e:

            all_results.append(
                {
                    "query": dork["query"],
                    "error": str(e),
                }
            )

    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)

    with OUTPUT_FILE.open("w", encoding="utf-8") as f:
        json.dump(
            all_results,
            f,
            indent=2,
            ensure_ascii=False,
        )


if __name__ == "__main__":
    main()