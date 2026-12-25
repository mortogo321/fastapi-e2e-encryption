import re


def parse_national_id(text: str) -> str:
    """Return the 13 digits of a Thai national ID.

    The result is the same for every way to write an ID. Otherwise a search would not find it.
    """
    text = re.sub(r"[\s-]", "", text)
    if not re.fullmatch(r"\d{13}", text):
        raise ValueError("A Thai national ID has 13 digits")
    # int() also understands Thai digits
    digits = [int(digit) for digit in text]
    checksum = sum(digit * (13 - position) for position, digit in enumerate(digits[:12]))
    if digits[12] != (11 - checksum % 11) % 10:
        raise ValueError("This is not a valid Thai national ID. Is there a typing mistake?")
    return "".join(map(str, digits))
