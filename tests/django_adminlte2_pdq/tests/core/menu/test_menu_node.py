"""
Tests for the MenuNode TypedDict, which type checkers use to check a menu annotated with list[MenuNode].
"""

# System Imports.
import re
from pathlib import Path

# Third-Party Imports.
from django.test import SimpleTestCase

# Internal Imports.
import adminlte2_pdq
from adminlte2_pdq.menu import MenuNode


# Module Variables.
BUILDING_BLOCKS_DOCS = (
    Path(adminlte2_pdq.__file__).resolve().parent.parent / "docs" / "source" / "menu" / "building_blocks.rst"
)
# The keys that the sidebar sets while it renders the menu. Projects don't set them, so the docs don't list them.
SIDEBAR_KEYS = {"title", "active", "access_url"}


class MenuNodeTestCase(SimpleTestCase):
    """MenuNode has the keys that the menu docs describe."""

    def test__keys_are_documented(self):
        """Each key in the ``:Key:`` fields of the building blocks docs is a MenuNode key, and each MenuNode key,
        except the ones the sidebar sets, is documented."""
        documented = set()
        for line in re.findall(r"^:Key: (.+)$", BUILDING_BLOCKS_DOCS.read_text("utf-8"), re.M):
            documented |= set(re.findall(r"``(\w+)``", line))
        node_keys = set(MenuNode.__optional_keys__)

        self.assertTrue(documented, f"No keys found in {BUILDING_BLOCKS_DOCS}.")
        self.assertEqual(set(), node_keys - SIDEBAR_KEYS - documented, "These MenuNode keys aren't documented.")
        self.assertEqual(set(), documented - node_keys, "These documented keys aren't in MenuNode.")

    def test__every_key_is_optional(self):
        """A type checker accepts a node with any subset of the keys, as the sidebar does at run time."""
        self.assertEqual(frozenset(), MenuNode.__required_keys__)
