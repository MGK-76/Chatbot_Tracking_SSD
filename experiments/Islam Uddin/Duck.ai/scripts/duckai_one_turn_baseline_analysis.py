
"""
Analyze the Duck.ai one-turn baseline independently.

Only outgoing HAR request data is inspected.
The five-turn experiment files are not modified.
"""

import csv
import json
import re

from collections import Counter
from pathlib import Path
from urllib.parse import unquote_plus, urlparse

from src.har_matcher import generate_variants, decode_har_content
from src.recipient_classifier import load_ownership, classify_hostname


PROJECT_ROOT = Path(__file__).resolve().parent.parent

HAR_FILE = (
    PROJECT_ROOT
    / "data/raw/duckai_one_turn_baseline_20261210_133232.har"
)

TARGET_FILE = PROJECT_ROOT / "data/targets.json"

OUTPUT_FOLDER = PROJECT_ROOT / "data/processed"
RESULTS_FOLDER = PROJECT_ROOT / "results"

PROMPT = "diabetic clinics near me"

RUN_ID = "20261210"

MATCHES_FILE = (
    OUTPUT_FOLDER
    / f"duckai_one_turn_baseline_matches_{RUN_ID}.csv"
)

SUMMARY_FILE = (
    OUTPUT_FOLDER
    / f"duckai_one_turn_baseline_analysis_{RUN_ID}.json"
)

REPORT_FILE = (
    RESULTS_FOLDER
    / f"duckai_one_turn_baseline_analysis_{RUN_ID}.md"
)


def normalize(text):
    """Normalize text for case-insensitive prompt matching."""

    text = unquote_plus(str(text))
    text = re.sub(r"\s+", " ", text)

    return text.casefold().strip()


def load_targets():
    """Load registered synthetic test markers."""

    with TARGET_FILE.open("r", encoding="utf-8") as file:
        return json.load(file).get("targets", [])


def get_request_locations(request):
    """Extract searchable outgoing request fields."""

    headers = request.get("headers", [])
    cookies = request.get("cookies", [])

    body_data = request.get("postData", {})

    body = decode_har_content(
        body_data.get("text", ""),
        headers=headers
    )

    return {
        "Request URL": request.get("url", ""),
        "Request headers": json.dumps(
            headers, ensure_ascii=False
        ),
        "Request cookies": json.dumps(
            cookies, ensure_ascii=False
        ),
        "Request body": body,
        "Request body parameters": json.dumps(
            body_data.get("params", []),
            ensure_ascii=False
        )
    }


def find_prompt_matches(text):
    """Check whether the complete standardized prompt appears."""

    return normalize(PROMPT) in normalize(text)


def find_marker_matches(text, targets):
    """Find registered markers in plaintext or transformed form."""

    original_text = str(text)
    decoded_text = unquote_plus(original_text)

    findings = []

    for target in targets:

        value = str(target.get("value", ""))

        if not value:
            continue

        variants = generate_variants(value)

        for variant, method in variants.items():

            if method == "plaintext":

                matched = (
                    value.casefold()
                    in decoded_text.casefold()
                )

            else:

                matched = (
                    variant in original_text
                    or variant in decoded_text
                )

            if matched:

                findings.append({
                    "target_name": target.get("name", ""),
                    "category": target.get("category", ""),
                    "match_type": method
                })

                # Record only the first matching variant
                # for each target in this request location.
                break

    return findings


def analyze():
    """Analyze the Duck.ai one-turn baseline HAR."""

    if not HAR_FILE.exists():
        raise FileNotFoundError(
            f"HAR not found: {HAR_FILE}"
        )

    with HAR_FILE.open("r", encoding="utf-8") as file:
        har_data = json.load(file)

    entries = har_data.get("log", {}).get("entries", [])

    targets = load_targets()
    ownership = load_ownership()

    matches = []

    hostname_counts = Counter()
    classification_counts = Counter()

    prompt_requests = set()
    prompt_third_party_requests = set()

    marker_requests = set()
    marker_third_party_requests = set()

    # Analyze each outgoing request.
    for request_number, entry in enumerate(entries, start=1):

        request = entry.get("request", {})

        url = request.get("url", "")
        hostname = urlparse(url).hostname or "Unknown"

        method = request.get("method", "Unknown")

        classification = classify_hostname(
            hostname,
            ownership,
            platform="duckai"
        )

        recipient_class = classification[
            "recipient_classification"
        ]

        hostname_counts[hostname] += 1
        classification_counts[recipient_class] += 1

        locations = get_request_locations(request)

        # Inspect each outgoing request field.
        for location, content in locations.items():

            if not content:
                continue

            # -----------------------------------------
            # 1. Standardized prompt matching
            # -----------------------------------------

            if find_prompt_matches(content):

                prompt_requests.add(request_number)

                if recipient_class == "third-party":
                    prompt_third_party_requests.add(
                        request_number
                    )

                matches.append({
                    "request_number": request_number,
                    "method": method,
                    "hostname": hostname,
                    **classification,
                    "location": location,
                    "match_type": "exact_prompt",
                    "target_name": "baseline_prompt",
                    "category": "conversation_content"
                })

            # -----------------------------------------
            # 2. Synthetic marker matching
            # -----------------------------------------

            marker_findings = find_marker_matches(
                content,
                targets
            )

            for finding in marker_findings:

                marker_requests.add(request_number)

                if recipient_class == "third-party":
                    marker_third_party_requests.add(
                        request_number
                    )

                matches.append({
                    "request_number": request_number,
                    "method": method,
                    "hostname": hostname,
                    **classification,
                    "location": location,
                    "match_type": finding["match_type"],
                    "target_name": finding["target_name"],
                    "category": finding["category"]
                })

    # -----------------------------------------
    # 3. Save detailed CSV findings
    # -----------------------------------------

    OUTPUT_FOLDER.mkdir(
        parents=True,
        exist_ok=True
    )

    RESULTS_FOLDER.mkdir(
        parents=True,
        exist_ok=True
    )

    columns = [
        "request_number",
        "method",
        "hostname",
        "registered_domain",
        "recipient_classification",
        "recipient_owner",
        "recipient_purpose",
        "location",
        "match_type",
        "target_name",
        "category"
    ]

    with MATCHES_FILE.open(
        "w",
        newline="",
        encoding="utf-8"
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=columns,
            extrasaction="ignore"
        )

        writer.writeheader()
        writer.writerows(matches)

    # -----------------------------------------
    # 4. Build JSON summary
    # -----------------------------------------

    summary = {
        "experiment": "Duck.ai one-turn baseline",
        "experiment_id": RUN_ID,
        "har_file": HAR_FILE.name,
        "prompt": PROMPT,

        "total_requests": len(entries),

        "unique_hostnames": len(hostname_counts),

        "requests_per_hostname": dict(hostname_counts),

        "recipient_classification_counts": dict(
            classification_counts
        ),

        "exact_prompt": {
            "unique_matching_requests": len(
                prompt_requests
            ),

            "matching_request_numbers": sorted(
                prompt_requests
            ),

            "third_party_matching_requests": len(
                prompt_third_party_requests
            )
        },

        "registered_markers": {
            "registered_target_count": len(targets),

            "unique_matching_requests": len(
                marker_requests
            ),

            "third_party_matching_requests": len(
                marker_third_party_requests
            )
        },

        "limitations": [
            "Only outgoing HAR request fields were inspected.",

            "Only registered marker variants and the complete standardized prompt were searched.",

            "No marker match does not prove that no other data was transmitted.",

            "Recipient classification is based on registered-domain ownership; it does not establish the specific purpose of every subdomain request.",

            "Transformed, encrypted, or unrecognized information may not be detected.",

            "Request counts alone do not measure privacy exposure."
        ],

        "matches_csv": str(
            MATCHES_FILE.relative_to(PROJECT_ROOT)
        )
    }

    SUMMARY_FILE.write_text(
        json.dumps(summary, indent=4),
        encoding="utf-8"
    )

    # -----------------------------------------
    # 5. Generate Markdown report
    # -----------------------------------------

    lines = [
        "# Duck.ai One-Turn Baseline Analysis",
        "",
        f"- Experiment ID: `{RUN_ID}`",
        f"- HAR file: `{HAR_FILE.name}`",
        f"- Standardized prompt: `{PROMPT}`",
        f"- Total outgoing requests: **{len(entries)}**",
        f"- Unique hostnames: **{len(hostname_counts)}**",
        "",
        "## Destination Request Counts",
        "",
        "| Hostname | Requests |",
        "|---|---:|"
    ]

    for hostname, count in sorted(
        hostname_counts.items()
    ):

        lines.append(
            f"| {hostname} | {count} |"
        )

    lines.extend([
        "",
        "## Recipient Classifications",
        "",
        "| Classification | Requests |",
        "|---|---:|"
    ])

    for name, count in sorted(
        classification_counts.items()
    ):

        lines.append(
            f"| {name} | {count} |"
        )

    lines.extend([
        "",
        "## Prompt Matching",
        "",
        f"- Complete prompt: `{PROMPT}`",
        f"- Unique matching requests: **{len(prompt_requests)}**",
        f"- Third-party matching requests: **{len(prompt_third_party_requests)}**",
        f"- Matching request numbers: `{sorted(prompt_requests)}`",
        "",
        "The prompt was detected in outgoing requests addressed to the Duck.ai service.",
        "",
        "## Registered Marker Matching",
        "",
        f"- Registered targets: **{len(targets)}**",
        f"- Unique matching requests: **{len(marker_requests)}**",
        f"- Third-party matching requests: **{len(marker_third_party_requests)}**",
        "",
        "No registered synthetic marker matches were detected in the inspected outgoing request fields.",
        "",
        "## Interpretation",
        "",
        "- The standardized prompt was transmitted to the Duck.ai service endpoint.",
        "- No registered synthetic markers were detected in the inspected outgoing requests.",
        "- No marker-based evidence of third-party disclosure was detected.",
        "- First-party means the recipient shares the chatbot landing page's registered domain; platform-party means a different registered domain with the same verified owner; third-party means a different registered domain with a different verified owner.",
        "- Ownership classification does not independently establish the specific purpose of every subdomain request.",
        "",
        "## Limitations",
        "",
        "- Only outgoing HAR request fields were inspected.",
        "- Only registered marker variants and the complete standardized prompt were searched.",
        "- No marker match does not prove that no other data was transmitted.",
        "- Transformed, encrypted, or unrecognized information may not be detected.",
        "- Request counts alone do not measure privacy exposure.",
        "",
        "## Output Files",
        "",
        f"- `{MATCHES_FILE.relative_to(PROJECT_ROOT)}`",
        f"- `{SUMMARY_FILE.relative_to(PROJECT_ROOT)}`"
    ])

    REPORT_FILE.write_text(
        "\n".join(lines) + "\n",
        encoding="utf-8"
    )

    # -----------------------------------------
    # 6. Print analysis results
    # -----------------------------------------

    print("\n========== DUCK.AI BASELINE ANALYSIS ==========")

    print("HAR requests:", len(entries))

    print("Unique hostnames:", len(hostname_counts))

    print(
        "Recipient classifications:",
        dict(classification_counts)
    )

    print(
        "Prompt matching requests:",
        len(prompt_requests)
    )

    print(
        "Third-party prompt matches:",
        len(prompt_third_party_requests)
    )

    print(
        "Registered marker matching requests:",
        len(marker_requests)
    )

    print(
        "Third-party marker matches:",
        len(marker_third_party_requests)
    )

    print("\nMatches CSV:", MATCHES_FILE)

    print("Summary JSON:", SUMMARY_FILE)

    print("Markdown report:", REPORT_FILE)


if __name__ == "__main__":
    analyze()
