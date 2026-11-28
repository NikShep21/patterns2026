from collections.abc import Callable

from Src.Core.Abstract import base_entity
from Src.Core.Validator import validator
from Src.Models.organization_model import organization_model
from Src.Models.report_format import report_format


class settings_model(base_entity):
    """Модель настроек приложения."""

    settings_fields = ("boss_name", "accountant_name", "is_first_start", "response_format")

    def __init__(self):
        """Инициализирует настройки значениями первого запуска."""
        super().__init__()
        self.__organization = organization_model()
        self.__boss_name = ""
        self.__accountant_name = ""
        self.__is_first_start = True
        self.__response_format = report_format.TXT
        self.__change_handler: Callable[[str], None] | None = None

    def set_change_handler(self, handler: Callable[[str], None] | None) -> None:
        """Подключает обработчик изменений"""
        self.__change_handler = handler

    def __notify_change(self, field: str) -> None:
        """Сообщает об изменении поля"""
        if self.__change_handler is not None:
            self.__change_handler(field)

    @classmethod
    def from_dict(cls, data: dict) -> "settings_model":
        """Восстанавливает настройки и загруженную карточку организации."""
        settings = cls()
        if "organization" in data:
            settings.organization = data["organization"]
        for field in cls.settings_fields:
            if field in data:
                value = data[field]
                if field == "response_format":
                    value = report_format.from_string(value)
                setattr(settings, field, value)
        settings._restore_id(data.get("id"))
        return settings

    @property
    def organization(self) -> organization_model:
        """Возвращает карточку организации."""
        return self.__organization

    @organization.setter
    def organization(self, value: organization_model) -> None:
        """Изменяет карточку организации."""
        validator.validate_type(value, organization_model, "Организация")
        if self.__organization is not value:
            self.__organization = value
            self.__notify_change("organization")

    @property
    def boss_name(self) -> str:
        """Возвращает наименование директора."""
        return self.__boss_name

    @boss_name.setter
    def boss_name(self, value: str) -> None:
        """Изменяет наименование директора."""
        validator.validate_required_string(value, "Директор", 255)
        value = value.strip()
        if self.__boss_name != value:
            self.__boss_name = value
            self.__notify_change("boss_name")

    @property
    def accountant_name(self) -> str:
        """Возвращает наименование главного бухгалтера."""
        return self.__accountant_name

    @accountant_name.setter
    def accountant_name(self, value: str) -> None:
        """Изменяет наименование главного бухгалтера."""
        validator.validate_required_string(value, "Главный бухгалтер", 255)
        value = value.strip()
        if self.__accountant_name != value:
            self.__accountant_name = value
            self.__notify_change("accountant_name")

    @property
    def is_first_start(self) -> bool:
        """Возвращает признак первого запуска приложения."""
        return self.__is_first_start

    @is_first_start.setter
    def is_first_start(self, value: bool) -> None:
        """Изменяет признак первого запуска приложения."""
        validator.validate_type(value, bool, "Первый запуск")
        if self.__is_first_start != value:
            self.__is_first_start = value
            self.__notify_change("is_first_start")

    @property
    def response_format(self) -> report_format:
        """Возвращает формат ответа по умолчанию."""
        return self.__response_format

    @response_format.setter
    def response_format(self, value: report_format) -> None:
        """Изменяет формат ответа по умолчанию."""
        validator.validate_type(value, report_format, "Формат ответа")
        if self.__response_format != value:
            self.__response_format = value
            self.__notify_change("response_format")
