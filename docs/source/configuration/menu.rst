Menu Configuration
******************


ADMINLTE2_INCLUDE_MAIN_NAV_ON_ADMIN_PAGES
=========================================

By default, the main navigation (non-admin) menu is not part of the sidebar when
the user is viewing a
`Django Admin page <https://docs.djangoproject.com/en/dev/ref/contrib/admin/>`_.
If you would like users to be able to see all of the main nav links regardless
of what page they are on, set this value to ``True``.

On an admin page, by default, and with this setting ``True``:

.. image:: ../../img/admin/django-adminlte2-pdq-main-nav-on-admin-pages-off.webp
    :alt: An admin page's sidebar with the admin menu only

.. image:: ../../img/admin/django-adminlte2-pdq-main-nav-on-admin-pages-on.webp
    :alt: An admin page's sidebar with the main menu above the admin menu

:Type: ``bool``
:Default: ``False``

Example::

    ADMINLTE2_INCLUDE_MAIN_NAV_ON_ADMIN_PAGES = True


ADMINLTE2_INCLUDE_ADMIN_NAV_ON_MAIN_PAGES
=========================================

By default, the admin navigation menu is not part of the sidebar when the user
is viewing a main navigation
(non-`Django-Admin <https://docs.djangoproject.com/en/dev/ref/contrib/admin/>`_)
page. If you would like users to be able to see all of the admin nav links
regardless of what page they are on, set this value to ``True``.

.. note::

    Only staff users and superusers see the admin section. Staff users see
    only the models they have a permission for.

On a main page, by default, and with this setting ``True``:

.. image:: ../../img/admin/django-adminlte2-pdq-admin-nav-on-main-pages-off.webp
    :alt: A main page's sidebar with the main menu only

.. image:: ../../img/admin/django-adminlte2-pdq-admin-nav-on-main-pages-on.webp
    :alt: A main page's sidebar with the admin menu below the main menu

:Type: ``bool``
:Default: ``False``

Example::

    ADMINLTE2_INCLUDE_ADMIN_NAV_ON_MAIN_PAGES = True


ADMINLTE2_USE_MENU_GROUP_SEPARATOR
==================================

By default, there will be an implicit separator bar rendered between each menu
group.
These groups are, in order: **MENU_FIRST**, **MENU**, the **Admin Menu**, and
**MENU_LAST**.
More information about these groups can be found on the
:doc:`../menu/advanced` page. If you would like to disable this
separator from being automatically rendered, set this value to ``False``.


:Type: ``bool``
:Default: ``True``

Example::

    ADMINLTE2_USE_MENU_GROUP_SEPARATOR = False


ADMINLTE2_MENU
==============

This setting is the definition for the main navigation menu.
There are a lot of options when creating this menu.
See the :doc:`../menu/general_information` and :doc:`../menu/building_blocks`
sections for a detailed explanation of how to create this menu and all of the
available options that can be used.

:Type: ``list``
:Default: the package's demo menu (``adminlte2_pdq.menu.MENU``) when its routes
    are registered, which they are when the project includes
    ``adminlte2_pdq.urls``. Otherwise ``[]``.

Example, with a section that has a link and a tree::

    ADMINLTE2_MENU = [
        {
            "text": "Reports",
            "nodes": [
                {
                    "route": "reports:dashboard",
                    "text": "Dashboard",
                    "icon": "fa fa-dashboard",
                },
                {
                    "text": "Sales",
                    "icon": "fa fa-line-chart",
                    "nodes": [
                        {"route": "reports:monthly_sales", "text": "Monthly", "icon": "fa fa-calendar"},
                        {"route": "reports:yearly_sales", "text": "Yearly", "icon": "fa fa-calendar-o"},
                    ],
                },
            ],
        },
    ]
