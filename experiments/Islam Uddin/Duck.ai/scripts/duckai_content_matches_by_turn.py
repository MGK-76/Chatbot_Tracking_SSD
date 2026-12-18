
"""Assign Duck.ai synthetic-target match records to conversation turns.

Reads:
- data/raw/duckai_multiturn.har
- data/processed/match_results.csv
- data/processed/duckai_turn_timestamps.csv

Writes aggregate results only; does not print synthetic target values.
"""

import csv
import json
from collections import defaultdict
from datetime import datetime
from pathlib import Path


# Project paths are relative to the project root.
HAR_PATH = Path("data/raw/duckai_multiturn.har")
MATCH_PATH = Path("data/processed/match_results.csv")
TURN_PATH = Path("data/processed/duckai_turn_timestamps.csv")
OUTPUT_PATH = Path("data/processed/duckai_content_matches_by_turn.csv")


def parse_timestamp(value):
    """Convert an ISO timestamp, including UTC offsets, to datetime."""
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def load_turns():
    """Load manually recorded prompt/response time windows."""
    turns = []

    with TURN_PATH.open("r", encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)

        for row in reader:
            turns.append({
                "turn": int(row["turn"]),
                "start": parse_timestamp(row["turn_started_utc"]),
                "end": parse_timestamp(row["response_completed_utc"]),
            })

    return turns


def load_har_request_times():
    """Map 1-based HAR request numbers to request start timestamps."""
    with HAR_PATH.open("r", encoding="utf-8") as file:
        har = json.load(file)

    request_times = {}

    # The matcher records request numbers using 1-based HAR entry order.
    for request_number, entry in enumerate(har["log"]["entries"], start=1):
        request_times[request_number] = parse_timestamp(
            entry["startedDateTime"]
        )

    return request_times


def find_turn(timestamp, turns):
    """Return the turn containing this request timestamp, if any."""
    for turn in turns:
        if turn["start"] <= timestamp <= turn["end"]:
            return turn["turn"]

    # The request may have occurred outside manually timed intervals.
    return None


def main():
    turns = load_turns()
    request_times = load_har_request_times()

    # Store aggregate information by turn.
    stats = defaultdict(lambda: {
        "match_records": 0,
        "matched_requests": set(),
        "categories": set(),
        "third_party_match_records": 0,
    })

    outside_window = 0
    unmatched_request_numbers = 0

    # Read existing matcher output.
    with MATCH_PATH.open("r", encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)

        for row in reader:
            # Only analyze this Duck.ai experiment's HAR.
            if "duckai_multiturn" not in row["har_file"]:
                continue

            request_number = int(row["request_number"])

            # Find the request's timestamp in the HAR.
            timestamp = request_times.get(request_number)

            if timestamp is None:
                unmatched_request_numbers += 1
                continue

            # Assign the request to a manually recorded turn window.
            turn_number = find_turn(timestamp, turns)

            if turn_number is None:
                outside_window += 1
                continue

            result = stats[turn_number]

            # Count match records and remember distinct request IDs.
            result["match_records"] += 1
            result["matched_requests"].add(request_number)

            # Keep category names only, not matched target values.
            result["categories"].add(row["category"])

            # Count third-party matches only when explicitly classified.
            # Unclassified recipients are not assumed to be third parties.
            if row["recipient_classification"].lower() == "third_party":
                result["third_party_match_records"] += 1

    # Prepare aggregate output rows.
    output_rows = []

    print("========== CONTENT MATCHES BY TURN ==========")

    for turn in turns:
        turn_number = turn["turn"]
        result = stats[turn_number]

        row = {
            "turn": turn_number,
            "match_records": result["match_records"],
            "matched_request_count": len(result["matched_requests"]),
            "matched_categories": ";".join(sorted(result["categories"])),
            "third_party_match_records":
                result["third_party_match_records"],
        }

        output_rows.append(row)
        print(row)

    # Save aggregate data for later analysis or visualization.
    with OUTPUT_PATH.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(
            file,
            fieldnames=[
                "turn",
                "match_records",
                "matched_request_count",
                "matched_categories",
                "third_party_match_records",
            ],
        )
        writer.writeheader()
        writer.writerows(output_rows)

    print(f"\nMatches outside turn windows: {outside_window}")
    print(f"Request numbers not found in HAR: {unmatched_request_numbers}")
    print(f"CSV saved to: {OUTPUT_PATH}")


if __name__ == "__main__":
    main()
