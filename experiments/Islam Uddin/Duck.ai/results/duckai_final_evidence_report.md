# Duck.ai Final Evidence Report

## 1. Experiment overview

- HAR requests: 117
- Unique hostnames: 3
- Marker match records: 14
- Unique matched requests: 6
- Explicit third-party match records: 0
- Invalid request numbers: 0
- Matches outside turn windows: 0

## 2. Request classification counts

| Classification | Requests |
|---|---:|
| first_party_platform | 48 |
| platform_party | 69 |

## 3. Domain classification

| Hostname | Registered domain | Classification | Owner | Requests | Matched requests | Match records |
|---|---|---|---|---:|---:|---:|
| duck.ai | duck.ai | first_party_platform | Duck Duck Go, Inc. | 48 | 6 | 14 |
| external-content.duckduckgo.com | duckduckgo.com | platform_party | Duck Duck Go, Inc. | 1 | 0 | 0 |
| improving.duckduckgo.com | duckduckgo.com | platform_party | Duck Duck Go, Inc. | 68 | 0 | 0 |

## 4. Content matches by turn

| Turn | Match records | Matched requests | Categories | Third-party matches |
|---:|---:|---:|---|---:|
| 1 | 0 | 0 | None | 0 |
| 2 | 2 | 2 | conversation_content | 0 |
| 3 | 6 | 2 | conversation_content, email, location | 0 |
| 4 | 3 | 1 | conversation_content, email, location | 0 |
| 5 | 3 | 1 | conversation_content, email, location | 0 |

## 5. Telemetry summary

- Generic telemetry events: 6
- Generic telemetry request-body bytes: 5122

| Turn | Generic events | Body bytes | First-token median | Last-token median |
|---:|---:|---:|---:|---:|
| 1 | 0 | 0 | N/A | N/A |
| 2 | 2 | 1717 | 1177 | 1296 |
| 3 | 2 | 1702 | 1008.0 | 1070.0 |
| 4 | 1 | 852 | 1477 | 2545 |
| 5 | 1 | 851 | 849 | 1411 |

Telemetry values are taken from the existing per-turn telemetry analysis CSV. They are not additional marker matches.

## 6. Interpretation and limitations

- Domain classifications are loaded from `data/domain_ownership.json` through `recipient_classifier.py`.
- First-party means the chatbot's own registered domain.
- Platform-party means a separate domain owned by the same organization as the chatbot platform.
- Third-party means a domain classified as belonging to a separate organization.
- Marker matches indicate recognizable test content in captured requests; they do not establish how the recipient uses that content.
- The original matcher classification is preserved separately from the central ownership classification.
- A third-party domain receiving a request does not by itself prove that the request contains conversation content.
- No marker match does not prove that no information was sent; transformed, encoded, encrypted, or unrecognized data may not be detected.
- Same-conversation transmission does not prove persistent cross-session memory.
- Domain ownership classification does not establish the specific purpose of every individual subdomain request.

## 7. Evidence files

- Request-level matches: `duckai_request_level_matches.csv`
- Domain classification: `duckai_domain_classification.csv`
- Exposure summary: `duckai_exposure_summary.json`
- Telemetry source: `duckai_telemetry_by_turn.csv`
