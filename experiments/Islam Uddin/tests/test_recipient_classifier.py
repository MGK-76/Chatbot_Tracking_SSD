
"""Tests for domain ownership and recipient classification."""

import unittest

from src.recipient_classifier import (
    load_ownership,
    get_registered_domain,
    classify_hostname,
)


class RecipientClassifierTests(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        """Load the domain ownership database once for all tests."""
        cls.ownership = load_ownership()

    def check(self, hostname, platform, expected):
        """Check the recipient classification of a hostname."""
        actual = classify_hostname(
            hostname,
            self.ownership,
            platform
        )

        self.assertEqual(
            actual["recipient_classification"],
            expected,
            actual
        )

    # --------------------------------------------------
    # 1. Registered domain extraction
    # --------------------------------------------------

    def test_registered_domain(self):
        """Subdomains should resolve to their registered domain."""

        self.assertEqual(
            get_registered_domain("api.anthropic.com"),
            "anthropic.com"
        )

        self.assertEqual(
            get_registered_domain("maps.googleapis.com"),
            "googleapis.com"
        )

        self.assertEqual(
            get_registered_domain("claude.ai"),
            "claude.ai"
        )

    def test_registered_domain_normalization(self):
        """Hostname extraction should handle case and trailing dots."""

        self.assertEqual(
            get_registered_domain("CLAUDE.AI."),
            "claude.ai"
        )

    def test_empty_hostname(self):
        """An empty hostname should return an empty registered domain."""

        self.assertEqual(
            get_registered_domain(""),
            ""
        )

        self.assertEqual(
            get_registered_domain(None),
            ""
        )

    # --------------------------------------------------
    # 2. First-party classification
    # --------------------------------------------------

    def test_first_party(self):
        """The chatbot's own registered domain is first-party."""

        self.check("claude.ai", "claude", "first-party")
        self.check("gemini.google.com", "gemini", "first-party")
        self.check("duck.ai", "duckai", "first-party")

    # --------------------------------------------------
    # 3. Platform-party classification
    # --------------------------------------------------

    def test_platform_party(self):
        """A different domain owned by the platform is platform-party."""

        self.check(
            "api.anthropic.com",
            "claude",
            "platform-party"
        )

        self.check(
            "improving.duckduckgo.com",
            "duckai",
            "platform-party"
        )

        self.check(
            "maps.googleapis.com",
            "gemini",
            "platform-party"
        )

    # --------------------------------------------------
    # 4. Third-party classification
    # --------------------------------------------------

    def test_third_party(self):
        """A known domain owned by another organization is third-party."""

        self.check(
            "plausible.io",
            "claude",
            "third-party"
        )

        self.check(
            "fonts.gstatic.com",
            "duckai",
            "third-party"
        )

    # --------------------------------------------------
    # 5. Unclassified domains
    # --------------------------------------------------

    def test_unknown_domain_stays_unclassified(self):
        """Unknown domain ownership should not be guessed."""

        result = classify_hostname(
            "unlisted.example",
            self.ownership,
            "claude"
        )

        self.assertEqual(
            result["recipient_classification"],
            "unclassified"
        )

        self.assertEqual(result["recipient_owner"], "Unknown")

    def test_unknown_platform_stays_unclassified(self):
        """A missing platform configuration should be unclassified."""

        result = classify_hostname(
            "claude.ai",
            self.ownership,
            "unknown_platform"
        )

        self.assertEqual(
            result["recipient_classification"],
            "unclassified"
        )

    def test_missing_platform_stays_unclassified(self):
        """Without a platform name, party attribution is not possible."""

        result = classify_hostname(
            "claude.ai",
            self.ownership,
            None
        )

        self.assertEqual(
            result["recipient_classification"],
            "unclassified"
        )

    # --------------------------------------------------
    # 6. Local and IP addresses
    # --------------------------------------------------

    def test_localhost_classification(self):
        """Localhost should be identified as a local test server."""

        result = classify_hostname(
            "localhost",
            self.ownership,
            "claude"
        )

        self.assertEqual(
            result["recipient_classification"],
            "local-test"
        )

        self.assertEqual(
            result["recipient_owner"],
            "Local test server"
        )

    def test_local_ip_classification(self):
        """The IPv4 loopback address should be identified as local."""

        result = classify_hostname(
            "127.0.0.1",
            self.ownership,
            "claude"
        )

        self.assertEqual(
            result["recipient_classification"],
            "local-test"
        )

    def test_external_ip_stays_unclassified(self):
        """An IP address should not be assigned an unverified owner."""

        result = classify_hostname(
            "8.8.8.8",
            self.ownership,
            "claude"
        )

        self.assertEqual(
            result["recipient_classification"],
            "unclassified"
        )

        self.assertEqual(result["recipient_owner"], "Unknown")

    # --------------------------------------------------
    # 7. Result structure and metadata
    # --------------------------------------------------

    def test_result_contains_compatibility_keys(self):
        """Both current and compatibility field names should exist."""

        result = classify_hostname(
            "plausible.io",
            self.ownership,
            "claude"
        )

        self.assertIn("registered_domain", result)
        self.assertIn("recipient_classification", result)
        self.assertIn("recipient_owner", result)
        self.assertIn("recipient_purpose", result)
        self.assertIn("recipient_functionality", result)

        self.assertIn("classification", result)
        self.assertIn("owner", result)
        self.assertIn("purpose", result)
        self.assertIn("functionality", result)

    def test_analytics_functionality(self):
        """Known analytics domains should retain their functionality."""

        result = classify_hostname(
            "plausible.io",
            self.ownership,
            "claude"
        )

        self.assertEqual(
            result["recipient_functionality"],
            "analytics"
        )

    def test_advertising_functionality(self):
        """Known advertising domains should retain their functionality."""

        result = classify_hostname(
            "doubleclick.net",
            self.ownership,
            "claude"
        )

        self.assertEqual(
            result["recipient_functionality"],
            "advertising"
        )


if __name__ == "__main__":
    unittest.main()
