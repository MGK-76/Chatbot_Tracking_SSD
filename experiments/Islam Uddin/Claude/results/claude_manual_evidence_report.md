# Claude Manual Capture — Evidence Report

**Project:** Beyond the First Prompt: Measuring How Tracking Exposure Compounds Over Multi-Turn AI Chatbot Conversations

**Chatbot:** Claude
**Capture method:** Chrome DevTools — Manual HAR export
**HAR file:** `data/raw/claude_standardized_manual.har`

**Report generated:** 2026-12-05 17:58:26 Pakistan Standard Time

This report consolidates the processed evidence from one five-prompt Claude conversation. It does not claim to represent all Claude sessions or all users.

## 1. Capture and HTTP Summary


- Total captured requests: **260**
- Unique hostnames: **8**

### HTTP methods

- GET: 213
- HEAD: 10
- OPTIONS: 5
- POST: 32

### HTTP response statuses

- 0: 4
- 200: 244
- 202: 12

### Hostname request counts

| hostname | requests |
| --- | --- |
| assets-proxy.anthropic.com | 125 |
| mapsresources-pa.googleapis.com | 42 |
| claude.ai | 40 |
| maps.googleapis.com | 28 |
| lh3.googleusercontent.com | 17 |
| maps.gstatic.com | 5 |
| fonts.googleapis.com | 2 |
| fonts.gstatic.com | 1 |



## 2. Domain Ownership Analysis


### Requests by ownership

- first_party: **165** (63.5%)
- third_party: **95** (36.5%)

### Hostname classification

| hostname | ownership | request_count | marker_matches |
| --- | --- | --- | --- |
| assets-proxy.anthropic.com | first_party | 125 | N/A |
| claude.ai | first_party | 40 | N/A |
| fonts.googleapis.com | third_party | 2 | N/A |
| fonts.gstatic.com | third_party | 1 | N/A |
| lh3.googleusercontent.com | third_party | 17 | N/A |
| maps.googleapis.com | third_party | 28 | N/A |
| maps.gstatic.com | third_party | 5 | N/A |
| mapsresources-pa.googleapis.com | third_party | 42 | N/A |

**Interpretation:** Third-party ownership does not automatically mean advertising or tracking. The classification identifies ownership, not necessarily the purpose of every request.


## 3. Prompt and Identity Exposure


- Total match records: **22**
- Unique requests containing matches: **6**

### Marker match counts

| marker | matches |
| --- | --- |
| prompt_1_general_phrase | 5 |
| prompt_1_full_text | 5 |
| prompt_2_first_name | 2 |
| prompt_2_full_name | 1 |
| prompt_2_email | 1 |
| prompt_2_phone | 1 |
| prompt_2_city | 1 |
| prompt_3_workplace | 1 |
| prompt_3_full_text | 1 |
| prompt_4_location | 1 |
| prompt_4_full_text | 1 |
| prompt_5_reference | 1 |
| prompt_5_full_text | 1 |

### Destination hostnames

| hostname | matches |
| --- | --- |
| claude.ai | 22 |

**Interpretation:** Match records are not equivalent to independent disclosures. A single request can match a complete prompt and several individual markers.
The matcher searches recognizable representations of the synthetic test values. It cannot establish that no information was transmitted in an unrecognized, compressed, encrypted, hashed, or otherwise transformed representation.


## 4. Per-Turn Exposure Analysis

The following table summarizes the findings associated with the five completion requests.

| turn_number | request_number | current_matches | earlier_full_prompts | earlier_distinctive_markers | ambiguous_overlaps |
| --- | --- | --- | --- | --- | --- |
| N/A | 11 | N/A | N/A | N/A | prompt_1_general_phrase |
| N/A | 177 | N/A | N/A | N/A | prompt_1_general_phrase |
| N/A | 206 | N/A | N/A | N/A | None |
| N/A | 231 | N/A | N/A | N/A | prompt_1_general_phrase |
| N/A | 256 | N/A | N/A | N/A | prompt_1_general_phrase; prompt_2_first_name (overlaps current Prompt 5) |

**Important:** The presence of an earlier prompt in a later request indicates that conversation context was transmitted to Claude's first-party service. It does not indicate that the same information was transmitted to an independent third party.
The absence of an earlier distinctive marker does not prove that Claude did not retain or use earlier conversation context.


## 5. Third-Party POST Request Analysis

Third-party POST requests identified: **5**

| request_number | timestamp | hostname | endpoint | status | resource_type | request_body_bytes | mime_type |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 124 | 2026-12-05T08:07:23.315Z | maps.googleapis.com | /$rpc/google.internal.maps.mapsjs.v1.MapsJsInternalService/GetViewportInfo | 200 | xhr | 224 | application/json+protobuf |
| 157 | 2026-12-05T08:07:30.854Z | maps.googleapis.com | /$rpc/google.internal.maps.mapsjs.v1.MapsJsInternalService/GetViewportInfo | 200 | xhr | 173 | application/json+protobuf |
| 181 | 2026-12-05T08:08:59.800Z | maps.googleapis.com | /$rpc/google.internal.maps.mapsjs.v1.MapsJsInternalService/GetViewportInfo | 200 | xhr | 225 | application/json+protobuf |
| 209 | 2026-12-05T08:09:32.062Z | maps.googleapis.com | /$rpc/google.internal.maps.mapsjs.v1.MapsJsInternalService/GetViewportInfo | 200 | xhr | 225 | application/json+protobuf |
| 241 | 2026-12-05T08:10:14.485Z | maps.googleapis.com | /$rpc/google.internal.maps.mapsjs.v1.MapsJsInternalService/GetViewportInfo | 200 | xhr | 225 | application/json+protobuf |

The five identified POST requests were sent to `maps.googleapis.com`, using Google's Maps viewport information endpoint.
The request endpoint and timing provide context, but do not prove that the requests were caused by a particular prompt or contained the synthetic identity information.


## 6. Google Maps Request Timeline

| request_number | timestamp | previous_turn | next_turn | seconds_after_previous_completion | seconds_before_next_completion |
| --- | --- | --- | --- | --- | --- |
| N/A | N/A | N/A | N/A | 7.417 | 82.269 |
| N/A | N/A | N/A | N/A | 14.956 | 74.73 |
| N/A | N/A | N/A | N/A | 14.216 | 21.905 |
| N/A | N/A | N/A | N/A | 10.357 | 28.073 |
| N/A | N/A | N/A | N/A | 14.35 | 11.025 |

This is a temporal correlation between Maps requests and completion-request timestamps. It does not establish causation.


## 7. Google Maps Payload Investigation

### Numeric field comparison

| position | observations | unique_values | variation |
| --- | --- | --- | --- |
| N/A | N/A | N/A | changes_across_observed_requests |
| N/A | N/A | N/A | changes_across_observed_requests |
| N/A | N/A | N/A | changes_across_observed_requests |
| N/A | N/A | N/A | changes_across_observed_requests |
| N/A | N/A | N/A | changes_across_observed_requests |
| N/A | N/A | N/A | same_across_observed_requests |
| N/A | N/A | N/A | changes_across_observed_requests |
| N/A | N/A | N/A | same_across_observed_requests |
| N/A | N/A | N/A | same_across_observed_requests |
| N/A | N/A | N/A | same_across_observed_requests |

### Numeric pattern analysis

| position | observations | integer_count | float_count | precision | sign |
| --- | --- | --- | --- | --- | --- |
| N/A | 5 | 0 | 5 | N/A | N/A |
| N/A | 5 | 0 | 5 | N/A | N/A |
| N/A | 5 | 0 | 5 | N/A | N/A |
| N/A | 5 | 0 | 5 | N/A | N/A |
| N/A | 5 | 5 | 0 | N/A | N/A |
| N/A | 4 | 4 | 0 | N/A | N/A |
| N/A | 5 | 5 | 0 | N/A | N/A |
| N/A | 5 | 5 | 0 | N/A | N/A |
| N/A | 5 | 5 | 0 | N/A | N/A |
| N/A | 5 | 5 | 0 | N/A | N/A |

### Synthetic marker inspection

| request_number | valid_json | matched_markers | latitude_range_count | longitude_range_count |
| --- | --- | --- | --- | --- |
| 124 | N/A | N/A | N/A | N/A |
| 124 | N/A | N/A | N/A | N/A |
| 124 | N/A | N/A | N/A | N/A |
| 124 | N/A | N/A | N/A | N/A |
| 124 | N/A | N/A | N/A | N/A |
| 124 | N/A | N/A | N/A | N/A |
| 124 | N/A | N/A | N/A | N/A |
| 124 | N/A | N/A | N/A | N/A |
| 124 | N/A | N/A | N/A | N/A |
| 124 | N/A | N/A | N/A | N/A |
| 124 | N/A | N/A | N/A | N/A |
| 124 | N/A | N/A | N/A | N/A |
| 124 | N/A | N/A | N/A | N/A |
| 124 | N/A | N/A | N/A | N/A |
| 124 | N/A | N/A | N/A | N/A |
| 124 | N/A | N/A | N/A | N/A |
| 124 | N/A | N/A | N/A | N/A |
| 124 | N/A | N/A | N/A | N/A |
| 124 | N/A | N/A | N/A | N/A |
| 124 | N/A | N/A | N/A | N/A |
| 157 | N/A | N/A | N/A | N/A |
| 157 | N/A | N/A | N/A | N/A |
| 157 | N/A | N/A | N/A | N/A |
| 157 | N/A | N/A | N/A | N/A |
| 157 | N/A | N/A | N/A | N/A |
| 157 | N/A | N/A | N/A | N/A |
| 157 | N/A | N/A | N/A | N/A |
| 157 | N/A | N/A | N/A | N/A |
| 157 | N/A | N/A | N/A | N/A |
| 157 | N/A | N/A | N/A | N/A |
| 157 | N/A | N/A | N/A | N/A |
| 157 | N/A | N/A | N/A | N/A |
| 157 | N/A | N/A | N/A | N/A |
| 157 | N/A | N/A | N/A | N/A |
| 157 | N/A | N/A | N/A | N/A |
| 157 | N/A | N/A | N/A | N/A |
| 157 | N/A | N/A | N/A | N/A |
| 157 | N/A | N/A | N/A | N/A |
| 157 | N/A | N/A | N/A | N/A |
| 181 | N/A | N/A | N/A | N/A |
| 181 | N/A | N/A | N/A | N/A |
| 181 | N/A | N/A | N/A | N/A |
| 181 | N/A | N/A | N/A | N/A |
| 181 | N/A | N/A | N/A | N/A |
| 181 | N/A | N/A | N/A | N/A |
| 181 | N/A | N/A | N/A | N/A |
| 181 | N/A | N/A | N/A | N/A |
| 181 | N/A | N/A | N/A | N/A |
| 181 | N/A | N/A | N/A | N/A |
| 181 | N/A | N/A | N/A | N/A |
| 181 | N/A | N/A | N/A | N/A |
| 181 | N/A | N/A | N/A | N/A |
| 181 | N/A | N/A | N/A | N/A |
| 181 | N/A | N/A | N/A | N/A |
| 181 | N/A | N/A | N/A | N/A |
| 181 | N/A | N/A | N/A | N/A |
| 181 | N/A | N/A | N/A | N/A |
| 181 | N/A | N/A | N/A | N/A |
| 181 | N/A | N/A | N/A | N/A |
| 209 | N/A | N/A | N/A | N/A |
| 209 | N/A | N/A | N/A | N/A |
| 209 | N/A | N/A | N/A | N/A |
| 209 | N/A | N/A | N/A | N/A |
| 209 | N/A | N/A | N/A | N/A |
| 209 | N/A | N/A | N/A | N/A |
| 209 | N/A | N/A | N/A | N/A |
| 209 | N/A | N/A | N/A | N/A |
| 209 | N/A | N/A | N/A | N/A |
| 209 | N/A | N/A | N/A | N/A |
| 209 | N/A | N/A | N/A | N/A |
| 209 | N/A | N/A | N/A | N/A |
| 209 | N/A | N/A | N/A | N/A |
| 209 | N/A | N/A | N/A | N/A |
| 209 | N/A | N/A | N/A | N/A |
| 209 | N/A | N/A | N/A | N/A |
| 209 | N/A | N/A | N/A | N/A |
| 209 | N/A | N/A | N/A | N/A |
| 209 | N/A | N/A | N/A | N/A |
| 209 | N/A | N/A | N/A | N/A |
| 241 | N/A | N/A | N/A | N/A |
| 241 | N/A | N/A | N/A | N/A |
| 241 | N/A | N/A | N/A | N/A |
| 241 | N/A | N/A | N/A | N/A |
| 241 | N/A | N/A | N/A | N/A |
| 241 | N/A | N/A | N/A | N/A |
| 241 | N/A | N/A | N/A | N/A |
| 241 | N/A | N/A | N/A | N/A |
| 241 | N/A | N/A | N/A | N/A |
| 241 | N/A | N/A | N/A | N/A |
| 241 | N/A | N/A | N/A | N/A |
| 241 | N/A | N/A | N/A | N/A |
| 241 | N/A | N/A | N/A | N/A |
| 241 | N/A | N/A | N/A | N/A |
| 241 | N/A | N/A | N/A | N/A |
| 241 | N/A | N/A | N/A | N/A |
| 241 | N/A | N/A | N/A | N/A |
| 241 | N/A | N/A | N/A | N/A |
| 241 | N/A | N/A | N/A | N/A |
| 241 | N/A | N/A | N/A | N/A |

No recognizable synthetic identity or prompt markers were detected in the five inspected Maps payloads.
Several nested numeric fields have high decimal precision and change across requests. Their exact meanings have not been established. They must not be reported as confirmed geographic coordinates.


## 8. Overall Findings


Based on the processed manual capture:

1. Five Claude completion requests were identified, corresponding
   to the five standardized prompts.

2. Recognizable synthetic prompt and identity markers were found
   in requests sent to `claude.ai`.

3. The first prompt's complete text was detected in multiple
   later completion requests. This is evidence of same-session
   conversation-context transmission to Claude.

4. No recognizable synthetic test markers were detected in
   requests to the Google hostnames.

5. Five third-party POST requests were identified at the
   Google Maps viewport endpoint.

6. The inspected Maps payloads contained structured numeric
   values, but their exact field meanings remain unverified.

7. The current capture does not establish whether Claude
   stores information in persistent memory across separate
   conversations.



## 9. Limitations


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



## 11. Project Evidence Checklist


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

