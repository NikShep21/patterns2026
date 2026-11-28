from dataclasses import dataclass


@dataclass(frozen=True)
class log_event_dto:
    """Данные события журнала"""

    message: str
    message_type: str = "INFO"
