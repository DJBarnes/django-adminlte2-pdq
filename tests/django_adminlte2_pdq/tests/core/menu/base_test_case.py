"""
Base test case for the sidebar menu tests.
"""

# System Imports.
from contextlib import ExitStack

# Third-party Imports.
from django.contrib.auth import get_user_model
from django.contrib.auth.models import AnonymousUser, Group, Permission
from django.contrib.contenttypes.models import ContentType
from django.test import TestCase, override_settings

# Internal Imports.
from adminlte2_pdq.templatetags import sidebar_menu


# Module Variables.
UserModel = get_user_model()

# The permissions and groups each kind of user gets. The tests' permissions are auth.add_foo and auth.change_foo.
# Group add_bar grants add_foo and change_bar grants change_foo. Wrong permissions and groups grant neither.
PERMISSION_SETS = {
    "no permissions": {},
    "wrong permissions": {"permissions": ["view_foo", "delete_foo"]},
    "partial permissions": {"permissions": ["add_foo"]},
    "full permissions": {"permissions": ["add_foo", "change_foo"]},
    "wrong groups": {"groups": ["view_bar", "delete_bar"]},
    "partial groups": {"groups": ["add_bar"]},
    "full groups": {"groups": ["add_bar", "change_bar"]},
}

# The columns of the visibility tables, in order: an = anonymous; for a user and a staff user: no = no permissions,
# wp/pp/fp = wrong/partial/full permissions, wg/pg/fg = wrong/partial/full groups; su = superuser.
USERS = (
    ["anonymous"]
    + [f"user with {name}" for name in PERMISSION_SETS]
    + [f"staff user with {name}" for name in PERMISSION_SETS]
    + ["superuser"]
)

# The sidebar settings for each whitelist, in its exact and fuzzy form.
WHITELIST_SETTINGS = {
    "login": ("LOGIN_EXEMPT_WHITELIST", "LOGIN_EXEMPT_FUZZY_WHITELIST"),
    "permission": ("STRICT_POLICY_WHITELIST", "STRICT_POLICY_FUZZY_WHITELIST"),
}

Y = True  # The node is shown.
N = False  # The node is hidden.


class SidebarMenuBaseTestCase(TestCase):
    """Base test case for testing the Template Tags Sidebar Menu.
    Used as a base for all below test classes.
    """

    # region Expected Test Messages

    node_error__key_error_message = (
        '"The route key must be provided for the node.'
        " If you do not have a valid route yet you can use '#' as a placeholder."
        " If you have Whitelisting turned on, be sure to"
        " add an entry for '#' to the whitelist."
        " Missing key was: 'route'\""
    )

    node_error__invalid_route_message = (
        "The node with the route 'foobar' is not a valid route."
        " If you do not have a valid route yet you can use '#' as a placeholder."
        " If you have Whitelisting turned on, be sure to"
        " add an entry for '#' to the whitelist."
        " Exception Message: Reverse for 'foobar' not found. 'foobar' is not a valid view function or pattern name."
    )

    # endregion Expected Test Messages

    def setUp(self):
        self.staff_user = None
        self.super_user = None

        # Generate test permissions.
        self.permission_content_type = ContentType.objects.get_for_model(Permission)

        # First permission. Generally used anywhere at least one permission is required.
        add_foo = Permission.objects.create(
            name="add_foo",
            codename="add_foo",
            content_type=self.permission_content_type,
        )
        # Second permission. Generally used anywhere multiple permissions are required.
        change_foo = Permission.objects.create(
            name="change_foo",
            codename="change_foo",
            content_type=self.permission_content_type,
        )
        # Extra permissions used in some edge case tests.
        view_foo = Permission.objects.create(
            name="view_foo",
            codename="view_foo",
            content_type=self.permission_content_type,
        )
        delete_foo = Permission.objects.create(
            name="delete_foo",
            codename="delete_foo",
            content_type=self.permission_content_type,
        )
        # Final extra permission that's not explicitly used anywhere.
        # To verify permission logic still works with extra, unrelated permissions in the project.
        unused_foo = Permission.objects.create(
            name="unused_foo",
            codename="unused_foo",
            content_type=self.permission_content_type,
        )

        # Define various permission sets to test against.
        self.full_perms = Permission.objects.filter(codename__in=("add_foo", "change_foo"))
        self.partial_perms = Permission.objects.filter(codename="add_foo")

        # Generate test groups. To ensure that as Group logic is handled as expected as well.
        group_instance = Group.objects.create(name="add_bar")
        group_instance.permissions.add(add_foo)
        group_instance = Group.objects.create(name="change_bar")
        group_instance.permissions.add(change_foo)
        group_instance = Group.objects.create(name="view_bar")
        group_instance.permissions.add(view_foo)
        group_instance = Group.objects.create(name="delete_bar")
        group_instance.permissions.add(delete_foo)
        group_instance = Group.objects.create(name="unused_bar")
        group_instance.permissions.add(unused_foo)

        # Define various group sets to test against.
        self.full_groups = Group.objects.filter(name__in=("add_bar", "change_bar"))
        self.partial_groups = Group.objects.filter(name="add_bar")

    def _setup_staff_user(self, permissions=None, groups=None):
        """Set up Staff user, and return it."""

        # Remove user if already exists.
        # Ensures no potential overlap between subtests.
        if self.staff_user:
            self.staff_user.delete()

        # Create basic staff user.
        self.staff_user = UserModel()
        self.staff_user.username = "test_staff_user"
        self.staff_user.is_staff = True
        self.staff_user.save()

        # Handle if perms provided.
        if permissions:
            if isinstance(permissions, str):
                permissions = [permissions]
            for permission in permissions:
                perm_object = Permission.objects.filter(
                    codename__exact=permission,
                ).first()
                self.staff_user.user_permissions.add(perm_object)
                self.staff_user.save()

        # Handle if groups provided.
        if groups:
            if isinstance(groups, str):
                groups = [groups]
            for group in groups:
                group_object = Group.objects.filter(
                    name=group,
                ).first()
                self.staff_user.groups.add(group_object)
                self.staff_user.save()

        return self.staff_user

    def _setup_super_user(self):
        """Set up Superuser"""

        # Create basic superuser.
        self.super_user = UserModel()
        self.super_user.username = "test_super_user"
        self.super_user.is_superuser = True
        self.super_user.save()

    def _create_table_user(self, name):
        """Create the user for a visibility table column."""
        if name == "anonymous":
            return AnonymousUser()
        if name == "superuser":
            return UserModel.objects.create(username="superuser", is_superuser=True)
        is_staff = name.startswith("staff user with ")
        permission_set = PERMISSION_SETS[name.split(" with ", 1)[1]]
        user = UserModel.objects.create(username=name.replace(" ", "_"), is_staff=is_staff)
        user.user_permissions.set(Permission.objects.filter(codename__in=permission_set.get("permissions", [])))
        user.groups.set(Group.objects.filter(name__in=permission_set.get("groups", [])))
        return user

    def _create_table_users(self):
        """Create one user for each visibility table column."""
        return {name: self._create_table_user(name) for name in USERS}

    # endregion Setup

    def each_whitelist_form(self, whitelists, exact, fuzzy):
        """Yield each form of the whitelists ("exact", then "fuzzy"), with the whitelist settings set to it.

        :param whitelists: The whitelists ("login", "permission") to set. Without any, yields None once.
        :param exact: The routes the exact whitelists hold.
        :param fuzzy: The path prefixes the fuzzy whitelists hold.
        """
        if not whitelists:
            yield None
            return
        for form in ("exact", "fuzzy"):
            with ExitStack() as stack:
                for whitelist in whitelists:
                    exact_setting, fuzzy_setting = WHITELIST_SETTINGS[whitelist]
                    setting, value = (exact_setting, exact) if form == "exact" else (fuzzy_setting, fuzzy)
                    stack.enter_context(override_settings(**{f"ADMINLTE2_{setting}": value}))
                yield form

    def assert_anchor_link_visibility(self, users, tree, row, **labels):
        """Check that the tree and the anchor link in it are shown or hidden for each user, as the table row says.

        The tree's only node is an anchor link, so the tree is shown exactly when the link is. The labels name the row
        in failure messages.
        """
        self.assertEqual(len(row), len(USERS), f"The row {labels} must have a column for every user.")
        (anchor_link,) = tree["nodes"]
        for (user_name, user), expected in zip(users.items(), row, strict=True):
            with self.subTest(**labels, user=user_name):
                self.assertEqual(
                    sidebar_menu.check_for_one_permission_in_node_list(user, [tree]),
                    expected,
                    f"Expected the tree to be {'shown' if expected else 'hidden'}.",
                )
                self.assertEqual(
                    sidebar_menu.is_allowed_node(user, anchor_link),
                    expected,
                    f"Expected the anchor link to be {'shown' if expected else 'hidden'}.",
                )

    def assert_tree_root_visibility(self, users, tree, row, **labels):
        """Check that the tree's root, and so the tree, is shown or hidden for each user, as the table row says.

        Use a tree with nothing inside it that the users can see, so that the tree is shown exactly when its root is.
        The labels name the row in failure messages.
        """
        self.assertEqual(len(row), len(USERS), f"The row {labels} must have a column for every user.")
        for (user_name, user), expected in zip(users.items(), row, strict=True):
            with self.subTest(**labels, user=user_name):
                self.assertEqual(
                    sidebar_menu.is_allowed_tree_root(user, tree),
                    expected,
                    f"Expected the tree root to be {'shown' if expected else 'hidden'}.",
                )
                self.assertEqual(
                    sidebar_menu.check_for_one_permission_in_node_list(user, [tree]),
                    expected,
                    f"Expected the tree to be {'shown' if expected else 'hidden'}.",
                )

    def assert_node_visibility(self, users, node, row, **labels):
        """Check that the node is shown or hidden for each user, as the table row says.

        The labels name the row in failure messages.
        """
        self.assertEqual(len(row), len(USERS), f"The row {labels} must have a column for every user.")
        for (user_name, user), expected in zip(users.items(), row, strict=True):
            with self.subTest(**labels, user=user_name):
                self.assertEqual(
                    sidebar_menu.is_allowed_node(user, node),
                    expected,
                    f"Expected the node to be {'shown' if expected else 'hidden'}.",
                )
