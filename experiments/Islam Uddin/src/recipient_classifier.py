"""Shared, paper-aligned recipient classification for chatbot traffic.

Party attribution follows the primary study:
- first-party: recipient eTLD+1 equals the chatbot landing-page eTLD+1
- platform-party: different eTLD+1, same verified organization owner
- third-party: different eTLD+1, different known owner
- unclassified: recipient ownership is not verified

Functionality (analytics/advertising/other/unknown) is a separate attribute.
"""
import ipaddress
import json
from pathlib import Path
from urllib.parse import urlsplit

import tldextract

PROJECT_ROOT = Path(__file__).resolve().parent.parent
OWNERSHIP_FILE = PROJECT_ROOT / "data" / "domain_ownership.json"
_extract = tldextract.TLDExtract(suffix_list_urls=None)


def load_ownership():
    with OWNERSHIP_FILE.open("r", encoding="utf-8") as handle:
        return json.load(handle)


def get_registered_domain(hostname):
    hostname = (hostname or "").lower().strip().rstrip(".")
    if not hostname:
        return ""
    try:
        ipaddress.ip_address(hostname)
        return hostname
    except ValueError:
        pass
    if hostname == "localhost" or hostname.endswith(".localhost"):
        return hostname
    result = _extract(hostname)
    return f"{result.domain}.{result.suffix}" if result.domain and result.suffix else hostname


def _result(registered_domain, classification, owner, purpose, functionality):
    # Keep both naming conventions to avoid breaking existing report builders.
    return {
        "registered_domain": registered_domain,
        "recipient_classification": classification,
        "recipient_owner": owner,
        "recipient_purpose": purpose,
        "recipient_functionality": functionality,
        "classification": classification,
        "owner": owner,
        "purpose": purpose,
        "functionality": functionality,
    }


def classify_hostname(hostname, ownership=None, platform=None):
    hostname = (hostname or "").lower().strip().rstrip(".")
    if not hostname:
        return _result("", "unclassified", "Unknown", "No hostname available", "unknown")

    registered_domain = get_registered_domain(hostname)
    if registered_domain in {"localhost", "127.0.0.1", "::1"} or registered_domain.endswith(".localhost"):
        return _result(registered_domain, "local-test", "Local test server", "Local testing environment", "other")

    try:
        ipaddress.ip_address(hostname)
        return _result(registered_domain, "unclassified", "Unknown", "IP ownership requires verification", "unknown")
    except ValueError:
        pass

    if ownership is None:
        ownership = load_ownership()

    domains = ownership.get("domains", {})
    platforms = ownership.get("platforms", {})
    details = domains.get(registered_domain)
    if not details or not details.get("owner"):
        return _result(registered_domain, "unclassified", "Unknown", "Domain ownership requires verification", "unknown")

    owner = details["owner"]
    purpose = details.get("purpose", "Purpose not established")
    functionality = details.get("functionality", "unknown")

    if not platform or platform not in platforms:
        return _result(registered_domain, "unclassified", owner, purpose, functionality)

    config = platforms[platform]
    landing_url = config.get("landing_url", "")
    landing_host = urlsplit(landing_url if "://" in landing_url else "https://" + landing_url).hostname
    landing_domain = get_registered_domain(landing_host)
    platform_owner = config.get("owner")

    if registered_domain == landing_domain:
        classification = "first-party"
    elif platform_owner and owner.casefold() == platform_owner.casefold():
        classification = "platform-party"
    else:
        classification = "third-party"

    return _result(registered_domain, classification, owner, purpose, functionality)
