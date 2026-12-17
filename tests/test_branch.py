"""A branch is read in both shapes, everywhere one is read.

All values are synthetic; the addresses are from the documentation range.
"""

from __future__ import annotations

import pytest

from spl_mcp.checkouts import parse_checkouts
from spl_mcp.config import Config
from spl_mcp.holds import parse_holds, parse_ready_to_borrow

OBJECT = {"code": "9001", "name": " Synthetic Branch ", "ips": ["192.0.2.7"]}


def _loan(branch):
    raw = {"materialType": "PHYSICAL", "status": "OUT", "dueDate": "2026-08-20", "branch": branch}
    result = parse_checkouts({"entities": {"checkouts": {"1": raw}}})
    assert result.summary.next_due == "2026-08-20"
    item = result.physical[0]
    assert item.due_date == "2026-08-20"
    return item, item.branch, item.branch_code


def _hold_state(branch):
    raw = {
        "materialType": "PHYSICAL",
        "status": "READY_FOR_PICKUP",
        "pickupByDate": "2026-08-01",
        "pickupLocation": branch,
    }
    return {"entities": {"holds": {"1": raw}}}


def _hold(branch):
    item = parse_holds(_hold_state(branch)).physical[0]
    assert item.status == "READY_FOR_PICKUP"
    return item, item.pickup_branch, item.pickup_branch_code


def _ready(branch):
    item = parse_ready_to_borrow(_hold_state(branch), Config()).physical[0]
    assert item.pickup_by == "2026-08-01"
    return item, item.pickup_branch, item.pickup_branch_code


@pytest.fixture(params=[_loan, _hold, _ready], ids=["checkout", "hold", "ready"])
def read(request):
    """Each place a branch is read. Every one also asserts its date or status survived."""
    return request.param


def test_object_shape_gives_name_and_code(read):
    item, name, code = read(OBJECT)
    assert (name, code, item.branch_problem) == ("Synthetic Branch", "9001", None)
    assert "192.0.2.7" not in item.model_dump_json()


def test_string_shape_gives_the_name(read):
    item, name, code = read(" Synthetic Branch ")
    assert (name, code, item.branch_problem) == ("Synthetic Branch", None, None)


@pytest.mark.parametrize("value", [None, ""], ids=["null", "blank"])
def test_no_branch_is_not_a_problem(read, value):
    item, name, code = read(value)
    assert (name, code, item.branch_problem) == (None, None, None)


@pytest.mark.parametrize(
    ("value", "code", "problem"),
    [
        (["192.0.2.7"], None, "expected a name or an object, got list"),
        (9001, None, "expected a name or an object, got int"),
        ({"code": "9001", "ips": ["192.0.2.7"]}, "9001", "no usable name (got NoneType)"),
        ({"code": "9001", "name": " "}, "9001", "no usable name (got str)"),
        ({"code": "9001", "name": {"en": "X"}}, "9001", "no usable name (got dict)"),
    ],
    ids=["list", "number", "nameless", "blank-name", "name-not-a-string"],
)
def test_unreadable_branch_keeps_the_item_and_says_so(read, value, code, problem):
    item, name, got_code = read(value)
    assert (name, got_code, item.branch_problem) == (None, code, problem)
    assert "192.0.2.7" not in item.model_dump_json()


def test_a_missing_code_is_not_a_problem(read):
    item, name, code = read({"name": "Synthetic Branch"})
    assert (name, code, item.branch_problem) == ("Synthetic Branch", None, None)


def test_a_bad_code_does_not_cost_the_name(read):
    item, name, code = read({"code": 9001, "name": "Synthetic Branch"})
    assert (name, code) == ("Synthetic Branch", None)
    assert item.branch_problem == "code is not a string (got int)"


def test_both_shapes_on_one_page(checkouts_state):
    result = parse_checkouts(checkouts_state)
    by_id = {c.checkout_id: c for c in result.physical}
    as_string, as_object = by_id["90000001"], by_id["90000002"]
    assert as_string.branch and as_string.branch_code is None
    assert (as_object.branch, as_object.branch_code) == ("Capitol Hill Branch", "9002")
    assert result.summary.total == 4
