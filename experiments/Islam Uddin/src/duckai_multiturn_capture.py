
import csv
import json

from pathlib import Path
from datetime import datetime, timezone

from playwright.sync_api import sync_playwright


# --------------------------------------------------
# PROJECT PATHS
# --------------------------------------------------

ROOT = Path(__file__).resolve().parent.parent

PROMPT_FILE = ROOT / "prompts" / "standardized_five_prompts.json"

RAW_DIR = ROOT / "data" / "raw"
PROCESSED_DIR = ROOT / "data" / "processed"

PROFILE_DIR = ROOT / ".duckai-browser-profile"

RAW_DIR.mkdir(parents=True, exist_ok=True)
PROCESSED_DIR.mkdir(parents=True, exist_ok=True)


# --------------------------------------------------
# HELPER FUNCTIONS
# --------------------------------------------------

def timestamp():
    """Return current UTC timestamp."""
    return datetime.now(timezone.utc).isoformat()


def create_experiment_id():
    """Create a unique experiment identifier."""
    return datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")


def load_prompts():
    """Load standardized five-turn prompts."""

    with open(PROMPT_FILE, "r", encoding="utf-8") as file:
        data = json.load(file)

    prompts = data["prompts"]

    if len(prompts) != 5:
        raise ValueError(
            f"Expected exactly 5 prompts, found {len(prompts)}."
        )

    return prompts


def save_markers(csv_file, markers):
    """Save completed turn timestamps."""

    with open(
        csv_file,
        "w",
        newline="",
        encoding="utf-8"
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=[
                "turn_number",
                "submitted_at_utc",
                "response_completed_at_utc"
            ]
        )

        writer.writeheader()
        writer.writerows(markers)


# --------------------------------------------------
# MAIN EXPERIMENT
# --------------------------------------------------

def main():

    prompts = load_prompts()

    experiment_id = create_experiment_id()

    HAR_FILE = RAW_DIR / f"duckai_{experiment_id}.har"

    CSV_FILE = PROCESSED_DIR / f"duckai_turn_timestamps_{experiment_id}.csv"

    print("========== DUCK.AI FIVE-TURN EXPERIMENT ==========")

    print(f"Available prompts: {len(prompts)}")
    print(f"Experiment ID: {experiment_id}")

    markers = []
    context = None

    try:

        with sync_playwright() as playwright:

            # --------------------------------------------------
            # LAUNCH CHROMIUM
            # --------------------------------------------------

            print("\nLaunching Chromium...")

            context = playwright.chromium.launch_persistent_context(
                user_data_dir=str(PROFILE_DIR),
                headless=False,
                record_har_path=str(HAR_FILE),
                record_har_mode="full",
                record_har_content="embed"
            )

            page = (
                context.pages[0]
                if context.pages
                else context.new_page()
            )

            # --------------------------------------------------
            # OPEN DUCK.AI
            # --------------------------------------------------

            print("\nOpening Duck.ai...")

            page.goto(
                "https://duck.ai/",
                wait_until="domcontentloaded",
                timeout=60000
            )

            print(f"Current URL: {page.url}")

            print("\nIf necessary, complete login or verification normally.")

            input(
                "\nOpen a NEW Duck.ai conversation. "
                "Press ENTER when ready..."
            )

            # --------------------------------------------------
            # SUBMIT FIVE PROMPTS MANUALLY
            # --------------------------------------------------

            print("\nStarting five-turn experiment...")

            for turn_number, prompt in enumerate(prompts, start=1):

                print(f"\n{'=' * 60}")
                print(f"TURN {turn_number}")
                print("=" * 60)

                print("\nPrompt:")
                print(prompt)

                input(
                    "\nCopy and submit this prompt in Duck.ai. "
                    "After submitting it, press ENTER here..."
                )

                submitted_at = timestamp()

                input(
                    "Wait until Duck.ai finishes responding, "
                    "then press ENTER here..."
                )

                completed_at = timestamp()

                markers.append({
                    "turn_number": turn_number,
                    "submitted_at_utc": submitted_at,
                    "response_completed_at_utc": completed_at
                })

                # Save progress after every turn.
                save_markers(CSV_FILE, markers)

                print(f"Turn {turn_number} recorded.")

    finally:

        # --------------------------------------------------
        # CLOSE BROWSER AND FINALIZE HAR
        # --------------------------------------------------

        if context is not None:

            print("\nClosing browser and finalizing HAR...")

            context.close()

    # --------------------------------------------------
    # EXPERIMENT SUMMARY
    # --------------------------------------------------

    print("\n========== EXPERIMENT FINISHED ==========")

    print(f"HAR file: {HAR_FILE}")
    print(f"Turn timestamps: {CSV_FILE}")
    print(f"Completed turns: {len(markers)}/5")


if __name__ == "__main__":
    main()
