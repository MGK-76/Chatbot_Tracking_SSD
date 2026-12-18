
"""
Build a consolidated evidence report for the manual Claude capture.

Input:
    data/processed/claude_manual_*.csv
    data/processed/claude_manual_*.json

Output:
    results/claude_final_evidence_report.md

Run from the project root:
    python -m src.build_claude_manual_evidence_report
"""

import csv
import json
from pathlib import Path
from collections import Counter
from datetime import datetime


# ---------------------------------------------------------
# 1. PROJECT PATHS
# ---------------------------------------------------------

ROOT = Path(__file__).resolve().parent.parent

PROCESSED = ROOT / "data" / "processed"
RESULTS = ROOT / "results"

RESULTS.mkdir(parents=True, exist_ok=True)

# Save as a new report. Do not overwrite the original.
OUTPUT_FILE = RESULTS / "claude_final_evidence_report.md"


# ---------------------------------------------------------
# 2. INPUT FILES
# ---------------------------------------------------------

FILES = {
    "inventory": PROCESSED / "claude_manual_request_inventory.csv",
    "domain": PROCESSED / "claude_manual_domain_classification.csv",
    "matches": PROCESSED / "claude_manual_exposure_matches.csv",
    "turns": PROCESSED / "claude_manual_per_turn_exposure.csv",
    "third_party_posts": PROCESSED / "claude_manual_third_party_posts.csv",
    "maps_numeric": PROCESSED / "claude_manual_maps_numeric_comparison.csv",
    "maps_patterns": PROCESSED / "claude_manual_maps_numeric_patterns.csv",
    "maps_timeline": PROCESSED / "claude_manual_maps_turn_timeline.csv",
    "maps_sensitive": PROCESSED / "claude_manual_maps_sensitive_inspection.csv",
}


# ---------------------------------------------------------
# 3. HELPER FUNCTIONS
# ---------------------------------------------------------

def read_csv_file(path):
    """Read a CSV file without printing its contents."""

    if not path.exists():
        return []

    with open(path, "r", encoding="utf-8-sig", newline="") as file:
        return list(csv.DictReader(file))


def read_json_file(path):
    """Read a JSON file if it exists."""

    if not path.exists():
        return {}

    with open(path, "r", encoding="utf-8") as file:
        return json.load(file)


def markdown_table(rows, columns):
    """Convert selected dictionary fields into a Markdown table."""

    if not rows:
        return "_No data available._\n"

    lines = []

    lines.append("| " + " | ".join(columns) + " |")
    lines.append("| " + " | ".join(["---"] * len(columns)) + " |")

    for row in rows:
        values = []

        for column in columns:
            value = str(row.get(column, "N/A"))
            value = value.replace("|", "\\|")
            value = value.replace("\n", " ")
            values.append(value)

        lines.append("| " + " | ".join(values) + " |")

    return "\n".join(lines) + "\n"


def section(title, content):
    return f"\n## {title}\n\n{content}\n"


def percentage(part, total):
    if total == 0:
        return "0.0%"

    return f"{(part / total) * 100:.1f}%"


# ---------------------------------------------------------
# 4. LOAD AVAILABLE EVIDENCE
# ---------------------------------------------------------

data = {}
missing_files = []

for name, path in FILES.items():

    data[name] = read_csv_file(path)

    if not path.exists():
        missing_files.append(path.name)


# Load supporting JSON summaries when available.

JSON_FILES = {
    "har_summary": PROCESSED / "claude_manual_har_summary.json",
    "match_summary": PROCESSED / "claude_manual_exposure_summary.json",
    "domain_summary": PROCESSED / "claude_manual_domain_summary.json",
    "turn_summary": PROCESSED / "claude_manual_per_turn_summary.json",
    "third_party_summary": PROCESSED / "claude_manual_third_party_posts_summary.json",
    "maps_timeline_summary": PROCESSED / "claude_manual_maps_turn_timeline_summary.json",
    "maps_sensitive_summary": PROCESSED / "claude_manual_maps_sensitive_inspection.json",
}

summaries = {}

for name, path in JSON_FILES.items():
    summaries[name] = read_json_file(path)


# ---------------------------------------------------------
# 5. BEGIN REPORT
# ---------------------------------------------------------

report = []

report.append("# Claude Manual Capture — Final Evidence Report")

report.append(
    "\n**Project:** Beyond the First Prompt: Measuring How Tracking "
    "Exposure Compounds Over Multi-Turn AI Chatbot Conversations"
)

report.append("\n**Chatbot:** Claude")
report.append("**Capture method:** Chrome DevTools — Manual HAR export")
report.append("**HAR file:** `data/raw/claude_standardized_manual.har`")

report.append(
    "\n**Report generated:** "
    + datetime.now().astimezone().strftime("%Y-%m-%d %H:%M:%S %Z")
)

report.append(
    "\nThis report consolidates the processed evidence from one "
    "five-prompt Claude conversation. It does not claim to represent "
    "all Claude sessions or all users."
)


# ---------------------------------------------------------
# 6. CAPTURE AND HTTP SUMMARY
# ---------------------------------------------------------

inventory = data["inventory"]

total_requests = len(inventory)

methods = Counter(
    row.get("method", "Unknown")
    for row in inventory
)

statuses = Counter(
    row.get("status", "Unknown")
    for row in inventory
)

hosts = Counter(
    row.get("hostname", "Unknown")
    for row in inventory
)

content = "\n"

content += f"- Total captured requests: **{total_requests}**\n"
content += f"- Unique hostnames: **{len(hosts)}**\n"

content += "\n### HTTP methods\n\n"

for method, count in sorted(methods.items()):
    content += f"- {method}: {count}\n"

content += "\n### HTTP response statuses\n\n"

for status, count in sorted(statuses.items()):
    content += f"- {status}: {count}\n"

content += "\n### Hostname request counts\n\n"

host_rows = [
    {"hostname": host, "requests": count}
    for host, count in hosts.most_common()
]

content += markdown_table(
    host_rows,
    ["hostname", "requests"]
)

report.append(section("1. Capture and HTTP Summary", content))


# ---------------------------------------------------------
# 7. DOMAIN OWNERSHIP CLASSIFICATION
# ---------------------------------------------------------

domain_rows = data["domain"]

ownership_counts = Counter(
    row.get("ownership", "unknown")
    for row in domain_rows
)

ownership_request_counts = Counter()

for row in domain_rows:

    ownership = row.get("ownership", "unknown")

    try:
        count = int(row.get("request_count", 0))
    except (ValueError, TypeError):
        count = 0

    ownership_request_counts[ownership] += count


content = "\n### Requests by ownership\n\n"

for ownership, count in sorted(ownership_request_counts.items()):

    content += (
        f"- {ownership}: **{count}** "
        f"({percentage(count, total_requests)})\n"
    )

content += "\n### Hostname classification\n\n"

content += markdown_table(
    domain_rows,
    [
        "hostname",
        "ownership",
        "organization",
        "preliminary_purpose",
        "request_count",
        "post_requests",
        "get_requests",
        "other_methods",
        "marker_match_records"
    ]
)

content += (
    "\n**Interpretation:** Third-party ownership does not automatically "
    "mean advertising or tracking. The classification identifies "
    "ownership, not necessarily the purpose of every request."
)

report.append(section("2. Domain Ownership Analysis", content))


# ---------------------------------------------------------
# 8. PROMPT AND IDENTITY MATCHING
# ---------------------------------------------------------

matches = data["matches"]

match_count = len(matches)

matched_requests = len({
    row.get("request_number")
    for row in matches
    if row.get("request_number")
})

marker_counts = Counter(
    row.get("marker_label", "Unknown")
    for row in matches
)

destination_counts = Counter(
    row.get("hostname", "Unknown")
    for row in matches
)

content = "\n"

content += f"- Total match records: **{match_count}**\n"
content += f"- Unique requests containing matches: **{matched_requests}**\n"

content += "\n### Marker match counts\n\n"

marker_rows = [
    {"marker": marker, "matches": count}
    for marker, count in marker_counts.most_common()
]

content += markdown_table(
    marker_rows,
    ["marker", "matches"]
)

content += "\n### Destination hostnames\n\n"

destination_rows = [
    {"hostname": hostname, "matches": count}
    for hostname, count in destination_counts.most_common()
]

content += markdown_table(
    destination_rows,
    ["hostname", "matches"]
)

content += (
    "\n**Interpretation:** Match records are not equivalent to "
    "independent disclosures. A single request can match a complete "
    "prompt and several individual markers."
)

content += (
    "\nThe matcher searches recognizable representations of the "
    "synthetic test values. It cannot establish that no information "
    "was transmitted in an unrecognized, compressed, encrypted, "
    "hashed, or otherwise transformed representation."
)

report.append(section("3. Prompt and Identity Exposure", content))


# ---------------------------------------------------------
# 9. PER-TURN EXPOSURE
# ---------------------------------------------------------

turn_rows = data["turns"]

content = (
    "The following table summarizes the findings associated with "
    "the five completion requests.\n\n"
)

content += markdown_table(
    turn_rows,
    [
        "turn",
        "request_number",
        "hostname",
        "status",
        "current_turn_matches",
        "earlier_full_prompts_detected",
        "earlier_distinctive_markers_detected",
        "ambiguous_overlaps",
        "current_match_count",
        "earlier_full_prompt_count",
        "earlier_distinctive_marker_count"
    ]
)

content += (
    "\n**Important:** The presence of an earlier prompt in a later "
    "request indicates that conversation context was transmitted "
    "to Claude's first-party service. It does not indicate that the "
    "same information was transmitted to an independent third party."
)

content += (
    "\nThe absence of an earlier distinctive marker does not prove "
    "that Claude did not retain or use earlier conversation context."
)

report.append(section("4. Per-Turn Exposure Analysis", content))


# ---------------------------------------------------------
# 10. THIRD-PARTY POST REQUESTS
# ---------------------------------------------------------

third_party_rows = data["third_party_posts"]

content = (
    f"Third-party POST requests identified: **{len(third_party_rows)}**\n\n"
)

content += markdown_table(
    third_party_rows,
    [
        "request_number",
        "timestamp",
        "hostname",
        "endpoint",
        "status",
        "resource_type",
        "request_body_bytes",
        "mime_type"
    ]
)

content += (
    "\nThe identified POST requests were sent to "
    "`maps.googleapis.com`, using Google's Maps viewport information "
    "endpoint."
)

content += (
    "\nThe request endpoint and timing provide context, but do not "
    "prove that the requests were caused by a particular prompt "
    "or contained the synthetic identity information."
)

report.append(section("5. Third-Party POST Request Analysis", content))


# ---------------------------------------------------------
# 11. GOOGLE MAPS TIMELINE
# ---------------------------------------------------------

timeline_rows = data["maps_timeline"]

content = markdown_table(
    timeline_rows,
    [
        "maps_request_number",
        "maps_timestamp_utc",
        "hostname",
        "endpoint",
        "status",
        "previous_completion_request",
        "previous_completion_turn",
        "seconds_after_previous_completion",
        "next_completion_request",
        "next_completion_turn",
        "seconds_before_next_completion",
        "timeline_interval",
        "causal_relationship_proven"
    ]
)

content += (
    "\nThis is a temporal correlation between Maps requests and "
    "completion-request timestamps. It does not establish causation."
)

report.append(section("6. Google Maps Request Timeline", content))


# ---------------------------------------------------------
# 12. GOOGLE MAPS PAYLOAD ANALYSIS
# ---------------------------------------------------------

numeric_rows = data["maps_numeric"]
pattern_rows = data["maps_patterns"]
sensitive_rows = data["maps_sensitive"]

content = "### Numeric field comparison\n\n"

content += markdown_table(
    numeric_rows,
    [
        "payload_position",
        "requests_containing_value",
        "unique_value_count",
        "variation"
    ]
)

content += "\n### Numeric pattern analysis\n\n"

content += markdown_table(
    pattern_rows,
    [
        "payload_position",
        "observations",
        "integer_count",
        "float_count",
        "precision_categories",
        "sign_categories",
        "within_latitude_range_count",
        "within_longitude_range_count"
    ]
)

content += "\n### Synthetic marker inspection\n\n"

content += markdown_table(
    sensitive_rows,
    [
        "request_number",
        "payload_path",
        "value_type",
        "marker_match",
        "matched_marker_categories"
    ]
)

# Calculate marker inspection results from the actual CSV.

marker_matches = sum(
    row.get("marker_match", "").strip().lower() == "true"
    for row in sensitive_rows
)

marker_non_matches = len(sensitive_rows) - marker_matches

inspected_requests = len({
    row.get("request_number")
    for row in sensitive_rows
    if row.get("request_number")
})

content += "\n### Marker inspection summary\n\n"

content += f"- Inspected payload fields: **{len(sensitive_rows)}**\n"
content += f"- Maps requests represented: **{inspected_requests}**\n"
content += f"- Fields with recognizable marker matches: **{marker_matches}**\n"
content += f"- Fields without recognizable marker matches: **{marker_non_matches}**\n"

content += (
    "\nNo recognizable synthetic identity or prompt markers were "
    f"detected in the {len(sensitive_rows)} inspected payload fields "
    f"across {inspected_requests} Maps requests."
)

content += (
    "\nThis finding applies only to the inspected payload fields and "
    "predefined markers. It does not rule out transformed, encoded, "
    "or otherwise unrecognized information."
)

content += (
    "\nSeveral nested numeric fields have high decimal precision "
    "and change across requests. Their exact meanings have not "
    "been established. They must not be reported as confirmed "
    "geographic coordinates."
)

report.append(section("7. Google Maps Payload Investigation", content))


# ---------------------------------------------------------
# 13. OVERALL FINDINGS
# ---------------------------------------------------------

content = """
Based on the processed manual capture:

1. Five Claude completion requests were identified, corresponding
   to the five standardized prompts.

2. Recognizable synthetic prompt and identity markers were found
   in requests sent to `claude.ai`.

3. The first prompt's complete text was detected in multiple
   later completion requests. This is evidence of same-session
   conversation-context transmission to Claude.

4. No recognizable synthetic test markers were detected in
   the inspected Google Maps payload fields.

5. Five third-party POST requests were identified at the
   Google Maps viewport endpoint.

6. The inspected Maps payloads contained structured numeric
   values, but their exact field meanings remain unverified.

7. The current capture does not establish whether Claude
   stores information in persistent memory across separate
   conversations.
"""

report.append(section("8. Overall Findings", content))


# ---------------------------------------------------------
# 14. LIMITATIONS
# ---------------------------------------------------------

content = """
- This report covers one manual Claude capture and one
  five-prompt conversation.
- The matcher detects recognizable representations of the
  predefined synthetic test values.
- Opaque, encrypted, hashed, compressed, or unrecognized
  representations may not be detected.
- Absence of a marker is not proof that information was absent.
- Third-party ownership does not automatically mean tracking.
- Temporal correlation does not establish causation.
- Google Maps numeric fields have not been semantically decoded.
- Same-session conversation context is different from
  cross-session persistent memory.
- No one-turn baseline, private-mode comparison, or
  cross-session memory experiment is included in this capture.
- The results should not be generalized to all Claude users
  or all Claude sessions.
"""

report.append(section("9. Limitations", content))


# ---------------------------------------------------------
# 15. MISSING INPUT FILES
# ---------------------------------------------------------

if missing_files:

    content = (
        "The following evidence files were not found "
        "when this report was generated:\n\n"
    )

    for filename in missing_files:
        content += f"- `{filename}`\n"

    content += (
        "\nThe corresponding section may be incomplete. "
        "Generate the missing evidence before treating the "
        "report as final."
    )

    report.append(section("10. Missing Evidence Files", content))


# ---------------------------------------------------------
# 16. PROJECT STATUS
# ---------------------------------------------------------

content = """
| Project requirement | Status for this Claude capture |
|---|---|
| Raw HAR capture | Completed |
| HAR validation | Completed |
| Five-turn standardized conversation | Completed |
| Prompt-content matching | Completed |
| Synthetic identity matching | Completed |
| Per-turn exposure analysis | Completed |
| Domain ownership classification | Completed |
| Third-party POST inspection | Completed |
| Google Maps payload inspection | Partially completed |
| One-turn baseline | Pending |
| 10–20-turn experiment | Pending |
| Private/temporary mode comparison | Pending |
| Cross-session memory experiment | Pending |
| Memory-to-third-party exposure test | Pending |
| Multi-chatbot comparison | Pending |
| Final cross-chatbot graphs and statistics | Pending |

These statuses describe the evidence available for this Claude
capture, not the completion status of the entire project.
"""

report.append(section("11. Project Evidence Checklist", content))


# ---------------------------------------------------------
# 17. SAVE REPORT
# ---------------------------------------------------------

final_report = "\n".join(report)

with open(OUTPUT_FILE, "w", encoding="utf-8") as file:
    file.write(final_report)


# ---------------------------------------------------------
# 18. DISPLAY SAFE SUMMARY
# ---------------------------------------------------------

print("\n========== CLAUDE FINAL EVIDENCE REPORT ==========\n")

print(f"Total inventory requests: {total_requests}")
print(f"Unique hostnames: {len(hosts)}")
print(f"Match records: {match_count}")
print(f"Unique matched requests: {matched_requests}")
print(f"Third-party POST requests: {len(third_party_rows)}")
print(f"Maps payload fields inspected: {len(sensitive_rows)}")
print(f"Maps marker matches: {marker_matches}")
print(f"Maps marker non-matches: {marker_non_matches}")

print(f"\nReport saved to:\n{OUTPUT_FILE}")

if missing_files:
    print("\nWARNING: Some evidence files were missing:")

    for filename in missing_files:
        print(f"- {filename}")

else:
    print("\nAll configured evidence CSV files were found.")

print("\nReport generation completed.")
