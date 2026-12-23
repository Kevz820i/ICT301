import pytest
from pydantic import ValidationError

from app.schemas import PasswordChangeRequest, ProfileUpdateRequest


def test_profile_name_length_is_validated():
    assert ProfileUpdateRequest(name="A" * 2).name == "AA"
    assert ProfileUpdateRequest(name="A" * 100).name == "A" * 100

    with pytest.raises(ValidationError):
        ProfileUpdateRequest(name="A")
    with pytest.raises(ValidationError):
        ProfileUpdateRequest(name="A" * 101)


def test_profile_email_must_be_valid():
    assert str(ProfileUpdateRequest(email="User@Example.com").email) == "User@example.com"
    with pytest.raises(ValidationError):
        ProfileUpdateRequest(email="not-an-email")


def test_password_change_requires_strength_and_matching_confirmation():
    valid = PasswordChangeRequest(
        current_password="OldPassword123!",
        new_password="UniqueStrongPassword123!",
        confirm_password="UniqueStrongPassword123!",
    )
    assert valid.new_password == "UniqueStrongPassword123!"

    with pytest.raises(ValidationError):
        PasswordChangeRequest(
            current_password="OldPassword123!",
            new_password="Short1!",
            confirm_password="Short1!",
        )

    with pytest.raises(ValidationError):
        PasswordChangeRequest(
            current_password="OldPassword123!",
            new_password="UniqueStrongPassword123!",
            confirm_password="DifferentPassword123!",
        )

    with pytest.raises(ValidationError):
        PasswordChangeRequest(
            current_password="OldPassword123!",
            new_password="OldPassword123!",
            confirm_password="OldPassword123!",
        )


def test_password_change_rejects_common_password():
    with pytest.raises(ValidationError):
        PasswordChangeRequest(
            current_password="OldPassword123!",
            new_password="Password123456",
            confirm_password="Password123456",
        )
