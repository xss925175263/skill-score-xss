from __future__ import annotations

import json
import tempfile
import unittest
import zipfile
from pathlib import Path

from skill_score_xss.config import LLMConfig
from skill_score_xss.evaluator import evaluate
from skill_score_xss.input_loader import InputError, load_input
from skill_score_xss.report import write_reports
from skill_score_xss.skill_tree import build_skill_tree, flatten_tree


class SkillScorerTests(unittest.TestCase):
    def test_directory_input_and_report_output(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "demo-skill"
            root.mkdir()
            _write_skill(root, name="demo-skill")
            out = Path(temp) / "reports"

            context, input_issues = load_input(root, out, llm_enabled=False)
            report = evaluate(context, LLMConfig(), input_issues)
            written = write_reports(report, out, "both")

            self.assertTrue((out / "report.json").exists())
            self.assertTrue((out / "report.md").exists())
            self.assertTrue(any(path.name == "skill_tree.json" for path in written))
            data = json.loads((out / "report.json").read_text(encoding="utf-8"))
            self.assertEqual(data["root_skill"]["path"], ".")

    def test_zip_input(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            source = Path(temp) / "zip-skill"
            source.mkdir()
            _write_skill(source, name="zip-skill")
            archive = Path(temp) / "skill.zip"
            with zipfile.ZipFile(archive, "w") as zip_file:
                zip_file.write(source / "SKILL.md", "zip-skill/SKILL.md")

            context, _issues = load_input(archive, Path(temp) / "reports", llm_enabled=False)

            self.assertEqual(context.input_type, "archive")
            self.assertEqual(context.root_path.name, "zip-skill")

    def test_zip_slip_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            archive = Path(temp) / "bad.zip"
            with zipfile.ZipFile(archive, "w") as zip_file:
                zip_file.writestr("../evil.txt", "bad")

            with self.assertRaises(InputError):
                load_input(archive, Path(temp) / "reports", llm_enabled=False)

    def test_references_subskill_discovery(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "parent-skill"
            child = root / "references" / "child-skill"
            child.mkdir(parents=True)
            _write_skill(root, name="parent-skill")
            _write_skill(child, name="child-skill")

            tree, issues = build_skill_tree(root)
            paths = {node.relative_path for node in flatten_tree(tree)}

            self.assertIn("references/child-skill", paths)
            self.assertFalse([issue for issue in issues if issue.id == "SUBSKILL_REFERENCE_DIR"])

    def test_reference_directory_warning(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "parent-skill"
            wrong = root / "reference"
            wrong.mkdir(parents=True)
            _write_skill(root, name="parent-skill")

            _tree, issues = build_skill_tree(root)

            self.assertTrue([issue for issue in issues if issue.id == "SUBSKILL_REFERENCE_DIR"])


def _write_skill(path: Path, *, name: str) -> None:
    content = f"""name: {name}
description: Use this skill when evaluating example skills.
version: 0.1.0
stability: draft
owner: test
created: 2026-05-18

# {name}

## Workflow

1. Read the input.
2. Run deterministic checks.
3. Produce a report.

## Error Handling

- 0 means success.
"""
    path.joinpath("SKILL.md").write_text(content, encoding="utf-8")


if __name__ == "__main__":
    unittest.main()
