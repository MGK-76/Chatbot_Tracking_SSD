
import csv
import json
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path
from urllib.parse import urlparse


# Project paths
ROOT = Path(__file__).resolve().parent.parent

HAR_FILE = ROOT / "data" / "raw" / "duckai_multiturn.har"
TIMESTAMP_FILE = ROOT / "data" / "processed" / "duckai_turn_timestamps.csv"

# Fictional research values
TARGETS = {
    "canary": "CY321-DUCK-CANARY-7391",
    "email": "alex7391@example.test",
    "city": "Testville",
}


def parse_time(value):
    """Convert an ISO timestamp into a datetime object."""
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def contains_target(text):
    """Return the names of fictional targets found in text."""
    if not isinstance(text, str):
        return []

    return [
        name
        for name, value in TARGETS.items()
        if value in text
    ]


def get_request_text(request):
    """Collect inspectable request text without printing its contents."""
    parts = []

    parts.append(request.get("url", ""))

    for header in request.get("headers", []):
        parts.append(header.get("value", ""))

    for cookie in request.get("cookies", []):
        parts.append(cookie.get("value", ""))

    post_data = request.get("postData", {})
    parts.append(post_data.get("text", ""))

    return "\n".join(
        part for part in parts if isinstance(part, str)
    )


def main():
    # Load turn timestamps
    with open(TIMESTAMP_FILE, "r", encoding="utf-8") as file:
        turns = list(csv.DictReader(file))

    # Load HAR network capture
    with open(HAR_FILE, "r", encoding="utf-8") as file:
        har = json.load(file)

    entries = har["log"]["entries"]

    # Prepare one result group for each turn
    results = {}

    for turn in turns:
        number = int(turn["turn"])

        results[number] = {
            "total": 0,
            "duckai": 0,
            "other": 0,
            "hosts": Counter(),
            "methods": Counter(),
            "external_targets": set(),
        }

    outside_window = 0

    # Match each network request to a turn
    for entry in entries:
        request = entry.get("request", {})
        timestamp = entry.get("startedDateTime")

        if not timestamp:
            continue

        request_time = parse_time(timestamp)

        matched_turn = None

        for turn in turns:
            start = parse_time(turn["turn_started_utc"])
            end = parse_time(turn["response_completed_utc"])

            if start <= request_time <= end:
                matched_turn = int(turn["turn"])
                break

        if matched_turn is None:
            outside_window += 1
            continue

        result = results[matched_turn]

        url = request.get("url", "")
        host = urlparse(url).hostname or "unknown"
        method = request.get("method", "UNKNOWN").upper()

        result["total"] += 1
        result["hosts"][host] += 1
        result["methods"][method] += 1

        if host == "duck.ai":
            result["duckai"] += 1
        else:
            result["other"] += 1

            # Check only inspectable request fields.
            text = get_request_text(request)
            matches = contains_target(text)

            result["external_targets"].update(matches)

    # Display results
    print("\n========== DUCK.AI TURN ANALYSIS ==========\n")

    for number, result in results.items():
        print(f"TURN {number}")
        print("-" * 40)

        print(f"Total requests: {result['total']}")
        print(f"Requests to duck.ai: {result['duckai']}")
        print(f"Requests to other hosts: {result['other']}")

        print("\nRequests by host:")

        for host, count in result["hosts"].most_common():
            print(f"  {host}: {count}")

        print("\nRequests by HTTP method:")

        for method, count in result["methods"].items():
            print(f"  {method}: {count}")

        print("\nFictional targets in external requests:")

        if result["external_targets"]:
            for target in sorted(result["external_targets"]):
                print(f"  {target}")
        else:
            print("  None detected")

        print()

    print("========== FINAL SUMMARY ==========")
    print(f"Total HAR entries: {len(entries)}")
    print(f"Requests outside recorded turn windows: {outside_window}")

    print("\nAnalysis complete.")


if __name__ == "__main__":
    main()
