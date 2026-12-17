from abc import ABC, abstractmethod

from app.schema import Job


class Source(ABC):
    """One job source. Add a new platform by subclassing this and listing it in sources/__init__.py."""
    name: str

    @abstractmethod
    def fetch(self) -> list[Job]:
        ...
