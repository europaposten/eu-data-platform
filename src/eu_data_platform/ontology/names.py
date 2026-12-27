"""Deterministic organisation-name normalisation for cross-source matching."""

from __future__ import annotations

import hashlib
import re

LEGAL_SUFFIX = re.compile(
    r"\s+(incorporated|corporation|company|limited|llc|ltd|inc|corp|plc|gmbh|"
    r"aps|asa|spa|sarl|sas|oyj|oy|ab|nv|bv|ag|sa|as)$"
)
NON_ALNUM = re.compile(r"[^a-z0-9]+")
WHITESPACE = re.compile(r"\s+")


def normalize_org_name(value: str | None) -> str | None:
    text = NON_ALNUM.sub(" ", (value or "").lower())
    text = WHITESPACE.sub(" ", text).strip()
    text = LEGAL_SUFFIX.sub("", text).strip()
    if len(text) < 3:
        return None
    return text


def org_id_for(name: str | None, country_code: str | None) -> str | None:
    normalized = normalize_org_name(name)
    if not normalized:
        return None
    country = (country_code or "").strip().upper()
    return hashlib.md5(f"{normalized}|{country}".encode()).hexdigest()
