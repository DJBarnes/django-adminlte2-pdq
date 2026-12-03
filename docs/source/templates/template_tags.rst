Template Tags
*************

This package includes some template tags that are designed to add some useful
features to any project.

To use any of the following template tags you first need to load them at the
top of your template.

.. code:: html+django

    {% load adminlte_tags %}


----


render_form_error_summary
=========================

Determine if the context contains forms or formsets that should be
checked for errors, and then add any found errors to the context so they
can be rendered out at the top of the page.

``adminlte2/base.html`` already renders this tag in its ``form_errors`` block.
It checks the context's ``form`` and ``formset``, or the lists
``adminlte2_form_list`` and ``adminlte2_formset_list``. See
:ref:`templates/forms:which forms are checked`.

:Type: ``inclusion``
:Template: ``adminlte2/partials/_form_error_summary.html``

**Example:**

.. code:: html+django

    {% render_form_error_summary %}

render_fields
=============

Render given fields with optional labels vertically.

:param fields_to_render: One or more bound fields, each as its own argument.
:param labels: Whether to use labels for fields. Defaults to True.
:param media: Media that needs to be used in the form. Defaults to None.
:return: Context for the template.

:Type: ``inclusion``
:Template: ``adminlte2/partials/_form.html``

**Example:**

.. code:: html+django

    {% render_fields form.name form.email labels=False %}

render_form
===========

Render a vertical form where fields are always below the label.

:param form: Form to render.
:param labels: Whether to use labels for fields. Defaults to True.
:param media: Media that needs to be used in the form. Defaults to None.
:return: Fields to render.

:Type: ``inclusion``
:Template: ``adminlte2/partials/_form.html``

**Example:**

.. code:: html+django

    {% render_form form %}

render_horizontal_fields
========================

Render given fields with optional labels horizontally.

:param fields_to_render: One or more bound fields, each as its own argument.
:param labels: Whether to use labels for fields. Defaults to True.
:param media: Media that needs to be used in the form. Defaults to None.
:return: Context for the template.

:Type: ``inclusion``
:Template: ``adminlte2/partials/_horizontal_form.html``

**Example:**

.. code:: html+django

    {% render_horizontal_fields form.name form.email %}

render_horizontal_form
======================

Render a horizontal form.

:param form: The form to render.
:param labels: Whether to use labels for fields. Defaults to True.
:param media: Media that needs to be used in the form. Defaults to None.
:return: Context for the template.

:Type: ``inclusion``
:Template: ``adminlte2/partials/_horizontal_form.html``

**Example:**

.. code:: html+django

    {% render_horizontal_form form %}

render_horizontal_formset
=========================

Render a horizontal formset.

:param formset: The formset to render.
:param section_heading: The section header to render.
:return: Context for the template.

:Type: ``inclusion``
:Template: ``adminlte2/partials/_horizontal_formset.html``

**Example:**

.. code:: html+django

    {% render_horizontal_formset formset section_heading %}

get_login_url
=============

Get the login URL from Django's ``LOGIN_URL`` setting, and default to the
``login`` route.

:Type: ``simple``

**Example:**

.. code:: html+django

    {% get_login_url %}

get_logout_url
==============

Get the logout URL from the ``ADMINLTE2_LOGOUT_URL`` setting, and default to
the ``logout`` route.

:Type: ``simple``

**Example:**

.. code:: html+django

    {% get_logout_url %}

get_home_url
============

Get the home URL from the settings and default to the adminlte2_pdq home.

:Type: ``simple``

**Example:**

.. code:: html+django

    {% get_home_url %}

get_logo_text
=============

Get the Logo Text from the settings and default to <b>Admin</b>LTE.
Used internally by the package.

:Type: ``simple``

**Example:**

.. code:: html+django

    {% get_logo_text %}

get_logo_text_small
===================

Get the Small Logo Text from the settings and default to <b>A</b>LTE.
Used internally by the package.

:Type: ``simple``

**Example:**

.. code:: html+django

    {% get_logo_text_small %}

get_version
===========

Get the version shown in the footer from the ``ADMINLTE2_VERSION`` setting. It
is empty when the setting isn't set. Used internally by the package.

:Type: ``simple``

**Example:**

.. code:: html+django

    {% get_version %}

get_skin_class
==============

Get the AdminLTE2 skin-class from the settings and default to skin-blue.
Used internally by the package.

:Type: ``simple``

**Example:**

.. code:: html+django

    {% get_skin_class %}

get_skin_class_light
====================

Get the skin class to use when the skin follows the browser and the browser is
in light mode. Uses the ``ADMINLTE2_SKIN_CLASS_LIGHT`` setting, and defaults to
``ADMINLTE2_SKIN_CLASS``, or its ``-light`` version when that is a dark skin.
Used internally by the package.

:Type: ``simple``

**Example:**

.. code:: html+django

    {% get_skin_class_light %}

get_skin_class_dark
===================

Get the skin class to use when the skin follows the browser and the browser is
in dark mode. Uses the ``ADMINLTE2_SKIN_CLASS_DARK`` setting, and defaults to
the ``-dark`` version of ``ADMINLTE2_SKIN_CLASS``.
Used internally by the package.

:Type: ``simple``

**Example:**

.. code:: html+django

    {% get_skin_class_dark %}

get_skin_follow_browser
=======================

Get whether the skin follows the browser's light or dark mode, from the
``ADMINLTE2_SKIN_FOLLOW_BROWSER`` setting. Defaults to True.
Used internally by the package.

:Type: ``simple``

**Example:**

.. code:: html+django

    {% get_skin_follow_browser %}

get_consistent_colors
=====================

Get whether each color name is one color on every class, from the
``ADMINLTE2_CONSISTENT_COLORS`` setting. Defaults to False.
Used internally by the package.

:Type: ``simple``

**Example:**

.. code:: html+django

    {% get_consistent_colors %}

get_datetime_widget
===================

Get the HTML5 / JS datetime widget from the settings and default to 'native'
This will get the widget to use when showing a DateTime field in a form.
Used internally by the package.

:Type: ``simple``

**Example:**

.. code:: html+django

    {% get_datetime_widget %}

get_date_widget
===============

Get the HTML5 / JS date widget from the settings and default to 'native'
This will get the widget to use when showing a Date field in a form.
Used internally by the package.

:Type: ``simple``

**Example:**

.. code:: html+django

    {% get_date_widget %}

get_time_widget
===============

Get the HTML5 / JS time widget from the settings and default to 'native'
This will get the widget to use when showing a Time field in a form.
Used internally by the package.

:Type: ``simple``

**Example:**

.. code:: html+django

    {% get_time_widget %}


get_avatar_url
==============

Get a gravatar image URL.
If no image is found, gravatar will return an image based on the 'default'
keyword. See http://en.gravatar.com/site/implement/images/ for more info.

This function will get the profile email in this order:

1. The 'email' argument,
2. The 'user' argument if it has an 'email' attribute.

:param user: User that may have an email that can be used for gravatar.
:param email: Email that can be used for gravatar.
:param size: Width and height of the image in pixels. Defaults to 25.
:param default: The image Gravatar returns when the email has no Gravatar.
    Defaults to ``mp``, Gravatar's default person image.

:Type: ``simple``

**Example:**

.. code:: html+django

    <img src="{% get_avatar_url user=request.user size=45 %}" alt="">

user_image_initials
===================

Show the user's Gravatar image, or their initials when they don't have a
Gravatar, or Gravatar's default person image when there are no initials.

The initials are shown on a gray background, covered by the user's Gravatar
image. For users without a Gravatar, Gravatar returns a transparent image, so
the initials show through. The initials come from the first and last name.

The package's header, user menu, and sidebar user panel use this tag for the
user's image.

If the user is passed in, the user will be used for the base information.
Information can be overridden by other keyword arguments.
If the user is NOT passed in, keyword arguments for each piece of information
should be used.

:param user: The user to use for information.
:param email: The email to use for information.
:param initials: The initials to use in place of generated ones.
:param first_name: The first name to use in place of the users.
:param last_name: The last name to use in place of the users.
:param size: Width and height of the image in pixels. Defaults to 25. The
    Gravatar image is requested at twice this size, so it stays sharp on high
    resolution screens.
:param class_name: CSS classes to add to the image, such as ``img-circle``
    for a round image.

:Type: ``inclusion``
:Template: ``adminlte2/partials/_user_image_initials.html``

**Example:**

.. code:: html+django

    {% user_image_initials user=request.user size=45 class_name="img-circle" %}
