# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (c) 2026 Abdul Rauf
from pathlib import Path
import argparse
import time
import os

from app_paths import DATA_DIR, INPUT_DIR, TOKEN_CACHE, PACKAGED, ensure_data_dirs

if PACKAGED:
    os.environ["TIKTOKEN_CACHE_DIR"] = str(TOKEN_CACHE)

import pymupdf
import pymupdf4llm
import tiktoken

from marker_engine import convert_with_marker, marker_setup_error
from text_cleaner import clean_markdown
from section_extractor import extract_research_content
from quality_checker import check_quality


# Project configuration
BASE_DIR = DATA_DIR
ensure_data_dirs()

TOKENIZER = tiktoken.get_encoding("o200k_base")


def count_tokens(text):
    return len(TOKENIZER.encode(
        text, disallowed_special=()
    ))


def reduction(before, after):
    return (before - after) / before * 100 if before else 0


def convert_pdf(pdf_path, engine, output_mode):

    start_time = time.perf_counter()

    OUTPUT_DIR = BASE_DIR / f"output_{engine}"
    OUTPUT_DIR.mkdir(exist_ok=True)

    pdf_size = pdf_path.stat().st_size

    with pymupdf.open(str(pdf_path)) as doc:
        page_count = len(doc)

    # Select conversion engine
    if engine == "pymupdf":
        raw_markdown = pymupdf4llm.to_markdown(
            str(pdf_path)
        )

    elif engine == "marker":
        raw_markdown = convert_with_marker(
            pdf_path,
            mode="fast"
        )

    else:
        raise ValueError("Invalid conversion engine.")

    # Clean Markdown
    markdown_text = clean_markdown(raw_markdown)

    raw_tokens = count_tokens(raw_markdown)
    cleaned_tokens = count_tokens(markdown_text)

    # Quality assessment
    quality_warnings = check_quality(markdown_text)

    print("Quality assessment:")

    if quality_warnings:
        for warning in quality_warnings:
            print(f"  WARNING: {warning}")
    else:
        print("  No automatic warnings detected.")

    # Always preserve raw extraction
    raw_path = OUTPUT_DIR / f"{pdf_path.stem}_raw.md"
    raw_path.write_text(raw_markdown, encoding="utf-8")

    # Save full cleaned Markdown
    if output_mode in ("full", "both"):

        output_path = OUTPUT_DIR / f"{pdf_path.stem}.md"

        output_path.write_text(
            markdown_text,
            encoding="utf-8"
        )

    # Generate research version
    if output_mode in ("research", "both"):

        research_text, references_found = (
            extract_research_content(markdown_text)
        )

        research_path = (
            OUTPUT_DIR / f"{pdf_path.stem}_research.md"
        )

        research_path.write_text(
            research_text,
            encoding="utf-8"
        )

        research_tokens = count_tokens(research_text)

        print(f"References detected: {references_found}")
        print(f"Research tokens: {research_tokens:,}")

        print(
            f"Total research token reduction: "
            f"{reduction(raw_tokens, research_tokens):.2f}%"
        )

    elapsed_time = time.perf_counter() - start_time

    markdown_size = len(markdown_text.encode("utf-8"))

    # Display statistics
    print(f"Converted: {pdf_path.name}")
    print(f"Engine: {engine}")
    print(f"Output mode: {output_mode}")
    print(f"PDF pages: {page_count}")
    print(f"PDF size: {pdf_size / 1024:.2f} KB")
    print(f"Cleaned Markdown UTF-8 size: {markdown_size / 1024:.2f} KB")
    print(f"Word count: {len(markdown_text.split()):,}")
    print(f"Raw tokens: {raw_tokens:,}")
    print(f"Cleaned tokens: {cleaned_tokens:,}")
    print(f"Tokens saved: {raw_tokens - cleaned_tokens:,}")

    print(
        f"Cleaning token reduction: "
        f"{reduction(raw_tokens, cleaned_tokens):.2f}%"
    )

    print(f"Time: {elapsed_time:.2f} seconds")
    print("-" * 60)


def main():

    parser = argparse.ArgumentParser(
        description="Research PDF to Markdown Converter"
    )

    parser.add_argument(
        "--engine",
        choices=["pymupdf", "marker", "both"],
        default="pymupdf"
    )

    parser.add_argument(
        "--output",
        choices=["full", "research", "both"],
        default="both"
    )

    args = parser.parse_args()
    if args.engine in ("marker", "both"):
        error = marker_setup_error()
        if error:
            parser.error(error)

    pdf_files = sorted(INPUT_DIR.glob("*.pdf"))

    if not pdf_files:
        print("No PDF files found.")
        return

    engines = (
        ["pymupdf", "marker"]
        if args.engine == "both"
        else [args.engine]
    )

    print("=" * 60)
    print("SCHOLARMD STUDIO - PDF TO MARKDOWN CONVERTER")
    print("=" * 60)
    print(f"Selected engine: {args.engine}")
    print(f"Output mode: {args.output}")
    print(f"PDF files: {len(pdf_files)}")

    successful = 0
    failed = 0

    for engine in engines:

        print(f"\nProcessing with engine: {engine}")
        print("=" * 60)

        for pdf_file in pdf_files:

            try:
                convert_pdf(
                    pdf_file,
                    engine,
                    args.output
                )

                successful += 1

            except Exception as error:

                failed += 1

                print(f"Failed: {pdf_file.name}")
                print(f"Engine: {engine}")
                print(f"Error: {error}")

    print("=" * 60)
    print(f"Successful conversions: {successful}")
    print(f"Failed conversions: {failed}")
    print("Processing completed.")

    if failed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()