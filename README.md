# SSD Chatbot Tracking

## 1. Project Overview

This project investigates third-party tracking associated with the use of AI chatbots. It records the network requests a chatbot website makes during real use and identifies which of the contacted domains appear in public tracker databases.

The project uses Python, Playwright, and publicly available tracker databases to collect browser network requests and identify known tracking domains.

### Objectives
- Collect network traffic generated during AI chatbot usage.
- Identify third-party domains contacted by the chatbot platform.
- Match observed domains against established tracker databases.
- Categorize identified trackers into Advertising, Analytics, Mixed, Other, and Unknown.
- Analyze and visualize third-party tracking activity for each platform.

### Platforms Tested

| Platform | URL | Capture Date |
|---|---|---|
| Manus | https://manus.im | 2026-12-09 |
| Kimi | https://www.kimi.ai | 2026-12-17 |

## 2. Technologies Used

- **Python:** Data processing and automation.
- **Playwright:** Attaches to a running Chromium browser and records network requests.
- **Chromium / Google Chrome:** Browser used for the chatbot sessions.
- **Pandas:** Data processing and analysis.
- **Matplotlib:** Charts of the analysis results.
- **DuckDuckGo Tracker Radar:** Tracker reference database.
- **Disconnect Tracking Protection:** Additional tracker reference database.

## 3. Dataset Sources

The project uses two publicly available tracker databases.

### DuckDuckGo Tracker Radar
Repository: https://github.com/duckduckgo/tracker-radar

The original dataset is processed and normalized into a CSV file containing tracker domain information.

### Disconnect Tracking Protection
Repository: https://github.com/disconnectme/disconnect-tracking-protection

The original `services.json` file is processed into a structured CSV file containing tracker domains and the service each belongs to.

**Note:** The original repositories are not included in this project. Only the processed datasets required for the analysis are kept here.

## 4. Tracker Reference Database

The `common/reference_lists/` directory contains:

| File | Description |
|---|---|
| `duckduckgo_domains_normalized.csv` | Normalized DuckDuckGo tracker domains. |
| `disconnect/disconnect_domains.csv` | Processed Disconnect tracker domains. |
| `combined_tracker_reference.csv` | Combined reference database used for tracker matching. |

The combined file keeps one row per domain per source. A domain listed by both DuckDuckGo and Disconnect appears twice, so the matcher can report which source(s) flagged it.

Each domain is assigned one of these categories:

| Category | Meaning |
|---|---|
| `advertising` | Listed as advertising or ad-motivated tracking. |
| `analytics` | Listed as analytics, audience measurement, session replay, or similar. |
| `mixed` | Listed under both advertising and analytics (DuckDuckGo). |
| `other` | Listed under another category, such as CDN, content, or social. |
| `unknown` | Present in DuckDuckGo Tracker Radar with no category assigned. |

## 5. Project Structure

```text
Chatbot_Tracking_SSD/
│
├── common/
│   ├── matcher/
│   │   └── tracker_matcher.py          # Matches a domain against the reference database
│   │
│   └── reference_lists/
│       ├── duckduckgo_domains_normalized.csv
│       ├── combined_tracker_reference.csv
│       └── disconnect/
│           └── disconnect_domains.csv
│
├── experiments/
│   └── Ghazali_Khan/
│       ├── Manus/
│       │   ├── capture/
│       │   │   └── manus_capture.py    # Records network requests
│       │   ├── data/
│       │   │   └── manus_requests.csv  # Captured traffic
│       │   └── analysis/
│       │       ├── manus_analysis.py        # Writes summary CSVs
│       │       ├── manus_visualizations.py  # Writes charts
│       │       └── results/
│       │           ├── *.csv
│       │           └── graphs/*.png
│       │
│       └── Kimi/                       # Same layout as Manus
│           ├── capture/kimi_capture.py
│           ├── data/kimi_requests.csv
│           └── analysis/
│
├── scripts/
│   ├── normalize_duckduckgo.py         # Builds the DuckDuckGo CSV
│   ├── process_disconnect.py           # Builds the Disconnect CSV
│   └── combine_reference_lists.py      # Builds the combined reference CSV
│
├── requirements.txt
├── README.md
└── .gitignore
```

## 6. System Workflow

1. **Dataset Preparation:** Obtain the DuckDuckGo and Disconnect tracker databases.
2. **Data Normalization:** Process the original datasets into structured CSV files (`scripts/`).
3. **Reference Database Creation:** Combine both datasets into one reference file.
4. **Traffic Collection:** Attach Playwright to a running Chromium browser and record every network request while the chatbot is used manually.
5. **Domain Extraction:** Extract the hostname from each request.
6. **Tracker Matching:** Compare each hostname and its parent domains against the reference database. For example, `googleads.g.doubleclick.net` matches the listed domain `doubleclick.net`.
7. **Analysis:** Summarize requests by match status, domain, resource type, source, and category, and produce charts.

## 7. Installation

Clone the repository:

```bash
git clone https://github.com/MGK-76/Chatbot_Tracking_SSD.git
cd Chatbot_Tracking_SSD
```

Create a virtual environment:

```bash
python -m venv .venv
```

Activate it on Windows:

```powershell
.venv\Scripts\Activate.ps1
```

Install dependencies:

```bash
pip install -r requirements.txt
```

Install the Playwright Chromium browser:

```bash
playwright install chromium
```

## 8. Running the Project

All commands are run from the repository root.

### Step 1: Start Chromium with remote debugging

The capture scripts attach to a browser you have already opened, so you can sign in to the chatbot normally. Start Chrome or Chromium with remote debugging on port 9222 and a separate profile folder, for example on Windows:

```powershell
& "C:\Program Files\Google\Chrome\Application\chrome.exe" --remote-debugging-port=9222 --user-data-dir="$PWD\browser_profile"
```

Recent versions of Chrome only allow remote debugging with a non-default profile, which is why `--user-data-dir` is needed. The `browser_profile/` folder is excluded from Git.

### Step 2: Capture traffic

```bash
python experiments/Ghazali_Khan/Manus/capture/manus_capture.py
```

or

```bash
python experiments/Ghazali_Khan/Kimi/capture/kimi_capture.py
```

The script opens the chatbot in a new tab if one is not already open. Use the chatbot in the browser, then return to the terminal and press **Enter** to stop. Requests are saved to the platform's `data/` folder (for example `experiments/Ghazali_Khan/Manus/data/manus_requests.csv`).

**Note:** Each run overwrites the existing requests CSV for that platform. Copy the old file first if you want to keep it.

### Step 3: Analyze and visualize

```bash
python experiments/Ghazali_Khan/Manus/analysis/manus_analysis.py
python experiments/Ghazali_Khan/Manus/analysis/manus_visualizations.py
```

Replace `Manus`/`manus` with `Kimi`/`kimi` for the Kimi experiment. Summary CSVs are written to `analysis/results/` and charts to `analysis/results/graphs/`.

### Rebuilding the reference database (optional)

The processed reference lists are already included, so this step is only needed to update them. Download the original DuckDuckGo and Disconnect repositories, set the `INPUT_FILE` path at the top of `normalize_duckduckgo.py` and `process_disconnect.py` to your local copies, and run:

```bash
python scripts/normalize_duckduckgo.py
python scripts/process_disconnect.py
python scripts/combine_reference_lists.py
```

### Testing the matcher

```bash
python common/matcher/tracker_matcher.py
```

This loads the reference database and prints match results for a few sample domains.

## 9. Output Format

Each captured request is stored as one row:

| Column | Description |
|---|---|
| `timestamp_utc` | Time the request was observed. |
| `domain` | Hostname contacted. |
| `method` | HTTP method (GET, POST, ...). |
| `resource_type` | Playwright resource type (script, image, fetch, ...). |
| `match_status` | `matched` or `unmatched`. |
| `matched_sources` | Reference source(s) that listed the domain. |
| `matched_categories` | Category or categories assigned by those sources. |

Repeated requests with the same method, URL, and resource type are recorded once.

## 10. Repository Management

The repository contains the processed datasets and project scripts required for the research.

The following items are excluded:

- Original DuckDuckGo and Disconnect repositories.
- Python virtual environments.
- Python cache files.
- Temporary development files.
- Browser session profiles and credentials.

## 11. Research Scope

This project focuses on identifying third-party tracking domains observed during AI chatbot usage.

A domain matching a known tracker database indicates that it is recognized as a tracking-related domain. It does not, by itself, establish that personal information was collected or transmitted.

The results should therefore be interpreted as observed network activity and tracker-domain matches rather than definitive evidence of data collection.
