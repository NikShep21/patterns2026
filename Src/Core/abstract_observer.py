from abc import ABC, abstractmethod

from Src.Core.event_type import event_type
from Src.Dtos.log_event_dto import log_event_dto


class abstract_observer(ABC):
    """Подписчик на события"""

    @abstractmethod
    def handler(self, event: event_type, params: log_event_dto) -> None:
        """Обрабатывает событие"""
        pass
