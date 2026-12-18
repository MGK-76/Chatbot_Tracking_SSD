import pandas as pd
import os
# Project paths
from pathlib import Path

EXPERIMENT_DIR = Path(__file__).resolve().parents[1]

TRAFFIC_FILE = EXPERIMENT_DIR / "data" / "perplexity_requests.csv"
OUTPUT_DIR = EXPERIMENT_DIR / "analysis" / "results"

os.makedirs(OUTPUT_DIR, exist_ok=True)

# Load captured traffic
df = pd.read_csv(TRAFFIC_FILE)

print("\nPERPLEXITY TRAFFIC ANALYSIS")
print("=" * 45)

# 1. Overall statistics
summary = pd.DataFrame({
    "Metric": [
        "Total Requests",
        "Unique Domains",
        "Matched Requests",
        "Unmatched Requests"
    ],
    "Value": [
        len(df),
        df["domain"].nunique(),
        (df["match_status"] == "matched").sum(),
        (df["match_status"] == "unmatched").sum()
    ]
})

print("\nOVERALL SUMMARY")
print(summary.to_string(index=False))
summary.to_csv(f"{OUTPUT_DIR}/overall_summary.csv", index=False)

# 2. Match status
match_status = df["match_status"].value_counts().reset_index()
match_status.columns = ["Match Status", "Requests"]
match_status.to_csv(f"{OUTPUT_DIR}/match_status.csv", index=False)

# 3. Domain distribution
domains = df["domain"].value_counts().reset_index()
domains.columns = ["Domain", "Requests"]
domains.to_csv(f"{OUTPUT_DIR}/domain_distribution.csv", index=False)

# 4. Resource types
resources = df["resource_type"].value_counts().reset_index()
resources.columns = ["Resource Type", "Requests"]
resources.to_csv(f"{OUTPUT_DIR}/resource_types.csv", index=False)

# 5. Tracker sources
sources = (
    df["matched_sources"]
    .dropna()
    .str.split(";")
    .explode()
    .value_counts()
    .reset_index()
)
sources.columns = ["Source", "Occurrences"]
sources.to_csv(f"{OUTPUT_DIR}/tracker_sources.csv", index=False)

# 6. Tracker categories
categories = (
    df["matched_categories"]
    .dropna()
    .str.split(";")
    .explode()
    .value_counts()
    .reset_index()
)
categories.columns = ["Category", "Occurrences"]
categories.to_csv(f"{OUTPUT_DIR}/tracker_categories.csv", index=False)

# 7. Unmatched requests
unmatched = df[df["match_status"] == "unmatched"]

unmatched.to_csv(
    f"{OUTPUT_DIR}/unmatched_requests.csv",
    index=False
)

unmatched_domains = (
    unmatched.groupby(["domain", "method", "resource_type"])
    .size()
    .reset_index(name="Requests")
)

unmatched_domains.to_csv(
    f"{OUTPUT_DIR}/unmatched_domain_breakdown.csv",
    index=False
)

print("\nANALYSIS COMPLETED")
print("=" * 45)
print("Total requests:", len(df))
print("Unique domains:", df["domain"].nunique())
print("Matched:", (df["match_status"] == "matched").sum())
print("Unmatched:", len(unmatched))
print("\nReports saved in:", OUTPUT_DIR)