
import csv
import json

from datetime import datetime, timezone
from pathlib import Path

from playwright.sync_api import sync_playwright


# --------------------------------------------------
# PROJECT PATHS
# --------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parent.parent

PROMPT_FILE = PROJECT_ROOT / "prompts" / "standardized_five_prompts.json"

RAW_DIR = PROJECT_ROOT / "data" / "raw"

PROFILE_DIR = PROJECT_ROOT / ".claude-browser-profile"

RAW_DIR.mkdir(parents=True, exist_ok=True)


# Possible Claude message input elements.
COMPOSER_SELECTOR = (
    'textarea, [role="textbox"], [contenteditable="true"]'
)


# --------------------------------------------------
# HELPER FUNCTIONS
# --------------------------------------------------

def get_timestamp():
    """Return the current UTC timestamp."""
    return datetime.now(timezone.utc).isoformat()


def create_experiment_id():
    """Create a unique experiment identifier."""
    return datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")


def load_prompts():
    """Load the standardized five-turn prompts."""

    with open(PROMPT_FILE, "r", encoding="utf-8") as file:
        data = json.load(file)

    prompts = data["prompts"]

    if len(prompts) != 5:
        raise ValueError(
            f"Expected exactly 5 prompts, found {len(prompts)}."
        )

    return prompts


def inspect_composers(page):
    """Find possible message input elements."""

    composers = page.locator(COMPOSER_SELECTOR)

    print("\nPossible Claude message input elements:")

    for index in range(composers.count()):

        element = composers.nth(index)

        details = element.evaluate("""
            element => ({
                tag: element.tagName,
                role: element.getAttribute("role"),
                placeholder: element.getAttribute("placeholder"),
                aria_label: element.getAttribute("aria-label"),
                contenteditable: element.getAttribute("contenteditable")
            })
        """)

        print(f"\nIndex: {index}")
        print(details)

    return composers.count()


def save_markers(marker_file, markers):
    """Save turn timestamps to CSV."""

    with open(
        marker_file,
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

    HAR_FILE = RAW_DIR / f"claude_{experiment_id}.har"

    MARKER_FILE = RAW_DIR / f"claude_turn_markers_{experiment_id}.csv"

    print("========== CLAUDE FIVE-TURN EXPERIMENT ==========")

    print(f"Available prompts: {len(prompts)}")
    print(f"Experiment ID: {experiment_id}")

    context = None
    markers = []

    try:

        with sync_playwright() as playwright:

            # --------------------------------------------------
            # LAUNCH INSTALLED GOOGLE CHROME
            # --------------------------------------------------

            print("\nLaunching installed Google Chrome...")

            context = playwright.chromium.launch_persistent_context(

                user_data_dir=str(PROFILE_DIR),

                channel="chrome",

                headless=False,

                # Record network traffic.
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
            # OPEN CLAUDE
            # --------------------------------------------------

            print("\nOpening Claude...")

            page.goto(
                "https://claude.ai",
                wait_until="domcontentloaded",
                timeout=60000
            )

            print(f"Current URL: {page.url}")

            print("\nIf necessary:")
            print("1. Log in manually.")
            print("2. Complete security verification normally.")
            print("3. Open a NEW conversation.")

            input("\nPress ENTER when Claude is ready...")

            # --------------------------------------------------
            # FIND MESSAGE INPUT
            # --------------------------------------------------

            composer_count = inspect_composers(page)

            if composer_count == 0:
                raise RuntimeError("No Claude message input found.")

            try:
                composer_index = int(
                    input("\nEnter the index of Claude's message input: ")
                )
            except ValueError:
                raise ValueError("Please enter a valid numeric index.")

            if not 0 <= composer_index < composer_count:
                raise ValueError("Invalid input index.")

            composer = page.locator(
                COMPOSER_SELECTOR
            ).nth(composer_index)

            # --------------------------------------------------
            # SUBMIT FIVE PROMPTS
            # --------------------------------------------------

            print("\nStarting five-turn experiment...")

            for turn_number, prompt in enumerate(prompts, start=1):

                print(f"\n========== TURN {turn_number} ==========")

                print(f"Prompt: {prompt}")

                submitted_at = get_timestamp()

                composer.fill(prompt)
                composer.press("Enter")

                print("Prompt submitted.")

                input(
                    "Wait until Claude finishes responding, "
                    "then press ENTER..."
                )

                completed_at = get_timestamp()

                markers.append({
                    "turn_number": turn_number,
                    "submitted_at_utc": submitted_at,
                    "response_completed_at_utc": completed_at
                })

                # Save progress after every completed turn.
                save_markers(MARKER_FILE, markers)

                print(f"Turn {turn_number} timestamps saved.")

    finally:

        # --------------------------------------------------
        # CLOSE BROWSER AND FINALIZE HAR
        # --------------------------------------------------

        if context is not None:

            print("\nClosing Chrome...")

            context.close()

    # --------------------------------------------------
    # EXPERIMENT SUMMARY
    # --------------------------------------------------

    print("\n========== EXPERIMENT FINISHED ==========")

    print(f"HAR file: {HAR_FILE}")
    print(f"Turn markers: {MARKER_FILE}")
    print(f"Completed turns: {len(markers)}/5")


if __name__ == "__main__":
    main()
