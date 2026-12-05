from abc import ABC, abstractmethod

from Src.Core.event_type import event_type


class abstract_observer(ABC):
    """Подписчик на события"""

    @abstractmethod
    def handler(self, event: event_type, params: object) -> None:
        """Обрабатывает событие"""
        pass
