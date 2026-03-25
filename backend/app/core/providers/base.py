from abc import ABC, abstractmethod

from app.models.source import SourceDocument


class BaseProvider(ABC):
    @abstractmethod
    async def fetch(self, url: str) -> SourceDocument:
        raise NotImplementedError

