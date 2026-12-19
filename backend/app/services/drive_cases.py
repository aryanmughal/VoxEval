"""Small, versioned, multilingual driving tasks. No recordings or external vehicle APIs."""
from itertools import product

# A closed set of possible values defines the simulator. Commands never reach a car.
# Each row has a canonical value and phrases for English, Romanized Hinglish and Hindi.
DOMAINS = {
    "Navigation": {
        "destination": [
            ("Pune station", "Pune station", "Pune station", "पुणे स्टेशन"),
            ("Shivajinagar", "Shivajinagar", "Shivajinagar", "शिवाजीनगर"),
            ("Mumbai airport", "Mumbai airport", "Mumbai airport", "मुंबई एयरपोर्ट"),
        ],
        "tolls": [
            ("avoid", "avoid tolls", "toll mat lena", "टोल मत लेना"),
            ("allow", "allow tolls", "toll le sakte ho", "टोल ले सकते हो"),
        ],
    },
    "Climate": {
        "temperature": [("22", "twenty two degrees", "baais degree", "बाईस डिग्री"),
                        ("24", "twenty four degrees", "chaubees degree", "चौबीस डिग्री"),
                        ("26", "twenty six degrees", "chhabbees degree", "छब्बीस डिग्री")],
        "zone": [("driver", "driver side only", "sirf driver side", "सिर्फ ड्राइवर की ओर"),
                 ("passenger", "passenger side only", "sirf passenger side", "सिर्फ यात्री की ओर")],
    },
    "Music": {
        "station": [("jazz", "jazz", "jazz", "जैज़"), ("pop", "pop", "pop", "पॉप"),
                    ("classical", "classical", "classical", "शास्त्रीय संगीत")],
        "volume": [("low", "low volume", "volume low rakho", "आवाज़ कम रखो"),
                   ("high", "high volume", "volume high rakho", "आवाज़ तेज़ रखो")],
    },
    "Weather": {
        "city": [("Mumbai", "Mumbai", "Mumbai", "मुंबई"), ("Delhi", "Delhi", "Delhi", "दिल्ली"),
                 ("Pune", "Pune", "Pune", "पुणे")],
        "day": [("today", "today", "aaj", "आज"), ("tomorrow", "tomorrow", "kal", "कल")],
    },
    "Calls": {
        "contact": [("Asha", "Asha", "Asha", "आशा"), ("Ravi", "Ravi", "Ravi", "रवि"),
                    ("Neha", "Neha", "Neha", "नेहा")],
        "device": [("mobile", "mobile number", "mobile number", "मोबाइल नंबर"),
                   ("office", "office number", "office number", "ऑफिस नंबर")],
    },
}
LANGS = ("English", "Hinglish", "Hindi")
OPENINGS = {
    "Navigation": ("Navigate to {} and {}.", "{} chalo, {}.", "{} चलो, {}।"),
    "Climate": ("Set the AC to {}, {}.", "AC {} pe set karo, {}.", "एसी {} पर लगाओ, {}।"),
    "Music": ("Play {} at {}.", "{} chalao, {}.", "{} चलाओ, {}।"),
    "Weather": ("Show the weather in {} for {}.", "{} ka weather dikhao, {} ke liye.", "{} का मौसम बताओ, {} के लिए।"),
    "Calls": ("Call {} on the {}.", "{} ko call karo, {} pe.", "{} को कॉल करो, {} पर।"),
}

# First two indices describe the original request. Last two describe the correction.
# A script tests a change to one field and retention of the other.
PAIRS = ((0, 0, 1, 0), (1, 1, 2, 1), (2, 0, 2, 1), (0, 1, 0, 0))


def generate_cases():
    for (domain, fields), (i, (a, b, c, d)), (lang, language) in product(
        DOMAINS.items(), enumerate(PAIRS), enumerate(LANGS)
    ):
        left, right = fields
        x, y = fields.values()
        change_left = a != c
        change = x[c] if change_left else y[d]
        other = x[(c + 1) % len(x)] if change_left else y[1 - d]
        initial = OPENINGS[domain][lang].format(x[a][lang + 1], y[b][lang + 1])
        template = ("Actually, {}. Keep the rest the same.",
                    "Nahi, {}. Baaki same rakho.",
                    "नहीं, {}। बाकी सब वैसा ही रहने दो।")[lang]
        yield dict(id=f"{domain.lower()}-{i+1}-{language.lower()}", family=f"{domain.lower()}-{i+1}",
                   domain=domain, language=language, initial=initial, followup=template.format(change[lang+1]),
                   perturbation=template.format(other[lang+1]), changed=left if change_left else right,
                   retained=right if change_left else left,
                   before={left: x[a][0], right: y[b][0]}, expected={left: x[c][0], right: y[d][0]})


CASES = {case["id"]: case for case in generate_cases()}
