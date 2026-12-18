import csv
import json
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlparse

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
    return datetime.now(timezone.utc).isoformat()


def create_experiment_id():
    return datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")


def load_first_prompt():
    """Load only prompt 1 for the one-turn baseline."""

    with PROMPT_FILE.open("r", encoding="utf-8") as file:
        data = json.load(file)

    prompts = data.get("prompts", [])

    if not prompts:
        raise ValueError("No prompts found in the prompt file.")

    prompt = prompts[0]

    if not isinstance(prompt, str) or not prompt.strip():
        raise ValueError("The first prompt is empty or invalid.")

    return prompt.strip()


def save_timestamp(csv_file, marker):
    """Save the single baseline turn timestamp."""

    with csv_file.open(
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
        writer.writerow(marker)


def inspect_har(har_file, prompt):
    """Generate basic capture statistics after HAR finalization."""

    if not har_file.exists():
        return {
            "har_exists": False,
            "total_requests": 0,
            "unique_hostnames": [],
            "methods": {},
            "http_statuses": {},
            "prompt_found_in_request": False,
        }

    with har_file.open("r", encoding="utf-8") as file:
        har = json.load(file)

    entries = har.get("log", {}).get("entries", [])

    hosts = Counter()
    methods = Counter()
    statuses = Counter()
    prompt_found = False

    for entry in entries:
        request = entry.get("request", {})
        response = entry.get("response", {})

        parsed = urlparse(request.get("url", ""))

        hostname = parsed.hostname or "unknown"

        hosts[hostname] += 1
        methods[request.get("method", "UNKNOWN")] += 1
        statuses[str(response.get("status", 0))] += 1

        searchable_text = request.get("url", "")

        post_data = request.get("postData", {})
        searchable_text += post_data.get("text", "")

        if prompt.lower() in searchable_text.lower():
            prompt_found = True

    return {
        "har_exists": True,
        "total_requests": len(entries),
        "unique_hostnames": sorted(hosts.keys()),
        "requests_per_hostname": dict(hosts),
        "methods": dict(methods),
        "http_statuses": dict(statuses),
        "prompt_found_in_request": prompt_found,
    }


# --------------------------------------------------
# MAIN EXPERIMENT
# --------------------------------------------------


def main():

    prompt = load_first_prompt()
    experiment_id = create_experiment_id()

    har_file = RAW_DIR / (
        f"duckai_one_turn_baseline_{experiment_id}.har"
    )
    csv_file = PROCESSED_DIR / (
        f"duckai_one_turn_baseline_timestamps_{experiment_id}.csv"
    )
    summary_file = PROCESSED_DIR / (
        f"duckai_one_turn_baseline_summary_{experiment_id}.json"
    )

    marker = {
        "turn_number": 1,
        "submitted_at_utc": "",
        "response_completed_at_utc": ""
    }

    context = None
    capture_status = "not_started"
    error_message = None

    print("========== DUCK.AI ONE-TURN BASELINE ==========")
    print(f"Experiment ID: {experiment_id}")
    print("Number of prompts: 1")
    print(f"Prompt: {prompt}")

    try:

        with sync_playwright() as playwright:

            print("\nLaunching Chromium...")

            context = playwright.chromium.launch_persistent_context(
                user_data_dir=str(PROFILE_DIR),
                headless=False,
                record_har_path=str(har_file),
                record_har_mode="full",
                record_har_content="embed"
            )

            try:

                page = (
                    context.pages[0]
                    if context.pages
                    else context.new_page()
                )

                print("\nOpening Duck.ai...")

                page.goto(
                    "https://duck.ai/",
                    wait_until="domcontentloaded",
                    timeout=60000
                )

                print(f"Current URL: {page.url}")

                input(
                    "\nComplete login or verification if necessary. "
                    "Open a NEW Duck.ai conversation. "
                    "Press ENTER when ready..."
                )

                print("\n========== BASELINE TURN 1 ==========")
                print("\nSubmit this single prompt in Duck.ai:")
                print(prompt)

                input(
                    "\nSubmit the prompt in Duck.ai. "
                    "Immediately after submission, press ENTER here..."
                )

                marker["submitted_at_utc"] = timestamp()

                print("\nWait until Duck.ai finishes its response.")

                input(
                    "When the response is fully complete, "
                    "press ENTER here..."
                )

                marker["response_completed_at_utc"] = timestamp()

                capture_status = "user_confirmed_complete"

                print("\nOne-turn response completion recorded.")

            finally:

                # IMPORTANT:
                # Close the browser BEFORE Playwright stops.

                if context is not None:

                    print("\nClosing browser and finalizing HAR...")

                    try:
                        context.close()
                    except Exception as error:
                        capture_status = "finalization_error"
                        error_message = str(error)
                    finally:
                        context = None

    except KeyboardInterrupt:

        capture_status = "interrupted"
        error_message = "Capture interrupted by user."

        print("\nCapture interrupted.")

    except Exception as error:

        capture_status = "failed"
        error_message = str(error)

        print(f"\nCapture error: {error}")

    if marker["submitted_at_utc"]:
        save_timestamp(csv_file, marker)

    try:
        har_statistics = inspect_har(har_file, prompt)
    except Exception as error:
        har_statistics = {
            "har_exists": har_file.exists(),
            "inspection_error": str(error)
        }

    summary = {
        "experiment": "Duck.ai one-turn baseline",
        "experiment_id": experiment_id,
        "prompt_count": 1,
        "prompt": prompt,
        "capture_status": capture_status,
        "error": error_message,
        "har_file": har_file.name,
        "timestamp_file": csv_file.name,
        "timestamps": marker,
        "har_statistics": har_statistics,
    }

    with summary_file.open("w", encoding="utf-8") as file:
        json.dump(summary, file, indent=4)

    print("\n========== CAPTURE SUMMARY ==========")
    print(f"Capture status: {capture_status}")
    print(f"HAR file: {har_file}")
    print(f"Timestamp CSV: {csv_file}")
    print(f"Summary JSON: {summary_file}")

    if har_statistics:
        print(
            "HAR requests: "
            f"{har_statistics.get('total_requests', 'Unavailable')}"
        )

    print("\nKeep these files private. Do not publish raw HAR data.")


if __name__ == "__main__":
    main()
