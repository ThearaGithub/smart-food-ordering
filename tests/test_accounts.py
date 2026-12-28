from app import accounts


def test_normalize_phone_strips_spaces_and_keeps_the_plus():
    assert accounts.normalize_phone(" +855 12-345-678 ") == "+85512345678"
    assert accounts.normalize_phone("00 855 12 345 678") == "+85512345678"
    assert accounts.normalize_phone("(012) 345.678") == "012345678"
    assert accounts.normalize_phone("12") == ""
    assert accounts.normalize_phone("abc12345678") == ""


def test_clean_username_accepts_usernames_and_emails_in_lower_case():
    assert accounts.clean_username("Dara.Sok") == "dara.sok"
    assert accounts.clean_username("  Dara.Sok@Example.COM ") == "dara.sok@example.com"
    assert accounts.clean_username("user+tag@mail.co") == "user+tag@mail.co"


def test_clean_username_keeps_phone_style_identifiers():
    assert accounts.clean_username("012 345 678") == "012345678"
    assert accounts.clean_username("+855 12 345 678") == "+85512345678"


def test_clean_username_rejects_invalid_values():
    assert accounts.clean_username("") == ""
    assert accounts.clean_username("no body") == ""
    assert accounts.clean_username("x") == ""
    assert accounts.clean_username("bad/name") == ""
    assert accounts.clean_username("12") == ""
