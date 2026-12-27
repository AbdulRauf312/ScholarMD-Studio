# Optional Marker integration

The source repository includes the existing Marker adapter, not the models. Default operation is PyMuPDF; Marker and Both require explicit local setup.

## License review first

Marker source code: https://github.com/datalab-to/marker

Indra OCR code: https://github.com/datalab-to/indra

Default Indra model card and license: https://huggingface.co/datalab-to/indra-ocr/blob/main/LICENSE

The developer's local model license is modified OpenRAIL-M. It grants conditional rights and includes restrictions on competitive usage, commercial thresholds, downstream terms, attribution and output-related provisions. Noncommercial use is not a blanket exemption. Verify the exact model revision and confirm that your intended use is permitted. Clarify uncertain terms with Datalab before enabling the engine. Model weights are intentionally excluded; this repository does not redistribute them.

## Configuration for users with authorized local weights

From the repository root:

```powershell
py -3.12 -m venv .venv_marker
.\.venv_marker\Scripts\python.exe -m pip install -r requirements_marker.txt
.\.venv_marker\Scripts\python.exe -m pip check
```

Obtain the compatible default Indra model files separately from their authorized upstream source, subject to the model license. Preserve the LICENSE and provenance metadata with the files. The developer previously tested Indra model 1.2.0 with indra-ocr 1.3.1 and Marker 2.2.1. Store the local model folder (including config.json and LICENSE) under models/indra_ocr, or set SCHOLARMD_MARKER_MODEL_DIR to its absolute path.

For an existing authorized local setup (replace these example paths with yours), there is no need to copy or reinstall the model:
```powershell
$env:SCHOLARMD_MARKER_PYTHON = "C:\path\to\existing-project\.venv_marker\Scripts\python.exe"
$env:SCHOLARMD_MARKER_MODEL_DIR = "C:\path\to\existing-project\models\indra_ocr"
```

Only after reviewing the license and confirming the intended use is permitted:
```powershell
$env:SCHOLARMD_ENABLE_MARKER = "1"
.\.venv312\Scripts\python.exe app\gui.py
```

For the existing main environment replace the last command with:
```powershell
& "C:\path\to\existing-project\.venv312\Scripts\python.exe" app\gui.py
```

Select Marker or Both. The adapter uses Marker's fast CPU mode and calls its console entry with the configured interpreter. Model loading is local; HF/Transformers offline variables are set for the child. The explicit opt-in is a configuration guard, not a grant of rights or a substitute for complying with the terms. If Marker reports missing assets, stop and review the setup rather than enabling network fallback without checking its terms.

To disable the optional engine, close the GUI and run `Remove-Item Env:SCHOLARMD_ENABLE_MARKER -ErrorAction SilentlyContinue`.

The Apache-2.0 Indra Tiny variant may offer a different licensing path, but has not been integrated or validated in this release.
