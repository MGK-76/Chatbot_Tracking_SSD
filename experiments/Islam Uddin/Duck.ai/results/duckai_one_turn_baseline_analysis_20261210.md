# Duck.ai One-Turn Baseline Analysis

- Experiment ID: `20261210`
- HAR file: `duckai_one_turn_baseline_20261210_133232.har`
- Standardized prompt: `diabetic clinics near me`
- Total outgoing requests: **88**
- Unique hostnames: **3**

## Destination Request Counts

| Hostname | Requests |
|---|---:|
| duck.ai | 43 |
| external-content.duckduckgo.com | 4 |
| improving.duckduckgo.com | 41 |

## Recipient Classifications

| Classification | Requests |
|---|---:|
| first-party | 43 |
| platform-party | 45 |

## Prompt Matching

- Complete prompt: `diabetic clinics near me`
- Unique matching requests: **2**
- Third-party matching requests: **0**
- Matching request numbers: `[46, 72]`

The prompt was detected in outgoing requests addressed to the Duck.ai service.

## Registered Marker Matching

- Registered targets: **7**
- Unique matching requests: **0**
- Third-party matching requests: **0**

No registered synthetic marker matches were detected in the inspected outgoing request fields.

## Interpretation

- The standardized prompt was transmitted to the Duck.ai service endpoint.
- No registered synthetic markers were detected in the inspected outgoing requests.
- No marker-based evidence of third-party disclosure was detected.
- First-party means the recipient shares the chatbot landing page's registered domain; platform-party means a different registered domain with the same verified owner; third-party means a different registered domain with a different verified owner.
- Ownership classification does not independently establish the specific purpose of every subdomain request.

## Limitations

- Only outgoing HAR request fields were inspected.
- Only registered marker variants and the complete standardized prompt were searched.
- No marker match does not prove that no other data was transmitted.
- Transformed, encrypted, or unrecognized information may not be detected.
- Request counts alone do not measure privacy exposure.

## Output Files

- `data\processed\duckai_one_turn_baseline_matches_20261210.csv`
- `data\processed\duckai_one_turn_baseline_analysis_20261210.json`
