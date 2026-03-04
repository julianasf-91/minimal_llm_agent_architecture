import re
from typing import Dict, Tuple

EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
PHONE = re.compile(r"(\+?55\s?)?(\(?\d{2}\)?\s?)?\d{4,5}-?\d{4}")
CPF = re.compile(r"\b\d{3}\.\d{3}\.\d{3}-\d{2}\b|\b\d{11}\b")

def redact(text: str) -> Tuple[str, Dict]:
    if not text:
        return text, {"email": 0, "phone": 0, "cpf": 0}

    email_hits = len(EMAIL.findall(text))
    phone_hits = len(PHONE.findall(text))
    cpf_hits = len(CPF.findall(text))

    out = EMAIL.sub("[REDACTED_EMAIL]", text)
    out = PHONE.sub("[REDACTED_PHONE]", out)
    out = CPF.sub("[REDACTED_CPF]", out)

    return out, {"email": email_hits, "phone": phone_hits, "cpf": cpf_hits}
