"""Regression tests for bugs found during QA (B1-B9).
Each test is named after the bug it guards against."""
from datetime import timedelta

from app.services.extraction import extract_transaction, today_local

TODAY = today_local()


def test_b1_rupee_symbol_before_amount():
    x = extract_transaction("Aaj Sharma ji ke yahan 8 ghante kaam kiya, ₹700 milenge.")
    assert x.amount == 700


def test_b1_rupee_symbol_alone():
    x = extract_transaction("Sharma ji ne ₹500 diye.")
    assert x.amount == 500 and x.transaction_type == "payment"


def test_b2_milega_is_work():
    # No other work words in the sentence: only "milega" can make it work.
    x = extract_transaction("Sharma ji ke yahan 700 milega.")
    assert x.transaction_type == "work" and x.amount == 700


def test_b2_milegi_is_work():
    x = extract_transaction("Sharma ji ke yahan 1000 milegi.")
    assert x.transaction_type == "work"


def test_b3_mile_is_payment():
    x = extract_transaction("Sharma ji se mujhe 700 rupaye mile.")
    assert x.transaction_type == "payment" and x.transaction_subtype == "payment"


def test_b3_mile_inside_milenge_is_not_payment():
    # "mile" is a substring of "milenge"; the work sentence must stay work with no payment question.
    x = extract_transaction("Aaj Sharma ji ke yahan 8 ghante kaam kiya, 700 rupaye milenge.")
    assert x.transaction_type == "work"
    assert not any("payment" in q.lower() for q in x.needs_clarification)


def test_b4_two_amounts_asks_for_clarification():
    x = extract_transaction("Sharma ji ne 500 rupaye diye aur 700 rupaye milenge")
    assert any("Ek se zyada rakam" in q for q in x.needs_clarification)


def test_b4_work_and_payment_words_ask_for_clarification():
    x = extract_transaction("Sharma ji ne 500 rupaye diye aur 700 rupaye milenge")
    assert any("Dono tarah" in q for q in x.needs_clarification)


def test_b5_two_employers_two_amounts_asks():
    x = extract_transaction("Sharma ji ne 500 rupaye diye, Ramesh ji ne 300 rupaye diye")
    assert any("Ek se zyada rakam" in q for q in x.needs_clarification)


def test_b6_devanagari_parso_date():
    x = extract_transaction("परसों शर्मा जी के यहाँ काम किया")
    assert x.date == TODAY - timedelta(days=2)


def test_b6_devanagari_kal_date():
    x = extract_transaction("कल शर्मा जी के यहाँ काम किया")
    assert x.date == TODAY - timedelta(days=1)


def test_b7_parso_not_in_employer_name_english():
    x = extract_transaction("Parso Sharma ji ke yahan kaam kiya")
    assert x.employer == "Sharma Ji" and x.date == TODAY - timedelta(days=2)


def test_b7_parso_not_in_employer_name_hindi():
    x = extract_transaction("परसों शर्मा जी के यहाँ काम किया")
    assert x.employer == "शर्मा जी"


def test_b8_explicit_date_is_flagged_not_silent():
    x = extract_transaction("25 November Sharma ji ke yahan 8 ghante kaam kiya, 700 rupaye milenge")
    assert x.employer == "Sharma Ji"
    assert any("Tarikh" in q for q in x.needs_clarification)


def test_b9_hours_with_payment_word_asks():
    x = extract_transaction("Sharma ji ke yahan 8 ghante aur 700 rupaye aaj diye")
    assert any("Ghante bataye" in q for q in x.needs_clarification)


def test_clean_work_entry_has_no_false_questions():
    x = extract_transaction("Aaj Sharma ji ke yahan 8 ghante kaam kiya, 700 rupaye milenge.")
    assert x.needs_clarification == []


def test_clean_payment_has_no_false_questions():
    x = extract_transaction("Ramesh ji ne aaj 300 rupaye diye.")
    assert x.needs_clarification == []


def test_clean_advance_has_no_false_questions():
    x = extract_transaction("Sharma ji se 1000 rupaye advance liye.")
    assert x.needs_clarification == []


def test_clean_devanagari_work_has_no_false_questions():
    x = extract_transaction("आज शर्मा जी के यहाँ पाँच घंटे काम किया, 700 रुपये मिलेंगे।")
    assert x.needs_clarification == []


# ---- Round 2: fixes from the second review ----

def test_filler_words_not_in_employer_name():
    x = extract_transaction("Aaj kaam kiya Sharma ji ke yahan 8 ghante 700 milenge")
    assert x.employer == "Sharma Ji"


def test_bhai_with_ke_yahan_gives_employer():
    x = extract_transaction("Sharma bhai ke yahan 8 ghante kaam kiya, 700 rupaye milenge")
    assert x.employer == "Sharma Bhai"


def test_employer_before_ke_only():
    x = extract_transaction("Sharma ji ke 500 rupaye diye")
    assert x.employer == "Sharma Ji"


def test_amount_before_payment_verb_without_currency():
    x = extract_transaction("Sharma ji ne 500 diye")
    assert x.amount == 500 and x.transaction_type == "payment"


def test_advance_amount_without_currency_word():
    x = extract_transaction("Sharma ji se 500 advance liya")
    assert x.amount == 500 and x.transaction_subtype == "advance"


def test_digit_plus_thousand_word():
    x = extract_transaction("Sharma ji ne 2 hazaar diye")
    assert x.amount == 2000


def test_digit_plus_hundred_word():
    x = extract_transaction("Sharma ji ne 5 sau rupaye diye")
    assert x.amount == 500


def test_second_employer_without_amount_is_flagged():
    x = extract_transaction("Sharma ji ne 500 rupaye diye aur Ramesh ji ko 300 diye")
    assert any("employer" in q for q in x.needs_clarification)


def test_two_employers_detected_even_with_no_extra_amount():
    x = extract_transaction("Sharma ji ne aaj diye, Ramesh ji ne bhi diye")
    assert any("employer" in q for q in x.needs_clarification)


def test_single_employer_not_flagged_as_multiple():
    x = extract_transaction("Aaj Sharma ji ke yahan 8 ghante kaam kiya, 700 rupaye milenge.")
    assert not any("employer" in q for q in x.needs_clarification)
