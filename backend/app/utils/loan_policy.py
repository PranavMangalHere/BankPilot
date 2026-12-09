"""Loan purposes the bank will not finance. Checked before any AI call."""
import re

_PROHIBITED = {
    "weapons": r"guns?|firearms?|rifles?|pistols?|revolvers?|ammunition|ammo|weapons?|explosives?|bombs?|grenades?",
    "drugs": r"drugs?|narcotics?|cocaine|heroin|mdma|ganja|opium|charas|meth",
    "violence": r"hitm[ae]n|contract killing|murder|kidnap\w*|extortion|blackmail|ransom|terror\w*",
    "financial crime": r"money laundering|laundering|counterfeit\w*|hawala|smuggl\w*|fake (?:notes|currency)",
    "gambling": r"gambl\w*|betting|satta|casino",
}

_PATTERNS = [
    (category, re.compile(rf"\b(?:{pattern})\b", re.IGNORECASE))
    for category, pattern in _PROHIBITED.items()
]

REFUSAL_MESSAGE = (
    "This loan purpose is not eligible. BankPilot does not finance weapons, "
    "drugs, violence, financial crime or gambling."
)


def prohibited_category(text: str | None) -> str | None:
    if not text:
        return None
    for category, pattern in _PATTERNS:
        if pattern.search(text):
            return category
    return None
