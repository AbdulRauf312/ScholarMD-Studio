# User guide

1. Open the Converter page and use Add PDF Files. Files are copied into the input directory, not moved.
2. Choose PyMuPDF. Marker and Both are optional; see marker.md.
3. Choose Full Markdown, Research Only, or Full + Research.
4. Start Conversion and read the conversion log.
5. Open the dashboard to compare estimated tokens, execution time and warnings.
6. Go to Output Files to view or copy the generated Markdown.

## Output files

For example, article.pdf produces article_raw.md for raw extraction; Full mode saves article.md; Research mode saves article_research.md. Both output types are produced in Full + Research. The actual names depend on the source PDF's stem. Each engine writes to its own output directory.

## Interpretation and limitations

- Research-only mode cuts at the first recognized References or Bibliography heading. Appendices or other material after that heading may be lost. Use the raw or full version when citations or subsequent sections matter.
- Quality warnings identify heuristic signs of corruption, not all extraction defects. Always verify equations, tables, figures and citations against the original.
- A lower token count is not evidence of greater extraction fidelity. Estimated counts depend on the tokenizer and may differ for other AI systems.
- Image content and charts may not survive text extraction. Consult the original PDF where necessary.
- The tool copies input PDFs locally and can overwrite generated files on repeated conversions; the GUI prompts before replacing matching outputs. Remove old files from the input folder if you only want new papers processed.
- Use materials you are authorized to process; do not upload private documents to public issue trackers.
