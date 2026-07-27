from abc import ABC, abstractmethod

from argo.memory.models import Memory


class BaseExtractor(ABC):
    """Base class for all semantic memory extractors."""

    @abstractmethod
    def extract(self, text: str) -> list[Memory]:
        """Extract memories from a text."""
