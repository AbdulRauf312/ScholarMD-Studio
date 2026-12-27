# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (c) 2026 Abdul Rauf

from pathlib import Path
from tempfile import TemporaryDirectory
import subprocess
import shutil
import os

from app_paths import (
    APP_HOME, CODE_DIR, MODEL_DIR, MARKER_PYTHON, PACKAGED,
    runtime_environment
)

def marker_setup_error():
    """Return actionable configuration guidance; do not download models."""
    if not PACKAGED and os.environ.get("SCHOLARMD_ENABLE_MARKER") != "1":
        return ("Marker is optional. Review docs/marker.md and the model license; "
                "enable it only if your intended use is permitted.")
    if not MARKER_PYTHON.is_file():
        return "Marker Python environment not found. See docs/marker.md."
    if not (MODEL_DIR / "config.json").is_file() or not (MODEL_DIR / "LICENSE").is_file():
        return "Local Indra model configuration/license not found. See docs/marker.md."
    return None


def convert_with_marker(pdf_path, mode="fast"):

    pdf_path = Path(pdf_path).resolve()
    error = marker_setup_error()
    if error:
        raise RuntimeError(error)

    if not pdf_path.is_file():
        raise FileNotFoundError(f"Input PDF not found: {pdf_path}")

    # Configure local OCR models
    env = runtime_environment(MARKER_PYTHON)
    env["HF_HUB_OFFLINE"] = "1"
    env["TRANSFORMERS_OFFLINE"] = "1"
    env["INDRA_OCR_MODEL_DIR"] = str(MODEL_DIR)

    with TemporaryDirectory(
        prefix="md_"
    ) as temp_dir:

        temp_dir = Path(temp_dir)

        # Use a short filename to avoid Windows path limits
        temp_pdf = temp_dir / "document.pdf"

        shutil.copy2(pdf_path, temp_pdf)

        temp_output = temp_dir / "out"
        temp_output.mkdir()

        entry = [str(MARKER_PYTHON), "-u", str(CODE_DIR / "marker_cli.py")]
        command = entry + [
            str(temp_pdf),
            "--mode", mode,
            "--output_format", "markdown",
            "--output_dir", str(temp_output),
            "--disable_image_extraction"
        ]

        subprocess.run(
            command,
            env=env,
            check=True,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)
        )

        markdown_files = list(
            temp_output.rglob("*.md")
        )

        if len(markdown_files) != 1:
            raise RuntimeError(
                "Expected exactly one Markdown output file."
            )

        return markdown_files[0].read_text(
            encoding="utf-8"
        )
