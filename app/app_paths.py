# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (c) 2026 Abdul Rauf
"""Resolve code, runtime, models and writable data for desktop and source use."""
import os
import sys
from pathlib import Path

CODE_DIR = Path(__file__).resolve().parent
if getattr(sys, "frozen", False):
    APP_HOME = Path(sys.executable).resolve().parent
    CODE_DIR = APP_HOME / "app"
    PACKAGED = True
elif CODE_DIR.name == "app" and (CODE_DIR.parent / "runtime_main" / "python.exe").is_file():
    APP_HOME = CODE_DIR.parent
    PACKAGED = True
else:
    APP_HOME = Path(os.environ.get("SCHOLARMD_PROJECT_ROOT", str(CODE_DIR.parent))).resolve()
    PACKAGED = False

if PACKAGED:
    default_data = Path(os.environ.get("LOCALAPPDATA", str(Path.home()))) / "ScholarMDStudio"
else:
    default_data = APP_HOME

DATA_DIR = Path(os.environ.get("SCHOLARMD_DATA_DIR", str(default_data))).resolve()
INPUT_DIR = DATA_DIR / "input_pdfs"
PYMUPDF_OUTPUT = DATA_DIR / "output_pymupdf"
MARKER_OUTPUT = DATA_DIR / "output_marker"
MODEL_DIR = Path(os.environ.get("SCHOLARMD_MARKER_MODEL_DIR", str(APP_HOME / "models" / "indra_ocr"))).expanduser().resolve()
TOKEN_CACHE = APP_HOME / "resources" / "tiktoken_cache"
MAIN_PYTHON = APP_HOME / "runtime_main" / "python.exe" if PACKAGED else Path(sys.executable)
MARKER_PYTHON = (
    APP_HOME / "runtime_marker" / "python.exe" if PACKAGED
    else Path(os.environ.get("SCHOLARMD_MARKER_PYTHON", str(APP_HOME / ".venv_marker" / "Scripts" / "python.exe"))).expanduser().resolve()
)

def ensure_data_dirs():
    for path in (INPUT_DIR, PYMUPDF_OUTPUT, MARKER_OUTPUT):
        path.mkdir(parents=True, exist_ok=True)

def runtime_environment(executable):
    env = os.environ.copy()
    env.pop("PYTHONPATH", None)
    env.pop("PYTHONHOME", None)
    env.pop("VIRTUAL_ENV", None)
    env["PYTHONNOUSERSITE"] = "1"
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    env["PYTHONUTF8"] = "1"
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONUNBUFFERED"] = "1"
    # Force the exact staged data root for all child processes.
    env["SCHOLARMD_DATA_DIR"] = str(DATA_DIR)
    if PACKAGED:
        env["PYTHONHOME"] = str(Path(executable).resolve().parent)
        env["TIKTOKEN_CACHE_DIR"] = str(TOKEN_CACHE)
        env["HF_HUB_OFFLINE"] = "1"
        env["TRANSFORMERS_OFFLINE"] = "1"
    return env
