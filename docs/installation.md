# Installation and configuration

Target: Windows x64, Python 3.12. No GPU is required by the main conversion workflow, but performance depends on the document and machine.

## Fresh environment

Install Python from python.org; in PowerShell at the repository root:

```powershell
py -3.12 -m venv .venv312
.\.venv312\Scripts\python.exe -m pip install --upgrade pip
.\.venv312\Scripts\python.exe -m pip install -r requirements_main.txt
.\.venv312\Scripts\python.exe -m pip check
.\.venv312\Scripts\python.exe app\gui.py
```

The pinned requirements reflect the developer's reported tested environment. A dependency wheel may be unavailable on other platforms or package mirrors. Do not silently change pins; report the failing dependency. First-run asset acquisition may require internet (for example tiktoken encoding cache and OCR assets). Test a small digital PDF and a scanned PDF while online, then disconnect and repeat. The app performs local conversion; this is not a guarantee that every third-party package has no network or telemetry behavior.

## Existing development environment (optional)

You can test the new source package with an existing compatible environment without altering your existing project:

```powershell
& "C:\path\to\existing-project\.venv312\Scripts\python.exe" app\gui.py
```

Run from the extracted repository folder. This uses the existing dependencies but the new source files and independent workspace.

## Paths

The repository root is the default workspace. Directories are created as needed:
- input_pdfs/
- output_pymupdf/
- output_marker/

Optionally set `$env:SCHOLARMD_DATA_DIR = "D:\ScholarMD_Data"` before running the GUI or CLI. Never configure it to a folder intended for publication. The variable persists only in the current PowerShell process unless explicitly saved elsewhere.

Do not commit generated files, cache, models, personal documents or virtual environments. For Marker see [marker.md](marker.md).
