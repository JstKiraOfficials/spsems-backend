"""
apps/core/identifiers.py — Login identifier normalisation helpers.

Pure string utilities used when deriving composite usernames from matric or
staff identifiers and platform emails (BA rules: username uniqueness across
tenants, decision row 13).

No database access and no Django settings are read here.
"""

import unicodedata


def normalise_identifier(raw: str) -> str:
    """
    Normalise a matric/staff identifier for storage and comparison.

    Processing:
        - strips leading/trailing whitespace,
        - removes every internal whitespace character,
        - uppercases the result (Unicode-aware).

    Args:
        raw: the identifier exactly as supplied by a client or import file.

    Returns:
        The normalised identifier string.

    Raises:
        ValueError: if the input is empty after stripping, longer than 64
            characters, or contains any Unicode control character
            (categories starting with ``C``), which have no legitimate place
            in an identifier (BA rule: identifier sanitisation).
    """
    stripped = raw.strip()
    # Remove every internal whitespace character, not just ASCII spaces.
    collapsed = "".join(stripped.split())
    upper = collapsed.upper()

    # Length cap protects the composite username budget downstream.
    if not upper:
        raise ValueError("Identifier must not be empty.")
    if len(upper) > 64:
        raise ValueError("Identifier must not exceed 64 characters.")
    # Control/format characters (category C*) are rejected outright.
    if any(unicodedata.category(char).startswith("C") for char in upper):
        raise ValueError("Identifier must not contain control characters.")
    return upper


def build_username(institution_code: str, normalised: str) -> str:
    """
    Compose an institutional username from code and normalised identifier.

    Args:
        institution_code: the tenant's institution code (already validated).
        normalised: the output of :func:`normalise_identifier`.

    Returns:
        The composite username ``"<institution_code>:<normalised>"`` as fixed
        by decisions-log row 13.
    """
    return f"{institution_code}:{normalised}"


def build_platform_username(email: str) -> str:
    """
    Compose the username for a platform administrator account.

    Args:
        email: the administrator's email address.

    Returns:
        The composite username ``"platform:<lowercased email>"``.
    """
    return f"platform:{email.strip().lower()}"
