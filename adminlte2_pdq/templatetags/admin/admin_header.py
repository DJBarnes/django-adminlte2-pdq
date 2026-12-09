"""Django AdminLTE2 Admin Header"""

# System Imports.
from typing import Any

# Third-Party Imports.
from django import template

# Internal Imports.
from adminlte2_pdq.app_settings import app_settings

register = template.Library()


@register.inclusion_tag("admin/partials/_main_header_control_sidebar_button.html")
def show_control_sidebar_button() -> dict[str, Any]:
    """Show control sidebar button"""

    default_dict = {
        "SHOW_RECENT_ACTIVITY_TAB": True,
    }

    control_sidebar_tabs = {
        **default_dict,
        **app_settings.ADMIN_CONTROL_SIDEBAR_TABS,
    }

    number_of_tabs = sum(control_sidebar_tabs.values())

    show_button = number_of_tabs > 0

    return {"show_control_sidebar_button": show_button}
