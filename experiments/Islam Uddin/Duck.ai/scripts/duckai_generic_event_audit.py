
"""Safely inspect Duck.ai generic telemetry event metadata.

This script prints query parameter names and JSON structure only.
It does not print query values, request-body values, or target strings.
"""

import json
from collections import Counter
from pathlib import Path
from urllib.parse import parse_qsl, urlsplit

# HAR captured by the Duck.ai multi-turn experiment.
HAR_PATH = Path("data/raw/duckai_multiturn.har")

# Only inspect the generic telemetry endpoint.
TARGET_HOST = "improving.duckduckgo.com"
TARGET_PATH = "/e"


def summarize_json(value, prefix=""):
    """Return JSON field paths and value types without exposing values."""
    summary = Counter()

    if isinstance(value, dict):
        for key, child in value.items():
            # Build a path such as event.context.model.
            path = f"{prefix}.{key}" if prefix else str(key)
            summary[f"{path} ({type(child).__name__})"] += 1

            # Recursively inspect nested objects and arrays.
            summary.update(summarize_json(child, path))

    elif isinstance(value, list):
        # Inspect list items without printing their contents.
        for child in value:
            summary.update(summarize_json(child, f"{prefix}[]"))

    return summary


def main():
    """Load the HAR and audit matching telemetry requests."""
    har = json.loads(HAR_PATH.read_text(encoding="utf-8"))
    entries = har.get("log", {}).get("entries", [])

    found = 0
    total_body_bytes = 0

    for index, entry in enumerate(entries, start=1):
        request = entry.get("request", {})
        parsed_url = urlsplit(request.get("url", ""))

        # Keep only improving.duckduckgo.com /e telemetry requests.
        if parsed_url.hostname != TARGET_HOST or parsed_url.path != TARGET_PATH:
            continue

        found += 1
        print(f"\nHAR request #{index}")

        # parse_qsl correctly separates query keys from their values.
        query_pairs = parse_qsl(parsed_url.query, keep_blank_values=True)
        query_keys = sorted({key for key, _ in query_pairs})

        print("Query parameter names:", query_keys or "None")

        # Show value lengths only, grouped by parameter name.
        value_lengths = {}
        for key, value in query_pairs:
            value_lengths.setdefault(key, []).append(len(value))

        print("Query value lengths:", value_lengths or "None")

        # Get the request body, if one exists.
        post_data = request.get("postData", {})
        body_text = post_data.get("text", "")

        # HAR may store body size separately; use actual text size when present.
        body_bytes = len(body_text.encode("utf-8"))
        total_body_bytes += body_bytes
        print("Request body bytes:", body_bytes)

        if not body_text:
            print("Body structure: empty or not captured")
            continue

        # Try to parse JSON, but never print the actual body.
        try:
            body_json = json.loads(body_text)
        except json.JSONDecodeError:
            print("Body format: non-JSON or encoded data")
            continue

        print("Body JSON field paths and types:")
        for field, count in sorted(summarize_json(body_json).items()):
            print(f"  {field}: {count}")

    print("\n========== SUMMARY ==========")
    print("Matching telemetry requests:", found)
    print("Captured request body bytes:", total_body_bytes)
    print("Actual query/body values were not printed.")


if __name__ == "__main__":
    main()
