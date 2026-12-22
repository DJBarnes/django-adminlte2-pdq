Version History
***************

0.6.1 - Dark Mode Dropdown Fix
==============================

* Fix dropdown menus in the dark skins. Dropdown menus, such as a box's tools
  menu, were white, and the user dropdown's footer was light gray, with dark
  buttons on it. They're now dark, with light text. Colored menus
  (``dropdown-menu-{color}``) keep their colors, and their borders are now
  their own color instead of dark mode's gray.

0.6.0 - Type Hints Throughout, Typed Menus, and Arithmetic Filter Fixes
=======================================================================

Action Needed When Upgrading to 0.6.0
-------------------------------------

* **Changed: the multiply, divide, and modulo filters work like Django's add
  filter.** Numbers and strings of numbers, such as ``"6"``, are used as
  numbers, so ``"6"|multiply:"3"`` is ``18`` instead of an error. When either
  value is a ``Decimal``, such as a ``DecimalField``'s value, both are used as
  ``Decimal``, so ``price|multiply:"1.07"`` works. Other values are used as
  they are, as before. A value the filter can't use, a missing variable, or
  division by zero gives an empty string instead of raising, so the page still
  renders. See :doc:`templates/template_filters`.

* **Changed: three AuthMiddleware methods no longer take a request.**
  ``check_configuration_errors(view_data)``,
  ``strict_view_without_decorator(view_data)``, and
  ``view_is_permission_exempt(view_data)`` were also called without one, by
  the ``adminlte2_pdq.W001`` system check and the ``showviews`` command.
  ``view_is_permission_exempt()`` no longer calls
  ``permission_required_hook(request)``: ``verify_permissions()`` and the
  strict policy warning call it themselves, so the hook works as before. A
  subclass that overrides or calls one of these methods needs to drop the
  request argument.

Other Changes in 0.6.0
----------------------

* The whole package has type hints, including the template tags, the views,
  the management commands, and the CSS generators.
  ``templatetags.sidebar_menu.MenuUser`` is the type of the user that the
  sidebar checks a node for, and ``middleware.ViewData`` is the type of the
  view data that ``AuthMiddleware`` works out for a request, and that its
  methods take.

* ``menu.MenuNode`` is the type of a menu section, separator, tree, or node.
  It lists the menu keys and the type of each value, so a type checker can
  check a menu annotated with ``list[MenuNode]``. A menu without type hints
  isn't checked, and nothing changes at run time. A project with keys of its
  own can extend ``MenuNode`` with them. See
  :ref:`menu/advanced:type checking the menu`.

* ``Color.bootstrap_values()`` in ``adminlte2_pdq.generate_color_css`` raises
  ``ValueError`` for a color with only some of a group of Bootstrap's values:
  ``bootstrap_btn``, ``bootstrap_btn_border``, and ``bootstrap_btn_text`` go
  together, and so do ``bootstrap_bg`` and ``bootstrap_text``. Colors from
  ``make_color()`` and the ``generate_color_css`` command always have whole
  groups.


0.5.0 - Python 3.11+, Django 5.2+, Async Views, and Type Hints
==============================================================

Action Needed When Upgrading to 0.5.0
-------------------------------------

* **Removed: support for Python before 3.11 and Django before 5.2.** The
  package supports the versions that are still supported upstream: Python
  3.11 and later, and Django 5.2 and later. Projects on older versions can
  keep using 0.4.x, the last releases for Python 3.7 to 3.10 and Django 3.2
  and 4.2.

* **Changed: the footer shows no version unless ADMINLTE2_VERSION is set.**
  Before, it showed "Version 0.1" by default. A project that sets the version
  by overriding the ``version_number`` block now needs to set
  ``ADMINLTE2_VERSION`` instead, or override the ``version`` block, which
  shows its content whether or not the setting is set. See
  :ref:`configuration/home:ADMINLTE2_VERSION`.

* **Removed: the adminlte2_pdq.constants module.** It was deprecated in
  0.4.0. Read settings through ``adminlte2_pdq.app_settings.app_settings``
  instead, such as ``app_settings.HOME_ROUTE`` for ``HOME_ROUTE`` and
  ``app_settings.strict_policy`` for ``STRICT_POLICY``, and use
  ``override_settings`` in tests. See :doc:`testing`.

* **Removed: the old names of the 403 and 404 fuzzy whitelist settings.**
  They were deprecated in 0.4.0 and are no longer read. The
  ``adminlte2_pdq.W002`` system check warns about each one a project still
  sets (see :doc:`configuration/home` to silence it). Rename them:

  * ``ADMINLTE2_STRICT_POLICY_SERVE_403_FUZZY_WHITELIST`` to
    ``ADMINLTE2_SERVE_403_FUZZY_WHITELIST``
  * ``ADMINLTE2_STRICT_POLICY_SERVE_404_FUZZY_WHITELIST`` to
    ``ADMINLTE2_SERVE_404_FUZZY_WHITELIST``

* **Removed: the route setting names without the ADMINLTE2_ prefix.** They
  were deprecated in 0.3.0 and are no longer read. The
  ``adminlte2_pdq.W002`` system check warns about each one a project still
  sets (see :doc:`configuration/home` to silence it). Rename them:

  =============================  ==========================================
  Old name                       New name
  =============================  ==========================================
  ``LOGOUT_URL``                 ``ADMINLTE2_LOGOUT_URL``
  ``PWD_RESET_ROUTE``            ``ADMINLTE2_PASSWORD_RESET_ROUTE``
  ``PWD_RESET_DONE_ROUTE``       ``ADMINLTE2_PASSWORD_RESET_DONE_ROUTE``
  ``PWD_RESET_CONFIRM_ROUTE``    ``ADMINLTE2_PASSWORD_RESET_CONFIRM_ROUTE``
  ``PWD_RESET_COMPLETE_ROUTE``   ``ADMINLTE2_PASSWORD_RESET_COMPLETE_ROUTE``
  ``REGISTER_ROUTE``             ``ADMINLTE2_REGISTER_ROUTE``
  ``PWD_CHANGE``                 ``ADMINLTE2_PASSWORD_CHANGE_ROUTE``
  ``PWD_CHANGE_DONE``            ``ADMINLTE2_PASSWORD_CHANGE_DONE_ROUTE``
  ``WEBSOCKET_URL``              ``ADMINLTE2_WEBSOCKET_URL``
  =============================  ==========================================

* **Removed: the django_admin_follows_browser_dark_mode template tag and
  django_admin_light_colors.css.** The admin pages used them only before
  Django 4.2. A project template that loads either one can drop it.

Other Changes in 0.5.0
----------------------

* The decorators support async views, as Django's decorators do. An async
  view stays async. The login checks use Django's ``login_required``, and the
  permission decorators check permissions as Django's ``permission_required``
  does, with ``request.auser()`` and ``user.ahas_perms()`` for an async view.
  Before, an async view with any of the decorators didn't work. The redirects
  are unchanged. See :doc:`authorization/function_views`.

* ``AuthMiddleware`` is sync and async capable. Under ASGI, the request stays
  async through it: only its checks, which read the user, the session, and the
  messages, run in one ``sync_to_async`` call. A subclass that
  overrides ``run_auth_checks()`` changes only the sync path; the checks for
  both paths are in ``check_request()``.

* The decorators, mixins, ``AuthMiddleware``, and ``app_settings`` have type
  hints, and the package includes a ``py.typed`` marker, so type checkers
  such as mypy, Pyright, and ty use them. For example, a view with one of the
  decorators keeps its type.

0.4.3 - Docs Fixes
==================

* Fix the authorization docs: the ``login_required`` decorator checks login
  with Django's ``user_passes_test``, and the mixins subclass Django's
  mixins. The permission decorators' ``raise_exception`` raises
  ``PermissionDenied`` for anonymous users too, as Django's
  ``permission_required`` does. The package's code is unchanged.

* Add the ``view_access`` and ``views.samples`` modules to the API reference.

0.4.2 - Command Updates and Sample Form Fixes
=============================================

* **Changed: the showviews management command lists the views by who can
  open them.** Its sections are Anyone, Login Required, Permissions Required,
  No One, Configuration Errors, and Not Available Under This Policy, for the
  project's policy and whitelists. A Reason column says why: the view's
  decorator or mixin, Django's own access checks (such as the admin's staff
  login), the policy, and the whitelists that apply. ``--show-permissions``
  adds a column with the permissions, and ``--hide-reasons`` leaves out the
  reasons. The command makes the same decisions as
  ``AuthMiddleware``, with its own methods. New options: ``--access``,
  ``--reason``, ``--hide-admin-routes``, and, in ``showroutes`` too,
  ``--hide-url-patterns``. See the new :doc:`management_commands` page, which
  covers every command. This also fixes the old command's bugs:

  * It left out every function view since 0.2.0, because the code that reads
    a function's decorators never ran.
  * It listed the views in ``ADMINLTE2_LOGIN_EXEMPT_WHITELIST`` under "Login
    Required", and a whitelisted view with a decorator twice.
  * It showed only the last part of each URL pattern, without the prefixes of
    the ``include()`` calls it's in.
  * It set ``app_name`` on Django's URL objects, which broke ``reverse()`` for
    namespaced views when it ran in the same process, such as in tests.

* Fix the ``showroutes`` management command giving the URLs after an
  ``include()`` that include's app name, such as ``myapp:login`` for Django's
  ``login`` URL.

* The ``showroutes`` management command shows each URL pattern as it is.
  Before, it added a slash to patterns without one, so a route such as
  ``about`` showed as ``about/``, a URL that doesn't exist, and it kept the
  ``^`` and ``$`` of regular expression routes inside the full pattern.

* The sample form's URL field no longer raises Django 5.0 to 5.2's
  ``RemovedInDjango60Warning`` about the default scheme. On Django 5.0 and
  later it assumes ``https``, as Django 6.0 does. Older versions of Django
  don't have the option, and still assume ``http``.

0.4.1 - Test Coverage
=====================

* Add a test for the sidebar's search for Django's login checks, which skips
  closure variables that aren't set yet. Test coverage is back to 100%. The
  package's code is unchanged.

0.4.0 - Settings Read on Use, Sample Pages, Sign In Links, and Django 6 Admin Fixes
===================================================================================

Action Needed When Upgrading to 0.4.0
-------------------------------------

* **Changed: settings are read when they are used.** Before, the package read
  many ``ADMINLTE2_*`` settings once, when it was imported, so a project's
  tests patched names in the package's modules, such as
  ``adminlte2_pdq.middleware.STRICT_POLICY`` and
  ``adminlte2_pdq.templatetags.sidebar_menu.LOGIN_REQUIRED``. Those names no
  longer exist, so those patches fail with an ``AttributeError``. Replace each
  with Django's ``override_settings`` of the setting, such as
  ``@override_settings(ADMINLTE2_USE_STRICT_POLICY=True)``. A whitelist setting
  needs its policy, as in ``settings.py``. See :doc:`testing`.

* **Deprecated: ADMINLTE2_STRICT_POLICY_SERVE_403_FUZZY_WHITELIST and
  ADMINLTE2_STRICT_POLICY_SERVE_404_FUZZY_WHITELIST.** They apply under every
  policy, not only the strict policy, so they are now
  ``ADMINLTE2_SERVE_403_FUZZY_WHITELIST`` and
  ``ADMINLTE2_SERVE_404_FUZZY_WHITELIST``. The old names still work, with a
  ``DeprecationWarning``, and will be removed in 0.5.0.

* **Changed: ADMINLTE2_CONSISTENT_COLORS picks parts, and its default box and
  label match the default button.** The setting is still ``True`` or
  ``False``, and also takes a list of the parts to use: ``"backgrounds"``,
  ``"tables"``, ``"buttons"``, and ``"default"``. For example,
  ``["tables", "buttons", "default"]`` keeps Bootstrap's pale
  ``bg-{color}`` tints. ``consistent-colors.css`` is replaced by one file per
  part in ``adminlte2_pdq/css/extra-colors/consistent-colors/``, so a template
  that loads it by name loads the new files instead. With the ``"default"``
  part, which ``True`` includes, the default box and label are the default
  color, ``#f4f4f4``, with edges in its border shade, ``#ddd``, like
  ``btn-default``. Before, they were ``#ddd``. See
  :ref:`configuration/front_end_styling:ADMINLTE2_CONSISTENT_COLORS`.

* **Changed: logged-out visitors see sign in links.** The header shows "Sign
  in" where the user menu goes, and the sidebar user panel, which was empty,
  shows "Guest" with a "Sign in" link. They go to ``LOGIN_URL``, with the
  current page as ``next`` when ``ADMINLTE2_USE_LOGIN_NEXT`` is True, and are
  left out when the project has no page at ``LOGIN_URL``. To remove them,
  override the ``sign_in`` block of ``adminlte2/partials/_main_header.html``
  and the ``sb_sign_in`` block of ``adminlte2/partials/_main_sidebar.html``
  with empty blocks (see :ref:`templates/templates:The Sign In Links`).

* **Deprecated: adminlte2_pdq.constants.** Its names still work, return the
  current value, and raise a ``DeprecationWarning`` that names the
  replacement in ``adminlte2_pdq.app_settings``. It will be removed in 0.5.0,
  with the other deprecated names.

Other Changes in 0.4.0
----------------------

* Add support for Python 3.15, with Django 6.1. The package is tested with
  Python 3.7 to 3.15 and Django 3.2, 4.2, 5.2, 6.0, and 6.1.

* Add the :ref:`configuration/home:ADMINLTE2_GROUP_MESSAGES` setting. When
  it is True, the messages of the same level show in one alert, with a line
  between the messages, most severe level first. It is False by default, so messages show as before.

* Documentation: every example on the configuration pages shows a value a
  project would use, and works when copied into ``settings.py``: the
  whitelist and menu examples aren't empty, each whitelist example sets its
  policy, and the ``{True|False}`` placeholders are real values. A test runs
  each example and checks its values.

* Documentation: the screenshots in the menu examples and the function view
  and class view tutorials are taken from the code the docs show, with the
  current version, by the docs screenshot script. The tutorials' screenshots
  show what each user sees with today's rules: with the strict policy,
  logged out users get the login page. The class view tutorial's Sample Form
  view no longer has the same name as the form it uses.

* Documentation: screenshots of dark mode, of
  ``ADMINLTE2_CONSISTENT_COLORS`` off and on, of the color classes, and of a
  color added with ``generate_color_css``.

* Documentation: screenshots of the admin pages, the admin settings, and
  custom admin menu icons. The icon examples are the admin file of the Blog
  app the screenshots use.

* Documentation: screenshots of the date and time widgets, required field
  labels, the phone, range, and color field properties, and the form error
  summary. The field property examples are the forms the screenshots use.

* Documentation: screenshots of the menu building blocks, taken from the
  examples on the page. The sub-tree example's icon is ``fa-folder``, since
  Font Awesome 4.7, which the package uses, has no ``fa-box``.

* Documentation: the quickstart and longstart pages show the home page a new
  project sees at the end of their steps.

* ``override_settings`` works for every ``ADMINLTE2_*`` setting, in the
  package's tests and in a project's. The settings are read through
  ``adminlte2_pdq.app_settings``, which caches each value until a setting
  changes. A whitelist used without its policy still stops the project from
  starting, and also raises ``ImproperlyConfigured`` in a test that overrides
  settings that way.

* Add a ``user_menu_wrapper`` block around the header's user menu, in
  ``adminlte2/partials/_main_header.html``. An empty block removes the user
  menu, with the user's picture, name, and dropdown, and keeps the rest of the
  header (see :ref:`templates/templates:The User Dropdown`).

* Add a sample page for each decorator and mixin, in the default menu's new
  Decorators and Mixins sections: login required, anonymous access, without
  permissions, permission required, permission required one, and both
  permission checks together. Each page shows its view's code, and which
  policies it's for. It's in the menu only under those policies, and is
  handled as a page that doesn't exist under the others. Sample1 and Sample2
  no longer require permissions: like the sample form, they're open to the
  same users as the home page under every policy. See
  :ref:`authorization/policies:Sample Pages`.

* Fix the sidebar showing links to logged-out users for views that Django's own
  ``login_required``, ``permission_required``, or ``user_passes_test``
  decorators, or Django's access mixins, protect, such as the default menu's
  Change Password link. Those views send logged-out users to the login page,
  so the sidebar now hides their links from logged-out users, even when the
  view's route is in a whitelist. See the ``login_required`` key in
  :doc:`menu/building_blocks`.

* Fix the Django admin pages on Django 6.0 and 6.1. Links in the admin's
  content are no longer underlined, the change list's filters are beside the
  results again instead of below them, the add and history buttons are on the
  right, and checkboxes on Django 6.1's forms show again, where Bootstrap's
  ``checkbox`` class moved them out of view. Django 6.1's own form layout, with
  each label above its field, is kept.

* Fix AdminLTE's ``btn-outline`` buttons being white, and unreadable, in
  modals with dark text: ``modal-default``, ``modal-gray``, ``modal-lime``,
  and colors made with ``generate_color_css`` that have dark text. They now
  take the modal's text color. Modals with white text are unchanged.

* Fix the ``showviews`` management command failing with an ``AttributeError``
  when a project sets ``ADMINLTE2_LOGIN_EXEMPT_WHITELIST`` but not
  ``ADMINLTE2_STRICT_POLICY_WHITELIST``, and missing namespaced routes in the
  login whitelist. It looked them up in the strict policy whitelist.

* Fix the ``with_attrs`` and ``with_data`` filters failing with a
  ``TypeError`` when their JSON argument is empty, such as a template variable
  that is an empty string. They now add no attributes.

0.3.1 - Fixes, Footer Version Setting, and Template Examples
============================================================

* The ``with_class`` filter no longer adds a class the field already has, so
  a field rendered twice doesn't get its classes twice, and with no class name
  it no longer adds a trailing space or an empty ``class`` attribute.

* Fix the ``with_inputmask`` filter's default mask. Without an argument, it
  rendered ``'mask':'('(999) 999-9999',)'`` instead of
  ``'mask':'(999) 999-9999'``.

* Fix the admin pages' sidebar adding to the ``ADMINLTE2_MENU_FIRST`` list
  from the template context. A list passed on every request, for example
  from a context processor, grew with each admin page shown.

* Fix admin pages failing with ``NoReverseMatch`` when
  ``ADMINLTE2_INCLUDE_MAIN_NAV_ON_ADMIN_PAGES`` is True, ``ADMINLTE2_MENU``
  isn't set, and the project doesn't include ``adminlte2_pdq.urls``. The main
  menu on admin pages now defaults to the package's menu only when its routes
  are registered, as on other pages.

* Add integrity hashes to the DataTables files that production pages load
  from ``cdn.datatables.net``, as the files from ``cdnjs.cloudflare.com``
  already had, so the browser refuses a file that has changed.

* With the middleware's 403 handling off, the ``permission_required`` and
  ``permission_required_one`` decorators redirect the same way as the
  middleware: anonymous users to the login page, with ``next``, and logged-in
  users to the home route (their ``login_url``), without ``next``. Before,
  both went to the home route with ``next`` set to the page they couldn't
  open.

* Add the :ref:`configuration/home:ADMINLTE2_VERSION` setting, for the
  version shown in the footer. The default is still ``0.1``.

* Documentation: the :doc:`templates/templates` page explains the difference
  between page blocks and blocks in the header, sidebar, and footer
  templates, which a page can't override. It has new examples for the login
  page, a page, a page's stylesheets and scripts, the footer, the user
  dropdown, and the sidebar user panel, each with before and after
  screenshots.

* Under the strict policy, the ``adminlte2_pdq.W001`` system check now lists
  function-based views without a decorator, as it already did class-based
  views without a mixin. It uses the same rules as the middleware's warnings
  when such a view is visited, so it no longer lists views those warnings
  skip, such as the Django admin's. See
  :ref:`authorization/policies:Views Without Permissions`.

* Fix the package's Sample Form page failing with ``ImproperlyConfigured``
  under the login required and strict policies, and the demo CSS pages
  redirecting every user home under the strict policy. Both now work under
  every policy, as the home page does: for everyone under the loose policy,
  and for every logged-in user under the login required and strict policies.
  They are in the default strict policy whitelist. Under the loose policy,
  the Sample Form no longer requires login.

* The middleware's configuration warnings now come after its login check. A
  user who isn't logged in is sent to the login page without them, where
  before some warnings were shown as messages on the login page. Configuration
  errors are still raised for every visitor. See
  :ref:`authorization/policies:Views Without Permissions`.

* Under the strict policy, function-based views without a decorator and
  class-based views without a mixin get the same warning, which names the
  whitelist setting as a fix. Before, class-based views got a different
  warning. In production, both are now logged at the ``ERROR`` level, where
  before only class-based views were.

* Fix the form field filters failing with an ``AttributeError`` on a field
  the form doesn't have, such as ``{{ form.email|with_placeholder:'Email' }}``
  on a form without an ``email`` field. ``fieldtype`` and every ``with_*``
  filter now render nothing when there is no field, as ``with_class`` already
  did, also when filters are chained. A ``None`` variable also renders
  nothing, where ``with_class`` rendered "None". See
  :doc:`templates/template_filters`.

* Fix ``collectstatic`` failing with ``ManifestStaticFilesStorage``, or a
  storage based on it such as WhiteNoise's
  ``CompressedManifestStaticFilesStorage``. AdminLTE's
  ``css/alt/AdminLTE-without-plugins.css`` and ``.min.css`` referenced
  ``../img/boxed-bg.jpg``, which doesn't exist from that folder. They now
  reference the package's copy of the image.

0.3.0 - Dark Mode, Color Classes, Auth Fixes, and Sidebar Trees
===============================================================

Action Needed When Upgrading to 0.3.0
-------------------------------------

* **Changed: a sidebar tree's root link is checked like any other link.**
  Before, a tree was shown only when the user could open a link inside it, and
  its root linked to its page whether or not the user could open that page.
  Now:

  * A user who can open the root's page, but no link inside the tree, sees the
    root as a plain link. Before, the whole tree was hidden, so some users now
    see a link they didn't see before.
  * A user who can open a link inside the tree, but not the root's page, sees
    a root that only expands and collapses the tree, instead of a link to a
    page they can't open.
  * Permission keys on a tree, such as ``permissions``, apply to its root
    link.

  Check that each tree's root page has the permissions intended for it. See
  :ref:`menu/building_blocks:When a Tree Is Shown`.

* **Changed: fuzzy whitelists are checked against the policy.**
  ``ADMINLTE2_LOGIN_EXEMPT_FUZZY_WHITELIST`` now raises
  ``ImproperlyConfigured`` at startup unless ``ADMINLTE2_USE_LOGIN_REQUIRED``
  or ``ADMINLTE2_USE_STRICT_POLICY`` is True, and
  ``ADMINLTE2_STRICT_POLICY_FUZZY_WHITELIST`` unless
  ``ADMINLTE2_USE_STRICT_POLICY`` is True, the same as the exact whitelists.
  Remove these settings from projects, or environments, that don't use the
  matching policy. An empty whitelist is allowed in any mode.

* **Changed: two permission_required_one decorators on one view raise an
  error.** A view can only record one "one of" list, so stacking two
  ``permission_required_one`` decorators now raises ``ImproperlyConfigured``
  when the view is defined. Use one ``permission_required_one`` decorator with
  all of the permissions.

* **Removed: old static file paths.** The package's static files moved into
  ``css/`` and ``js/`` folders under ``adminlte2_pdq/``, and the old paths no
  longer exist. Templates that link an old path get a 404 for that file. The
  package's own templates already use the new paths; update any template in
  your project that links one of these:

  * ``extra-features/extra-features.css``: use
    ``css/extra-colors/color-variables.css``,
    ``css/extra-colors/extra-colors.css``, and
    ``css/extra-features/extra-features.css``.
  * ``extra-features/header-breadcrumb-overlap-fix.css``: now part of
    ``css/extra-features/extra-features.css``.
  * ``extra-features/extra-features.js`` and
    ``extra-features/sidebar-state.js``: use the files of the same name in
    ``js/extra-features/``.
  * ``extra-features/header-breadcrumb-overlap-fix.js``: removed with no
    replacement (see the page header change below). Remove the link.
  * ``conflicts/conflicts.css`` and ``conflicts/conflicts.js``: use
    ``css/conflicts/conflicts.css`` and ``js/conflicts/conflicts.js``.
  * ``conflicts/django-admin-conflicts.css``: use
    ``css/conflicts/django_admin_conflicts.css``.

* **Removed: the** ``adminlte2/demo_css.html`` **template.** The demo CSS
  pages moved to the ``adminlte2_demo_css/`` template folder. Views that
  render the old template should render ``adminlte2_demo_css/home.html``.

* **Deprecated: route setting names.** The package's route settings now use
  the ``ADMINLTE2_`` prefix: ``ADMINLTE2_LOGOUT_URL``,
  ``ADMINLTE2_PASSWORD_RESET_ROUTE``, ``ADMINLTE2_PASSWORD_RESET_DONE_ROUTE``,
  ``ADMINLTE2_PASSWORD_RESET_CONFIRM_ROUTE``,
  ``ADMINLTE2_PASSWORD_RESET_COMPLETE_ROUTE``, ``ADMINLTE2_REGISTER_ROUTE``,
  ``ADMINLTE2_PASSWORD_CHANGE_ROUTE``, ``ADMINLTE2_PASSWORD_CHANGE_DONE_ROUTE``,
  and ``ADMINLTE2_WEBSOCKET_URL``. The old names (``LOGOUT_URL``,
  ``PWD_RESET_ROUTE``, ``REGISTER_ROUTE``, ``PWD_CHANGE``, ``WEBSOCKET_URL``,
  and so on) still work with a deprecation warning and will be removed in a
  future release. Rename them in your settings.

Other Changes in 0.3.0
----------------------

* Fix sidebar trees of anchor links being hidden. In login-required and strict
  mode, a tree whose links were only anchors on its own page (``'url':
  '#section-a'``) was hidden from every user except superusers, because an
  anchor link has no view to take permissions from. An anchor link directly
  inside a tree that links to a page now follows the permissions of that page's
  view. See :ref:`menu/building_blocks:When a Tree Is Shown`.

* Fix sidebar trees starting expanded when they don't hold the current page.
  A tree started expanded when a link in it had a url that the current page's
  url starts with, such as a link to ``/`` or a link with
  ``active_requires_exact_url_match``, even though the link wasn't
  highlighted. A tree now starts expanded only when it is highlighted, and it
  is highlighted when the current page is at any depth inside it, so a tree
  around a nested tree with the current page is highlighted and expanded too.

* Add the
  :ref:`configuration/front_end_styling:ADMINLTE2_CONSISTENT_COLORS`
  setting. When True, the classes that keep Bootstrap's own shades, such as
  ``bg-info``, ``text-danger``, and a focused ``btn-primary``, and AdminLTE's
  darker gray for default boxes and labels, use their color's AdminLTE shades
  instead, so each color name is one color everywhere. The page loads the new
  ``css/extra-colors/consistent-colors.css`` in the new
  ``styles_main_fixes__consistent_colors`` block.

* Add a :doc:`testing` page, on faster password hashing in tests and on
  changing the package's settings in tests.

* Add the :ref:`configuration/authorization:ADMINLTE2_USE_LOGIN_NEXT`
  setting. Set it to False to leave ``next`` out of every login redirect from
  this package's middleware, decorators, and mixins, so every login goes to
  ``LOGIN_REDIRECT_URL``. The security page has a
  :ref:`authorization/security:login redirects` section.

* Add a :doc:`authorization/security` page, on what the authentication and
  authorization protect, and what they don't.

* The sidebar menu now uses ``ADMINLTE2_LOGIN_EXEMPT_FUZZY_WHITELIST`` and
  ``ADMINLTE2_STRICT_POLICY_FUZZY_WHITELIST``, and matches the exact
  whitelists by route name, url name, or path, the same as the middleware.
  Before, it only matched a node's route against the exact whitelists, so it
  could hide links to pages a user was allowed to open.

* An anonymous user who doesn't have a view's permissions, for example on a
  login whitelisted view, is now redirected to the login page, with the view
  as ``next``. Before, they were redirected to the home page with the
  "permission requirements were not met" message, and from there to the login
  page, which then showed the message.

* In strict mode, a view with ``allow_without_permissions`` that is also in
  the login whitelist can now be accessed without login. Before, the decorator
  or mixin still sent anonymous users to the login page, while the sidebar
  showed them the link.

* Stacked ``permission_required`` and ``permission_required_one`` decorators
  now record the permissions of every decorator on the view. Before, only the
  outermost decorator's permissions were recorded, so the sidebar could show a
  link to users who were then denied access.

* Add support for Django 6.0 and 6.1 and Python 3.14. The package is tested
  with Python 3.7 to 3.14 and Django 3.2, 4.2, 5.2, 6.0, and 6.1.

* Extra color classes are now generated from one palette and cover every
  AdminLTE color plus ``default``, ``error``, and ``indigo``: backgrounds
  (``bg-{color}``, ``bg-{color}-active``), text, code tints
  (``code-{color}``), alerts, boxes, buttons, callouts, carousels
  (``carousel-{color}``), dropdown menus (``dropdown-menu-{color}``), labels,
  modals, table rows and cells, bordered tables (``table-border-{color}``),
  and tooltips (``tooltip-{color}``). Classes that AdminLTE or Bootstrap
  already define keep their stock look.

* Colors are CSS custom properties named ``--pdq-{color}-{part}``, defined in
  ``adminlte2_pdq/css/extra-colors/color-variables.css``. Every class of a
  color uses them, including the classes AdminLTE and Bootstrap define, such
  as ``bg-maroon``, ``btn-primary``, and ``label-danger``. Redefine them in
  your own CSS to change a color. Where Bootstrap's classes use Bootstrap's
  own shades, such as a focused ``btn-primary`` or the pale ``bg-info``, those
  shades have their own ``--pdq-{color}-bootstrap-*`` properties.

* Add dark mode: dark versions of the AdminLTE skins, ``skin-blue-dark``,
  ``skin-black-dark``, ``skin-purple-dark``, ``skin-yellow-dark``,
  ``skin-red-dark``, and ``skin-green-dark``. The dark mode CSS is always
  loaded and only applies under a dark skin class, so a page can switch modes
  by changing the body's skin class.

* **The site now follows the browser's light or dark mode by default.** Users
  whose browser or operating system is set to dark mode see the dark version
  of the site's skin. Light mode is unchanged. Set
  ``ADMINLTE2_SKIN_FOLLOW_BROWSER = False`` to always use
  ``ADMINLTE2_SKIN_CLASS``. ``ADMINLTE2_SKIN_CLASS_LIGHT`` and
  ``ADMINLTE2_SKIN_CLASS_DARK`` choose the skins used in each mode. The
  script that follows the browser loads in the new ``skin_follow_browser``
  block of ``adminlte2/base.html``.

* Fix Django admin pages turning black under a light skin when the browser is
  in dark mode, on Django versions before 4.2. Django's ``admin/css/base.css``
  switched the admin's colors to dark from the browser setting; the admin
  pages now keep Django's light colors and let the skin decide, as on Django
  4.2 and later.

* Add the ``generate_color_css`` management command. ``python manage.py
  generate_color_css NAME BASE`` writes a stylesheet for a project's own color,
  with its custom properties and every color class, or, for one of the
  package's color names, new values for every property of that color. It then
  prints how to load the file. See :ref:`demo_css:Generating a color`.

* Existing extra color classes now use AdminLTE's color values:

  * ``*-black``: ``#2b2b2b`` is now ``#111`` (AdminLTE's ``bg-black``).
  * ``*-gray``: ``#b5bbc8`` is now ``#d2d6de`` with ``#000`` text
    (AdminLTE's ``bg-gray``).
  * ``alert-default``, ``callout-default``, and ``tooltip-default`` use the
    ``btn-default`` grey, ``#f4f4f4``.
  * ``alert-primary``, ``callout-primary``, and ``tooltip-primary``:
    ``#337ab7`` is now ``#3c8dbc`` (AdminLTE's primary).
  * Table row, cell, and code tints are computed from each color and keep
    part of its lightness and saturation, so colors that share a hue (navy,
    blue, and primary) stay apart. ``success``, ``info``, ``warning``, and
    ``danger`` use Bootstrap's own pale tints. Header and footer cells of the
    other colors use the solid color. Text on code tints is ``#444``.
  * Button hover colors and callout and modal border colors for the extra
    colors follow AdminLTE's convention (5% and 10% darker).
  * Text on lime is ``#444``.

* Lime backgrounds (``bg-lime``) use dark text instead of white.

* Tooltip colors now work on any element with a ``tooltip-{color}`` class or
  a ``data-tooltip-color`` attribute. Previously they did not apply, because
  AdminLTE creates tooltips inside ``<body>``.

* Add utility classes ``pdq-flex``, ``pdq-flex-row``, ``pdq-flex-column``,
  ``pdq-flex-center``, ``pdq-flex-wrap``, ``pdq-flex-grow``,
  ``pdq-flex-grow-children``, ``pdq-underline``, ``pdq-no-underline``,
  ``pdq-clear-border``, and ``pdq-clear-background``.

* Add ``full-span-link``: an ``<a>`` tag with this class covers its parent
  alert, callout, info box, small box, state widget, or table cell, making the
  whole element clickable.

* The ``wiggle`` animation is turned off for users who prefer reduced motion.

* When the page header and the breadcrumbs don't fit on one line, the
  breadcrumbs move to their own line below the header and show as a bar, as on
  small screens. The layout is now done in CSS, so it also updates when the
  window is resized, and the bar uses the skin's colors, including the dark
  skins. ``extra-features.js`` adds the class
  ``breadcrumb-wrapped`` to the breadcrumbs while they are on their own line.

* The demo CSS page is now a set of pages under ``/demo-css/``: typography,
  widgets, general UI and color palette, alerts, basic and specialized
  buttons, carousels, labels and tooltips, modals, full-span links, standard
  and solid boxes, tables, and forms. The demo pages have their own sidebar
  menu. Its Profile and Samples sections appear only when their routes are
  registered.

* Add the ``ADMINLTE2_DEMO_CSS_COLORS`` setting: the colors shown on the demo
  CSS pages, as ``{name: hex value}``.

* The default home page and the sample pages (Sample1, Sample2, Sample Form)
  start with a message that links to the official AdminLTE 2 demo and to the
  package's Demo CSS pages. Its close button hides it.

* The user's image in the header, the user menu, and the sidebar shows the
  user's initials when they don't have a Gravatar, instead of Gravatar's
  default person image. Users with neither a first nor a last name still get the
  default person image. The ``user_image_initials`` template tag that renders
  it changed:

  * ``size`` now sets the image's width and height (before, it only set the
    size of the image requested from Gravatar). The Gravatar image is
    requested at twice the size.
  * The new ``class_name`` argument adds CSS classes, such as ``img-circle``.
  * It renders a ``<span>`` instead of a ``<div>``, so it can be used inline.
  * Initials are uppercase.

* The first item of the default sidebar menu is now labeled "Dashboard"
  instead of "Home".

* ``adminlte2_pdq.views`` is now a package. Views are still importable from
  ``adminlte2_pdq.views``.

* The ``styles_main_fixes`` template block contains four new blocks:
  ``styles_main_fixes__color_variables``,
  ``styles_main_fixes__extra_colors``,
  ``styles_main_fixes__extra_features``, and
  ``styles_main_fixes__dark_mode``.

* Add the ``ADMINLTE2_STRICT_POLICY_SERVE_403_FUZZY_WHITELIST`` setting. Paths
  that start with an entry in this list raise ``PermissionDenied`` on a failed
  permission check instead of redirecting to the home page.

* Setting ``ADMINLTE2_REDIRECT_TO_HOME_ON_403`` to ``False`` now turns off the
  redirect to the home page for both the middleware and the
  ``PermissionRequiredMixin``. Views without a permission decorator or mixin
  raise ``PermissionDenied``.

* The login redirect now keeps the query string of the requested page in the
  ``next`` parameter, URL-encodes it, and supports a URL name in
  ``LOGIN_URL``.

* A sidebar tree whose root has a route now renders the root as a normal
  link and the expand/collapse caret as a separate element. Clicking the text
  follows the link without starting the tree animation; ctrl-click, middle-click,
  and keyboard navigation work like any other link. The click handler that
  worked around AdminLTE's tree code was removed.

* Fix the default home page's images and charts. The template referenced
  AdminLTE files under ``2.3.7``, which the package doesn't include; it now
  uses the included ``2.3.11`` files. Its chart, map, sparkline, and scroll libraries
  (Chart.js 1.1.1, jQuery Sparkline, jVectorMap 1.2.2, jQuery slimScroll 1.3.8)
  are now included with the package, from AdminLTE 2.3.11's plugins, instead
  of loaded from the adminlte.io demo site.

* Fix the sidebar menu growing on every request when
  ``ADMINLTE2_MENU_FIRST`` is provided through view context.

* Fix a ``KeyError`` when a sidebar tree contains a nested tree without a
  ``route``.

* Fix sidebar nodes being marked active when they should not be.

* Fix ``ADMINLTE2_STRICT_POLICY_SERVE_404_FUZZY_WHITELIST`` matching only exact
  paths instead of path prefixes.

* Fix the 403 production message being shown twice in strict mode for views
  without a decorator.

* Under the login-required and strict policies, an anonymous user who
  requests an unknown URL is now sent to the login page, the same as for a
  page that exists, instead of to the home page and then the login page. The
  response no longer shows which URLs exist, and the 404 message no longer
  appears on the login page. This also applies when
  ``ADMINLTE2_REDIRECT_TO_HOME_ON_404`` is ``False``.

* Add the system check ``adminlte2_pdq.W001``, which lists views that require
  permissions but define none, when ``AuthMiddleware`` is installed. It runs
  with ``manage.py check``, ``runserver``, ``migrate``, and ``manage.py test``.

* In production, a view that requires permissions but defines none no longer
  causes a server error (500). The middleware logs the problem at the
  ``ERROR`` level on the ``adminlte2_pdq.middleware`` logger, and the user
  gets the same response as for any page they can't access: the login page
  when not logged in, otherwise the 403 handling.

* Documentation: new pages for styling and dark mode, the demo CSS classes,
  and the known route settings. Every authorization setting is now listed in
  the authorization configuration page. The menu docs explain when a tree is
  shown and how to make a tree's root a link. The form docs list which forms
  the error summary checks and how to include forms with other names.
  Permissions can be given as a single string, which the decorator, mixin,
  and menu node docs now show.

0.2.1 - Filters, Commands, Messages, 404s, and Tree Nodes
=========================================================

* Add New Template filters

  * ``dict_get`` which allows getting a dict value by key where the key can be
    a variable vs the literal key. Defaults to None if not found.

  * ``multiply`` which allows for multiplying two numbers together.

  * ``divide`` which allows for dividing the first number by the second.

  * ``modulo`` which allows for remainder after dividing the first number by the
    second.

* Update and fix bugs in management commands

  * Update the ``showperms`` command to:

    * Optionally show the **has_perm** text that should be used when testing if a
      user has permissions.

    * Optionally hide the default Django permissions from the output.

  * Update the ``showroutes`` command to allow hiding all admin routes.

  * Fix some bugs that prevented some of the commands from working correctly.

* Update how messages are displayed

  * Breaking Change - The colors for the Info and Debug level messages have
    been swapped. Info is now dark blue and Debug is light blue. This aligns
    better with what users will expect to see.

  * The colors to use for each message are now fully configurable via
    overriding the ``_messages.html`` partial template and changing the class
    to use for each message type.

* Update how 404s work

  * There is a new Whitelist that can be used to whitelist url patterns that
    should return a 404 instead of redirecting to the home page. This is useful
    for non-view endpoints like static files which should just be a 404.

  * Update the default message for 403 and 404s to be a little more vague.
    Detailed messages still exist in the logging and during debugging.

* Add ability to add links for root tree nodes.

  * When this is done, the text is a clickable link and the caret is the
    part that will handle the expansion and collapse of the tree node.

  * If there is no link for the root tree node, then the entire text and
    caret will control the expansion and collapse of the tree node.

* Refactor the main middleware to read better and be organized in a consistent
  way.

* Pylint and Testing Improvements

  * Fix many pylint errors including changing many uses of ``.format`` to
    f-strings.

  * Improve testing to handle testing majority of possible edge cases.

  * Testing now has 100% code coverage

* Update base CSS and JS packages including adminlte2.

* General smaller bugfixes, such as for trailing slashes.


0.2.0 - Internal Auth Logic Rework
==================================

* Overhaul of existing auth logic to be more consistent and reliable.

  * Add support for Django 5.0, 5.1, and 5.2.

  * Middleware, decorator, and mixin logic have been reworked to better align
    with the intended functionality while remaining 100% backward compatible.

  * Testing has been improved to better catch edge cases and ensure full
    alignment with the intended functionality.

* Created project warnings/errors for authentication instances that don't make
  sense.

  * For example, the ``login_required`` decorator will raise a warning when
    used on a view that is login whitelisted. Because functionality is
    effectively being duplicated.

* Two new decorators:

  * ``allow_anonymous_access`` - Usable in STRICT or LOGIN_REQUIRED
    authentication modes, allows a given view to be accessible by any user.
    This state was previously only achievable with whitelists.

  * ``allow_without_permissions`` - Usable in STRICT authentication mode,
    allows a given view to be accessible by any users that are logged in,
    regardless of the permissions they have. This state was previously only
    achievable with whitelists.

* Two new mixins to match above decorators:

  * ``AllowAnonymousAccess`` - Handles the same as the
    ``allow_anonymous_access`` decorator.

  * ``AllowWithoutPermissions`` - Handles the same as the
    ``allow_without_permissions`` decorator.

* General smaller bugfixes, such as for sidebar logic.


0.1.7 - Bugfixes & Quality of Life
==================================

* Updated some templates to allow better control of block tag overriding.

* Several bugfixes, particularly with handling of forms and formsets.


0.1.6 - Bugfix for Default Route Handling in Strict Mode
========================================================

* Correct bug where password change routes were not exempt by default in
  STRICT mode.


0.1.5 - Auth Mode Bugfixes
==========================

* Several bugfixes related to incorrect logic when in LOGIN_REQUIRED or STRICT
  modes.


0.1.4 - Datetime Widget Settings
================================

* Add support for new settings that change what widget is used when
  auto-rendering forms with date, time, and datetime fields.


0.1.3 - Fix Potential Django Front End Conflicts & Add Middleware Auth Hook
===========================================================================

* Fix potential CSS conflicts with Django Admin css.

* Correct block usage naming conventions.

* Add auth hook to middleware handling, to allow for custom methods of
  authenticating users for view access, on a per-site basis.


0.1.2 - Bugfix for Strict Mode Being Too Strict
===============================================

* Fix bug where middleware would unconditionally deny all admin pages.
