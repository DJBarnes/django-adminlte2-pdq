"""Django AdminLTE2 Admin Menu"""

# Third-Party Imports.
from django.contrib.admin.sites import site
from django.template import Context

# Internal Imports.
from adminlte2_pdq.app_settings import app_settings
from adminlte2_pdq.menu import MenuNode


# Module Variables.
DEFAULT_ICON_ADMIN = "fa fa-superpowers"
DEFAULT_ICON_APP = "fa fa-circle"
DEFAULT_ICON_MODEL = "fa fa-circle-o"


class _AdminMenu:
    """Admin Menu"""

    def __init__(self) -> None:
        self.admin_header_text = "Administrator"
        self.admin_icon = DEFAULT_ICON_ADMIN
        self.model_icons: dict[str, str] = {}
        self.app_icons: dict[str, str] = {}

    def create_menu(self, context: Context) -> list[MenuNode]:
        """Create menu"""

        app_list: list[MenuNode] = []
        all_admin_perms = []

        request = context["request"]
        if not context.get("available_apps"):
            context["available_apps"] = site.get_app_list(request)

        for app in context["available_apps"]:
            model_nodes: list[MenuNode] = []
            for model in app["models"]:
                if context["user"].is_staff or context["user"].is_superuser:
                    # Initialize to none. If the user has a valid url endpoint they
                    # can access from permissions, the url will get a value.
                    url = None

                    if "add_url" in model:
                        url = model["add_url"]

                    if "change_url" in model:
                        url = model["change_url"]

                    if "admin_url" in model:
                        url = model["admin_url"]

                    # Only add node if user has a url to connect to.
                    if url:
                        model_perms = []

                        for perm, enabled in model["perms"].items():
                            if enabled:
                                lower_model_name = model["object_name"].lower()
                                current_permission = f"{perm}_{lower_model_name}"
                                new_entry = f"{app['app_label']}.{current_permission}"
                                model_perms.append(new_entry)
                                all_admin_perms.append(new_entry)

                        model_name = model["object_name"]
                        model_icon = self.get_model_icon(model_name)

                        # Since admin views are built-in Django views, we have to somewhat conform to expected
                        # default behavior. At least for now, this should mimic default Django Admin behavior.
                        # If any further magic permission handling is added to the package in the future,
                        # This should be updated accordingly or else node logic will break.
                        model_node: MenuNode = {
                            "url": url,
                            "text": model_name,
                            "icon": model_icon,
                            "allow_anonymous_access": False,
                            "login_required": True,
                            "allow_without_permissions": False,
                            "one_of_permissions": model_perms,
                            "permissions": [],
                            "active": request.path.startswith(url),
                        }

                        model_nodes.append(model_node)

            if model_nodes:
                app_name = app["name"]
                app_icon = self.get_app_icon(app_name)
                app_url = app.get("app_url", "#")
                active = request.path.startswith(app_url)

                tree: MenuNode = {
                    "url": app_url,
                    "text": app_name,
                    "icon": app_icon,
                    "active": active,
                    "nodes": model_nodes,
                }

                app_list.append(tree)

        admin_index: list[MenuNode] = [
            {
                "route": "admin:index",
                "text": "Admin Home",
                "icon": self.get_admin_icon(),
                "permissions": [],
                "one_of_permissions": all_admin_perms,
                "active_requires_exact_url_match": True,
            }
        ]

        put_entire_admin_in_tree = app_settings.ADMIN_MENU_IN_TREE

        show_admin_home_link = app_settings.INCLUDE_ADMIN_HOME_LINK

        if show_admin_home_link and app_list:
            full_list = admin_index + app_list
        else:
            full_list = app_list

        if put_entire_admin_in_tree and context["available_apps"]:
            root_nodes: list[MenuNode] = [
                {
                    "text": "Admin",
                    "icon": self.admin_icon,
                    "nodes": full_list,
                },
            ]
        else:
            root_nodes = full_list

        menu: list[MenuNode] = [
            {
                "text": self.admin_header_text,
                "nodes": root_nodes,
            }
        ]

        return menu

    def set_model_icon(self, model_name: str, icon: str) -> None:
        """Set model icon"""
        self.model_icons[model_name] = icon

    def get_model_icon(self, model_name: str) -> str:
        """Get model icon"""
        return self.model_icons.get(model_name, DEFAULT_ICON_MODEL)

    def set_app_icon(self, app_name: str, icon: str) -> None:
        """Set app icon"""
        self.app_icons[app_name] = icon

    def get_app_icon(self, app_name: str) -> str:
        """Get app icon"""
        return self.app_icons.get(app_name, DEFAULT_ICON_APP)

    def set_admin_icon(self, icon: str) -> None:
        """Set admin icon"""
        self.admin_icon = icon

    def get_admin_icon(self) -> str:
        """Get admin icon"""
        return self.admin_icon


# Make the admin menu instance.
AdminMenu = _AdminMenu()
