
"""Plot aggregate Duck.ai content and telemetry results by turn."""

import csv
from pathlib import Path

import matplotlib.pyplot as plt

# Read the combined results created by the previous script.
INPUT_PATH = Path("data/processed/duckai_combined_turn_results.csv")

# Save graphs in the project results folder.
OUTPUT_DIR = Path("results")
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


def load_results():
    """Load combined CSV rows and convert numeric columns."""
    rows = []

    with INPUT_PATH.open("r", encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)

        for row in reader:
            # Convert CSV strings into numbers for plotting.
            rows.append({
                "turn": int(row["turn"]),
                "content_matches": int(row["content_match_records"]),
                "telemetry_events": int(row["generic_telemetry_events"]),
                "telemetry_bytes": int(
                    row["generic_telemetry_body_bytes"]
                ),
            })

    return rows


def save_line_chart(turns, values, title, y_label, filename):
    """Create and save one simple line chart."""
    plt.figure(figsize=(8, 5))

    # Plot the measurement against conversation turn.
    plt.plot(turns, values, marker="o")

    # Add labels and a descriptive title.
    plt.title(title)
    plt.xlabel("Conversation Turn")
    plt.ylabel(y_label)

    # Show every recorded turn on the horizontal axis.
    plt.xticks(turns)
    plt.grid(True, alpha=0.3)

    # Save the graph and close it to release resources.
    output_path = OUTPUT_DIR / filename
    plt.tight_layout()
    plt.savefig(output_path, dpi=300)
    plt.close()

    print(f"Saved graph: {output_path}")


def main():
    # Load the combined measurements.
    rows = load_results()

    # Extract each metric into its own list.
    turns = [row["turn"] for row in rows]
    content_matches = [row["content_matches"] for row in rows]
    telemetry_events = [row["telemetry_events"] for row in rows]
    telemetry_bytes = [row["telemetry_bytes"] for row in rows]

    # Graph 1: detected synthetic-target matches per turn.
    save_line_chart(
        turns,
        content_matches,
        "Synthetic Target Match Records by Turn",
        "Match Records",
        "duckai_content_matches_by_turn.png",
    )

    # Graph 2: generic telemetry request count per turn.
    save_line_chart(
        turns,
        telemetry_events,
        "Generic Telemetry Events by Turn",
        "Generic Telemetry Events",
        "duckai_telemetry_events_by_turn.png",
    )

    # Graph 3: generic telemetry request-body size per turn.
    save_line_chart(
        turns,
        telemetry_bytes,
        "Generic Telemetry Request Body Size by Turn",
        "Request Body Bytes",
        "duckai_telemetry_bytes_by_turn.png",
    )


if __name__ == "__main__":
    main()
