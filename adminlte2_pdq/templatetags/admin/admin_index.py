"""Django AdminLTE2 Admin Index"""

# System Imports.
from typing import Any

# Third-Party Imports.
from django import template
from django.template import Context

# Internal Imports.
from adminlte2_pdq.app_settings import app_settings

register = template.Library()


@register.inclusion_tag("admin/partials/_index_app_display.html", takes_context=True)
def index_app_display(context: Context) -> dict[str, Any]:
    """Index app display"""

    use_app_list = app_settings.ADMIN_INDEX_USE_APP_LIST

    if use_app_list:
        partial = "admin/partials/_index_list.html"
    else:
        partial = "admin/partials/_index_box.html"

    return {
        "admin_index_partial": partial,
        "app": context.get("app"),
        "model": context.get("model"),
    }
