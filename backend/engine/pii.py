"""
PII (Personally Identifiable Information) masking module.

Masks sensitive Indian identifiers before text is sent to the LLM.
Even though the LLM runs locally, masking is defence-in-depth:
logs, debug output, and future features may inadvertently expose PII.

Supported identifiers:
  - PAN (Permanent Account Number)
  - Aadhaar (12-digit UID)
  - GSTIN (15-character GST Identification Number)
  - Phone numbers (Indian mobile / landline)
  - Email addresses
  - Bank account numbers (8-18 digit sequences labelled as A/C)
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field


@dataclass
class MaskingResult:
    """Result of masking PII in a text."""
    masked_text: str
    entities_found: dict[str, int] = field(default_factory=dict)


# ── Regex patterns ─────────────────────────────────────────────────────

# PAN: 5 uppercase letters + 4 digits + 1 uppercase letter
_PAN_RE = re.compile(r"\b[A-Z]{5}\d{4}[A-Z]\b")

# TAN: 4 uppercase letters + 5 digits + 1 uppercase letter
_TAN_RE = re.compile(r"\b[A-Z]{4}\d{5}[A-Z]\b")

# Aadhaar: 12 digits, optionally separated by spaces or hyphens
_AADHAAR_RE = re.compile(r"\b\d{4}[\s\-]?\d{4}[\s\-]?\d{4}\b")

# GSTIN: 2 digits + PAN (10 chars) + 1 digit + Z + 1 alphanumeric
_GSTIN_RE = re.compile(r"\b\d{2}[A-Z]{5}\d{4}[A-Z]\d[A-Z\d][Z][A-Z\d]\b")

# DIN: Document Identification Number (typically 20 alphanumeric chars)
_DIN_RE = re.compile(r"\b(?:DIN|Document\s*Identification\s*Number)[\s\.:-]*([A-Z0-9]{20})\b", re.IGNORECASE)

# Indian mobile: optional +91/0 prefix, then 10 digits starting with 6-9
_PHONE_RE = re.compile(r"(?:\+91[\s\-]?|0)?[6-9]\d{9}\b")

# Email (simplified but practical)
_EMAIL_RE = re.compile(
    r"\b[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}\b"
)

# Bank account number: "A/C" or "Account" followed by 8-18 digits
_BANK_ACCT_RE = re.compile(
    r"(?:A/C|Account|Acct)[\s.:]*(\d{8,18})\b",
    re.IGNORECASE,
)


# ── Masking functions ─────────────────────────────────────────────────

def _mask_pan(text: str) -> tuple[str, int]:
    """Mask PAN numbers: ABCDE1234F → AB***XXXF"""
    count = len(_PAN_RE.findall(text))
    def replacer(m: re.Match) -> str:
        pan = m.group()
        return f"{pan[:2]}***{pan[5:8]}*"
    return _PAN_RE.sub(replacer, text), count


def _mask_tan(text: str) -> tuple[str, int]:
    """Mask TAN numbers: MUMT12345F → MU**XXXF"""
    count = len(_TAN_RE.findall(text))
    def replacer(m: re.Match) -> str:
        tan = m.group()
        return f"{tan[:2]}**XXX{tan[-1]}"
    return _TAN_RE.sub(replacer, text), count


def _mask_din(text: str) -> tuple[str, int]:
    """Mask DIN: DIN 20231256000000AAAAAA → DIN 2023********AAAAAA"""
    count = len(_DIN_RE.findall(text))
    def replacer(m: re.Match) -> str:
        din = m.group(1)
        prefix = m.group(0)[: m.start(1) - m.start(0)]
        return f"{prefix}{din[:4]}{'*' * 10}{din[-6:]}"
    return _DIN_RE.sub(replacer, text), count


def _mask_aadhaar(text: str) -> tuple[str, int]:
    """Fully mask Aadhaar numbers: 1234 5678 9012 → XXXX XXXX XXXX"""
    count = len(_AADHAAR_RE.findall(text))
    return _AADHAAR_RE.sub("XXXX XXXX XXXX", text), count


def _mask_gstin(text: str) -> tuple[str, int]:
    """Partially mask GSTIN: 27AABCU9603R1ZM → 27***********ZM"""
    count = len(_GSTIN_RE.findall(text))
    def replacer(m: re.Match) -> str:
        gstin = m.group()
        return f"{gstin[:2]}{'*' * 11}{gstin[-2:]}"
    return _GSTIN_RE.sub(replacer, text), count


def _mask_phone(text: str) -> tuple[str, int]:
    """Mask phone numbers: 9876543210 → 98XXXXXX10"""
    count = len(_PHONE_RE.findall(text))
    def replacer(m: re.Match) -> str:
        phone = m.group()
        digits = re.sub(r"\D", "", phone)
        if len(digits) >= 10:
            return f"{digits[:2]}XXXXXX{digits[-2:]}"
        return "XX-MASKED-XX"
    return _PHONE_RE.sub(replacer, text), count


def _mask_email(text: str) -> tuple[str, int]:
    """Mask emails: user@example.com → u***@e***.com"""
    count = len(_EMAIL_RE.findall(text))
    def replacer(m: re.Match) -> str:
        email = m.group()
        local, domain = email.rsplit("@", 1)
        domain_parts = domain.rsplit(".", 1)
        masked_local = f"{local[0]}***" if local else "***"
        masked_domain = f"{domain_parts[0][0]}***" if domain_parts[0] else "***"
        tld = domain_parts[1] if len(domain_parts) > 1 else "com"
        return f"{masked_local}@{masked_domain}.{tld}"
    return _EMAIL_RE.sub(replacer, text), count


def _mask_bank_account(text: str) -> tuple[str, int]:
    """Mask bank account numbers: A/C 1234567890 → A/C XXXX****7890"""
    count = len(_BANK_ACCT_RE.findall(text))
    def replacer(m: re.Match) -> str:
        acct = m.group(1)
        prefix = m.group(0)[: m.start(1) - m.start(0)]
        return f"{prefix}{'X' * (len(acct) - 4)}{acct[-4:]}"
    return _BANK_ACCT_RE.sub(replacer, text), count


def mask_pii(text: str) -> MaskingResult:
    """
    Apply all PII masking rules to the given text.

    Parameters
    ----------
    text : str
        Raw text (typically extracted from a PDF notice).

    Returns
    -------
    MaskingResult
        The masked text and a count of each entity type found.
    """
    entities: dict[str, int] = {}

    # Order matters: GSTIN contains a PAN, so mask GSTIN first
    text, count = _mask_gstin(text)
    if count:
        entities["GSTIN"] = count

    text, count = _mask_pan(text)
    if count:
        entities["PAN"] = count

    text, count = _mask_tan(text)
    if count:
        entities["TAN"] = count

    text, count = _mask_aadhaar(text)
    if count:
        entities["Aadhaar"] = count

    text, count = _mask_din(text)
    if count:
        entities["DIN"] = count


    text, count = _mask_bank_account(text)
    if count:
        entities["Bank Account"] = count

    text, count = _mask_phone(text)
    if count:
        entities["Phone"] = count

    text, count = _mask_email(text)
    if count:
        entities["Email"] = count

    return MaskingResult(masked_text=text, entities_found=entities)
