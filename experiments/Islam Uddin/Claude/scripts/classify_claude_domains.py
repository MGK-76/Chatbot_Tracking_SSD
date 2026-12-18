
"""
Classify all requests in the standardized Claude HAR.

Purpose:
- Classify request destinations using domain_ownership.json.
- Count requests by hostname and ownership category.
- Identify domains missing from the ownership database.
- Classify browser-generated Blob URLs separately.
- Save a structured CSV report.

This script does not inspect or print request contents.
"""

import csv
import json
from collections import Counter, defaultdict
from urllib.parse import urlsplit

HAR_FILE = "data/raw/claude_standardized.har"
DOMAIN_FILE = "data/domain_ownership.json"
OUTPUT_FILE = "data/processed/claude_domain_classification.csv"


def classify_domain(hostname, domain_database):
    """Find the most specific matching ownership entry."""

    if not hostname:
        return {
            "classification": "unknown",
            "owner": "Unknown",
            "purpose": "Hostname unavailable"
        }

    # Exact match first, then parent-domain suffix matches.
    matching_domains = [
        domain for domain in domain_database
        if hostname == domain or hostname.endswith("." + domain)
    ]

    if not matching_domains:
        return {
            "classification": "unknown",
            "owner": "Unknown",
            "purpose": "Not yet classified"
        }

    # Prefer the longest matching domain.
    best_match = max(matching_domains, key=len)

    return domain_database[best_match]


def classify_request_url(url, domain_database):
    """Classify a URL by scheme and hostname."""

    parsed_url = urlsplit(url)
    hostname = parsed_url.hostname

    # Blob URLs are browser-generated local resources.
    if parsed_url.scheme.lower() == "blob":
        return "blob", {
            "classification": "browser-local",
            "owner": "Browser",
            "purpose": "Browser-generated local Blob resource"
        }

    result = classify_domain(hostname, domain_database)

    # Use hostname when available; otherwise retain the URL scheme.
    report_key = hostname or parsed_url.scheme or "unknown"

    return report_key, result


def main():
    with open(HAR_FILE, "r", encoding="utf-8") as file:
        har = json.load(file)

    with open(DOMAIN_FILE, "r", encoding="utf-8") as file:
        ownership = json.load(file)["domains"]

    entries = har["log"]["entries"]

    # Aggregate requests by hostname or URL scheme.
    report = defaultdict(lambda: {
        "classification": "",
        "owner": "",
        "purpose": "",
        "request_count": 0,
        "methods": Counter()
    })

    for entry in entries:
        request = entry.get("request", {})
        url = request.get("url", "")

        report_key, result = classify_request_url(url, ownership)

        report[report_key]["classification"] = result["classification"]
        report[report_key]["owner"] = result["owner"]
        report[report_key]["purpose"] = result["purpose"]
        report[report_key]["request_count"] += 1
        report[report_key]["methods"][
            request.get("method", "UNKNOWN")
        ] += 1

    # Write the report to CSV.
    with open(OUTPUT_FILE, "w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)

        writer.writerow([
            "hostname_or_scheme",
            "classification",
            "owner",
            "purpose",
            "request_count",
            "http_methods"
        ])

        for hostname, details in sorted(report.items()):
            methods = "; ".join(
                f"{method}: {count}"
                for method, count in sorted(details["methods"].items())
            )

            writer.writerow([
                hostname,
                details["classification"],
                details["owner"],
                details["purpose"],
                details["request_count"],
                methods
            ])

    # Print request totals by ownership category.
    category_totals = Counter()

    for details in report.values():
        category_totals[details["classification"]] += (
            details["request_count"]
        )

    print("Claude domain classification")
    print("=" * 55)
    print("Total HAR requests:", len(entries))
    print("Unique hostnames/schemes:", len(report))

    print("\nRequests by ownership category:")
    for category, count in sorted(category_totals.items()):
        print(f"{category}: {count}")

    print("\nHostname/scheme details:")
    for hostname, details in sorted(report.items()):
        print(
            f"{hostname}: {details['request_count']} requests | "
            f"{details['classification']} | {details['owner']}"
        )

    print("\nCSV saved to:", OUTPUT_FILE)


if __name__ == "__main__":
    main()
