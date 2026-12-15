"""Research source validation regression tests."""

import sys
import tempfile
import unittest

from pathlib import Path

sys.path.insert(
    0,
    str(
        Path(__file__).resolve().parents[1]
        / ".agents/skills/ai-documentary-studio/scripts"
    )
)

import validate_sources as sources


VALID = """# Research records

## [S1] Archive report
- **Publisher:** Archive Institute
- **Date:** 2024
- **URL:** https://archive.test/report
- **Recorded Claims:**
  - The archive lists three missions.
"""


class SourceTests(unittest.TestCase):

    def assess(self, text=VALID):
        return sources.assess_sources(text)

    def test_complete_source(self):
        result = self.assess()
        self.assertTrue(result["structuralChecksPassed"])
        self.assertEqual(len(result["validRecords"]), 1)
        self.assertTrue(result["humanReviewRequired"])

    def test_legacy_fields(self):
        text = VALID.replace(
            "**Publisher:**", "**Publisher / Author:**"
        ).replace(
            "**Recorded Claims:**", "**Verified Facts Used:**"
        )
        self.assertTrue(
            self.assess(text)["structuralChecksPassed"]
        )

    def test_multiple_urls(self):
        text = VALID.replace(
            "https://archive.test/report",
            "https://archive.test/report / https://archive.test/data"
        )
        result = self.assess(text)
        self.assertTrue(result["structuralChecksPassed"])
        self.assertEqual(
            len(result["records"][0]["urls"]), 2
        )

    def test_placeholder_url(self):
        result = self.assess(
            VALID.replace("archive.test", "example.org")
        )
        self.assertFalse(result["structuralChecksPassed"])

    def test_duplicate_source_id(self):
        result = self.assess(VALID + VALID)
        self.assertTrue(any(
            "Duplicate source ID" in issue
            for issue in result["blockers"]
        ))

    def test_invalid_source_id(self):
        self.assertTrue(
            self.assess(
                VALID.replace("[S1]", "[../S1]")
            )["blockers"]
        )

    def test_missing_publisher(self):
        self.assertTrue(
            self.assess(
                VALID.replace("Archive Institute", "")
            )["blockers"]
        )

    def test_missing_facts(self):
        self.assertTrue(
            self.assess(
                VALID.replace(
                    "The archive lists three missions.", ""
                )
            )["blockers"]
        )

    def test_placeholder_title(self):
        self.assertTrue(
            self.assess(
                VALID.replace(
                    "Archive report",
                    "Example Primary Source"
                )
            )["blockers"]
        )

    def test_malformed_heading(self):
        self.assertTrue(
            self.assess(
                VALID.replace("## [S1]", "## S1")
            )["blockers"]
        )

    def test_empty_research(self):
        self.assertTrue(self.assess("")["blockers"])

    def test_missing_source_file(self):
        with tempfile.TemporaryDirectory() as folder:
            result = sources.assess_project_sources(
                Path(folder)
            )
            self.assertTrue(result["blockers"])




class SceneSourceTests(unittest.TestCase):

    def assess(self, references, narration="Three missions.",
               text=VALID):

        manifest = {
            "scenes": [{
                "id": "scene-01",
                "narration": narration,
                "sourceIds": references,
            }]
        }

        return sources.assess_scene_sources(
            manifest,
            sources.assess_sources(text)
        )

    def test_valid_mapping(self):
        result = self.assess(["S1"])
        self.assertTrue(result["structuralChecksPassed"])
        self.assertEqual(
            result["sceneMappings"][0]["resolvedSourceIds"],
            ["S1"]
        )

    def test_missing_reference(self):
        self.assertTrue(self.assess([])["blockers"])

    def test_unknown_reference(self):
        self.assertTrue(self.assess(["S99"])["blockers"])

    def test_duplicate_reference(self):
        self.assertTrue(
            self.assess(["S1", "S1"])["blockers"]
        )

    def test_invalid_reference_type(self):
        self.assertTrue(self.assess([123])["blockers"])

    def test_invalid_reference_container(self):
        self.assertTrue(self.assess("S1")["blockers"])

    def test_placeholder_source(self):
        result = self.assess(
            ["S1"],
            text=VALID.replace("archive.test", "example.org")
        )
        self.assertTrue(result["blockers"])

    def test_duplicate_source_cannot_resolve(self):
        result = self.assess(
            ["S1"], text=VALID + VALID
        )
        self.assertEqual(
            result["sceneMappings"][0]["resolvedSourceIds"],
            []
        )

    def test_silent_scene(self):
        result = self.assess([], narration="")
        self.assertTrue(result["structuralChecksPassed"])

    def test_human_review_remains_required(self):
        result = self.assess(["S1"])
        self.assertTrue(result["humanReviewRequired"])
        self.assertEqual(
            result["publicationStatus"],
            "BLOCKED_PENDING_REVIEW"
        )




class ResearchTemplateTests(unittest.TestCase):

    def setUp(self):
        self.resources = (
            Path(__file__).resolve().parents[1]
            / ".agents/skills/ai-documentary-studio/resources"
        )

    def test_templates_have_no_fake_urls(self):
        for folder in ("template", "template-vertical"):
            with self.subTest(folder=folder):
                text = (
                    self.resources / folder / "sources.md"
                ).read_text(encoding="utf-8-sig")

                self.assertNotIn("example.org", text)
                self.assertNotIn("Verified Sources", text)

    def test_templates_require_research(self):
        for folder in ("template", "template-vertical"):
            with self.subTest(folder=folder):
                result = sources.assess_project_sources(
                    self.resources / folder
                )

                self.assertTrue(result["blockers"])
                self.assertEqual(result["records"], [])

    def test_templates_have_no_fake_source_ids(self):
        import json

        for folder in ("template", "template-vertical"):
            with self.subTest(folder=folder):
                manifest = json.loads(
                    (
                        self.resources / folder / "project.json"
                    ).read_text(encoding="utf-8-sig")
                )

                for scene in manifest["scenes"]:
                    self.assertEqual(scene["sourceIds"], [])

    def test_templates_do_not_claim_verified_research(self):
        for folder in ("template", "template-vertical"):
            with self.subTest(folder=folder):
                text = (
                    self.resources / folder / "project.json"
                ).read_text(encoding="utf-8-sig").casefold()

                self.assertNotIn("verified research", text)
                self.assertNotIn("verified facts", text)




class ResearchMetadataTests(unittest.TestCase):

    def citations(self, text=VALID, references=None):
        from export_metadata import research_citations

        if references is None:
            references = ["S1"]

        manifest = {
            "scenes": [{
                "id": "scene-01",
                "narration": "Three missions.",
                "sourceIds": references,
            }]
        }

        report = sources.assess_scene_sources(
            manifest,
            sources.assess_sources(text)
        )

        return research_citations(report)

    def test_valid_reference_exported(self):
        citations = self.citations()
        self.assertEqual(len(citations), 1)
        self.assertIn("[S1]", citations[0])

    def test_placeholder_reference_excluded(self):
        self.assertEqual(
            self.citations(
                VALID.replace("archive.test", "example.org")
            ),
            []
        )

    def test_unused_reference_excluded(self):
        self.assertEqual(
            self.citations(references=["S99"]),
            []
        )

    def test_duplicate_source_excluded(self):
        self.assertEqual(
            self.citations(text=VALID + VALID),
            []
        )

    def test_multiple_urls_exported(self):
        text = VALID.replace(
            "https://archive.test/report",
            "https://archive.test/report / https://archive.test/data"
        )

        self.assertEqual(len(self.citations(text)), 2)


if __name__ == "__main__":
    unittest.main()
