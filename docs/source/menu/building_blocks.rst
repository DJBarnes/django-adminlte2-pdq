Building Blocks
***************

The menu is built using a combination of the following 4 types of
building blocks:

* Section_
* Separator_
* Node_
* Tree_


----


Section
=======

A section is a grouping of other related navigational elements. Technically,
a section is simply a Python dictionary, with a specific set of expected values.

A section will consist of section text and the nodes that make up the rest of
the section. The section, including its header, is shown only when the user can
see at least one link in it (see `When a Tree Is Shown`_), so a section needs
nodes. Without text, the section has a blank header. To separate sections with a
line, use a separator_.


----


Section Keys
------------

The following are accepted keys used when defining a section menu block.


**text**

A string that represents the section text that a user will see.

:Key: ``text``
:Type: ``string``
:Required: ``False``


**nodes**

A list of node_ dictionaries that will render out each sidebar link,
and/or a tree_ definition that contains additional nodes to render links.

:Key: ``nodes``
:Type: ``list``
:Required: ``False``


Section Example
---------------

.. code:: python

    {
        'text': 'Home',
        'nodes': [
            {
                'route': 'adminlte2_pdq:home',
                'text': 'Home',
                'icon': 'fa fa-dashboard',
            },
        ],
    }

As the only section in the sidebar:

.. image:: ../../img/menu/django-adminlte2-pdq-menu-section.webp
    :alt: A sidebar with a Home section header and a Home node


----


Separator
=========

A separator is a physical line separating one section from the next.

Technically, this is a section_ block with very specific properties. It has no
text or node keys, and instead has a key called ``separator`` that is set to
``True``.


----


Separator Keys
--------------

The following are required keys used when defining a separator menu block.


**text**

A blank string.

:Key: ``text``
:Type: ``string``
:Required: ``True``


**nodes**

An empty list. Separators don't use it.

:Key: ``nodes``
:Type: ``list``
:Required: ``False``


**separator**

Defined as ``True``.

:Key: ``separator``
:Type: ``bool``
:Required: ``True``


Separator Example
-----------------

.. code:: python

    {
        'text': '',
        'nodes': [],
        'separator': True,
    }

Between the section example and a section with the tree example, the separator
is the line above the Samples section:

.. image:: ../../img/menu/django-adminlte2-pdq-menu-separator.webp
    :alt: A sidebar with a line between the Home section and the Samples section


----


Node
====

A node is a python dictionary that will create a clickable sidebar link. This
includes a name and an icon in the sidebar.


----


Node Keys
---------

The following are accepted keys used when defining a node menu block.


**route**

A valid Django route. If you are scaffolding your menu out and do
not have a valid route yet, just enter a ``#`` as a placeholder.

:Key: ``route``
:Type: ``string``
:Required: ``True``


**route_args**

Any required args needed to be able to reverse the route.

:Key: ``route_args``
:Type: ``list``
:Required: ``False``


**route_kwargs**

Any required kwargs needed to be able to reverse the route.

:Key: ``route_kwargs``
:Type: ``dict``
:Required: ``False``


**text**

A string that represents what will be rendered for the user to see.

:Key: ``text``
:Type: ``string``
:Required: ``False``


**icon**

Either a `Font-Awesome 4 <https://fontawesome.com/v4/icons/>`_ or
`Font-Awesome 5 <https://fontawesome.com/v5/search?m=free>`_ set of CSS classes.
All required classes needed to make the icon show up must be listed.

:Key: ``icon``
:Type: ``string``
:Required: ``False``


**hook**

An optional string that represents the name of a fully qualified function.
This function will be called to return the text to render for the node.
This allows the ability to dynamically create the node's text.

:Key: ``hook``
:Type: ``string``
:Required: ``False``

.. note::

    Django-AdminLTE2-PDQ will try to import the value for this key as a function
    and then invoke the function and use its results as the text for the node.

    The function is called with the template context as the ``context``
    keyword argument, plus the node's ``hook_args`` and ``hook_kwargs``, if
    set: ``function(*hook_args, context=context, **hook_kwargs)``.

    The function should return either a string that will be used for both the
    text and the title text of the node, or a 2-tuple with string values for
    both text and title separately.

    A returned string of exactly two characters is read as a 2-tuple, so its
    first character becomes the text and its second the title. Return a
    2-tuple for two-character text.


**hook_args**, **hook_kwargs**

Positional and keyword arguments to pass to the ``hook`` function.

:Key: ``hook_args``, ``hook_kwargs``
:Type: ``list``, ``dict``
:Required: ``False``

.. tip::

    This hook is best used for making a few nodes in an otherwise static menu
    dynamic. If you need a lot of dynamic nodes, the information in the
    :doc:`advanced` section might be more useful.


**url**

An optional string representing the URL for the link. If provided, it will take
precedence over the URL generated from the required route key.

:Key: ``url``
:Type: ``string``
:Required: ``False``

.. warning::

    This key is generally reserved for providing external URLs.

    When defining internal URLs, it is **strongly** recommended that you avoid
    this key and instead, use the node's route key.

.. note::

    If you decide to use the ``url`` key, you must still provide the route key with
    a value of ``"#"`` as well since the sidebar is expecting that every node
    will have a route key.

    Additionally, if this key is used, it will take precedence over the route key.

.. tip::

    This ``url`` key is useful if you need to link to an external website rather
    then an internal link. External links must define any permissions directly
    on the node as there is no associated view to be able to pull permissions
    from. See the :doc:`../authorization/policies` page for more information.


**permissions**

An optional list of permissions as strings, or a single permission as a
string. The user must have all listed permissions to see the node.

:Key: ``permissions``
:Type: ``list`` or ``string``
:Required: ``False``

.. warning::

    In general, you should use the functionality defined on the
    :doc:`Authorization <../authorization/policies>` pages to add permissions
    to a view rather than directly to a node. Defining the permissions directly
    on the view will handle both:

    * Hiding a node in the sidebar.
    * Preventing direct URL navigation, without the need to additionally set the
      permissions on this node key.

    This key will **NOT** fully protect the link that the node is associated
    with.

.. tip::

    This key may be useful when you have an external link that needs to also
    be shown or hidden based on a list of permissions.


**one_of_permissions**

An optional list of permissions as strings, or a single permission as a
string. The user must have at least one of these in order to see the node.

:Key: ``one_of_permissions``
:Type: ``list`` or ``string``
:Required: ``False``

.. warning::

    In general, you should use the functionality defined on the
    :doc:`Authorization <../authorization/policies>` pages to add permissions
    to a view rather than directly to a node. Defining the permissions directly
    on the view will handle both:

    * Hiding a node in the sidebar.
    * Preventing direct URL navigation, without the need to additionally set the
      permissions on this node key.

    This key will **NOT** fully protect the link that the node is associated
    with.

.. tip::

    This key may be useful when you have an external link that needs to also
    be shown or hidden based on a list of permissions.


**login_required**

An optional key on the node specifying whether a user must be logged in to
the system to see the node.

:Key: ``login_required``
:Type: ``bool``
:Required: ``False``

.. warning::

    In general, you should use the functionality defined on the
    :doc:`Authorization <../authorization/policies>` pages to add a login
    required criteria to a view, rather than directly to a node. Defining
    login_required on the view will handle both:

    * Hiding a node in the sidebar.
    * Preventing direct URL navigation without the need to additionally define
      that login is required on this node.

    This key will **NOT** fully protect the link that the node is associated
    with.

.. tip::

    This key may be useful when you have an external link that needs to also
    be shown or hidden based on the user being logged in.

.. note::

    A node that links to a view protected by Django's own ``login_required``,
    ``permission_required``, or ``user_passes_test`` decorator, or by one of
    Django's access mixins such as ``LoginRequiredMixin``, is hidden from
    logged-out users. Those views send logged-out users to the login page, so
    this applies even when the view's route is in a whitelist. Django's
    password change page is one, so the default menu's Change Password link
    shows only to logged-in users.

    The sidebar can't read the permissions that Django's ``permission_required``
    needs. To hide those links from logged-in users without the permissions,
    use the package's decorators and mixins, or set ``permissions`` on the node.

    Setting ``login_required`` or ``allow_anonymous_access`` on the node
    overrides this.


**allow_anonymous_access**, **allow_without_permissions**

Optional keys on the node, with the same meaning as the decorators and mixins
of the same name (see :doc:`../authorization/policies`). They are mostly
useful for nodes with an external ``url``, which have no view to take the
settings from:

* In login-required and strict mode, an external link is hidden from anonymous
  users unless it sets ``allow_anonymous_access``.
* In strict mode, an external link without ``permissions`` or
  ``one_of_permissions`` is hidden unless it sets
  ``allow_without_permissions`` or ``allow_anonymous_access``, or ``'#'`` is in
  ``ADMINLTE2_STRICT_POLICY_WHITELIST``.

:Key: ``allow_anonymous_access``, ``allow_without_permissions``
:Type: ``bool``
:Required: ``False``


**class**

Extra CSS classes for the node's link.

:Key: ``class``
:Type: ``string``
:Required: ``False``


**attributes**

Extra HTML attributes for the node's link, such as ``{'target': '_blank'}``.

:Key: ``attributes``
:Type: ``dict``
:Required: ``False``


**active_requires_exact_url_match**

The link is highlighted as active only when the current page's URL is exactly
the link's URL. Otherwise it is active when the current URL starts with the
link's URL (see `Active Links`_).

:Key: ``active_requires_exact_url_match``
:Type: ``bool``
:Required: ``False``


Node Example
------------

.. code:: python

    {
        'route': 'adminlte2_pdq:home',
        'text': 'Home',
        'icon': 'fa fa-dashboard',
    }


Complex Node Example
--------------------

**Node**

.. code:: python

    {
        'route': '#',
        'text': 'Github',
        'icon': 'fa fa-github',
        'url': 'https://github.com',
        'hook': 'core.utils.github_link_text',
        'permissions': ['core.is_developer'],
    }

**core/utils.py**

.. code:: python

    def github_link_text(context):
        """Custom GitHub link text."""
        text = 'GitHub'
        if context['user'].is_staff:
            text = 'GitHub (staff)'
        return text


----


Tree
====

A tree is a python dictionary that will create an expandable entry with text
and an icon in the sidebar. In addition, the tree will contain other nodes
and/or trees as the children of the tree.

Trees can make a very large menu fit into a smaller space by utilizing the
ability to expand and collapse each tree section.


When a Tree Is Shown
--------------------

The sidebar only shows links that the user can open. A tree's root, when it is
a link (see the ``route`` and ``url`` `Tree Keys`_), and the links inside the
tree are checked separately. Each one follows the same rules as any other
node: the permissions of the view it points to (see
:doc:`../authorization/policies`), or its own ``permissions``,
``one_of_permissions``, ``login_required``, and other permission keys (see
`Node Keys`_), and the whitelists.

=========================================  ==================================
The user can open                          The sidebar shows
=========================================  ==================================
The root, and at least one link inside     The tree, with its root as a link
At least one link inside, but not the      The tree, with a root that only
root, or the root isn't a link             expands and collapses it
The root, but no link inside               The root as a plain link, without
                                           the tree
Neither                                    Nothing
=========================================  ==================================

So the sidebar never shows an empty tree, a tree of links the user can't open,
or a root link to a page the user can't open.

* A nested tree counts as a link inside its outer tree when the user can open
  its root or a link inside it, so the outer tree is shown with the nested
  tree's root as a plain link.
* An anchor link, with ``'route': '#'`` and a ``url`` such as
  ``'#section-a'``, points inside the page that its tree links to. It follows
  the permissions of that page's view, as if its ``url`` were
  ``'/my-page/#section-a'``, and still links to ``#section-a``. This applies to
  the anchor links directly inside a tree whose ``route`` or ``url`` is a page
  on the site. Elsewhere, an anchor link has no view, the same as an external
  link (see the ``allow_anonymous_access`` and ``allow_without_permissions``
  keys).

  For example, in strict mode, the users who can open the ``my_page`` view see
  this tree and both of its links:

  .. code:: python

      {
          'route': 'my_app:my_page',
          'text': 'My Page',
          'icon': 'fa fa-file',
          'nodes': [
              {'route': '#', 'text': 'Section A', 'url': '#section-a'},
              {'route': '#', 'text': 'Section B', 'url': '#section-b'},
          ],
      }
* Superusers see every tree, with its root as a link.
* Sections follow the same rule: a section and its header are shown only when
  the user can see at least one link in the section, a tree's root included.

A tree starts expanded when it is highlighted as active (see `Active
Links`_), so the user sees where they are in the menu. Other trees start
collapsed.

A tree must contain at least one node. A tree with an empty ``nodes`` list
raises ``KeyError`` when the menu is rendered for a user who isn't a
superuser.


Active Links
------------

A link is highlighted as active when the current page's URL starts with the
link's URL. A link to ``/``, or a node with
``active_requires_exact_url_match``, is active only when the URLs are equal. A
placeholder link (``'route': '#'``) is never active.

A tree is highlighted when its own link is active, or when a link at any depth
inside it is, including the link of a nested tree. A tree around a nested tree
that holds the current page is highlighted too.


----


Tree Keys
---------


**text**

A string that represents what will be rendered for the user to see.

:Key: ``text``
:Type: ``string``
:Required: ``False``


**icon**

Either a `Font-Awesome 4 <https://fontawesome.com/v4/icons/>`_ or
`Font-Awesome 5 <https://fontawesome.com/v5/search?m=free>`_ set of CSS classes.
All required classes needed to make the icon show up must be listed.

:Key: ``icon``
:Type: ``string``
:Required: ``False``


**nodes**

A list of node dictionaries that will render out each sidebar link,
or a tree that will contain more nodes. It needs at least one entry.

:Key: ``nodes``
:Type: ``list``
:Required: ``True``


**route**

An optional Django route that makes the tree's text a link. Clicking the
text opens the route's page; the caret next to it still expands and collapses
the tree. Without a route, clicking anywhere on the tree's row expands and
collapses it.

:Key: ``route``
:Type: ``string``
:Required: ``False``

The tree's link is only shown to the users who can open its page. Other users
see a root that only expands and collapses the tree (see `When a Tree Is
Shown`_).


**route_args**, **route_kwargs**

Any args or kwargs needed to reverse the tree's ``route``, the same as for a
node.

:Key: ``route_args``, ``route_kwargs``
:Type: ``list``, ``dict``
:Required: ``False``


**url**

An optional URL for the tree's link, instead of a ``route``. As for a node,
this key is meant for external URLs.

:Key: ``url``
:Type: ``string``
:Required: ``False``


Tree Example
------------

.. code:: python

    {
        'text': 'Sample Tree',
        'icon': 'fa fa-leaf',
        'nodes': [
            {
                'route': 'adminlte2_pdq:sample2',
                'text': 'Sample2',
                'icon': 'fa fa-building',
            },
        ],
    }

In a Samples section, opened:

.. image:: ../../img/menu/django-adminlte2-pdq-menu-tree.webp
    :alt: A sidebar with an open Sample Tree that holds a Sample2 node


Tree Example with a Link
------------------------

The tree's text links to the Sample1 page, and its caret expands and
collapses the tree.

.. code:: python

    {
        'text': 'Sample Tree',
        'icon': 'fa fa-leaf',
        'route': 'adminlte2_pdq:sample1',
        'nodes': [
            {
                'route': 'adminlte2_pdq:sample2',
                'text': 'Sample2',
                'icon': 'fa fa-building',
            },
        ],
    }


Tree Example with sub-tree and a Node
-------------------------------------
.. code:: python

    {
        'text': 'Sample Tree',
        'icon': 'fa fa-leaf',
        'nodes': [
            {
                'text': 'Sub Tree',
                'icon': 'fa fa-folder',
                'nodes': [
                    {
                        'route': 'adminlte2_pdq:sample2',
                        'text': 'Sample2',
                        'icon': 'fa fa-building',
                    },
                ],
            },
        ],
    }

In a Samples section, with both trees opened:

.. image:: ../../img/menu/django-adminlte2-pdq-menu-tree-subtree.webp
    :alt: A sidebar with an open Sample Tree that holds an open Sub Tree with a Sample2 node
