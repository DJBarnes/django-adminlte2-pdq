"""Version declaration"""

from importlib import metadata

# The version is set in pyproject.toml.
__version__ = metadata.version("django-adminlte2-pdq")


def parse_version(version: str) -> tuple[int | str, ...]:
    """
    '0.1.2.dev1' -> (0, 1, 2, 'dev1')
    '0.1.2' -> (0, 1, 2)
    """
    v = version.split(".")
    ret: list[int | str] = []
    for p in v:
        if p.isdigit():
            ret.append(int(p))
        else:
            ret.append(p)
    return tuple(ret)


VERSION = parse_version(__version__)
