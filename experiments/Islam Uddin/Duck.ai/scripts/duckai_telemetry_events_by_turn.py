
import csv
import json
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path
from urllib.parse import urlparse


# --------------------------------------------------
# 1. Define paths to the experiment data
# --------------------------------------------------

# Find the project root based on this script's location.
ROOT = Path(__file__).resolve().parent.parent

# HAR contains recorded network requests.
HAR_FILE = ROOT / "data" / "raw" / "duckai_multiturn.har"

# CSV contains the approximate start/end time of each prompt.
TIMESTAMP_FILE = (
    ROOT / "data" / "processed" / "duckai_turn_timestamps.csv"
)


# --------------------------------------------------
# 2. Helper function to parse timestamps
# --------------------------------------------------

def parse_time(value):
    """Convert an ISO timestamp into a timezone-aware datetime."""
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


# --------------------------------------------------
# 3. Extract telemetry event names from request paths
# --------------------------------------------------

def get_event_name(path):
    """
    Extract the event name from DuckDuckGo telemetry paths.

    Examples:
      /t/dc_sendPrompt_free -> dc_sendPrompt_free
      /t/dc_chatImpression -> dc_chatImpression
      /e -> generic_event_endpoint

    We use the URL path only and do not print query values
    or request body contents.
    """

    parts = path.strip("/").split("/")

    # Telemetry event paths commonly use /t/<event_name>.
    if len(parts) >= 2 and parts[0] == "t":
        return parts[1]

    # /e is a generic telemetry endpoint.
    if path.rstrip("/") == "/e":
        return "generic_event_endpoint"

    # Keep other paths visible for investigation.
    return "other_endpoint"


# --------------------------------------------------
# 4. Load timestamps and HAR data
# --------------------------------------------------

def main():

    # Load the five recorded turn intervals.
    with open(TIMESTAMP_FILE, "r", encoding="utf-8") as file:
        turns = list(csv.DictReader(file))

    # Load network requests from the HAR file.
    with open(HAR_FILE, "r", encoding="utf-8") as file:
        har = json.load(file)

    entries = har["log"]["entries"]


    # --------------------------------------------------
    # 5. Prepare counters for each turn
    # --------------------------------------------------

    # Store event counts separately for every turn.
    event_counts = defaultdict(Counter)

    # Count telemetry requests that could not be assigned.
    unassigned_telemetry = 0

    # Count all telemetry requests in the capture.
    total_telemetry = 0


    # --------------------------------------------------
    # 6. Assign telemetry requests to turn intervals
    # --------------------------------------------------

    for entry in entries:

        request = entry.get("request", {})
        timestamp = entry.get("startedDateTime", "")

        # Skip entries without a timestamp.
        if not timestamp:
            continue

        request_time = parse_time(timestamp)

        # Read the destination host and URL path.
        url = request.get("url", "")
        parsed_url = urlparse(url)

        host = parsed_url.hostname or ""
        path = parsed_url.path

        # Only analyze the telemetry host.
        if host != "improving.duckduckgo.com":
            continue

        total_telemetry += 1

        # Identify the event name from the URL path.
        event_name = get_event_name(path)

        # Find which recorded turn contains this request.
        matched_turn = None

        for turn in turns:

            start = parse_time(turn["turn_started_utc"])
            end = parse_time(turn["response_completed_utc"])

            if start <= request_time <= end:
                matched_turn = int(turn["turn"])
                break

        # Keep track of telemetry outside the turn windows.
        if matched_turn is None:
            unassigned_telemetry += 1
            continue

        # Increase the count for this event in this turn.
        event_counts[matched_turn][event_name] += 1


    # --------------------------------------------------
    # 7. Print event counts by turn
    # --------------------------------------------------

    print("\n========== TELEMETRY EVENTS BY TURN ==========\n")

    for turn in turns:

        turn_number = int(turn["turn"])
        counts = event_counts[turn_number]

        print(f"TURN {turn_number}")
        print("-" * 40)

        if not counts:
            print("No telemetry events assigned to this turn.")
        else:
            # Display the most frequent event types first.
            for event_name, count in counts.most_common():
                print(f"{event_name}: {count}")

        print(f"Total telemetry requests: {sum(counts.values())}")
        print()


    # --------------------------------------------------
    # 8. Print overall summary
    # --------------------------------------------------

    print("========== OVERALL SUMMARY ==========")

    print(f"Telemetry requests in HAR: {total_telemetry}")
    print(f"Telemetry requests outside turn windows: {unassigned_telemetry}")

    print("\nEvent totals across assigned turns:")

    overall_counts = Counter()

    # Combine event counts from all turns.
    for counts in event_counts.values():
        overall_counts.update(counts)

    for event_name, count in overall_counts.most_common():
        print(f"{event_name}: {count}")

    print("\nAnalysis complete.")


# Run the analysis when this module is executed.
if __name__ == "__main__":
    main()
