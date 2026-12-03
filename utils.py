"""Online Lottery System (OLS) - validation and lottery helper functions."""
import random
import re
from datetime import datetime
from decimal import Decimal, InvalidOperation

EMAIL_RE = re.compile(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$")
PHONE_RE = re.compile(r"^\+?[0-9]{7,15}$")


def clean_phone(phone):
    return re.sub(r"[\s-]", "", phone or "")


def validate_registration(form, password, confirm):
    """Return a list of error messages (empty list = valid)."""
    errors = []
    if not 2 <= len(form.get("full_name", "")) <= 100:
        errors.append("Full name must be between 2 and 100 characters.")
    email = form.get("email", "")
    if len(email) > 120 or not EMAIL_RE.match(email):
        errors.append("Please enter a valid email address.")
    phone = clean_phone(form.get("phone", ""))
    if phone and not PHONE_RE.match(phone):
        errors.append("Phone must contain 7-15 digits (an optional leading + is allowed).")
    if (len(password) < 8 or len(password) > 128
            or not re.search(r"[A-Za-z]", password) or not re.search(r"\d", password)):
        errors.append("Password must be 8-128 characters and contain at least one letter and one digit.")
    if password != confirm:
        errors.append("Password and confirmation do not match.")
    return errors


def generate_random_numbers(count, max_number):
    """Pick `count` different numbers from 1..max_number (sorted)."""
    return sorted(random.SystemRandom().sample(range(1, max_number + 1), count))


def validate_ticket_numbers(raw, count, max_number):
    """Validate a comma separated string. Returns (numbers, error_message)."""
    try:
        numbers = [int(x) for x in (raw or "").split(",") if x.strip() != ""]
    except ValueError:
        return None, "Numbers must be whole numbers separated by commas."
    if len(numbers) != count:
        return None, f"Please choose exactly {count} numbers."
    if len(set(numbers)) != len(numbers):
        return None, "All chosen numbers must be different."
    if any(n < 1 or n > max_number for n in numbers):
        return None, f"Numbers must be between 1 and {max_number}."
    return sorted(numbers), None


def evaluate_ticket(ticket_numbers, winning_numbers, numbers_per_ticket):
    """Compare a ticket with the winning numbers. Returns (matches, prize_tier)."""
    matches = len(set(ticket_numbers) & set(winning_numbers))
    if matches == numbers_per_ticket:
        return matches, "Jackpot"
    if matches == numbers_per_ticket - 1:
        return matches, "Second Prize"
    if matches == numbers_per_ticket - 2:
        return matches, "Third Prize"
    return matches, "No Prize"


def validate_draw_form(form, now=None):
    """Validate the admin 'create draw' form. Returns (data, errors)."""
    now = now or datetime.now()
    errors, data = [], {}

    data["title"] = form.get("title", "").strip()
    if not 3 <= len(data["title"]) <= 120:
        errors.append("Title must be between 3 and 120 characters.")

    data["description"] = form.get("description", "").strip()
    if len(data["description"]) > 500:
        errors.append("Description must be at most 500 characters.")

    try:
        price = Decimal(form.get("ticket_price", "").strip()).quantize(Decimal("0.01"))
        if not 0 < price <= 10000:
            raise InvalidOperation
        data["ticket_price"] = price
    except InvalidOperation:
        errors.append("Ticket price must be a number greater than 0 and at most 10000.")

    try:
        data["numbers_per_ticket"] = int(form.get("numbers_per_ticket", ""))
        data["max_number"] = int(form.get("max_number", ""))
        if not 4 <= data["numbers_per_ticket"] <= 10:
            errors.append("Numbers per ticket must be between 4 and 10.")
        if not 10 <= data["max_number"] <= 99:
            errors.append("Highest number must be between 10 and 99.")
        if data["max_number"] <= data["numbers_per_ticket"]:
            errors.append("Highest number must be larger than numbers per ticket.")
    except ValueError:
        errors.append("Numbers per ticket and highest number must be whole numbers.")

    try:
        data["draw_date"] = datetime.strptime(form.get("draw_date", ""), "%Y-%m-%dT%H:%M")
        if data["draw_date"] <= now:
            errors.append("Draw date must be in the future.")
    except ValueError:
        errors.append("Please enter a valid draw date and time.")

    return data, errors
