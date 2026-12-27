# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (c) 2026 Abdul Rauf
import re


def check_quality(text):

    warnings = []

    # Detect Unicode replacement characters
    replacement_count = text.count("\ufffd")

    if replacement_count:
        warnings.append(
            f"{replacement_count} replacement characters detected."
        )

    # Check display math delimiters
    math_delimiters = text.count("$$")

    if math_delimiters % 2 != 0:
        warnings.append(
            "Unbalanced display math delimiters detected."
        )

    # Detect excessive letter separation in LaTeX labels
    fragmented_math = re.findall(
        r"\\(?:text|mathrm)\s*\{\s*"
        r"(?:[a-zA-Z]\s+){2,}[a-zA-Z]\s*\}",
        text
    )

    if fragmented_math:
        warnings.append(
            f"{len(fragmented_math)} potentially fragmented "
            f"mathematical labels detected."
        )

    # Detect picture text extracted by OCR
    picture_blocks = text.count("Start of picture text")

    if picture_blocks:
        warnings.append(
            f"{picture_blocks} OCR picture-text blocks detected."
        )

    return warnings