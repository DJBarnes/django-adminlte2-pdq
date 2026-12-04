"""
Django AdminLTE2 Sidebar Template Tags

Template tags and logic for rendering sidebar menu
"""

# Third-Party Imports.
from django import template
from django.contrib.auth.decorators import login_required as django_login_required
from django.contrib.auth.decorators import permission_required as django_permission_required
from django.contrib.auth.decorators import user_passes_test as django_user_passes_test
from django.contrib.auth.mixins import AccessMixin
from django.core.exceptions import ImproperlyConfigured
from django.http import Http404
from django.urls import resolve, reverse, NoReverseMatch
from django.utils.module_loading import import_string

# Internal Imports.
from adminlte2_pdq.app_settings import app_settings
from adminlte2_pdq.menu import ACCESS_SAMPLE_PAGES, get_default_menu
from adminlte2_pdq.admin_menu import AdminMenu


# Template tag registration.
register = template.Library()


NODE_KEY_ERROR_MESSAGE = (
    "The route key must be provided for the node."
    " If you do not have a valid route yet you can use '#' as a placeholder."
    " If you have Whitelisting turned on, be sure to"
    " add an entry for '#' to the whitelist."
    " Missing key was: {key_error}"
)
NODE_REVERSE_ERROR_MESSAGE = (
    "The node with the route '{route}' is not a valid route."
    " If you do not have a valid route yet you can use '#' as a placeholder."
    " If you have Whitelisting turned on, be sure to"
    " add an entry for '#' to the whitelist."
    " Exception Message: {reverse_error}"
)


# region Render Functions


@register.inclusion_tag("adminlte2/partials/_main_sidebar/_menu.html", takes_context=True)
def render_menu(context):
    """Render out the sidebar menu.

    A menu is the entire menu on the sidebar.
    """

    # Get customization settings to determine how to render sidebar.
    use_menu_group_separator = bool(app_settings.USE_MENU_GROUP_SEPARATOR)
    include_admin_nav = bool(app_settings.INCLUDE_ADMIN_NAV_ON_MAIN_PAGES)

    # Create a basic "separator" node.
    separator = {
        "text": "",
        "nodes": [],
        "separator": True,
    }

    # Determine if we should use the "default" menu. Based on project route registration.
    default_menu = get_default_menu() if _default_routes_are_registered() else []

    # Determine the actual menus to use, based on provided context.
    menu_first = context.get("ADMINLTE2_MENU_FIRST", [])
    menu_main = context.get(
        "ADMINLTE2_MENU",
        app_settings.MENU if app_settings.MENU is not None else default_menu,
    )
    menu_admin = AdminMenu.create_menu(context) if include_admin_nav else []
    menu_last = context.get("ADMINLTE2_MENU_LAST", [])

    # Generate our menu, using the above values.
    section_list = []

    # Handle for "first" menu section.
    section_list += menu_first
    if use_menu_group_separator and menu_first and (menu_main or menu_admin or menu_last):
        section_list += [separator]

    # Handle for "main"/"standard" menu section.
    section_list += menu_main
    if use_menu_group_separator and menu_main and (menu_admin or menu_last):
        section_list += [separator]

    # Handle for "admin" menu section.
    section_list += menu_admin
    if use_menu_group_separator and menu_admin and menu_last:
        section_list += [separator]

    # Handle for "last" menu section.
    section_list += menu_last

    # Return our generated values.
    return {
        "section_list": section_list,
        "user": context["user"],  # render_section needs this
        "request": context["request"],  # render_tree needs this
    }


@register.inclusion_tag("adminlte2/partials/_main_sidebar/_menu_section.html", takes_context=True)
def render_section(context, section):
    """Render out an entire sidebar section.

    A section is a grouping of items within the menu.
    """

    # Get our set of nodes.
    nodes = section.get("nodes")

    # Check that the user can see at least one node in the section.
    allowed = check_for_one_permission_in_node_list(context["user"], nodes)

    return {
        "section": section,
        "allowed": allowed,
        "user": context["user"],  # render_tree needs this
        "request": context["request"],  # render_tree needs this
    }


@register.inclusion_tag("adminlte2/partials/_main_sidebar/_menu_tree.html", takes_context=True)
def render_tree(context, node):
    """Render out a menu tree.

    A tree is an optional, expandable item with nodes within it.

    The tree's root and the links inside it are checked separately, so the user only sees links they can open:
     * Root and at least one link allowed: the tree, with its root as a link.
     * Only links allowed: the tree, with its root only expanding and collapsing it.
     * Only the root allowed: the root as a plain link, without the tree.
     * Neither allowed: nothing.
    """

    # Process variables.
    ensure_node_has_url_property(node, required=False)
    nodes = node.get("nodes")
    set_anchor_link_access_urls(node, nodes)
    allowed = check_for_one_permission_in_node_list(context["user"], nodes)
    root_allowed = is_allowed_tree_root(context["user"], node)

    # Determine if root has an icon.
    if not node.get("icon"):
        node["icon"] = "not-found"

    # Get url for each inner node.
    for inner_node in node["nodes"]:
        # Nested trees may omit a route, the same as top-level trees. Links must have one.
        ensure_node_has_url_property(inner_node, required=not inner_node.get("nodes"))

    # Determine "active" state. This controls what on the menu is highlighted, and which trees start expanded.
    # A tree is active when its own root links to the current page, or when a node at any depth inside it does.
    # Both checks use the same rule, so a tree is never highlighted without being expanded, or the other way around.
    node["active"] = bool(
        _determine_node_active_status(node, context["request"])
        or check_for_node_that_matches_request_path(context["request"], nodes)
    )

    # Without any link inside it to show, a tree whose root the user can open is rendered as a plain link.
    link = None
    if root_allowed and not allowed:
        link = _get_tree_root_node(node)
        link["title"] = link.get("text") or ""
        link["active"] = _determine_node_active_status(node, context["request"])

    # Return parsed values for node.
    return {
        "node": node,
        "allowed": allowed,
        "root_allowed": root_allowed,
        "link": link,
        "user": context["user"],
        "request": context["request"],
    }


@register.inclusion_tag("adminlte2/partials/_main_sidebar/_menu_nodes.html", takes_context=True)
def render_nodes(context, nodes):
    """Render out a list of nodes.

    A node is an individual clickable item within the menu.
    """
    return {
        "nodes": nodes,
        "user": context["user"],  # render_tree needs this
        "request": context["request"],  # render_tree needs this
    }


@register.inclusion_tag("adminlte2/partials/_main_sidebar/_menu_link.html", takes_context=True)
def render_link(context, node):
    """Render out a menu link.

    A menu link is the clickable link within a given node.
    """
    default = {
        "class": "",
        "attributes": {},
    }

    default.update(node)
    node = default

    ensure_node_has_url_property(node)

    allowed = is_allowed_node(context["user"], node)

    text = node.get("text") or ""
    title = text
    hook = node.get("hook")  # 'path.to.function' that will return text
    if hook:
        # NOTE: hook should return 'text' or a tuple ('text', 'title text')
        hook_args = node.get("hook_args", [])
        hook_kwargs = node.get("hook_kwargs", {})
        text_func = import_string(hook)
        text = title = text_func(*hook_args, context=context, **hook_kwargs)
        try:
            text, title = text
        except ValueError:
            pass  # A tuple wasn't returned, assume just text

    node["text"] = text
    node["title"] = title

    if not node.get("icon"):
        node["icon"] = ""

    node["active"] = _determine_node_active_status(node, context["request"])

    return {
        "node": node,
        "allowed": allowed,
        "request": context["request"],
    }


# endregion Render Functions


# region Permission Handling Functions


def _probe_view(request):  # noqa: ARG001
    """A view for finding the code of Django's login check wrappers (see _DJANGO_LOGIN_CHECK_CODE)."""


async def _probe_async_view(request):  # noqa: ARG001
    """An async view for finding the code of Django's async login check wrapper (Django 5.0 and later)."""


# The code of the functions Django's user_passes_test returns, which login_required and permission_required use: the
# decorator, and the wrapper it puts around a view (an async one too, on Django 5.0 and later). Every view the
# decorator wraps shares the wrapper's code, while functools.wraps gives each wrapper its view's name.
_probe_decorator = django_user_passes_test(bool)
_DJANGO_LOGIN_CHECK_CODE = {
    _probe_decorator.__code__,
    _probe_decorator(_probe_view).__code__,
    _probe_decorator(_probe_async_view).__code__,
}
# Django's decorators themselves, which method_decorator keeps for a class's dispatch.
_DJANGO_LOGIN_DECORATORS = {django_login_required, django_permission_required}


def _is_django_login_check(func):
    """Whether the function is Django's login check: login_required, permission_required, user_passes_test's
    decorator, or the wrapper it puts around a view."""
    if hasattr(func, "login_url") and hasattr(func, "redirect_field_name"):
        # Django 5.0 and later also leave these on the wrapper.
        return True
    return func in _DJANGO_LOGIN_DECORATORS or getattr(func, "__code__", None) in _DJANGO_LOGIN_CHECK_CODE


def view_checks_login_itself(view_func, view_class=None):
    """Whether Django's own login_required, permission_required, or user_passes_test decorator, or one of Django's
    access mixins, protects the view. They send logged-out users to the login page, whatever the policy and the
    whitelists say. The decorators are found among the view's wrappers (see view_wrappers).
    """
    if view_class is not None:
        if issubclass(view_class, AccessMixin):
            return True
        view_func = getattr(view_class, "dispatch", None)
    return any(_is_django_login_check(func) for func in view_wrappers(view_func))


def view_wrappers(view_func):
    """Yield the view function and the functions it wraps: through __wrapped__, which functools.wraps sets, and
    through the closures, where method_decorator keeps the decorators on a class's dispatch, a few levels deep."""
    to_check = [(view_func, 0)]
    checked = set()
    while to_check:
        func, depth = to_check.pop()
        if func is None or id(func) in checked or depth > 5:
            continue
        checked.add(id(func))
        yield func
        to_check.append((getattr(func, "__wrapped__", None), depth + 1))
        for cell in getattr(func, "__closure__", None) or ():
            try:
                contents = cell.cell_contents
            except ValueError:
                # An empty cell, for a variable that isn't set yet.
                continue
            for item in contents if isinstance(contents, (list, tuple)) else (contents,):
                if callable(item) and not isinstance(item, type):
                    to_check.append((item, depth + 1))


def get_permissions_from_view(view):
    """Get the permission/access data from a view.

    A view without the package's decorators or mixins, but with Django's own login check (see
    view_checks_login_itself), requires login, and "checks_login_itself" is True.
    """

    view_data = {}
    view_class = getattr(view.func, "view_class", None)

    # Get extra AdminLtePdq data, if available.
    if view_class:
        # Is class-based view.

        # Get AdminLte class data dict.
        admin_pdq_data = getattr(view_class, "admin_pdq_data", {})

        permission_required_one_value = getattr(view_class, "permission_required_one", None)
        permission_required_value = getattr(view_class, "permission_required", None)

    else:
        # Is function-based view. Get AdminLte function data dict.
        admin_pdq_data = getattr(view.func, "admin_pdq_data", {})

        permission_required_one_value = getattr(view.func, "permission_required_one", None)
        permission_required_value = getattr(view.func, "permission_required", None)

    view_data["decorator_name"] = admin_pdq_data.get("decorator_name", "")
    view_data["allow_anonymous_access"] = admin_pdq_data.get("allow_anonymous_access", None)
    view_data["login_required"] = admin_pdq_data.get("login_required", None)
    view_data["allow_without_permissions"] = admin_pdq_data.get("allow_without_permissions", None)
    view_data["one_of_permissions"] = permission_required_one_value
    view_data["full_permissions"] = permission_required_value
    view_data["checks_login_itself"] = not admin_pdq_data and view_checks_login_itself(view.func, view_class)
    if view_data["checks_login_itself"]:
        view_data["login_required"] = True

    return view_data


def get_permissions_from_node(node):
    """Gets the permission/access data for provided node.

    If values are defined on the node itself, then those values take priority over all else.

    If node is missing one or more values, then logic falls back to the view, if the values are
    defined there as per the associated decorators/mixins.

    If the view also is missing one or more values, then logic falls back to expected default
    behavior as per project settings. Mostly those defined by STRICT mode and LOGIN_REQUIRED mode.

    Returns the allow_* settings and login_required as booleans, and the permissions as lists.
    """

    err_str__anonymous_and_login_required = "Cannot allow_anonymous_access and have login_required at the same time."
    err_str__without_perms_and_perms_required = (
        "Cannot allow_without_perms and have permissions required at the same time."
    )
    err_str__anonymous_permissions = (
        "Cannot allow_anonymous_access while having permission requirements at the same time."
    )

    # Get permissions and login_required defined directly on the node.
    node_allow_anonymous_access = node.get("allow_anonymous_access", None)
    node_login_required = node.get("login_required", None)
    node_allow_without_permissions = node.get("allow_without_permissions", None)
    node_one_of_permissions = node.get("one_of_permissions", None)
    node_full_permissions = node.get("permissions", None)

    # If any of these are strings, set as iterables.
    if isinstance(node_one_of_permissions, str):
        node_one_of_permissions = (node_one_of_permissions,)
    if isinstance(node_full_permissions, str):
        node_full_permissions = (node_full_permissions,)

    # Raise errors for configurations that don't make sense for node level.
    # Note: one_of_permission and full_permissions can be set at the same time.
    #   In which case they overlap. So requires all of one permission set, plus at least one of a second set.
    if node_allow_anonymous_access and node_login_required:
        # Setting conflicting login_required states.
        raise ImproperlyConfigured(err_str__anonymous_and_login_required)
    if (
        # So black doesn't one-line this.
        node_allow_without_permissions and (node_one_of_permissions or node_full_permissions)
    ):
        # Setting conflicting permission states.
        raise ImproperlyConfigured(err_str__without_perms_and_perms_required)
    if (
        # So black doesn't one-line this.
        node_allow_anonymous_access and (node_one_of_permissions or node_full_permissions)
    ):
        # Can't have anonymous and permission requirements.
        raise ImproperlyConfigured(err_str__anonymous_permissions)

    # Skip checking if all values are set.
    # Required as a work-around for default Django behavior, when rendering
    # an admin page link. If additional permission values are added, they MUST
    # also be added here and then defined on the default node in admin_menu.py.
    if (
        node_allow_anonymous_access is not None
        and node_login_required is not None
        and node_allow_without_permissions is not None
        and node_one_of_permissions is not None
        and node_full_permissions is not None
    ):
        return {
            "allow_anonymous_access": node_allow_anonymous_access,
            "login_required": node_login_required,
            "allow_without_permissions": node_allow_without_permissions,
            "one_of_permissions": node_one_of_permissions,
            "full_permissions": node_full_permissions,
            # Special case for handling a view in STRICT POLICY WHITELIST but the node says permission is required.
            "node_requires_permissions": (bool(node_one_of_permissions) or bool(node_full_permissions)),
            "view_checks_login": False,
        }

    # Default our values to None.
    view_allow_anonymous_access = None
    view_login_required = None
    view_allow_without_permissions = None
    view_one_of_permissions = None
    view_full_permissions = None
    view_checks_login = False

    # Get the view from the node.
    view = get_view_from_node(node)

    # If there is a view, use it to get the view permissions and login_required.
    if view:
        view_data = get_permissions_from_view(view)
        view_allow_anonymous_access = view_data["allow_anonymous_access"]
        view_login_required = view_data["login_required"]
        view_allow_without_permissions = view_data["allow_without_permissions"]
        view_one_of_permissions = view_data["one_of_permissions"]
        view_full_permissions = view_data["full_permissions"]
        view_checks_login = view_data.get("checks_login_itself", False)

        # If any of these are strings, set as iterables.
        if isinstance(view_one_of_permissions, str):
            view_one_of_permissions = (view_one_of_permissions,)
        if isinstance(view_full_permissions, str):
            view_full_permissions = (view_full_permissions,)

    # Raise errors for configurations that don't make sense for view level.
    # Should handle effectively the same as above node error checks. Just at the view level.
    if view_allow_anonymous_access and view_login_required:
        # Setting conflicting login_required states.
        raise ImproperlyConfigured(err_str__anonymous_and_login_required)
    if (
        # So black doesn't one-line this.
        view_allow_without_permissions and (view_one_of_permissions or view_full_permissions)
    ):
        # Setting conflicting permission states.
        raise ImproperlyConfigured(err_str__without_perms_and_perms_required)
    if (
        # So black doesn't one-line this.
        view_allow_anonymous_access and (view_one_of_permissions or view_full_permissions)
    ):
        # Can't have anonymous and permission requirements.
        raise ImproperlyConfigured(err_str__anonymous_permissions)

    # NOTE 1: Order matters for below values.
    #   For all of them, a node value takes precedence, if provided.
    #   If no node value is provided, the view value is used.
    #   Fall back to global default/setting value, if neither of those are set.
    #
    # Note 2: If we made it this far, then it should be impossible for node or
    #   view values to overlap in ways that conflict.
    #   Aka, below logic should be able to pretty comfortably make some
    #   assumptions to help guide permission logic.

    # Check if node allows anonymous.
    allow_anonymous_access = node_allow_anonymous_access
    if allow_anonymous_access is None and not bool(node_login_required):
        # Fall back to view value, as long as node login_required is not also set.
        allow_anonymous_access = view_allow_anonymous_access

    # Check if node requires login.
    login_required = node_login_required
    if login_required is None and not bool(node_allow_anonymous_access):
        # Fall back to view value, as long as node allow_anonymous_access is not also set.
        login_required = view_login_required
    if login_required is None and not bool(node_allow_anonymous_access):
        # Fall back to settings values, as long as node allow_anonymous_access is not also set.
        # If either of these are set, then login should be required.
        login_required = app_settings.strict_policy or app_settings.login_required

    # Check if node allows without permissions.
    allow_without_permissions = node_allow_without_permissions
    if allow_without_permissions is None and not (bool(node_one_of_permissions) or bool(node_full_permissions)):
        # Fall back to view value, as long as node permissions are not set.
        allow_without_permissions = view_allow_without_permissions

    # Check if node requires one of permissions.
    one_of_permissions = node_one_of_permissions
    if one_of_permissions is None and not bool(node_allow_without_permissions):
        # Fall back to view value, as long as node allow_without_permissions is not set.
        one_of_permissions = view_one_of_permissions or []

    # Check if node requires full permissions.
    full_permissions = node_full_permissions
    if full_permissions is None and not bool(node_allow_without_permissions):
        # Fall back to view value, as long as node allow_without_permissions is not set.
        full_permissions = view_full_permissions or []

    # Return calculated values.
    return {
        "allow_anonymous_access": bool(allow_anonymous_access),
        "login_required": bool(login_required),
        "allow_without_permissions": bool(allow_without_permissions),
        "one_of_permissions": list(one_of_permissions or []),
        "full_permissions": list(full_permissions or []),
        # Special case for handling a view in STRICT POLICY WHITELIST but the node says permission is required.
        "node_requires_permissions": (bool(node_one_of_permissions) or bool(node_full_permissions)),
        # The view sends logged-out users to the login page itself, unless the node says otherwise.
        "view_checks_login": (
            view_checks_login and node_login_required is None and node_allow_anonymous_access is None
        ),
    }


def is_allowed_node(user, node):
    """Checks if a node is valid for rendering to current user.

    A node is valid for rendering if the user has permissions needed as specified by the
    node, view, or general project settings.

    Values to check against are generally determined by the get_permissions_from_node function.
    If conflicting values are provided, the most strict interpretation is used.
    """

    # Always allow superuser.
    if user.is_superuser:
        return True

    # Start allowed as the opposite of the authentication policy.
    # If we are in LOGIN REQUIRED, should start as failing login checks.
    # If we are in STRICT, should start as failing permission checks.
    passes_login_check = not app_settings.login_required
    passes_permission_check = not app_settings.strict_policy

    # Get the permission/access values from the node or node's view.
    return_data = get_permissions_from_node(node)

    allow_anonymous_access = return_data["allow_anonymous_access"]
    login_required = return_data["login_required"]
    allow_without_permissions = return_data["allow_without_permissions"]
    one_of_permissions = return_data["one_of_permissions"]
    full_permissions = return_data["full_permissions"]
    # Special case for handling a view in STRICT POLICY WHITELIST but the node says permission is required.
    node_requires_permissions = return_data["node_requires_permissions"]

    # If node allows anonymous, then anyone can access, regardless of any other settings.
    if allow_anonymous_access:
        passes_login_check = True
        passes_permission_check = True

    # If the node requires being logged in, or the login required middleware is active.
    elif login_required or app_settings.login_required:
        # Some iteration of login is required.
        # Verify user is authenticated or the route for the node is whitelisted in the login exempt whitelist.
        passes_login_check = user.is_authenticated or check_for_login_whitelisted_node(node)

    # If node allows without permissions, then all users pass permission checks.
    if allow_without_permissions:
        passes_permission_check = True

    # Check if view is in permission whitelist, so long as node doesn't specify permissions required.
    elif not node_requires_permissions and check_for_strict_whitelisted_node(node):
        passes_permission_check = True

    # Otherwise if any permission values exist, user needs to pass a permission check.
    elif one_of_permissions or full_permissions:
        # Default to not passing checks and not requiring both.
        passes_one_check = False
        passes_all_check = False

        # If both types of permissions are set, then passing both is required to show the node.
        requires_both_to_pass = bool(one_of_permissions) and bool(full_permissions)

        # Check if one permission required.
        if one_of_permissions:
            passes_one_check = check_for_one_permission(user, one_of_permissions)

        # Check if all permissions required.
        if full_permissions:
            passes_all_check = check_for_all_permissions(user, full_permissions)

        # Figure out if both passed and if at least one passed.
        both_passed = passes_one_check and passes_all_check
        one_passed = passes_one_check or passes_all_check

        # Final result is the combination of passing both if both are required.
        # Otherwise, only passing one is required so we can just check that.
        passes_permission_check = both_passed if requires_both_to_pass else one_passed

    # A view with Django's own login check sends logged-out users to the login page, even when a whitelist lets them
    # past the package's checks.
    if return_data["view_checks_login"] and not user.is_authenticated:
        passes_login_check = False

    # Return True if passes both types of checks. False otherwise.
    return passes_login_check and passes_permission_check


def check_for_one_permission(user, permissions):
    """
    Check to see if the passed user has at least one of the permissions
    that are listed in the passed permissions.

    If the user does not have one of them, return False.
    If the passed permission list is empty, return False.
    Even though empty permission lists return false here, they are checked
    with the whitelist methods in the is_allowed_node method.
    Unless you know what you are doing, consider using is_allowed_node
    for true permission checking on a node.
    """

    # Superusers get all permissions
    if user.is_superuser:
        return True

    allowed = False

    # Compare the user's perms against the passed in permissions, ensuring the user at least one of them.
    # We only run this check if any permissions were passed at all.
    if permissions:
        for permission in permissions:
            if user.has_perm(permission):
                allowed = True
                break

    return allowed


def check_for_all_permissions(user, permissions):
    """
    Check to see if the passed user has all of the permissions
    that are listed in the passed permissions.

    If the user does not have all of them, return False.
    If the passed permission list is empty, return False.
    Even though empty permission lists return false here, they are checked
    with the whitelist methods in the is_allowed_node method.
    Unless you know what you are doing, consider using is_allowed_node
    for true permission checking on a node.
    """

    # Superusers get all permissions
    if user.is_superuser:
        return True

    allowed = False

    # Compare the user's perms against the passed in permissions, ensuring the user has all of them.
    # We only run this check if any permissions were passed at all.
    if permissions:
        allowed = True
        if not user.has_perms(permissions):
            allowed = False

    return allowed


def check_for_one_permission_in_node_list(user, nodes):
    """Check user has one permission in the entire node list"""

    # Superusers get all permissions, and thus get full access.
    if user.is_superuser:
        return True

    allowed = False

    if nodes:
        # Handle for each node in our set of nodes.
        for node in nodes:
            # Check children of this node, if any.
            child_nodes = node.get("nodes")
            if child_nodes:
                # Found a nested tree. The user can open a link in it when they can open its root, which is shown as a
                # link even when nothing inside it is, or a link inside it. Recursively check.
                # Anchor links in a nested tree are checked against that tree's page, the same as in render_tree.
                set_anchor_link_access_urls(node, child_nodes)
                child_allowed = is_allowed_tree_root(user, node) or check_for_one_permission_in_node_list(
                    user, child_nodes
                )
                if child_allowed:
                    allowed = True
                    break

            else:
                # No children found. Check properties of current node.
                # If user has at least one permission set on this node, then we return true.
                check_result = is_allowed_node(user, node)

                # If we found even one permission, then no further handling required.
                if check_result:
                    allowed = True
                    break

    return allowed


def _get_tree_root_node(tree):
    """Get the tree's root as a link node: the tree's keys without its nodes, and a "#" route if it has none."""
    root = {key: value for key, value in tree.items() if key != "nodes"}
    root.setdefault("route", "#")
    return root


def is_allowed_tree_root(user, tree):
    """Check if the tree's root is a link that the user can open.

    The root is checked the same way as any other link: the permissions of the view it points to, or the tree's own
    permission keys, and the whitelists. A root that isn't a link (no route or url) is never allowed.
    """

    # Get url to check against. Trees may omit a route.
    ensure_node_has_url_property(tree, required=False)
    if not tree["url"] or tree["url"] == "#":
        return False

    return is_allowed_node(user, _get_tree_root_node(tree))


def check_for_login_whitelisted_node(node):
    """Check to see if the node is in the login whitelist, or the fuzzy login whitelist."""
    return _is_whitelisted_node(node, app_settings.login_exempt_whitelist, app_settings.LOGIN_EXEMPT_FUZZY_WHITELIST)


def check_for_strict_whitelisted_node(node):
    """Check to see if the node is in the permission whitelist, or the fuzzy permission whitelist."""
    return _is_whitelisted_node(node, app_settings.strict_policy_whitelist, app_settings.STRICT_POLICY_FUZZY_WHITELIST)


def _is_whitelisted_node(node, whitelist, fuzzy_whitelist):
    """Check the node against a whitelist the same way the middleware checks a request.

    The node is whitelisted if its route is in the whitelist, its path or url name is in the whitelist,
    or its path starts with an entry in the fuzzy whitelist.
    """
    if node.get("route") in whitelist:
        return True

    path = _get_node_path(node)
    if not path:
        return False

    try:
        resolver = resolve(path)
        url_names = (resolver.url_name, resolver.view_name)
    except Http404:
        url_names = ()

    return (
        path in whitelist
        or any(url_name and url_name in whitelist for url_name in url_names)
        or any(path.startswith(entry) for entry in fuzzy_whitelist)
    )


def _get_node_path(node):
    """Get the path of the node's url on this site. None for placeholder and external urls."""
    # An anchor link in a tree is checked against the tree's page (see set_anchor_link_access_urls).
    url = node.get("access_url") or node.get("url")
    if url is None:
        route = node.get("route", "#")
        if route == "#":
            return None
        try:
            url = reverse(route, args=node.get("route_args", []), kwargs=node.get("route_kwargs", {}))
        except NoReverseMatch:
            return None

    path = url.split("#")[0]
    return path if path.startswith("/") else None


def is_anchor_url(url):
    """Determine if a url is only an anchor on the current page, such as "#section-a". The "#" placeholder isn't."""
    return bool(url) and url.startswith("#") and url != "#"


def set_anchor_link_access_urls(tree, nodes):
    """Check the tree's anchor links against the page that the tree links to.

    An anchor link (a "#" route with a url such as "#section-a") points inside a page, but has no view of its own to
    take permissions from. In a tree whose root links to a page, it points inside that page. So for access checks, it
    is treated as that anchor on the tree's page ("/my-page/#section-a"), and its node is shown to the users who can
    see a link to that page. The link itself still points to "#section-a".

    Sets "access_url" on each of the tree's direct anchor links. Anchor links in a tree without a page of its own are
    left as they are.
    """

    # Get the path of the page that the tree links to, if any.
    tree_path = _get_node_path(tree)
    if not tree_path:
        return

    # Handle for each direct node in the tree. Nested trees handle their own anchor links.
    for node in nodes or []:
        if node.get("route") == "#" and is_anchor_url(node.get("url")):
            node["access_url"] = tree_path + node["url"]


# endregion Permission Handling Functions


def get_view_from_node(node):
    """Get the view from the node"""

    view = None
    try:
        # Attempt to parse route value, if possible.
        route = node["route"]
        # Get route args/kwargs, if present.
        route_args = node.get("route_args", [])
        route_kwargs = node.get("route_kwargs", {})
        # Get url value, if present.
        # An anchor link in a tree is checked against the tree's page (see set_anchor_link_access_urls).
        url_with_hash = node.get("access_url") or node.get("url", None)
        url = url_with_hash.split("#")[0] if url_with_hash else None

        try:
            # Attempt to process url.
            if route != "#":
                # Using route values.
                view = resolve(reverse(route, args=route_args, kwargs=route_kwargs))
            elif url and url != "":
                # No valid route. Attempt using url values.
                view = resolve(url)
        except Http404:
            # Failed to get route.
            view = None

    except KeyError as key_error:
        # Failed to get key.
        # This should only happen when "route" value is missing from node.
        error_message = NODE_KEY_ERROR_MESSAGE.format(key_error=key_error)
        raise KeyError(error_message) from key_error
    except NoReverseMatch as reverse_error:
        # Attempted to parse a route, but could not find a match.
        error_message = NODE_REVERSE_ERROR_MESSAGE.format(
            route=route,
            reverse_error=reverse_error,
        )
        raise NoReverseMatch(error_message) from reverse_error

    # Return our found view.
    return view


def ensure_node_has_url_property(node, required=True):
    """Ensure that a node has a url property."""

    # Proceed if node is missing "url" property.
    # Otherwise take the "url" at face value and skip.
    if "url" not in node:
        try:
            # Attempt to parse route value, if possible.
            route = node["route"] if required else node.get("route", "#")
            # Get route args/kwargs, if present.
            route_args = node.get("route_args", [])
            route_kwargs = node.get("route_kwargs", {})

            # Attempt to process url.
            if route != "#":
                # Using route values.
                url = reverse(route, args=route_args, kwargs=route_kwargs)
            else:
                # No route to process. Set to placeholder.
                url = "#"

        except KeyError as key_error:
            # Failed to get key.
            # This should only happen when "route" value is missing from node,
            # but it's a type of node where "route" is required.
            error_message = NODE_KEY_ERROR_MESSAGE.format(key_error=key_error)
            raise KeyError(error_message) from key_error

        except NoReverseMatch as reverse_error:
            # Attempted to parse a route, but could not find a match.
            error_message = NODE_REVERSE_ERROR_MESSAGE.format(
                route=route,
                reverse_error=reverse_error,
            )
            raise NoReverseMatch(error_message) from reverse_error

        # Save our parsed value to node.
        node["url"] = url


def check_for_node_that_matches_request_path(request, nodes):
    """Check for a node that is active for the request path, at any depth. Used for loading a page with expanded trees.

    A node matches the same way it is highlighted (see _determine_node_active_status), so a tree starts expanded only
    when it is active. A nested tree matches when its own root links to the page, or a node inside it matches.
    """

    match = False

    # Handle for each node in our set of nodes.
    for node in nodes or []:
        child_nodes = node.get("nodes")

        # Get url to check against. Nested trees may omit a route. Links must have one.
        # Note that the url is parsed from the "route" value, if "url" is not explicitly given.
        ensure_node_has_url_property(node, required=not child_nodes)

        if _determine_node_active_status(node, request):
            # The node itself links to the current page. For a nested tree, this is its root.
            # Uses the same check as the menu highlight, so active_requires_exact_url_match and the exact match for "/"
            # apply here too.
            match = True

        elif child_nodes and check_for_node_that_matches_request_path(request, child_nodes):
            # Found children, and one of them matches at some depth. Recursively checked.
            match = True

    return match


def strip_hash_bookmark_from_url(url):
    """Strip the hash bookmark from a string url"""
    return (url or "").split("#")[0]


def _url_starts_with(search_string, sub_string):
    """Determine if a url starts with a sub string"""
    stripped_search_string = strip_hash_bookmark_from_url(search_string)
    stripped_sub_string = strip_hash_bookmark_from_url(sub_string)
    return stripped_sub_string and stripped_search_string.startswith(stripped_sub_string)


def _determine_node_active_status(node, request):
    """Determine if a node should be active.

    In this case, "active" means that it is visually highlighted by CSS, on page load.
    """
    active = False
    node_url = node.get("url", None)
    if node.get("active_requires_exact_url_match", False) or node_url == "/":
        active = request.path == node_url
    else:
        active = _url_starts_with(request.path, node_url)
    return active


def _default_routes_are_registered():
    """Determine if the default routes provided by the package are registered for use"""
    try:
        _ = reverse("password_change")
        _ = reverse("adminlte2_pdq:home")
        _ = reverse("adminlte2_pdq:demo-css")
        _ = reverse("adminlte2_pdq:register")
        _ = reverse("adminlte2_pdq:sample_form")
        _ = reverse("adminlte2_pdq:sample1")
        _ = reverse("adminlte2_pdq:sample2")
        for page in ACCESS_SAMPLE_PAGES:
            _ = reverse(page["route"])
    except NoReverseMatch:
        return False
    return True
