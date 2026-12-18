
import json
import csv
import base64
import hashlib
import zlib
import gzip

from pathlib import Path
from urllib.parse import unquote_plus, quote, quote_plus, urlparse

from src.recipient_classifier import load_ownership, classify_hostname


# ==========================================
# PROJECT FILE PATHS
# ==========================================

RAW_FOLDER = Path("data/raw")
TARGET_FILE = Path("data/targets.json")

OUTPUT_FOLDER = Path("data/processed")
OUTPUT_FILE = OUTPUT_FOLDER / "match_results.csv"


# ==========================================
# LOAD TARGETS
# ==========================================

def load_targets():
    """Load fictional test values from targets.json."""

    with open(TARGET_FILE, "r", encoding="utf-8") as file:
        data = json.load(file)

    return data.get("targets", [])


# ==========================================
# GENERATE ENCODED AND HASHED VARIANTS
# ==========================================

def generate_variants(value):
    """
    Generate different representations of a target.

    Includes plaintext, URL encoding, Base64,
    Base32, hexadecimal, hashes, and CRC32.
    """

    variants = {}

    def add_variant(transformed_value, method):
        if transformed_value:
            variants.setdefault(transformed_value, method)

    # Original value.
    add_variant(value, "plaintext")

    # URL encoding.
    add_variant(quote(value, safe=""), "URL encoding")
    add_variant(quote_plus(value), "URL encoding (plus)")

    value_bytes = value.encode("utf-8")

    # Base64.
    add_variant(
        base64.b64encode(value_bytes).decode("ascii"),
        "Base64"
    )

    # URL-safe Base64.
    add_variant(
        base64.urlsafe_b64encode(value_bytes).decode("ascii"),
        "Base64 URL-safe"
    )

    # Base32.
    add_variant(
        base64.b32encode(value_bytes).decode("ascii"),
        "Base32"
    )

    # Hexadecimal.
    add_variant(value_bytes.hex(), "Hexadecimal")

    # Cryptographic hashes.
    add_variant(hashlib.md5(value_bytes).hexdigest(), "MD5")
    add_variant(hashlib.sha1(value_bytes).hexdigest(), "SHA-1")
    add_variant(hashlib.sha256(value_bytes).hexdigest(), "SHA-256")
    add_variant(hashlib.sha512(value_bytes).hexdigest(), "SHA-512")

    # CRC32.
    crc_value = zlib.crc32(value_bytes) & 0xFFFFFFFF
    add_variant(f"{crc_value:08x}", "CRC32")

    return variants


# ==========================================
# SEARCH TARGETS IN TEXT
# ==========================================

def search_text(text, targets):
    """Search text for original and transformed target values."""

    decoded_text = unquote_plus(text)

    findings = []

    for target in targets:

        target_value = target["value"]

        if not target_value:
            continue

        variants = generate_variants(target_value)

        for variant, method in variants.items():

            # Plaintext matching is case-insensitive.
            if method == "plaintext":
                matched = (
                    target_value.casefold() in decoded_text.casefold()
                )

            # Encoded and hashed values are case-sensitive.
            else:
                matched = (
                    variant in text or variant in decoded_text
                )

            if matched:
                findings.append({
                    "target": target,
                    "match_type": method
                })

                # One match per target per location.
                break

    return findings


# ==========================================
# HAR CONTENT DECODING
# ==========================================

def get_header_value(headers, header_name):
    """Find an HTTP header without case sensitivity."""

    for header in headers:
        if header.get("name", "").lower() == header_name.lower():
            return header.get("value", "")

    return ""


def decode_har_content(text, har_encoding=None, headers=None):
    """
    Decode Base64 HAR content and decompress gzip
    or deflate content when indicated by HTTP headers.
    """

    if not text:
        return ""

    headers = headers or []
    content = text.encode("utf-8")

    try:

        # Decode Base64 if HAR specifies this encoding.
        if har_encoding == "base64":
            content = base64.b64decode(text, validate=True)

        # Read HTTP Content-Encoding.
        encoding = get_header_value(
            headers, "Content-Encoding"
        ).lower()

        if "gzip" in encoding:
            content = gzip.decompress(content)

        elif "deflate" in encoding:

            try:
                content = zlib.decompress(content)

            except zlib.error:
                # Handle raw DEFLATE.
                content = zlib.decompress(
                    content, -zlib.MAX_WBITS
                )

        return content.decode("utf-8", errors="replace")

    except (ValueError, OSError, zlib.error):
        # Preserve original content if decoding fails.
        return text


# ==========================================
# INSPECT A SINGLE HAR FILE
# ==========================================

def inspect_har(har_file, targets):
    """Inspect requests and responses in one HAR file."""

    with open(har_file, "r", encoding="utf-8") as file:
        har_data = json.load(file)

    entries = har_data.get("log", {}).get("entries", [])

    findings = []

    # Inspect every network request.
    for number, entry in enumerate(entries, start=1):

        request = entry.get("request", {})
        response = entry.get("response", {})

        url = request.get("url", "")
        hostname = urlparse(url).hostname or "Unknown"
        method = request.get("method", "Unknown")

        # Extract request and response headers.
        request_headers = request.get("headers", [])
        response_headers = response.get("headers", [])

        # Decode request body.
        request_body = decode_har_content(
            request.get("postData", {}).get("text", ""),
            headers=request_headers
        )

        # Decode response body.
        response_content = response.get("content", {})

        response_body = decode_har_content(
            response_content.get("text", ""),
            har_encoding=response_content.get("encoding"),
            headers=response_headers
        )

        # Prepare locations to search.
        locations = {
            "URL": url,
            "Request headers": json.dumps(request_headers),
            "Request cookies": json.dumps(
                request.get("cookies", [])
            ),
            "Request body": request_body,
            "Response headers": json.dumps(response_headers),
            "Response cookies": json.dumps(
                response.get("cookies", [])
            ),
            "Response body": response_body
        }

        # Search each location independently.
        for location, content in locations.items():

            if not content:
                continue

            matched_targets = search_text(content, targets)

            for match in matched_targets:

                target = match["target"]

                findings.append({
                    "har_file": har_file.name,
                    "request_number": number,
                    "method": method,
                    "hostname": hostname,
                    "location": location,
                    "target_name": target["name"],
                    "category": target["category"],
                    "match_type": match["match_type"]
                })

    return findings


# ==========================================
# MAIN PROGRAM
# ==========================================

def main():

    OUTPUT_FOLDER.mkdir(parents=True, exist_ok=True)

    targets = load_targets()

    if not targets:
        print("No targets configured.")
        return

    # Find HAR files.
    har_files = list(RAW_FOLDER.glob("*.har"))

    all_findings = []

    # Scan every HAR file.
    for har_file in har_files:

        print("\nScanning:", har_file.name)

        try:
            findings = inspect_har(har_file, targets)

            all_findings.extend(findings)

            print("Matches found:", len(findings))

        except (json.JSONDecodeError, OSError, KeyError) as error:
            print("Could not scan:", har_file.name)
            print("Reason:", error)

    # ==========================================
    # RECIPIENT CLASSIFICATION
    # ==========================================

    ownership = load_ownership()

    for result in all_findings:

        # This legacy scanner processes mixed HAR files without a reliable
        # platform identifier. Leave party attribution unclassified rather
        # than guessing; use platform-specific report builders for findings.
        classification = classify_hostname(
            result["hostname"],
            ownership
        )

        result.update(classification)

    # ==========================================
    # SAVE RESULTS TO CSV
    # ==========================================

    columns = [
        "har_file",
        "request_number",
        "method",
        "hostname",
        "registered_domain",
        "recipient_classification",
        "recipient_owner",
        "recipient_purpose",
        "location",
        "target_name",
        "category",
        "match_type"
    ]

    with open(OUTPUT_FILE, "w", newline="", encoding="utf-8") as file:

        writer = csv.DictWriter(file, fieldnames=columns)
        writer.writeheader()
        writer.writerows(all_findings)

    # ==========================================
    # DISPLAY SUMMARY
    # ==========================================

    print("\n========== MATCHING SUMMARY ==========")
    print("HAR files scanned:", len(har_files))
    print("Total matches:", len(all_findings))

    # Count recipient classifications.
    classification_counts = {}

    for result in all_findings:

        category = result["recipient_classification"]

        classification_counts[category] = (
            classification_counts.get(category, 0) + 1
        )

    print("\nRecipient classification:")

    for category, count in classification_counts.items():
        print(f"{category}: {count}")

    # Count transformation types.
    method_counts = {}

    for result in all_findings:

        method = result["match_type"]

        method_counts[method] = (
            method_counts.get(method, 0) + 1
        )

    print("\nMatch transformation types:")

    for method, count in method_counts.items():
        print(f"{method}: {count}")

    print("\nResults saved to:", OUTPUT_FILE)


if __name__ == "__main__":
    main()
