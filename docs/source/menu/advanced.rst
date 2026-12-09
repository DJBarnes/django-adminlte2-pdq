Advanced
********


General
=======

This section will cover some advanced concepts for defining your menu.
The full menu definition technically consists of more than just what can be
defined in the settings file. In total, there are 4 main sections of the menu.
They are listed below and are rendered out in the order listed.

* ``ADMINLTE2_MENU_FIRST`` - Manually defined. Must be provided via a template
  context variable.
* ``ADMINLTE2_MENU`` - Manually defined, via either the Django settings or a
  template context variable.
* ``Admin_Menu`` - Automatically generated from installed Apps and models.
  Shown/hidden via a settings toggle. See :doc:`admin` for more details.
* ``ADMINLTE2_MENU_LAST`` - Manually defined. Must be provided via a template
  context variable.

.. note::
   In the below sections, the ``ADMINLTE2_MENU`` section is generally referred
   to as the "main menu", with the other menu sections being supplementary to
   support it.

Some of the topics here will include all 4 parts, while others will focus on
only some of those parts. The advanced topics include:

* :ref:`menu/advanced:moving the menu outside settings`
* :ref:`menu/advanced:making part of the menu dynamic`
* :ref:`menu/advanced:making the entire menu dynamic`
* :ref:`menu/advanced:type checking the menu`


Moving The Menu Outside Settings
================================

More than likely, your menu will grow in size over time and become a little
large to be living directly in the settings file. Although the menu variable
does technically have to live in the settings, some workarounds
allow defining the menu outside of the direct settings file.

The most common approach is to make a separate file that will contain your
menu definition, and then just import that definition in your settings file.


Example
-------

**my_django_project/menu.py**

.. code:: python

    ADMINLTE2_MENU = [
        {
            'text': 'Home',
            'nodes': [
                {
                    'route': 'home',
                    'text': 'Home',
                    'icon': 'fa fa-dashboard',
                },
            ]
        },
    ]

**my_django_project/settings.py**

.. code:: python

    try:
        from .menu import ADMINLTE2_MENU
    except ImportError:
        pass


Making Part Of The Menu Dynamic
===============================

It's possible to make the menu dynamic and generate it from the database (or
some other dynamic data source) on each page load. This is accomplished by
sending the dynamic menu to the template, via the page context.

If the menu is defined in both settings and the context, the context version
will always take precedence and override the settings version.

In addition, two menu sections are specifically meant to be
dynamic, and can only be delivered by a template's context. Those sections are
called ``ADMINLTE2_MENU_FIRST`` and ``ADMINLTE2_MENU_LAST``.


ADMINLTE2_MENU_FIRST and ADMINLTE2_MENU_LAST
--------------------------------------------

The two new menu definitions that can be sent via a template context are
``ADMINLTE2_MENU_FIRST``, and ``ADMINLTE2_MENU_LAST``, which render before or
after all other menu elements, respectively.

To rephrase, the menu sections render in the following order:

* ``ADMINLTE2_MENU_FIRST``
* ``ADMINLTE2_MENU``
* The admin menu (not a variable: the menu generated from the Django admin
  views; see :ref:`menu/admin:Displaying the Admin Menu`)
* ``ADMINLTE2_MENU_LAST``

A practical use for this would be to define the main static menu using
the ``ADMINLTE2_MENU`` setting, and then define dynamic content
for the page via the context for a template, using either the
``ADMINLTE2_MENU_FIRST`` or ``ADMINLTE2_MENU_LAST`` key (or both keys).

You can see an example of this in the
:ref:`menu/examples:Dynamic and Static Menu Example`


Main Menu Via Context
---------------------

If you need the main menu to change dynamically, vs just adding dynamic content
before or after the static menu, you can send a template context variable
called ``ADMINLTE2_MENU`` to the template. This will override the static entry
defined in the Django settings, allowing this section to be dynamically defined
as well.

For an example, look at the
:ref:`menu/examples:Dynamic and Static Menu Example` and pretend that rather
than using the ``ADMINLTE2_MENU_FIRST`` as the context variable in ``views.py``,
you are using ``ADMINLTE2_MENU``.

In a class-based view, set any of the three menu variables in
``get_context_data``. Variables you don't set keep their default:

.. code:: python

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["ADMINLTE2_MENU_FIRST"] = CUSTOM_MENU_FIRST
        context["ADMINLTE2_MENU"] = CUSTOM_MENU
        context["ADMINLTE2_MENU_LAST"] = CUSTOM_MENU_LAST
        return context

When :ref:`configuration/menu:ADMINLTE2_INCLUDE_ADMIN_NAV_ON_MAIN_PAGES` is
True, the admin menu appears below ``ADMINLTE2_MENU`` for staff users and
superusers.

For how to define the menus, see :doc:`building_blocks` and :doc:`examples`.


Making The Entire Menu Dynamic
==============================

If you need your menu to be fully dynamic with zero static content, you may
consider creating a menu context processor that could run on every request.
This can be used to send the needed menu context variable to each and every
template on every single request.

More information about how to make a context processor can be found in the
`Django docs <https://docs.djangoproject.com/en/dev/ref/templates/api/#writing-your-own-context-processors>`_
.


Type Checking the Menu
======================

``adminlte2_pdq.menu.MenuNode`` describes a menu section, separator, tree, or
node: the keys on the :doc:`building_blocks` page and the type of each value.
It's a ``TypedDict``, used by type checkers such as mypy, Pyright, and ty. At
run time a menu is a plain list of dicts, with or without it.

A menu without type hints isn't checked. To have a type checker check your
menu's keys and values, annotate it with ``list[MenuNode]``:

.. code:: python

    from adminlte2_pdq.menu import MenuNode

    ADMINLTE2_MENU: list[MenuNode] = [
        {
            'text': 'Home',
            'nodes': [
                {
                    'route': 'home',
                    'text': 'Home',
                    'icn': 'fa fa-dashboard',  # Type checker error: unknown key "icn".
                },
            ],
        },
    ]

A type checker reads a dict in a variable without a type hint as a plain dict,
which it doesn't accept as a ``MenuNode``. When you build a node in its own
variable, annotate that variable too:

.. code:: python

    home: MenuNode = {'route': 'home', 'text': 'Home', 'icon': 'fa fa-dashboard'}

    ADMINLTE2_MENU: list[MenuNode] = [{'text': 'Home', 'nodes': [home]}]


Your Own Keys
-------------

A type checker reports any key that ``MenuNode`` doesn't have. If your menu
has keys of its own, for example for your own sidebar templates, extend
``MenuNode`` with them and annotate the menu with your type:

.. code:: python

    from adminlte2_pdq.menu import MenuNode


    class MyMenuNode(MenuNode, total=False):
        badge: str


    ADMINLTE2_MENU: list[MyMenuNode] = [
        {'text': 'Home', 'nodes': [{'route': 'home', 'text': 'Home'}]},
    ]

The package's functions accept your type wherever they take a ``MenuNode``.

The ``nodes`` key holds ``MenuNode`` dicts, so a node with your own keys
written directly inside ``nodes`` is checked as a ``MenuNode``, and your keys
are reported. Annotate those nodes with your type in their own variables:

.. code:: python

    inbox: MyMenuNode = {'route': 'inbox', 'text': 'Inbox', 'badge': 'new'}

    ADMINLTE2_MENU: list[MyMenuNode] = [{'text': 'Mail', 'nodes': [inbox]}]
