"""
Command to list the project's views by who can open them.
"""

# System Imports.
from collections.abc import Callable
from typing import Any

# Third-Party Imports.
from django.core.management.base import BaseCommand, CommandParser

# Internal Imports.
from adminlte2_pdq.checks import AUTH_MIDDLEWARE
from adminlte2_pdq.menu import current_policy
from adminlte2_pdq.management.commands._url_table import (
    Table,
    add_column_arguments,
    leading_columns,
    trailing_columns,
)
from adminlte2_pdq.view_access import ACCESS_HEADINGS, ViewAccess, auth_middleware_installed, project_view_access


POLICY_NAMES = {"loose": "loose", "login_required": "login required", "strict": "strict"}


class Command(BaseCommand):
    """Command to list the project's views by who can open them, and why."""

    help = (
        "List the project's views by who can open them under the current settings (anyone, logged-in users, users "
        "with permissions, no one), and why: the decorator or mixin, the policy, and the whitelists."
    )

    def add_arguments(self, parser: CommandParser) -> None:
        """Define arguments to pass into command."""

        parser.add_argument(
            "--access",
            action="append",
            choices=list(ACCESS_HEADINGS),
            help="Only show the views with this access. Can be given more than once.",
        )
        parser.add_argument(
            "--reason",
            help=(
                "Only show the views whose reason contains this text, such as whitelist, login_required, Mixin, or "
                "policy. Not case sensitive."
            ),
        )
        parser.add_argument(
            "--hide-admin-routes",
            default=False,
            action="store_true",
            help="Skip displaying urls created by the admin.",
        )
        add_column_arguments(parser)
        parser.add_argument(
            "--hide-reasons",
            default=False,
            action="store_true",
            help="Skip displaying the reasons each view has its access.",
        )
        parser.add_argument(
            "--show-permissions",
            default=False,
            action="store_true",
            help="Display the permissions each view requires.",
        )

    def handle(self, *args: Any, **options: Any) -> None:
        """Entry point of command logic."""

        if not auth_middleware_installed():
            self.stdout.write(
                self.style.WARNING(
                    f"{AUTH_MIDDLEWARE} isn't in the MIDDLEWARE setting, so the policies and whitelists don't apply. "
                    "showviews lists the views as the middleware would handle them, so there is nothing to show."
                )
            )
            return

        # The columns to show: (heading, value function of a ViewAccess). The URL columns take the view's URL.
        columns: list[tuple[str, Callable[[ViewAccess], str]]] = [
            (heading, lambda view, value=value: value(view.url)) for heading, value in leading_columns(options)
        ]
        if not options["hide_reasons"]:
            columns.append(("Reason", lambda view: ", ".join(view.reasons)))
        if options["show_permissions"]:
            columns.append(("Permissions", lambda view: view.permissions))
        columns += [
            (heading, lambda view, value=value: value(view.url)) for heading, value in trailing_columns(options)
        ]

        # The views to show, by access.
        sections = {access: [] for access in ACCESS_HEADINGS}
        reason_filter = (options["reason"] or "").lower()
        for view in project_view_access():
            if options["access"] and view.access not in options["access"]:
                continue
            if reason_filter and reason_filter not in ", ".join(view.reasons).lower():
                continue
            if options["hide_admin_routes"] and view.url.match.app_name == "admin":
                continue
            sections[view.access].append([str(value(view)) for _heading, value in columns])

        # One table for all sections, so the sections line up.
        table = Table([heading for heading, _value in columns], [row for rows in sections.values() for row in rows])
        separator_str = table.separator

        self.stdout.write()
        self.stdout.write(
            f"The project's views by who can open them, under the {POLICY_NAMES[current_policy()]} policy and the "
            "whitelists. The reasons are the view's decorator or mixin, the policy, and the whitelists that apply.\n"
            "To change who can open a view, change its decorator or mixin, or its whitelist entries. AuthMiddleware "
            "subclasses' login_required_hook() and permission_required_hook() aren't included.\n"
            "For a full list of URLs, use the `manage.py showroutes` command."
        )
        self.stdout.write()

        # Display header separators.
        self.stdout.write(self.style.SUCCESS(separator_str))
        self.stdout.write(self.style.SUCCESS(table.heading_row()))
        self.stdout.write(self.style.SUCCESS(separator_str))

        for access, heading in ACCESS_HEADINGS.items():
            rows = sections[access]

            # Skip the sections without views.
            if not rows:
                continue

            # Output separator indicating which access is displaying.
            section_str = f"===== {len(rows)} Views - {heading} =".ljust(len(separator_str), "=")
            self.stdout.write(self.style.WARNING(separator_str))
            self.stdout.write(self.style.WARNING(section_str))
            self.stdout.write(self.style.WARNING(separator_str))

            for row in rows:
                self.stdout.write(table.row(row))

        # Display footer separators.
        self.stdout.write(self.style.SUCCESS(separator_str))
