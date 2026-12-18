
import csv
import json
from collections import defaultdict
from pathlib import Path
from urllib.parse import urlsplit

import ijson
from src.recipient_classifier import load_ownership, classify_hostname


# ============================================================
# 1. PROJECT PATHS
# ============================================================

PROJECT_ROOT = Path(__file__).resolve().parent.parent

HAR_FILE = (
    PROJECT_ROOT
    / "data"
    / "raw"
    / "gemini_standardized_manual.har"
)

OWNERSHIP_FILE = PROJECT_ROOT / "data" / "domain_ownership.json"

OUTPUT_FILE = (
    PROJECT_ROOT
    / "data"
    / "processed"
    / "gemini_network_inventory.csv"
)




# ============================================================
# 2. LOAD DOMAIN OWNERSHIP
# ============================================================

def classify_domain(hostname, ownership):
    """Use the shared, primary-paper-aligned classifier for Gemini."""
    return classify_hostname(hostname, ownership, platform="gemini")


# ============================================================
# 4. ADD SAFE AGGREGATE VALUES
# ============================================================

def add_value(record, field, value):
    """Add a non-empty metadata value to a set."""

    if value:
        record[field].add(str(value))


# ============================================================
# 5. MAIN INVENTORY FUNCTION
# ============================================================

def main():

    # --------------------------------------------------------
    # Check input files
    # --------------------------------------------------------

    if not HAR_FILE.exists():
        print("ERROR: Gemini HAR file was not found.")
        return

    if not OWNERSHIP_FILE.exists():
        print("ERROR: Domain ownership file was not found.")
        return

    ownership = load_ownership()

    # --------------------------------------------------------
    # Create hostname inventory
    # --------------------------------------------------------

    inventory = defaultdict(lambda: {
        "request_count": 0,
        "request_body_count": 0,
        "methods": set(),
        "statuses": set(),
        "request_body_mime_types": set(),
        "response_mime_types": set(),
        "resource_types": set(),
        "first_seen": None,
        "last_seen": None,
    })

    total_requests = 0

    print("Reading Gemini HAR incrementally...")

    # --------------------------------------------------------
    # Read HAR incrementally
    # --------------------------------------------------------

    with HAR_FILE.open("rb") as har_file:

        entries = ijson.items(har_file, "log.entries.item")

        for entry in entries:

            request = entry.get("request") or {}
            response = entry.get("response") or {}

            # Extract hostname only
            # Never save the full URL
            url = request.get("url", "")
            hostname = urlsplit(url).hostname

            if not hostname:
                continue

            hostname = hostname.lower()

            record = inventory[hostname]

            total_requests += 1
            record["request_count"] += 1

            # ------------------------------------------------
            # Request metadata
            # ------------------------------------------------

            add_value(
                record,
                "methods",
                request.get("method"),
            )

            # ------------------------------------------------
            # Response status
            # ------------------------------------------------

            status = response.get("status")

            if status is not None:
                add_value(record, "statuses", status)

            # ------------------------------------------------
            # Request body metadata only
            # ------------------------------------------------

            post_data = request.get("postData") or {}

            if post_data:

                record["request_body_count"] += 1

                add_value(
                    record,
                    "request_body_mime_types",
                    post_data.get("mimeType"),
                )

            # ------------------------------------------------
            # Response MIME type only
            # ------------------------------------------------

            content = response.get("content") or {}

            add_value(
                record,
                "response_mime_types",
                content.get("mimeType"),
            )

            # ------------------------------------------------
            # Browser resource type
            # ------------------------------------------------

            add_value(
                record,
                "resource_types",
                entry.get("_resourceType"),
            )

            # ------------------------------------------------
            # Request timestamps
            # ------------------------------------------------

            timestamp = entry.get("startedDateTime")

            if timestamp:

                if (
                    record["first_seen"] is None
                    or timestamp < record["first_seen"]
                ):
                    record["first_seen"] = timestamp

                if (
                    record["last_seen"] is None
                    or timestamp > record["last_seen"]
                ):
                    record["last_seen"] = timestamp

    # ========================================================
    # 6. WRITE CSV REPORT
    # ========================================================

    OUTPUT_FILE.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    columns = [
        "hostname",
        "classification",
        "owner",
        "purpose",
        "request_count",
        "request_body_count",
        "methods",
        "statuses",
        "request_body_mime_types",
        "response_mime_types",
        "resource_types",
        "first_seen",
        "last_seen",
    ]

    with OUTPUT_FILE.open(
        "w",
        newline="",
        encoding="utf-8",
    ) as csv_file:

        writer = csv.DictWriter(
            csv_file,
            fieldnames=columns,
        )

        writer.writeheader()

        # Sort hostnames by request count
        sorted_inventory = sorted(
            inventory.items(),
            key=lambda item: item[1]["request_count"],
            reverse=True,
        )

        for hostname, record in sorted_inventory:

            domain_info = classify_domain(
                hostname,
                ownership,
            )

            writer.writerow({

                "hostname": hostname,

                "classification": domain_info["classification"],

                "owner": domain_info["owner"],

                "purpose": domain_info["purpose"],

                "request_count": record["request_count"],

                "request_body_count": record["request_body_count"],

                "methods": "; ".join(
                    sorted(record["methods"])
                ),

                "statuses": "; ".join(
                    sorted(record["statuses"])
                ),

                "request_body_mime_types": "; ".join(
                    sorted(record["request_body_mime_types"])
                ),

                "response_mime_types": "; ".join(
                    sorted(record["response_mime_types"])
                ),

                "resource_types": "; ".join(
                    sorted(record["resource_types"])
                ),

                "first_seen": record["first_seen"] or "",

                "last_seen": record["last_seen"] or "",
            })

    # ========================================================
    # 7. PRINT SUMMARY
    # ========================================================

    print("\nGemini inventory completed.")

    print(f"Total requests: {total_requests}")

    print(f"Unique hostnames: {len(inventory)}")

    print(f"Output: {OUTPUT_FILE}")

    # --------------------------------------------------------
    # Count requests by classification
    # --------------------------------------------------------

    classification_counts = defaultdict(int)

    for hostname, record in inventory.items():

        info = classify_domain(
            hostname,
            ownership,
        )

        classification_counts[info["classification"]] += (
            record["request_count"]
        )

    print("\nRequest counts by recipient classification:")

    for classification, count in sorted(
        classification_counts.items()
    ):

        print(f"{classification}: {count}")


# ============================================================
# 8. PROGRAM ENTRY POINT
# ============================================================

if __name__ == "__main__":
    main()
