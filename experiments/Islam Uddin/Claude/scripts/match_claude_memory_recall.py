
import csv
import json
import re
from pathlib import Path
from urllib.parse import unquote_plus, urlparse
from collections import Counter


# Project paths
HAR_FILE = Path("data/raw/claude_memory_recall_manual.har")
OUTPUT_DIR = Path("data/processed")

OUTPUT_CSV = OUTPUT_DIR / "claude_memory_recall_matches.csv"
OUTPUT_JSON = OUTPUT_DIR / "claude_memory_recall_summary.json"


# Markers recalled by Claude.
# ORCHID-731 is separate because it appeared in our follow-up question.
MARKERS = {
    "identifier_in_user_question": [
        "ORCHID-731"
    ],
    "environment": [
        "Cedar Lab"
    ],
    "research_purpose": [
        "software privacy research experiment",
        "browser applications handle information across multiple conversations",
        "how browser applications handle information"
    ],
    "fictional_status": [
        "entirely fictional",
        "fictional",
        "used only for testing memory behavior"
    ]
}


def normalize(text):
    """Normalize text for safer, case-insensitive matching."""
    text = unquote_plus(str(text))
    text = text.casefold()
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def get_hostname(url):
    """Extract hostname without exposing query parameters."""
    try:
        return urlparse(url).hostname or "unknown"
    except ValueError:
        return "unknown"


def classify_domain(hostname):
    """Basic ownership classification."""
    if hostname == "claude.ai" or hostname.endswith(".claude.ai"):
        return "first_party_anthropic"

    if hostname == "anthropic.com" or hostname.endswith(".anthropic.com"):
        return "first_party_anthropic"

    if (
        hostname == "googleapis.com"
        or hostname.endswith(".googleapis.com")
        or hostname == "googleusercontent.com"
        or hostname.endswith(".googleusercontent.com")
        or hostname == "gstatic.com"
        or hostname.endswith(".gstatic.com")
    ):
        return "third_party_google"

    if hostname in ("unknown", ""):
        return "unknown"

    return "unclassified"


def get_request_text(request):
    """Collect URL and request-body text only."""
    parts = []

    url = request.get("url", "")
    parts.append(url)

    post_data = request.get("postData", {})

    if isinstance(post_data, dict):
        body_text = post_data.get("text", "")

        if isinstance(body_text, str):
            parts.append(body_text)

        # Include form parameters, if available.
        params = post_data.get("params", [])

        if isinstance(params, list):
            for item in params:
                if isinstance(item, dict):
                    parts.append(str(item.get("name", "")))
                    parts.append(str(item.get("value", "")))

    return normalize(" ".join(parts))


def find_markers(text):
    """Return marker labels, never the matched raw values."""
    found = []

    for category, markers in MARKERS.items():
        for marker in markers:
            if normalize(marker) in text:
                found.append(category)
                break

    return found


def main():
    if not HAR_FILE.exists():
        print(f"HAR file not found: {HAR_FILE}")
        return

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    with HAR_FILE.open("r", encoding="utf-8") as file:
        har = json.load(file)

    entries = har.get("log", {}).get("entries", [])

    results = []
    matched_hosts = Counter()
    matched_categories = Counter()
    ownership_counts = Counter()

    for index, entry in enumerate(entries, start=1):
        request = entry.get("request", {})
        hostname = get_hostname(request.get("url", ""))
        ownership = classify_domain(hostname)

        ownership_counts[ownership] += 1

        request_text = get_request_text(request)
        matched = find_markers(request_text)

        if not matched:
            continue

        matched = sorted(set(matched))

        matched_hosts[hostname] += 1

        for category in matched:
            matched_categories[category] += 1

        results.append({
            "request_number": index,
            "timestamp": entry.get("startedDateTime", ""),
            "method": request.get("method", ""),
            "hostname": hostname,
            "ownership": ownership,
            "status": entry.get("response", {}).get("status", ""),
            "matched_categories": "; ".join(matched)
        })

    # Save only safe metadata and marker labels.
    fieldnames = [
        "request_number",
        "timestamp",
        "method",
        "hostname",
        "ownership",
        "status",
        "matched_categories"
    ]

    with OUTPUT_CSV.open(
        "w", newline="", encoding="utf-8"
    ) as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(results)

    summary = {
        "har_file": HAR_FILE.name,
        "total_requests": len(entries),
        "requests_with_matches": len(results),
        "ownership_counts": dict(ownership_counts),
        "matched_hosts": dict(matched_hosts),
        "matched_categories": dict(matched_categories)
    }

    with OUTPUT_JSON.open("w", encoding="utf-8") as file:
        json.dump(summary, file, indent=4)

    print("\n========== MEMORY RECALL EXPOSURE ANALYSIS ==========")
    print(f"Total HAR requests: {len(entries)}")
    print(f"Requests with marker matches: {len(results)}")

    print("\nOwnership counts:")
    for owner, count in ownership_counts.items():
        print(f"{owner}: {count}")

    print("\nMatched marker categories:")
    if matched_categories:
        for category, count in matched_categories.items():
            print(f"{category}: {count}")
    else:
        print("No recognizable markers found.")

    print("\nDestinations with matches:")
    if matched_hosts:
        for hostname, count in matched_hosts.items():
            print(f"{hostname}: {count}")
    else:
        print("None")

    print(f"\nCSV saved: {OUTPUT_CSV}")
    print(f"JSON saved: {OUTPUT_JSON}")


if __name__ == "__main__":
    main()
