## Contributing

[fork]: /fork
[pr]: /compare
[style]: https://docs.astral.sh/ruff/
[code-of-conduct]: CODE_OF_CONDUCT.md

Hi there! We're thrilled that you'd like to contribute to this project. Your help is essential for keeping it great.

Please note that this project is released with a [Contributor Code of Conduct][code-of-conduct]. By participating in this project you agree to abide by its terms.

## Issues and PRs

If you have suggestions for how this project could be improved, or want to report a bug, open an issue! We'd love all and any contributions. If you have questions, too, we'd love to hear them.

We'd also love PRs. If you're thinking of a large PR, we advise opening up an issue first to talk about it, though! Look at the links below if you're not sure how to open a PR.

## Submitting a pull request

1. [Fork][fork] and clone the repository.
1. Install [uv](https://docs.astral.sh/uv/getting-started/installation/).
1. Create the virtual environment (`.venv/`) with the dependencies: `uv sync --all-extras`. The project doesn't pin its development dependencies (`uv.lock` isn't committed), so run `uv sync --all-extras --upgrade` now and then to update them to their latest versions.
1. Install the Git hooks: `uv run prek install` (see [Git hooks](#git-hooks)).
1. Make sure the tests pass on your machine: `uv run python runtests.py`.
1. Ensure you are able to run tests with code coverage: `uv run python runtests.py --with-coverage`.
1. Create a new branch: `git checkout -b my-branch-name`.
1. Make your change, add tests, and make sure the tests still pass.
1. Push to your fork and [submit a pull request][pr].
1. Pat your self on the back and wait for your pull request to be reviewed and merged.

Name your branch however you like. What matters is the branch the pull request is against:

- `main`: new features and fixes for the current releases.
- `stable/0.4.x`: fixes for the 0.4.x releases, the last that support Python 3.7–3.10 and Django 3.2–5.1. Start your branch from `stable/0.4.x`, since its code differs from `main`. A fix that both need goes in a pull request against each.

Here are a few things you can do that will increase the likelihood of your pull request being accepted:

- Format and lint your code with [Ruff][style] (`uv run ruff format .` and `uv run ruff check .`), check the types with [ty](https://docs.astral.sh/ty/) (`uv run ty check`), and check it with pylint (`uv run pylint adminlte2_pdq tests`). Ruff runs most checks, ty the type checks, and pylint only the ones neither has. Settings are in `pyproject.toml`.
- Add type hints to new functions, classes, and methods in the package. Ruff fails for a function in `adminlte2_pdq` without them. The package ships a `py.typed` marker, so projects' type checkers read them.
- Write and update tests.
- Verify new functionality and tests do not reduce test coverage.
- Keep your changes as focused as possible. If there are multiple changes you would like to make that are not dependent upon each other, consider submitting them as separate pull requests.
- Write a [good commit message](http://tbaggery.com/2008/04/19/a-note-about-git-commit-messages.html).

Work in Progress pull requests are also welcome to get feedback early on, or if there is something blocking you.

## Git hooks

[prek](https://prek.j178.dev/) runs checks from `.pre-commit-config.yaml` before each commit and push. Install them once with `uv run prek install`.

- **Before a commit**, on the files in the commit: Ruff format and lint, ty (on the whole project), cspell, trailing whitespace and final newlines, YAML, TOML, and JSON syntax, merge conflict markers, large files, and actionlint and zizmor for the GitHub workflows.
- **Before a push**, on the whole project: pylint, the docs build (with warnings as errors), and the check that the generated CSS matches its generators.

A test checks that the hooks are installed, so the test suite doesn't pass on a machine without them. It skips itself in CI, which runs the same checks in its lint job, and outside a Git checkout.

The tests don't run as a hook, because they take about 45 seconds; CI runs them on every pull request. To run the hooks by hand: `uv run prek run --all-files` and `uv run prek run --all-files --stage pre-push`. cspell needs Node.js.

## Tests

The tests live in `tests/django_adminlte2_pdq/tests/`, in two folders:

- `core/`: tests that don't depend on AdminLTE 2: authentication and authorization (`auth/`), which menu nodes a user can see (`menu/`), and settings (`settings/`).
- `ui/`: tests for the AdminLTE 2 side: template tags, CSS, views, and static files.

The test project in `tests/django_adminlte2_pdq/django_test_project/` has one test view for each decorator and mixin.

To run one file or one test:

```bash
uv run pytest tests/django_adminlte2_pdq/tests/core/menu/test_helpers.py
uv run pytest "tests/django_adminlte2_pdq/tests/core/auth/access/test_strict_mode.py::StrictModeAccessTestCase::test__strict_mode"
```

To run the full matrix of Python and Django versions, run `tox`.

### Admin layout tests

`ui/browser/` has tests that open Django admin pages in Firefox and check their layout: the change list's filters are beside the results, links aren't underlined, the add and history buttons are on the right, and checkboxes show. Django changes its admin CSS and templates between versions, which the HTML the other tests check doesn't show. CI runs them on each Django version, with headless Firefox. Locally they skip unless `ADMINLTE2_BROWSER_TESTS` is set:

```bash
ADMINLTE2_BROWSER_TESTS=1 uv run pytest tests/django_adminlte2_pdq/tests/ui/browser/
```

They need Firefox and Selenium, which the test extras install. If Selenium doesn't find a usable Firefox or geckodriver, set `FIREFOX_BINARY` and `GECKODRIVER`, as for the docs screenshots below.

When a new Django version breaks one, look at the admin pages on it and on the previous version, fix the package's admin CSS (`adminlte2_pdq/static/adminlte2_pdq/css/conflicts/django_admin_conflicts.css`), and add a check for anything else that changed.

### Tables of expected results

What each kind of user can open (`core/auth/access/`) and see in the menu (`core/menu/`) is tested with tables. Each policy setup (loose, login required, or strict, with or without whitelists) has a table. Each row is a kind of view or menu node, and each column a kind of user. Each table file has a legend of the cell values and columns. For example:

```python
STRICT_MODE = {
    #                                          user                   staff
    #                                     an in   no wp pp fp wg pg fg   no wp pp fp wg pg fg   su
    "none":                               (L, L,   H, H, H, H, H, H, H,   H, H, H, H, H, H, H,   H),
    "one_permission_required":            (L, L,   H, H, Y, Y, H, Y, Y,   H, H, Y, Y, H, Y, Y,   Y),
```

When you change what a user can open or see, change the cells in the table. When you add a kind of view or user, add a row or column. The tests check that every table has every row and column.

### subTest

Use `self.subTest` only to loop over data, and name the values with keywords, for example `self.subTest(view=..., user=...)`. A failure then shows which values failed. If a case needs its own setup, write it as a separate test method.

## Spelling

`cspell.json` configures [CSpell](https://cspell.org/), which editors such as VS Code (with the Code Spell Checker extension) use to flag misspellings. To check the whole repository from the command line, with Node.js installed:

```bash
npx cspell "**" ".github/**"
```

Add project terms, such as template variable names, to the `words` list in `cspell.json`.

## Docs screenshots

The screenshots in the docs (`docs/img/`) are taken by `docs/screenshots/take_screenshots.py`. Each example's files are under `docs/screenshots/`: templates in `templates/`, and settings, URLs, and views in `examples/`. The docs include them, so the code in the docs is the code in the screenshot. When you change an example, or a template that shows in the screenshots, take them again:

```bash
uv run pytest --ds docs.screenshots.settings docs/screenshots/take_screenshots.py
```

It needs Firefox. If Selenium doesn't find a usable Firefox or geckodriver, set `FIREFOX_BINARY` and `GECKODRIVER`; the file's docstring has the paths for the snap Firefox on Ubuntu. The logged-in user's gravatar comes from the first author's email in `pyproject.toml`; set `DOCS_SCREENSHOT_EMAIL` to use another one. Running it twice gives the same files, so `git diff` shows only the screenshots that changed.

## Releasing

For maintainers:

1. Check the docs against the changes in the "Unreleased" section of `docs/source/version_history.rst`: each change is described everywhere the docs cover that behavior, and the examples still work. Now and then, check all of the docs against the code instead.
1. In a pull request, set `version` in `pyproject.toml`, and rename the "Unreleased" section of `docs/source/version_history.rst` to the version. Add the version to its subsection headings too, such as "Action Needed When Upgrading to 0.4.0" and "Other Changes in 0.4.0", so that every heading on the page, and its link, is unique. The section's heading, such as "0.5.0 - Python 3.11+, Django 5.2+, Async Views, and Type Hints", becomes the title of the GitHub release, and the section its notes: preview them with `uv run python docs/release_notes.py 0.5.0`.
1. After it is merged, tag the merged commit with the same version, without a `v`, and push the tag: `git tag -s 0.3.0 -m "0.3.0"` and `git push origin 0.3.0`.
1. The "Publish Release" workflow builds the package and checks that the tag matches the built version. The publish job then waits for approval in the `release` environment: open the workflow run and choose "Review deployments".
1. After approval, it publishes to PyPI with trusted publishing, and then creates the GitHub release, with the notes and the files that went to PyPI. If only the GitHub release job fails, rerun that job; the PyPI upload doesn't run again.

A 0.4.x release follows the same steps, with the pull request against `stable/0.4.x`. On that branch the version is `__version__` in `adminlte2_pdq/__init__.py`. Its workflow publishes to PyPI but doesn't create a GitHub release, since GitHub releases start at 0.5.0. Both `main` and `stable/0.4.x` require linear history and passing checks, so merge without a merge commit, and tag the commit that is on the branch after the merge.

## Resources

- [How to Contribute to Open Source](https://opensource.guide/how-to-contribute/)
- [Using Pull Requests](https://help.github.com/articles/about-pull-requests/)
- [GitHub Help](https://help.github.com)
