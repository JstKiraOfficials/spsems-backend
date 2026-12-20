"""
apps/core/tests/test_identifiers.py — Tests for identifier normalisation.

Verifies whitespace handling, case folding, the length ceiling, control
character rejection, and composite username formatting (BA rules: identifier
sanitisation and tenant-unique usernames).
"""

import pytest

from apps.core.identifiers import (
    build_platform_username,
    build_username,
    normalise_identifier,
)


class TestNormaliseIdentifier:
    """Tests for normalise_identifier."""

    @pytest.mark.parametrize(
        ("raw", "expected"),
        [
            ("cs/2023/1234", "CS/2023/1234"),
            ("  ab123cd  ", "AB123CD"),
            ("mat  56 78", "MAT5678"),
            ("staff-09\tid", "STAFF-09ID"),
        ],
    )
    def test_strips_collapses_and_uppercases(self, raw: str, expected: str) -> None:
        """
        Whitespace is stripped/removed and the result uppercased.

        Args:
            raw: identifier as supplied by a client.
            expected: the required normalised form.

        Raises:
            AssertionError: when normalisation output differs.
        """
        assert normalise_identifier(raw) == expected

    @pytest.mark.parametrize(
        "raw",
        ["", "   ", "x" * 65, "bad\x00id", "rtl\u202eid"],
    )
    def test_invalid_inputs_raise_value_error(self, raw: str) -> None:
        """
        Empty, overlong, and control-containing inputs are rejected.

        Raises:
            AssertionError: if any invalid input fails to raise ValueError.
        """
        with pytest.raises(ValueError):
            normalise_identifier(raw)

    def test_sixty_four_characters_are_allowed(self) -> None:
        """
        The documented 64-character ceiling is inclusive.

        Raises:
            AssertionError: if a maximal identifier is rejected.
        """
        assert normalise_identifier("a" * 64) == "A" * 64


class TestUsernameBuilders:
    """Tests for composite username construction."""

    def test_build_username_joins_code_and_identifier(self) -> None:
        """
        Institutional usernames use the code:identifier format.

        Raises:
            AssertionError: on any formatting deviation.
        """
        assert build_username("unilag", "CS/2023/1234") == "unilag:CS/2023/1234"

    def test_build_platform_username_lowercases_email(self) -> None:
        """
        Platform usernames namespace a trimmed, lowercased email.

        Raises:
            AssertionError: on any formatting deviation.
        """
        assert build_platform_username("  Admin@Example.COM ") == "platform:admin@example.com"
