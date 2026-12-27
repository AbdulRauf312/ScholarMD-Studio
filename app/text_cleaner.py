# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (c) 2026 Abdul Rauf

import re


# Recognize common repeated academic page headers
HEADER = re.compile(
    r"^(?:IEEE TRANSACTIONS ON .+,\s*VOL\.|"
    r"[A-Z][A-Z .'-]+ et al\.:|"
    r"Authorized licensed use limited to:)",
    re.IGNORECASE
)

SEPARATOR = re.compile(r":?-{3,}:?")
FENCE = re.compile(r"^ {0,3}(`{3,}|~{3,})")


def compact_table(rows):

    # Skip potentially complex table syntax
    if any("\\|" in row or "`" in row for row in rows):
        return rows

    cells = [
        [c.strip() for c in row.strip()[1:-1].split("|")]
        for row in rows
    ]

    n = len(cells[0])

    # Verify consistent number of columns
    if len(cells) < 2 or any(len(row) != n for row in cells):
        return rows

    # Verify Markdown separator row
    if not all(SEPARATOR.fullmatch(c) for c in cells[1]):
        return rows

    # Compact separators while retaining alignment
    cells[1] = [
        (":" if c.startswith(":") else "")
        + "---"
        + (":" if c.endswith(":") else "")
        for c in cells[1]
    ]

    return ["|" + "|".join(row) + "|" for row in cells]


def clean_markdown(text):

    # Normalize line endings
    lines = (
        text.replace("\r\n", "\n")
        .replace("\r", "\n")
        .split("\n")
    )

    out = []
    seen = set()

    fence = None
    display_math = False

    i = 0

    while i < len(lines):

        line = lines[i]
        stripped = line.strip()
        fm = FENCE.match(line)

        # Preserve fenced code blocks
        if fence:

            out.append(line)

            if (
                fm
                and fm.group(1)[0] == fence[0]
                and len(fm.group(1)) >= len(fence)
                and not line[fm.end():].strip()
            ):
                fence = None

        # Preserve display equations
        elif display_math or "$$" in line:

            out.append(line)

            if line.count("$$") % 2:
                display_math = not display_math

        # Detect beginning of code block
        elif fm:

            fence = fm.group(1)
            out.append(line)

        # Compact Markdown tables
        elif line.startswith("|") and line.rstrip().endswith("|"):

            j = i + 1

            while (
                j < len(lines)
                and lines[j].startswith("|")
                and lines[j].rstrip().endswith("|")
            ):
                j += 1

            out.extend(compact_table(lines[i:j]))

            i = j
            continue

        # Remove repeated academic headers
        elif HEADER.match(stripped):

            if stripped not in seen:
                seen.add(stripped)
                out.append(line)

        # Reduce excessive blank lines
        elif not stripped:

            if out and out[-1].strip():
                out.append("")

        # Clean ordinary text conservatively
        else:

            if (
                "$" not in line
                and "\\(" not in line
                and "\\[" not in line
                and "`" not in line
            ):

                line = re.sub(
                    r"</?mark>",
                    "",
                    line,
                    flags=re.IGNORECASE
                )

                line = line.replace("\u00a0", " ")
                line = line.replace("\u00ad", "")

            out.append(line)

        i += 1

    return "\n".join(out).rstrip("\n") + "\n"
