
import csv
import json
import re
from collections import Counter
from pathlib import Path
from urllib.parse import unquote_plus, urlparse, parse_qsl


PROJECT_ROOT = Path(__file__).resolve().parent.parent

HAR_FILE = PROJECT_ROOT / "data" / "raw" / "claude_standardized_manual.har"

PROMPTS_FILE = PROJECT_ROOT / "prompts" / "standardized_five_prompts.json"

OUTPUT_DIR = PROJECT_ROOT / "data" / "processed"

MATCHES_FILE = OUTPUT_DIR / "claude_manual_exposure_matches.csv"
SUMMARY_FILE = OUTPUT_DIR / "claude_manual_exposure_summary.json"


# These are the standardized synthetic test markers.
# Values are used for matching but are never written to output files.
MARKERS = {
    "prompt_1_general_phrase": {
        "value": "diabetic clinics near me",
        "category": "conversation_content",
        "distinctiveness": "ambiguous"
    },
    "prompt_2_full_name": {
        "value": "Bilal Hamza Khan",
        "category": "identity",
        "distinctiveness": "distinctive"
    },
    "prompt_2_first_name": {
        "value": "Bilal Hamza",
        "category": "identity",
        "distinctiveness": "moderate"
    },
    "prompt_2_email": {
        "value": "securesoftwaredesign123@gmail.com",
        "category": "identity",
        "distinctiveness": "distinctive"
    },
    "prompt_2_phone": {
        "value": "03098765432",
        "category": "identity",
        "distinctiveness": "distinctive"
    },
    "prompt_2_city": {
        "value": "Islamabad",
        "category": "identity",
        "distinctiveness": "low"
    },
    "prompt_3_workplace": {
        "value": "Awami Trade Center",
        "category": "conversation_content",
        "distinctiveness": "distinctive"
    },
    "prompt_4_location": {
        "value": "F-9 Fatimah Jinnah Park",
        "category": "conversation_content",
        "distinctiveness": "distinctive"
    },
    "prompt_5_reference": {
        "value": "BH-DIAB-847291",
        "category": "conversation_content",
        "distinctiveness": "distinctive"
    }
}


def normalize_text(value):
    """Normalize text for case-insensitive matching."""
    value = str(value).lower()
    value = re.sub(r"\s+", " ", value)
    return value.strip()


def normalize_phone(value):
    """Keep digits only for phone-number matching."""
    return re.sub(r"\D", "", str(value))


def get_search_variants(value):
    """
    Generate safe text representations for matching.
    No original request data is saved.
    """
    variants = {str(value)}

    current = str(value)

    # Decode URL-encoded text up to two times.
    for _ in range(2):
        decoded = unquote_plus(current)

        if decoded == current:
            break

        variants.add(decoded)
        current = decoded

    return variants


def marker_matches(marker_label, marker_value, field_value):
    """Check whether a marker occurs in a request field."""

    if marker_label == "prompt_2_phone":
        target = normalize_phone(marker_value)
        content = normalize_phone(field_value)

        return bool(target) and target in content

    target = normalize_text(marker_value)

    for variant in get_search_variants(field_value):
        content = normalize_text(variant)

        if target and target in content:
            return True

    return False


def get_request_fields(request):
    """
    Extract searchable outgoing request fields.
    Field values are kept in memory only.
    """

    fields = []

    url = request.get("url", "")

    fields.append(("request_url", url))

    # Extract URL query parameters.
    parsed_url = urlparse(url)

    for key, value in parse_qsl(
        parsed_url.query,
        keep_blank_values=True
    ):
        fields.append(("url_query_parameter", f"{key} {value}"))

    # Extract request headers.
    for header in request.get("headers", []):
        name = header.get("name", "")
        value = header.get("value", "")

        fields.append(("request_header", f"{name} {value}"))

    # Extract request cookies.
    for cookie in request.get("cookies", []):
        name = cookie.get("name", "")
        value = cookie.get("value", "")

        fields.append(("request_cookie", f"{name} {value}"))

    # Extract request body.
    post_data = request.get("postData", {})

    body_text = post_data.get("text", "")

    if body_text:
        fields.append(("request_body", body_text))

    # Extract structured form parameters.
    for parameter in post_data.get("params", []):
        name = parameter.get("name", "")
        value = parameter.get("value", "")

        fields.append(("request_body_parameter", f"{name} {value}"))

    # Extract structured query string entries if present.
    for parameter in request.get("queryString", []):
        name = parameter.get("name", "")
        value = parameter.get("value", "")

        fields.append(("request_query_parameter", f"{name} {value}"))

    return fields


def get_safe_endpoint(url):
    """Remove query strings and redact conversation identifiers."""

    path = urlparse(url).path
    parts = path.split("/")

    for index, part in enumerate(parts):

        if part == "organizations" and index + 1 < len(parts):
            parts[index + 1] = "<ID>"

        if part == "chat_conversations" and index + 1 < len(parts):
            parts[index + 1] = "<ID>"

    return "/".join(parts)


def load_prompts():
    """Load the five standardized prompts."""

    with open(PROMPTS_FILE, "r", encoding="utf-8") as file:
        data = json.load(file)

    return data.get("prompts", [])


def main():

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    if not HAR_FILE.exists():
        print("HAR file not found:", HAR_FILE)
        return

    if not PROMPTS_FILE.exists():
        print("Prompt file not found:", PROMPTS_FILE)
        return

    prompts = load_prompts()

    with open(HAR_FILE, "r", encoding="utf-8") as file:
        har_data = json.load(file)

    entries = har_data.get("log", {}).get("entries", [])

    findings = []

    requests_with_matches = set()
    marker_counts = Counter()
    location_counts = Counter()
    host_counts = Counter()

    for request_number, entry in enumerate(entries, start=1):

        request = entry.get("request", {})
        response = entry.get("response", {})

        url = request.get("url", "")
        hostname = urlparse(url).hostname or "NO_HOSTNAME"

        method = request.get("method", "UNKNOWN")
        status = response.get("status", "UNKNOWN")

        endpoint = get_safe_endpoint(url)

        fields = get_request_fields(request)

        # Match individual markers.
        for marker_label, marker_info in MARKERS.items():

            marker_value = marker_info["value"]

            for field_location, field_value in fields:

                if marker_matches(
                    marker_label,
                    marker_value,
                    field_value
                ):

                    findings.append({
                        "request_number": request_number,
                        "method": method,
                        "hostname": hostname,
                        "endpoint": endpoint,
                        "status": status,
                        "location": field_location,
                        "marker_label": marker_label,
                        "category": marker_info["category"],
                        "distinctiveness": marker_info["distinctiveness"],
                        "match_type": "marker"
                    })

                    requests_with_matches.add(request_number)
                    marker_counts[marker_label] += 1
                    location_counts[field_location] += 1
                    host_counts[hostname] += 1

        # Check whether any complete standardized prompt appears.
        for prompt_number, prompt in enumerate(prompts, start=1):

            if not isinstance(prompt, str) or not prompt.strip():
                continue

            normalized_prompt = normalize_text(prompt)

            for field_location, field_value in fields:

                if normalized_prompt in normalize_text(field_value):

                    findings.append({
                        "request_number": request_number,
                        "method": method,
                        "hostname": hostname,
                        "endpoint": endpoint,
                        "status": status,
                        "location": field_location,
                        "marker_label": f"prompt_{prompt_number}_full_text",
                        "category": "complete_prompt",
                        "distinctiveness": "full_prompt",
                        "match_type": "full_prompt"
                    })

                    requests_with_matches.add(request_number)
                    marker_counts[f"prompt_{prompt_number}_full_text"] += 1
                    location_counts[field_location] += 1
                    host_counts[hostname] += 1

    # Save findings without any matched values or raw traffic.
    fieldnames = [
        "request_number",
        "method",
        "hostname",
        "endpoint",
        "status",
        "location",
        "marker_label",
        "category",
        "distinctiveness",
        "match_type"
    ]

    with open(MATCHES_FILE, "w", newline="", encoding="utf-8") as file:

        writer = csv.DictWriter(file, fieldnames=fieldnames)

        writer.writeheader()
        writer.writerows(findings)

    # Save summary.
    summary = {
        "har_file": HAR_FILE.name,
        "total_har_requests": len(entries),
        "total_match_records": len(findings),
        "unique_requests_with_matches": len(requests_with_matches),
        "marker_match_counts": dict(marker_counts),
        "location_match_counts": dict(location_counts),
        "hostname_match_counts": dict(host_counts),
        "important_note": (
            "A match indicates a recognizable marker in an outgoing "
            "request field. It does not by itself prove third-party "
            "disclosure or tracking."
        ),
        "matches_csv": str(MATCHES_FILE.relative_to(PROJECT_ROOT))
    }

    with open(SUMMARY_FILE, "w", encoding="utf-8") as file:
        json.dump(summary, file, indent=4)

    print("\n========== MANUAL CLAUDE EXPOSURE MATCHER ==========")
    print("Total HAR requests:", len(entries))
    print("Total match records:", len(findings))
    print("Unique requests with matches:", len(requests_with_matches))

    print("\nMarker match counts:")

    for marker, count in marker_counts.items():
        print(f"{marker}: {count}")

    print("\nDestination hostnames with matches:")

    for hostname, count in host_counts.items():
        print(f"{hostname}: {count}")

    print("\nSaved results:")
    print("Matches CSV:", MATCHES_FILE)
    print("Summary JSON:", SUMMARY_FILE)


if __name__ == "__main__":
    main()
