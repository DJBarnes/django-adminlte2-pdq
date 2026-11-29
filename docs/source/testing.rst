Testing Your Project
********************


Faster Password Hashing
=======================

Django hashes passwords with an algorithm that is slow on purpose, and every
test that creates a user or logs one in pays for it. In the settings that your
tests use, switch to a fast hasher:

.. code:: python

    PASSWORD_HASHERS = [
        "django.contrib.auth.hashers.MD5PasswordHasher",
    ]

Use this in test settings only. MD5 is not safe for real passwords.
See Django's
`Speeding up the tests <https://docs.djangoproject.com/en/dev/topics/testing/overview/#speeding-up-the-tests>`_.


Changing Package Settings in Tests
==================================

The package reads its ``ADMINLTE2_*`` settings when it uses them, so Django's
``override_settings`` works for every setting, in a test case, a test method,
or a ``with`` block. For example, to test a view under the strict policy:

.. code:: python

    from django.test import override_settings

    @override_settings(ADMINLTE2_USE_STRICT_POLICY=True)
    def test_strict_policy(self):
        ...

A whitelist setting still needs its policy, as in ``settings.py``: override
``ADMINLTE2_STRICT_POLICY_WHITELIST`` together with
``ADMINLTE2_USE_STRICT_POLICY``, and ``ADMINLTE2_LOGIN_EXEMPT_WHITELIST``
together with ``ADMINLTE2_USE_LOGIN_REQUIRED`` or the strict policy, or reading
the policy raises ``ImproperlyConfigured``.

To read a setting's current value in a test, use
``adminlte2_pdq.app_settings.app_settings``, such as
``app_settings.HOME_ROUTE``, or ``app_settings.strict_policy`` for whether the
strict policy is on.

.. note::

    Before version 0.4.0, the package read many settings once, when it was
    imported, and tests patched names in its modules instead, such as
    ``adminlte2_pdq.middleware.STRICT_POLICY``. Those names no longer exist, so
    those patches now fail with an ``AttributeError``. Replace them with
    ``override_settings`` of the setting.
