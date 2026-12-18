
import json
import csv
from pathlib import Path
from urllib.parse import urlparse, parse_qs

# Folder containing all captured HAR files.
RAW_FOLDER = Path("data/raw")

# Folder where processed results will be saved.
OUTPUT_FOLDER = Path("data/processed")

# Output CSV file.
OUTPUT_FILE = OUTPUT_FOLDER / "har_inventory.csv"


def parse_har_file(har_file):

    # Load the HAR file.
    with open(har_file, "r", encoding="utf-8") as file:
        har_data = json.load(file)

    entries = har_data.get("log", {}).get("entries", [])

    rows = []

    # Process every network request.
    for number, entry in enumerate(entries, start=1):

        request = entry.get("request", {})
        response = entry.get("response", {})

        url = request.get("url", "")
        parsed_url = urlparse(url)

        # Extract URL query parameter names.
        query_params = parse_qs(parsed_url.query)

        # Extract request header names.
        headers = [
            h.get("name", "")
            for h in request.get("headers", [])
        ]

        # Extract cookie names without exposing values.
        cookies = [
            c.get("name", "")
            for c in request.get("cookies", [])
        ]

        # Extract request body.
        post_data = request.get("postData", {})
        body = post_data.get("text", "")

        # Identify JSON body fields.
        body_fields = []

        if body:
            try:
                json_body = json.loads(body)

                if isinstance(json_body, dict):
                    body_fields = list(json_body.keys())

            except json.JSONDecodeError:
                pass

        # Extract response information.
        response_content = response.get("content", {})

        rows.append({
            "har_file": har_file.name,
            "request_number": number,
            "method": request.get("method", ""),
            "hostname": parsed_url.hostname or "",
            "path": parsed_url.path,
            "status": response.get("status", ""),
            "query_parameter_names": ", ".join(query_params.keys()),
            "header_names": ", ".join(headers),
            "cookie_names": ", ".join(cookies),
            "request_body_present": bool(body),
            "json_body_fields": ", ".join(body_fields),
            "response_mime_type": response_content.get("mimeType", "")
        })

    return rows


def main():

    # Create the output directory if necessary.
    OUTPUT_FOLDER.mkdir(parents=True, exist_ok=True)

    # Find all HAR files.
    har_files = list(RAW_FOLDER.glob("*.har"))

    if not har_files:
        print("No HAR files found.")
        return

    all_rows = []

    # Process each HAR file.
    for har_file in har_files:

        print("Processing:", har_file.name)

        try:
            rows = parse_har_file(har_file)
            all_rows.extend(rows)

            print("Requests extracted:", len(rows))

        except (json.JSONDecodeError, OSError, KeyError) as error:
            print("Could not process:", har_file.name)
            print("Reason:", error)

    # Define CSV columns.
    columns = [
        "har_file",
        "request_number",
        "method",
        "hostname",
        "path",
        "status",
        "query_parameter_names",
        "header_names",
        "cookie_names",
        "request_body_present",
        "json_body_fields",
        "response_mime_type"
    ]

    # Write consolidated results.
    with open(OUTPUT_FILE, "w", newline="", encoding="utf-8") as file:

        writer = csv.DictWriter(file, fieldnames=columns)
        writer.writeheader()
        writer.writerows(all_rows)

    print("\n========== PIPELINE SUMMARY ==========")
    print("HAR files processed:", len(har_files))
    print("Total requests:", len(all_rows))
    print("CSV saved to:", OUTPUT_FILE)


if __name__ == "__main__":
    main()
