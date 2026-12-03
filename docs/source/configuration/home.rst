Home Configuration
******************

`Django settings <https://docs.djangoproject.com/en/dev/topics/settings/>`_ can
be used to customize and control the overall look, feel, and functionality of
the **Django-AdminLTE2-PDQ** package.

All settings are listed here for reference, even though some of these settings
(such as the :doc:`../menu/general_information` and
:doc:`Authorization <../authorization/policies>`) can become quite complex,
to the point that they have dedicated documentation pages to better explain
the full extent of these settings.

Version 0.5.0 removed some old setting names, which the package no longer
reads. Django's system check lists any that a project still sets, as warning
``adminlte2_pdq.W002``, with the new name. See :doc:`../version_history`.

Some of the old names, such as ``LOGOUT_URL`` and ``WEBSOCKET_URL``, are
generic. If a project uses one for something else, turn off the warning with
Django's ``SILENCED_SYSTEM_CHECKS`` setting:

**settings.py**

    .. code:: python

        SILENCED_SYSTEM_CHECKS = ["adminlte2_pdq.W002"]


----


Base Configuration
==================

For the login, logout, password, and registration route settings, see
:doc:`known_routes`.

ADMINLTE2_HOME_ROUTE
--------------------

Set the "Home" route for your project. This tells the package where to redirect
users when they click a link that is designed to take the user home.

:Type: ``string``
:Default: ``adminlte2_pdq:home``

Example::

    ADMINLTE2_HOME_ROUTE = 'dashboard'


----


Logo, Footer & Skin Color Configuration
=======================================

ADMINLTE2_LOGO_TEXT
-------------------

Set the Logo text for your site. This will be shown in the top left of the top
bar, when the sidebar is expanded.

.. note::

    If you would like to include HTML in your text, you will need to import
    and use ``mark_safe`` from ``django.utils.safestring``. Otherwise, your
    HTML will be escaped.

:Type: ``string``
:Default: ``<b>Admin</b>LTE``

Example::

    ADMINLTE2_LOGO_TEXT = 'My Awesome Site'


ADMINLTE2_LOGO_TEXT_SMALL
-------------------------

Set the small Logo text for your site. This will be shown in the top left of the
top bar, when the sidebar is collapsed.

.. note::

    If you would like to include HTML in your text, you will need to import
    and use ``mark_safe`` from ``django.utils.safestring``. Otherwise, your
    HTML will be escaped.

:Type: ``string``
:Default: ``<b>A</b>LTE``

Example::

    ADMINLTE2_LOGO_TEXT_SMALL = 'MAS'


ADMINLTE2_VERSION
-----------------

Set the version shown on the right of the footer, such as your project's
release number. When it isn't set, the footer shows no version. To change the
footer in other ways, see :ref:`templates/templates:The Footer`.

:Type: ``string``
:Default: ``""`` (no version)

Example::

    ADMINLTE2_VERSION = '2.4.1'


ADMINLTE2_SKIN_CLASS
--------------------

Set the skin class to use for the site. Valid skin classes can be found on the
`AdminLTE documentation <https://adminlte.io/themes/AdminLTE/documentation/>`_
page.

The package adds a dark version of each AdminLTE skin color:
``skin-blue-dark``, ``skin-black-dark``, ``skin-purple-dark``,
``skin-yellow-dark``, ``skin-red-dark``, and ``skin-green-dark``.

By default the site follows the browser's light or dark mode, and this setting
is the starting point for the light and dark skins. It is used as-is when
browser following is off. See :ref:`configuration/front_end_styling:Dark Mode`.

:Type: ``string``
:Default: ``skin-blue``

Example::

    ADMINLTE2_SKIN_CLASS = 'skin-green-light'


ADMINLTE2_SKIN_FOLLOW_BROWSER
-----------------------------

Whether the site follows the browser's light or dark mode setting. When
``True``, a script that runs before the page is drawn replaces the skin class
with :ref:`configuration/home:ADMINLTE2_SKIN_CLASS_LIGHT` or
:ref:`configuration/home:ADMINLTE2_SKIN_CLASS_DARK`. When
``False``, the site always uses :ref:`configuration/home:ADMINLTE2_SKIN_CLASS`.

:ref:`configuration/home:ADMINLTE2_SKIN_CLASS` is also used when the browser
has JavaScript turned off.

:Type: ``bool``
:Default: ``True``

Example::

    ADMINLTE2_SKIN_FOLLOW_BROWSER = False


ADMINLTE2_SKIN_CLASS_LIGHT
--------------------------

The skin class to use when following the browser and the browser is in light
mode. The value is used as given, so it can be any skin class.

:Type: ``string``
:Default: :ref:`configuration/home:ADMINLTE2_SKIN_CLASS`, or its ``-light``
    version when that is a dark skin (``skin-blue-dark`` becomes
    ``skin-blue-light``)

Example::

    ADMINLTE2_SKIN_CLASS_LIGHT = 'skin-blue-light'


ADMINLTE2_SKIN_CLASS_DARK
-------------------------

The skin class to use when following the browser and the browser is in dark
mode. The value is used as given, so it can be any skin class.

:Type: ``string``
:Default: the ``-dark`` version of the
    :ref:`configuration/home:ADMINLTE2_SKIN_CLASS` color (``skin-blue``
    becomes ``skin-blue-dark``)

Example::

    ADMINLTE2_SKIN_CLASS_DARK = 'skin-purple-dark'


----


Messages Configuration
======================

ADMINLTE2_GROUP_MESSAGES
------------------------

Whether the messages of the same level, such as all the errors, show in one
alert, with a line between the messages, instead of one alert per message. The
alerts are ordered from the most severe level to the least: errors, warnings,
successes, infos, and debug messages. A level with one message looks the same
as without grouping.

The messages come from the
`Django messages framework <https://docs.djangoproject.com/en/dev/ref/contrib/messages/>`_,
and show at the top of every page.

The same messages, by default:

.. image:: ../../img/configuration/django-adminlte2-pdq-messages-separate.webp
    :alt: Seven messages, each in its own alert, in the order they were added

And with ``ADMINLTE2_GROUP_MESSAGES = True``:

.. image:: ../../img/configuration/django-adminlte2-pdq-messages-grouped.webp
    :alt: The same messages in four alerts, one per level, with the errors first

.. note::

    A project that overrides a ``message_*`` block of
    ``adminlte2/partials/_messages.html``, or
    ``adminlte2/partials/_message.html``, should also show
    ``message_list`` when it is set: with grouping on, ``message`` is the
    level's first message, and ``message_list`` holds all of the level's
    messages when there are two or more.

:Type: ``bool``
:Default: ``False``

Example::

    ADMINLTE2_GROUP_MESSAGES = True
