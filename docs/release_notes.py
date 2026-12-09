"""
Print a version's section of docs/source/version_history.rst as Markdown, for its GitHub release page.

Usage: python docs/release_notes.py VERSION [--title] [--docs DIR]

    VERSION  The version, such as 0.5.0. Its section's heading is "VERSION - Title".
    --title  Print the release title, the section's heading, instead of the notes.
    --docs   The docs source folder to read, such as a tag's docs. Defaults to docs/source next to this script.

The release workflow (.github/workflows/release.yaml) runs it when a version is tagged. It converts what the
changelog uses: headings, paragraphs, bullet lists, simple tables, inline code, bold, and links. :doc: and :ref:
links go to the version's pages on Read the Docs, with the page or section title as their text, as Sphinx shows
them. A changelog that uses anything else raises an error, so a release never gets notes with reStructuredText left
in them. tests/django_adminlte2_pdq/tests/test_release_notes.py converts every section of the changelog.
"""

# System Imports.
import argparse
import re
import sys
import unicodedata
from pathlib import Path


DOCS = Path(__file__).resolve().parent / "source"
READ_THE_DOCS = "https://django-adminlte2-pdq.readthedocs.io/en"
# A heading's underline: a line of one punctuation character.
UNDERLINE = re.compile(r"^([=\-*~^#])\1{2,}$")
BULLET = re.compile(r"^(\s*)[*-] ")
TABLE_BORDER = re.compile(r"^\s*=+( +=+)+\s*$")


class ReleaseNotesError(ValueError):
    """The changelog doesn't have the version, or uses something this script doesn't convert."""


def headings(lines: list[str]) -> list[tuple[int, str, str]]:
    """(line number, text, underline character) of each heading on a page."""
    found = []
    for number, line in enumerate(lines[1:], start=1):
        text = lines[number - 1].strip()
        match = UNDERLINE.match(line)
        if match and text and not UNDERLINE.match(text) and len(line) >= len(text):
            found.append((number - 1, text, match.group(1)))
    return found


def version_section(version: str, docs: Path) -> tuple[str, list[str]]:
    """The heading and lines of a version's section in the version history."""
    lines = (docs / "version_history.rst").read_text(encoding="utf-8").split("\n")
    sections = [(number, text) for number, text, character in headings(lines) if character == "="]
    for index, (number, text) in enumerate(sections):
        if text == version or text.startswith(f"{version} - "):
            end = sections[index + 1][0] if index + 1 < len(sections) else len(lines)
            return text, lines[number + 2 : end]
    raise ReleaseNotesError(f"The version history has no section for {version}.")


def anchor(title: str) -> str:
    """The HTML id that docutils gives a section with this title."""
    text = unicodedata.normalize("NFKD", title.lower()).encode("ascii", "ignore").decode("ascii")
    return re.sub(r"^[-0-9]+|-+$", "", re.sub(r"[^a-z0-9]+", "-", " ".join(text.split())))


def page_headings(docs: Path, page: str) -> list[str]:
    """The headings of a docs page, the page's title first."""
    path = docs / f"{page}.rst"
    if not path.is_file():
        raise ReleaseNotesError(f"No docs page {page}.")
    return [text for _number, text, _character in headings(path.read_text(encoding="utf-8").split("\n"))]


def doc_link(target: str, docs: Path, base: str) -> tuple[str, str]:
    """The text and URL of a :doc: link: the page's title, and the page."""
    text, _, page = target.rpartition(" <")
    page = page.rstrip(">") if text else target
    return text or page_headings(docs, page)[0], f"{base}/{page}.html"


def ref_link(target: str, docs: Path, base: str) -> tuple[str, str]:
    """The text and URL of a :ref: link to "page:section title": the section's title as the page writes it, and the
    section. Sphinx's autosectionlabel matches the title without case, and so does this."""
    text, _, label = target.rpartition(" <")
    label = label.rstrip(">") if text else target
    page, _, section = label.partition(":")
    for heading in page_headings(docs, page):
        if heading.lower() == section.lower():
            return text or heading, f"{base}/{page}.html#{anchor(heading)}"
    raise ReleaseNotesError(f"No section {section!r} on the docs page {page}.")


def inline(text: str, docs: Path, base: str) -> str:
    """Inline reStructuredText as Markdown: links, inline code, and bold. Inline code keeps its text as it is."""
    parts = re.split(r"(``.+?``)", text)
    for index, part in enumerate(parts):
        if index % 2:
            parts[index] = f"`{part[2:-2]}`"
            continue
        part = re.sub(r":doc:`([^`]+)`", lambda m: "[{}]({})".format(*doc_link(m.group(1), docs, base)), part)
        part = re.sub(r":ref:`([^`]+)`", lambda m: "[{}]({})".format(*ref_link(m.group(1), docs, base)), part)
        part = re.sub(r"`([^`<]+?) <([^>]+)>`__?", r"[\1](\2)", part)
        leftover = re.search(r":[a-z]+:`|`|\|\S", part)
        if leftover:
            raise ReleaseNotesError(f"Can't convert {leftover.group()!r} in: {text}")
        parts[index] = part
    return "".join(parts)


def table(lines: list[str], docs: Path, base: str) -> list[str]:
    """A simple table as a Markdown table, with its first row as the header."""
    indent = lines[0][: len(lines[0]) - len(lines[0].lstrip())]
    columns = [(match.start(), match.end()) for match in re.finditer(r"=+", lines[0])]
    rows = []
    for line in lines:
        if TABLE_BORDER.match(line):
            continue
        cells = [
            line[start : end if index + 1 < len(columns) else None].strip()
            for index, (start, end) in enumerate(columns)
        ]
        rows.append(f"{indent}| " + " | ".join(inline(cell, docs, base).replace("|", "\\|") for cell in cells) + " |")
    return [rows[0], f"{indent}|" + " --- |" * len(columns), *rows[1:]]


def to_markdown(lines: list[str], docs: Path, base: str) -> str:
    """A section's reStructuredText lines as Markdown."""
    output: list[str] = []
    # The indents where a bullet's text starts. Only a bullet's own paragraphs and tables are indented: Markdown would
    # show any other indented block as code.
    item_indents = {0}
    index = 0
    while index < len(lines):
        line = lines[index]
        if not line.strip():
            index += 1
            continue
        following = lines[index + 1] if index + 1 < len(lines) else ""
        if UNDERLINE.match(following) and not line.startswith(" "):
            output += [f"## {inline(line.strip(), docs, base)}", ""]
            item_indents = {0}
            index += 2
            continue
        indent = len(line) - len(line.lstrip())
        bullet = BULLET.match(line)
        if not bullet and indent not in item_indents:
            raise ReleaseNotesError(f"Can't convert the indented block: {line.strip()}")
        if TABLE_BORDER.match(line):
            end = index + 1
            borders = 1
            while end < len(lines) and borders < 3:
                borders += bool(TABLE_BORDER.match(lines[end]))
                end += 1
            output += [*table(lines[index:end], docs, base), ""]
            index = end
            continue
        if line.lstrip().startswith(".."):
            raise ReleaseNotesError(f"Can't convert the directive or comment: {line.strip()}")
        # A paragraph or a bullet: its first line and the lines that continue it, as one line.
        text_indent = indent + 2 if bullet else indent
        if bullet:
            item_indents = {item for item in item_indents if item <= indent} | {text_indent}
        words = [line.strip()[2:] if bullet else line.strip()]
        index += 1
        while index < len(lines) and lines[index].strip() and not BULLET.match(lines[index]):
            if len(lines[index]) - len(lines[index].lstrip()) != text_indent:
                raise ReleaseNotesError(f"Can't convert the indented block: {lines[index].strip()}")
            words.append(lines[index].strip())
            index += 1
        prefix = " " * indent + ("- " if bullet else "")
        output += [prefix + inline(" ".join(words), docs, base), ""]
    # Markdown needs no blank line between two list items, and GitHub shows a list without them more compactly.
    text = "\n".join(output).strip() + "\n"
    return re.sub(r"(?m)^(\s*- .*)\n\n(?=\s*- )", r"\1\n", text)


def release_notes(version: str, docs: Path = DOCS) -> tuple[str, str]:
    """The title and the Markdown notes of a version's GitHub release."""
    title, lines = version_section(version, docs)
    return title, to_markdown(lines, docs, f"{READ_THE_DOCS}/{version}")


def main(argv: list[str] | None = None) -> None:
    """Print the notes or the title of the version given on the command line."""
    parser = argparse.ArgumentParser(description=__doc__.strip().split("\n\n")[0])
    parser.add_argument("version")
    parser.add_argument("--title", action="store_true", help="print the release title instead of the notes")
    parser.add_argument("--docs", type=Path, default=DOCS, help="the docs source folder to read")
    args = parser.parse_args(argv)
    try:
        title, notes = release_notes(args.version, args.docs)
    except ReleaseNotesError as error:
        sys.exit(f"error: {error}")
    sys.stdout.write(f"{title}\n" if args.title else notes)


if __name__ == "__main__":
    main()
