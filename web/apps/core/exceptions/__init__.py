class ZenoCRMError(Exception):
    """Base application exception."""


class TenantAccessDeniedError(ZenoCRMError):
    """Raised when a user attempts to access or modify another organization's record."""


class InvalidLeadConversionError(ZenoCRMError):
    """Raised when a lead cannot be converted due to status or data constraints."""


class InvalidDealTransitionError(ZenoCRMError):
    """Raised when a deal stage transition violates business rules."""
