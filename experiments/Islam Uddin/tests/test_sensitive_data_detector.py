
"""Tests for the project's sensitive data detector."""

from src.sensitive_data_detector import detect_emails


def test_detect_single_email():
    """Detect one email address in text."""

    text = "Contact me at student@example.com"

    result = detect_emails(text)

    assert result == ["student@example.com"]


def test_detect_multiple_emails():
    """Detect multiple email addresses in the same text."""

    text = """
    My email is student@example.com.
    Contact security@test.org for support.
    """

    result = detect_emails(text)

    assert result == [
        "student@example.com",
        "security@test.org"
    ]


def test_no_email_found():
    """Return an empty list when no email is present."""

    text = "I am learning cybersecurity and Python."

    result = detect_emails(text)

    assert result == []


def test_empty_text():
    """Handle empty input."""

    result = detect_emails("")

    assert result == []


def test_email_with_plus_sign():
    """Detect email addresses containing a plus sign."""

    text = "Contact student+research@example.com"

    result = detect_emails(text)

    assert result == ["student+research@example.com"]


def test_detect_email_with_subdomain():
    """Detect an email address with a subdomain."""

    text = "Contact user@mail.example.org"

    result = detect_emails(text)

    assert result == ["user@mail.example.org"]


def test_duplicate_emails():
    """Preserve repeated matches found in the input."""

    text = """
    student@example.com
    student@example.com
    """

    result = detect_emails(text)

    assert result == [
        "student@example.com",
        "student@example.com"
    ]
