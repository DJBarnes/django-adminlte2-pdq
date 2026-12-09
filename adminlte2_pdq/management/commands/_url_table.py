"""
The URL columns and plain text table that the showroutes and showviews commands share.

Django doesn't load modules whose names start with an underscore as commands.
"""

# System Imports.
from collections.abc import Callable, Sequence
from typing import Any

# Third-Party Imports.
from django.core.management.base import CommandError, CommandParser

# Internal Imports.
from adminlte2_pdq.view_access import ViewURL


# A column: its heading, and the function that gives its value for a URL.
Column = tuple[str, Callable[[ViewURL], str]]


def add_column_arguments(parser: CommandParser) -> None:
    """Add the options for the URL columns that both commands show."""

    parser.add_argument(
        "--hide-app-names",
        default=False,
        action="store_true",
        help="Skip displaying app name at far left side.",
    )
    parser.add_argument(
        "--hide-url-patterns",
        default=False,
        action="store_true",
        help="Skip displaying the url pattern of each route. Can't be used with --hide-url-names.",
    )
    parser.add_argument(
        "--hide-url-names",
        default=False,
        action="store_true",
        help='Skip displaying url "endpoint name" values for each route. Can\'t be used with --hide-url-patterns.',
    )
    parser.add_argument(
        "--show-lookup-strings",
        default=False,
        action="store_true",
        help='Display "lookup strings" values for each route.',
    )
    parser.add_argument(
        "--show-default-args",
        default=False,
        action="store_true",
        help='Display "default route" args for each route.',
    )


def leading_columns(options: dict[str, Any]) -> list[Column]:
    """The columns that identify each URL, as (heading, value function of a ViewURL), in the order shown."""
    if options["hide_url_patterns"] and options["hide_url_names"]:
        raise CommandError(
            "--hide-url-patterns and --hide-url-names can't be used together: no column would say "
            "which URL each row is."
        )

    columns: list[Column] = []
    if not options["hide_app_names"]:
        columns.append(("App Name", lambda url: url.match.app_name))
    if not options["hide_url_patterns"]:
        # The site root's pattern is empty. Other patterns are shown as they are, with or without a slash.
        columns.append(("Url Pattern", lambda url: url.route or "/"))
    if not options["hide_url_names"]:
        # The URL's name, with the namespaces of the include() calls it's in, as reverse() takes it.
        columns.append(("Url Endpoint Name", lambda url: url.match.view_name if url.match.url_name else "None"))
    return columns


def trailing_columns(options: dict[str, Any]) -> list[Column]:
    """The optional columns about each URL's view, as (heading, value function of a ViewURL), in the order shown."""
    columns: list[Column] = []
    if options["show_lookup_strings"]:
        columns.append(("Lookup String", lambda url: str(url.pattern.lookup_str)))
    if options["show_default_args"]:
        columns.append(("Default Args", lambda url: str(url.pattern.default_args)))
    return columns


class Table:
    """A plain text table with the given headings, sized to fit its rows."""

    def __init__(self, headings: Sequence[str], rows: Sequence[Sequence[str]]) -> None:
        self.headings = headings
        self.widths = [len(heading) for heading in headings]
        for row in rows:
            self.widths = [max(width, len(cell)) for width, cell in zip(self.widths, row, strict=True)]
        self.separator = "+-" + "-+-".join("-" * width for width in self.widths) + "-+"

    def row(self, cells: Sequence[str]) -> str:
        """A row of the table, each cell padded to its column's width."""
        return "| " + " | ".join(cell.ljust(width) for cell, width in zip(cells, self.widths, strict=True)) + " |"

    def heading_row(self) -> str:
        """The row of column headings."""
        return self.row(self.headings)
