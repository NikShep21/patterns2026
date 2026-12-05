from enum import Enum


class event_type(Enum):
    """Типы событий."""

    CRUD = "CRUD"
    STORAGE = "STORAGE"
    WEB = "WEB"
    SETTINGS = "SETTINGS"
