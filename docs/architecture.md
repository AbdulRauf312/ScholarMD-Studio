# Architecture

The CustomTkinter GUI launches the main Python worker as a subprocess. Logs are passed to the main GUI thread through a queue. The converter reads the input directory and selects PyMuPDF or the optional Marker adapter. PyMuPDF obtains Markdown via pymupdf4llm; Marker runs in its separate Python environment with a local model directory, a short temporary PDF filename and a temporary output folder.

The shared processing path is:
1. Raw extraction
2. Conservative Markdown cleaning (blank lines, selected repeated headers, table formatting)
3. Quality heuristics (replacement characters, display math delimiter balance, fragmented mathematical labels, OCR picture blocks)
4. Optional truncation at a References/Bibliography heading
5. Token estimation with o200k_base
6. Save output by engine and report statistics to the GUI dashboard

The source release changes workspace path resolution and adds explicit optional Marker configuration. Extraction, cleaning, research section detection and dashboard calculations retain the baseline behavior.

The GUI and local conversion dependencies are Windows-oriented. The regression suite is independent of the GUI and third-party dependencies. No bundled runtime, installer or model weights are included.
