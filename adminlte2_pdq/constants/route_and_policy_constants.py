"""Deprecated: use adminlte2_pdq.app_settings instead (see adminlte2_pdq/constants/__init__.py)."""

# Internal Imports.
from adminlte2_pdq.constants import __getattr__  # noqa: F401  Returns the old constants, with a DeprecationWarning.
