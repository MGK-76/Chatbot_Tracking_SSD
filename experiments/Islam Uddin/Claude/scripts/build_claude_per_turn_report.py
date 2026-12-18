
"""
Build a per-turn content exposure report for the standardized Claude session.

Inputs:
- claude_standardized_turn_markers.csv
- claude_prompt_content_matches.csv
- claude_domain_classification.csv

Outputs:
- claude_per_turn_exposure.csv
- claude_non_completion_matches.csv

Important:
- Completion request numbers are mapped to turns using earlier HAR inspection.
- Marker labels identify the prompt where a piece of content originated.
- Repeated generic phrases are not treated as evidence of unique data carryover.
- Marker counts are based on unique labels, not duplicated CSV records.
- This script analyzes detected markers, not encrypted or hidden content.
"""

import csv
from pathlib import Path


TURN_MARKERS_FILE = (
    "data/processed/claude_standardized_turn_markers.csv"
)

CONTENT_MATCHES_FILE = (
    "data/processed/claude_prompt_content_matches.csv"
)

DOMAIN_CLASSIFICATION_FILE = (
    "data/processed/claude_domain_classification.csv"
)

OUTPUT_TURN_REPORT = (
    "data/processed/claude_per_turn_exposure.csv"
)

OUTPUT_OTHER_MATCHES = (
    "data/processed/claude_non_completion_matches.csv"
)


# Completion request numbers identified during HAR inspection.
COMPLETION_REQUESTS = {
    1: 639,
    2: 780,
    3: 810,
    4: 838,
    5: 864
}


# This marker is a repeated general phrase, not a unique identifier.
# It should not be counted as evidence of earlier-prompt carryover.
AMBIGUOUS_MARKERS = {
    "prompt_1_general_phrase"
}


def read_csv_file(file_path):
    """Read a CSV file and return its rows as dictionaries."""

    with open(
        file_path,
        "r",
        encoding="utf-8-sig",
        newline=""
    ) as file:
        return list(csv.DictReader(file))


def write_csv_file(file_path, fieldnames, rows):
    """Write dictionaries to a CSV file."""

    Path(file_path).parent.mkdir(
        parents=True,
        exist_ok=True
    )

    with open(
        file_path,
        "w",
        encoding="utf-8",
        newline=""
    ) as file:
        writer = csv.DictWriter(
            file,
            fieldnames=fieldnames
        )

        writer.writeheader()
        writer.writerows(rows)


def extract_unique_marker_labels(matches):
    """
    Extract unique marker labels from all records for one request.

    Exact prompt-match records may have an empty marker label.
    Duplicate labels are removed.
    """

    unique_labels = set()

    for match in matches:
        raw_labels = match.get(
            "matched_marker_labels",
            ""
        )

        for label in raw_labels.split(";"):
            label = label.strip()

            if label:
                unique_labels.add(label)

    return sorted(unique_labels)


def get_source_prompt_number(label):
    """
    Extract the source prompt number from a marker label.

    Examples:
        prompt_2_email       -> 2
        prompt_3_workplace   -> 3
        prompt_5_reference   -> 5

    Returns None if the label does not follow the expected format.
    """

    parts = label.split("_")

    if len(parts) < 3 or parts[0] != "prompt":
        return None

    try:
        return int(parts[1])
    except ValueError:
        return None


def main():

    # ---------------------------------------------------------
    # 1. Load input datasets
    # ---------------------------------------------------------

    turn_markers = read_csv_file(
        TURN_MARKERS_FILE
    )

    content_matches = read_csv_file(
        CONTENT_MATCHES_FILE
    )

    domain_rows = read_csv_file(
        DOMAIN_CLASSIFICATION_FILE
    )

    # ---------------------------------------------------------
    # 2. Build lookup dictionaries
    # ---------------------------------------------------------

    domain_lookup = {
        row["hostname_or_scheme"]: row
        for row in domain_rows
    }

    turn_lookup = {
        int(row["turn_number"]): row
        for row in turn_markers
    }

    # Group all content-match records by HAR request number.
    matches_by_request = {}

    for match in content_matches:

        request_number = int(
            match["request_number"]
        )

        matches_by_request.setdefault(
            request_number,
            []
        ).append(match)

    # ---------------------------------------------------------
    # 3. Process completion requests
    # ---------------------------------------------------------

    per_turn_rows = []

    completion_request_numbers = set(
        COMPLETION_REQUESTS.values()
    )

    for turn_number, request_number in COMPLETION_REQUESTS.items():

        matches = matches_by_request.get(
            request_number,
            []
        )

        # Get unique marker labels for this request.
        all_markers = extract_unique_marker_labels(
            matches
        )

        # -----------------------------------------------------
        # 3A. Identify current-turn markers
        # -----------------------------------------------------

        current_markers = []

        for label in all_markers:

            source_prompt = get_source_prompt_number(
                label
            )

            if source_prompt == turn_number:
                current_markers.append(label)

        current_marker_detected = bool(
            current_markers
        )

        # -----------------------------------------------------
        # 3B. Identify earlier unique markers
        # -----------------------------------------------------

        earlier_unique_markers = []

        for label in all_markers:

            source_prompt = get_source_prompt_number(
                label
            )

            if (
                source_prompt is not None
                and source_prompt < turn_number
                and label not in AMBIGUOUS_MARKERS
            ):
                earlier_unique_markers.append(label)

        # -----------------------------------------------------
        # 3C. Identify ambiguous/general markers
        # -----------------------------------------------------

        ambiguous_markers = [
            label
            for label in all_markers
            if label in AMBIGUOUS_MARKERS
        ]

        # -----------------------------------------------------
        # 3D. Check exact current prompt match
        # -----------------------------------------------------

        exact_current_match = any(
            match.get("prompt_number") == str(turn_number)
            and match.get(
                "exact_prompt_match",
                ""
            ).lower() == "true"
            for match in matches
        )

        # -----------------------------------------------------
        # 3E. Identify destination information
        # -----------------------------------------------------

        hostnames = sorted({
            match["hostname"]
            for match in matches
            if match.get("hostname")
        })

        hostname = "; ".join(hostnames)

        classifications = sorted({
            domain_lookup.get(
                host,
                {}
            ).get(
                "classification",
                "not_found"
            )
            for host in hostnames
        })

        owners = sorted({
            domain_lookup.get(
                host,
                {}
            ).get(
                "owner",
                "Unknown"
            )
            for host in hostnames
        })

        destination_classification = (
            "; ".join(classifications)
            if classifications
            else "not_found"
        )

        destination_owner = (
            "; ".join(owners)
            if owners
            else "Unknown"
        )

        # -----------------------------------------------------
        # 3F. Get turn timing information
        # -----------------------------------------------------

        timing = turn_lookup.get(
            turn_number,
            {}
        )

        # -----------------------------------------------------
        # 3G. Create report row
        # -----------------------------------------------------

        per_turn_rows.append({

            "turn_number": turn_number,

            "completion_request_number": request_number,

            "submission_started_at_utc": timing.get(
                "submission_started_at_utc",
                ""
            ),

            "response_completed_at_utc": timing.get(
                "response_completed_at_utc",
                ""
            ),

            "hostname": hostname,

            "destination_classification": (
                destination_classification
            ),

            "destination_owner": destination_owner,

            "current_turn_marker_labels": "; ".join(
                current_markers
            ),

            "current_turn_marker_detected": (
                current_marker_detected
            ),

            "exact_current_prompt_match": (
                exact_current_match
            ),

            "earlier_unique_markers_detected": "; ".join(
                earlier_unique_markers
            ),

            "ambiguous_markers_detected": "; ".join(
                ambiguous_markers
            ),

            "all_detected_prompt_markers": "; ".join(
                all_markers
            ),

            "unique_matched_marker_count": len(
                all_markers
            )
        })

    # ---------------------------------------------------------
    # 4. Save per-turn report
    # ---------------------------------------------------------

    turn_fields = [

        "turn_number",

        "completion_request_number",

        "submission_started_at_utc",

        "response_completed_at_utc",

        "hostname",

        "destination_classification",

        "destination_owner",

        "current_turn_marker_labels",

        "current_turn_marker_detected",

        "exact_current_prompt_match",

        "earlier_unique_markers_detected",

        "ambiguous_markers_detected",

        "all_detected_prompt_markers",

        "unique_matched_marker_count"
    ]

    write_csv_file(
        OUTPUT_TURN_REPORT,
        turn_fields,
        per_turn_rows
    )

    # ---------------------------------------------------------
    # 5. Keep non-completion matches separate
    # ---------------------------------------------------------

    other_matches = []

    for request_number, matches in matches_by_request.items():

        if request_number in completion_request_numbers:
            continue

        for match in matches:

            other_matches.append({

                "request_number": request_number,

                "method": match["method"],

                "hostname": match["hostname"],

                "prompt_number": match["prompt_number"],

                "location": match["location"],

                "exact_prompt_match": (
                    match["exact_prompt_match"]
                ),

                "matched_marker_labels": (
                    match["matched_marker_labels"]
                ),

                "note": (
                    "Non-completion request; inspect separately"
                )
            })

    other_fields = [

        "request_number",

        "method",

        "hostname",

        "prompt_number",

        "location",

        "exact_prompt_match",

        "matched_marker_labels",

        "note"
    ]

    write_csv_file(
        OUTPUT_OTHER_MATCHES,
        other_fields,
        other_matches
    )

    # ---------------------------------------------------------
    # 6. Print summary
    # ---------------------------------------------------------

    print("\nClaude Per-Turn Content Exposure Report")
    print("=" * 65)

    print(
        "Turns processed:",
        len(per_turn_rows)
    )

    print(
        "Completion requests:",
        len(completion_request_numbers)
    )

    print(
        "Non-completion match records:",
        len(other_matches)
    )

    print("\nPer-turn marker summary:")
    print("-" * 65)

    for row in per_turn_rows:

        print(
            f"\nTurn {row['turn_number']}"
        )

        print(
            "  Request:",
            row["completion_request_number"]
        )

        print(
            "  Current-turn markers:",
            row["current_turn_marker_labels"] or "None"
        )

        print(
            "  Earlier unique markers:",
            row["earlier_unique_markers_detected"] or "None"
        )

        print(
            "  Ambiguous markers:",
            row["ambiguous_markers_detected"] or "None"
        )

        print(
            "  Unique marker count:",
            row["unique_matched_marker_count"]
        )

        print(
            "  Destination:",
            row["destination_classification"]
        )

    print("\nReports saved:")
    print(OUTPUT_TURN_REPORT)
    print(OUTPUT_OTHER_MATCHES)


if __name__ == "__main__":
    main()
