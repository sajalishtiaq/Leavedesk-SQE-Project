import pytest

from app.models import LeaveType
from app.services import balance_for
from app.utils import Validator

pytestmark = pytest.mark.unit


def test_balance_row_is_separate_per_year(app, employee):
    leave_type = LeaveType.query.first()
    row_2027 = balance_for(employee, leave_type, 2027)
    row_2028 = balance_for(employee, leave_type, 2028)
    assert row_2027.id != row_2028.id and row_2028.year == 2028


def test_text_default_limit_is_500():
    ok, bad = Validator({"t": "x" * 500}), Validator({"t": "x" * 501})
    ok.text("t"), bad.text("t")
    assert ok.errors == {} and "t" in bad.errors


def test_integer_default_minimum_rejects_negative():
    v = Validator({"n": -1})
    v.integer("n")
    assert v.errors["n"] == "N cannot be less than 0."