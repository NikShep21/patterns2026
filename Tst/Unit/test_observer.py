from Src.Core.abstract_observer import abstract_observer
from Src.Core.event_type import event_type
from Src.Dtos.log_event_dto import log_event_dto
from Src.Logics.observer import observer


class recording_observer(abstract_observer):
    """Собирает полученные записи"""

    def __init__(self):
        """Создаёт пустой список записей"""
        self.entries: list[tuple[event_type, log_event_dto]] = []

    def handler(self, event: event_type, params: log_event_dto) -> None:
        """Сохраняет полученную запись"""
        self.entries.append((event, params))


def test_notifies_only_subscribed_observers():
    """Проверяет рассылку и отписку"""
    publisher = observer()
    first = recording_observer()
    second = recording_observer()
    publisher.add(first)
    publisher.add(first)
    publisher.add(second)
    created = log_event_dto("Создан склад")
    deleted = log_event_dto("Удалён склад")

    publisher.create(event_type.CRUD, created)
    publisher.delete(first)
    publisher.create(event_type.CRUD, deleted)

    assert first.entries == [(event_type.CRUD, created)]
    assert second.entries == [(event_type.CRUD, created), (event_type.CRUD, deleted)]
