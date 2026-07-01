"""Custom exceptions used by the benchmark generator."""


class MDBGError(Exception):
    """Base exception for add-in failures."""


class ConfigurationError(MDBGError):
    """Raised when a user or JSON configuration is invalid."""


class GeometryGenerationError(MDBGError):
    """Raised when Fusion geometry creation fails."""


class CollisionError(MDBGError):
    """Raised when a requested placement cannot be made collision-free."""
