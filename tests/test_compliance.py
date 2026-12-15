import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(
    0,
    str(Path(__file__).resolve().parents[1]
        / ".agents/skills/ai-documentary-studio/scripts")
)

import fetch_media as media


class LicenseClassificationTests(unittest.TestCase):

    def test_cc0_pending(self):
        self.assertEqual(
            media.classify_license("CC0 1.0"),
            ("CC0", "No", "PENDING_REVIEW")
        )

    def test_public_domain_pending(self):
        self.assertEqual(
            media.classify_license("Public Domain")[2],
            "PENDING_REVIEW"
        )

    def test_cc_by_4_pending(self):
        self.assertEqual(
            media.classify_license("CC BY 4.0"),
            ("CC-BY 4.0", "Yes", "PENDING_REVIEW")
        )

    def test_cc_by_3_pending(self):
        self.assertEqual(
            media.classify_license("CC-BY 3.0")[2],
            "PENDING_REVIEW"
        )

    def test_share_alike_review(self):
        self.assertEqual(
            media.classify_license("CC BY-SA 4.0")[2],
            "WARNING_SHARE_ALIKE"
        )

    def test_noncommercial_blocked(self):
        self.assertEqual(
            media.classify_license("CC BY-NC 4.0")[2],
            "UNVERIFIED_BLOCKER"
        )

    def test_no_derivatives_blocked(self):
        self.assertEqual(
            media.classify_license("CC BY-ND 4.0")[2],
            "UNVERIFIED_BLOCKER"
        )

    def test_unknown_blocked(self):
        for label in ("", "Unknown", "Attribution", "NASA"):
            with self.subTest(label=label):
                self.assertEqual(
                    media.classify_license(label)[2],
                    "UNVERIFIED_BLOCKER"
                )

    def test_misleading_labels_blocked(self):
        for label in (
            "CC0 but copyrighted",
            "Public Domain - noncommercial only",
            "NASA copyrighted",
            "CC BY 4.0 with restrictions",
            "CC BY 2.0",
        ):
            with self.subTest(label=label):
                self.assertEqual(
                    media.classify_license(label)[2],
                    "UNVERIFIED_BLOCKER"
                )

    def test_nasa_requires_asset_review(self):
        search = {
            "collection": {"items": [
                {"data": [{
                    "nasa_id": "test-image",
                    "title": "Test photograph",
                    "center": "JSC"
                }]}
            ]}
        }
        assets = {
            "collection": {"items": [
                {"href": "https://images-assets.nasa.gov/test.jpg"}
            ]}
        }

        with patch.object(
            media, "http_get_json",
            side_effect=[search, assets]
        ):
            result = media.search_nasa("test", "photo", 1)

        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]["status"], "PENDING_REVIEW")
        self.assertEqual(
            result[0]["license"], "Pending rights review"
        )




import hashlib
import tempfile
from datetime import date, timedelta

import license_evidence as evidence


class EvidenceTests(unittest.TestCase):

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)

        self.root = Path(temp.name)
        self.asset = self.root / "photo.jpg"
        self.asset.write_bytes(b"test asset bytes")

        self.record = {
            "asset": "photo.jpg",
            "creator": "Test Creator",
            "sourceUrl": "https://archive.test/photo",
            "license": "CC-BY 4.0",
            "evidenceReference":
                "https://archive.test/photo/rights",
            "reviewDate": date.today().isoformat(),
            "attribution": "Test Creator, CC BY 4.0",
            "sha256": hashlib.sha256(
                b"test asset bytes"
            ).hexdigest(),
        }

    def test_sha256_correct(self):
        self.assertEqual(
            evidence.asset_sha256(
                self.root, "photo.jpg"
            ),
            self.record["sha256"]
        )

    def test_complete_evidence(self):
        self.assertEqual(
            evidence.evidence_issues(
                self.root, self.record
            ),
            []
        )

    def test_changed_asset(self):
        self.asset.write_bytes(b"changed")

        self.assertIn(
            "Asset SHA-256 mismatch",
            evidence.evidence_issues(
                self.root, self.record
            )
        )

    def test_missing_asset(self):
        self.asset.unlink()

        self.assertTrue(
            evidence.evidence_issues(
                self.root, self.record
            )
        )

    def test_unsafe_paths(self):
        for path in (
            "../escape.jpg",
            "C:/Windows/test.jpg",
            "CON"
        ):
            with self.subTest(path=path):
                with self.assertRaises(ValueError):
                    evidence.asset_sha256(
                        self.root, path
                    )

    def test_missing_evidence(self):
        del self.record["evidenceReference"]

        self.assertTrue(
            evidence.evidence_issues(
                self.root, self.record
            )
        )

    def test_invalid_references(self):
        for url in (
            "http://archive.test/photo",
            "https://example.org/photo",
            "file:///photo.jpg",
            "https://user@archive.test/photo",
            "https://archive.test:8080/photo"
        ):
            with self.subTest(url=url):
                self.assertFalse(
                    evidence.valid_reference(url)
                )

    def test_future_review_date(self):
        self.record["reviewDate"] = (
            date.today() + timedelta(days=1)
        ).isoformat()

        self.assertIn(
            "Invalid review date",
            evidence.evidence_issues(
                self.root, self.record
            )
        )

    def test_invalid_digest(self):
        self.record["sha256"] = "invalid"

        self.assertIn(
            "Invalid SHA-256 digest",
            evidence.evidence_issues(
                self.root, self.record
            )
        )

    def test_placeholder_creator(self):
        self.record["creator"] = "Unknown Creator"

        self.assertIn(
            "Missing or incomplete field: creator",
            evidence.evidence_issues(
                self.root, self.record
            )
        )




class RegistrationTests(unittest.TestCase):

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)

        self.root = Path(temp.name)
        self.log = self.root / "LICENSE_LOG.md"

        self.log.write_text(
            "# License Log\n\n"
            "| Asset Path | Title | Source | License | Attribution | Status |\n"
            "| --- | --- | --- | --- | --- | --- |\n",
            encoding="utf-8"
        )

        (self.root / "photo.jpg").write_bytes(b"photo")

    def register(self, **kwargs):
        evidence.register_asset(
            self.root,
            "photo.jpg",
            kwargs.get("title", "Test Photo"),
            "Test Creator",
            "https://archive.test/photo",
            "CC-BY 4.0",
            "Yes",
            kwargs.get("status", "PENDING_REVIEW")
        )

    def test_registration(self):
        self.register()
        result = self.log.read_text(encoding="utf-8")

        self.assertIn("PENDING_REVIEW", result)
        self.assertIn(
            evidence.asset_sha256(self.root, "photo.jpg"),
            result
        )

    def test_duplicate_registration(self):
        self.register()
        self.register()

        result = self.log.read_text(encoding="utf-8")

        self.assertEqual(
            result.count("| photo.jpg |"), 1
        )

    def test_markdown_injection(self):
        self.register(title="Photo | Test\nInjected")

        result = self.log.read_text(encoding="utf-8")

        self.assertIn("&#124;", result)
        self.assertNotIn("\nInjected", result)

    def test_automatic_clearance_rejected(self):
        with self.assertRaises(ValueError):
            self.register(status="VERIFIED")

    def test_legacy_record_preserved(self):
        with self.log.open("a", encoding="utf-8") as output:
            output.write(
                "| other.jpg | Other | Creator | CC0 | No | VERIFIED |\n"
            )

        self.register()

        result = self.log.read_text(encoding="utf-8")

        self.assertIn("| other.jpg |", result)
        self.assertIn("| photo.jpg |", result)

    def test_failed_write_preserves_log(self):
        original = self.log.read_bytes()

        with patch.object(
            evidence.os, "replace",
            side_effect=OSError("Simulated write failure")
        ):
            with self.assertRaises(OSError):
                self.register()

        self.assertEqual(self.log.read_bytes(), original)
        self.assertEqual(
            list(self.root.glob(".license-*.tmp")),
            []
        )




import verify_licenses as verifier


class StrictVerifierTests(unittest.TestCase):

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)

        self.root = Path(temp.name)
        self.asset = self.root / "photo.jpg"
        self.asset.write_bytes(b"photo")

        self.allowed = {
            "CC0", "Public Domain",
            "CC-BY 3.0", "CC-BY 4.0"
        }

        self.record = {
            "asset": "photo.jpg",
            "title": "Photo",
            "source": "Test Creator",
            "creator": "Test Creator",
            "sourceUrl": "https://archive.test/photo",
            "license": "CC-BY 4.0",
            "attributionRequired": "Yes",
            "status": "ATTRIBUTION_REQUIRED",
            "evidenceReference":
                "https://archive.test/photo/rights",
            "reviewDate": date.today().isoformat(),
            "attribution": "Test Creator, CC BY 4.0",
            "sha256": evidence.asset_sha256(
                self.root, "photo.jpg"
            ),
            "legacy": False,
        }

    def assess(self, records=None):
        if records is None:
            records = [self.record]

        return verifier.assess_records(
            self.root, records, self.allowed
        )[0]

    def test_complete_record(self):
        self.assertEqual(self.assess(), [])

    def test_pending_record_blocked(self):
        self.record["status"] = "PENDING_REVIEW"
        self.assertTrue(self.assess())

    def test_unknown_status_blocked(self):
        self.record["status"] = "APPROVED"
        self.assertTrue(self.assess())

    def test_unsupported_license_blocked(self):
        self.record["license"] = "CC-BY-NC 4.0"
        self.assertTrue(self.assess())

    def test_legacy_record_blocked(self):
        self.record["legacy"] = True
        self.assertTrue(self.assess())

    def test_changed_asset_blocked(self):
        self.asset.write_bytes(b"changed")
        self.assertTrue(self.assess())

    def test_missing_asset_blocked(self):
        self.asset.unlink()
        self.assertTrue(self.assess())

    def test_duplicate_record_blocked(self):
        self.assertTrue(
            self.assess([
                self.record, self.record.copy()
            ])
        )

    def test_missing_attribution_blocked(self):
        self.record["attribution"] = ""
        self.assertTrue(self.assess())

    def test_false_attribution_status_blocked(self):
        self.record["status"] = "VERIFIED"
        self.assertTrue(self.assess())


if __name__ == "__main__":
    unittest.main()
