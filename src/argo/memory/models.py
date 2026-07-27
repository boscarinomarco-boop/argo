from dataclasses import dataclass
from enum import StrEnum


class MemoryCategory(StrEnum):
    """Supported semantic memory categories."""

    IDENTITY = "identity"
    PROFESSION = "profession"
    LOCATION = "location"
    SOFTWARE = "software"
    HARDWARE = "hardware"
    PREFERENCE = "preference"
    PROJECT = "project"
    GOAL = "goal"
    SKILL = "skill"
    INTEREST = "interest"
    RELATIONSHIP = "relationship"
    GENERAL = "general"


@dataclass(slots=True)
class Memory:
    """Structured semantic memory."""

    category: MemoryCategory
    value: str

    source: str = "rule"
    confidence: float = 1.0

    def to_text(self) -> str:
        """Return a human-readable representation."""

        match self.category:
            case MemoryCategory.IDENTITY:
                return f"L'utente si chiama {self.value}"

            case MemoryCategory.PROFESSION:
                return f"L'utente lavora come {self.value}"

            case MemoryCategory.LOCATION:
                return f"L'utente vive a {self.value}"

            case MemoryCategory.SOFTWARE:
                return f"L'utente usa {self.value}"

            case MemoryCategory.HARDWARE:
                return f"L'utente usa {self.value}"

            case MemoryCategory.PREFERENCE:
                return f"L'utente preferisce {self.value}"

            case MemoryCategory.PROJECT:
                return f"L'utente sta lavorando a {self.value}"

            case MemoryCategory.GOAL:
                return f"L'utente vuole {self.value}"

            case MemoryCategory.SKILL:
                return f"L'utente è esperto in {self.value}"

            case MemoryCategory.INTEREST:
                return f"L'utente è interessato a {self.value}"

            case MemoryCategory.RELATIONSHIP:
                return f"L'utente ha una relazione con {self.value}"

            case _:
                return self.value
