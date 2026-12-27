# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (c) 2026 Abdul Rauf

import re


def extract_research_content(text):
    """
    Return the article content before its references.
    """

    pattern = (
        r"^[ \t]*(?:#{1,6}[ \t]+)?"
        r"(?:\*\*)?"
        r"(?:[IVXLCDM]+\.?\s+|\d+\.?\s+)?"
        r"(?:References|Bibliography)"
        r"(?:\*\*)?[ \t]*$"
    )

    match = re.search(
        pattern,
        text,
        flags=re.IGNORECASE | re.MULTILINE
    )

    if match:
        research_text = text[:match.start()].strip()
        return research_text + "\n", True

    return text, False
