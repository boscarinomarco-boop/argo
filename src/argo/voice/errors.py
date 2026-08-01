class VoiceError(RuntimeError):
    """Base error for voice input and output."""


class VoiceDependencyError(VoiceError):
    """Raised when an external voice dependency is unavailable."""
