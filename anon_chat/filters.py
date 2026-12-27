"""Refuses contact details before both students reveal. It lowers casual leakage;
Report and Block remain the real safety net."""
import re
import unicodedata

BN_DIGITS = str.maketrans("০১২৩৪৫৬৭৮৯", "0123456789")
ZERO_WIDTH = re.compile("[\u200b-\u200f\u2060\ufeff]")
NUMBER_WORDS = {
    w: str(i)
    for i, words in enumerate([
        "zero shunno শূন্য", "one ek এক", "two dui দুই", "three tin তিন", "four char চার",
        "five pach panch পাঁচ", "six choy chhoy ছয়", "seven sat shat সাত", "eight aat আট", "nine noy নয়",
    ])
    for w in unicodedata.normalize("NFKC", words).split()
}
PLATFORM = r"\b(whats ?app|telegram|messenger|facebook|fb|instagram|insta|ig|snapchat|snap|imo|viber|discord)\b"
INTENT = r"\b(my|add|dm|msg|message|inbox|knock|ping|text|find|follow|id|username|handle|number|amar|tomar)\b"
PATTERNS = {
    "email": r"[\w.+-]+\s*(@|\(at\)|\[at\])\s*[\w-]+\s*(\.|\(dot\)|\[dot\]|\bdot\b)\s*[a-z]{2,}"
             r"|\b\w+ at \w+ dot (com|net|org|bd|edu)\b",
    "link": r"https?://|\bwww\.|\b[\w-]+\.(com|net|org|io|me|bd|co|ly|gg)\b",
    "handle": r"(?<![\w])@[a-z0-9_.]{3,}",
    "ask": r"\b(your|ur|tomar|apnar)\s+(phone number|number|num|nambar|email|gmail)\b"
           r"|\b(number|nambar)\s+(dao|daw|den)\b",
    "underscore": r"\b[a-z0-9.]+_[a-z0-9_.]+",
    "gram": r"\bon (the )?gram\b",
}


def _normalise(text):
    text = unicodedata.normalize("NFKC", ZERO_WIDTH.sub("", text)).translate(BN_DIGITS).lower()
    # "w h a t s a p p" -> "whatsapp"
    return re.sub(r"\b(?:[a-z][ .\-_*]){2,}[a-z]\b", lambda m: re.sub(r"[ .\-_*]", "", m[0]), text)


def find_contact_info(text):
    """Return the kind of contact detail found, or None."""
    t = _normalise(text)
    for kind, pattern in PATTERNS.items():
        if re.search(pattern, t):
            return kind
    digits = re.sub(r"[a-z\u0980-\u09ff]+", lambda m: NUMBER_WORDS.get(m[0], m[0]), t)
    digits = re.sub(r"(?<=\d)o|o(?=\d)", "0", digits)  # the letter o typed as zero
    if re.search(r"(?:\d[\s.\-_()/,*|+]*){7,}", digits):
        return "phone"
    for m in re.finditer(PLATFORM, t):
        near = t[max(0, m.start() - 30): m.start()] + " " + t[m.end(): m.end() + 30]
        if re.search(INTENT, near) or re.match(r"\s*[:=\-]\s*\S", t[m.end():]):
            return "social"
    return None
