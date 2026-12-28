<div align="center">
  <img src="app/assets/scholarmd_logo.png" alt="ScholarMD Studio logo" width="100">

# ScholarMD Studio

**Scientific documents. AI-ready Markdown.**

![Tests](https://github.com/AbdulRauf312/ScholarMD-Studio/actions/workflows/tests.yml/badge.svg)
![Python](https://img.shields.io/badge/Python-3.12-blue)
![Platform](https://img.shields.io/badge/Platform-Windows%20x64-blue)
![License](https://img.shields.io/badge/License-AGPL--3.0-green)
![Status](https://img.shields.io/badge/Status-Beta-orange)

</div>

ScholarMD Studio is a research-oriented PDF-to-Markdown desktop application for preparing scientific documents for AI-assisted analysis. It combines document extraction, conservative Markdown cleaning, optional reference-section truncation, estimated token counts and extraction-quality diagnostics in a graphical workspace.

## Features

- PyMuPDF / PyMuPDF4LLM conversion and OCR through RapidOCR.
- Optional Marker adapter using a separately installed environment and locally obtained, appropriately licensed Indra models.
- Raw, cleaned and research-only Markdown. Research mode truncates at a recognized References or Bibliography heading; raw Markdown is always saved.
- Estimated token counts, reduction percentages and conversion time.
- Quality warnings, visual performance dashboard and output file viewer.
- Local document processing; a one-time dependency, model and tokenizer setup may require network access. Offline operation after setup depends on whether all assets are present.
- Light and dark appearance modes.


## Application Screenshots

### PDF-to-Markdown Conversion

ScholarMD Studio provides a desktop interface with light and dark appearance modes for converting scientific PDF documents into AI-ready Markdown.

| Light Mode | Dark Mode |
| --- | --- |
| ![Converter Light Mode](docs/screenshots/01_converter_light.png) | ![Converter Dark Mode](docs/screenshots/02_converter_dark.png) |

### Performance Dashboard

Monitor estimated token consumption, token reduction, conversion time, and document quality warnings.

![Performance Dashboard](docs/screenshots/03_performance_dashboard.png)

### Dual-Engine Comparison

Compare PyMuPDF and Marker conversion results, processing times, and estimated token efficiency.

![Dual-Engine Comparison](docs/screenshots/04_engine_comparison.png)

### Markdown Output Management

Access generated Markdown files, preview their contents, and copy extracted scientific text for further analysis.

| Output File Manager | Markdown Preview |
| --- | --- |
| ![Output File Manager](docs/screenshots/05_output_manager.png) | ![Markdown Preview](docs/screenshots/06_markdown_preview.png) |


## Quick start — Windows

Install 64-bit Python 3.12. Extract or clone this repository and open PowerShell in its root (the directory containing this README and `app`).

```powershell
py -3.12 -m venv .venv312
.\.venv312\Scripts\python.exe -m pip install --upgrade pip
.\.venv312\Scripts\python.exe -m pip install -r requirements_main.txt
.\.venv312\Scripts\python.exe -m pip check
.\.venv312\Scripts\python.exe app\gui.py
```

In PyCharm, open the repository as a project, select `.venv312\Scripts\python.exe` as the interpreter and run `app/gui.py`. The source edition stores PDFs and Markdown in the repository workspace by default. Add a PDF through the Converter page and select **PyMuPDF** and **Full + Research**. Use Output Files to view or copy Markdown, and Dashboard to inspect the latest run.

For a standalone CLI run, place files in `input_pdfs/` first:

```powershell
.\.venv312\Scripts\python.exe app\main.py --engine pymupdf --output both
```

See [installation and configuration](docs/installation.md) and [user guide](docs/user-guide.md).

### Optional Marker engine

The integration code is included. Restricted model weights are not. Marker requires separate installation, a local model directory, a review of applicable model terms and explicit configuration. See [optional Marker setup](docs/marker.md). The source project does not automatically download or redistribute the model weights.

## Example local benchmark

| Example document | Engine | Pages | Raw tokens | Research tokens | Reduction | Time |
|---|---|---:|---:|---:|---:|---:|
| Transformer fault analysis systematic review | PyMuPDF | 29 | 35,131 | 16,462 | 53.14% | 42.20 s |
| Transformer fault analysis systematic review | Marker | 29 | 30,413 | 14,448 | 52.49% | 28.07 s |

These are developer-reported individual runs on an earlier tested Windows beta, not results of a controlled accuracy benchmark or a guarantee for every paper. Token savings compare raw extracted Markdown with research-only Markdown using the local `o200k_base` tokenizer. They do not measure token costs for uploading a PDF directly. Removing a reference section can also remove subsequent material; preserve and inspect raw and cleaned files. No warning does not establish extraction accuracy.

## Repository structure

```text
app/                     Desktop interface, conversion, preprocessing, assets
docs/                    Setup, usage, architecture and release notes
tests/                   Standard-library regression tests
requirements_main.txt    Pinned main Python environment
requirements_marker.txt  Pinned optional Marker environment
LICENSE                  AGPL v3 text for original ScholarMD source
THIRD_PARTY_NOTICES.md    Dependency and model terms
CITATION.cff             Citation metadata
```

## Testing

Run the dependency-free regression suite from the repository root:

```powershell
.\.venv312\Scripts\python.exe -m unittest discover -s tests -v
```

This validates preprocessing, warnings, path resolution and optional-engine setup. GUI rendering, native dependencies, OCR and offline conversion must be tested on the target Windows machine.

## Attribution and license

Original ScholarMD Studio source and branding: Copyright (c) 2026 Abdul Rauf. Original software is offered under GNU AGPL v3 (see [LICENSE](LICENSE)); third-party components retain their own terms. See [Third-party notices](THIRD_PARTY_NOTICES.md). The optional Marker integration is not a license to use or redistribute Indra models. Only use documents and models you have rights to use.

This repository is source-only. It does not contain a Windows installer, Python runtime, model weights, private PDFs, or extracted articles. Binary/model redistribution review is outside this release.

## Contributing and citation

See [CONTRIBUTING](CONTRIBUTING.md), [SECURITY](SECURITY.md) and [CITATION.cff](CITATION.cff). Please avoid attaching confidential or copyrighted documents to public issues.
