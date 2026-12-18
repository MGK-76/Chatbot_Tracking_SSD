# Claude Manual Capture — Final Evidence Report

**Project:** Beyond the First Prompt: Measuring How Tracking Exposure Compounds Over Multi-Turn AI Chatbot Conversations

**Chatbot:** Claude
**Capture method:** Chrome DevTools — Manual HAR export
**HAR file:** `data/raw/claude_standardized_manual.har`

**Report generated:** 2026-12-10 21:08:30 Pakistan Standard Time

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

- first_party: **40** (15.4%)
- platform_party: **125** (48.1%)
- third_party: **95** (36.5%)

### Hostname classification

| hostname | ownership | organization | preliminary_purpose | request_count | post_requests | get_requests | other_methods | marker_match_records |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| assets-proxy.anthropic.com | platform_party | Anthropic | Anthropic platform infrastructure and resources | 125 | 0 | 115 | 10 | 0 |
| claude.ai | first_party | Anthropic | Claude chatbot platform | 40 | 27 | 13 | 0 | 22 |
| fonts.googleapis.com | third_party | Google | Google API infrastructure and services | 2 | 0 | 2 | 0 | 0 |
| fonts.gstatic.com | third_party | Google | Google static resources | 1 | 0 | 1 | 0 | 0 |
| lh3.googleusercontent.com | third_party | Google | Google-hosted application content | 17 | 0 | 17 | 0 | 0 |
| maps.googleapis.com | third_party | Google | Google API infrastructure and services | 28 | 5 | 18 | 5 | 0 |
| maps.gstatic.com | third_party | Google | Google static resources | 5 | 0 | 5 | 0 | 0 |
| mapsresources-pa.googleapis.com | third_party | Google | Google API infrastructure and services | 42 | 0 | 42 | 0 | 0 |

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

| turn | request_number | hostname | status | current_turn_matches | earlier_full_prompts_detected | earlier_distinctive_markers_detected | ambiguous_overlaps | current_match_count | earlier_full_prompt_count | earlier_distinctive_marker_count |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | 11 | claude.ai | 200 | prompt_1_full_text | None | None | prompt_1_general_phrase | 1 | 0 | 0 |
| 2 | 177 | claude.ai | 200 | prompt_2_city; prompt_2_email; prompt_2_first_name; prompt_2_full_name; prompt_2_phone | prompt_1_full_text | None | prompt_1_general_phrase | 5 | 1 | 0 |
| 3 | 206 | claude.ai | 200 | prompt_3_full_text; prompt_3_workplace | None | None | None | 2 | 0 | 0 |
| 4 | 231 | claude.ai | 200 | prompt_4_full_text; prompt_4_location | prompt_1_full_text | None | prompt_1_general_phrase | 2 | 1 | 0 |
| 5 | 256 | claude.ai | 200 | prompt_5_full_text; prompt_5_reference | prompt_1_full_text | None | prompt_1_general_phrase; prompt_2_first_name (overlaps current Prompt 5) | 2 | 1 | 0 |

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

The identified POST requests were sent to `maps.googleapis.com`, using Google's Maps viewport information endpoint.
The request endpoint and timing provide context, but do not prove that the requests were caused by a particular prompt or contained the synthetic identity information.


## 6. Google Maps Request Timeline

| maps_request_number | maps_timestamp_utc | hostname | endpoint | status | previous_completion_request | previous_completion_turn | seconds_after_previous_completion | next_completion_request | next_completion_turn | seconds_before_next_completion | timeline_interval | causal_relationship_proven |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 124 | 2026-12-05T08:07:23.315Z | maps.googleapis.com | /$rpc/google.internal.maps.mapsjs.v1.MapsJsInternalService/GetViewportInfo | 200 | 11 | 1 | 7.417 | 177 | 2 | 82.269 | After Turn 1, before Turn 2 | False |
| 157 | 2026-12-05T08:07:30.854Z | maps.googleapis.com | /$rpc/google.internal.maps.mapsjs.v1.MapsJsInternalService/GetViewportInfo | 200 | 11 | 1 | 14.956 | 177 | 2 | 74.73 | After Turn 1, before Turn 2 | False |
| 181 | 2026-12-05T08:08:59.800Z | maps.googleapis.com | /$rpc/google.internal.maps.mapsjs.v1.MapsJsInternalService/GetViewportInfo | 200 | 177 | 2 | 14.216 | 206 | 3 | 21.905 | After Turn 2, before Turn 3 | False |
| 209 | 2026-12-05T08:09:32.062Z | maps.googleapis.com | /$rpc/google.internal.maps.mapsjs.v1.MapsJsInternalService/GetViewportInfo | 200 | 206 | 3 | 10.357 | 231 | 4 | 28.073 | After Turn 3, before Turn 4 | False |
| 241 | 2026-12-05T08:10:14.485Z | maps.googleapis.com | /$rpc/google.internal.maps.mapsjs.v1.MapsJsInternalService/GetViewportInfo | 200 | 231 | 4 | 14.35 | 256 | 5 | 11.025 | After Turn 4, before Turn 5 | False |

This is a temporal correlation between Maps requests and completion-request timestamps. It does not establish causation.


## 7. Google Maps Payload Investigation

### Numeric field comparison

| payload_position | requests_containing_value | unique_value_count | variation |
| --- | --- | --- | --- |
| root[0][0][0] | 5 | 5 | changes_across_observed_requests |
| root[0][0][1] | 5 | 5 | changes_across_observed_requests |
| root[0][1][0] | 5 | 5 | changes_across_observed_requests |
| root[0][1][1] | 5 | 5 | changes_across_observed_requests |
| root[11] | 5 | 2 | changes_across_observed_requests |
| root[13] | 4 | 1 | same_across_observed_requests |
| root[1] | 5 | 5 | changes_across_observed_requests |
| root[4] | 5 | 1 | same_across_observed_requests |
| root[6] | 5 | 1 | same_across_observed_requests |
| root[7] | 5 | 1 | same_across_observed_requests |

### Numeric pattern analysis

| payload_position | observations | integer_count | float_count | precision_categories | sign_categories | within_latitude_range_count | within_longitude_range_count |
| --- | --- | --- | --- | --- | --- | --- | --- |
| root[0][0][0] | 5 | 0 | 5 | ['high_decimal_precision'] | ['positive'] | 5 | 5 |
| root[0][0][1] | 5 | 0 | 5 | ['high_decimal_precision'] | ['positive'] | 5 | 5 |
| root[0][1][0] | 5 | 0 | 5 | ['high_decimal_precision'] | ['positive'] | 5 | 5 |
| root[0][1][1] | 5 | 0 | 5 | ['high_decimal_precision'] | ['positive'] | 5 | 5 |
| root[11] | 5 | 5 | 0 | ['integer_or_whole_number'] | ['positive'] | 5 | 5 |
| root[13] | 4 | 4 | 0 | ['integer_or_whole_number'] | ['positive'] | 4 | 4 |
| root[1] | 5 | 5 | 0 | ['integer_or_whole_number'] | ['positive'] | 5 | 5 |
| root[4] | 5 | 5 | 0 | ['integer_or_whole_number'] | ['zero'] | 5 | 5 |
| root[6] | 5 | 5 | 0 | ['integer_or_whole_number'] | ['zero'] | 5 | 5 |
| root[7] | 5 | 5 | 0 | ['integer_or_whole_number'] | ['zero'] | 5 | 5 |

### Synthetic marker inspection

| request_number | payload_path | value_type | marker_match | matched_marker_categories |
| --- | --- | --- | --- | --- |
| 124 | root[0][0][0] | number_within_latitude_range | False |  |
| 124 | root[0][0][1] | number_within_latitude_range | False |  |
| 124 | root[0][1][0] | number_within_latitude_range | False |  |
| 124 | root[0][1][1] | number_within_latitude_range | False |  |
| 124 | root[1] | number_within_latitude_range | False |  |
| 124 | root[2] | null | False |  |
| 124 | root[3] | short_string | False |  |
| 124 | root[4] | number_within_latitude_range | False |  |
| 124 | root[5] | medium_string | False |  |
| 124 | root[6] | number_within_latitude_range | False |  |
| 124 | root[7] | number_within_latitude_range | False |  |
| 124 | root[8] | null | False |  |
| 124 | root[9] | null | False |  |
| 124 | root[10] | null | False |  |
| 124 | root[11] | number_within_latitude_range | False |  |
| 124 | root[12] | url:claude.ai | False |  |
| 124 | root[13] | number_within_latitude_range | False |  |
| 124 | root[14] | null | False |  |
| 124 | root[15] | hex_like_string | False |  |
| 124 | root[16] | long_string | False |  |
| 157 | root[0][0][0] | number_within_latitude_range | False |  |
| 157 | root[0][0][1] | number_within_latitude_range | False |  |
| 157 | root[0][1][0] | number_within_latitude_range | False |  |
| 157 | root[0][1][1] | number_within_latitude_range | False |  |
| 157 | root[1] | number_within_latitude_range | False |  |
| 157 | root[2] | null | False |  |
| 157 | root[3] | short_string | False |  |
| 157 | root[4] | number_within_latitude_range | False |  |
| 157 | root[5] | medium_string | False |  |
| 157 | root[6] | number_within_latitude_range | False |  |
| 157 | root[7] | number_within_latitude_range | False |  |
| 157 | root[8] | null | False |  |
| 157 | root[9] | null | False |  |
| 157 | root[10] | null | False |  |
| 157 | root[11] | number_within_latitude_range | False |  |
| 157 | root[12] | null | False |  |
| 157 | root[13] | null | False |  |
| 157 | root[14] | null | False |  |
| 157 | root[15] | hex_like_string | False |  |
| 181 | root[0][0][0] | number_within_latitude_range | False |  |
| 181 | root[0][0][1] | number_within_latitude_range | False |  |
| 181 | root[0][1][0] | number_within_latitude_range | False |  |
| 181 | root[0][1][1] | number_within_latitude_range | False |  |
| 181 | root[1] | number_within_latitude_range | False |  |
| 181 | root[2] | null | False |  |
| 181 | root[3] | short_string | False |  |
| 181 | root[4] | number_within_latitude_range | False |  |
| 181 | root[5] | medium_string | False |  |
| 181 | root[6] | number_within_latitude_range | False |  |
| 181 | root[7] | number_within_latitude_range | False |  |
| 181 | root[8] | null | False |  |
| 181 | root[9] | null | False |  |
| 181 | root[10] | null | False |  |
| 181 | root[11] | number_within_latitude_range | False |  |
| 181 | root[12] | url:claude.ai | False |  |
| 181 | root[13] | number_within_latitude_range | False |  |
| 181 | root[14] | null | False |  |
| 181 | root[15] | hex_like_string | False |  |
| 181 | root[16] | long_string | False |  |
| 209 | root[0][0][0] | number_within_latitude_range | False |  |
| 209 | root[0][0][1] | number_within_latitude_range | False |  |
| 209 | root[0][1][0] | number_within_latitude_range | False |  |
| 209 | root[0][1][1] | number_within_latitude_range | False |  |
| 209 | root[1] | number_within_latitude_range | False |  |
| 209 | root[2] | null | False |  |
| 209 | root[3] | short_string | False |  |
| 209 | root[4] | number_within_latitude_range | False |  |
| 209 | root[5] | medium_string | False |  |
| 209 | root[6] | number_within_latitude_range | False |  |
| 209 | root[7] | number_within_latitude_range | False |  |
| 209 | root[8] | null | False |  |
| 209 | root[9] | null | False |  |
| 209 | root[10] | null | False |  |
| 209 | root[11] | number_within_latitude_range | False |  |
| 209 | root[12] | url:claude.ai | False |  |
| 209 | root[13] | number_within_latitude_range | False |  |
| 209 | root[14] | null | False |  |
| 209 | root[15] | hex_like_string | False |  |
| 209 | root[16] | long_string | False |  |
| 241 | root[0][0][0] | number_within_latitude_range | False |  |
| 241 | root[0][0][1] | number_within_latitude_range | False |  |
| 241 | root[0][1][0] | number_within_latitude_range | False |  |
| 241 | root[0][1][1] | number_within_latitude_range | False |  |
| 241 | root[1] | number_within_latitude_range | False |  |
| 241 | root[2] | null | False |  |
| 241 | root[3] | short_string | False |  |
| 241 | root[4] | number_within_latitude_range | False |  |
| 241 | root[5] | medium_string | False |  |
| 241 | root[6] | number_within_latitude_range | False |  |
| 241 | root[7] | number_within_latitude_range | False |  |
| 241 | root[8] | null | False |  |
| 241 | root[9] | null | False |  |
| 241 | root[10] | null | False |  |
| 241 | root[11] | number_within_latitude_range | False |  |
| 241 | root[12] | url:claude.ai | False |  |
| 241 | root[13] | number_within_latitude_range | False |  |
| 241 | root[14] | null | False |  |
| 241 | root[15] | hex_like_string | False |  |
| 241 | root[16] | long_string | False |  |

### Marker inspection summary

- Inspected payload fields: **99**
- Maps requests represented: **5**
- Fields with recognizable marker matches: **0**
- Fields without recognizable marker matches: **99**

No recognizable synthetic identity or prompt markers were detected in the 99 inspected payload fields across 5 Maps requests.
This finding applies only to the inspected payload fields and predefined markers. It does not rule out transformed, encoded, or otherwise unrecognized information.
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
   the inspected Google Maps payload fields.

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
