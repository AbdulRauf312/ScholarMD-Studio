"""Regression tests using only synthetic content and the standard library."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

APP = Path(__file__).resolve().parents[1] / "app"
sys.path.insert(0, str(APP))
from text_cleaner import clean_markdown
from section_extractor import extract_research_content
from quality_checker import check_quality
import marker_engine


class CoreTests(unittest.TestCase):
    def test_table_compaction_preserves_alignment(self):
        source = "| A | B |\n| :----- | -----: |\n| 1 | 2 |\n"
        self.assertEqual(clean_markdown(source), "|A|B|\n|:---|---:|\n|1|2|\n")

    def test_code_and_equations_preserved(self):
        source = r"$$a + b = c$$" + "\n\n```python\nprint('ok')\n```\n"
        result = clean_markdown(source)
        self.assertIn("$$a + b = c$$", result)
        self.assertIn("```python\nprint('ok')\n```", result)

    def test_research_cut_at_reference_heading(self):
        self.assertEqual(extract_research_content("# Results\nData.\n## References\nCitation.\n"),
                         ("# Results\nData.\n", True))

    def test_no_reference_heading(self):
        self.assertEqual(extract_research_content("References are discussed here.\n"),
                         ("References are discussed here.\n", False))

    def test_warnings(self):
        warnings = check_quality("\ufffd\n$$x\nStart of picture text\n" + r"\mathrm{a b c}")
        self.assertEqual(len(warnings), 4)

    def test_clean_text_no_warnings(self):
        self.assertEqual(check_quality("A short result. $$x=1$$"), [])

    def test_default_source_root(self):
        env = dict(os.environ)
        for k in ("SCHOLARMD_PROJECT_ROOT", "SCHOLARMD_DATA_DIR"):
            env.pop(k, None)
        got = subprocess.check_output(
            [sys.executable, "-c", "import app_paths;print(app_paths.APP_HOME)"],
            cwd=APP, env=env, text=True).strip()
        self.assertEqual(Path(got), APP.parent)

    def test_data_override(self):
        with tempfile.TemporaryDirectory() as folder:
            env = dict(os.environ, SCHOLARMD_DATA_DIR=folder)
            got = subprocess.check_output(
                [sys.executable, "-c", "import app_paths;print(app_paths.INPUT_DIR)"],
                cwd=APP, env=env, text=True).strip()
            self.assertEqual(
                Path(got).resolve(),
                (Path(folder) / "input_pdfs").resolve()
            )

    def test_marker_optional_by_default(self):
        with patch.dict(os.environ, {"SCHOLARMD_ENABLE_MARKER": "0"}):
            self.assertIn("optional", marker_engine.marker_setup_error())

    def test_marker_local_preflight(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            exe = root / "python.exe"
            exe.touch()
            with patch.dict(os.environ, {"SCHOLARMD_ENABLE_MARKER": "1"}), \
                    patch.object(marker_engine, "MARKER_PYTHON", exe), \
                    patch.object(marker_engine, "MODEL_DIR", root):
                self.assertIn("license", marker_engine.marker_setup_error())
                (root / "config.json").write_text("{}")
                (root / "LICENSE").write_text("Synthetic test placeholder; not a real model license.")
                self.assertIsNone(marker_engine.marker_setup_error())

    def test_marker_adapter_command_mocked(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            exe = root / "python.exe"
            exe.touch()
            (root / "config.json").write_text("{}")
            (root / "LICENSE").write_text("Synthetic test placeholder.")
            pdf = root / "sample.pdf"
            pdf.write_bytes(b"synthetic test bytes; not a real PDF")

            def fake_run(command, **kw):
                self.assertEqual(command[0], str(exe))
                self.assertIn("--disable_image_extraction", command)
                self.assertEqual(kw["env"]["INDRA_OCR_MODEL_DIR"], str(root))
                self.assertEqual(kw["env"]["HF_HUB_OFFLINE"], "1")
                dest = Path(command[command.index("--output_dir") + 1])
                (dest / "document.md").write_text("Synthetic Markdown.", encoding="utf-8")

            with patch.dict(os.environ, {"SCHOLARMD_ENABLE_MARKER": "1"}), \
                    patch.object(marker_engine, "MARKER_PYTHON", exe), \
                    patch.object(marker_engine, "MODEL_DIR", root), \
                    patch.object(marker_engine.subprocess, "run", side_effect=fake_run):
                self.assertEqual(marker_engine.convert_with_marker(pdf), "Synthetic Markdown.")


if __name__ == "__main__":
    unittest.main()
