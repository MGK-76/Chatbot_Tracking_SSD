"""
Gemini five-turn capture using an already-running Chrome session via CDP.

Start Chrome with:
  chrome.exe --remote-debugging-port=9222 --user-data-dir="D:\\Gemini-CDP-Profile"

Sign in normally, open a NEW Gemini chat, then run:
  python -m src.gemini_multiturn_capture

This script does not automate login or bypass browser security. It attaches to
the existing Chrome session, captures Network events through CDP, and writes a
HAR 1.2-compatible file plus response text and turn markers.
"""

import base64
import csv
import json
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
PROMPT_FILE = ROOT / "prompts" / "standardized_five_prompts.json"
RAW_DIR = ROOT / "data" / "raw"
PROCESSED_DIR = ROOT / "data" / "processed"

CDP_URL = "http://127.0.0.1:9222"
GEMINI_URL_PREFIX = "https://gemini.google.com/"
COMPOSER = '[contenteditable="true"][aria-label="Enter a prompt for Gemini"]'
RESPONSE_SELECTORS = ("message-content", ".model-response-text", "model-response")
STOP_SELECTORS = (
    'button[aria-label*="Stop"]',
    'button[title*="Stop"]',
)
RESPONSE_TIMEOUT_SECONDS = 240
POLL_INTERVAL_SECONDS = 1.5
STABLE_POLLS_REQUIRED = 5


def utc_now():
    return datetime.now(timezone.utc).isoformat()


def har_time(milliseconds):
    return max(0, int(milliseconds or 0))


def load_prompts():
    with PROMPT_FILE.open("r", encoding="utf-8") as handle:
        data = json.load(handle)
    prompts = data.get("prompts")
    if not isinstance(prompts, list) or len(prompts) != 5:
        raise ValueError("Expected exactly five prompts in standardized_five_prompts.json.")
    if not all(isinstance(p, str) and p.strip() for p in prompts):
        raise ValueError("All five prompts must be non-empty strings.")
    return prompts


def response_locator(page):
    for selector in RESPONSE_SELECTORS:
        locator = page.locator(selector)
        if locator.count():
            return locator
    return page.locator("message-content")


def is_generating(page):
    for selector in STOP_SELECTORS:
        try:
            loc = page.locator(selector)
            for index in range(loc.count()):
                if loc.nth(index).is_visible():
                    return True
        except Exception:
            pass
    return False


def wait_for_response(page, old_count):
    deadline = time.monotonic() + RESPONSE_TIMEOUT_SECONDS
    last_text = None
    stable = 0
    while time.monotonic() < deadline:
        loc = response_locator(page)
        count = loc.count()
        if count > old_count:
            try:
                text = loc.nth(count - 1).inner_text(timeout=4000).strip()
            except Exception:
                text = ""
            if text and text == last_text and not is_generating(page):
                stable += 1
            else:
                stable = 0
            last_text = text
            if text and stable >= STABLE_POLLS_REQUIRED:
                return text
        time.sleep(POLL_INTERVAL_SECONDS)
    raise TimeoutError(
        "Could not confirm a completed Gemini response within "
        f"{RESPONSE_TIMEOUT_SECONDS} seconds. This turn is not marked complete."
    )


def header_list(headers):
    return [{"name": str(k), "value": str(v)} for k, v in (headers or {}).items()]


def mime_type(headers):
    for key, value in (headers or {}).items():
        if key.lower() == "content-type":
            return str(value).split(";")[0].strip()
    return ""


class CDPHarCapture:
    """Collect CDP Network events and serialize them as a HAR 1.2 log."""

    def __init__(self, cdp):
        self.cdp = cdp
        self.started = time.time()
        self.entries = {}
        self.order = []
        self.cdp.on("Network.requestWillBeSent", self.on_request)
        self.cdp.on("Network.responseReceived", self.on_response)
        self.cdp.on("Network.loadingFinished", self.on_finished)
        self.cdp.on("Network.loadingFailed", self.on_failed)
        self.cdp.send("Network.enable")

    def on_request(self, event):
        request_id = event.get("requestId")
        request = event.get("request", {})
        if request_id not in self.entries:
            self.order.append(request_id)
            self.entries[request_id] = {
                "startedDateTime": datetime.now(timezone.utc).isoformat(),
                "time": 0,
                "_start": event.get("wallTime", time.time()),
                "_request_ts": event.get("timestamp", 0),
                "_request": request,
                "_response": {},
                "_timings": {"send": -1, "wait": -1, "receive": -1},
                "_body": "",
                "_body_size": -1,
                "_failed": None,
            }
        else:
            self.entries[request_id]["_request"] = request
        self.entries[request_id]["_request_headers"] = event.get("request", {}).get("headers", {})
        self.entries[request_id]["_post_data"] = request.get("postData", "")

    def on_response(self, event):
        item = self.entries.get(event.get("requestId"))
        if item is None:
            return
        response = event.get("response", {})
        item["_response"] = response
        item["_response_headers"] = response.get("headers", {})
        item["_response_ts"] = event.get("timestamp", 0)
        item["_protocol"] = response.get("protocol", "")

    def on_finished(self, event):
        item = self.entries.get(event.get("requestId"))
        if item is None:
            return
        item["_encoded_length"] = event.get("encodedDataLength", -1)
        try:
            result = self.cdp.send(
                "Network.getResponseBody", {"requestId": event["requestId"]}
            )
            body = result.get("body", "")
            if result.get("base64Encoded"):
                decoded = base64.b64decode(body)
                item["_body"] = decoded.decode("utf-8", errors="replace")
                item["_body_size"] = len(decoded)
            else:
                item["_body"] = body
                item["_body_size"] = len(body.encode("utf-8", errors="replace"))
        except Exception:
            # Some responses (streaming, cache, or already-evicted bodies) are unavailable.
            item["_body"] = ""
            item["_body_size"] = -1

    def on_failed(self, event):
        item = self.entries.get(event.get("requestId"))
        if item is not None:
            item["_failed"] = event.get("errorText", "request failed")

    def to_har(self):
        output = []
        for request_id in self.order:
            item = self.entries[request_id]
            req = item.get("_request", {})
            resp = item.get("_response", {})
            request_headers = item.get("_request_headers", {})
            response_headers = item.get("_response_headers", {})
            post_data = item.get("_post_data", "")
            request_body = None
            if post_data:
                request_body = {
                    "mimeType": mime_type(request_headers),
                    "text": post_data,
                }
            response_body = {
                "size": item.get("_body_size", -1),
                "mimeType": mime_type(response_headers),
                "text": item.get("_body", ""),
            }
            started = item.get("_start", self.started)
            response_ts = item.get("_response_ts")
            request_ts = item.get("_request_ts", 0)
            wait_ms = (
                max(0, (response_ts - request_ts) * 1000)
                if response_ts is not None and request_ts
                else -1
            )
            output.append({
                "startedDateTime": item["startedDateTime"],
                "time": wait_ms if wait_ms >= 0 else 0,
                "request": {
                    "method": req.get("method", "GET"),
                    "url": req.get("url", ""),
                    "httpVersion": item.get("_protocol", ""),
                    "headers": header_list(request_headers),
                    "queryString": [
                        {"name": k, "value": v}
                        for k, v in __import__("urllib.parse", fromlist=["parse_qsl"]).parse_qsl(
                            urlsplit(req.get("url", "")).query, keep_blank_values=True
                        )
                    ],
                    "cookies": [],
                    "headersSize": -1,
                    "bodySize": len(post_data.encode("utf-8")) if post_data else 0,
                    **({"postData": request_body} if request_body else {}),
                },
                "response": {
                    "status": int(resp.get("status", 0)),
                    "statusText": resp.get("statusText", ""),
                    "httpVersion": item.get("_protocol", ""),
                    "headers": header_list(response_headers),
                    "cookies": [],
                    "content": response_body,
                    "redirectURL": resp.get("headers", {}).get("location", ""),
                    "headersSize": -1,
                    "bodySize": item.get("_encoded_length", -1),
                },
                "cache": {},
                "timings": {"blocked": -1, "dns": -1, "connect": -1,
                            "send": -1, "wait": wait_ms, "receive": -1, "ssl": -1},
                **({"_failure": item["_failed"]} if item.get("_failed") else {}),
            })
        return {
            "log": {
                "version": "1.2",
                "creator": {"name": "Beyond the First Prompt CDP capture", "version": "1.0"},
                "entries": output,
            }
        }

    def save(self, path):
        with path.open("w", encoding="utf-8") as handle:
            json.dump(self.to_har(), handle, ensure_ascii=False)


def main():
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    experiment_id = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    har_file = RAW_DIR / f"gemini_cdp_{experiment_id}.har"
    marker_file = PROCESSED_DIR / f"gemini_turn_markers_{experiment_id}.csv"
    response_file = PROCESSED_DIR / f"gemini_responses_{experiment_id}.json"
    prompts = load_prompts()
    markers = []
    responses = []

    print("Connecting to the existing Chrome session via CDP...")
    with sync_playwright() as playwright:
        browser = playwright.chromium.connect_over_cdp(CDP_URL)
        contexts = browser.contexts
        if not contexts:
            raise RuntimeError("No Chrome browser context found on CDP port 9222.")
        context = contexts[0]
        page = next(
            (p for p in context.pages if p.url.startswith(GEMINI_URL_PREFIX)),
            None,
        )
        if page is None:
            raise RuntimeError(
                "No Gemini tab found. Open Gemini in the Chrome window on port 9222."
            )

        print("Connected to:", page.url)
        composer = page.locator(COMPOSER)
        composer.wait_for(state="visible", timeout=30000)

        cdp = context.new_cdp_session(page)
        capture = CDPHarCapture(cdp)

        try:
            for turn, prompt in enumerate(prompts, start=1):
                print(f"\nTurn {turn}/5: submitting standardized prompt.")
                old_count = response_locator(page).count()
                composer = page.locator(COMPOSER)
                composer.fill(prompt)
                submitted = utc_now()
                composer.press("Enter")

                print("Waiting for Gemini to finish...")
                answer = wait_for_response(page, old_count)
                completed = utc_now()

                markers.append({
                    "turn_number": turn,
                    "submitted_at_utc": submitted,
                    "response_completed_at_utc": completed,
                    "response_characters": len(answer),
                    "status": "completed",
                })
                responses.append({
                    "turn_number": turn,
                    "prompt": prompt,
                    "response_text": answer,
                    "submitted_at_utc": submitted,
                    "response_completed_at_utc": completed,
                    "status": "completed",
                })

                with marker_file.open("w", newline="", encoding="utf-8") as handle:
                    writer = csv.DictWriter(handle, fieldnames=list(markers[0].keys()))
                    writer.writeheader()
                    writer.writerows(markers)
                with response_file.open("w", encoding="utf-8") as handle:
                    json.dump(responses, handle, ensure_ascii=False, indent=2)

                print(f"Turn {turn} response saved ({len(answer)} characters).")

        finally:
            print("Saving CDP network capture...")
            capture.save(har_file)
            try:
                cdp.detach()
            except Exception:
                pass
            # Deliberately do not close the Chrome context/browser; it belongs to
            # the user's separately launched Chrome process.
            browser.close()

    print("\nFive-turn Gemini capture finished.")
    print("HAR:", har_file)
    print("Markers:", marker_file)
    print("Responses:", response_file)
    print("Keep the HAR private; it may contain cookies and personal conversation data.")


if __name__ == "__main__":
    main()
