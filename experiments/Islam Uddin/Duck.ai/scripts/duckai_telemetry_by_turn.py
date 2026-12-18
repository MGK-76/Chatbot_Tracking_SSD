
"""Summarize Duck.ai generic telemetry by conversation turn.

Uses HAR timestamps and the manually recorded turn intervals.
Prints and saves aggregate metadata only; never prints field values
such as prompt text, model names, or account-tier values.
"""

import csv
import json
import statistics
from pathlib import Path
from urllib.parse import urlsplit

# Input files created by the Duck.ai capture experiment.
HAR_PATH = Path("data/raw/duckai_multiturn.har")
TIMESTAMPS_PATH = Path("data/processed/duckai_turn_timestamps.csv")

# Save the turn-level summary here.
OUTPUT_PATH = Path("data/processed/duckai_telemetry_by_turn.csv")

# Generic telemetry endpoint.
TARGET_HOST = "improving.duckduckgo.com"
TARGET_PATH = "/e"

# Boolean fields useful for understanding feature usage.
BOOLEAN_FIELDS = [
    "has_text_pasted",
    "used_reasoning",
    "user_requested_web_search",
    "user_requested_image_generation",
    "model_switched",
]


def parse_timestamp(value):
    """Convert an ISO timestamp to a timezone-aware datetime."""
    from datetime import datetime

    # Convert trailing Z to an explicit UTC offset.
    value = value.replace("Z", "+00:00")
    return datetime.fromisoformat(value)


def load_turns():
    """Read the manually recorded start/end time for each turn."""
    turns = []

    with TIMESTAMPS_PATH.open(
        "r", encoding="utf-8-sig", newline=""
    ) as file:
        reader = csv.DictReader(file)

        for row in reader:
            turns.append({
                "turn": int(row["turn"]),
                "start": parse_timestamp(row["turn_started_utc"]),
                "end": parse_timestamp(row["response_completed_utc"]),
            })

    return turns


def extract_metadata(entry):
    """Return parsed feature metadata and request body size."""
    request = entry.get("request", {})
    body_text = request.get("postData", {}).get("text", "")

    # Measure captured body size in bytes.
    body_bytes = len(body_text.encode("utf-8"))

    if not body_text:
        return None, body_bytes

    try:
        body = json.loads(body_text)
    except json.JSONDecodeError:
        return None, body_bytes

    # Extract the nested feature metadata.
    ext = (
        body.get("feature", {})
        .get("data", {})
        .get("ext", {})
    )

    return ext, body_bytes


def main():
    """Assign telemetry events to turns and save aggregate results."""
    turns = load_turns()

    # Load the HAR captured during the experiment.
    har = json.loads(HAR_PATH.read_text(encoding="utf-8"))
    entries = har.get("log", {}).get("entries", [])

    # Initialize one summary record for each turn.
    summaries = {}

    for turn in turns:
        summaries[turn["turn"]] = {
            "turn": turn["turn"],
            "generic_events": 0,
            "body_bytes": 0,
            "timing_first_token": [],
            "timing_last_token": [],
            "true_flags": Counter(),
        }

    # Examine each HAR request.
    for entry in entries:
        request = entry.get("request", {})
        parsed_url = urlsplit(request.get("url", ""))

        # Keep only the generic telemetry endpoint.
        if (
            parsed_url.hostname != TARGET_HOST
            or parsed_url.path != TARGET_PATH
        ):
            continue

        # Parse the request timestamp.
        timestamp_text = entry.get("startedDateTime")
        if not timestamp_text:
            continue

        request_time = parse_timestamp(timestamp_text)

        # Find the turn interval containing this request.
        matched_turn = None

        for turn in turns:
            if turn["start"] <= request_time <= turn["end"]:
                matched_turn = turn["turn"]
                break

        # Ignore startup events outside the manually recorded turns.
        if matched_turn is None:
            continue

        ext, body_bytes = extract_metadata(entry)
        summary = summaries[matched_turn]

        summary["generic_events"] += 1
        summary["body_bytes"] += body_bytes

        if not isinstance(ext, dict):
            continue

        # Count True flags without printing their actual event values.
        for field in BOOLEAN_FIELDS:
            if ext.get(field) is True:
                summary["true_flags"][field] += 1

        # Collect timing values for aggregate statistics.
        first = ext.get("time_to_first_token")
        last = ext.get("time_to_last_token")

        if isinstance(first, (int, float)) and not isinstance(first, bool):
            summary["timing_first_token"].append(first)

        if isinstance(last, (int, float)) and not isinstance(last, bool):
            summary["timing_last_token"].append(last)

    # Convert summaries into CSV-friendly rows.
    output_rows = []

    for turn_number in sorted(summaries):
        summary = summaries[turn_number]

        first_values = summary["timing_first_token"]
        last_values = summary["timing_last_token"]

        row = {
            "turn": turn_number,
            "generic_events": summary["generic_events"],
            "body_bytes": summary["body_bytes"],
            "first_token_timing_count": len(first_values),
            "first_token_timing_median": (
                statistics.median(first_values) if first_values else ""
            ),
            "last_token_timing_count": len(last_values),
            "last_token_timing_median": (
                statistics.median(last_values) if last_values else ""
            ),
        }

        # Add the number of True flags for each selected feature.
        for field in BOOLEAN_FIELDS:
            row[f"{field}_true_count"] = summary["true_flags"][field]

        output_rows.append(row)

    # Ensure the output directory exists.
    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)

    # Write the aggregate results to CSV.
    if output_rows:
        with OUTPUT_PATH.open(
            "w", encoding="utf-8", newline=""
        ) as file:
            writer = csv.DictWriter(
                file, fieldnames=list(output_rows[0].keys())
            )
            writer.writeheader()
            writer.writerows(output_rows)

    print("========== TELEMETRY BY TURN ==========")

    for row in output_rows:
        print(row)

    print(f"\nCSV saved to: {OUTPUT_PATH}")
    print("Only aggregate metadata was written.")


# Counter is used to count True feature flags.
from collections import Counter

if __name__ == "__main__":
    main()
