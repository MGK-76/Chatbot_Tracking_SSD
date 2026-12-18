# Claude One-Turn Baseline: Evidence Analysis

**Experiment date:** 10 December 2026  
**HAR version:** 1.2  
**Capture status:** incomplete  
**Total network requests:** 1122

## 1. Network inventory

| Measurement | Result |
|---|---:|
| Total requests | 1122 |
| Unique known hostnames | 6 |
| Prompt-matching requests | 2 |

### Requests by hostname

| Hostname | Requests |
|---|---:|
| `assets-proxy.anthropic.com` | 1068 |
| `claude.ai` | 37 |
| `(unknown)` | 8 |
| `lh3.googleusercontent.com` | 6 |
| `s-cdn.anthropic.com` | 1 |
| `a.claude.ai` | 1 |
| `maps.claudeusercontent.com` | 1 |

### HTTP methods

| Method | Requests |
|---|---:|
| GET | 1102 |
| POST | 19 |
| PATCH | 1 |

### HTTP status codes

| Status | Requests |
|---|---:|
| 200 | 1103 |
| 0 | 6 |
| 304 | 1 |
| 204 | 5 |
| 404 | 1 |
| 202 | 6 |

## 2. Requests containing the baseline prompt

| HAR entry | Host | Endpoint | Method | Status | Response type | Response size |
|---:|---|---|---|---:|---|---:|
| 196 | `claude.ai` | `/api/organizations/[ID]/chat_conversations/[ID]/completion` | POST | 200 | text/event-stream | 108099 |
| 625 | `claude.ai` | `/api/organizations/[ID]/chat_conversations/[ID]/title` | POST | 200 | application/json | 37 |

## 3. Interpretation

- The baseline prompt appeared in two POST requests to `claude.ai`.
- Entry 196 targeted the conversation completion endpoint. Its response was HTTP 200 with `text/event-stream` content and a recorded response size of 108,099 bytes.
- Entry 625 targeted the conversation title endpoint. Its response was HTTP 200 with `application/json` content and a recorded response size of 37 bytes.
- These observations demonstrate transmission to Claude's first-party platform. They do not establish disclosure to a third party.
- The two matches may represent different stages of the same interaction; they should not be counted as two independent disclosures.

## 4. Capture limitation

The capture summary records status `incomplete`, completion detected `False`, and completion method `timeout`.

Claude visibly returned an answer in the browser, but the automation did not detect completion before timeout. Therefore, this is a valid HAR containing the submitted prompt, but it must remain labelled as an incomplete automated capture.

## 5. Research limitations

- HAR capture covers only traffic observed while network capture was enabled.
- Missing marker matches do not prove that no data was transmitted.
- Request volume alone is not evidence of privacy exposure.
- These results do not establish third-party disclosure or persistent memory.

## 6. Evidence source

Original HAR: `data\raw\claude_one_turn_baseline_20261210_173504.har`

The original HAR has not been modified. This report contains aggregate metadata and sanitized endpoint information, not raw request or response bodies.
