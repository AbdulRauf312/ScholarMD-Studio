# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (c) 2026 Abdul Rauf
"""Invoke the installed Marker's exact console entry point without its venv wrapper."""
from importlib.metadata import entry_points
from multiprocessing import freeze_support

def main():
    matches = list(entry_points(group="console_scripts", name="marker_single"))
    if len(matches) != 1:
        raise RuntimeError("Expected exactly one marker_single console entry point")
    return matches[0].load()()

if __name__ == "__main__":
    freeze_support()
    raise SystemExit(main())
