
import base64
import csv
import gzip
import json
import re
from collections import Counter
from pathlib import Path
from urllib.parse import unquote_plus, urlparse

HAR_FILE = Path("data/raw/claude_memory_disabled_control.har")
OUTPUT_DIR = Path("data/processed")

OUTPUT_CSV = OUTPUT_DIR / "claude_memory_disabled_analysis.csv"
OUTPUT_JSON = OUTPUT_DIR / "claude_memory_disabled_summary.json"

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


def normalize(text):
    text = unquote_plus(str(text))
    return re.sub(r"\s+", " ", text.casefold()).strip()


def decode_content(content):
    text = content.get("text", "")

    if not text:
        return ""

    if content.get("encoding") == "base64":
        try:
            raw = base64.b64decode(text)

            if raw.startswith(b"\x1f\x8b"):
                raw = gzip.decompress(raw)

            return raw.decode("utf-8", errors="replace")
        except Exception:
            return ""

    return str(text)


def ownership(host):
    if host == "claude.ai" or host.endswith(".claude.ai"):
        return "first_party_anthropic"

    if host == "anthropic.com" or host.endswith(".anthropic.com"):
        return "first_party_anthropic"

    if (
        host == "googleapis.com"
        or host.endswith(".googleapis.com")
        or host == "gstatic.com"
        or host.endswith(".gstatic.com")
        or host == "googleusercontent.com"
        or host.endswith(".googleusercontent.com")
    ):
        return "third_party_google"

    return "unclassified"


def find_markers(text):
    text = normalize(text)
    found = []

    for category, values in MARKERS.items():
        if any(normalize(value) in text for value in values):
            found.append(category)

    return sorted(set(found))


def main():
    if not HAR_FILE.exists():
        print("HAR file not found:", HAR_FILE)
        print("Check the filename and data/raw folder.")
        return

    with HAR_FILE.open("r", encoding="utf-8") as file:
        har = json.load(file)

    entries = har.get("log", {}).get("entries", [])
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    results = []
    host_counts = Counter()
    ownership_counts = Counter()
    direction_counts = Counter()
    category_counts = Counter()

    for number, entry in enumerate(entries, start=1):
        request = entry.get("request", {})
        response = entry.get("response", {})

        host = urlparse(request.get("url", "")).hostname or "unknown"
        owner = ownership(host)

        host_counts[host] += 1
        ownership_counts[owner] += 1

        # Inspect outgoing request URL and body.
        request_parts = [request.get("url", "")]
        post_data = request.get("postData", {})

        if isinstance(post_data, dict):
            request_parts.append(post_data.get("text", ""))

            for param in post_data.get("params", []):
                if isinstance(param, dict):
                    request_parts.extend([
                        param.get("name", ""),
                        param.get("value", "")
                    ])

        request_text = " ".join(str(x) for x in request_parts)

        # Inspect incoming response body.
        content = response.get("content", {})
        response_text = decode_content(content)

        for direction, text in (
            ("outgoing_request", request_text),
            ("incoming_response", response_text)
        ):
            matches = find_markers(text)

            if not matches:
                continue

            direction_counts[direction] += 1

            for category in matches:
                category_counts[f"{direction}:{category}"] += 1

            results.append({
                "request_number": number,
                "direction": direction,
                "method": request.get("method", ""),
                "hostname": host,
                "ownership": owner,
                "status": response.get("status", ""),
                "mime_type": content.get("mimeType", ""),
                "matched_categories": "; ".join(matches)
            })

    fields = [
        "request_number",
        "direction",
        "method",
        "hostname",
        "ownership",
        "status",
        "mime_type",
        "matched_categories"
    ]

    with OUTPUT_CSV.open(
        "w", newline="", encoding="utf-8"
    ) as file:
        writer = csv.DictWriter(file, fieldnames=fields)
        writer.writeheader()
        writer.writerows(results)

    summary = {
        "har_file": HAR_FILE.name,
        "total_requests": len(entries),
        "ownership_counts": dict(ownership_counts),
        "host_counts": dict(host_counts),
        "requests_with_marker_matches": len(results),
        "matches_by_direction": dict(direction_counts),
        "matched_categories": dict(category_counts)
    }

    with OUTPUT_JSON.open("w", encoding="utf-8") as file:
        json.dump(summary, file, indent=4)

    print("\n========== MEMORY OFF ANALYSIS ==========")
    print("Total requests:", len(entries))
    print("Ownership counts:", dict(ownership_counts))
    print("Requests with marker matches:", len(results))
    print("Matches by direction:", dict(direction_counts))
    print("Matched categories:", dict(category_counts))
    print("\nCSV saved:", OUTPUT_CSV)
    print("JSON saved:", OUTPUT_JSON)


if __name__ == "__main__":
    main()
