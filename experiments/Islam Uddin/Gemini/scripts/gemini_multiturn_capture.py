
"""
Gemini standardized multi-turn capture.

- Loads the exact five prompts from the project JSON file.
- Opens a visible Chromium browser using a separate persistent profile.
- Allows manual Gemini sign-in.
- Records browser traffic in a HAR file.
- Records submission and response-completion timestamps.
- Does not print or save raw request headers, cookies, or bodies separately.
"""

import csv
import json
from datetime import datetime, timezone
from pathlib import Path

from playwright.sync_api import sync_playwright, TimeoutError as PlaywrightTimeoutError


# --------------------------------------------------
# 1. Project paths
# --------------------------------------------------

ROOT = Path(__file__).resolve().parent.parent

PROMPT_FILE = ROOT / "prompts" / "standardized_five_prompts.json"

RAW_DIR = ROOT / "data" / "raw"
PROCESSED_DIR = ROOT / "data" / "processed"

PROFILE_DIR = ROOT / ".gemini-browser-profile"

HAR_FILE = RAW_DIR / "gemini_standardized.har"
MARKER_FILE = PROCESSED_DIR / "gemini_turn_markers.csv"

GEMINI_URL = "https://gemini.google.com/"


# --------------------------------------------------
# 2. Helper functions
# --------------------------------------------------

def utc_now():
    """Return the current UTC time in ISO format."""
    return datetime.now(timezone.utc).isoformat()


def load_prompts():
    """Load the five standardized prompts without modifying them."""

    with open(PROMPT_FILE, "r", encoding="utf-8") as file:
        data = json.load(file)

    prompts = data.get("prompts")

    if not isinstance(prompts, list) or len(prompts) != 5:
        raise ValueError(
            "The prompt JSON must contain exactly five prompts."
        )

    if not all(isinstance(prompt, str) and prompt.strip()
               for prompt in prompts):
        raise ValueError("Every prompt must be a non-empty string.")

    return prompts


def find_composer(page):
    """
    Find a visible Gemini message composer.

    Gemini's interface may change, so several selectors are checked.
    """

    selectors = [
        "rich-textarea [contenteditable='true']",
        "div[contenteditable='true'][role='textbox']",
        "textarea",
    ]

    for selector in selectors:
        locator = page.locator(selector)

        for index in range(locator.count()):
            candidate = locator.nth(index)

            try:
                if candidate.is_visible():
                    return candidate
            except Exception:
                continue

    return None


def find_send_button(page):
    """Find a visible Send button."""

    candidates = [
        page.get_by_role("button", name="Send message"),
        page.get_by_role("button", name="Send"),
        page.locator("button[aria-label='Send message']"),
        page.locator("button[aria-label='Send']"),
    ]

    for locator in candidates:
        try:
            for index in range(locator.count()):
                candidate = locator.nth(index)

                if candidate.is_visible() and candidate.is_enabled():
                    return candidate

        except Exception:
            continue

    return None


def save_marker(row):
    """Append one safe turn record to the CSV file."""

    file_exists = MARKER_FILE.exists()

    with open(
        MARKER_FILE,
        "a",
        newline="",
        encoding="utf-8"
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=[
                "turn_number",
                "submit_time_utc",
                "response_confirmed_time_utc",
                "status",
            ],
        )

        if not file_exists:
            writer.writeheader()

        writer.writerow(row)


# --------------------------------------------------
# 3. Main capture procedure
# --------------------------------------------------

def main():

    RAW_DIR.mkdir(parents=True, exist_ok=True)
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)

    # Avoid accidentally overwriting an earlier experiment.
    if HAR_FILE.exists() or MARKER_FILE.exists():
        raise FileExistsError(
            "A Gemini capture output already exists. "
            "Rename or archive the existing files before starting."
        )

    prompts = load_prompts()

    print("\nGemini standardized capture")
    print("---------------------------")
    print("Prompts loaded:", len(prompts))
    print("HAR output:", HAR_FILE)
    print("Turn markers:", MARKER_FILE)

    with sync_playwright() as playwright:

        context = None

        try:
            # Open a separate persistent browser profile.
            context = playwright.chromium.launch_persistent_context(
                user_data_dir=str(PROFILE_DIR),
                headless=False,
                channel="chrome",
                accept_downloads=False,
                record_har_path=str(HAR_FILE),
                record_har_content="embed",
            )

            page = context.pages[0] if context.pages else context.new_page()

            print("\nOpening Gemini...")
            page.goto(
                GEMINI_URL,
                wait_until="domcontentloaded",
                timeout=60000,
            )

            print("\nComplete the following steps in Chromium:")
            print("1. Sign in to Gemini manually if required.")
            print("2. Complete any normal security checks.")
            print("3. Open a new Gemini conversation.")
            input("\nWhen Gemini is ready, press Enter here...")

            if "gemini.google.com" not in page.url:
                raise RuntimeError(
                    "The browser is not currently on Gemini."
                )

            print("\nStarting the five-prompt experiment.")

            for turn_number, prompt in enumerate(prompts, start=1):

                print(f"\n========== TURN {turn_number} ==========")
                print("Prompt length:", len(prompt), "characters")

                composer = find_composer(page)

                if composer is None:
                    print("Could not identify the Gemini composer.")
                    print("Please inspect the browser before continuing.")
                    raise RuntimeError("Gemini composer not found.")

                # Insert the exact prompt from the JSON file.
                composer.fill(prompt)

                input(
                    "Check that the complete prompt is visible in Gemini. "
                    "Press Enter here to submit it..."
                )

                send_button = find_send_button(page)

                if send_button is None:
                    print("Send button was not identified.")
                    print("Please inspect the browser. Do not submit manually.")
                    raise RuntimeError("Gemini Send button not found.")

                submit_time = utc_now()

                send_button.click()

                print("Prompt submitted.")
                print("Wait until Gemini finishes its response.")

                input(
                    "After the response is fully complete, "
                    "press Enter here..."
                )

                response_time = utc_now()

                save_marker({
                    "turn_number": turn_number,
                    "submit_time_utc": submit_time,
                    "response_confirmed_time_utc": response_time,
                    "status": "user_confirmed",
                })

                print(f"Turn {turn_number} recorded successfully.")

            print("\nAll five turns have been completed.")

        finally:
            if context is not None:
                print("\nClosing browser and finalizing HAR...")
                try:
                    context.close()
                except Exception as error:
                    print(
                        "Browser cleanup warning:",
                        type(error).__name__
                    )

    print("\nCapture session finished.")
    print("Check the HAR and marker files before analysis.")


if __name__ == "__main__":
    main()
