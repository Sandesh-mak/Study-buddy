"""Application-wide typed exception hierarchy for Study Buddy."""


class StudyBuddyError(Exception):
    """Base exception for all Study Buddy domain and infrastructure errors."""


class ConfigurationError(StudyBuddyError):
    """Raised when required environment or application configuration is missing/invalid."""


class ValidationError(StudyBuddyError):
    """Raised when user or caller input fails validation rules."""


class AuthenticationError(StudyBuddyError):
    """Raised when credentials or JWT tokens are missing, invalid, or expired."""


class AuthorizationError(StudyBuddyError):
    """Raised when an authenticated user lacks permission for an action or resource."""


class NotFoundError(StudyBuddyError):
    """Raised when a requested record does not exist within the caller's ownership scope."""


class ConflictError(StudyBuddyError):
    """Raised on duplicate identifiers, dependency cycles, or violated state rules."""
