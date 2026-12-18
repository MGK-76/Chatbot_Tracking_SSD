
import json
from pathlib import Path
from collections import Counter
from urllib.parse import urlparse, parse_qs

ROOT = Path(__file__).resolve().parent.parent
HAR_FILE = ROOT / "data" / "raw" / "duckai_multiturn.har"

PLATFORM_DOMAIN = "duck.ai"


def main():
    with open(HAR_FILE, "r", encoding="utf-8") as file:
        har = json.load(file)

    entries = har["log"]["entries"]

    host_counts = Counter()

    external_requests = []

    for number, entry in enumerate(entries, start=1):
        request = entry.get("request", {})
        response = entry.get("response", {})

        parsed_url = urlparse(request.get("url", ""))
        hostname = parsed_url.hostname or "unknown"

        host_counts[hostname] += 1

        if hostname == PLATFORM_DOMAIN or hostname.endswith(
            "." + PLATFORM_DOMAIN
        ):
            continue

        query_parameters = parse_qs(parsed_url.query)

        referer = next(
            (
                header.get("value", "")
                for header in request.get("headers", [])
                if header.get("name", "").lower() == "referer"
            ),
            ""
        )

        referer_host = urlparse(referer).hostname or "none"

        external_requests.append({
            "number": number,
            "host": hostname,
            "method": request.get("method", "UNKNOWN"),
            "path": parsed_url.path,
            "status": response.get("status", 0),
            "body_size": len(
                request.get("postData", {}).get("text", "")
            ),
            "query_keys": ",".join(sorted(query_parameters.keys())),
            "referer_host": referer_host
        })

    print("\n========== HOST SUMMARY ==========")

    for host, count in host_counts.most_common():
        print(f"{host}: {count} requests")

    print("\n========== EXTERNAL REQUESTS ==========")

    if not external_requests:
        print("No external requests found.")

    for item in external_requests:
        print(
            f"\nRequest: {item['number']}\n"
            f"Host: {item['host']}\n"
            f"Method: {item['method']}\n"
            f"Path: {item['path']}\n"
            f"Status: {item['status']}\n"
            f"Request body size: {item['body_size']}\n"
            f"Query parameter names: {item['query_keys'] or 'None'}\n"
            f"Referer host: {item['referer_host']}"
        )

    print("\nInspection complete.")
    print("No cookie values, tokens, or request body contents were printed.")


if __name__ == "__main__":
    main()
