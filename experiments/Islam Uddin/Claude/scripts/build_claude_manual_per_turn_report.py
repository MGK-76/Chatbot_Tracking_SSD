
import csv
import json
from collections import defaultdict
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parent.parent

INPUT_FILE = (
    PROJECT_ROOT
    / "data"
    / "processed"
    / "claude_manual_exposure_matches.csv"
)

OUTPUT_DIR = PROJECT_ROOT / "data" / "processed"

REPORT_FILE = OUTPUT_DIR / "claude_manual_per_turn_exposure.csv"
NON_COMPLETION_FILE = OUTPUT_DIR / "claude_manual_non_completion_matches.csv"
SUMMARY_FILE = OUTPUT_DIR / "claude_manual_per_turn_summary.json"


# These request numbers were identified as the five completion requests.
TURN_REQUESTS = {
    1: 11,
    2: 177,
    3: 206,
    4: 231,
    5: 256
}


def read_matches():
    with open(INPUT_FILE, "r", encoding="utf-8", newline="") as file:
        return list(csv.DictReader(file))


def unique_labels(records):
    return sorted({
        record["marker_label"]
        for record in records
    })


def join_labels(labels):
    return "; ".join(labels) if labels else "None"


def main():

    if not INPUT_FILE.exists():
        print("Input file not found:", INPUT_FILE)
        return

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    matches = read_matches()

    report_rows = []
    non_completion_rows = []

    total_current_markers = 0
    total_prior_full_prompts = 0
    total_prior_distinctive_markers = 0

    for turn_number, request_number in TURN_REQUESTS.items():

        request_matches = [
            row for row in matches
            if int(row["request_number"]) == request_number
        ]

        if not request_matches:
            print(f"Warning: No matches found for Turn {turn_number}")
            continue

        hostname = request_matches[0]["hostname"]
        status = request_matches[0]["status"]

        labels = unique_labels(request_matches)

        current_labels = []
        prior_full_prompts = []
        prior_distinctive_markers = []
        ambiguous_labels = []

        for label in labels:

            # Generic phrase: not reliable evidence of carryover.
            if label == "prompt_1_general_phrase":
                ambiguous_labels.append(label)
                continue

            # The first-name marker also occurs in Prompt 5.
            # In Turn 5, classify it as an overlap with the current prompt.
            if label == "prompt_2_first_name" and turn_number == 5:
                ambiguous_labels.append(
                    "prompt_2_first_name (overlaps current Prompt 5)"
                )
                continue

            # Identify which prompt a marker belongs to.
            if label.startswith("prompt_"):

                try:
                    source_prompt = int(label.split("_")[1])
                except (ValueError, IndexError):
                    continue

                # Full prompt text.
                if label.endswith("_full_text"):

                    if source_prompt == turn_number:
                        current_labels.append(label)

                    elif source_prompt < turn_number:
                        prior_full_prompts.append(label)

                    continue

                # Individual marker.
                if source_prompt == turn_number:
                    current_labels.append(label)

                elif source_prompt < turn_number:
                    prior_distinctive_markers.append(label)

        total_current_markers += len(current_labels)
        total_prior_full_prompts += len(prior_full_prompts)
        total_prior_distinctive_markers += len(
            prior_distinctive_markers
        )

        report_rows.append({
            "turn": turn_number,
            "request_number": request_number,
            "hostname": hostname,
            "status": status,
            "current_turn_matches": join_labels(current_labels),
            "earlier_full_prompts_detected": join_labels(
                prior_full_prompts
            ),
            "earlier_distinctive_markers_detected": join_labels(
                prior_distinctive_markers
            ),
            "ambiguous_overlaps": join_labels(ambiguous_labels),
            "current_match_count": len(current_labels),
            "earlier_full_prompt_count": len(prior_full_prompts),
            "earlier_distinctive_marker_count": len(
                prior_distinctive_markers
            )
        })

    # Keep all matches that do not belong to the five completion requests.
    completion_request_numbers = set(TURN_REQUESTS.values())

    for row in matches:
        if int(row["request_number"]) not in completion_request_numbers:
            non_completion_rows.append(row)

    # Save per-turn report.
    report_fields = [
        "turn",
        "request_number",
        "hostname",
        "status",
        "current_turn_matches",
        "earlier_full_prompts_detected",
        "earlier_distinctive_markers_detected",
        "ambiguous_overlaps",
        "current_match_count",
        "earlier_full_prompt_count",
        "earlier_distinctive_marker_count"
    ]

    with open(REPORT_FILE, "w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=report_fields)
        writer.writeheader()
        writer.writerows(report_rows)

    # Save non-completion matches separately.
    non_completion_fields = list(matches[0].keys()) if matches else []

    with open(
        NON_COMPLETION_FILE,
        "w",
        newline="",
        encoding="utf-8"
    ) as file:

        if non_completion_fields:
            writer = csv.DictWriter(
                file,
                fieldnames=non_completion_fields
            )
            writer.writeheader()
            writer.writerows(non_completion_rows)

    summary = {
        "capture": "claude_standardized_manual.har",
        "completion_requests": TURN_REQUESTS,
        "turns_in_report": len(report_rows),
        "total_current_match_labels": total_current_markers,
        "total_earlier_full_prompt_matches": total_prior_full_prompts,
        "total_earlier_distinctive_marker_matches": (
            total_prior_distinctive_markers
        ),
        "non_completion_match_records": len(non_completion_rows),
        "interpretation": (
            "Recognizable text was detected in outgoing request fields. "
            "Earlier full-prompt matches indicate conversation-context "
            "transmission to the Claude platform. They do not establish "
            "persistent memory or third-party disclosure. Absence of a "
            "marker does not prove absence of retained information."
        ),
        "report_file": str(REPORT_FILE.relative_to(PROJECT_ROOT)),
        "non_completion_file": str(
            NON_COMPLETION_FILE.relative_to(PROJECT_ROOT)
        )
    }

    with open(SUMMARY_FILE, "w", encoding="utf-8") as file:
        json.dump(summary, file, indent=4)

    # Safe terminal output.
    print("\n========== CLAUDE MANUAL PER-TURN REPORT ==========")

    for row in report_rows:
        print(f"\nTurn {row['turn']} (Request {row['request_number']})")
        print("Current matches:", row["current_turn_matches"])
        print(
            "Earlier full prompts:",
            row["earlier_full_prompts_detected"]
        )
        print(
            "Earlier distinctive markers:",
            row["earlier_distinctive_markers_detected"]
        )
        print("Ambiguous overlaps:", row["ambiguous_overlaps"])

    print("\nNon-completion match records:", len(non_completion_rows))

    print("\nSaved files:")
    print("Per-turn report:", REPORT_FILE)
    print("Non-completion matches:", NON_COMPLETION_FILE)
    print("Summary:", SUMMARY_FILE)


if __name__ == "__main__":
    main()

