from enum import Enum


class event_type(Enum):
    """События по подсистемам"""

    CRUD = "CRUD"
    STORAGE = "STORAGE"
    WEB = "WEB"
    SETTINGS = "SETTINGS"
