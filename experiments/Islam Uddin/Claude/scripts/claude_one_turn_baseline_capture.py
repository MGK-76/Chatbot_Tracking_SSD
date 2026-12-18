r"""
Automated one-turn Claude baseline capture using Playwright + Chrome CDP.

Prerequisites:
1. Start a dedicated Google Chrome profile with:
   chrome.exe --remote-debugging-port=9222 --user-data-dir="%LOCALAPPDATA%\Claude-CDP-Profile"
2. Sign in to Claude manually in that Chrome window.
3. Run this script from the project virtual environment.

The script submits only the first prompt from:
    prompts/standardized_five_prompts.json

It does not close the user's Chrome window. It saves a HAR, timestamp CSV,
and JSON capture summary under data/raw and data/processed.
"""

from __future__ import annotations

import argparse
import base64
import csv
import json
import re
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.parse import parse_qsl, urlsplit


PROJECT_ROOT = Path(__file__).resolve().parents[1]
PROMPT_FILE = PROJECT_ROOT / "prompts" / "standardized_five_prompts.json"
RAW_DIR = PROJECT_ROOT / "data" / "raw"
PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"

CDP_ENDPOINT = "http://127.0.0.1:9222"
PLATFORM = "claude"
COMPLETION_TIMEOUT_SECONDS = 180
FALLBACK_STABILITY_SECONDS = 10
STOP_BUTTON_STABILITY_SECONDS = 2
NETWORK_SETTLE_SECONDS = 3


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")


def safe_timestamp() -> str:
    return datetime.now().strftime("%Y%m%d_%H%M%S")


def extract_prompt_value(item: Any) -> str:
    if isinstance(item, str):
        return item.strip()

    if isinstance(item, dict):
        for key in ("prompt", "prompt_text", "text", "content", "message", "user_prompt", "value"):
            value = item.get(key)
            if isinstance(value, str) and value.strip():
                return value.strip()

    raise ValueError(
        "Could not identify prompt text in the first prompt entry. "
        "Expected a string or an object containing prompt/text/content."
    )


def load_first_prompt(path: Path) -> str:
    if not path.exists():
        raise FileNotFoundError(f"Prompt file not found: {path}")

    data = json.loads(path.read_text(encoding="utf-8"))

    if isinstance(data, list):
        items = data
    elif isinstance(data, dict):
        items = None
        for key in ("prompts", "turns", "messages"):
            if isinstance(data.get(key), list):
                items = data[key]
                break

        if items is None:
            # Support numbered prompt objects such as {"prompt_1": "..."}.
            numbered = [
                (key, value)
                for key, value in data.items()
                if re.search(r"(prompt|turn|message)[_\-\s]*1$", str(key), re.I)
            ]
            if numbered:
                items = [numbered[0][1]]
            else:
                raise ValueError(
                    "Prompt JSON must contain a list or a 'prompts', 'turns', "
                    "or 'messages' list."
                )
    else:
        raise ValueError("Unsupported prompt JSON structure.")

    if not items:
        raise ValueError("The prompt list is empty.")

    return extract_prompt_value(items[0])


def headers_to_har(headers: Any) -> list[dict[str, str]]:
    if not isinstance(headers, dict):
        return []

    return [
        {"name": str(name), "value": str(value)}
        for name, value in headers.items()
    ]


def header_value(headers: Any, wanted: str) -> str:
    if not isinstance(headers, dict):
        return ""
    wanted = wanted.lower()
    for name, value in headers.items():
        if str(name).lower() == wanted:
            return str(value)
    return ""


def cookies_from_request_headers(headers: Any) -> list[dict[str, str]]:
    raw = header_value(headers, "cookie")
    cookies: list[dict[str, str]] = []
    for part in raw.split(";"):
        if "=" in part:
            name, value = part.strip().split("=", 1)
            cookies.append({"name": name, "value": value})
    return cookies


def cookies_from_response_headers(headers: Any) -> list[dict[str, str]]:
    raw_values = []
    if isinstance(headers, dict):
        for name, value in headers.items():
            if str(name).lower() == "set-cookie":
                if isinstance(value, list):
                    raw_values.extend(str(v) for v in value)
                else:
                    raw_values.append(str(value))

    cookies: list[dict[str, str]] = []
    for raw in raw_values:
        first = raw.split(";", 1)[0]
        if "=" in first:
            name, value = first.split("=", 1)
            cookies.append({"name": name.strip(), "value": value.strip()})
    return cookies


def query_string_from_url(url: str) -> list[dict[str, str]]:
    try:
        return [
            {"name": name, "value": value}
            for name, value in parse_qsl(urlsplit(url).query, keep_blank_values=True)
        ]
    except Exception:
        return []


def common_prefix_length(left: str, right: str) -> int:
    limit = min(len(left), len(right))
    index = 0
    while index < limit and left[index] == right[index]:
        index += 1
    return index


def get_main_text(page: Any) -> str:
    main = page.locator("main")
    if main.count():
        return main.first.inner_text(timeout=3000)
    return page.locator("body").inner_text(timeout=3000)


def stop_control_visible(page: Any) -> bool:
    try:
        return bool(
            page.evaluate(
                """() => {
                    const visible = (el) => {
                        const r = el.getBoundingClientRect();
                        const s = getComputedStyle(el);
                        return r.width > 0 && r.height > 0 &&
                               s.visibility !== 'hidden' && s.display !== 'none';
                    };
                    return [...document.querySelectorAll('button')].some((button) => {
                        if (!visible(button)) return false;
                        const label = [
                            button.getAttribute('aria-label') || '',
                            button.getAttribute('title') || '',
                            button.innerText || '',
                            button.textContent || ''
                        ].join(' ').toLowerCase();
                        return /stop|cancel response|stop generating/.test(label);
                    });
                }"""
            )
        )
    except Exception:
        return False


def wait_for_automatic_completion(page: Any, prompt: str, before_text: str) -> tuple[bool, str]:
    started = time.monotonic()
    stop_seen = False
    last_delta = ""
    stable_since: float | None = None
    completion_method = "timeout"

    while time.monotonic() - started < COMPLETION_TIMEOUT_SECONDS:
        stop_visible = stop_control_visible(page)
        if stop_visible:
            stop_seen = True

        try:
            current_text = get_main_text(page)
        except Exception:
            current_text = ""

        # Remove the submitted prompt so it is not mistaken for Claude's answer.
        current_without_prompt = current_text.replace(prompt, "").strip()
        prefix_len = common_prefix_length(before_text, current_without_prompt)
        delta = current_without_prompt[prefix_len:].strip()

        # If the page structure changed substantially, use text growth as a fallback.
        if not delta and len(current_without_prompt) > len(before_text) + 30:
            delta = current_without_prompt[len(before_text):].strip()

        now = time.monotonic()
        if len(delta) >= 20:
            if delta != last_delta:
                last_delta = delta
                stable_since = now
            elif stable_since is None:
                stable_since = now

            stable_for = now - stable_since if stable_since is not None else 0

            if stop_seen and not stop_visible and stable_for >= STOP_BUTTON_STABILITY_SECONDS:
                completion_method = "stop_control_disappeared_and_response_stabilized"
                return True, completion_method

            if not stop_seen and stable_for >= FALLBACK_STABILITY_SECONDS:
                completion_method = "response_text_stable_fallback"
                return True, completion_method
        else:
            last_delta = ""
            stable_since = None

        # These Playwright calls also allow queued CDP events to be dispatched.
        page.wait_for_timeout(1000)

    return False, completion_method


def make_har_entry(record: dict[str, Any], body_info: dict[str, Any] | None) -> dict[str, Any]:
    request = record.get("request", {})
    response = record.get("response", {})
    request_headers = request.get("headers", {})
    response_headers = response.get("headers", {})

    request_url = str(request.get("url", ""))
    request_method = str(request.get("method", "GET"))
    post_data = request.get("postData")

    har_request: dict[str, Any] = {
        "method": request_method,
        "url": request_url,
        "httpVersion": "HTTP/1.1",
        "cookies": cookies_from_request_headers(request_headers),
        "headers": headers_to_har(request_headers),
        "queryString": query_string_from_url(request_url),
        "headersSize": -1,
        "bodySize": len(str(post_data).encode("utf-8")) if post_data is not None else -1,
    }

    if post_data is not None:
        har_request["postData"] = {
            "mimeType": header_value(request_headers, "content-type") or "application/octet-stream",
            "text": str(post_data),
        }

    status = int(response.get("status", 0) or 0)
    mime_type = str(response.get("mimeType", "")) or header_value(response_headers, "content-type")
    response_body_size = -1
    content: dict[str, Any] = {
        "size": -1,
        "mimeType": mime_type,
    }

    if body_info is not None:
        body_text = str(body_info.get("body", ""))
        if body_info.get("base64Encoded"):
            try:
                decoded = base64.b64decode(body_text)
                content["text"] = body_text
                content["encoding"] = "base64"
                content["size"] = len(decoded)
                response_body_size = len(decoded)
            except Exception:
                content["text"] = body_text
                content["size"] = len(body_text.encode("utf-8", errors="replace"))
                response_body_size = content["size"]
        else:
            content["text"] = body_text
            content["size"] = len(body_text.encode("utf-8", errors="replace"))
            response_body_size = content["size"]
    elif response.get("encodedDataLength") is not None:
        content["size"] = int(response.get("encodedDataLength", -1))

    response_headers_har = headers_to_har(response_headers)
    redirect_url = header_value(response_headers, "location")

    har_response = {
        "status": status,
        "statusText": str(response.get("statusText", "")),
        "httpVersion": str(response.get("protocol", "HTTP/1.1")),
        "cookies": cookies_from_response_headers(response_headers),
        "headers": response_headers_har,
        "content": content,
        "redirectURL": redirect_url,
        "headersSize": -1,
        "bodySize": response_body_size,
    }

    request_ts = record.get("request_timestamp")
    response_ts = record.get("response_timestamp")
    finish_ts = record.get("finish_timestamp")

    if request_ts is not None and response_ts is not None:
        wait_ms = max(0, (response_ts - request_ts) * 1000)
    else:
        wait_ms = -1

    if response_ts is not None and finish_ts is not None:
        receive_ms = max(0, (finish_ts - response_ts) * 1000)
    else:
        receive_ms = -1

    timings = {
        "blocked": -1,
        "dns": -1,
        "connect": -1,
        "send": 0,
        "wait": round(wait_ms, 2) if wait_ms >= 0 else -1,
        "receive": round(receive_ms, 2) if receive_ms >= 0 else -1,
        "ssl": -1,
    }

    positive_times = [value for value in (wait_ms, receive_ms, 0) if value >= 0]
    total_time = round(sum(positive_times), 2) if positive_times else -1

    wall_time = record.get("wall_time")
    if wall_time is not None:
        started = datetime.fromtimestamp(float(wall_time), timezone.utc)
        started_date_time = started.isoformat(timespec="milliseconds").replace("+00:00", "Z")
    else:
        started_date_time = utc_now()

    entry: dict[str, Any] = {
        "startedDateTime": started_date_time,
        "time": total_time,
        "request": har_request,
        "response": har_response,
        "cache": {},
        "timings": timings,
        "pageref": "page_1",
        "_resourceType": record.get("resource_type", ""),
    }

    if record.get("error"):
        entry["_loadingError"] = record["error"]
    if record.get("body_error"):
        entry["_responseBodyUnavailable"] = record["body_error"]
    if record.get("initiator"):
        entry["_initiatorType"] = record["initiator"].get("type", "")

    return entry


def write_csv(path: Path, row: dict[str, Any]) -> None:
    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=list(row.keys()))
        writer.writeheader()
        writer.writerow(row)


def main() -> int:
    global COMPLETION_TIMEOUT_SECONDS

    parser = argparse.ArgumentParser(description="Automated Claude one-turn baseline capture.")
    parser.add_argument(
        "--timeout",
        type=int,
        default=COMPLETION_TIMEOUT_SECONDS,
        help="Maximum seconds to wait for Claude's response (default: 180).",
    )
    args = parser.parse_args()

    COMPLETION_TIMEOUT_SECONDS = max(30, args.timeout)

    RAW_DIR.mkdir(parents=True, exist_ok=True)
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)

    prompt = load_first_prompt(PROMPT_FILE)
    experiment_id = safe_timestamp()

    har_path = RAW_DIR / f"claude_one_turn_baseline_{experiment_id}.har"
    timestamp_path = RAW_DIR / f"claude_one_turn_baseline_timestamps_{experiment_id}.csv"
    summary_path = PROCESSED_DIR / f"claude_one_turn_baseline_summary_{experiment_id}.json"

    print("Claude one-turn baseline capture")
    print(f"Prompt source: {PROMPT_FILE.relative_to(PROJECT_ROOT)}")
    print("Prompt count: 1 (first standardized prompt)")
    print(f"Connecting to Chrome CDP: {CDP_ENDPOINT}")

    from playwright.sync_api import sync_playwright

    playwright = sync_playwright().start()
    browser = None
    cdp = None
    completion_detected = False
    completion_method = "not_started"
    submitted_at = ""
    completed_at = ""
    records_by_id: dict[str, dict[str, Any]] = {}
    ordered_records: list[dict[str, Any]] = []

    try:
        browser = playwright.chromium.connect_over_cdp(CDP_ENDPOINT)
        if not browser.contexts:
            raise RuntimeError("Chrome CDP connected, but no browser context was found.")

        context = browser.contexts[0]
        page = next(
            (candidate for candidate in context.pages if "claude.ai" in candidate.url.lower()),
            None,
        )
        if page is None:
            raise RuntimeError("No open Claude tab found in the connected Chrome window.")

        # Open a fresh Claude conversation in the already-authenticated browser.
        page.goto("https://claude.ai/new", wait_until="domcontentloaded", timeout=60000)

        composer = page.locator('[aria-label="Write your prompt to Claude"]')
        composer.wait_for(state="visible", timeout=60000)

        # Attach CDP after the new-chat page is ready and before prompt submission.
        cdp = context.new_cdp_session(page)
        cdp.send(
            "Network.enable",
            {
                "maxTotalBufferSize": 100_000_000,
                "maxResourceBufferSize": 20_000_000,
            },
        )

        def on_request(params: dict[str, Any]) -> None:
            request_id = params["requestId"]

            # Chrome reuses a requestId for redirects. Preserve the previous hop.
            if request_id in records_by_id:
                previous = records_by_id.pop(request_id)
                redirect_response = params.get("redirectResponse")
                if redirect_response:
                    previous["response"] = redirect_response
                    previous["response_timestamp"] = params.get("timestamp")
                    previous["finish_timestamp"] = params.get("timestamp")
                    previous["redirect_hop"] = True
                ordered_records.append(previous)

            records_by_id[request_id] = {
                "request_id": request_id,
                "request": params.get("request", {}),
                "request_timestamp": params.get("timestamp"),
                "wall_time": params.get("wallTime"),
                "initiator": params.get("initiator", {}),
                "resource_type": params.get("type", ""),
                "response": {},
            }

        def on_response(params: dict[str, Any]) -> None:
            record = records_by_id.get(params["requestId"])
            if record is not None:
                record["response"] = params.get("response", {})
                record["response_timestamp"] = params.get("timestamp")

        def on_finished(params: dict[str, Any]) -> None:
            record = records_by_id.get(params["requestId"])
            if record is not None:
                record["finish_timestamp"] = params.get("timestamp")
                record["encoded_data_length"] = params.get("encodedDataLength")

        def on_failed(params: dict[str, Any]) -> None:
            record = records_by_id.get(params["requestId"])
            if record is not None:
                record["error"] = params.get("errorText", "Network loading failed")
                record["finish_timestamp"] = params.get("timestamp")

        cdp.on("Network.requestWillBeSent", on_request)
        cdp.on("Network.responseReceived", on_response)
        cdp.on("Network.loadingFinished", on_finished)
        cdp.on("Network.loadingFailed", on_failed)

        before_text = get_main_text(page)

        # Fill and submit the first prompt only.
        composer.fill(prompt)
        submitted_at = utc_now()
        composer.press("Enter")
        print("Prompt submitted automatically. Waiting for Claude to finish...")

        completion_detected, completion_method = wait_for_automatic_completion(
            page, prompt, before_text
        )
        if completion_detected:
            completed_at = utc_now()
            print(f"Response completion detected: {completion_method}")
        else:
            print(
                "WARNING: Automatic completion was not detected before timeout. "
                "The capture will be saved and marked incomplete."
            )

        # Allow final network events to arrive after the interface indicates completion.
        page.wait_for_timeout(NETWORK_SETTLE_SECONDS * 1000)

        all_records = ordered_records + list(records_by_id.values())

        # Retrieve response bodies after network activity has settled.
        body_by_record: dict[int, dict[str, Any]] = {}
        body_available = 0
        body_missing = 0

        for index, record in enumerate(all_records):
            request_id = record.get("request_id")
            if (
                record.get("redirect_hop")
                or not record.get("response")
                or record.get("finish_timestamp") is None
                or record.get("error")
            ):
                if record.get("response"):
                    body_missing += 1
                continue

            try:
                result = cdp.send("Network.getResponseBody", {"requestId": request_id})
                body_by_record[index] = result
                body_available += 1
            except Exception as exc:
                record["body_error"] = str(exc)[:300]
                body_missing += 1

        entries = [
            make_har_entry(record, body_by_record.get(index))
            for index, record in enumerate(all_records)
        ]

        har = {
            "log": {
                "version": "1.2",
                "creator": {
                    "name": "Claude One-Turn Baseline CDP Capture",
                    "version": "1.0",
                },
                "browser": {
                    "name": "Chrome",
                    "version": "CDP attached browser",
                },
                "pages": [
                    {
                        "startedDateTime": submitted_at or utc_now(),
                        "id": "page_1",
                        "title": page.title(),
                        "pageTimings": {"onContentLoad": -1, "onLoad": -1},
                    }
                ],
                "entries": entries,
            }
        }

        har_path.write_text(
            json.dumps(har, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

        completed_status = "completed" if completion_detected else "incomplete"
        timestamp_row = {
            "experiment_id": experiment_id,
            "platform": PLATFORM,
            "prompt_index": 1,
            "submitted_at_utc": submitted_at,
            "response_completed_at_utc": completed_at,
            "completion_detected": completion_detected,
            "completion_method": completion_method,
            "capture_status": completed_status,
            "har_file": str(har_path.relative_to(PROJECT_ROOT)),
            "request_count": len(entries),
            "response_bodies_available": body_available,
            "response_bodies_missing_or_unavailable": body_missing,
        }
        write_csv(timestamp_path, timestamp_row)

        hostnames: dict[str, int] = {}
        status_codes: dict[str, int] = {}
        for entry in entries:
            host = urlsplit(entry["request"]["url"]).hostname or "(no hostname)"
            hostnames[host] = hostnames.get(host, 0) + 1
            status = str(entry["response"]["status"])
            status_codes[status] = status_codes.get(status, 0) + 1

        summary = {
            "experiment_id": experiment_id,
            "platform": PLATFORM,
            "prompt_index": 1,
            "capture_status": completed_status,
            "completion_detected": completion_detected,
            "completion_method": completion_method,
            "submitted_at_utc": submitted_at,
            "response_completed_at_utc": completed_at,
            "har_file": str(har_path.relative_to(PROJECT_ROOT)),
            "timestamp_file": str(timestamp_path.relative_to(PROJECT_ROOT)),
            "total_requests": len(entries),
            "response_bodies_available": body_available,
            "response_bodies_missing_or_unavailable": body_missing,
            "host_request_counts": hostnames,
            "http_status_counts": status_codes,
            "limitations": [
                "CDP may not expose every response body, especially streaming or transient responses.",
                "The HAR contains only traffic observed after CDP Network capture was enabled.",
                "A missing marker in this capture does not prove that no data was transmitted.",
                "Automatic completion detection is based on visible interface state and response-text stability.",
            ],
        }
        summary_path.write_text(
            json.dumps(summary, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

        print("\nCapture files saved:")
        print(f"HAR:       {har_path.relative_to(PROJECT_ROOT)}")
        print(f"Timestamps:{timestamp_path.relative_to(PROJECT_ROOT)}")
        print(f"Summary:   {summary_path.relative_to(PROJECT_ROOT)}")
        print(f"Requests: {len(entries)}")
        print(f"Response bodies available: {body_available}")
        print(f"Response bodies missing/unavailable: {body_missing}")
        print(f"Status: {completed_status}")

        return 0 if completion_detected else 2

    finally:
        if cdp is not None:
            try:
                cdp.detach()
            except Exception:
                pass
        # Do not call browser.close(): Chrome belongs to the user and must remain open.
        playwright.stop()


if __name__ == "__main__":
    raise SystemExit(main())
