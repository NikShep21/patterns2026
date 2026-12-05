import logging
from datetime import UTC, datetime
from pathlib import Path
from threading import Lock

from Src.Core.abstract_observer import abstract_observer
from Src.Core.Exceptions import validation_error
from Src.Core.event_type import event_type
from Src.Dtos.log_event_dto import log_event_dto


class file_log_observer(abstract_observer):
    """Пишет события в файл"""

    def __init__(self, path: Path):
        """Сохраняет путь к журналу"""
        self.__path = path
        self.__lock = Lock()

    def handler(self, event: event_type, params: object) -> None:
        """Добавляет строку в журнал"""
        if not isinstance(params, log_event_dto):
            raise validation_error("Для записи в журнал нужен log_event_dto")
        timestamp = datetime.now(UTC).isoformat(timespec="seconds")
        message = (
            params.message.replace("\r", r"\r").replace("\n", r"\n").replace("\t", r"\t")
        )
        try:
            with self.__lock, self.__path.open("a", encoding="utf-8") as file:
                file.write(f"{timestamp}\t{event.value}\t{params.message_type}\t{message}\n")
        except OSError as error:
            logging.getLogger(__name__).error("Не удалось записать журнал: %s", error)
