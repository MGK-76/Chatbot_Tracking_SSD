
import json
from collections import Counter
from pathlib import Path
from urllib.parse import urlsplit

import ijson

PROJECT_ROOT = Path(__file__).resolve().parent.parent

HAR_FILE = (
    PROJECT_ROOT
    / "data"
    / "raw"
    / "gemini_standardized_manual.har"
)


def main():

    counts = Counter()

    with HAR_FILE.open("rb") as har_file:

        entries = ijson.items(har_file, "log.entries.item")

        for entry in entries:

            request = entry.get("request") or {}
            response = entry.get("response") or {}

            hostname = urlsplit(
                request.get("url", "")
            ).hostname

            if hostname != "gemini.google.com":
                continue

            method = request.get("method", "UNKNOWN")

            post_data = request.get("postData") or {}

            mime_type = post_data.get("mimeType", "none")

            status = response.get("status", "unknown")

            counts[(method, mime_type, status)] += 1

    print("\nGemini application request overview\n")

    for (method, mime_type, status), count in sorted(
        counts.items(),
        key=lambda item: item[1],
        reverse=True,
    ):

        print(
            f"Method: {method} | "
            f"Request MIME: {mime_type} | "
            f"Status: {status} | "
            f"Count: {count}"
        )


if __name__ == "__main__":
    main()
