import re
from datetime import date, datetime, timedelta, timezone
from app.schemas.transaction import ExtractionResult

# Conservative MVP parser. It creates a draft only; the user must confirm before saving.

# India has no DST, so a fixed +05:30 offset is exact and needs no tz database.
IST = timezone(timedelta(hours=5, minutes=30))

_PUNCT = ".,!?;:।'\"()"


def today_local() -> date:
    """Today's date in India (IST), not the server's timezone."""
    return datetime.now(IST).date()


UNITS = {
    "एक": 1, "दो": 2, "तीन": 3, "चार": 4, "पांच": 5, "पाँच": 5,
    "छह": 6, "सात": 7, "आठ": 8, "नौ": 9, "दस": 10,
    "बीस": 20, "तीस": 30, "चालीस": 40, "पचास": 50, "साठ": 60,
    "सत्तर": 70, "अस्सी": 80, "नब्बे": 90,
    "ek": 1, "do": 2, "teen": 3, "char": 4, "chaar": 4,
    "paanch": 5, "panch": 5, "cheh": 6, "chhah": 6,
    "saat": 7, "aath": 8, "nau": 9, "das": 10,
    "bees": 20, "tees": 30, "chalis": 40, "pachaas": 50,
    "saath": 60, "sattar": 70, "assi": 80, "nabbe": 90,
}
HUNDRED_WORDS = {"सौ", "sau"}
THOUSAND_WORDS = {"हजार", "हज़ार", "hazaar", "hazar"}
CURRENCY = r"(?:रुपये|रुपया|रु\.?|रूपये|रूपया|rs\.?|rupees?|rupaye|rupya|₹)"

# Words that can come before an employer's name but are not part of the name.
FILLER_WORDS = {
    "aaj", "kal", "parso", "today", "yesterday",
    "kaam", "kiya", "kiye", "kam", "worked", "work",
    "ne", "mujhe", "mujhko", "maine", "mai", "main", "mein",
    "ke", "ki", "ka", "se", "aur",
    "आज", "कल", "परसों", "काम", "किया", "किये", "मैंने", "मैने", "मुझे", "ने", "से", "और", "के", "की", "का",
}

MONTHS = (
    r"(?:january|february|march|april|may|june|july|august|september|"
    r"october|november|december|jan|feb|mar|apr|jun|jul|aug|sep|sept|oct|nov|dec)"
)
# Explicit calendar dates such as "25 November" or "25/11/2026". Not supported yet.
EXPLICIT_DATE = (
    rf"(?:(?<!\w)\d{{1,2}}\s+{MONTHS}\b|{MONTHS}\s+\d{{1,2}}\b"
    rf"|(?<!\w)\d{{1,2}}[/.-]\d{{1,2}}[/.-]\d{{2,4}}\b)"
)

# Words after an employer name that mark the start of the sentence's action.
EMPLOYER_MARKER = r"(?:ji|जी|bhai|भाई)"
EMPLOYER_CONNECTOR = r"(?:ke yahan|ke yahaan|के यहाँ|के यहां|ke|के|ne|ने|se|से|ko|को)"


def _date_from_text(text: str) -> date:
    t = text.lower()
    today = today_local()
    # (?<!\w) and (?!\w) are used instead of \b, because \b does not work
    # next to Devanagari vowel signs (e.g. the ending of "परसों").
    if re.search(r"(?<!\w)(parso|परसों)(?!\w)", t):
        return today - timedelta(days=2)
    if re.search(r"(?<!\w)(kal|yesterday|कल)(?!\w)", t):
        return today - timedelta(days=1)
    return today


def _parse_amount_words(phrase: str) -> int | None:
    """Parse a spoken or written amount: '700', '2 hazaar', 'saat sau', 'ek hazaar'."""
    total = 0
    current = 0
    tokens = phrase.lower().replace(",", "").split()
    if not tokens:
        return None
    for token in tokens:
        if token.isdigit():
            current += int(token)
        elif token in UNITS:
            current += UNITS[token]
        elif token in HUNDRED_WORDS:
            current = max(current, 1) * 100
        elif token in THOUSAND_WORDS:
            total += max(current, 1) * 1000
            current = 0
        else:
            return None
    value = total + current
    return value if value > 0 else None


def _parse_number_words(phrase: str) -> int | None:
    total = 0
    current = 0
    tokens = phrase.lower().split()
    if not tokens:
        return None
    for token in tokens:
        if token in UNITS:
            current += UNITS[token]
        elif token in HUNDRED_WORDS:
            current = max(current, 1) * 100
        elif token in THOUSAND_WORDS:
            total += max(current, 1) * 1000
            current = 0
        else:
            return None
    value = total + current
    return value if value > 0 else None


def _amounts(text: str) -> list[int]:
    values: list[int] = []

    number_words = (
        "एक|दो|तीन|चार|पांच|पाँच|छह|सात|आठ|नौ|दस|बीस|तीस|"
        "चालीस|पचास|साठ|सत्तर|अस्सी|नब्बे|सौ|हजार|हज़ार|"
        "ek|do|teen|char|chaar|paanch|panch|cheh|chhah|"
        "saat|aath|nau|das|bees|tees|chalis|pachaas|"
        "saath|sattar|assi|nabbe|sau|hazaar|hazar"
    )

    multiplier = r"(?:सौ|sau|हजार|हज़ार|hazaar|hazar)"
    amount_token = (
        rf"(\d[\d,]*(?:\s+{multiplier})?|(?:{number_words})"
        rf"(?:\s+(?:{number_words})){{0,3}})"
    )

    # Currency symbol or "Rs" BEFORE the amount, e.g. "₹700" or "Rs. 700"
    prefix_pattern = re.compile(
        rf"(?:₹|(?<![a-z])rs\.?)\s*{amount_token}",
        re.I
    )

    # Amount followed by an explicit currency word
    currency_pattern = re.compile(
        rf"{amount_token}\s*{CURRENCY}",
        re.I
    )

    # Amount followed by natural wage-related expressions
    wage_pattern = re.compile(
        rf"{amount_token}\s*(?:मिलेगा|मिलेंगे|मिलेगी|"
        rf"देगा|देंगे|दूँगा|दूंगा|मिले|"
        rf"milega|milenge|milegi|dega|denge|dunga|mile)\b",
        re.I
    )

    # Amount followed by a payment or advance verb, with no currency word,
    # e.g. "500 diye", "2 hazaar liye", "500 advance liya".
    verb_pattern = re.compile(
        rf"{amount_token}\s*(?:diye|diya|di|liye|liya|li|advance|peshgi|"
        rf"दिए|दिया|दी|लिए|लिया|लिये|एडवांस|पेशगी)(?!\w)",
        re.I
    )

    for pattern in (prefix_pattern, currency_pattern, wage_pattern, verb_pattern):
        for match in pattern.finditer(text):
            value = _parse_amount_words(match.group(1))

            if value and value not in values:
                values.append(value)

    return values


def _clean_name(name: str) -> str:
    """Remove filler and date words from the start of a captured name."""
    name = re.sub(rf"^(?:{EXPLICIT_DATE})\s+", "", name, flags=re.I)
    parts = name.split()
    while parts and parts[0].lower().strip(_PUNCT) in FILLER_WORDS:
        parts.pop(0)
    return " ".join(parts).strip(" ,.-")


def _employer(text: str) -> str | None:
    patterns = [
        (rf"([\w\u0900-\u097F ]{{2,35}}?)\s+(?:ji|जी)\s+{EMPLOYER_CONNECTOR}", " Ji", " जी"),
        (rf"([\w\u0900-\u097F ]{{2,35}}?)\s+(?:bhai|भाई)\s+{EMPLOYER_CONNECTOR}", " Bhai", " भाई"),
    ]
    for pattern, roman_suffix, hindi_suffix in patterns:
        match = re.search(pattern, text, re.I)
        if match:
            name = _clean_name(match.group(1))
            if name:
                suffix = hindi_suffix if any("\u0900" <= c <= "\u097f" for c in name) else roman_suffix
                return (name if name.endswith(("जी", " Ji", "भाई", " Bhai")) else name + suffix).strip()
    return None


def _employer_mentions(text: str) -> int:
    """How many 'ji'/'bhai' employer markers appear. More than one means more than one employer."""
    return len(re.findall(
        rf"(?<!\w){EMPLOYER_MARKER}(?=\s+{EMPLOYER_CONNECTOR}(?:\s|$))", text, re.I
    ))


def _has(lower: str, words: list[str]) -> bool:
    """Whole-word match for single words (so 'mile' does not match 'milenge'),
    substring match for multi-word phrases such as 'kaam kiya'."""
    tokens = {t.strip(_PUNCT) for t in lower.split()}
    for w in words:
        if " " in w:
            if w in lower:
                return True
        elif w in tokens:
            return True
    return False


def extract_transaction(text: str) -> ExtractionResult:
    raw = text.strip()
    lower = raw.lower()

    employer = _employer(raw)
    amounts = _amounts(raw)

    # Recognise numeric and Hindi/Hinglish number words for hours.
    hour_number_words = "|".join(
        re.escape(word)
        for word in sorted(UNITS.keys(), key=len, reverse=True)
    )

    hours_match = re.search(
        rf"(\d+(?:\.\d+)?|{hour_number_words})\s*"
        rf"(?:ghante|ghanta|hours?|hrs?|घंटे|घंटा)",
        lower,
        re.I
    )

    if hours_match:
        hours_token = hours_match.group(1)

        if re.fullmatch(r"\d+(?:\.\d+)?", hours_token):
            hours = float(hours_token)
        else:
            parsed_hours = _parse_number_words(hours_token)
            hours = float(parsed_hours) if parsed_hours is not None else None
    else:
        hours = None

    advance = _has(lower, [
        "advance", "peshgi", "एडवांस", "पेशगी",
    ])

    work = _has(lower, [
        "kaam kiya", "kam kiya", "worked", "work kiya",
        "काम किया", "काम करा", "मजदूरी की",
        "milenge", "milega", "milegi", "milna hai", "milne hain",
        "मिलेंगे", "मिलने हैं", "बकाया",
    ])

    payment = _has(lower, [
        "diye", "diya", "mila", "mili", "mile", "received",
        "paid", "de diye", "mil gaye", "liye", "liya",
        "दिए", "दिया", "मिले", "मिली", "मिला",
        "प्राप्त हुए",
    ])

    kind = subtype = None

    if advance:
        kind, subtype = "payment", "advance"
    elif work:
        kind, subtype = "work", "wage"
    elif payment:
        kind, subtype = "payment", "payment"

    amount = amounts[0] if amounts else None
    questions = []

    if not employer:
        questions.append("Employer ka naam batayein.")

    if not kind:
        questions.append("Yeh kaam ki entry hai ya payment/advance?")

    if amount is None:
        questions.append("Rakam clear nahi hui. Kitne rupaye?")

    if kind == "work" and hours is None:
        questions.append("Kitne ghante kaam kiya? (Agar pata ho)")

    # More than one employer named: the parser cannot save two entries from one sentence.
    if _employer_mentions(raw) > 1:
        questions.append("Ek se zyada employer ka naam mila. Ek sentence mein ek hi entry bolein.")

    # Several amounts in one sentence: the parser cannot know which one is right.
    if len(amounts) > 1:
        questions.append("Ek se zyada rakam mili. Kaunsa amount sahi hai?")

    # Work and payment words in the same sentence: the parser cannot know the type.
    signals = set()
    if work:
        signals.add("work")
    if payment or advance:
        signals.add("payment")
    if len(signals) > 1:
        questions.append("Kaam ki entry hai ya payment? Dono tarah ke shabd mile hain.")

    # Hours mentioned but a payment word used: ask, do not assume.
    if hours is not None and kind == "payment" and not advance:
        questions.append("Ghante bataye gaye hain. Yeh kaam ki entry hai ya payment?")

    # Explicit dates are not supported; the date would silently default to today.
    if re.search(EXPLICIT_DATE, raw, re.I):
        questions.append("Tarikh aaj, kal ya parso tak samjhi jaati hai. Sahi tarikh confirm karein.")

    return ExtractionResult(
        employer=employer,
        date=_date_from_text(raw),
        hours_worked=hours,
        amount=amount,
        transaction_type=kind,
        transaction_subtype=subtype,
        description=raw,
        needs_clarification=questions
    )
