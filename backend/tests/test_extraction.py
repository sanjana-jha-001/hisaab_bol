from app.services.extraction import extract_transaction

def test_work_entry():
    x=extract_transaction("Aaj Sharma ji ke yahan 8 ghante kaam kiya, 700 rupaye milenge.")
    assert x.employer and "Sharma" in x.employer
    assert x.amount==700 and x.hours_worked==8 and x.transaction_type=="work"

def test_advance():
    x=extract_transaction("Ramesh bhai se 1000 rupaye advance liye.")
    assert x.amount==1000 and x.transaction_subtype=="advance"

def test_missing_employer_requests_clarification():
    x=extract_transaction("Aaj 8 ghante kaam kiya, 700 rupaye milenge.")
    assert x.employer is None and any("Employer" in q for q in x.needs_clarification)

def test_devanagari_amount():
    x=extract_transaction("शर्मा जी के यहाँ 8 घंटे काम किया, 700 रुपये मिलेंगे।")
    assert x.amount==700 and x.transaction_type=="work"



def test_hindi_employer_name_extraction():
    x = extract_transaction(
        "शर्मा जी के यहां 8 घंटे काम किया, 700 रुपये मिलेंगे।"
    )
    assert x.employer == "शर्मा जी"


def test_english_employer_name_extraction():
    x = extract_transaction(
        "Aaj Sharma ji ke yahan 8 ghante kaam kiya, 700 rupaye milenge."
    )
    assert x.employer == "Sharma Ji"


def test_hinglish_number_words_for_hours():
    x = extract_transaction(
        "Aaj Sharma ji ke yahan paanch ghante kaam kiya, saat sau rupaye milenge."
    )
    assert x.hours_worked == 5
    assert x.amount == 700


def test_devanagari_number_words_for_hours():
    x = extract_transaction(
        "आज शर्मा जी के यहाँ पाँच घंटे काम किया, 700 रुपये मिलेंगे।"
    )
    assert x.hours_worked == 5
    assert x.amount == 700


def test_numeric_hours_still_work():
    x = extract_transaction(
        "Aaj Sharma ji ke yahan 5 ghante kaam kiya, 700 rupaye milenge."
    )
    assert x.hours_worked == 5


def test_larger_hinglish_number_for_hours():
    x = extract_transaction(
        "Aaj Sharma ji ke yahan das ghante kaam kiya, 1000 rupaye milenge."
    )
    assert x.hours_worked == 10