import json

from Src.Core.Exceptions import operation_error
from Src.Core.Validator import validator
from Src.Core.abstract_manager import abstract_manager
from Src.Core.event_type import event_type
from Src.Dtos.log_event_dto import log_event_dto
from Src.Logics.deserialize_factory import deserialize_factory
from Src.Logics.observer import log_events
from Src.Models.settings_model import settings_model


class settings_manager(abstract_manager):
    """Менеджер для работы с настройками."""

    __default_file_name: str = "settings.json"
    __settings: settings_model = None
    __instance = None

    def __init__(self):
        """Инициализирует менеджер настроек."""
        if getattr(self, "_initialized", False):
            return

        super().__init__()
        self.__settings = settings_model()
        self.__settings.set_change_handler(self.__log_change)
        self._initialized = True

    def __new__(cls):
        """Возвращает единственный экземпляр менеджера."""
        if cls.__instance is None:
            cls.__instance = super().__new__(cls)

        return cls.__instance

    def load(self, file_name: str = ""):
        """Загружает настройки из файла."""
        validator.validate_type(file_name, str, "Имя файла")
        self._file_name = file_name.strip() or self.__default_file_name
        previous = self.__settings
        self._is_loaded = False

        try:
            with open(self._file_name, "r", encoding="utf-8") as file:
                self._data = json.load(file)
                self._is_loaded = self.convert()
        except Exception as error:
            raise operation_error(
                "Ошибка при загрузке и обработке файла: "
                f"{self._file_name}. Детали: {error}"
            )

        changed = self.__changed_fields(previous, self.__settings)
        if changed:
            self.__log_change(", ".join(changed))

    def convert(self) -> bool:
        """Преобразует загруженные данные в модель настроек."""
        settings = deserialize_factory().deserialize(self._data, generate_ids=True)
        validator.validate_type(settings, settings_model, "Настройки")
        self.__settings.set_change_handler(None)
        self.__settings = settings
        settings.set_change_handler(self.__log_change)
        return True

    @staticmethod
    def __changed_fields(previous: settings_model, current: settings_model) -> list[str]:
        """Находит поля, изменённые при загрузке"""
        changed = [
            field for field in current.settings_fields
            if getattr(previous, field) != getattr(current, field)
        ]
        changed.extend(
            f"organization.{field}" for field in current.organization.settings_fields
            if getattr(previous.organization, field) != getattr(current.organization, field)
        )
        return changed

    @staticmethod
    def __log_change(fields: str) -> None:
        """Сообщает об изменении настроек"""
        log_events.create(event_type.SETTINGS, log_event_dto(f"Изменены настройки: {fields}"))

    @property
    def settings(self) -> settings_model:
        """Возвращает модель настроек."""
        return self.__settings
