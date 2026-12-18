
import gzip
import zlib
import base64
import hashlib

from src.har_matcher import (
    generate_variants,
    search_text,
    decode_har_content,
)


def test_generate_variants():
    """Check that the matcher generates expected target variants."""

    target = "student@example.com"
    variants = generate_variants(target)

    # Check that the original value exists.
    assert target in variants

    # Check that URL encoding exists.
    assert "student%40example.com" in variants

    # Check that Base64 exists.
    encoded = base64.b64encode(target.encode()).decode()
    assert encoded in variants

    # Check that SHA-256 exists.
    sha256_hash = hashlib.sha256(target.encode()).hexdigest()
    assert sha256_hash in variants


def test_search_text_finds_plaintext():
    """Check whether a target is found in normal text."""

    targets = [{
        "name": "test_email",
        "category": "email",
        "value": "student@example.com"
    }]

    results = search_text(
        "Contact: student@example.com",
        targets
    )

    assert len(results) > 0
    assert results[0]["target"]["name"] == "test_email"
    assert results[0]["match_type"] == "plaintext"


def test_search_text_finds_encoded_target():
    """Check whether a Base64-encoded target is detected."""

    target = "student@example.com"
    encoded = base64.b64encode(target.encode()).decode()

    targets = [{
        "name": "test_email",
        "category": "email",
        "value": target
    }]

    results = search_text(encoded, targets)

    assert len(results) > 0
    assert results[0]["match_type"] == "Base64"


def test_decode_plain_text():
    """Plain text should remain unchanged."""

    text = '{"email": "student@example.com"}'

    result = decode_har_content(text)

    assert result == text


def test_decode_base64_har_content():
    """Check that Base64-encoded HAR content is decoded."""

    original = b'{"email": "student@example.com"}'
    encoded = base64.b64encode(original).decode("ascii")

    result = decode_har_content(
        encoded,
        har_encoding="base64"
    )

    assert result == original.decode("utf-8")


def test_decode_gzip_content():
    """Check that GZIP-compressed HAR content is decoded."""

    original = b'{"message": "gzip test"}'
    compressed = gzip.compress(original)
    encoded = base64.b64encode(compressed).decode("ascii")

    result = decode_har_content(
        encoded,
        har_encoding="base64",
        headers=[{"name": "Content-Encoding", "value": "gzip"}]
    )

    assert result == original.decode("utf-8")


def test_decode_deflate_content():
    """Check that Deflate-compressed HAR content is decoded."""

    original = b'{"message": "deflate test"}'
    compressed = zlib.compress(original)
    encoded = base64.b64encode(compressed).decode("ascii")

    result = decode_har_content(
        encoded,
        har_encoding="base64",
        headers=[{"name": "Content-Encoding", "value": "deflate"}]
    )

    assert result == original.decode("utf-8")


def test_invalid_gzip_returns_original_content():
    """Invalid GZIP content should return the original text."""

    original = "this is not valid gzip content"

    result = decode_har_content(
        original,
        headers=[{"name": "Content-Encoding", "value": "gzip"}]
    )

    assert result == original


def test_search_text_finds_url_encoded_target():
    """Check that URL-encoded targets are detected."""

    targets = [{
        "name": "test_email",
        "category": "email",
        "value": "student@example.com"
    }]

    results = search_text(
        "email=student%40example.com",
        targets
    )

    assert len(results) > 0


def test_search_text_is_case_insensitive_for_plaintext():
    """Check that plaintext matching ignores letter case."""

    targets = [{
        "name": "test_email",
        "category": "email",
        "value": "student@example.com"
    }]

    results = search_text(
        "STUDENT@EXAMPLE.COM",
        targets
    )

    assert len(results) > 0
    assert results[0]["match_type"] == "plaintext"
