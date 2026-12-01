# Логирование

```mermaid
classDiagram
    class observer {
        +add(handler)
        +delete(handler)
        +create(event, params)
    }
    class abstract_observer {
        <<abstract>>
        +handler(event, params)
    }
    class file_log_observer {
        +handler(event, params)
    }
    class event_type {
        <<enumeration>>
        CRUD
        STORAGE
        WEB
        SETTINGS
    }
    class log_event_dto {
        +str message
        +str message_type
    }
    observer o-- abstract_observer
    abstract_observer <|-- file_log_observer
    observer ..> event_type
    observer ..> log_event_dto
```
