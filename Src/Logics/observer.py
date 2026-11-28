from Src.Core.abstract_observer import abstract_observer
from Src.Core.event_type import event_type
from Src.Core.Validator import validator
from Src.Dtos.log_event_dto import log_event_dto


class observer:
    """Рассылает события журнала"""

    def __init__(self):
        """Создаёт список подписчиков"""
        self.__handlers: list[abstract_observer] = []

    def add(self, handler: abstract_observer) -> None:
        """Добавляет подписчика"""
        validator.validate_type(handler, abstract_observer, "Подписчик")
        if handler not in self.__handlers:
            self.__handlers.append(handler)

    def delete(self, handler: abstract_observer) -> None:
        """Удаляет подписчика"""
        validator.validate_type(handler, abstract_observer, "Подписчик")
        if handler in self.__handlers:
            self.__handlers.remove(handler)

    def create(self, event: event_type, params: log_event_dto) -> None:
        """Передаёт событие подписчикам"""
        for handler in self.__handlers:
            handler.handler(event, params)


log_events = observer()
