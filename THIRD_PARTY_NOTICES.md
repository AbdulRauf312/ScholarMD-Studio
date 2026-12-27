# Third-party notices

Original ScholarMD Studio code is licensed under AGPL-3.0-only. Third-party packages and assets remain under their respective licenses. This source-only repository references dependencies, but does not bundle their distributions, OCR weights, tokenizer cache, native DLLs or installer. This list is a preliminary notice, not a complete binary redistribution clearance or a substitute for exact upstream license files.

| Component | Tested version | Terms / upstream |
|---|---|---|
| PyMuPDF | 2.3 | AGPL v3 or Artifex commercial license: https://pypi.org/project/pymupdf/2.3/ and https://artifex.com/licensing |
| PyMuPDF4LLM / PyMuPDF Layout | 2.3 | Integrated into PyMuPDF 2.x; https://pypi.org/project/pymupdf4llm/2.3/ and https://pypi.org/project/pymupdf-layout/2.3/ |
| RapidOCR | 3.10.1 | Apache-2.0 code; check exact OCR model provenance and licenses: https://github.com/RapidAI/RapidOCR |
| Marker | 2.2.1 | Apache-2.0 code; separate model terms: https://github.com/datalab-to/marker |
| Indra OCR | 1.3.1 | Apache-2.0 code; default model terms are modified OpenRAIL-M: https://github.com/datalab-to/indra and https://huggingface.co/datalab-to/indra-ocr/blob/main/LICENSE |
| Surya OCR | 0.24.1 | Apache-2.0 code; separate model terms: https://github.com/datalab-to/surya |
| CustomTkinter | 6.0.0 | MIT repository license (verify installed metadata): https://github.com/TomSchimansky/CustomTkinter |
| ONNX Runtime | 1.32.0 | MIT; bundled third-party notices may apply: https://github.com/microsoft/onnxruntime |
| tiktoken | 0.14.0 | MIT source; verify encoding asset terms: https://github.com/openai/tiktoken |
| OpenCV headless, Shapely, PDFium and other transitive packages | See requirements | Native libraries and separate notices/obligations may apply; review actual installed artifacts. |

Indra's default models are not provided. The developer's model license includes downstream conditions, attribution, competitive-use restrictions, funding/revenue thresholds and output-related conditions. Do not assume free or academic distribution is automatically permitted. Review the exact model license and intended use before enabling Marker; see docs/marker.md.

All third-party rights remain with their respective owners. No affiliation or endorsement is implied. Preserve their license and attribution notices in any permitted redistribution. A full native-library/model/AGPL corresponding-source audit is required before distributing the compiled installer.
