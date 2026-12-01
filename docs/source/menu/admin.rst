Admin Menu
**********


Displaying the Admin Menu
=========================

As mentioned previously, the Django-AdminLTE2-PDQ package can
:ref:`Auto-Build an Admin Page menu<menu/general_information:Auto-Built Admin Menu>`.
By default, this will appear on all
`Django Admin pages <https://docs.djangoproject.com/en/dev/ref/contrib/admin/>`_.

An admin page, with the admin menu in the sidebar:

.. image:: ../../img/admin/django-adminlte2-pdq-admin-change-list.webp
    :alt: The admin's post list, with a search, actions, filters, and the admin menu in the sidebar

To configure this admin menu to also show on non-admin pages, refer to
:ref:`configuration/menu:adminlte2_include_admin_nav_on_main_pages`.


Customizing Icons
=================

By default, the admin menu is rendered out with a filled circle
(``fa-circle``) as the icon for each app, and an empty circle (``fa-circle-o``)
for each model.

.. image:: ../../img/admin/django-adminlte2-pdq-admin-icons-default.webp
    :alt: The admin sidebar with circle icons for each app and model

These default icons can be changed via some additional lines in the
corresponding
`Django Admin pages <https://docs.djangoproject.com/en/dev/ref/contrib/admin/>`_
``admin.py`` definition file.


First-party App Example
-----------------------

In this example, a Blog app's icon, and the icons of its Post and Comment
models, are changed to something more useful.

.. note:: The lines that register the models with the Django admin are included for clarity.

**blog/admin.py**

.. literalinclude:: ../../screenshots/examples/blog/admin.py
    :language: python
    :end-before: # Icons for apps this project doesn't own


Third-Party App Example
-----------------------

Setting the icons does not need to be in the ``admin.py`` file for the app it
is configuring.

If you would like to update the icons for apps that you do not control,
such as the **User** and **Group** under the
**Authentication and Authorization** app, you can do that same work as
above, but in any ``admin.py`` file.

In this case, the **User** and **Group** model icons can be configured from
the ``admin.py`` file in our example Blog app.

**blog/admin.py**, below the lines above:

.. literalinclude:: ../../screenshots/examples/blog/admin.py
    :language: python
    :start-after: # Icons for apps this project doesn't own, such as Django's own auth app.

With both examples, the admin menu shows these icons:

.. image:: ../../img/admin/django-adminlte2-pdq-admin-icons-custom.webp
    :alt: The admin sidebar with a newspaper icon for Blog, pencil and comment icons for its models, and user and group icons for the auth app


Admin Home Link
---------------

If you have configured your site to show the Admin Home link in the sidebar,
there will be a link in the sidebar with the ``fa-superpowers`` icon.
You can change the icon for that link as well.

For information on how to enable the Admin Home link see
:ref:`configuration/admin:adminlte2_include_admin_home_link`.

In any ``admin.py`` file, call one additional method on the
**AdminMenu** to set the Admin Home link icon.

.. code:: python

    from adminlte2_pdq.admin_menu import AdminMenu

    ...

    # Update icon for the Admin Home link.
    AdminMenu.set_admin_icon('fa fa-magic')

The same icon is used for the "Admin" tree when
:ref:`configuration/admin:adminlte2_admin_menu_in_tree` is ``True``.


Admin Tri-Cog
=============

By default when viewing a
`Django Admin page <https://docs.djangoproject.com/en/dev/ref/contrib/admin/>`_,
there is a tri-cog icon in the top right corner of the top bar.

This cog can be clicked to show additional information, via a popup sidebar.
Within this sidebar, there will be between zero and three different sections
shown, depending on the value defined for
:ref:`configuration/admin:ADMINLTE2_ADMIN_CONTROL_SIDEBAR_TABS`.

Each of these three sections will show different content. If only one section is
enabled, then it automatically spans the area of the entire sidebar. If more
then one section is displayed, then navigational tabs are automatically created
at the top of the sidebar, to allow easy switching between the displayed
sections.

If all of the tabs are turned off, the entire tri-cog icon and its associated
button will be removed and the user dropdown will shift to the right.

The default behavior is to populate this popup sidebar with the
"Recent Activity" section of the Django admin. The other two sections are hidden
by default.

.. image:: ../../img/admin/django-adminlte2-pdq-admin-control-sidebar.webp
    :alt: The control sidebar open on the admin index, showing the user's recent actions
