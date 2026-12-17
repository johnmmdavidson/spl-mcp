"""Reading a library branch, which BiblioCommons sends in more than one shape.

A loan's ``branch`` used to arrive from Seattle as a plain string (its name);
by 2026-12-01 it was an object with ``code``, ``name`` and other keys. A hold's
``pickupLocation`` has been seen only as an object. Nothing here assumes which
library, or which field, sends which shape.
"""

from __future__ import annotations

from typing import Any, NamedTuple


class Branch(NamedTuple):
    name: str | None = None
    code: str | None = None
    problem: str | None = None


def read_branch(value: Any) -> Branch:
    """Name and code from either shape. Never raises.

    A branch is a detail of a loan or hold, so one that cannot be read must not
    cost the caller the due date beside it. What went wrong is returned in
    ``problem``, so "could not read it" never looks like "there is none". It
    names types only, never values: the object also carries the branch's
    network addresses, which no answer should repeat.
    """
    if value is None:
        return Branch()
    if isinstance(value, str):
        return Branch(name=value.strip() or None)
    if not isinstance(value, dict):
        return Branch(problem=f"expected a name or an object, got {type(value).__name__}")

    name, code = value.get("name"), value.get("code")
    problems = []
    if not isinstance(name, str) or not name.strip():
        problems.append(f"no usable name (got {type(name).__name__})")
        name = None
    if code is not None and not isinstance(code, str):
        problems.append(f"code is not a string (got {type(code).__name__})")
        code = None
    return Branch(name=name and name.strip(), code=code, problem="; ".join(problems) or None)
