"""
Command to list all URL routes in project.
"""

# System Imports.
from typing import Any

# Third-Party Imports.
from django.core.management.base import BaseCommand, CommandParser

# Internal Imports.
from adminlte2_pdq.management.commands._url_table import (
    Table,
    add_column_arguments,
    leading_columns,
    trailing_columns,
)
from adminlte2_pdq.view_access import view_urls


class Command(BaseCommand):
    """Command to list out all URL routes."""

    help = "List out all URL routes and their names"

    def add_arguments(self, parser: CommandParser) -> None:
        """Define arguments to pass into command."""

        parser.add_argument(
            "--hide-admin-routes", default=False, action="store_true", help="Skip displaying urls created by the admin."
        )
        add_column_arguments(parser)

    def handle(self, *args: Any, **options: Any) -> None:
        """Entry point of command logic."""

        # The columns to show: (heading, value function of a ViewURL).
        columns = leading_columns(options) + trailing_columns(options)

        # Every URL of the project, as the adminlte2_pdq.W001 system check and showviews walk them, with its app name,
        # which starts a new group of rows when it changes.
        urls = [url for url in view_urls() if not (options["hide_admin_routes"] and url.match.app_name == "admin")]
        rows = [(url.match.app_name, [str(value(url)) for _heading, value in columns]) for url in urls]
        table = Table([heading for heading, _value in columns], [cells for _app_name, cells in rows])

        # Display header separators.
        self.stdout.write(self.style.SUCCESS(table.separator))
        self.stdout.write(self.style.SUCCESS(table.heading_row()))
        self.stdout.write(self.style.SUCCESS(table.separator))

        # Display the URLs, with a separator between apps.
        current_app_name = None
        for app_name, cells in rows:
            if current_app_name is not None and app_name != current_app_name:
                self.stdout.write(self.style.WARNING(table.separator))
            current_app_name = app_name
            self.stdout.write(table.row(cells))

        # Display footer separators.
        self.stdout.write(self.style.SUCCESS(table.separator))
