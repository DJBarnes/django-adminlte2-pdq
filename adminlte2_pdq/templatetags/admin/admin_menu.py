"""Django AdminLTE2 Admin Menu"""

# System Imports.
from typing import Any

# Third-Party Imports.
from django import template
from django.template import Context

# Internal Imports.
from adminlte2_pdq.menu import get_default_menu
from adminlte2_pdq.admin_menu import AdminMenu
from adminlte2_pdq.templatetags.sidebar_menu import _default_routes_are_registered
from adminlte2_pdq.app_settings import app_settings


register = template.Library()


@register.inclusion_tag("adminlte2/partials/_main_sidebar/_menu.html", takes_context=True)
def render_admin_menu(context: Context) -> dict[str, Any]:
    """Render out the admin menu"""

    use_menu_group_separator = app_settings.USE_MENU_GROUP_SEPARATOR

    include_main_nav = app_settings.INCLUDE_MAIN_NAV_ON_ADMIN_PAGES

    separator = {
        "text": "",
        "nodes": [],
        "separator": True,
    }

    # Use the "default" menu only when its routes are registered, as the main sidebar does.
    default_menu = get_default_menu() if _default_routes_are_registered() else []

    menu_first = context.get("ADMINLTE2_MENU_FIRST", [])
    menu_main = (
        context.get("ADMINLTE2_MENU", app_settings.MENU if app_settings.MENU is not None else default_menu)
        if include_main_nav
        else []
    )
    menu_admin = AdminMenu.create_menu(context)
    menu_last = context.get("ADMINLTE2_MENU_LAST", [])

    # A new list, so adding to it doesn't change the menu list from the context, which a project may reuse.
    section_list = list(menu_first)
    if use_menu_group_separator and menu_first and (menu_main or menu_admin or menu_last):
        section_list += [separator]

    section_list += menu_main
    if use_menu_group_separator and menu_main and (menu_admin or menu_last):
        section_list += [separator]

    section_list += menu_admin
    if use_menu_group_separator and menu_admin and menu_last:
        section_list += [separator]

    section_list += menu_last

    return {
        "section_list": section_list,
        "user": context["user"],  # render_section needs this
        "request": context["request"],  # render_tree needs this
    }


@register.simple_tag()
def render_admin_tree_icon() -> str:
    """Render the admin tree icon"""
    return AdminMenu.get_admin_icon()


@register.simple_tag(takes_context=True)
def render_app_icon(context: Context) -> str:
    """Render app icon"""
    return AdminMenu.get_app_icon(context["app"]["name"])


@register.simple_tag(takes_context=True)
def render_model_icon(context: Context) -> str:
    """Render model icon"""
    return AdminMenu.get_model_icon(context["model"]["object_name"])
