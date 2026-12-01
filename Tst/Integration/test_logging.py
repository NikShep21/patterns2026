from datetime import UTC, datetime

from fastapi.testclient import TestClient

import main
from Src.Logics.settings_manager import settings_manager
from Src.Logics.storage_manager import storage_manager
from Src.Models.report_format import report_format
from Src.Models.transaction_model import transaction_model


def test_success_logging_records_operations(tmp_path, monkeypatch):
    """Проверяет записи от CRUD, склада, Web и настроек"""
    log_file = tmp_path / main.LOG_FILE.name
    monkeypatch.setattr(main, "LOG_FILE", log_file)
    monkeypatch.setattr(settings_manager, "_settings_manager__instance", None)
    monkeypatch.setattr(storage_manager, "_storage_manager__instance", None)

    with TestClient(main.app) as client:
        warehouse_url = "/api/entities/warehouse/log-warehouse"
        response = client.post(
            "/api/entities/warehouse",
            json={"id": "log-warehouse", "name": "Дополнительный склад", "address": "ул. Ленина, 10"},
        )
        assert response.status_code == 201
        assert client.get(warehouse_url).status_code == 200
        assert client.patch(
            warehouse_url, json={"name": "Резервный склад"},
        ).status_code == 200
        assert client.delete(warehouse_url).status_code == 204
        assert client.get(warehouse_url).status_code == 404

        settings_manager().settings.response_format = report_format.MARKDOWN
        storage = storage_manager()
        item = storage.nomenclature[0]
        storage.add(
            transaction_model,
            transaction_model(item, storage.warehouses[0], item.range, 2, datetime.now(UTC)),
        )
        assert client.post("/api/reports/turnover", json={}).status_code == 200

    lines = log_file.read_text(encoding="utf-8").splitlines()
    assert any("\tCRUD\tINFO\tСоздана запись" in line for line in lines)
    assert any("\tCRUD\tINFO\tИзменена запись" in line for line in lines)
    assert sum("\tCRUD\tINFO\tПолучена запись" in line for line in lines) == 1
    assert any("\tCRUD\tINFO\tУдалена запись" in line for line in lines)
    assert any(f"\tWEB\tERROR\tGET {warehouse_url} 404" in line for line in lines)
    assert any("\tSETTINGS\tINFO\tИзменены настройки: response_format" in line for line in lines)
    assert any("\tSTORAGE\tINFO\tПриход:" in line for line in lines)
    assert any("\tSTORAGE\tINFO\tСформирована ОСВ," in line for line in lines)
