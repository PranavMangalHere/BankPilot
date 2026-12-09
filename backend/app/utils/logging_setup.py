"""PII-safe logging: a global log-record factory scrubs phone numbers, emails, OTP codes
and income figures from every message. Policy on top of this: never log free text."""
import logging
import re

_PHONE = re.compile(r"(?<![\w.])\+?\d[\d\s-]{8,}\d(?!\w)")
_EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
_CODE = re.compile(r"(?i)\b(code|otp|pin)\b(\W{0,5})\d{4,8}\b")
_INCOME = re.compile(r"(?i)\b(income|salary)\b(\W{0,5})[\d,.]+")


def _mask_phone(match: re.Match) -> str:
    digits = re.sub(r"\D", "", match.group(0))
    return f"***{digits[-4:]}"


def redact(text: str) -> str:
    text = _CODE.sub(lambda m: f"{m.group(1)}{m.group(2)}[redacted]", text)
    text = _INCOME.sub(lambda m: f"{m.group(1)}{m.group(2)}[redacted]", text)
    text = _EMAIL.sub("[email]", text)
    return _PHONE.sub(_mask_phone, text)


_installed = False


def configure_logging() -> None:
    """Idempotent. Wraps the record factory so every logger is covered."""
    global _installed
    if _installed:
        return
    original = logging.getLogRecordFactory()

    def factory(*args, **kwargs):
        record = original(*args, **kwargs)
        record.msg = redact(record.getMessage())
        record.args = ()
        return record

    logging.setLogRecordFactory(factory)
    _installed = True
