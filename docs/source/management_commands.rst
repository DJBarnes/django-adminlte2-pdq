Management Commands
*******************

The package adds four commands to ``manage.py``. They are listed under
``[adminlte2_pdq]`` in ``python manage.py help``, and each one lists its
options with ``--help``:

* :ref:`management_commands:showviews`: who can open each view, and why.
* :ref:`management_commands:showroutes`: every URL of the project.
* :ref:`management_commands:showperms`: every permission in the database.
* :ref:`management_commands:generate_color_css`: the CSS for a new color.


showviews
=========

Lists the project's views by who can open them under the project's policy
and whitelists, and why. Use it to check that each view ends up with the
access you meant, after setting up a policy, adding decorators or mixins, or
changing a whitelist.

.. code:: bash

    python manage.py showviews

A shortened example, under the login required policy, with
``--hide-app-names --show-permissions``:

.. code:: text

    +---------------------+-------------------+--------------------------------------------------+--------------------------+
    | Url Pattern         | Url Endpoint Name | Reason                                           | Permissions              |
    +---------------------+-------------------+--------------------------------------------------+--------------------------+
    +---------------------+-------------------+--------------------------------------------------+--------------------------+
    ===== 2 Views - Anyone ==================================================================================================
    +---------------------+-------------------+--------------------------------------------------+--------------------------+
    | blog/               | blog:index        | login required policy, login whitelist           |                          |
    | accounts/login/     | login             | login required policy, package login whitelist   |                          |
    +---------------------+-------------------+--------------------------------------------------+--------------------------+
    ===== 2 Views - Login Required ==========================================================================================
    +---------------------+-------------------+--------------------------------------------------+--------------------------+
    | blog/<int:pk>/      | blog:post         | login required policy                            |                          |
    | blog/drafts/        | blog:drafts       | Django's own access check, login required policy |                          |
    +---------------------+-------------------+--------------------------------------------------+--------------------------+
    ===== 1 Views - Permissions Required ====================================================================================
    +---------------------+-------------------+--------------------------------------------------+--------------------------+
    | blog/<int:pk>/edit/ | blog:edit         | permission_required decorator                    | all of: blog.change_post |
    +---------------------+-------------------+--------------------------------------------------+--------------------------+

The sections
------------

=====================================  ========================================
Section                                Who can open the view
=====================================  ========================================
Anyone                                 Every visitor, logged in or not.
Login Required                         Logged-in users.
Permissions Required                   Logged-in users with the view's
                                       permissions. ``--show-permissions``
                                       adds a Permissions column with them:
                                       "one of" (at least one) and "all of"
                                       (every one).
No One                                 No user, not even a superuser: the view
                                       requires permissions, but doesn't set
                                       any. The ``adminlte2_pdq.W001`` system
                                       check warns about these views too (see
                                       :ref:`authorization/policies:Views
                                       Without Permissions`).
Configuration Errors                   No one: requesting the view raises
                                       ``ImproperlyConfigured``, because its
                                       decorator or mixin conflicts with the
                                       policy or a whitelist. The Reason column
                                       ends with the error.
Not Available Under This Policy        The package's access sample pages for
                                       the other policies, which are handled as
                                       missing pages (see
                                       :ref:`authorization/policies:Sample
                                       Pages`).
=====================================  ========================================

The reasons
-----------

The Reason column lists everything that gives the view its access:

* **The view's decorator or mixin**, such as ``login_required decorator`` or
  ``PermissionRequiredMixin``.
* **Django's own access check**: Django's ``login_required``,
  ``permission_required``, or ``user_passes_test`` decorator, or one of its
  access mixins, which send logged-out users to the login page whatever the
  policy says. The admin's pages show ``Django admin staff login``.
* **The policy**: ``login required policy`` or ``strict policy``, for views
  without the package's decorators or mixins, and ``loose policy`` for views
  that nothing limits.
* **The whitelists that apply**: ``login whitelist`` and ``strict whitelist``
  for the project's entries, ``package login whitelist`` and ``package strict
  whitelist`` for the package's own routes (such as the login page), and
  ``login fuzzy whitelist`` and ``strict fuzzy whitelist`` for the fuzzy
  whitelists. A whitelist is only listed where it changes the access: the
  login whitelist when the policy or the view requires login, and the strict
  whitelist under the strict policy. For configuration errors, every whitelist
  the view is in is listed.
* **Routes the middleware lets through**: static, media, favicon, and
  websocket routes, and ``RedirectView``.

To change who can open a view, change what its reasons list: its decorator
(:doc:`authorization/function_views`) or mixin
(:doc:`authorization/class_views`), or its whitelist entries
(:doc:`configuration/authorization`). For example, to let anyone open a view
that the login required policy puts in "Login Required", add the
``allow_anonymous_access`` decorator, or add the view to
``ADMINLTE2_LOGIN_EXEMPT_WHITELIST``.

Options
-------

=========================  ====================================================
Option                     Effect
=========================  ====================================================
``--access ACCESS``        Show only the views with this access:
                           ``anyone``, ``login``, ``permissions``,
                           ``no-one``, ``errors``, or ``unavailable``. Can be
                           given more than once.
``--reason TEXT``          Show only the views whose reasons contain the text,
                           in any case. For example, ``--reason whitelist``
                           shows the whitelisted views,
                           ``--reason login_required`` the views with that
                           decorator, and ``--reason policy`` the views that
                           get their access from the policy.
``--hide-admin-routes``    Leave out the admin's URLs.
``--hide-app-names``       Leave out the App Name column.
``--hide-url-patterns``    Leave out the Url Pattern column.
``--hide-url-names``       Leave out the Url Endpoint Name column. It can't be
                           used with ``--hide-url-patterns``: no column would
                           say which URL each row is.
``--show-lookup-strings``  Add a column with each view's import path.
``--show-default-args``    Add a column with each URL's default arguments.
``--hide-reasons``         Leave out the Reason column.
``--show-permissions``     Add a Permissions column with the permissions each
                           view requires. Use it when a view is in the
                           Permissions Required section and you need to know
                           which ones.
=========================  ====================================================

For example, to list the views that no one can open, or that raise an error:

.. code:: bash

    python manage.py showviews --access no-one --access errors

How it decides
--------------

``showviews`` makes the same decisions as ``AuthMiddleware``, with the
middleware's own methods, for an anonymous user and for a logged-in user
without permissions. It needs ``AuthMiddleware``, or a subclass, in the
``MIDDLEWARE`` setting. Without it, the policies and whitelists don't apply,
and the command says so.

It can't include two things that need a request:

* A subclass's ``login_required_hook()`` and ``permission_required_hook()``,
  which can let users in that the command lists as needing login or
  permissions.
* Fuzzy whitelist entries that are longer than the fixed start of a URL with
  arguments. The command matches the fuzzy whitelists against the URL's
  pattern, such as ``/blog/<int:pk>/``, so an entry such as ``/blog/1`` doesn't
  match it.


showroutes
==========

Lists every URL of the project: its app name, its full URL pattern, and its
name, as ``reverse()`` takes it.

.. code:: bash

    python manage.py showroutes

=========================  ====================================================
Option                     Effect
=========================  ====================================================
``--hide-admin-routes``    Leave out the admin's URLs.
``--hide-app-names``       Leave out the App Name column.
``--hide-url-patterns``    Leave out the Url Pattern column.
``--hide-url-names``       Leave out the Url Endpoint Name column. It can't be
                           used with ``--hide-url-patterns``: no column would
                           say which URL each row is.
``--show-lookup-strings``  Add a column with each view's import path.
``--show-default-args``    Add a column with each URL's default arguments.
=========================  ====================================================


showperms
=========

Lists every permission in the database, by app: its content type (the app
label), its name, its codename, and the name to check it with, as in
``user.has_perm("blog.change_post")`` or a decorator's permissions.

.. code:: bash

    python manage.py showperms --hide-default-perms

=========================  ====================================================
Option                     Effect
=========================  ====================================================
``--hide-content-types``   Leave out the Content Type column.
``--hide-names``           Leave out the Name column.
``--hide-codenames``       Leave out the Codename column.
``--hide-has_perm-text``   Leave out the has_perm column.
``--hide-default-perms``   Leave out the add, change, delete, and view
                           permissions that Django creates for every model.
                           This leaves out every permission whose codename
                           starts with ``add_``, ``change_``, ``delete_``, or
                           ``view_``, including a project's own.
=========================  ====================================================


generate_color_css
==================

Writes the CSS for a new color, or new values for one of the package's
colors, to a file to load after the package's CSS:

.. code:: bash

    python manage.py generate_color_css brand '#6610f2'

See :ref:`demo_css:Generating a color` for its options and how to load the
file.
