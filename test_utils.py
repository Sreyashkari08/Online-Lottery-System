"""Unit tests for utils.py (no database needed)."""
from datetime import datetime, timedelta

import utils


def test_registration_valid():
    form = {"full_name": "Jane Doe", "email": "jane@example.com", "phone": "+1 555 010 0099"}
    assert utils.validate_registration(form, "Secret123", "Secret123") == []


def test_registration_invalid():
    form = {"full_name": "J", "email": "not-an-email", "phone": "abc"}
    assert len(utils.validate_registration(form, "short", "different")) == 5


def test_random_numbers_are_unique_sorted_and_in_range():
    for _ in range(50):
        nums = utils.generate_random_numbers(6, 49)
        assert len(nums) == 6 and len(set(nums)) == 6
        assert nums == sorted(nums) and all(1 <= n <= 49 for n in nums)


def test_ticket_number_validation():
    assert utils.validate_ticket_numbers("6,5,4,3,2,1", 6, 49) == ([1, 2, 3, 4, 5, 6], None)
    assert utils.validate_ticket_numbers("1,2,3", 6, 49)[0] is None            # too few
    assert utils.validate_ticket_numbers("1,1,2,3,4,5", 6, 49)[0] is None      # duplicates
    assert utils.validate_ticket_numbers("1,2,3,4,5,50", 6, 49)[0] is None     # out of range
    assert utils.validate_ticket_numbers("1,2,3,4,5,x", 6, 49)[0] is None      # not a number


def test_evaluate_ticket_tiers():
    win = [5, 12, 23, 31, 40, 44]
    assert utils.evaluate_ticket([5, 12, 23, 31, 40, 44], win, 6) == (6, "Jackpot")
    assert utils.evaluate_ticket([5, 12, 23, 31, 40, 45], win, 6) == (5, "Second Prize")
    assert utils.evaluate_ticket([5, 12, 23, 31, 1, 2], win, 6) == (4, "Third Prize")
    assert utils.evaluate_ticket([5, 12, 23, 8, 9, 10], win, 6) == (3, "No Prize")


def test_draw_form_validation():
    future = (datetime.now() + timedelta(days=2)).strftime("%Y-%m-%dT%H:%M")
    good = {"title": "Test Draw", "description": "x", "ticket_price": "25", "numbers_per_ticket": "6",
            "max_number": "49", "draw_date": future}
    data, errors = utils.validate_draw_form(good)
    assert errors == [] and str(data["ticket_price"]) == "25.00"
    bad = dict(good, ticket_price="-1", numbers_per_ticket="3", max_number="5", draw_date="2000-01-01T00:00")
    assert len(utils.validate_draw_form(bad)[1]) >= 4
