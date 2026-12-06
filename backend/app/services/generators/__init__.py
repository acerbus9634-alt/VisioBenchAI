"""Generator registry.

Adding a category = drop a module in this package exposing
CATEGORY, make_spec, render, questions - and add it to the tuple below.
"""

from __future__ import annotations

from . import bar, counting, geometry, line, pie, spatial, table

_MODULES = (bar, pie, line, geometry, counting, spatial, table)

GENERATORS = {m.CATEGORY: m for m in _MODULES}
CATEGORIES = [m.CATEGORY for m in _MODULES]


def get_generator(category: str):
    if category not in GENERATORS:
        raise KeyError(category)
    return GENERATORS[category]
