# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project

`django-adminlte2-pdq` is a reusable Django app (package `adminlte2_pdq`, built with uv_build) that provides AdminLTE2 templates, a settings-driven sidebar menu, Django Admin restyling, and an authentication/authorization layer (middleware + decorators + mixins). It supports Python >= 3.11 and Django >= 5.2, the versions still supported upstream, so avoid syntax or Django APIs newer than those floors.

## Commands

Dependencies come from uv: `uv sync --all-extras` creates `.venv/` with the package and its `dev`, `doc`, and `test` extras. `uv run` always uses the project's `.venv/`, even when the shell has `VIRTUAL_ENV` set from another project (it prints a warning and ignores it).

```bash
# Run all tests (pytest; settings come from pyproject.toml)
uv run pytest -n auto

# Single file / class / test
uv run pytest tests/django_adminlte2_pdq/tests/core/auth/middleware/test_login_redirect.py
uv run pytest "tests/django_adminlte2_pdq/tests/core/auth/access/test_strict_mode.py::StrictModeAccessTestCase::test__strict_mode"

# Tests with an HTML coverage report (written to .django_adminlte_pdq_coverage_html_report/)
uv run python runtests.py --with-coverage [--less-than-100]

# Full matrix (Python/Django versions, docs build, warnings-as-errors against Django main)
tox

# Git hooks (prek, .pre-commit-config.yaml): install once; run all of them by hand.
uv run prek install
uv run prek run --all-files                      # pre-commit hooks: ruff, ty, cspell, file hygiene, workflow checks
uv run prek run --all-files --stage pre-push     # pre-push hooks: pylint, docs build, generated CSS

# Format / lint / type check (line length 120; settings in pyproject.toml). Ruff runs the pylint checks it has, ty
# the type checks (such as pylint's no-member), and pylint only the ones neither has, on the package and the tests.
uv run ruff format .
uv run ruff check .
uv run ty check          # the whole repo, with the oldest Python from requires-python; warnings fail too
uv run pylint adminlte2_pdq tests

# Docs (Sphinx, reStructuredText in docs/source). CI builds them with -W, so warnings fail.
uv run sphinx-build -WE docs/source docs/build
./docs/generate_docs.sh   # regenerates docs/source/api_reference via sphinx-apidoc, then rebuilds
```

## Type hints

- The package ships `py.typed`, so its type hints are part of the public API. Every function in `adminlte2_pdq` is typed, and Ruff's `ANN` rules fail for one that isn't. `Any` is allowed (ANN401 is off), as in `*args: Any, **kwargs: Any`. The tests aren't typed, except where ty needs it: a menu node dict passed to a package function is annotated `MenuNode`.
- Shared types: `menu.MenuNode` (a TypedDict) for menu sections, trees, and links, `sidebar_menu.MenuUser` for the user the sidebar checks, and `middleware.ViewData` (a TypedDict) for the middleware's view data. They're for type checkers only: at run time, menus and view data are plain dicts. `MenuNode` has the keys documented in `docs/source/menu/building_blocks.rst` (tested in `core/menu/test_menu_node.py`), so a new menu key goes in both. Functions that only read a list of nodes take `Sequence[MenuNode]`, so a project's own TypedDict that extends `MenuNode` passes.
- No Django stubs (django-stubs/django-types): they don't match Django 5.2+. ty doesn't know attributes that Django adds at runtime (`request.user`, a model's `objects`, attributes set on view functions), so those lines use `# ty: ignore[rule]` with a comment saying why. Use asgiref's `iscoroutinefunction`, as Django does (inspect's misses views marked async on Python 3.11), with `# ty: ignore[deprecated]`.

## Commits, changelog, and writing style

- Commit messages follow [Conventional Commits](https://www.conventionalcommits.org/): `type(scope): summary`, with the summary in lowercase imperative and no trailing period. Types used here: `feat`, `fix`, `docs`, `style`, `refactor`, `test`, `build`, `ci`, `chore`. `style` means code formatting only; CSS changes are `feat(css)` or `fix(css)`. Common scopes: `middleware`, `sidebar`, `menu`, `css`, `js`, `templates`, `views`, `docs`, `tests`. Mark breaking changes with `!` (e.g. `feat(css)!: ...`) and a `BREAKING CHANGE:` footer.
- Commits are GPG-signed (`commit.gpgsign` is set in this repo's local git config).
- Each user-facing change adds an entry to the "Unreleased" section at the top of `docs/source/version_history.rst` in the same commit. At release, that section is renamed to the version number.
- Workflows pin every action to a commit, with its version in a comment (`uses: actions/checkout@<sha> # v7.0.1`), and Dependabot (`.github/dependabot.yml`) proposes updates weekly. Pin any new action the same way, and check workflow changes with `actionlint` and `zizmor`.
- Releases: see "Releasing" in .github/CONTRIBUTING.md. `release.yaml` runs only for `X.Y.Z` tags, fails if the tag doesn't match the built version, and the `release` environment waits for a reviewer before publishing to PyPI. After PyPI, it creates the GitHub release: `docs/release_notes.py` converts the version's changelog section to Markdown, with `:doc:`/`:ref:` links to that version on Read the Docs, and raises for any reStructuredText it doesn't convert. `test_release_notes.py` converts every section, so the changelog can only use what the script converts.
- Branches: pull requests go against `main`, or against `stable/0.4.x` for fixes to the 0.4.x releases (Python 3.7–3.10, Django 3.2–5.1). That branch has its own code, CI, and release workflow (PyPI only, no GitHub release); a fix both need goes in a pull request against each. Both branches require linear history and passing checks.
- Docs, changelog entries, and commit messages are direct and neutral: state what changed and how to use it. No opinions or emotional wording ("it was bad", "really needed it").

## Architecture

### Settings are read through `app_settings`

`adminlte2_pdq/app_settings.py` has every setting as an attribute of `app_settings`: UPPERCASE ones are the `ADMINLTE2_*` setting of the same name (or its default), each a `Setting` descriptor on `AppSettings`; lowercase ones are worked out from settings (`strict_policy`, `login_required`, `login_url`, `media_url`, `static_url`, and the full `login_exempt_whitelist` / `strict_policy_whitelist`, which add the package's own routes to the project's). Values are cached until Django's `setting_changed` signal, which `override_settings` sends, so tests use `override_settings` for any setting; there's nothing to patch. A whitelist without its policy raises `ImproperlyConfigured` when the policy is read and at startup (`apps.py`), so tests override a whitelist together with its policy. To add a setting, add a `Setting` to `AppSettings` and a section to `docs/source/configuration/`: `core/settings/test_app_settings.py` checks the two match.

### Auth: three policy modes enforced in one middleware

The project runs in one of three modes: loose (default), login-required (`ADMINLTE2_USE_LOGIN_REQUIRED`), or strict (`ADMINLTE2_USE_STRICT_POLICY`, which means every view needs explicit permissions or a whitelist entry).

- **Decorators** (`decorators.py`) and **mixins** (`mixins.py`) come in matching sets: `allow_anonymous_access`, `login_required`, `allow_without_permissions`, `permission_required`, and `permission_required_one`. Each one attaches an `admin_pdq_data` dict to the view function or class. Decorators set it on the function. Mixins define it as a class attribute and record subclasses through `__init_subclass__`.
- **`middleware.AuthMiddleware`** resolves the request URL (`parse_request_data`), reads `admin_pdq_data` from the resolved view, and decides whether to allow, redirect to login, redirect home with a message (403), or raise `Http404`/`PermissionDenied`. It raises `ImproperlyConfigured` for decorator/policy combinations that conflict (`check_configuration_errors`, before the login check, so every visitor gets them) and warns about combinations that work but probably aren't intended (`check_configuration_warnings`, after the login check, so a user sent to the login page doesn't get them). Whitelists come in exact form (route names/URLs) and "fuzzy" form (path prefixes, via `path_starts_with_whitelist_entry`), including the `SERVE_403`/`SERVE_404` fuzzy whitelists.
- **Sidebar** (`templatetags/sidebar_menu.py`) mirrors the same rules to decide which menu nodes to show (`is_allowed_node`). It resolves each node's route to its view and reads the permissions from that view's decorator or mixin. When auth behavior changes, the middleware and sidebar logic usually both need updating.

### Generated CSS

Some CSS under `adminlte2_pdq/static/adminlte2_pdq/css/` is generated and committed; never edit it by hand. Tests fail when the committed files differ from the generator output.

- `python -m adminlte2_pdq.generate_color_css` writes `css/extra-colors/color-variables.css` (`--pdq-{color}-{part}` custom properties) and `css/extra-colors/extra-colors.css` (color classes for every color and component). It includes the classes AdminLTE 2.3.11 / Bootstrap 3.3.7 already define, with rules that reproduce their stock look exactly (same selectors as the vendor CSS for stock buttons, alerts, labels, and modals; `!important` where AdminLTE uses it; Bootstrap's own shades in `--pdq-{color}-bootstrap-*` properties), so every class follows the variables. It loads before dark mode so the dark skins still win. It also writes `css/extra-colors/consistent-colors.css`, loaded only with `ADMINLTE2_CONSISTENT_COLORS`, which points those Bootstrap shades (and the default box/label gray) at each color's own AdminLTE shades. Check changes by comparing the demo pages' screenshots and computed colors with forced `:hover`/`:focus`/`:active` states against the previous version. Projects use the `generate_color_css` management command (`make_color` + `render_color_file`) to write CSS for their own color, or new values for a package color.
- `python -m adminlte2_pdq.dark_css` writes `css/dark-mode/dark-skins.css` (AdminLTE skins renamed to `skin-{color}-dark`) and `css/dark-mode/dark-mode.css` from `adminlte2_pdq/css_source/dark_mode.css`, where the `.pdq-dark` prefix expands to `:is(.skin-blue-dark, ...)`. Every dark rule must stay scoped to a dark skin (tested), because the files are always loaded.
- To check rendering, compare screenshots of the demo pages (`/demo-css/`) in light and dark skins.

### Menu and templates

- The menu is built from `ADMINLTE2_MENU_FIRST`, `ADMINLTE2_MENU` (default in `menu.py`), the auto-generated admin menu (`admin_menu.py` / `templatetags/admin/`), and `ADMINLTE2_MENU_LAST`. If you change the default `menu.py` routes, also update `_default_routes_are_registered` in `sidebar_menu.py`.
- Templates live in `adminlte2_pdq/templates/` (`adminlte2/`, `admin/` overrides, `registration/`). The app must be listed before Django's apps in `INSTALLED_APPS` so its admin and registration templates take precedence.
- `adminlte_tags.py` / `adminlte_filters.py` provide form rendering and styling helpers used by the templates.

### Tests

- A test Django project lives at `tests/django_adminlte2_pdq/django_test_project/` (`DJANGO_SETTINGS_MODULE = tests.django_adminlte2_pdq.django_test_project.settings`). Its `views.py`/`urls*.py` define one test view for each decorator/mixin variant, under the `adminlte2_pdq_tests:` namespace.
- Tests are split into UI-agnostic tests, which a future base package would take, and AdminLTE 2 tests. `tests/django_adminlte2_pdq/tests/core/` holds the UI-agnostic ones (`auth/`: view access, middleware, decorators, mixins, system check; `menu/`: which sidebar nodes a user can see and the node helpers; `settings/`: app_settings), and `ui/` the AdminLTE 2 ones (`templatetags/`, `css/`, `views/`, static files). Test files are named `test_*.py`.
- `test_git_hooks.py` fails when the prek Git hooks aren't installed (`uv run prek install`). It skips when `CI` is set (tox passes it through) and outside a Git checkout.
- Tests use `django-expanded-test-cases` (`assertGetResponse`, `assertRedirects`, …).
- Policy behavior is tested with tables of expected results: one table per policy setup, a row per kind of view or node, a column per kind of user. `core/auth/access/` holds the view access tables (outcome, warnings, and messages; each row runs for a function view and a class view; the whitelist tables run once with the exact whitelists and once with the fuzzy ones), and `core/menu/` the sidebar visibility tables. Each table file has a legend of the cell values and user columns, and `base_test_case.py` in each folder explains how a cell is checked. Tests that don't fit a table (stacked decorators, combined mixins, production 403 handling, isolated decorator/mixin tests) are in `core/auth/decorators/` and `core/auth/mixins/`; the other middleware behavior (login redirect, skipped routes, 403 and 404 handling, URL processing, MIDDLEWARE setup) is in `core/auth/middleware/`, one file per topic.
- The access tables check the exact set of middleware warnings per cell (`warnings.catch_warnings`); other tests assert warnings with `pytest.warns`.
- Use `subTest` only to loop over data, with keyword labels (`self.subTest(view=..., user=...)`). A scenario with its own setup gets its own test method instead.
- pytest 9 reports `subTest` results itself, and reports a failed subtest as `SUBFAILED`, which counts as a failed test.

### Docs

User-facing docs are in `docs/source` (rst) and published on Read the Docs. Changes to settings or auth behavior should also update `docs/source/configuration/` and `docs/source/authorization/`, plus `version_history.rst`.
