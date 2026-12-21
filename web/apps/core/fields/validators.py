from django.core.validators import RegexValidator
from django.db import models

phone_validator = RegexValidator(
    regex=r"^[0-9+\-\s()]{5,30}$",
    message="Enter a valid phone number containing digits, spaces, +, -, or parentheses.",
)


class NormalizedEmailField(models.EmailField):
    """EmailField that strips whitespace and lowercases values before persistence."""

    def get_prep_value(self, value):
        value = super().get_prep_value(value)
        if isinstance(value, str):
            return value.strip().lower()
        return value
