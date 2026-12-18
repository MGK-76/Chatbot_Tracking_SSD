
import csv
import json
import re
from pathlib import Path
from urllib.parse import unquote_plus, urlparse
from collections import Counter

HAR_FILE = Path("data/raw/claude_memory_recall_control.har")
OUTPUT_DIR = Path("data/processed")

OUTPUT_CSV = OUTPUT_DIR / "claude_memory_control_matches.csv"
OUTPUT_JSON = OUTPUT_DIR / "claude_memory_control_summary.json"

# These details were saved in Claude's earlier memory.
MARKERS = {
    "ORCHID_identifier": ["ORCHID-731"],
    "environment": ["Cedar Lab"],
    "research_purpose": [
        "software privacy research experiment",
        "browser applications handle information across multiple conversations",
        "how browser applications handle information"
    ],
    "fictional_status": [
        "entirely fictional",
        "used only for testing memory behavior"
    ]
}


def normalize(value):
    value = unquote_plus(str(value))
    value = value.casefold()
    return re.sub(r"\s+", " ", value).strip()


def classify_domain(host):
    if host == "claude.ai" or host.endswith(".claude.ai"):
        return "first_party_anthropic"

    if host == "anthropic.com" or host.endswith(".anthropic.com"):
        return "first_party_anthropic"

    if (
        host == "googleapis.com"
        or host.endswith(".googleapis.com")
        or host == "googleusercontent.com"
        or host.endswith(".googleusercontent.com")
        or host == "gstatic.com"
        or host.endswith(".gstatic.com")
    ):
        return "third_party_google"

    return "unclassified"


def inspect_request(entry):
    request = entry.get("request", {})
    parts = [request.get("url", "")]

    post_data = request.get("postData", {})
    if isinstance(post_data, dict):
        parts.append(post_data.get("text", ""))

        for param in post_data.get("params", []):
            if isinstance(param, dict):
                parts.extend([
                    param.get("name", ""),
                    param.get("value", "")
                ])

    return normalize(" ".join(str(part) for part in parts))


def main():
    if not HAR_FILE.exists():
        print(f"HAR not found: {HAR_FILE}")
        return

    with HAR_FILE.open("r", encoding="utf-8") as file:
        har = json.load(file)

    entries = har.get("log", {}).get("entries", [])
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    results = []
    hosts = Counter()
    categories = Counter()
    ownership = Counter()

    for number, entry in enumerate(entries, start=1):
        request = entry.get("request", {})
        host = urlparse(request.get("url", "")).hostname or "unknown"
        owner = classify_domain(host)

        ownership[owner] += 1

        searchable_text = inspect_request(entry)
        found = []

        for category, markers in MARKERS.items():
            if any(normalize(marker) in searchable_text for marker in markers):
                found.append(category)

        if found:
            found = sorted(set(found))
            hosts[host] += 1

            for category in found:
                categories[category] += 1

            results.append({
                "request_number": number,
                "method": request.get("method", ""),
                "hostname": host,
                "ownership": owner,
                "status": entry.get("response", {}).get("status", ""),
                "matched_categories": "; ".join(found)
            })

    fields = [
        "request_number", "method", "hostname",
        "ownership", "status", "matched_categories"
    ]

    with OUTPUT_CSV.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=fields)
        writer.writeheader()
        writer.writerows(results)

    summary = {
        "har_file": HAR_FILE.name,
        "total_requests": len(entries),
        "requests_with_matches": len(results),
        "ownership_counts": dict(ownership),
        "matched_hosts": dict(hosts),
        "matched_categories": dict(categories)
    }

    with OUTPUT_JSON.open("w", encoding="utf-8") as file:
        json.dump(summary, file, indent=4)

    print("\n========== CONTROL MEMORY ANALYSIS ==========")
    print("Total requests:", len(entries))
    print("Requests with matches:", len(results))
    print("\nOwnership counts:", dict(ownership))
    print("Matched categories:", dict(categories))
    print("Destinations with matches:", dict(hosts))
    print("\nCSV saved:", OUTPUT_CSV)
    print("JSON saved:", OUTPUT_JSON)


if __name__ == "__main__":
    main()
