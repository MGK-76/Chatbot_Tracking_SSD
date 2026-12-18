import pandas as pd
import matplotlib.pyplot as plt
import os
from pathlib import Path

# Input and output directories
EXPERIMENT_DIR = Path(__file__).resolve().parents[1]

INPUT_DIR = EXPERIMENT_DIR / "analysis" / "results"
OUTPUT_DIR = INPUT_DIR / "graphs"

os.makedirs(OUTPUT_DIR, exist_ok=True)


def create_bar_chart(data, x_column, y_column, title,
                     xlabel, ylabel, filename,
                     horizontal=False, rotate=0):

    plt.figure(figsize=(11, 6))

    if horizontal:
        plt.barh(data[x_column], data[y_column])
        plt.xlabel(ylabel)
        plt.ylabel(xlabel)
        plt.gca().invert_yaxis()
    else:
        plt.bar(data[x_column], data[y_column])
        plt.xlabel(xlabel)
        plt.ylabel(ylabel)
        plt.xticks(rotation=rotate, ha="right")

    plt.title(title)
    plt.tight_layout()

    plt.savefig(
        os.path.join(OUTPUT_DIR, filename),
        dpi=300,
        bbox_inches="tight"
    )

    plt.close()


# 1. Match Status
match_data = pd.read_csv(
    f"{INPUT_DIR}/match_status.csv"
)

create_bar_chart(
    match_data,
    "Match Status",
    "Requests",
    "Perplexity Traffic: Matched vs Unmatched Requests",
    "Match Status",
    "Number of Requests",
    "match_status.png"
)


# 2. Domain Distribution
domain_data = pd.read_csv(
    f"{INPUT_DIR}/domain_distribution.csv"
)

domain_data = domain_data.head(10)

create_bar_chart(
    domain_data,
    "Domain",
    "Requests",
    "Top Contacted Domains in Perplexity Traffic",
    "Domains",
    "Number of Requests",
    "domain_distribution.png",
    horizontal=True
)


# 3. Resource Types
resource_data = pd.read_csv(
    f"{INPUT_DIR}/resource_types.csv"
)

create_bar_chart(
    resource_data,
    "Resource Type",
    "Requests",
    "Perplexity Traffic: Resource Type Distribution",
    "Resource Types",
    "Number of Requests",
    "resource_types.png"
)


# 4. Tracker Sources
source_data = pd.read_csv(
    f"{INPUT_DIR}/tracker_sources.csv"
)

create_bar_chart(
    source_data,
    "Source",
    "Occurrences",
    "Tracker Database Source Matches",
    "Tracker Sources",
    "Number of Occurrences",
    "tracker_sources.png"
)


# 5. Tracker Categories
category_data = pd.read_csv(
    f"{INPUT_DIR}/tracker_categories.csv"
)

create_bar_chart(
    category_data,
    "Category",
    "Occurrences",
    "Distribution of Matched Tracker Categories",
    "Categories",
    "Number of Occurrences",
    "tracker_categories.png"
)


print("\nPERPLEXITY VISUALIZATION COMPLETED")
print("=" * 45)
print("Graphs generated:", 5)
print("Output directory:", OUTPUT_DIR)

for filename in os.listdir(OUTPUT_DIR):
    if filename.endswith(".png"):
        print("-", filename)