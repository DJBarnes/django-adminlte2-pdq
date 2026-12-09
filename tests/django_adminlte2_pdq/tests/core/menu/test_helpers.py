"""
Tests for the sidebar menu's node helpers: permissions, urls, whitelists, and active state.
"""

# System Imports.
from functools import wraps
from unittest.mock import patch

# Third-party Imports.
from django.contrib.auth.decorators import login_required, permission_required, user_passes_test
from django.contrib.auth.mixins import PermissionRequiredMixin
from django.core.exceptions import ImproperlyConfigured
from django.http import HttpRequest, HttpResponse
from django.test import override_settings, RequestFactory
from django.urls import NoReverseMatch
from django.utils.decorators import method_decorator
from django.views.generic import View

# Internal Imports.
from adminlte2_pdq.menu import MenuNode
from adminlte2_pdq.templatetags import sidebar_menu
from tests.django_adminlte2_pdq.tests.core.menu.base_test_case import SidebarMenuBaseTestCase


# Module Variables.
HOME = "adminlte2_pdq:home"
DEMO_CSS = "adminlte2_pdq:demo-css"
EXTERNAL_URL = "https://github.com"

# The sample views' permissions: sample1 requires all of them, sample2 one of them. Both also require login.
SAMPLE1_PERMISSIONS = ["auth.add_group", "auth.change_group", "auth.delete_group"]
SAMPLE2_PERMISSIONS = ["auth.add_permission", "auth.change_permission", "auth.delete_permission"]


def _view(request):
    """A view without a login check."""
    return HttpResponse()


async def _async_view(request):
    """An async view without a login check."""
    return HttpResponse()


def _other_decorator(view_func):
    """A decorator that isn't a login check, and keeps the view's attributes with functools.wraps."""

    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        return view_func(request, *args, **kwargs)

    return wrapper


class _PlainView(View):
    """A class view without a login check."""


@method_decorator(login_required, name="dispatch")
class _LoginRequiredDispatchView(View):
    """A class view with Django's login_required on dispatch."""


@method_decorator([_other_decorator, permission_required("auth.add_group")], name="dispatch")
class _StackedDispatchView(View):
    """A class view with Django's permission_required on dispatch, under another decorator."""


class _PermissionRequiredMixinView(PermissionRequiredMixin, View):
    """A class view with one of Django's access mixins."""

    permission_required = "auth.add_group"


# Views, and whether Django's own login check protects them: (view function, view class, expected).
VIEWS_CHECKING_LOGIN = {
    "function without a check": (_view, None, False),
    "function under another decorator": (_other_decorator(_view), None, False),
    "login_required": (login_required(_view), None, True),
    "login_required on an async view": (login_required(_async_view), None, True),
    "permission_required": (permission_required("auth.add_group")(_view), None, True),
    "user_passes_test": (user_passes_test(bool)(_view), None, True),
    "login_required under another decorator": (_other_decorator(login_required(_view)), None, True),
    "class without a check": (None, _PlainView, False),
    "login_required on dispatch": (None, _LoginRequiredDispatchView, True),
    "stacked decorators on dispatch": (None, _StackedDispatchView, True),
    "access mixin": (None, _PermissionRequiredMixinView, True),
}

# What get_permissions_from_node() returns for a node without any settings, or that links to a view without any.
NO_PERMISSIONS = {
    "allow_anonymous_access": False,
    "login_required": False,
    "allow_without_permissions": False,
    "one_of_permissions": [],
    "full_permissions": [],
    "node_requires_permissions": False,
    "view_checks_login": False,
}

# Each node's settings (besides its text and icon), and how its result differs from NO_PERMISSIONS. A setting on the
# node is used instead of the view's. node_requires_permissions is True when the node itself sets permissions.
PERMISSIONS_FROM_NODE = {
    "hash route": ({"route": "#"}, {}),
    "view without settings": ({"route": HOME}, {}),
    "external url": ({"route": "#", "url": EXTERNAL_URL}, {}),
    # login_required.
    "login_required on the node": ({"route": DEMO_CSS, "login_required": True}, {"login_required": True}),
    "login_required from the view": (
        {"route": "adminlte2_pdq_tests:function-login-required"},
        {"login_required": True},
    ),
    "login_required from the view, by url": ({"route": "#", "url": "/tests/function/login/"}, {"login_required": True}),
    "login_required on the node and the view": (
        {"route": "adminlte2_pdq_tests:function-login-required", "login_required": False},
        {},
    ),
    "login_required on a node with an external url": (
        {"route": "#", "url": EXTERNAL_URL, "login_required": True},
        {"login_required": True},
    ),
    # one_of_permissions.
    "one_of_permissions on the node": (
        {"route": DEMO_CSS, "one_of_permissions": ["add_sample2", "update_sample2"]},
        {"one_of_permissions": ["add_sample2", "update_sample2"], "node_requires_permissions": True},
    ),
    "one_of_permissions on the node, as a string": (
        {"route": DEMO_CSS, "one_of_permissions": "add_sample2"},
        {"one_of_permissions": ["add_sample2"], "node_requires_permissions": True},
    ),
    "one_of_permissions from the view": (
        {"route": "adminlte2_pdq:sample_decorator_permission_required_one"},
        {"login_required": True, "one_of_permissions": SAMPLE2_PERMISSIONS},
    ),
    "one_of_permissions from the view, by url": (
        {"route": "#", "url": "/sample/decorator/permission-required-one/"},
        {"login_required": True, "one_of_permissions": SAMPLE2_PERMISSIONS},
    ),
    "one_of_permissions on the node and the view": (
        {"route": "adminlte2_pdq:sample_decorator_permission_required_one", "one_of_permissions": []},
        {"login_required": True},
    ),
    "one_of_permissions on a node with an external url": (
        {"route": "#", "url": EXTERNAL_URL, "one_of_permissions": ["add_sample2", "update_sample2"]},
        {"one_of_permissions": ["add_sample2", "update_sample2"], "node_requires_permissions": True},
    ),
    # permissions.
    "permissions on the node": (
        {"route": DEMO_CSS, "permissions": ["add_sample1", "update_sample1"]},
        {"full_permissions": ["add_sample1", "update_sample1"], "node_requires_permissions": True},
    ),
    "permissions on the node, as a string": (
        {"route": DEMO_CSS, "permissions": "add_sample1"},
        {"full_permissions": ["add_sample1"], "node_requires_permissions": True},
    ),
    "permissions from the view": (
        {"route": "adminlte2_pdq:sample_decorator_permission_required"},
        {"login_required": True, "full_permissions": SAMPLE1_PERMISSIONS},
    ),
    "permissions from the view, by url": (
        {"route": "#", "url": "/sample/decorator/permission-required/"},
        {"login_required": True, "full_permissions": SAMPLE1_PERMISSIONS},
    ),
    "permissions on the node and the view": (
        {"route": "adminlte2_pdq:sample_decorator_permission_required", "permissions": []},
        {"login_required": True},
    ),
    "permissions from stacked view decorators": (
        {"route": "adminlte2_pdq_tests:function-stacked-permissions-required"},
        {
            "login_required": True,
            "one_of_permissions": ["auth.view_foo", "auth.delete_foo"],
            "full_permissions": ["auth.add_foo", "auth.change_foo"],
        },
    ),
    "permissions on a node with an external url": (
        {"route": "#", "url": EXTERNAL_URL, "permissions": ["add_sample1", "update_sample1"]},
        {"full_permissions": ["add_sample1", "update_sample1"], "node_requires_permissions": True},
    ),
}

# Node settings that conflict. Each raises ImproperlyConfigured, whether set on the node or on the linked view.
CONFLICTING_SETTINGS = {
    "allow_anonymous_access and login_required": {"allow_anonymous_access": True, "login_required": True},
    "allow_without_permissions and permissions": {"allow_without_permissions": True, "permissions": ["foobar"]},
    "allow_anonymous_access and permissions": {"allow_anonymous_access": True, "permissions": ["foobar"]},
}

# Each node's settings, the exact and fuzzy whitelists, and whether the node is whitelisted.
WHITELISTED_NODES = {
    "route in the whitelist": (
        {"route": "adminlte2_pdq:sample_decorator_permission_required_one"},
        ["adminlte2_pdq:sample_decorator_permission_required_one"],
        (),
        True,
    ),
    "route not in the whitelist": (
        {"route": "adminlte2_pdq:sample_decorator_permission_required_one"},
        ["adminlte2_pdq:sample_decorator_permission_required"],
        (),
        False,
    ),
    "path in the whitelist": (
        {"route": "adminlte2_pdq:sample_decorator_permission_required_one"},
        ["/sample/decorator/permission-required-one/"],
        (),
        True,
    ),
    "url name in the whitelist": (
        {"route": "adminlte2_pdq:sample_decorator_permission_required_one"},
        ["sample_decorator_permission_required_one"],
        (),
        True,
    ),
    "url set on the node": (
        {"route": "#", "url": "/sample/decorator/permission-required-one/"},
        ["adminlte2_pdq:sample_decorator_permission_required_one"],
        (),
        True,
    ),
    "path starts with a fuzzy entry": (
        {"route": "adminlte2_pdq:sample_decorator_permission_required_one"},
        [],
        ("/sample/decorator/permission-required-one",),
        True,
    ),
    "path doesn't start with a fuzzy entry": (
        {"route": "adminlte2_pdq:sample_decorator_permission_required_one"},
        [],
        ("/sample/mixin",),
        False,
    ),
    "hash route in the whitelist": ({"route": "#"}, ["#"], (), True),
    "hash route": ({"route": "#"}, [], ("/",), False),
    "external url": ({"route": "#", "url": EXTERNAL_URL}, [EXTERNAL_URL], ("https://",), False),
    "url that doesn't resolve": ({"route": "#", "url": "/no-such-page/"}, [], ("/no-such",), True),
    "route that doesn't exist": ({"route": "foobar"}, [], ("/",), False),
}

# Each staff user's permissions and the permissions checked, and whether check_for_one_permission() and
# check_for_all_permissions() pass. "superuser" is a superuser without permissions.
PERMISSION_CHECKS = {
    "missing permission": ([], ["user_does_not_have_this_one"], False, False),
    "one of two permissions": (["add_group"], ["auth.add_group", "auth.update_group"], True, False),
    "all permissions": (["add_group"], ["auth.add_group"], True, True),
    "no permissions to check": (["add_group"], [], False, False),
    "superuser": ("superuser", ["does_not_matter_since_superuser"], True, True),
}

# Each request path, whether the node needs an exact url match, and whether a node for /home/ is active.
ACTIVE_STATUS = {
    "exact match": ("/home/", False, True),
    "starts with": ("/home/some/sub/url/", False, True),
    "no match": ("/homey_da_clown/", False, False),
    "exact match, exact required": ("/home/", True, True),
    "starts with, exact required": ("/home/some/sub/url/", True, False),
}


def nest(node, depth):
    """Put the node in a menu tree, at the given depth (1 = top level). Returns the top-level node list."""
    nodes = [node]
    for level in range(depth - 1, 0, -1):
        nodes = [{"text": f"Tree level {level}", "icon": "fa fa-leaf", "nodes": nodes}]
    return nodes


def sample2_node():
    """A node for the sample2 view, which requires one of the add, change, or delete permission permissions."""
    return {
        "route": "adminlte2_pdq:sample_decorator_permission_required_one",
        "text": "Sample2",
        "icon": "fa fa-building",
    }


class SidebarMenuHelpersTestCase(SidebarMenuBaseTestCase):
    """
    Tests basic logic for sidebar Template Tags and Helper functions used in those template tags.
    """

    def _superuser(self):
        """The superuser, created on first use."""
        if not self.super_user:
            self._setup_super_user()
        return self.super_user

    # region Demo Url

    def test__default_routes_are_registered_function__works_when_routes_are_registered(self):
        """Test default routes are registered function works when routes are registered"""
        self.assertTrue(sidebar_menu._default_routes_are_registered())

    @override_settings(ROOT_URLCONF="tests.django_adminlte2_pdq.django_test_project.urls_empty")
    def test__default_routes_are_registered_function__fails_when_routes_are_not_registered(self):
        """Test default routes are registered function fails when routes are not registered"""
        self.assertFalse(sidebar_menu._default_routes_are_registered())

    # endregion Demo Url

    # region view_checks_login_itself() Function

    def test__view_checks_login_itself(self):
        """Django's own login_required, permission_required, user_passes_test, and access mixins are found, on a
        function, under other decorators, and on a class's dispatch."""
        for name, (view_func, view_class, expected) in VIEWS_CHECKING_LOGIN.items():
            with self.subTest(view=name):
                self.assertEqual(expected, sidebar_menu.view_checks_login_itself(view_func, view_class))

    # endregion view_checks_login_itself() Function

    # region get_permissions_from_node() Function

    def test__get_permissions_from_node(self):
        """The permission settings come from the node, or else from the view it links to."""
        for name, (settings, differences) in PERMISSIONS_FROM_NODE.items():
            with self.subTest(node=name):
                node: MenuNode = {"text": "Sample", "icon": "fa fa-file", **settings}

                result = sidebar_menu.get_permissions_from_node(node)

                self.assertEqual({**NO_PERMISSIONS, **differences}, result)

    def test__get_permissions_from_node__missing_route(self):
        """A node without a route raises KeyError."""
        with self.assertRaises(KeyError) as err:
            sidebar_menu.get_permissions_from_node({"text": "Sample1", "icon": "fa fa-group"})
        self.assertEqual(self.node_error__key_error_message, str(err.exception))

    def test__get_permissions_from_node__invalid_route(self):
        """A node with a route that doesn't exist raises NoReverseMatch."""
        with self.assertRaises(NoReverseMatch) as err:
            sidebar_menu.get_permissions_from_node({"route": "foobar", "text": "Sample1", "icon": "fa fa-group"})
        self.assertEqual(self.node_error__invalid_route_message, str(err.exception))

    def test__get_permissions_from_node__conflicting_node_settings(self):
        """A node with conflicting settings raises ImproperlyConfigured."""
        for name, settings in CONFLICTING_SETTINGS.items():
            with self.subTest(settings=name):
                node: MenuNode = {"route": "foobar", "text": "Sample1", "icon": "fa fa-group", **settings}

                with self.assertRaises(ImproperlyConfigured):
                    sidebar_menu.get_permissions_from_node(node)

    def test__get_permissions_from_node__conflicting_view_settings(self):
        """A node that links to a view with conflicting settings raises ImproperlyConfigured."""
        for name, settings in CONFLICTING_SETTINGS.items():
            with self.subTest(settings=name):
                node: MenuNode = {"route": HOME, "text": "Sample1", "icon": "fa fa-group"}
                view_data = {
                    "allow_anonymous_access": settings.get("allow_anonymous_access", False),
                    "login_required": settings.get("login_required", False),
                    "allow_without_permissions": settings.get("allow_without_permissions", False),
                    "one_of_permissions": settings.get("permissions"),
                    "full_permissions": None,
                }

                with patch("adminlte2_pdq.templatetags.sidebar_menu.get_permissions_from_view") as view_permissions:
                    view_permissions.return_value = view_data
                    with self.assertRaises(ImproperlyConfigured):
                        sidebar_menu.get_permissions_from_node(node)

    # endregion get_permissions_from_node() Function

    # region ensure_node_has_url_property() Function

    def test__ensure_node_has_url_property(self):
        """The node's url is kept if set, otherwise built from its route."""
        urls = {
            "url already set": (
                {"route": "adminlte2_pdq:sample_decorator_permission_required_one", "url": "/foobar/"},
                "/foobar/",
            ),
            "url from the route": (
                {"route": "adminlte2_pdq:sample_decorator_permission_required_one"},
                "/sample/decorator/permission-required-one/",
            ),
            "hash route": ({"route": "#"}, "#"),
        }
        for name, (settings, expected_url) in urls.items():
            with self.subTest(node=name):
                node: MenuNode = {"text": "Sample2", "icon": "fa fa-building", **settings}

                sidebar_menu.ensure_node_has_url_property(node)

                self.assertEqual(expected_url, node["url"])

    def test__ensure_node_has_url_property__missing_route(self):
        """A node without a route raises KeyError."""
        with self.assertRaises(KeyError) as err:
            sidebar_menu.ensure_node_has_url_property({"text": "Sample2", "icon": "fa fa-building"})
        self.assertEqual(self.node_error__key_error_message, str(err.exception))

    def test__ensure_node_has_url_property__invalid_route(self):
        """A node with a route that doesn't exist raises NoReverseMatch."""
        with self.assertRaises(NoReverseMatch) as err:
            sidebar_menu.ensure_node_has_url_property({"route": "foobar", "text": "Sample2", "icon": "fa fa-building"})
        self.assertEqual(self.node_error__invalid_route_message, str(err.exception))

    # endregion ensure_node_has_url_property() Function

    # region Whitelist Functions

    def test__whitelisted_node(self):
        """A node is whitelisted the same way the middleware whitelists a request."""
        checks = {
            "login": ("check_for_login_whitelisted_node", "LOGIN_EXEMPT_WHITELIST", "LOGIN_EXEMPT_FUZZY_WHITELIST"),
            "permission": (
                "check_for_strict_whitelisted_node",
                "STRICT_POLICY_WHITELIST",
                "STRICT_POLICY_FUZZY_WHITELIST",
            ),
        }
        for whitelist, (function, exact_setting, fuzzy_setting) in checks.items():
            for name, (settings, exact, fuzzy, expected) in WHITELISTED_NODES.items():
                with self.subTest(whitelist=whitelist, node=name):
                    node = {"text": "Sample2", "icon": "fa fa-building", **settings}

                    # The strict policy allows both whitelists.
                    with override_settings(
                        ADMINLTE2_USE_STRICT_POLICY=True,
                        **{f"ADMINLTE2_{exact_setting}": exact, f"ADMINLTE2_{fuzzy_setting}": fuzzy},
                    ):
                        self.assertEqual(expected, getattr(sidebar_menu, function)(node))

    # endregion Whitelist Functions

    # region Permission Check Functions

    def test__check_for_permissions(self):
        """check_for_one_permission() needs one of the permissions, check_for_all_permissions() all of them."""
        for name, (user_permissions, permissions, one_allowed, all_allowed) in PERMISSION_CHECKS.items():
            with self.subTest(user=name):
                if user_permissions == "superuser":
                    user = self._superuser()
                else:
                    user = self._setup_staff_user(user_permissions)

                self.assertEqual(one_allowed, sidebar_menu.check_for_one_permission(user, permissions))
                self.assertEqual(all_allowed, sidebar_menu.check_for_all_permissions(user, permissions))

    def test__check_for_one_permission_in_node_list(self):
        """A user passes if they can open one node in the list, at any depth of the menu tree."""
        # Each user's permissions, and whether they can open the sample2 node.
        users = {
            "superuser": ("superuser", True),
            "user with one of the permissions": ("add_permission", True),
            "user without the permissions": ("add_group", False),
        }
        for depth in (1, 2, 3):
            for user_name, (user_permissions, expected) in users.items():
                with self.subTest(depth=depth, user=user_name):
                    if user_permissions == "superuser":
                        user = self._superuser()
                    else:
                        user = self._setup_staff_user(user_permissions)

                    nodes = nest(sample2_node(), depth)

                    self.assertEqual(expected, sidebar_menu.check_for_one_permission_in_node_list(user, nodes))

    # endregion Permission Check Functions

    # region Active Node Functions

    def test__check_for_node_that_matches_request_path__no_nodes(self):
        """An empty node list has no match."""
        request = RequestFactory().get("/sample/decorator/permission-required-one/")

        self.assertFalse(sidebar_menu.check_for_node_that_matches_request_path(request, []))

    def test__check_for_node_that_matches_request_path(self):
        """A node at any depth of the menu tree matches the request path of its url."""
        for depth in (1, 2, 3):
            for path, expected in (
                ("/sample/decorator/permission-required-one/", True),
                ("/sample/decorator/permission-required/", False),
            ):
                with self.subTest(depth=depth, path=path):
                    request = RequestFactory().get(path)
                    nodes = nest(sample2_node(), depth)

                    self.assertEqual(expected, sidebar_menu.check_for_node_that_matches_request_path(request, nodes))

    def test__check_for_node_that_matches_request_path__same_rule_as_active(self):
        """A node matches the same way it is highlighted, so a link to "/" doesn't match every page."""
        home: MenuNode = {"url": "/", "text": "Home", "icon": "fa fa-home"}
        exact_sample2: MenuNode = {**sample2_node(), "active_requires_exact_url_match": True}
        linked_tree: MenuNode = {
            "route": "adminlte2_pdq:sample_decorator_permission_required_one",
            "text": "Tree",
            "icon": "fa fa-leaf",
            "nodes": [home],
        }

        for name, (path, nodes, expected) in {
            "home, on another page": ("/sample/decorator/permission-required-one/", [home], False),
            "home, on the home page": ("/", [home], True),
            "exact required, on a sub page": ("/sample2/sub/", [exact_sample2], False),
            "exact required, on the page": ("/sample/decorator/permission-required-one/", [exact_sample2], True),
            "nested tree root links to the page": ("/sample/decorator/permission-required-one/", [linked_tree], True),
        }.items():
            with self.subTest(name=name):
                request = RequestFactory().get(path)

                self.assertEqual(expected, sidebar_menu.check_for_node_that_matches_request_path(request, nodes))

    def test__determine_node_active_status(self):
        """A node is active when the request path starts with its url, or matches it exactly if required."""
        for name, (path, exact_required, expected) in ACTIVE_STATUS.items():
            with self.subTest(path=name):
                node: MenuNode = {"url": "/home/", "text": "Sample1", "icon": "fa fa-group"}
                if exact_required:
                    node["active_requires_exact_url_match"] = True
                request = HttpRequest()
                request.path = path

                self.assertEqual(expected, sidebar_menu._determine_node_active_status(node, request))

    # endregion Active Node Functions
