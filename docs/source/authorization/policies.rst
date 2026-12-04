Authentication and Authorization Policy
***************************************

The **Django-AdminLTE2-PDQ** package comes with built-in functionality to make it
easy to customize and manage various user
:ref:`authorization/policies:authentication` and
:ref:`authorization/policies:authorization`
policies and scenarios.

.. note::

    This functionality is heavily based on the
    `standard Django practices <https://docs.djangoproject.com/en/dev/topics/auth/default/>`_
    to manage view access and user permissions.
    We recommend reviewing that information before reading this section.

.. important::

    Django-AdminLTE2-PDQ provides a middleware that is required for some of the
    available authentication and authorization functionality this package
    provides.

    If you haven't already done so, reference the :ref:`quickstart:quickstart`
    to add this middleware to your middleware list in ``settings.py`` so that
    you can use the full potential of this package.


Authentication
==============

Authentication is the handling of user login, and view access when logged in
or anonymous.

Setting up authentication for the package requires choosing if your site will:

* Require users to be logged in to gain access to the majority of site views.
* Allow anonymous users to see site views by default (this is the default Django
  handling).

If you would like to require that users are logged in to
visit the majority of your site, see the
:ref:`authorization/policies:login required`
section for more information on how to enable that.

Login Required
--------------

If you would like to prevent anonymous users from accessing the majority of
the views in your site, you can require login by
setting the ``ADMINLTE2_USE_LOGIN_REQUIRED`` setting in your ``settings.py``
file to ``True``.

**settings.py**

.. code:: python

    ADMINLTE2_USE_LOGIN_REQUIRED = True

When enabled, the included middleware will redirect all requests made by an
anonymous user to the login page unless the URL that they are trying to access
is explicitly listed in a whitelist.
The default whitelist contains the following standard anonymous routes:

* login - As defined via the ``LOGIN_URL`` setting in ``settings.py``
* logout
* password_reset
* password_reset_done
* password_reset_confirm
* password_reset_complete
* register - As defined via the ``ADMINLTE2_REGISTER_ROUTE`` setting in
  ``settings.py``

The middleware also never checks the paths of static files (``STATIC_URL``),
media files (``MEDIA_URL``), websockets (``ADMINLTE2_WEBSOCKET_URL``, default
``/ws/``), and ``/favicon.ico``. A ``MEDIA_URL``, ``STATIC_URL``, or websocket
URL of ``/`` is ignored, so it doesn't exempt the whole site. See the note
below.

If you would like to add additional routes to this list, you can do so by
adding either the route name or URL for the endpoint to the
``ADMINLTE2_LOGIN_EXEMPT_WHITELIST`` setting in your ``settings.py`` file.

**settings.py**

.. code:: python

    ADMINLTE2_LOGIN_EXEMPT_WHITELIST = [
        'two_factor_confirm',  # url_name of route to two factor confirmation
    ]

.. tip::

    If the majority of your routes do not require being logged in and you only
    have a handful of routes that do, it is better to leave the
    ``ADMINLTE2_USE_LOGIN_REQUIRED`` undefined or set to ``False`` and instead
    use the
    :ref:`authorization/function_views:login required decorator` or
    :ref:`authorization/class_views:login required mixin` on the specific
    views that do require being logged in.

.. note::

    ``MEDIA_URL`` is only exempt from the login check when it is set. Django's
    default ``MEDIA_URL`` is ``''``, the blank string, which Django turns into
    the root URL ``'/'``. The middleware ignores a ``MEDIA_URL`` of ``'/'``, so
    with the default, media files go through the login check, and anonymous
    users can't load them when login is required.


Authorization
=============

Authorization is the handling of user view access, based on the permissions
and groups of a given logged in user.

Setting up authorization for the package requires
:ref:`authorization/policies:choosing a policy` and then properly using
:ref:`authorization/function_views:Decorators` or
:ref:`authorization/class_views:Mixins`
provided by this package to set permissions on various views.

Setting the permissions on the view with the
:ref:`authorization/function_views:Decorators` and
:ref:`authorization/class_views:Mixins`
provided by this package will prevent a user from accessing a view that
they do not have permission to. Just like the ones provided by
`Django <https://docs.djangoproject.com/en/dev/topics/auth/default/#limiting-access-to-logged-in-users>`_.
But they will additionally dynamically show/hide any menu sidebar links for the
protected view, in the, provided AdminLTE menus.

.. note::

    Within this documentation and in the context of
    :ref:`authorization/policies:choosing a policy` the
    :ref:`authorization/function_views:login required decorator` and
    :ref:`authorization/class_views:login required mixin` are included.
    Although these are not typically considered part of authorization they have
    been included in these sections because they will also handle showing and
    hiding a sidebar link depending on whether or not the user meets the
    criteria of being logged in.

Choosing a Policy
-----------------

The first step in using and configuring authorization for views and sidebar
menu links are to determine what general policy you want to adhere to.
Regardless of whether you have the global
:ref:`authorization/policies:login required`
turned on or off, knowing what type of policy you want to achieve is critical.

Your choices are:

1.  :ref:`authorization/policies:Loose Policy` - Has the following
    characteristics:

    * Majority of sidebar links and associated views are visible to all users.
    * Sidebar links and associated views will still be visible and accessible
      if you set required permissions or the login required criteria on that
      route's view and that user meets the required criteria to access that
      view.
    * Sidebar links and associated views will be hidden / blocked if you set a
      required permission or the login required criteria on that route's view
      and the user does not meet the required criteria to access that view.

    .. warning::

        If you have the global :ref:`authorization/policies:login required`
        setting turned off and you opt for the
        :ref:`authorization/policies:Loose Policy`
        you  will be allowing all users, both logged in and anonymous, access
        to every view on your site that does not have a required permission
        or the login required criteria defined on the view.


2.  :ref:`authorization/policies:Strict Policy` - Has the following
    characteristics:

    * Majority of sidebar links and associated views are hidden to all users.
    * Sidebar links and associated views will become visible and accessible if
      you set required permissions or the login required criteria on a route's
      view and the user meets the required criteria.
    * Sidebar links and associated views will become visible and accessible if
      you put the route in an explicit whitelist defined in the settings.

    .. note::

        With the :ref:`authorization/policies:Strict Policy`, if you forget to
        add permissions to a view, the view will be inaccessible to everyone,
        including superusers. Superusers still see its sidebar link.
        This is a good way to ensure that you don't accidentally create
        features that everyone automatically has access to.
        You have to explicitly think about what permissions are required for
        each feature, set them on the view, and then assign the permissions to
        the users that need them before anyone can gain access to it.

A policy only sets the default for views. Any view can change it with a
decorator (:doc:`function_views`) or a mixin (:doc:`class_views`), and
whitelists can exempt routes. Some examples:

* **A mostly public site:** leave the loose policy on. Put a few views behind
  a login, and give management views required permissions.
* **An internal site for one organization:** turn on
  :ref:`authorization/policies:login required`, so every page needs a login.
  Mark the few public views with ``allow_anonymous_access``, and give
  administration views required permissions.
* **A site with separate departments:** use the strict policy, so each view
  needs the right permissions. Mark the views every logged-in user may see
  with ``allow_without_permissions``.

Once you have determined what general policy you want to follow, use
the corresponding section to properly set up and configure authorization.
To check who can open each view under your policy, decorators, mixins, and
whitelists, run the :ref:`management_commands:showviews` command.


Sample Pages
------------

The package's sample pages show each decorator and mixin on a working page,
with its code and which policies it's for. They're in the default menu's
Decorators and Mixins sections, with the package's routes (see
:doc:`../quickstart`). Each Decorators page is a function view with the
decorator, and each Mixins page a class view with the mixin.

Some decorators and mixins only work under some policies, so their pages, and
their links, are only there under those policies. Under the others, the page is
handled as a page that doesn't exist.

=======================  ====================================  ==========================================  ======================
Page                     Decorators page                       Mixins page                                 Policies
=======================  ====================================  ==========================================  ======================
Login Required           ``login_required``                    ``LoginRequiredMixin``                      Loose
Anonymous Access         ``allow_anonymous_access``            ``AllowAnonymousAccessMixin``               Login required, strict
Without Permissions      ``allow_without_permissions``         ``AllowWithoutPermissionsMixin``            Strict
Permission Required      ``permission_required``               ``PermissionRequiredMixin`` with            Every policy
                                                               ``permission_required``
Permission Required One  ``permission_required_one``           ``PermissionRequiredMixin`` with            Every policy
                                                               ``permission_required_one``
Both Permission Checks   ``permission_required_one`` and       ``PermissionRequiredMixin`` with both       Every policy
                         ``permission_required``
=======================  ====================================  ==========================================  ======================

The Sample Form, Sample1, and Sample2 pages, in the Samples section, are open
to the same users as the home page under every policy.

The Login Required decorator page, under the loose policy:

.. image:: ../../img/authorization/django-adminlte2-pdq-sample-login-required.webp
    :alt: The Login Required sample page, explaining the decorator and its policies, with function and class view code


Loose Policy
------------

This policy assumes users should be able to see and access all links and views,
by default.

When enabled, all views that do not use one of the included
:ref:`authorization/function_views:Decorators` or
:ref:`authorization/class_views:Mixins` will be accessible to everyone.
Additionally, if the sidebar menu contains an entry for the view, the link to
that view will be visible to everyone.

Views will only be hidden if one of the
:ref:`authorization/function_views:Decorators` or
:ref:`authorization/class_views:Mixins`
are used and the user does not meet the required criteria.
This will both prevent the user from being able to go directly to the view as
well as hide any sidebar link that links to that view.

Refer to the :doc:`../configuration/authorization` section for information about
the specific settings in ``settings.py`` mentioned below.

1.  Ensure that the ``ADMINLTE2_USE_STRICT_POLICY``
    is either not defined in ``settings.py``, or is set to ``False`` if it is
    defined.

    **settings.py**

    .. code:: python

        ADMINLTE2_USE_STRICT_POLICY = False

2.  If you are using function based views, read the :doc:`function_views`
    page and follow the steps in the
    :ref:`authorization/function_views:Loose Decorator Example` section to
    add view permissions that require permission to access.

3.  If you are using class based views, read the :doc:`class_views` page
    and follow the steps in the
    :ref:`authorization/class_views:Loose Mixin Example` section to add
    view permissions that require permission to access.


Strict Policy
-------------

This policy assumes users should have restricted access to links and views, by
default.

The strict policy also turns on :ref:`authorization/policies:login required`.

When enabled, all views that do not use one of the included
:ref:`authorization/function_views:Decorators` or
:ref:`authorization/class_views:Mixins` will redirect logged-in users to the
:ref:`configuration/home:adminlte2_home_route`, and anonymous users to the login
page, unless the route or url that they are trying to access is explicitly
listed in a whitelist.
The default permission whitelist contains the default login whitelist, as well
as the password change routes, the
:ref:`configuration/home:adminlte2_home_route`, and the package's own pages:

* login - As defined via the ``LOGIN_URL`` setting in ``settings.py``
* logout
* password_reset
* password_reset_done
* password_reset_confirm
* password_reset_complete
* password_change
* password_change_done
* register - As defined via the ``ADMINLTE2_REGISTER_ROUTE`` setting in
  ``settings.py``
* home - As defined via the ``ADMINLTE2_HOME_ROUTE`` setting in ``settings.py``
* adminlte2_pdq:sample_form, adminlte2_pdq:sample1, adminlte2_pdq:sample2, and
  the :doc:`../demo_css` pages
  (adminlte2_pdq:demo-css and the other adminlte2_pdq:demo-css-* routes)

The permission whitelist exempts routes from the permission checks only. They
still require login, unless they are also in the login whitelist.

The middleware also never checks the paths of static files (``STATIC_URL``),
media files (``MEDIA_URL``), websockets (``ADMINLTE2_WEBSOCKET_URL``, default
``/ws/``), and ``/favicon.ico``. A ``MEDIA_URL``, ``STATIC_URL``, or websocket
URL of ``/`` is ignored, so it doesn't exempt the whole site. See the note
below.

.. important::

    The Home route is included in the whitelist because we believe that there
    should be at least one view that a logged in user can access after logging
    in.
    Even if they do not have any required permissions to see anything else on the site.
    The alternative would be to send them to the login page after a successful
    login, which we believe, even with messages, would be confusing to the
    user.

.. note::

    ``MEDIA_URL`` is only exempt from the login check when it is set. Django's
    default ``MEDIA_URL`` is ``''``, the blank string, which Django turns into
    the root URL ``'/'``. The middleware ignores a ``MEDIA_URL`` of ``'/'``, so
    with the default, media files go through the login check, and anonymous
    users can't load them when login is required.

Additionally, if a view does have required permissions defined on the view,
and the user doesn't have them, they will be redirected to the
:ref:`configuration/home:adminlte2_home_route`
route. An anonymous user who doesn't have a view's permissions, for example on
a view in the login whitelist, is redirected to the login page instead, since
they may have the permissions once logged in.

A view with ``allow_without_permissions`` requires login but no permissions.
If its route is also in the login whitelist
(``ADMINLTE2_LOGIN_EXEMPT_WHITELIST`` or
``ADMINLTE2_LOGIN_EXEMPT_FUZZY_WHITELIST``), it requires neither, so anyone can
access it, and the sidebar shows its link to anonymous users.



Refer to the :doc:`../configuration/authorization` section for information about
the specific settings in settings.py mentioned below.

1.  Ensure that the ``ADMINLTE2_USE_STRICT_POLICY``
    is defined in ``settings.py`` and is set to ``True``.

    **settings.py**

    .. code:: python

        ADMINLTE2_USE_STRICT_POLICY = True

2.  If you are using function based views, read the :doc:`function_views`
    page and follow the steps in the
    :ref:`authorization/function_views:Strict Decorator Example` section
    to add view permissions that require permission to access.

3.  If you are using class based views, read the :doc:`class_views` page
    and follow the steps in the
    :ref:`authorization/class_views:Strict Mixin Example` section to add
    view permissions that require permission to access.

4.  Add any routes that do not require specific permissions and should
    be available to every logged-in user to the
    ``ADMINLTE2_STRICT_POLICY_WHITELIST`` in ``settings.py``, or use the
    ``allow_without_permissions`` decorator or mixin on their views. To make a
    route available to anonymous users as well, also add it to
    ``ADMINLTE2_LOGIN_EXEMPT_WHITELIST``, or use ``allow_anonymous_access``.

    **settings.py**

    .. code:: python

        ADMINLTE2_STRICT_POLICY_WHITELIST = [
            'tutorial'  # url_name of the route to the tutorial view.
        ]

Handling 404s and 403s
**********************

This section explains how the package handles 404 and 403 errors by default.
Additionally, it shows what options are available if you would like to do
something different than the default package behavior.

Views Without Permissions
=========================

A view that requires permissions but does not define any can't be accessed
by any user. This happens when a view uses ``permission_required`` (or a
permission mixin) without listing permissions, or when a view under the strict
policy has no decorator or mixin and no whitelist entry.

The package reports these views in four ways:

* **System check:** ``manage.py check``, ``runserver``, ``migrate``, and the
  test runner list each such view as warning ``adminlte2_pdq.W001``. This needs
  no setup: it runs whenever the package and ``AuthMiddleware`` are installed.
  It uses the same rules as the warnings below, so under the strict policy it
  lists function-based views without a decorator and class-based views without
  a mixin. The check doesn't run when ``MIDDLEWARE`` lists a subclass of
  ``AuthMiddleware`` instead, because a subclass's
  ``permission_required_hook(request)`` can open views that the check, which
  has no request, can't know about.
* **The showviews command:** :ref:`management_commands:showviews` lists them
  in its "No One" section, with the other views by who can open them.
* **Development:** when ``DEBUG`` is True, visiting the view shows a warning
  message and writes a ``RuntimeWarning``.
* **Production:** when ``DEBUG`` is False, visiting the view logs the problem
  at the ``ERROR`` level on the ``adminlte2_pdq.middleware`` logger. The user
  gets the same response as for any page they can't access: the 403 handling.

The warning message and the log entry come after the login check. A user who
isn't logged in is sent to the login page first, without them, because the
reason they can't open the page is that they aren't logged in. The package's
other configuration warnings, such as a view that is in a whitelist and also
has a decorator that does the same thing, work the same way. Configuration
errors (``ImproperlyConfigured``) are raised for every visitor.

To turn off the system check, add it to Django's
``SILENCED_SYSTEM_CHECKS`` setting:

**settings.py**

    .. code:: python

        SILENCED_SYSTEM_CHECKS = ["adminlte2_pdq.W001"]


Handling 404 Errors
===================

404s have a built-in handling behavior. This can be disabled if you
do not want to use it, which will then just use the default Django handling.

Handling 404s with the Built-In Behavior
----------------------------------------

This package comes with built-in behavior to handle 404s, which is on by default
The built-in functionality is to add a warning message via the
`Django messages framework <https://docs.djangoproject.com/en/dev/ref/contrib/messages/>`_
indicating that the page does not exist. When ``DEBUG`` is ``True``, the
message is ``ADMINLTE2_RESPONSE_404_DEBUG_MESSAGE``, which is also logged as a
warning. Otherwise it is ``ADMINLTE2_RESPONSE_404_PRODUCTION_MESSAGE``.
It then redirects to the
:ref:`configuration/home:adminlte2_home_route`
where the user can see the message.

The package does have some exceptions to the above handling of 404s.
If the requested url is part of the **static files**, the **media files**,
the **websocket** URL, a **favicon**, or part of a **special list** in the
settings,
it will do the default Django 404 action by just raising a ``Http404`` error
and allowing Django to handle it.

The special setting that allows you to just raise a ``Http404`` error
is called ``ADMINLTE2_SERVE_404_FUZZY_WHITELIST``.
This setting can be added to ``settings.py`` and must contain a list of
"starts with" patterns that should always be treated as actual 404s vs redirects
to the home page. This is good for requests that might come directly from a
browser via extensions or developer tools and are out of the developers control.
Using this setting will prevent the server from sending back the entire
home page for what should actually be a basic 404 response.

**settings.py**

    .. code:: python

        ADMINLTE2_SERVE_404_FUZZY_WHITELIST = [
            "/.well-known/appspecific/com.chrome.devtools.json",
        ]


Handling 404s Manually
----------------------

If you do not want to use the built-in handling for 404 errors and would like
full control over how to handle them, you should disable the built-in behavior
with the following setting:

**settings.py**

    .. code:: python

        ADMINLTE2_REDIRECT_TO_HOME_ON_404 = False


Handling 403 Errors
===================

403s also have a built-in handling behavior. This can also be disabled if you
do not want to use it, which will then just use the default Django handling.

Handling 403s with the Built-In Behavior
----------------------------------------

To better understand how the built-in 403 handling works, we need
to clarify some things. Permission Denied (403) can be raised primarily in one
of two ways.

1.  You are using the :ref:`authorization/policies:strict policy`
    and you have not defined any permissions on a view that a user is
    trying to access.

2.  Regardless of the :ref:`authorization/policies:strict policy`,
    you have defined some required permissions on a view
    and the user does not meet the required criteria.

When this happens, the package handles it like a 404 instead of returning
Django's 403 response, so the response does not confirm that the page exists.
See :doc:`security` for the limits of this.

Just like the built-in functionality for 404s,
this package comes with built-in behavior to handle 403s, which is also on by
default. The built-in functionality is to also add a warning message via the
`Django messages framework <https://docs.djangoproject.com/en/dev/ref/contrib/messages/>`_
indicating that the user can't access the page. When ``DEBUG`` is ``True``,
the message is ``ADMINLTE2_RESPONSE_403_DEBUG_MESSAGE``, which names the view.
Otherwise it is ``ADMINLTE2_RESPONSE_403_PRODUCTION_MESSAGE``.
It then redirects to the
:ref:`configuration/home:adminlte2_home_route`
where the user can see the message.

For 403s, there is another special setting that allows you to just raise a
``PermissionDenied`` error instead of having the package handle it. The setting
is called ``ADMINLTE2_SERVE_403_FUZZY_WHITELIST``.
This setting can be added to ``settings.py`` and must contain a list of
"starts with" patterns that should always be treated as actual 403s vs redirects
to the home page.

This is good for sections of the project that may handle auth
differently. A good example would be APIs. You might have an app where all
endpoints are located at ``/api/`` and instead of having 403s redirect to the
home page, you want to manually control what happens and send them back a
JSON response that explains the situation in JSON format. Adding ``/api/`` to this
setting will then make it so that all urls that start with ``/api/`` will skip
the built-in 403 handling.

**settings.py**

    .. code:: python

        ADMINLTE2_SERVE_403_FUZZY_WHITELIST = [
            "/api/",
        ]

Handling 403s Manually
----------------------

If you do not want to use the built-in handling for 403 errors and would like
full control over how to handle them, you should disable the built-in behavior
with the following setting:

**settings.py**

    .. code:: python

        ADMINLTE2_REDIRECT_TO_HOME_ON_403 = False

.. note::

    With the built-in handling off, or for a path in
    ``ADMINLTE2_SERVE_403_FUZZY_WHITELIST``, a user without the
    permissions gets Django's ``PermissionDenied`` (a 403 response) for views
    without a decorator or mixin, and for views with ``PermissionRequiredMixin``.
    The ``permission_required`` and ``permission_required_one`` decorators
    redirect to the home route instead, because their ``login_url`` defaults
    to it, unless they are given ``raise_exception=True``.


Customizing the built-in 404 and 403 messages
---------------------------------------------

If you would like to customize the messages that are shown to the user
when using the built-in 404 or 403 handling,
you can set the following settings in ``settings.py``.
This will also allow you to use different messages for 403 errors in the event
that you do not want it to operate the same as 404 errors.

**settings.py**

    .. code:: python

        ADMINLTE2_RESPONSE_404_DEBUG_MESSAGE = "Nothing to see here!"

        ADMINLTE2_RESPONSE_404_PRODUCTION_MESSAGE = "Nothing to see here!"

        ADMINLTE2_RESPONSE_403_DEBUG_MESSAGE = "You lack the power!"

        ADMINLTE2_RESPONSE_403_PRODUCTION_MESSAGE = "You lack the power!"

To show no message, set the message to an empty string. Each message can be
turned off on its own:

**settings.py**

    .. code:: python

        ADMINLTE2_RESPONSE_404_PRODUCTION_MESSAGE = ""

Under the login-required and strict policies, an anonymous user who requests
an unknown URL is sent to the login page, the same as for a page that exists,
and sees no message. After logging in, the user is sent to the requested URL
and gets the 404 handling. This also applies when
``ADMINLTE2_REDIRECT_TO_HOME_ON_404`` is ``False``. Static files, media files,
and ``ADMINLTE2_SERVE_404_FUZZY_WHITELIST`` paths always get
Django's 404 response.

For every message setting and its default, see
:doc:`../configuration/authorization`.


See :doc:`security` for what the policies protect, and what they don't.
